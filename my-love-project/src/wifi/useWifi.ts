import { computed, onMounted, onUnmounted, ref } from 'vue'

const states = ['idle', 'queued', 'delivered', 'verifying', 'connected', 'failed', 'expired'] as const
type Status = {
  id: number | null
  status: (typeof states)[number]
  reason: string
  device_waiting: boolean
}

const encoder = new TextEncoder()

function valid(value: string, min: number, max: number) {
  const size = encoder.encode(value).length
  return !value.includes('\0') && size >= min && size <= max
}

const progress: Partial<Record<Status['status'], string>> = {
  queued: '等待相框接收配置',
  delivered: '相框正在连接家庭 Wi-Fi',
  verifying: '相框正在确认网络连接',
}

export function useWifi() {
  // 凭据只存在当前页面，不进入持久化的 Pinia、浏览器存储或 URL。
  const code = ref('')
  const ssid = ref('')
  const password = ref('')
  const state = ref<Status | null>(null)
  const error = ref('')
  const offline = ref(false)
  const submitting = ref(false)
  const checking = ref(false)
  const attempt = ref<number | null>(null)
  const previousConnection = ref<number | null>(null)
  let token = ''
  let timer: number | undefined
  let request: AbortController | undefined

  const pending = computed(() => state.value && progress[state.value.status])
  const ready = computed(() => state.value?.device_waiting && !pending.value)
  const success = computed(() => state.value?.status === 'connected' &&
    state.value.id !== previousConnection.value)
  const currentResult = computed(() => attempt.value !== null && state.value?.id === attempt.value)

  function cancel() {
    window.clearTimeout(timer)
    request?.abort()
    request = undefined
    checking.value = false
    submitting.value = false
  }

  function logout() {
    cancel()
    token = code.value = ssid.value = password.value = error.value = ''
    previousConnection.value = attempt.value = state.value = null
    offline.value = false
  }

  async function refresh() {
    if (checking.value || submitting.value) return
    if (!state.value) {
      error.value = ''
      token = code.value.trim()
      if (!/^[A-Za-z0-9._~-]{32,256}$/.test(token)) {
        error.value = '请粘贴完整的网页配网码（32–256 位）。'
        return
      }
    }
    await send('status')
  }

  async function submit() {
    if (!ready.value || offline.value || submitting.value) return
    if (!valid(ssid.value, 1, 32)) {
      error.value = 'Wi-Fi 名称需为 1–32 个字节，一个常用汉字占 3 个字节。'
      return
    }
    if (!valid(password.value, 8, 63)) {
      error.value = 'Wi-Fi 密码需为 8–63 个字节，请检查后重试。'
      return
    }
    error.value = ''
    await send('config')
  }

  async function send(action: 'config' | 'status') {
    // 提交优先于在途的状态查询，退出后迟到的响应也不能恢复会话。
    cancel()
    const post = action === 'config'
    submitting.value = post
    checking.value = !post
    const controller = new AbortController()
    request = controller
    const timeout = window.setTimeout(() => controller.abort(), 10000)
    try {
      const response = await fetch('/api/wifi/' + action, {
        method: post ? 'POST' : 'GET',
        headers: {
          Authorization: 'Bearer ' + token,
          ...(post && { 'Content-Type': 'application/json' }),
        },
        body: post ? JSON.stringify({ ssid: ssid.value, password: password.value }) : undefined,
        cache: 'no-store',
        redirect: 'error',
        signal: controller.signal,
      })
      const data = await response.json()
      if (request !== controller) return
      if (response.status === 401) {
        logout()
        error.value = '配网码无效，请向送礼人确认后重新输入。'
        return
      }
      if (response.status === 503 && data.detail === '配网未启用') {
        logout()
        error.value = '服务端还未启用配网，请联系送礼人完成设置。'
        return
      }
      if (post && response.status === 422) {
        error.value = '请检查名称和密码，家庭 Wi-Fi 不能与手机热点同名。'
        return
      }
      if (post && response.status === 409) {
        if (state.value) state.value.device_waiting = false
        password.value = ''
        error.value = '相框暂时无法接收配置，请保持热点开启，等待状态更新。'
        return
      }
      if (
        response.status !== (post ? 202 : 200) ||
        !states.includes(data.status) ||
        (post ? data.status !== 'queued' : typeof data.device_waiting !== 'boolean') ||
        (data.status !== 'idle' && !Number.isSafeInteger(data.id))
      ) throw new Error()

      code.value = ''
      offline.value = false
      const next: Status = post ? { ...data, reason: '', device_waiting: false } : data
      // 设备重新寻找热点时，SQLite 仍保留上一次连接成功的记录。
      // 即使 25 秒的接收窗口随后关闭，也不能再次提示用户关闭热点。
      if (next.status === 'connected' && next.device_waiting) previousConnection.value = next.id
      // 重试时若 POST 的响应丢失，后续查询首次看到新任务时也应切换编号。
      if (post || (!pending.value && progress[next.status])) attempt.value = next.id
      if (progress[next.status] || (state.value && state.value.id !== next.id) || !next.device_waiting) {
        error.value = password.value = ''
      }
      if (next.device_waiting && !ready.value) error.value = ''
      state.value = next
      if (success.value) ssid.value = ''
    } catch {
      if (request !== controller) return
      if (!state.value) {
        error.value = '暂时无法联系配网服务，请检查网络后重试。'
      } else {
        // 提交响应丢失也可能已经入队。只重查状态，禁止自动重发密码。
        offline.value = true
      }
    } finally {
      window.clearTimeout(timeout)
      if (request === controller) {
        request = undefined
        checking.value = submitting.value = false
        if (state.value && !document.hidden) {
          timer = window.setTimeout(refresh, pending.value ? 2000 : success.value ? 10000 : 4000)
        }
      }
    }
  }

  function onVisibilityChange() {
    window.clearTimeout(timer)
    if (state.value && !document.hidden) refresh()
  }

  onMounted(() => {
    window.addEventListener('pagehide', logout)
    document.addEventListener('visibilitychange', onVisibilityChange)
  })
  onUnmounted(() => {
    window.removeEventListener('pagehide', logout)
    document.removeEventListener('visibilitychange', onVisibilityChange)
    logout()
  })

  return {
    code, ssid, password, state, error, offline, submitting, checking,
    pending, ready, success, currentResult, refresh, submit, logout,
  }
}
