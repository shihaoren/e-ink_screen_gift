import { fileURLToPath, URL } from 'node:url'

import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

const path = (relative: string) => fileURLToPath(new URL(relative, import.meta.url))

export default defineConfig({
  // 静态资源按需导入，避免复制 public 下的私人头像和照片。
  root: path('./src'),
  publicDir: false,
  plugins: [vue()],
  resolve: { alias: { '@': path('./src') } },
  server: {
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/local-media': 'http://127.0.0.1:8000',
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
