<!-- MonitoringOverviewView.vue —— 监控总览：近 24h 请求/错误/token/延迟 + 按小时序列 + 服务/模型聚合。 -->
<template>
  <div class="page">
    <div class="page-header">
      <div>
        <h2 class="page-title">监控总览</h2>
        <p class="page-desc">近 24 小时调用概览 · 请求量 / 错误率 / Token 消耗 / 平均延迟。</p>
      </div>
      <el-button @click="load" :loading="loading">
        <el-icon style="margin-right: 4px"><Refresh /></el-icon>刷新
      </el-button>
    </div>

    <!-- 核心指标卡片 -->
    <div class="stat-grid">
      <div class="stat-card">
        <div class="stat-label">请求数</div>
        <div class="stat-value">{{ fmt(overview.request_count) }}</div>
        <div class="stat-sub">span 总数 {{ fmt(overview.span_count) }}</div>
      </div>
      <div class="stat-card danger">
        <div class="stat-label">错误数</div>
        <div class="stat-value" style="color: var(--el-color-danger)">{{ fmt(overview.error_count) }}</div>
        <div class="stat-sub">错误率 {{ errorRate }}%</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Token 消耗</div>
        <div class="stat-value">{{ fmt(overview.total_prompt_tokens + overview.total_completion_tokens) }}</div>
        <div class="stat-sub">输入 {{ fmt(overview.total_prompt_tokens) }} · 输出 {{ fmt(overview.total_completion_tokens) }}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">平均延迟</div>
        <div class="stat-value">{{ fmt(overview.avg_latency_ms) }}<span class="unit">ms</span></div>
        <div class="stat-sub">活跃用户 {{ fmt(overview.active_users) }} · 会话 {{ fmt(overview.active_conversations) }}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">LLM 调用</div>
        <div class="stat-value">{{ fmt(overview.llm_call_count) }}</div>
        <div class="stat-sub">工具调用 {{ fmt(overview.tool_call_count) }}</div>
      </div>
    </div>

    <!-- 小时趋势 -->
    <el-card class="panel" shadow="never">
      <div class="panel-title">小时请求趋势（近 24h）</div>
      <div v-if="hourly.length" class="bar-chart">
        <div v-for="p in hourly" :key="p.ts" class="bar-col" :title="`${p.ts} · ${p.count} 请求 / ${p.errors} 错误 / ${p.tokens} token`">
          <div class="bar-stack">
            <div class="bar bar-err" :style="{ height: barH(p.errors) }" />
            <div class="bar bar-ok" :style="{ height: barH(p.count - p.errors) }" />
          </div>
          <div class="bar-x">{{ p.ts.slice(11, 13) }}时</div>
        </div>
      </div>
      <el-empty v-else description="暂无数据" :image-size="80" />
    </el-card>

    <div class="two-col">
      <!-- 服务聚合 -->
      <el-card class="panel" shadow="never">
        <div class="panel-title">按服务</div>
        <el-table :data="overview.by_service" size="small">
          <el-table-column prop="service" label="服务" />
          <el-table-column prop="count" label="调用" width="80" align="right" />
          <el-table-column prop="tokens" label="Token" width="100" align="right" />
          <el-table-column label="平均延迟" width="110" align="right">
            <template #default="{ row }">{{ row.avg_latency_ms }}ms</template>
          </el-table-column>
        </el-table>
      </el-card>

      <!-- 模型聚合 -->
      <el-card class="panel" shadow="never">
        <div class="panel-title">按模型</div>
        <el-table :data="overview.by_model" size="small">
          <el-table-column prop="model" label="模型" />
          <el-table-column prop="count" label="调用" width="80" align="right" />
          <el-table-column prop="tokens" label="Token" width="100" align="right" />
        </el-table>
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Refresh } from '@element-plus/icons-vue'
import { getOverview, type Overview } from '@/api/observability'

const overview = ref<Overview>({
  request_count: 0, span_count: 0, error_count: 0,
  total_prompt_tokens: 0, total_completion_tokens: 0, avg_latency_ms: 0,
  active_users: 0, active_conversations: 0, llm_call_count: 0, tool_call_count: 0,
  hourly: [], by_service: [], by_model: [],
})
const loading = ref(false)

const hourly = computed(() => overview.value.hourly ?? [])
const errorRate = computed(() =>
  overview.value.request_count ? ((overview.value.error_count / overview.value.request_count) * 100).toFixed(1) : '0.0',
)

const maxHourly = computed(() => Math.max(1, ...hourly.value.map((p) => p.count)))
function barH(v: number) {
  return Math.max(v > 0 ? 2 : 0, Math.round((v / maxHourly.value) * 140)) + 'px'
}
function fmt(n: number) {
  return (n ?? 0).toLocaleString()
}

async function load() {
  loading.value = true
  try {
    overview.value = await getOverview()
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
.stat-grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin-bottom: 16px; }
.stat-card { background: #fff; border: 1px solid #eef1f6; border-radius: 10px; padding: 14px 16px; }
.stat-card.danger { border-color: #f5d3d3; background: #fdf8f8; }
.stat-label { font-size: 12px; color: var(--el-text-color-secondary); }
.stat-value { font-size: 26px; font-weight: 700; margin: 4px 0; }
.unit { font-size: 14px; font-weight: 400; color: var(--el-text-color-secondary); margin-left: 2px; }
.stat-sub { font-size: 12px; color: var(--el-text-color-secondary); }
.panel { border-radius: 10px; margin-bottom: 16px; }
.panel :deep(.el-card__body) { padding: 16px; }
.panel-title { font-size: 15px; font-weight: 600; margin-bottom: 12px; }
.bar-chart { display: flex; align-items: flex-end; gap: 4px; height: 180px; overflow-x: auto; padding-top: 10px; }
.bar-col { flex: 1; min-width: 24px; display: flex; flex-direction: column; align-items: center; justify-content: flex-end; height: 100%; }
.bar-stack { display: flex; flex-direction: column-reverse; align-items: center; width: 100%; height: 150px; justify-content: flex-end; }
.bar { width: 70%; border-radius: 3px 3px 0 0; }
.bar-ok { background: var(--el-color-primary); }
.bar-err { background: var(--el-color-danger); }
.bar-x { font-size: 10px; color: var(--el-text-color-secondary); margin-top: 4px; white-space: nowrap; }
.two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.two-col .panel { margin-bottom: 0; }
</style>
