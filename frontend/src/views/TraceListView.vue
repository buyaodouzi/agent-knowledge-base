<!-- TraceListView.vue —— 链路追踪：调用链列表 + 单条链路 span 瀑布详情。 -->
<template>
  <div class="page">
    <div class="page-header">
      <div>
        <h2 class="page-title">链路追踪</h2>
        <p class="page-desc">按调用链查看请求 → LLM → 工具 的全链路耗时与状态。</p>
      </div>
      <el-button @click="load" :loading="loading">
        <el-icon style="margin-right: 4px"><Refresh /></el-icon>刷新
      </el-button>
    </div>

    <!-- 筛选 -->
    <el-card class="panel filter-panel" shadow="never">
      <div class="filter-row">
        <el-input v-model="filterUsername" placeholder="用户名" clearable style="width: 160px" @keyup.enter="load" />
        <el-input v-model="filterConversationId" placeholder="会话 ID" clearable style="width: 140px" @keyup.enter="load" />
        <el-select v-model="filterStatus" placeholder="状态" clearable style="width: 120px">
          <el-option label="成功" value="ok" />
          <el-option label="失败" value="error" />
        </el-select>
        <el-button type="primary" @click="load">查询</el-button>
      </div>
    </el-card>

    <el-card class="panel" shadow="never">
      <el-table :data="traces" size="small" v-loading="loading" @row-click="openTrace" style="cursor: pointer">
        <el-table-column label="链路 ID" min-width="150">
          <template #default="{ row }">
            <span class="trace-id">{{ row.trace_id }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="名称" min-width="120" />
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.status === 'error' ? 'danger' : 'success'" size="small" effect="plain">
              {{ row.status === 'error' ? '失败' : '成功' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="start_time" label="开始时间" width="170">
          <template #default="{ row }">{{ fmtTime(row.start_time) }}</template>
        </el-table-column>
        <el-table-column label="耗时" width="90" align="right">
          <template #default="{ row }">{{ row.duration_ms }}ms</template>
        </el-table-column>
        <el-table-column prop="span_count" label="Span" width="70" align="right" />
        <el-table-column label="错误" width="70" align="right">
          <template #default="{ row }">
            <span :style="{ color: row.error_count ? 'var(--el-color-danger)' : 'inherit' }">{{ row.error_count }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="total_tokens" label="Token" width="90" align="right" />
        <el-table-column prop="username" label="用户" width="100" />
        <el-table-column prop="conversation_id" label="会话" width="80" align="right" />
        <el-table-column prop="model" label="模型" min-width="120" />
      </el-table>
      <el-empty v-if="!traces.length && !loading" description="暂无链路数据" :image-size="80" />
    </el-card>

    <!-- 单条链路详情 -->
    <el-drawer v-model="detailVisible" :title="`链路 ${currentTraceId}`" size="62%">
      <div class="trace-meta" v-if="traceDetail">
        <el-tag size="small" type="info" effect="plain">共 {{ traceDetail.spans.length }} 个 span</el-tag>
        <el-tag v-if="traceErrorCount" size="small" type="danger" effect="plain">{{ traceErrorCount }} 个失败</el-tag>
      </div>
      <div class="span-list" v-if="traceDetail">
        <div v-for="s in flattened" :key="s.id" class="span-row" :style="{ paddingLeft: s.depth * 22 + 'px' }">
          <div class="span-line">
            <span class="span-kind" :class="'k-' + s.kind">{{ kindLabel(s.kind) }}</span>
            <span class="span-name">{{ s.name }}</span>
            <el-tag v-if="s.status === 'error'" size="small" type="danger" effect="plain">失败</el-tag>
            <span class="span-dur">{{ s.duration_ms }}ms</span>
            <span v-if="s.model" class="span-model">{{ s.model }}</span>
            <span v-if="s.prompt_tokens || s.completion_tokens" class="span-tokens">{{ s.prompt_tokens }}/{{ s.completion_tokens }} tok</span>
          </div>
          <div v-if="s.attributes && Object.keys(s.attributes).length" class="span-attrs">
            <span v-for="(v, k) in s.attributes" :key="k" class="attr">{{ k }}={{ JSON.stringify(v) }}</span>
          </div>
        </div>
      </div>
      <el-empty v-else description="暂无详情" :image-size="80" />
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Refresh } from '@element-plus/icons-vue'
import { getTraceDetail, listTraces, type Span, type TraceDetail, type TraceSummary } from '@/api/observability'

const traces = ref<TraceSummary[]>([])
const loading = ref(false)
const detailVisible = ref(false)
const traceDetail = ref<TraceDetail | null>(null)
const currentTraceId = ref('')

const filterUsername = ref('')
const filterConversationId = ref('')
const filterStatus = ref('')

const traceErrorCount = computed(() => traceDetail.value?.spans.filter((s) => s.status === 'error').length ?? 0)

// 按 parent 关系拍平成带深度的列表（瀑布缩进）
interface FlatSpan extends Span { depth: number }
const flattened = computed<FlatSpan[]>(() => {
  const spans = traceDetail.value?.spans ?? []
  const byParent = new Map<string, Span[]>()
  const roots: Span[] = []
  for (const s of spans) {
    if (!s.parent_span_id) roots.push(s)
    else {
      const arr = byParent.get(s.parent_span_id) ?? []
      arr.push(s)
      byParent.set(s.parent_span_id, arr)
    }
  }
  const out: FlatSpan[] = []
  const walk = (list: Span[], depth: number) => {
    for (const s of list) {
      out.push({ ...s, depth })
      walk(byParent.get(s.span_id) ?? [], depth + 1)
    }
  }
  // 根按开始时间排序
  roots.sort((a, b) => a.start_time.localeCompare(b.start_time))
  walk(roots, 0)
  return out
})

const kindLabelMap: Record<string, string> = {
  request: '请求', llm: 'LLM', tool: '工具', retrieval: '检索', internal: '内部',
}
function kindLabel(kind: string) {
  return kindLabelMap[kind] ?? kind
}
function fmtTime(t: string) {
  return t ? t.replace('T', ' ').slice(0, 19) : ''
}

async function load() {
  loading.value = true
  try {
    const params: Record<string, string | number> = {}
    if (filterUsername.value) params.username = filterUsername.value
    if (filterConversationId.value) params.conversation_id = Number(filterConversationId.value)
    if (filterStatus.value) params.status = filterStatus.value
    traces.value = await listTraces(params)
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

async function openTrace(row: TraceSummary) {
  currentTraceId.value = row.trace_id
  detailVisible.value = true
  traceDetail.value = null
  try {
    traceDetail.value = await getTraceDetail(row.trace_id)
  } catch {
    /* 拦截器已提示 */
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
.trace-meta { display: flex; gap: 8px; margin-bottom: 12px; }
.span-list { display: flex; flex-direction: column; gap: 4px; }
.span-row { border: 1px solid #eef1f6; border-radius: 8px; padding: 8px 12px; }
.span-line { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.span-kind { font-size: 11px; padding: 1px 6px; border-radius: 4px; background: #f2f5f9; color: var(--el-text-color-regular); }
.span-kind.k-llm { background: #eef4ff; color: var(--el-color-primary); }
.span-kind.k-tool { background: #f0f9f1; color: var(--el-color-success); }
.span-kind.k-request { background: #f6f0ff; color: #7c5cd6; }
.span-kind.k-retrieval { background: #fff7e6; color: var(--el-color-warning); }
.span-name { font-weight: 600; font-size: 13px; }
.span-dur { font-size: 12px; color: var(--el-text-color-secondary); margin-left: auto; }
.span-model { font-size: 11px; color: var(--el-text-color-placeholder); }
.span-tokens { font-size: 11px; color: var(--el-text-color-secondary); }
.span-attrs { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 6px; }
.attr { font-size: 11px; color: var(--el-text-color-placeholder); background: #f7f8fa; padding: 2px 6px; border-radius: 4px; }
</style>
