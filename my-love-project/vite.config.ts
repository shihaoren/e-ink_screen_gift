import { readFile } from 'node:fs/promises'
import { fileURLToPath, URL } from 'node:url'

import { defineConfig, type Plugin } from 'vite'
import vue from '@vitejs/plugin-vue'

const path = (relative: string) => fileURLToPath(new URL(relative, import.meta.url))

// 与 FastAPI 保持相同的本机图片入口，单独启动 Vite 时也能浏览首页。
// 不将头像和照片目录加入 fs.allow，构建时也不复制这些文件。
const localMedia: Plugin = {
  name: 'local-media',
  apply: 'serve',
  configureServer(server) {
    const files = new Map([
      ['/local-media/left', path('./public/avatar/jimmy.jpg')],
      ['/local-media/right', path('./public/avatar/fang.jpg')],
      ['/local-media/memory', path('./public/photo/Holding Hands.JPG')],
    ])
    server.middlewares.use(async (req, res, next) => {
      const file = files.get(req.url ?? '')
      if (!file || (req.method !== 'GET' && req.method !== 'HEAD')) return next()
      res.setHeader('Cache-Control', 'no-store')
      res.setHeader('Cross-Origin-Resource-Policy', 'same-origin')
      const local = ['127.0.0.1', '::1', '::ffff:127.0.0.1'].includes(req.socket.remoteAddress ?? '')
      if (!local || !/^(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$/i.test(req.headers.host ?? '')) {
        res.writeHead(403).end()
        return
      }
      try {
        const image = await readFile(file)
        res.setHeader('Content-Type', 'image/jpeg')
        res.end(image)
      } catch {
        res.writeHead(204).end()
      }
    })
  },
}

export default defineConfig({
  // 静态资源按需导入，避免复制 public 下的私人头像和照片。
  root: path('./src'),
  publicDir: false,
  plugins: [vue(), localMedia],
  resolve: { alias: { '@': path('./src') } },
  server: {
    proxy: {
      '/api': 'http://127.0.0.1:8000',
    },
    fs: {
      allow: [
        path('./src'), path('./node_modules'), path('./public/favicon.ico'),
        path('./public/style'), path('./public/botui'), path('./public/weather'),
      ],
    },
  },
  build: {
    outDir: path('../backend/dist/wifi'),
    emptyOutDir: true,
  },
})
