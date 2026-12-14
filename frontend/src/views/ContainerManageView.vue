<!-- ContainerManageView.vue —— 容器管理：助手平台每用户容器组（查看状态 + 唤醒/休眠/重启/删除）。 -->
<template>
  <div class="page">
    <div class="page-header">
      <div>
        <h2 class="page-title">容器管理</h2>
        <p class="page-desc">管理助手平台「单用户单容器」模型下的用户容器组（Pod + 数据卷）。</p>
      </div>
      <el-button @click="load" :loading="loading">
        <el-icon style="margin-right: 4px"><Refresh /></el-icon>刷新
      </el-button>
    </div>

    <!-- 未接入集群降级提示 -->
    <el-alert
      v-if="!connected"
      type="warning"
      :closable="false"
      show-icon
      class="degrade-alert"
      :title="'未接入 K8s 集群'"
      :description="detail || '当前助手平台尚未切换到 K8s 单用户单容器模型，容器管理暂不可用。'"
    />

    <el-card class="panel" shadow="never">
      <el-table :data="instances" size="small" v-loading="loading">
        <el-table-column prop="user_id" label="用户 ID" width="90" />
        <el-table-column prop="name" label="容器组" min-width="130">
          <template #default="{ row }">
            <span class="mono">{{ row.name }}</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="110">
          <template #default="{ row }">
            <el-tag :type="phaseType(row.phase)" size="small" effect="plain">{{ phaseLabel(row.phase) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="副本" width="90" align="center">
          <template #default="{ row }">{{ row.ready_replicas }}/{{ row.replicas }}</template>
        </el-table-column>
        <el-table-column label="镜像" min-width="160">
          <template #default="{ row }">
            <span class="mono dim">{{ row.image || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="数据卷（PVC）" min-width="150">
          <template #default="{ row }">
            <span class="mono dim">{{ row.pvc?.name || '-' }}</span>
            <el-tag size="small" type="info" effect="plain" style="margin-left: 6px">{{ row.pvc?.phase || 'Absent' }}</el-tag>
            <span v-if="row.pvc?.capacity" class="dim" style="margin-left: 6px">{{ row.pvc.capacity }}</span>
          </template>
        </el-table-column>
        <el-table-column label="创建时间" width="170">
          <template #default="{ row }">{{ fmtTime(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="250" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="act(row, 'wake')">唤醒</el-button>
            <el-button size="small" @click="act(row, 'sleep')">休眠</el-button>
            <el-button size="small" @click="act(row, 'restart')">重启</el-button>
            <el-button size="small" type="danger" plain @click="openDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!instances.length && !loading && connected" description="暂无用户容器组" :image-size="80" />
    </el-card>

    <!-- 删除确认（PVC 二次确认，默认保留） -->
    <el-dialog v-model="deleteVisible" title="删除容器组" width="440px">
      <p class="delete-text">
        确定删除容器组 <span class="mono">{{ deleteTarget?.name }}</span> 吗？
      </p>
      <el-checkbox v-model="deletePvc">同时删除持久化数据卷（PVC）</el-checkbox>
      <p class="delete-hint">
        不勾选则保留数据卷，用户下次唤醒时可继续使用原有数据；删除容器组本身不可恢复。
      </p>
      <template #footer>
        <el-button @click="deleteVisible = false">取消</el-button>
        <el-button type="danger" :loading="deleting" @click="confirmDelete">确认删除</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'
import {
  deleteContainer,
  listContainers,
  restartContainer,
  sleepContainer,
  wakeContainer,
  type ContainerInstance,
} from '@/api/container'

const instances = ref<ContainerInstance[]>([])
const loading = ref(false)
const connected = ref(true)
const detail = ref<string | null>(null)

const deleteVisible = ref(false)
const deleteTarget = ref<ContainerInstance | null>(null)
const deletePvc = ref(false)
const deleting = ref(false)

const phaseMap: Record<string, string> = {
  Running: '运行中',
  Ready: '就绪',
  Pending: '启动中',
  Sleeping: '已休眠',
  Succeeded: '已完成',
  Failed: '失败',
  CrashLoopBackOff: '异常',
  Unknown: '未知',
}
function phaseLabel(p: string) {
  return phaseMap[p] ?? p
}
function phaseType(p: string): 'success' | 'warning' | 'info' | 'danger' {
  if (p === 'Running' || p === 'Ready' || p === 'Succeeded') return 'success'
  if (p === 'Pending') return 'warning'
  if (p === 'Failed' || p === 'CrashLoopBackOff') return 'danger'
  return 'info'
}

function fmtTime(t: string | null) {
  return t ? t.replace('T', ' ').slice(0, 19) : '-'
}

async function load() {
  loading.value = true
  try {
    const res = await listContainers()
    connected.value = res.connected
    detail.value = res.detail
    instances.value = res.instances
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

const actionLabel: Record<string, string> = {
  wake: '唤醒',
  sleep: '休眠',
  restart: '重启',
}

async function act(row: ContainerInstance, action: 'wake' | 'sleep' | 'restart') {
  const label = actionLabel[action]
  if (action === 'sleep') {
    try {
      await ElMessageBox.confirm(
        `确定休眠容器组 ${row.name} 吗？休眠后该用户会话将冷启动（首次请求稍慢），数据卷保留。`,
        '休眠确认',
        { type: 'warning', confirmButtonText: '确认休眠' },
      )
    } catch {
      return
    }
  }
  try {
    const fn = action === 'wake' ? wakeContainer : action === 'sleep' ? sleepContainer : restartContainer
    const res = await fn(row.user_id)
    if (res.connected) {
      ElMessage.success(`${label}操作已提交`)
      load()
    } else {
      ElMessage.error(res.detail || `${label}失败`)
    }
  } catch {
    /* 拦截器已提示 */
  }
}

function openDelete(row: ContainerInstance) {
  deleteTarget.value = row
  deletePvc.value = false
  deleteVisible.value = true
}

async function confirmDelete() {
  if (!deleteTarget.value) return
  deleting.value = true
  try {
    const res = await deleteContainer(deleteTarget.value.user_id, deletePvc.value)
    if (res.connected) {
      ElMessage.success(deletePvc.value ? '已删除容器组及数据卷' : '已删除容器组（数据卷已保留）')
      deleteVisible.value = false
      load()
    } else {
      ElMessage.error(res.detail || '删除失败')
    }
  } catch {
    /* 拦截器已提示 */
  } finally {
    deleting.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.page-header { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 16px; }
.page-title { margin: 0; }
.page-desc { margin: 4px 0 0; color: var(--el-text-color-secondary); font-size: 13px; }
.panel { border-radius: 10px; }
.panel :deep(.el-card__body) { padding: 16px; }
.degrade-alert { margin-bottom: 16px; }
.mono { font-family: monospace; font-size: 12px; }
.dim { color: var(--el-text-color-secondary); }
.delete-text { margin: 0 0 12px; }
.delete-hint { margin: 12px 0 0; font-size: 12px; color: var(--el-text-color-secondary); }
</style>
