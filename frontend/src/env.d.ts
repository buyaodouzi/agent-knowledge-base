/// <reference types="vite/client" />

// env.d.ts —— 前端类型声明入口，解决 TS 不认识 .vue 单文件组件与 Vite 客户端类型的问题。
// 缺这个文件时，main.ts 里的 import App from './App.vue' 会报：
//   Cannot find module './App.vue' or its corresponding type declarations.

declare module '*.vue' {
  import type { DefineComponent } from 'vue'

  const component: DefineComponent<Record<string, unknown>, Record<string, unknown>, unknown>
  export default component
}
