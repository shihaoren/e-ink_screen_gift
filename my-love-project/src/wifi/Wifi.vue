<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useWifi } from './useWifi'

const {
  code, ssid, password, state, error, offline, submitting, checking,
  pending, ready, success, currentResult, refresh, submit, logout,
} = useWifi()
const router = useRouter()
const route = useRoute()
const active = computed(() => route.name === 'inkscreen-wifi')
const wifiConfig = reactive({ ssid, password })
function open() {
  router.push({ name: 'inkscreen-wifi' })
}
watch(active, value => {
  if (!value) logout()
})

function leave() {
  router.replace('/inkscreen/edit')
}

const help = ref<HTMLDialogElement>()
const reveal = ref(false)
const steps = ['验证身份', '设置 Wi-Fi', '连接结果']
const step = computed(() => !state.value ? 1 : pending.value || success.value ? 3 : 2)
watch([step, ready], () => { reveal.value = false })

const failures: Record<string, string> = {
  join_timeout: '连接超时，请检查 Wi-Fi 名称和密码，并确认已开启 2.4 GHz 网络。',
  service_timeout: '相框无法通过家庭 Wi-Fi 联系服务，请检查网络能否上网。',
  storage_error: '相框未能保存配置，请重试。若多次失败，请联系送礼人。',
}
const failure = computed(() => {
  if (state.value?.status === 'expired') return '本次配网已过期，请重新提交。'
  if (state.value?.status === 'failed') {
    return failures[state.value.reason] || '连接失败，请检查家庭 Wi-Fi 后重试。'
  }
  return ''
})
</script>

<template>
  <slot v-if="!active" :wifiConfig="wifiConfig" :open="open" />
  <div v-else class="wifi">
    <div class="help-row">
      <button type="button" class="help" @click="leave">返回礼物</button>
      <button type="button" class="help" @click="help?.showModal()">
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <circle cx="12" cy="12" r="9.5" />
          <path d="M9 9a3 3 0 1 1 4 2.8c-.8.3-1 .8-1 1.7M12 17h.01" />
        </svg>
        配网帮助
      </button>
    </div>
    <section>
      <ol class="steps" aria-label="配网进度">
        <li v-for="(label, i) of steps" :key="label" :aria-current="step === i+1 ? 'step' : undefined"
            :class="{ active: i < step, done: i+1 < step || success }">
          <span aria-hidden="true">
            <svg v-if="i+1 < step || success" viewBox="0 0 24 24"><path d="m5 12 5 5 9-10" /></svg>
            <template v-else>{{ i+1 }}</template>
          </span>
          {{ label }}
        </li>
      </ol>

      <div aria-live="polite">
        <template v-if="!state">
          <h2>给相框连上 Wi-Fi</h2>
          <p>请先输入送礼人提供的网页配网码。</p>
        </template>
        <template v-else-if="pending">
          <div class="spinner" aria-hidden="true"></div>
          <h2>{{ pending }}</h2>
          <p>请保持手机热点开启，等待相框确认连接。</p>
        </template>
        <template v-else-if="success">
          <h2>{{ currentResult ? '连接成功' : '上次配网成功' }}</h2>
          <p v-if="currentResult">相框已连上家庭 Wi-Fi，可以关闭手机热点了。</p>
          <p v-else>如需重新配网，请开启手机热点，等待相框上线。</p>
        </template>
        <template v-else>
          <h2>{{ ready ? '设置家庭 Wi-Fi' : '等待相框上线' }}</h2>
          <p v-if="failure" class="warning">{{ failure }}</p>
          <p v-if="ready">相框已就绪，请填写家里的 2.4 GHz 网络。</p>
          <p v-else>按相框提示设置手机热点的名称和密码，开启 2.4 GHz 热点，并让手机靠近相框。</p>
        </template>
      </div>

      <form v-if="!state" @submit.prevent="refresh" autocomplete="off">
        <label for="code">网页配网码</label>
        <div class="field">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <rect x="5" y="10" width="14" height="11" rx="3" />
            <path d="M8 10V7a4 4 0 0 1 8 0v3M12 14v3" />
          </svg>
          <input id="code" v-model="code" type="password" placeholder="粘贴或输入配网码"
                 autocomplete="off" autocapitalize="off" spellcheck="false" :disabled="checking"
                 @input="error = ''" />
        </div>
        <p v-if="error" role="alert" class="warning">{{ error }}</p>
        <button class="primary" :disabled="checking">
          {{ checking ? '正在验证…' : '验证并继续' }}
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12h16m-6-6 6 6-6 6" /></svg>
        </button>
      </form>

      <form v-if="ready" @submit.prevent="submit" autocomplete="off">
        <label for="ssid">Wi-Fi 名称</label>
        <div class="field">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M2 8q10-9 20 0M5 12q7-6 14 0m-11 4q4-4 8 0M12 20h.01" />
          </svg>
          <input id="ssid" v-model="ssid" placeholder="输入家庭 Wi-Fi 名称" :disabled="submitting"
                 autocomplete="off" autocapitalize="off" spellcheck="false" @input="error = ''" />
        </div>
        <label for="password">Wi-Fi 密码</label>
        <div class="field">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <rect x="5" y="10" width="14" height="11" rx="3" />
            <path d="M8 10V7a4 4 0 0 1 8 0v3M12 14v3" />
          </svg>
          <input id="password" v-model="password" :type="reveal ? 'text' : 'password'"
                 :disabled="submitting" placeholder="输入家庭 Wi-Fi 密码" autocomplete="new-password"
                 autocapitalize="off" spellcheck="false" @input="error = ''" />
          <button type="button" :aria-label="reveal ? '隐藏密码' : '显示密码'" @click="reveal = !reveal">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M2 12q10-15 20 0-10 15-20 0Z" /><circle cx="12" cy="12" r="3" />
              <path v-if="!reveal" d="M3 3l18 18" />
            </svg>
          </button>
        </div>
        <p v-if="error" role="alert" class="warning">{{ error }}</p>
        <button class="primary" :disabled="submitting || offline">
          {{ submitting ? '正在发送…' : failure ? '重新连接' : '连接 Wi-Fi' }}
        </button>
      </form>
      <p v-else-if="state && error" class="warning" role="alert">{{ error }}</p>
      <p v-if="offline" class="warning" role="alert">暂时无法确认最新状态，正在自动重试。请保持热点开启。</p>
      <button v-if="state && (offline || (!ready && !success))" class="refresh"
              :disabled="checking" @click="refresh">
        {{ checking ? '正在检查…' : '重新检查' }}
      </button>
      <button v-if="state" :class="success ? 'primary' : 'exit'" @click="leave">
        {{ success ? '完成' : '退出配网' }}
      </button>
    </section>
  </div>

  <dialog v-if="active" ref="help" aria-labelledby="help-title">
    <h2 id="help-title">怎样给相框配网？</h2>
    <ol>
      <li><strong>验证身份</strong>请向送礼人索取网页配网码。它与手机热点密码、家庭 Wi-Fi 密码分别使用。</li>
      <li><strong>开启手机热点</strong>打开手机流量，按相框提示设置热点名称和密码，选择 2.4 GHz。iPhone 可开启“最大兼容性”。</li>
      <li><strong>连接家庭 Wi-Fi</strong>等页面显示相框已就绪，输入家庭网络名称和密码。收到连接成功的提示后再关闭热点。</li>
    </ol>
    <p>一直等不到相框？请确认手机能上网、热点信息正确。原网络断开约 3 分钟后，相框才会开始寻找热点。</p>
    <button class="primary" @click="help?.close()">知道了</button>
  </dialog>
</template>

<style scoped src="./wifi.css"></style>
