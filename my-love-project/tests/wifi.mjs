// 用真实的 FastAPI 与浏览器验证构建产物。只有 ESP32 由 HTTP 客户端模拟。
import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'
import { createServer } from 'vite'

const backend = fileURLToPath(new URL('../../backend/', import.meta.url))
const python = join(backend, '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python')
const web = randomUUID()
const device = randomUUID()
const hotspot = 'test-hotspot'
const ssid = ' 测试 Wi-Fi '
const password = ' test-only '

// SPA 回退可能用 200 返回 HTML，须检查实际图片能否解码。
async function checkHomeImages(page) {
  const icons = page.locator('.love-icon img, .card-wrap img')
  await page.locator('.card-wrap img').first().waitFor()
  assert.equal(await icons.count(), 6)
  const decoded = await page.evaluate(async () => {
    const cover = new Image()
    const url = getComputedStyle(document.querySelector('.bg-img')).backgroundImage
    cover.src = url.slice(5, -2)
    const favicon = new Image()
    // Chrome 会单独处理标签图标，用独立请求验证同一文件的实际内容。
    favicon.src = document.querySelector('link[rel="icon"]').href + '?check=1'
    const images = [...document.querySelectorAll('.love-icon img, .card-wrap img'), cover, favicon]
    await Promise.all(images.map(img => img.decode()))
    return images.every(img => img.naturalWidth > 0 && img.naturalHeight > 0)
  })
  assert.ok(decoded)
  await page.waitForFunction(() => ['.img-male img', '.img-female img'].every(selector =>
    document.querySelector(selector)?.naturalWidth > 0))
}

async function checkDevImages(browser) {
  const server = await createServer({ server: { host: '127.0.0.1', port: 0, hmr: false } })
  try {
    await server.listen()
    const origin = 'http://127.0.0.1:' + server.httpServer.address().port
    const page = await browser.newPage()
    await page.route('**/*', route => route.request().url().startsWith(origin + '/') ? route.continue() : route.abort())
    // 仅检查本机资源入口的响应类型，测试页面使用缺图回退，不读取私人图片。
    for (const side of ['left', 'right']) {
      const response = await page.request.head(origin + '/local-media/' + side)
      assert.ok(response.status() === 204 ||
        (response.status() === 200 && response.headers()['content-type'] === 'image/jpeg'))
    }
    await page.route('**/local-media/*', route => route.fulfill({ status: 204 }))
    await page.goto(origin)
    await checkHomeImages(page)
    await page.close()
    console.log('Vite 首页图片通过')
  } finally {
    await server.close()
  }
}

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
    const previews = []
    let wifiRequests = 0
    page.on('pageerror', () => failures.push('pageerror'))
    const font = /^https:\/\/fonts\.(googleapis|gstatic)\.com\//
    await page.route('**/*', route => route.request().url().startsWith(origin + '/') ? route.continue() : route.abort())
    page.on('request', request => {
      if (font.test(request.url())) return
      if (!request.url().startsWith(origin + '/') || (request.url().includes('/api/') && request.url().includes('?'))) failures.push('url')
      if (request.url().includes('/api/wifi/')) wifiRequests++
      if (request.method() === 'POST') {
        if (request.url() === origin + '/api/v1/preview') previews.push(request.postDataJSON())
        else posts++
      }
    })
    page.on('response', response => {
      if (response.status() === 422 && response.url() === origin + '/api/v1/preview') return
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
    await checkHomeImages(page)
    assert.equal(await page.locator('#code').count(), 0)
    await fits()
    await screenshot('home')
    for (const path of ['/little', '/list', '/about', '/leaving']) {
      await page.locator('.card-wrap a[href="' + path + '"]').click()
      await page.locator('#pjax-container > .central').first().waitFor()
      await fits()
      await follow('返回首页')
    }
    const editor = page.getByRole('button', { name: '选择照片' })
    const giftShot = async name => {
      const clip = await page.locator('.gift-page').evaluate(el => {
        const { x, y, width, height } = el.getBoundingClientRect()
        return { x: x + scrollX, y: y + scrollY, width, height }
      })
      await page.screenshot({
        path: `node_modules/.tmp/${mobile ? 'mobile' : 'desktop'}-${name}.png`,
        clip, fullPage: true,
        animations: 'disabled',
      })
    }
    await page.locator('.card-wrap a[href="/inkscreen"]').click()
    await editor.waitFor()
    await page.waitForFunction(() => {
      const heading = document.querySelector('.gift-page h1').getBoundingClientRect()
      return heading.top >= document.querySelector('.header-wrap').getBoundingClientRect().bottom &&
        heading.bottom < innerHeight
    })
    await page.reload()
    await editor.waitFor()
    assert.equal(await page.locator('#ssid, #password, #code').count(), 0)
    assert.ok(await page.locator('.illustration').evaluate(async el => {
      await el.decode()
      return el.naturalWidth > 0
    }))
    assert.equal(await page.locator('.gift-steps [aria-current]').count(), 1)
    assert.equal(await page.locator('.gift-steps [aria-disabled=true]').count(), 1)
    await giftShot('editor')
    for (const width of mobile ? [320, 375, 390] : [700, 701, 768, 820, 1024, 1440]) {
      await page.setViewportSize({ width, height: mobile ? 844 : 900 })
      await fits()
      const photo = await editor.boundingBox()
      const title = await page.locator('#title').boundingBox()
      assert.ok(width > 700 ? photo.x + photo.width < title.x : photo.y + photo.height < title.y)
    }
    await click('预览效果')
    await page.getByRole('alert').filter({ hasText: '先选一张照片' }).waitFor()
    assert.equal(previews.length, 0)
    await page.setInputFiles('input[type=file]', {
      name: 'invalid.txt', mimeType: 'text/plain', buffer: Buffer.from('invalid'),
    })
    await page.getByRole('alert').filter({ hasText: 'JPG' }).waitFor()
    await page.setInputFiles('input[type=file]', {
      name: 'broken.png', mimeType: 'image/png', buffer: Buffer.from('invalid'),
    })
    await page.getByRole('alert').filter({ hasText: '照片读取失败' }).waitFor()
    assert.equal(previews.length, 0)
    await fits()
    await screenshot('gift')
    const preview = page.getByAltText('七色墨水屏预览')
    const checkPreview = async () => {
      await preview.waitFor()
      await page.locator('.gift-steps [aria-current]').filter({ hasText: '七色预览' }).waitFor()
      assert.ok(await preview.evaluate(async image => {
        await image.decode()
        const rect = image.getBoundingClientRect()
        return image.src.startsWith('data:image/png;base64,') &&
          image.naturalWidth === 448 && image.naturalHeight === 600 &&
          Math.abs(rect.width / rect.height - 448 / 600) < 0.005 &&
          rect.left >= 0 && rect.right <= innerWidth
      }))
      await fits()
    }
    await page.fill('#title', '一份小礼物')
    await page.fill('#content', '今天也要开心')
    await click('预览效果')
    await checkPreview()
    assert.deepEqual(previews, [{ title: '一份小礼物', text: '今天也要开心' }])
    const textPreview = await preview.getAttribute('src')
    await page.getByText('暂未开放相框发布，可以先保存七色图。').waitFor()
    const download = page.getByRole('link', { name: '保存七色图' })
    assert.equal(await download.getAttribute('href'), textPreview)
    assert.equal(await download.getAttribute('download'), 'gift.png')
    const saved = page.waitForEvent('download')
    await download.click()
    assert.equal((await saved).suggestedFilename(), 'gift.png')
    await click('返回编辑')
    assert.equal(await page.inputValue('#title'), '一份小礼物')
    if (!mobile) {
      await page.locator('.photo-area').evaluate(async zone => {
        const canvas = document.createElement('canvas')
        const blob = await new Promise(resolve => canvas.toBlob(resolve))
        const files = new DataTransfer()
        files.items.add(new File([blob], 'test.png', { type: 'image/png' }))
        zone.dispatchEvent(new DragEvent('drop', { bubbles: true, dataTransfer: files }))
      })
      await page.getByAltText('已选照片').waitFor()
    }
    await page.setInputFiles('input[type=file]', fileURLToPath(new URL('../public/weather/moon_1.png', import.meta.url)))
    await page.getByAltText('已选照片').waitFor()
    await page.waitForFunction(() => document.querySelector('.photo').naturalWidth === 100)
    await giftShot('selected')
    await click('预览效果')
    await checkPreview()
    assert.equal(previews.length, 2)
    assert.deepEqual(Object.keys(previews[1]).sort(), ['img', 'text', 'title'])
    assert.ok((await preview.getAttribute('src')) !== textPreview)
    await page.locator('.gift-preview').screenshot({
      path: `node_modules/.tmp/${mobile ? 'mobile' : 'desktop'}-gift-preview.png`,
    })
    await screenshot('preview')
    if (mobile) {
      await page.setViewportSize({ width: 320, height: 640 })
      await checkPreview()
    }
    await click('放大查看')
    assert.ok(await page.locator('.paper').evaluate(el => el.scrollWidth > el.clientWidth))
    await fits()
    await click('适应屏幕')
    await checkPreview()
    if (mobile) await page.setViewportSize({ width: 390, height: 844 })
    await click('返回编辑')
    await page.fill('#content', '测试换行\n'.repeat(20))
    await click('预览效果')
    await page.getByRole('alert').filter({ hasText: '正文' }).waitFor()
    await click('返回编辑')
    assert.equal(await page.inputValue('#content'), '测试换行\n'.repeat(20))
    await page.fill('#content', '今天也要开心')
    await page.route('**/api/v1/preview', route => route.abort(), { times: 1 })
    await click('预览效果')
    await page.getByAltText('显示图片').waitFor()
    await click('重试七色预览')
    await checkPreview()
    await click('返回编辑')
    await click('相框配网')
    await view('给相框连上 Wi-Fi')
    assert.equal(await page.locator('#title, #content, .gift-steps').count(), 0)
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
    await editor.waitFor()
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
    await editor.waitFor()
    await click('相框配网')
    await login(web)
    await view('上次配网成功')
    await click('完成')
    assert.equal(await page.locator('#ssid, #password, #code').count(), 0)
    await click('相框配网')
    assert.equal((await pull()).status, 204)
    await login(web)
    await view('设置家庭 Wi-Fi')
    assert.equal(await page.inputValue('#ssid'), '')
    assert.equal(await page.inputValue('#password'), '')
    await page.fill('#ssid', ssid)
    await page.fill('#password', password)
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
    await page.goto(origin + '/inkscreen/preview')
    await view('还没有草稿，请先选择照片或填写文字。')
    await click('返回编辑')
    await editor.waitFor()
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
  await checkDevImages(browser)
  await Promise.all([check(browser, false), check(browser, true)])
} finally {
  await browser.close()
}
