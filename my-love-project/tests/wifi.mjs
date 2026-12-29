// 用真实的 FastAPI 与浏览器验证构建产物。只有 ESP32 由 HTTP 客户端模拟。
import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'

const backend = fileURLToPath(new URL('../../backend/', import.meta.url))
const python = join(backend, '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python')
const web = randomUUID()
const device = randomUUID()
const hotspot = 'test-hotspot'
const ssid = ' 测试 Wi-Fi '
const password = ' test-only '

async function check(browser, mobile) {
  const server = spawn(python, ['-m', 'tests.serve_wifi'], {
    cwd: backend,
    windowsHide: true,
    env: {
      ...process.env, INK_LOCAL_MEDIA: '0', INK_WIFI_WEB_TOKEN: web,
      INK_WIFI_DEVICE_TOKEN: device, INK_WIFI_HOTSPOT_SSID: hotspot,
    },
  })
  const stopped = new Promise(resolve => server.once('close', resolve))
  try {
    const origin = await new Promise((resolve, reject) => {
      server.once('error', reject)
      server.once('exit', () => reject(new Error('FastAPI 启动失败')))
      server.stderr.on('data', text => {
        const match = String(text).match(/http:\/\/127\.0\.0\.1:\d+/)
        if (match) resolve(match[0])
      })
    })
    const page = await browser.newPage({
      viewport: mobile ? { width: 390, height: 844 } : { width: 1440, height: 900 },
      isMobile: mobile, hasTouch: mobile,
    })
    page.setDefaultTimeout(9000)
    const failures = []
    let posts = 0
    let wifiRequests = 0
    page.on('pageerror', () => failures.push('pageerror'))
    const font = /^https:\/\/fonts\.(googleapis|gstatic)\.com\//
    await page.route('**/*', route => route.request().url().startsWith(origin + '/') ? route.continue() : route.abort())
    page.on('request', request => {
      if (font.test(request.url())) return
      if (!request.url().startsWith(origin + '/') || (request.url().includes('/api/') && request.url().includes('?'))) failures.push('url')
      if (request.url().includes('/api/wifi/')) wifiRequests++
      if (request.method() === 'POST') posts++
    })
    page.on('response', response => {
      if (response.status() >= 400 && !response.url().includes('/api/wifi/')) failures.push('resource')
    })
    const view = text => page.getByText(text, { exact: true }).waitFor()
    const click = name => page.getByRole('button', { name, exact: true }).click()
    const follow = name => page.getByRole('link', { name, exact: true }).click()
    const fits = async () => assert.ok(await page.evaluate(() =>
      document.documentElement.scrollWidth <= innerWidth &&
      [...document.querySelectorAll('.steps, .field')].every(el => el.scrollWidth <= el.clientWidth + 1)))
    const screenshot = async name => {
      if (process.env.WIFI_SCREENSHOTS) await page.screenshot({
        path: `node_modules/.tmp/${mobile ? 'mobile' : 'desktop'}-${name}.png`, fullPage: true,
        mask: [page.locator('.img-male img, .img-female img, .avatar, .user_info img, #md-view img, img[src*="local-media"], input:not(:placeholder-shown)')],
      })
    }
    const pull = () => fetch(origin + '/api/wifi/config', { headers: { Authorization: 'Bearer ' + device } })
    const report = async (id, status, reason = '') => {
      const result = await fetch(origin + '/api/wifi/status', {
        method: 'POST', headers: { Authorization: 'Bearer ' + device, 'Content-Type': 'application/json' },
        body: JSON.stringify({ id, status, reason }),
      })
      assert.equal(result.status, 204)
    }
    const login = async code => {
      await page.fill('#code', code)
      await click('验证并继续')
    }

    await page.goto(origin + '/')
    await view('这是我们一起走过的')
    assert.equal(await page.locator('#code').count(), 0)
    await fits()
    await screenshot('home')
    for (const path of ['/little', '/list', '/about', '/leaving']) {
      await page.locator('.card-wrap a[href="' + path + '"]').click()
      await page.locator('#pjax-container > .central').first().waitFor()
      await fits()
      await follow('返回首页')
    }
    await page.locator('.card-wrap a[href="/inkscreen"]').click()
    await view('墨水屏内容配置')
    await page.reload()
    await view('墨水屏内容配置')
    await fits()
    await screenshot('gift')
    await page.fill('#title', '一份小礼物')
    await page.fill('#content', '今天也要开心')
    await click('预览效果')
    await view('今天也要开心')
    await fits()
    await click('返回编辑')
    assert.equal(await page.inputValue('#title'), '一份小礼物')
    await page.setInputFiles('input[type=file]', fileURLToPath(new URL('../public/weather/moon_1.png', import.meta.url)))
    await page.getByAltText('已选照片').waitFor()
    await click('预览效果')
    await page.getByAltText('显示图片').waitFor()
    await fits()
    await screenshot('preview')
    await click('返回编辑')
    await click('相框配网')
    await view('给相框连上 Wi-Fi')
    await click('返回礼物')
    assert.equal(await page.inputValue('#content'), '今天也要开心')
    await page.getByAltText('已选照片').waitFor()
    await click('删除图片')
    await click('相框配网')
    await view('给相框连上 Wi-Fi')
    assert.equal(wifiRequests, 0)
    assert.equal(posts, 0)
    await page.reload()
    await view('给相框连上 Wi-Fi')
    await follow('返回首页')
    await page.locator('.card-wrap a[href="/inkscreen"]').click()
    await view('墨水屏内容配置')
    assert.equal(await page.inputValue('#title'), '')
    if (mobile) await page.goto(origin + '/wifi')
    else await click('相框配网')
    await view('给相框连上 Wi-Fi')
    await fits()
    await screenshot('start')
    await click('配网帮助')
    await view('怎样给相框配网？')
    await click('知道了')
    if (mobile) {
      await page.setViewportSize({ width: 320, height: 640 })
      await fits()
      await page.setViewportSize({ width: 390, height: 844 })
    }
    await login(device)
    await page.getByText('配网码无效', { exact: false }).waitFor()
    await login(web)
    await view('等待相框上线')
    assert.equal(await page.locator('#password').count(), 0)
    assert.equal((await pull()).status, 204)
    await view('设置家庭 Wi-Fi')
    await fits()
    await screenshot('form')
    await page.fill('#ssid', '汉'.repeat(11))
    await page.fill('#password', password)
    await click('连接 Wi-Fi')
    await page.getByText(/1–32/).waitFor()
    await page.fill('#ssid', hotspot)
    await page.fill('#password', '短')
    await click('连接 Wi-Fi')
    await page.getByText(/8–63/).waitFor()
    assert.equal(posts, 0)
    await page.fill('#password', password)
    await click('显示密码')
    assert.equal(await page.getAttribute('#password', 'type'), 'text')
    await click('隐藏密码')
    await click('连接 Wi-Fi')
    await page.getByText(/同名/).waitFor()
    await page.fill('#ssid', ssid)
    await click('连接 Wi-Fi')
    await view('等待相框接收配置')
    const first = await (await pull()).json()
    assert.ok(first.ssid === ssid && first.password === password)
    await view('相框正在连接家庭 Wi-Fi')
    await report(first.id, 'failed', 'join_timeout')
    await page.getByText(/连接超时/).waitFor()
    assert.equal((await pull()).status, 204)
    await click('重新检查')
    await view('设置家庭 Wi-Fi')
    assert.ok(await page.inputValue('#ssid') === ssid)
    assert.equal(await page.inputValue('#password'), '')
    await page.fill('#password', password)
    if (mobile) {
      // 服务端已收到配置，但手机没有收到 HTTP 响应。只能查询，不能自动重发。
      await page.route('**/api/wifi/config', async route => {
        const result = await route.fetch()
        assert.equal(result.status(), 202)
        await route.abort()
      }, { times: 1 })
    }
    await click('重新连接')
    if (mobile) {
      await page.getByText(/暂时无法确认最新状态/).waitFor()
      await click('重新检查')
    }
    await view('等待相框接收配置')
    const next = await (await pull()).json()
    assert.ok(next.id > first.id)
    await report(next.id, 'verifying')
    await view('相框正在确认网络连接')
    await report(next.id, 'connected')
    await view('连接成功')
    await screenshot('success')
    assert.equal(posts, 3)
    assert.ok(await page.evaluate(() => !localStorage.length && !sessionStorage.length))
    await click('完成')
    await view('墨水屏内容配置')
    await click('相框配网')
    await login(web)
    await view('上次配网成功')
    await click('完成')
    await page.fill('#ssid', ssid)
    await page.fill('#password', password)
    await click('相框配网')
    assert.equal((await pull()).status, 204)
    await login(web)
    await view('设置家庭 Wi-Fi')
    assert.ok(await page.inputValue('#ssid') === ssid)
    assert.ok(await page.inputValue('#password') === password)
    assert.equal(posts, 3)
    // 模拟填表期间热点接收窗口关闭。旧 connected 不应覆盖等待状态。
    await page.route('**/api/wifi/config', route => route.fulfill({
      status: 409, json: { detail: '设备尚未进入配网' },
    }), { times: 1 })
    await page.fill('#ssid', ssid)
    await page.fill('#password', password)
    await click('连接 Wi-Fi')
    await view('等待相框上线')
    await click('重新检查')
    await view('设置家庭 Wi-Fi')
    assert.equal(await page.inputValue('#password'), '')
    await page.reload()
    await view('给相框连上 Wi-Fi')
    assert.equal(await page.inputValue('#code'), '')
    assert.deepEqual(failures, [])
    await page.close()
    console.log(mobile ? '手机视口通过' : '桌面视口通过')
  } finally {
    server.stdin.end()
    await stopped
  }
}

const browser = await chromium.launch({ channel: process.env.CHROME_CHANNEL || 'chrome' })
try {
  await Promise.all([check(browser, false), check(browser, true)])
} finally {
  await browser.close()
}
