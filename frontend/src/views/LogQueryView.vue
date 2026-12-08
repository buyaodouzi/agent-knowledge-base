<!-- LogQueryView.vue —— 日志查询：按级别/服务/关键字/trace_id 过滤结构化日志。 -->
<template>
  <div class="page">
    <div class="page-header">
      <div>
        <h2 class="page-title">日志查询</h2>
        <p class="page-desc">AI-Platform 埋点上报的结构化运行日志（按时间倒序）。</p>
      </div>
      <el-button @click="load" :loading="loading">
        <el-icon style="margin-right: 4px"><Refresh /></el-icon>刷新
      </el-button>
    </div>

    <el-card class="panel filter-panel" shadow="never">
      <div class="filter-row">
        <el-select v-model="filterLevel" placeholder="级别" clearable style="width: 120px">
          <el-option label="debug" value="debug" />
          <el-option label="info" value="info" />
          <el-option label="warn" value="warn" />
          <el-option label="error" value="error" />
        </el-select>
        <el-input v-model="filterService" placeholder="服务" clearable style="width: 140px" @keyup.enter="load" />
        <el-input v-model="filterTraceId" placeholder="链路 ID" clearable style="width: 200px" @keyup.enter="load" />
        <el-input v-model="filterKeyword" placeholder="关键字" clearable style="width: 180px" @keyup.enter="load" />
        <el-button type="primary" @click="load">查询</el-button>
      </div>
    </el-card>

    <el-card class="panel" shadow="never">
      <el-table :data="logs" size="small" v-loading="loading">
        <el-table-column label="时间" width="170">
          <template #default="{ row }">{{ fmtTime(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="级别" width="80">
          <template #default="{ row }">
            <el-tag :type="levelType(row.level)" size="small" effect="plain">{{ row.level }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="service" label="服务" width="120" />
        <el-table-column label="链路 ID" min-width="140">
          <template #default="{ row }">
            <span v-if="row.trace_id" class="trace-id">{{ row.trace_id }}</span>
            <span v-else class="muted">—</span>
          </template>
        </el-table-column>
        <el-table-column prop="message" label="消息" min-width="260" />
        <el-table-column label="属性" min-width="180">
          <template #default="{ row }">
            <span v-if="row.attributes && Object.keys(row.attributes).length" class="attrs">
              <span v-for="(v, k) in row.attributes" :key="k" class="attr">{{ k }}={{ JSON.stringify(v) }}</span>
            </span>
            <span v-else class="muted">—</span>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!logs.length && !loading" description="暂无日志" :image-size="80" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { Refresh } from '@element-plus/icons-vue'
import { queryLogs, type TraceLogItem } from '@/api/observability'

const logs = ref<TraceLogItem[]>([])
const loading = ref(false)

const filterLevel = ref('')
const filterService = ref('')
const filterTraceId = ref('')
const filterKeyword = ref('')

function levelType(level: string) {
  if (level === 'error') return 'danger'
  if (level === 'warn') return 'warning'
  if (level === 'info') return 'success'
  return 'info'
}
function fmtTime(t: string) {
  return t ? t.replace('T', ' ').slice(0, 19) : ''
}

async function load() {
  loading.value = true
  try {
    const params: Record<string, string | number> = { limit: 200 }
    if (filterLevel.value) params.level = filterLevel.value
    if (filterService.value) params.service = filterService.value
    if (filterTraceId.value) params.trace_id = filterTraceId.value
    if (filterKeyword.value) params.keyword = filterKeyword.value
    logs.value = await queryLogs(params)
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.page-header { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 16px; }
.page-title { margin: 0; }
.page-desc { margin: 4px 0 0; color: var(--el-text-color-secondary); font-size: 13px; }
.panel { border-radius: 10px; margin-bottom: 16px; }
.panel :deep(.el-card__body) { padding: 16px; }
.filter-panel :deep(.el-card__body) { padding: 12px 16px; }
.filter-row { display: flex; gap: 10px; align-items: center; }
.trace-id { font-family: monospace; font-size: 12px; color: var(--el-color-primary); }
.muted { color: var(--el-text-color-placeholder); }
.attrs { display: inline-flex; gap: 4px; flex-wrap: wrap; }
.attr { font-size: 11px; color: var(--el-text-color-placeholder); background: #f7f8fa; padding: 1px 5px; border-radius: 4px; }
</style>
