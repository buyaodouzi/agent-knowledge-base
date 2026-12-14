// frontend/src/api/container.ts —— 容器管理：助手平台每用户容器组（列表 / 状态 / 唤醒休眠 / 重启 / 删除）。
import http from './http'

export interface InstancePvc {
  name: string
  phase: string
  capacity: string
}

export interface ContainerInstance {
  user_id: string
  name: string
  replicas: number
  ready_replicas: number
  phase: string
  image: string
  restarted_at: string | null
  pvc: InstancePvc
  created_at: string | null
}

export interface InstanceList {
  connected: boolean
  instances: ContainerInstance[]
  detail: string | null
}

export interface InstanceDetail {
  connected: boolean
  instance: ContainerInstance | null
  detail: string | null
}

export interface ActionResult {
  connected: boolean
  result: Record<string, unknown> | null
  detail: string | null
}

export function listContainers() {
  return http.get<InstanceList>('/containers').then((r) => r.data)
}

export function getContainer(userId: string) {
  return http.get<InstanceDetail>(`/containers/${userId}`).then((r) => r.data)
}

export function wakeContainer(userId: string) {
  return http.post<ActionResult>(`/containers/${userId}/wake`).then((r) => r.data)
}

export function sleepContainer(userId: string) {
  return http.post<ActionResult>(`/containers/${userId}/sleep`).then((r) => r.data)
}

export function restartContainer(userId: string) {
  return http.post<ActionResult>(`/containers/${userId}/restart`).then((r) => r.data)
}

export function deleteContainer(userId: string, deletePvc: boolean) {
  return http
    .delete<ActionResult>(`/containers/${userId}`, {
      params: { delete_pvc: deletePvc },
    })
    .then((r) => r.data)
}
