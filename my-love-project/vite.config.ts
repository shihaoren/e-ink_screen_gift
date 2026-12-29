import { fileURLToPath, URL } from 'node:url'

import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

const path = (relative: string) => fileURLToPath(new URL(relative, import.meta.url))

export default defineConfig({
  // 旧入口仍引用旧服务。仅构建配网页，避免复制 public 下的私人照片。
  root: path('./src/wifi'),
  publicDir: false,
  plugins: [vue()],
  server: {
    proxy: { '/api': 'http://127.0.0.1:8000' },
    fs: {
      allow: [path('./src/wifi'), path('./node_modules'), path('./public/style/img/headCover.webp')],
    },
  },
  build: {
    outDir: path('../backend/dist/wifi'),
    emptyOutDir: true,
  },
})
