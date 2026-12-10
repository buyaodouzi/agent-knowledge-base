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

// 力导向布局（纯 TS，无第三方依赖）：库仑斥力 + 弹簧引力 + 向心力，
// 让关联紧密的节点自然聚拢、疏远的节点散开，替代原先按 cluster 分列的固定网格。
function forceLayout(
  nodes: GraphNodeItem[],
  edges: { source_key: string; target_key: string }[],
  width = 900,
  height = 520,
): Map<string, Pos> {
  const m = new Map<string, Pos>()
  // 环形初始位置（确定性，避免每次渲染抖动）
  nodes.forEach((n, i) => {
    const angle = (i / Math.max(nodes.length, 1)) * Math.PI * 2
    const radius = Math.min(width, height) / 3
    m.set(n.node_key, {
      x: width / 2 + Math.cos(angle) * radius,
      y: height / 2 + Math.sin(angle) * radius,
      node: n,
    })
  })
  if (nodes.length < 2) return m

  const k = Math.sqrt((width * height) / nodes.length) // 理想间距
  const ITER = 300
  for (let iter = 0; iter < ITER; iter++) {
    const t = 1 - iter / ITER // 温度 1 → 0，逐步收敛
    const disp = new Map<string, { dx: number; dy: number }>()
    for (const n of nodes) disp.set(n.node_key, { dx: 0, dy: 0 })

    // 库仑斥力：任意两节点互斥
    for (let i = 0; i < nodes.length; i++) {
      for (let j = i + 1; j < nodes.length; j++) {
        const a = m.get(nodes[i].node_key)!
        const b = m.get(nodes[j].node_key)!
        let dx = a.x - b.x
        let dy = a.y - b.y
        const dist = Math.max(Math.sqrt(dx * dx + dy * dy), 0.01)
        const force = ((k * k) / dist) * (0.5 + t * 0.5)
        dx = (dx / dist) * force
        dy = (dy / dist) * force
        disp.get(nodes[i].node_key)!.dx += dx
        disp.get(nodes[i].node_key)!.dy += dy
        disp.get(nodes[j].node_key)!.dx -= dx
        disp.get(nodes[j].node_key)!.dy -= dy
      }
    }
    // 弹簧引力：有边相连的节点互吸
    for (const e of edges) {
      const a = m.get(e.source_key)
      const b = m.get(e.target_key)
      if (!a || !b) continue
      const dx = a.x - b.x
      const dy = a.y - b.y
      const dist = Math.max(Math.sqrt(dx * dx + dy * dy), 0.01)
      const force = (dist - k) * 0.05
      disp.get(e.source_key)!.dx -= (dx / dist) * force
      disp.get(e.source_key)!.dy -= (dy / dist) * force
      disp.get(e.target_key)!.dx += (dx / dist) * force
      disp.get(e.target_key)!.dy += (dy / dist) * force
    }
    // 向心力：整体拉向画布中心
    for (const n of nodes) {
      const p = m.get(n.node_key)!
      disp.get(n.node_key)!.dx += (width / 2 - p.x) * 0.01
      disp.get(n.node_key)!.dy += (height / 2 - p.y) * 0.01
    }
    // 施加位移（限幅 + 边界夹紧）
    for (const n of nodes) {
      const p = m.get(n.node_key)!
      const d = disp.get(n.node_key)!
      const len = Math.sqrt(d.dx * d.dx + d.dy * d.dy)
      const cap = 8 + t * 36
      const scale = len > cap ? cap / len : 1
      p.x += d.dx * scale
      p.y += d.dy * scale
      p.x = Math.max(30, Math.min(width - 30, p.x))
      p.y = Math.max(30, Math.min(height - 30, p.y))
    }
  }
  return m
}

const positions = computed<Map<string, Pos>>(() => {
  if (!graph.value) return new Map()
  return forceLayout(graph.value.nodes, graph.value.edges)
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
