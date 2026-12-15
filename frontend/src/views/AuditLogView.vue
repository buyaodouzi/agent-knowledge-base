<!-- AuditLogView.vue —— 审计日志查询：高危操作留痕（容器管理等），仅系统管理员可见。 -->
<template>
  <div class="page">
    <div class="page-header">
      <div>
        <h2 class="page-title">审计日志</h2>
        <p class="page-desc">查询高危操作留痕（容器唤醒/休眠/重启/删除等），仅系统管理员可见。</p>
      </div>
      <el-button @click="load" :loading="loading">
        <el-icon style="margin-right: 4px"><Refresh /></el-icon>刷新
      </el-button>
    </div>

    <!-- 筛选栏 -->
    <el-card class="filter-panel" shadow="never">
      <el-form :inline="true" @submit.prevent>
        <el-form-item label="操作类型">
          <el-input
            v-model="filters.action"
            placeholder="如 container."
            clearable
            style="width: 160px"
            @keyup.enter="search"
          />
        </el-form-item>
        <el-form-item label="操作人">
          <el-input
            v-model="filters.operator"
            placeholder="用户名"
            clearable
            style="width: 140px"
            @keyup.enter="search"
          />
        </el-form-item>
        <el-form-item label="操作对象">
          <el-input
            v-model="filters.target_user_id"
            placeholder="用户 ID"
            clearable
            style="width: 140px"
            @keyup.enter="search"
          />
        </el-form-item>
        <el-form-item label="时间范围">
          <el-date-picker
            v-model="dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            value-format="YYYY-MM-DD"
            style="width: 260px"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="search">
            <el-icon style="margin-right: 4px"><Search /></el-icon>查询
          </el-button>
          <el-button @click="reset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 结果表格 -->
    <el-card class="panel" shadow="never">
      <el-table :data="items" size="small" v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column label="操作人" width="130">
          <template #default="{ row }">
            <span v-if="row.operator_name">{{ row.operator_name }}</span>
            <el-tag v-else size="small" type="info" effect="plain">系统账号</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作类型" width="180">
          <template #default="{ row }">
            <el-tag size="small" :type="actionType(row.action)" effect="plain">
              {{ actionLabel(row.action) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作对象" width="120">
          <template #default="{ row }">
            <span class="mono">{{ row.target_user_id || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="detail" label="细节" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="dim">{{ row.detail || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作时间" width="170">
          <template #default="{ row }">{{ fmtTime(row.created_at) }}</template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!items.length && !loading" description="暂无审计日志" :image-size="80" />

      <div class="pager">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          @current-change="load"
          @size-change="onSizeChange"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { Refresh, Search } from '@element-plus/icons-vue'
import { listAuditLogs, type AuditLogItem } from '@/api/audit'

const items = ref<AuditLogItem[]>([])
const loading = ref(false)
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)

const filters = reactive({
  action: '',
  operator: '',
  target_user_id: '',
})
const dateRange = ref<[string, string] | null>(null)

const actionMap: Record<string, { label: string; type: 'success' | 'warning' | 'danger' | 'info' }> = {
  'container.wake': { label: '容器·唤醒', type: 'success' },
  'container.sleep': { label: '容器·休眠', type: 'warning' },
  'container.restart': { label: '容器·重启', type: 'warning' },
  'container.delete': { label: '容器·删除', type: 'danger' },
}

function actionLabel(action: string) {
  return actionMap[action]?.label ?? action
}
function actionType(action: string): 'success' | 'warning' | 'danger' | 'info' {
  return actionMap[action]?.type ?? 'info'
}

function fmtTime(t: string) {
  return t ? t.replace('T', ' ').slice(0, 19) : '-'
}

function buildParams() {
  const p: Record<string, unknown> = { page: page.value, page_size: pageSize.value }
  if (filters.action) p.action = filters.action
  if (filters.operator) p.operator = filters.operator
  if (filters.target_user_id) p.target_user_id = filters.target_user_id
  if (dateRange.value && dateRange.value.length === 2) {
    p.start = dateRange.value[0]
    p.end = dateRange.value[1]
  }
  return p
}

async function load() {
  loading.value = true
  try {
    const res = await listAuditLogs(buildParams())
    items.value = res.items
    total.value = res.total
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

function search() {
  page.value = 1
  load()
}

function reset() {
  filters.action = ''
  filters.operator = ''
  filters.target_user_id = ''
  dateRange.value = null
  page.value = 1
  load()
}

function onSizeChange() {
  page.value = 1
  load()
}

onMounted(load)
</script>

<style scoped>
.page-header { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 16px; }
.page-title { margin: 0; }
.page-desc { margin: 4px 0 0; color: var(--el-text-color-secondary); font-size: 13px; }
.filter-panel { border-radius: 10px; margin-bottom: 16px; }
.filter-panel :deep(.el-card__body) { padding: 16px 16px 0; }
.filter-panel :deep(.el-form-item) { margin-bottom: 16px; }
.panel { border-radius: 10px; }
.panel :deep(.el-card__body) { padding: 16px; }
.pager { display: flex; justify-content: flex-end; margin-top: 16px; }
.mono { font-family: monospace; font-size: 12px; }
.dim { color: var(--el-text-color-secondary); }
</style>
