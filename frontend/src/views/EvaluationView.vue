<!-- EvaluationView.vue —— 评估与优化（问答质量控制台）：对接 /evaluation/latest。 -->
<template>
  <div class="page">
    <div class="page-header">
      <div>
        <div class="title-row">
          <h2 class="page-title">问答质量控制台</h2>
          <el-tag size="small" type="success" effect="plain">报告已校验</el-tag>
        </div>
        <p class="page-desc">可复现题库 · 七维评估器 · 基线回归控制。</p>
      </div>
      <div class="header-actions">
        <el-button type="primary" :loading="running" @click="onRun">触发评测</el-button>
        <el-button @click="load" :loading="loading">刷新</el-button>
      </div>
    </div>

    <el-empty v-if="!latest && !loading" description="暂无评估报告" :image-size="100" />

    <template v-if="latest">
      <div class="overview">
        <!-- 质量总分 -->
        <el-card class="panel score-panel" shadow="never">
          <div class="panel-title">质量总分</div>
          <div class="panel-sub">当前知识问答质量</div>
          <div class="gauge-wrap">
            <svg viewBox="0 0 160 160" class="gauge">
              <circle cx="80" cy="80" r="64" fill="none" stroke="#eef1f6" stroke-width="10" />
              <circle cx="80" cy="80" r="64" fill="none" stroke="#f5cf68" stroke-width="10" stroke-linecap="round" :stroke-dasharray="circumference" :stroke-dashoffset="scoreOffset" />
            </svg>
            <div class="gauge-center">
              <div class="gauge-score">{{ latest.score }}</div>
              <div class="gauge-label">质量指数</div>
            </div>
          </div>
          <div class="score-foot">
            <span class="dot dot-emerald" /> 生产就绪
            <span class="muted">目标线 90 · 当前高出 {{ (latest.score - 90).toFixed(1) }} 分</span>
          </div>
        </el-card>

        <!-- 本轮评估概览 -->
        <el-card class="panel" shadow="never">
          <div class="panel-title">本轮评估概览</div>
          <div class="eval-grid">
            <div class="eval-cell">
              <div class="muted">用例通过率</div>
              <div class="eval-value">{{ Math.round((latest.case_pass / latest.case_total) * 100) }}<span class="unit">%</span></div>
              <div class="muted">{{ latest.case_pass }} / {{ latest.case_total }} 题全项通过</div>
            </div>
            <div class="eval-cell">
              <div class="muted">满分指标</div>
              <div class="eval-value">{{ latest.full_score_metrics }}<span class="unit">/7</span></div>
              <div class="muted">保持项未发生回归</div>
            </div>
            <div class="eval-cell warn">
              <div class="muted">待诊断用例</div>
              <div class="eval-value">{{ latest.pending_diagnosis }}</div>
              <div class="muted">点击指标查看失败原因</div>
            </div>
            <div class="eval-cell">
              <div class="muted">评估耗时</div>
              <div class="eval-value">{{ latest.latency_ms }}<span class="unit">ms</span></div>
              <div class="muted">串行可复现执行</div>
            </div>
          </div>
        </el-card>

        <!-- 首要改进目标 -->
        <el-card class="panel improve-panel" shadow="never">
          <div class="panel-title">首要改进目标</div>
          <template v-if="riskMetric">
            <div class="improve-value">{{ riskMetric.value }}<span class="unit">%</span> <span class="improve-label">{{ riskMetric.name }}</span></div>
            <div class="muted">{{ riskMetric.desc }}</div>
            <div class="improve-bar">
              <div class="improve-track"><div class="improve-fill" :style="{ width: riskMetric.value + '%' }" /></div>
              <div class="improve-target"><span>当前</span><span>目标 90%</span></div>
            </div>
            <div class="improve-nums">
              <div><div class="num">{{ failCount }}</div><div class="muted">个失败用例</div></div>
              <div><div class="num">{{ Math.max(0, Math.round(90 - riskMetric.value)) }}</div><div class="muted">分差距</div></div>
            </div>
          </template>
          <el-button type="primary" plain class="improve-btn" @click="openCases">定位问题用例 →</el-button>
        </el-card>
      </div>

      <!-- 七维质量指标矩阵 -->
      <el-card class="panel metric-panel" shadow="never">
        <div class="panel-title">七维质量指标矩阵</div>
        <div class="panel-sub">点击任一指标，下钻查看该指标适用的真实题目与失败原因</div>
        <div class="metric-grid">
          <div v-for="(m, i) in latest.metrics" :key="m.code" :class="['metric-card', m.tone]" style="cursor: pointer" @click="openCases()">
            <div class="metric-head">
              <span class="metric-code">{{ String(i + 1).padStart(2, '0') }}</span>
              <el-tag size="small" :type="m.tone === 'risk' ? 'danger' : m.tag === '健康' ? 'warning' : 'success'" effect="plain">{{ m.tag }}</el-tag>
            </div>
            <div class="metric-name">{{ m.name }}</div>
            <div class="metric-desc">{{ m.desc }}</div>
            <div class="metric-score" :style="{ color: m.tone === 'risk' ? 'var(--el-color-danger)' : 'var(--el-color-success)' }">{{ m.value }}<span class="unit">%</span></div>
            <div class="metric-track"><div class="metric-fill" :style="{ width: m.value + '%', background: m.tone === 'risk' ? 'var(--el-color-danger)' : 'var(--el-color-success)' }" /></div>
          </div>
        </div>
      </el-card>
    </template>

    <!-- 用例诊断 -->
    <el-dialog v-model="caseVisible" title="用例诊断" width="640px">
      <div class="section-title">失败用例（{{ failCases.length }} 例）</div>
      <div v-if="failCases.length" class="case-list">
        <div v-for="c in failCases" :key="c.question_code" class="case-item">
          <div class="case-item-head">
            <span class="case-id">用例 {{ c.question_code }}</span>
            <el-tag size="small" type="danger" effect="plain">失败</el-tag>
          </div>
          <div class="case-q">{{ c.question }}</div>
          <div class="case-detail"><span class="muted">命中页：</span>{{ c.hit_page || '—' }} <span class="muted">｜ 期望：</span>{{ c.expected_page || '—' }}</div>
        </div>
      </div>
      <el-empty v-else description="无失败用例，全部通过" :image-size="80" />
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { getEvaluationLatest, runEvaluation, type EvalLatest } from '@/api/admin'

const latest = ref<EvalLatest | null>(null)
const loading = ref(false)
const running = ref(false)
const caseVisible = ref(false)

const circumference = 2 * Math.PI * 64
const scoreOffset = computed(() => circumference * (1 - (latest.value?.score ?? 0) / 100))

const riskMetric = computed(() => latest.value?.metrics.find((m) => m.tone === 'risk') ?? null)
const failCases = computed(() => latest.value?.cases.filter((c) => !c.passed) ?? [])
const failCount = computed(() => failCases.value.length)

function openCases() {
  caseVisible.value = true
}

async function load() {
  loading.value = true
  try {
    latest.value = await getEvaluationLatest()
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

async function onRun() {
  running.value = true
  try {
    const result = await runEvaluation()
    ElMessage.success(
      `评测完成：总分 ${result.score}，通过 ${result.case_pass}/${result.case_total} 题，耗时 ${result.latency_ms}ms`,
    )
    await load()
  } catch {
    /* 拦截器已提示 */
  } finally {
    running.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.page-header { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 16px; }
.header-actions { display: flex; gap: 8px; flex-shrink: 0; }
.title-row { display: flex; align-items: center; gap: 8px; }
.page-title { margin: 0; }
.page-desc { margin: 4px 0 0; color: var(--el-text-color-secondary); font-size: 13px; }
.overview { display: grid; grid-template-columns: 1fr 1.2fr 1fr; gap: 16px; margin-bottom: 16px; }
.panel { border-radius: 10px; }
.panel :deep(.el-card__body) { padding: 16px; }
.panel-title { font-size: 15px; font-weight: 600; margin-bottom: 4px; }
.panel-sub { font-size: 13px; color: var(--el-text-color-secondary); }
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
.dot { display: inline-block; width: 6px; height: 6px; border-radius: 50%; }
.dot-emerald { background: var(--el-color-success); }
.gauge-wrap { position: relative; width: 170px; height: 170px; margin: 12px auto; }
.gauge { width: 100%; height: 100%; transform: rotate(-90deg); }
.gauge-center { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; }
.gauge-score { font-size: 30px; font-weight: 700; color: var(--el-color-warning); }
.gauge-label { font-size: 12px; color: var(--el-text-color-secondary); }
.score-foot { display: flex; align-items: center; gap: 6px; font-size: 12px; color: var(--el-color-success); justify-content: center; }
.score-foot .muted { margin-left: 6px; }
.eval-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 12px; }
.eval-cell { border: 1px solid #eef1f6; border-radius: 10px; padding: 10px 12px; }
.eval-cell.warn { border-color: #f5d3d3; background: #fdf7f7; }
.eval-value { font-size: 24px; font-weight: 600; color: var(--el-text-color-primary); margin: 2px 0; }
.unit { font-size: 14px; font-weight: 400; color: var(--el-text-color-secondary); margin-left: 2px; }
.improve-value { font-size: 30px; font-weight: 700; color: var(--el-color-warning); margin: 10px 0 2px; }
.improve-label { font-size: 14px; font-weight: 500; color: var(--el-text-color-primary); }
.improve-bar { margin-top: 10px; }
.improve-track { height: 8px; border-radius: 999px; background: #f2f5f9; overflow: hidden; }
.improve-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #f5cf68, #e6b84d); }
.improve-target { display: flex; justify-content: space-between; margin-top: 4px; }
.improve-nums { display: flex; gap: 24px; margin: 12px 0; }
.num { font-size: 20px; font-weight: 600; color: var(--el-text-color-primary); }
.improve-btn { width: 100%; }
.metric-panel { margin-bottom: 16px; }
.metric-grid { display: grid; grid-template-columns: repeat(7, 1fr); gap: 10px; margin-top: 12px; }
.metric-card { border: 1px solid #eef1f6; border-radius: 10px; padding: 10px; }
.metric-card.risk { border-color: #f5d3d3; background: #fdf7f7; }
.metric-card.good { background: #fbfdf8; }
.metric-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 6px; }
.metric-code { font-size: 12px; color: var(--el-text-color-placeholder); }
.metric-name { font-size: 13px; font-weight: 600; color: var(--el-text-color-primary); }
.metric-desc { font-size: 11px; color: var(--el-text-color-secondary); margin: 4px 0 8px; min-height: 30px; }
.metric-score { font-size: 22px; font-weight: 600; }
.metric-track { height: 4px; border-radius: 999px; background: #f2f5f9; overflow: hidden; margin-top: 6px; }
.metric-fill { height: 100%; border-radius: 999px; }
.section-title { font-size: 13px; font-weight: 600; margin-bottom: 8px; }
.case-list { display: flex; flex-direction: column; gap: 8px; }
.case-item { border: 1px solid #eef1f6; border-radius: 10px; padding: 10px 12px; }
.case-item-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 6px; }
.case-id { font-size: 12px; color: var(--el-text-color-secondary); }
.case-q { font-size: 13px; color: var(--el-text-color-primary); margin-bottom: 4px; }
.case-detail { font-size: 12px; color: var(--el-text-color-regular); }
</style>
