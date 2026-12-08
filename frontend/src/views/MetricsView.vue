<!-- MetricsView.vue —— 指标监控：请求/错误/LLM/工具/Token 时间序列，按时间窗与粒度聚合。 -->
<template>
  <div class="page">
    <div class="page-header">
      <div>
        <h2 class="page-title">指标监控</h2>
        <p class="page-desc">按时间窗聚合的请求 / 错误 / LLM 调用 / 工具调用 / Token / 延迟。</p>
      </div>
      <div class="header-controls">
        <el-select v-model="windowMinutes" style="width: 130px">
          <el-option label="近 15 分钟" :value="15" />
          <el-option label="近 1 小时" :value="60" />
          <el-option label="近 6 小时" :value="360" />
          <el-option label="近 24 小时" :value="1440" />
        </el-select>
        <el-select v-model="bucketMinutes" style="width: 130px">
          <el-option label="1 分钟粒度" :value="1" />
          <el-option label="5 分钟粒度" :value="5" />
          <el-option label="15 分钟粒度" :value="15" />
          <el-option label="1 小时粒度" :value="60" />
        </el-select>
        <el-button type="primary" @click="load" :loading="loading">查询</el-button>
      </div>
    </div>

    <!-- 汇总条 -->
    <div class="stat-grid">
      <div class="stat-card"><div class="stat-label">总请求</div><div class="stat-value">{{ totals.requests }}</div></div>
      <div class="stat-card danger"><div class="stat-label">总错误</div><div class="stat-value" style="color: var(--el-color-danger)">{{ totals.errors }}</div></div>
      <div class="stat-card"><div class="stat-label">LLM 调用</div><div class="stat-value">{{ totals.llm }}</div></div>
      <div class="stat-card"><div class="stat-label">工具调用</div><div class="stat-value">{{ totals.tool }}</div></div>
      <div class="stat-card"><div class="stat-label">Token</div><div class="stat-value">{{ totals.tokens }}</div></div>
      <div class="stat-card"><div class="stat-label">平均延迟</div><div class="stat-value">{{ totals.latency }}<span class="unit">ms</span></div></div>
    </div>

    <!-- 时间序列 -->
    <el-card class="panel" shadow="never">
      <div class="panel-title">请求 / 错误 时间序列</div>
      <div v-if="points.length" class="line-chart">
        <div v-for="p in points" :key="p.ts" class="line-col" :title="tooltip(p)">
          <div class="line-area">
            <div class="line-dot" :class="{ err: p.errors > 0 }" :style="{ bottom: dotBottom(p.requests) }" />
          </div>
          <div class="line-x">{{ p.ts.slice(11, 16) }}</div>
        </div>
      </div>
      <el-empty v-else description="暂无数据" :image-size="80" />
    </el-card>

    <el-card class="panel" shadow="never">
      <div class="panel-title">Token 消耗序列</div>
      <div v-if="points.length" class="line-chart">
        <div v-for="p in points" :key="p.ts" class="line-col" :title="tooltip(p)">
          <div class="line-area">
            <div class="line-dot tok" :style="{ bottom: tokBottom(p.prompt_tokens + p.completion_tokens) }" />
          </div>
          <div class="line-x">{{ p.ts.slice(11, 16) }}</div>
        </div>
      </div>
      <el-empty v-else description="暂无数据" :image-size="80" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { getMetrics, type MetricPoint } from '@/api/observability'

const windowMinutes = ref(60)
const bucketMinutes = ref(5)
const points = ref<MetricPoint[]>([])
const loading = ref(false)

const totals = computed(() => {
  const p = points.value
  return {
    requests: p.reduce((a, x) => a + x.requests, 0),
    errors: p.reduce((a, x) => a + x.errors, 0),
    llm: p.reduce((a, x) => a + x.llm_calls, 0),
    tool: p.reduce((a, x) => a + x.tool_calls, 0),
    tokens: p.reduce((a, x) => a + x.prompt_tokens + x.completion_tokens, 0),
    latency: p.length ? Math.round(p.reduce((a, x) => a + x.avg_latency_ms, 0) / p.length) : 0,
  }
})

const maxReq = computed(() => Math.max(1, ...points.value.map((p) => p.requests)))
const maxTok = computed(() => Math.max(1, ...points.value.map((p) => p.prompt_tokens + p.completion_tokens)))
function dotBottom(v: number) {
  return Math.round((v / maxReq.value) * 120) + 'px'
}
function tokBottom(v: number) {
  return Math.round((v / maxTok.value) * 120) + 'px'
}
function tooltip(p: MetricPoint) {
  return `${p.ts} · 请求 ${p.requests} / 错误 ${p.errors} / LLM ${p.llm_calls} / 工具 ${p.tool_calls} / Token ${p.prompt_tokens + p.completion_tokens} / 延迟 ${p.avg_latency_ms}ms`
}

async function load() {
  loading.value = true
  try {
    const m = await getMetrics(windowMinutes.value, bucketMinutes.value)
    points.value = m.points ?? []
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

// 时间窗变化时自动重新查询
watch([windowMinutes, bucketMinutes], load)
onMounted(load)
</script>

<style scoped>
.page-header { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 16px; }
.page-title { margin: 0; }
.page-desc { margin: 4px 0 0; color: var(--el-text-color-secondary); font-size: 13px; }
.header-controls { display: flex; gap: 10px; align-items: center; }
.stat-grid { display: grid; grid-template-columns: repeat(6, 1fr); gap: 12px; margin-bottom: 16px; }
.stat-card { background: #fff; border: 1px solid #eef1f6; border-radius: 10px; padding: 12px 14px; }
.stat-card.danger { border-color: #f5d3d3; background: #fdf8f8; }
.stat-label { font-size: 12px; color: var(--el-text-color-secondary); }
.stat-value { font-size: 22px; font-weight: 700; margin: 2px 0; }
.unit { font-size: 13px; font-weight: 400; color: var(--el-text-color-secondary); margin-left: 2px; }
.panel { border-radius: 10px; margin-bottom: 16px; }
.panel :deep(.el-card__body) { padding: 16px; }
.panel-title { font-size: 15px; font-weight: 600; margin-bottom: 12px; }
.line-chart { display: flex; align-items: flex-end; gap: 2px; height: 160px; overflow-x: auto; padding-top: 6px; }
.line-col { flex: 1; min-width: 22px; display: flex; flex-direction: column; align-items: center; height: 100%; }
.line-area { position: relative; width: 100%; height: 130px; flex: 1; }
.line-dot { position: absolute; left: 50%; transform: translateX(-50%); width: 8px; height: 8px; border-radius: 50%; background: var(--el-color-primary); }
.line-dot.err { background: var(--el-color-danger); }
.line-dot.tok { background: var(--el-color-warning); }
.line-x { font-size: 10px; color: var(--el-text-color-secondary); margin-top: 4px; white-space: nowrap; }
</style>
