<!-- KnowledgeGraphView.vue —— 知识图谱：对接 /knowledge-graph，真实节点/边 + 聚类画布。 -->
<template>
  <div class="page">
    <div class="page-header">
      <div>
        <h2 class="page-title">知识图谱</h2>
        <p class="page-desc">以部门主题聚类，探索知识页、来源文档与业务关系。</p>
      </div>
      <el-button @click="load" :loading="loading">刷新</el-button>
    </div>

    <!-- 概览 -->
    <div class="stat-grid">
      <div v-for="s in stats" :key="s.label" class="stat-card">
        <div class="stat-icon" :style="{ color: s.color, background: s.bg }"><el-icon><component :is="s.icon" /></el-icon></div>
        <div>
          <div class="stat-value" :style="{ color: s.color }">{{ s.value }}</div>
          <div class="stat-label">{{ s.label }}</div>
        </div>
      </div>
    </div>

    <el-card class="panel" shadow="never">
      <div class="legend">
        <span class="legend-item"><span class="dot dot-topic" />主题</span>
        <span class="legend-item"><span class="dot dot-page" />知识页</span>
        <span class="legend-item"><span class="dot dot-source" />来源文档</span>
      </div>

      <el-empty v-if="!loading && !graph?.nodes.length" description="暂无图谱数据，导入并处理文档后自动生成" :image-size="100" />

      <div v-if="graph && graph.nodes.length" class="canvas-wrap">
        <svg :viewBox="`0 0 900 ${svgHeight}`" class="canvas">
          <line
            v-for="e in visibleEdges" :key="e.key"
            :x1="e.x1" :y1="e.y1" :x2="e.x2" :y2="e.y2"
            stroke="#c6d2e0" stroke-width="0.8" stroke-opacity="0.6"
          />
          <g v-for="n in positioned" :key="n.node_key">
            <circle :cx="n.x" :cy="n.y" :r="n.r" :fill="n.fill" :stroke="n.stroke" stroke-width="1.2" />
            <text :x="n.x" :y="n.y + 4" text-anchor="middle" :fill="n.textFill" :font-size="n.fontSize">{{ n.shortLabel }}</text>
          </g>
        </svg>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Share, Connection, Reading, Document } from '@element-plus/icons-vue'
import { getKnowledgeGraph, type GraphData, type GraphNodeItem } from '@/api/admin'

const graph = ref<GraphData | null>(null)
const loading = ref(false)

const stats = computed(() => [
  { label: '图谱节点', value: graph.value?.overview.node_count ?? 0, icon: Share, color: 'var(--el-color-primary)', bg: 'var(--el-color-primary-light-9)' },
  { label: '图谱边', value: graph.value?.overview.edge_count ?? 0, icon: Connection, color: 'var(--el-color-success)', bg: '#f0faeb' },
  { label: '知识页节点', value: graph.value?.overview.knowledge_page_node_count ?? 0, icon: Reading, color: 'var(--el-color-warning)', bg: '#fdf7e6' },
  { label: '来源文档节点', value: graph.value?.overview.source_node_count ?? 0, icon: Document, color: 'var(--el-text-color-secondary)', bg: '#f4f5f7' },
])

interface Pos { x: number; y: number; node: GraphNodeItem }

const positions = computed<Map<string, Pos>>(() => {
  const m = new Map<string, Pos>()
  if (!graph.value) return m
  const byCluster = new Map<string, GraphNodeItem[]>()
  for (const n of graph.value.nodes) {
    const c = n.cluster || '未分类'
    if (!byCluster.has(c)) byCluster.set(c, [])
    byCluster.get(c)!.push(n)
  }
  const keys = [...byCluster.keys()]
  const colW = 900 / Math.max(keys.length, 1)
  keys.forEach((k, ci) => {
    const cx = colW * ci + colW / 2
    const list = byCluster.get(k)!
    const topics = list.filter((n) => n.node_type === 'topic')
    const pages = list.filter((n) => n.node_type === 'knowledge_page')
    const sources = list.filter((n) => n.node_type === 'doc_source')
    let ty = 70
    for (const t of topics) {
      m.set(t.node_key, { x: cx, y: ty, node: t })
      ty += 90
    }
    pages.forEach((p, i) => m.set(p.node_key, { x: cx - 80, y: 130 + i * 60, node: p }))
    sources.forEach((s, i) => m.set(s.node_key, { x: cx + 80, y: 130 + i * 60, node: s }))
  })
  return m
})

interface PositionedNode { node_key: string; x: number; y: number; r: number; fill: string; stroke: string; textFill: string; fontSize: number; shortLabel: string }

const positioned = computed<PositionedNode[]>(() => {
  const out: PositionedNode[] = []
  for (const [key, p] of positions.value) {
    const isTopic = p.node.node_type === 'topic'
    out.push({
      node_key: key,
      x: p.x,
      y: p.y,
      r: isTopic ? 24 : 14,
      fill: isTopic ? '#fff4d6' : p.node.node_type === 'knowledge_page' ? '#eaf7ef' : '#eef4ff',
      stroke: isTopic ? '#e6b84d' : p.node.node_type === 'knowledge_page' ? '#7fd6b0' : '#8fb4e8',
      textFill: isTopic ? '#8a5a00' : '#5a6b7a',
      fontSize: isTopic ? 12 : 9,
      shortLabel: p.node.label.length > 8 ? p.node.label.slice(0, 8) + '…' : p.node.label,
    })
  }
  return out
})

interface VisEdge { key: string; x1: number; y1: number; x2: number; y2: number }

const visibleEdges = computed<VisEdge[]>(() => {
  if (!graph.value) return []
  const out: VisEdge[] = []
  for (const e of graph.value.edges) {
    const a = positions.value.get(e.source_key)
    const b = positions.value.get(e.target_key)
    if (a && b) out.push({ key: e.source_key + '-' + e.target_key, x1: a.x, y1: a.y, x2: b.x, y2: b.y })
  }
  return out
})

const svgHeight = computed(() => {
  let maxY = 120
  for (const p of positioned.value) maxY = Math.max(maxY, p.y + 40)
  return maxY
})

async function load() {
  loading.value = true
  try {
    graph.value = await getKnowledgeGraph()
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
.page-title { margin: 0 0 4px; }
.page-desc { margin: 0; color: var(--el-text-color-secondary); font-size: 13px; }
.stat-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 16px; }
.stat-card { display: flex; align-items: center; gap: 12px; background: #fff; border-radius: 10px; padding: 14px 18px; }
.stat-icon { width: 40px; height: 40px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 20px; }
.stat-value { font-size: 22px; font-weight: 600; }
.stat-label { font-size: 13px; color: var(--el-text-color-secondary); margin-top: 2px; }
.panel { border-radius: 10px; }
.panel :deep(.el-card__body) { padding: 14px; }
.legend { display: flex; gap: 16px; margin-bottom: 8px; }
.legend-item { display: flex; align-items: center; gap: 5px; font-size: 12px; color: var(--el-text-color-secondary); }
.dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
.dot-topic { background: #e6b84d; } .dot-page { background: #7fd6b0; } .dot-source { background: #8fb4e8; }
.canvas-wrap { border: 1px solid #eef1f6; border-radius: 10px; background: #fbfcfe; }
.canvas { width: 100%; }
</style>
