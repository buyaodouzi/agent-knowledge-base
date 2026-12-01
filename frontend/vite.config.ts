// vite.config.ts —— Vite 构建与开发服务器配置：注册 Vue 插件、配置 @ 别名与 /api 代理。
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { fileURLToPath, URL } from 'node:url'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
  server: {
    port: 5173,
    // 前端请求 /api/** 时由 Vite 代理到本地后端，规避浏览器跨域问题
    proxy: {
      '/api': { target: 'http://127.0.0.1:8001', changeOrigin: true },
    },
  },
})