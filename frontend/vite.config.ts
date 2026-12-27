import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    // 保留浏览器访问的 Host，让 FastAPI 能正确校验请求来源。
    proxy: { '/api': { target: 'http://127.0.0.1:8000', changeOrigin: false } },
  },
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
})
