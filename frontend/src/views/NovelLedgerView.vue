<!-- NovelLedgerView.vue —— 小说台账只读页（M2 三视图：世界观事实 / 私有信念 / 开放线索 / 假设分支 / 人物关系网络）。 -->
<template>
  <div class="novel-ledger">
    <div class="toolbar">
      <el-select
        v-model="projectId"
        filterable
        placeholder="选择小说项目"
        class="project-select"
        @change="onProjectChange"
      >
        <el-option
          v-for="p in projects"
          :key="p.id"
          :label="`#${p.id} ${p.name}`"
          :value="p.id"
        />
      </el-select>
      <template v-if="project">
        <el-tag type="info" effect="plain">{{ project.current_stage }}</el-tag>
        <el-tag v-if="project.current_chapter" type="warning" effect="plain">
          第 {{ project.current_chapter }} 章
        </el-tag>
        <el-tag :type="project.status === 1 ? 'success' : 'info'" effect="plain">
          {{ project.status === 1 ? '进行中' : '已收束' }}
        </el-tag>
        <span v-if="project.theme" class="theme-text">{{ project.theme }}</span>
      </template>
    </div>

    <el-tabs v-if="project" v-model="activeTab" class="ledger-tabs">
      <!-- ① 世界观事实 -->
      <el-tab-pane label="世界观事实" name="facts">
        <el-table :data="worldFacts" size="small" empty-text="暂无世界事实">
          <el-table-column prop="fact_key" label="事实键" width="200" show-overflow-tooltip />
          <el-table-column prop="content" label="内容" min-width="280" show-overflow-tooltip />
          <el-table-column prop="source_span" label="出处" width="160" show-overflow-tooltip />
          <el-table-column label="更新时间" width="170">
            <template #default="{ row }">{{ fmtTime(row.updated_at) }}</template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- ② 私有信念 -->
      <el-tab-pane name="beliefs">
        <template #label>
          私有信念
          <el-badge
            v-if="contradictionCount > 0"
            :value="contradictionCount"
            type="danger"
            class="tab-badge"
          />
        </template>
        <el-empty v-if="!beliefTopics.length" description="暂无私有信念（人物种子/定稿写回后出现）" />
        <div v-for="t in beliefTopics" :key="t.topic" class="belief-card">
          <div class="belief-head">
            <span class="belief-topic">{{ t.topic }}</span>
            <el-tag v-if="t.contradiction" type="danger" size="small" effect="dark">
              矛盾 {{ t.items.length }} 版
            </el-tag>
            <el-tag v-else type="success" size="small" effect="plain">
              {{ t.items.length }} 版一致
            </el-tag>
          </div>
          <div v-for="(it, i) in t.items" :key="i" class="belief-item">
            <el-tag size="small" effect="plain">{{ it.character_name }}</el-tag>
            <el-tag
              size="small"
              :type="it.belief_status === 1 ? 'warning' : 'info'"
              effect="plain"
            >
              {{ it.belief_status === 1 ? '假设' : '已确认' }}
            </el-tag>
            <span class="belief-content">{{ it.content }}</span>
            <span class="belief-meta">
              <template v-if="it.source_span">修订于 {{ it.source_span }}</template>
              <template v-if="it.updated_at"> · {{ fmtTime(it.updated_at) }}</template>
            </span>
          </div>
        </div>
      </el-tab-pane>

      <!-- ③ 开放线索 -->
      <el-tab-pane name="clues">
        <template #label>
          开放线索
          <el-badge
            v-if="openClues.length > 0"
            :value="openClues.length"
            type="danger"
            class="tab-badge"
          />
        </template>
        <h4 class="section-title">未回收伏笔（开放线索）</h4>
        <el-table :data="openClues" size="small" empty-text="无开放线索，伏笔已全部回收">
          <el-table-column prop="name" label="伏笔" width="180" show-overflow-tooltip />
          <el-table-column prop="content" label="内容" min-width="260" show-overflow-tooltip />
          <el-table-column prop="planted_chapter" label="埋设章" width="90">
            <template #default="{ row }">第 {{ row.planted_chapter }} 章</template>
          </el-table-column>
          <el-table-column label="状态" width="90">
            <template #default><el-tag type="danger" size="small" effect="dark">未回收</el-tag></template>
          </el-table-column>
        </el-table>
        <h4 class="section-title">已回收伏笔</h4>
        <el-table :data="recycledClues" size="small" empty-text="暂无已回收伏笔">
          <el-table-column prop="name" label="伏笔" width="180" show-overflow-tooltip />
          <el-table-column prop="content" label="内容" min-width="220" show-overflow-tooltip />
          <el-table-column prop="planted_chapter" label="埋设章" width="90">
            <template #default="{ row }">第 {{ row.planted_chapter }} 章</template>
          </el-table-column>
          <el-table-column prop="recycled_chapter" label="回收章" width="90">
            <template #default="{ row }">{{ row.recycled_chapter ? `第 ${row.recycled_chapter} 章` : '-' }}</template>
          </el-table-column>
          <el-table-column prop="recycled_note" label="回收方式" min-width="200" show-overflow-tooltip />
        </el-table>
      </el-tab-pane>

      <!-- ④ 假设分支 -->
      <el-tab-pane label="假设分支" name="branches">
        <div class="branch-layout">
          <div class="branch-left">
            <el-table :data="branches" size="small" empty-text="暂无分支存档（全书规划中未被采用的走向）">
              <el-table-column prop="decision_point" label="决策点" min-width="180" show-overflow-tooltip />
              <el-table-column prop="chosen" label="主线选择" min-width="180" show-overflow-tooltip />
              <el-table-column label="备选走向" min-width="200">
                <template #default="{ row }">
                  <el-tag v-for="(a, i) in fmtAlternatives(row.alternatives)" :key="i" size="small" class="alt-tag" effect="plain">
                    {{ a }}
                  </el-tag>
                </template>
              </el-table-column>
            </el-table>
            <h4 class="section-title">假设类事实（fact_type=2）</h4>
            <el-table :data="branchFacts" size="small" empty-text="暂无假设类事实">
              <el-table-column prop="fact_key" label="键" width="180" show-overflow-tooltip />
              <el-table-column prop="content" label="内容" min-width="260" show-overflow-tooltip />
            </el-table>
          </div>
          <div class="branch-right">
            <div ref="branchChartRef" class="chart chart-branch" />
          </div>
        </div>
      </el-tab-pane>

      <!-- ⑤ 人物关系网络 -->
      <el-tab-pane label="人物关系网络" name="graph">
        <div class="graph-toolbar">
          <span class="graph-hint">角色视角切换（信念过滤）：</span>
          <el-select v-model="perspChar" placeholder="全部角色" clearable class="persp-select" @change="renderGraph">
            <el-option v-for="c in characters" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </div>
        <div class="graph-layout">
          <div ref="graphChartRef" class="chart chart-graph" />
          <div v-if="perspBeliefs.length" class="persp-panel">
            <h4 class="section-title">「{{ perspCharName }}」的私有信念</h4>
            <div v-for="b in perspBeliefs" :key="b.topic" class="persp-belief">
              <span class="belief-topic">{{ b.topic }}</span>
              <span class="belief-content">{{ beliefOf(b) }}</span>
            </div>
          </div>
          <div v-else class="persp-panel persp-empty">选择角色后展示其私有信念</div>
        </div>
      </el-tab-pane>
    </el-tabs>

    <el-empty v-if="!project && !loading" description="暂无小说项目（助手平台创建后在此查看台账）" />
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts/core'
import { GraphChart, TreeChart } from 'echarts/charts'
import { LegendComponent, TitleComponent, TooltipComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import type { ECharts } from 'echarts/core'
import {
  getNovelBeliefs,
  getNovelBranches,
  getNovelClues,
  getNovelLedgers,
  listNovelProjects,
  type BeliefTopic,
  type NovelBranch,
  type NovelCharacter,
  type NovelFact,
  type NovelForeshadow,
  type NovelLedgers,
  type NovelProject,
} from '@/api/novel'

echarts.use([TreeChart, GraphChart, TooltipComponent, LegendComponent, TitleComponent, CanvasRenderer])

const projects = ref<NovelProject[]>([])
const projectId = ref<number | null>(null)
const project = ref<NovelProject | null>(null)
const ledgers = ref<NovelLedgers | null>(null)
const beliefTopics = ref<BeliefTopic[]>([])
const openClues = ref<NovelForeshadow[]>([])
const recycledClues = ref<NovelForeshadow[]>([])
const branches = ref<NovelBranch[]>([])
const loading = ref(false)
const activeTab = ref('facts')

const characters = computed<NovelCharacter[]>(() => ledgers.value?.characters ?? [])
const facts = computed<NovelFact[]>(() => ledgers.value?.facts ?? [])
const worldFacts = computed(() =>
  facts.value.filter((f) => f.fact_type === 0 && f.belief_status !== 1),
)
const branchFacts = computed(() => facts.value.filter((f) => f.fact_type === 2))
const contradictionCount = computed(
  () => beliefTopics.value.filter((t) => t.contradiction).length,
)

// ⑤ 角色视角（信念过滤）
const perspChar = ref<number | null>(null)
const perspCharName = computed(
  () => characters.value.find((c) => c.id === perspChar.value)?.name ?? '',
)
const perspBeliefs = computed(() => {
  if (perspChar.value == null) return []
  return beliefTopics.value.filter((t) =>
    t.items.some((i) => i.character_id === perspChar.value),
  )
})
function beliefOf(topic: BeliefTopic): string {
  const item = topic.items.find((i) => i.character_id === perspChar.value)
  return item?.content ?? ''
}

function fmtTime(v?: string | null): string {
  if (!v) return '-'
  return String(v).replace('T', ' ').slice(0, 19)
}

function fmtAlternatives(alt: Record<string, unknown>[] | null): string[] {
  if (!Array.isArray(alt)) return []
  return alt.map((a) => {
    if (typeof a === 'string') return a
    if (a && typeof a === 'object' && 'name' in a) return String(a.name)
    return JSON.stringify(a)
  })
}

async function onProjectChange() {
  activeTab.value = 'facts'
  perspChar.value = null
  if (projectId.value == null) {
    project.value = null
    ledgers.value = null
    return
  }
  loading.value = true
  try {
    const [l, b, c, br] = await Promise.all([
      getNovelLedgers(projectId.value),
      getNovelBeliefs(projectId.value),
      getNovelClues(projectId.value),
      getNovelBranches(projectId.value),
    ])
    ledgers.value = l
    project.value = l.project
    beliefTopics.value = b.topics
    openClues.value = c.open
    recycledClues.value = c.recycled
    branches.value = br
    await nextTick()
    renderBranchChart()
  } finally {
    loading.value = false
  }
}

// ---------- ECharts：分支树 ----------
const branchChartRef = ref<HTMLDivElement | null>(null)
let branchChart: echarts.ECharts | null = null

function renderBranchChart() {
  if (!branchChartRef.value) return
  if (!branchChart) {
    branchChart = echarts.init(branchChartRef.value)
  }
  const children = branches.value.map((b) => ({
    name: b.decision_point || '（未命名决策点）',
    itemStyle: { color: '#409eff' },
    children: [
      ...(b.chosen
        ? [
            {
              name: b.chosen,
              itemStyle: { color: '#67c23a' },
              label: { formatter: '{b}（主线）' },
            },
          ]
        : []),
        ...fmtAlternatives(b.alternatives).map((a) => ({
          name: a,
          itemStyle: { color: '#e6a23c' },
        })),
    ],
  }))
  branchChart.setOption(
    {
      title: { text: '假设分支树', left: 8, top: 4, textStyle: { fontSize: 13 } },
      tooltip: { trigger: 'item' },
      series: [
        {
          type: 'tree',
          data: [
            {
              name: '分支存档',
              children: children.length ? children : [{ name: '暂无分支数据', itemStyle: { color: '#c0c4cc' } }],
            },
          ],
          orient: 'LR',
          top: 40,
          left: 40,
          right: 60,
          bottom: 20,
          symbolSize: 9,
          roam: true,
          label: { fontSize: 11, position: 'right', verticalAlign: 'middle' },
          leaves: { label: { position: 'right' } },
          expandAndCollapse: true,
          initialTreeDepth: -1,
        },
      ],
    },
    true,
  )
}

// ---------- ECharts：人物关系网络 ----------
const graphChartRef = ref<HTMLDivElement | null>(null)
let graphChart: echarts.ECharts | null = null

interface GraphLink {
  source: string
  target: string
  label: string
}

function buildGraphData(): { nodes: { id: string; name: string; category: number }[]; links: GraphLink[] } {
  const names = new Set(characters.value.map((c) => c.name))
  const links: GraphLink[] = []
  characters.value.forEach((c) => {
    if (!Array.isArray(c.relations)) return
    for (const rel of c.relations) {
      if (!rel || typeof rel !== 'object') continue
      const target = String((rel as Record<string, unknown>).target ?? '').trim()
      if (!target) continue
      const relation = String((rel as Record<string, unknown>).relation ?? '')
      if (perspChar.value != null && c.id !== perspChar.value) continue
      links.push({ source: c.name, target, label: relation })
      names.add(target)
    }
  })
  const nodes = [...names].map((n) => ({
    id: n,
    name: n,
    category: characters.value.some((c) => c.name === n) ? 0 : 1,
  }))
  return { nodes, links }
}

function renderGraph() {
  if (!graphChartRef.value) return
  if (!graphChart) {
    graphChart = echarts.init(graphChartRef.value)
  }
  const { nodes, links } = buildGraphData()
  const focus = perspChar.value != null ? perspCharName.value : null
  graphChart.setOption(
    {
      title: {
        text: focus ? `关系网络（${focus} 视角）` : '人物关系网络',
        left: 8,
        top: 4,
        textStyle: { fontSize: 13 },
      },
      tooltip: { trigger: 'item', formatter: (p: { dataType?: string; data?: { name?: string; source?: string; target?: string; label?: string } }) => {
        if (p.dataType === 'edge' && p.data) return `${p.data.source} —${p.data.label || '关系'}— ${p.data.target}`
        return p.data?.name ?? ''
      } },
      legend: [{ data: ['主要角色', '提及角色'], top: 4 }],
      series: [
        {
          type: 'graph',
          layout: 'force',
          data: nodes.map((n) => ({
            ...n,
            symbolSize: n.category === 0 ? 38 : 24,
            itemStyle: {
              color: focus && n.name === focus ? '#f56c6c' : n.category === 0 ? '#409eff' : '#c0c4cc',
            },
            label: { show: true, fontSize: 11 },
          })),
          links: links.map((l) => ({ ...l, lineStyle: { curveness: 0.15 } })),
          categories: [{ name: '主要角色' }, { name: '提及角色' }],
          roam: true,
          force: { repulsion: 260, edgeLength: [70, 140] },
          edgeLabel: {
            show: true,
            fontSize: 10,
            formatter: (p: { data?: { label?: string } }) => p.data?.label ?? '',
          },
        },
      ],
    },
    true,
  )
}

// ---------- 生命周期 ----------
function onResize() {
  branchChart?.resize()
  graphChart?.resize()
}

watch(activeTab, async (tab) => {
  if (!projectId.value) return
  await nextTick()
  if (tab === 'branches') renderBranchChart()
  if (tab === 'graph') renderGraph()
})

onMounted(async () => {
  window.addEventListener('resize', onResize)
  try {
    projects.value = await listNovelProjects()
  } catch {
    projects.value = []
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', onResize)
  branchChart?.dispose()
  graphChart?.dispose()
  branchChart = null
  graphChart = null
})
</script>

<style scoped>
.novel-ledger {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.project-select {
  width: 280px;
}
.theme-text {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}
.ledger-tabs :deep(.tab-badge) {
  margin-left: 6px;
  transform: translateY(-2px);
}
.belief-card {
  border: 1px solid var(--el-border-color-light);
  border-radius: 6px;
  padding: 10px 12px;
  margin-bottom: 10px;
}
.belief-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}
.belief-topic {
  font-weight: 600;
  font-size: 14px;
}
.belief-item {
  display: flex;
  align-items: baseline;
  gap: 8px;
  padding: 6px 0;
  border-top: 1px dashed var(--el-border-color-lighter);
  flex-wrap: wrap;
}
.belief-content {
  flex: 1;
  min-width: 220px;
  font-size: 13px;
}
.belief-meta {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.section-title {
  margin: 12px 0 8px;
  font-size: 14px;
}
.branch-layout {
  display: flex;
  gap: 16px;
}
.branch-left {
  flex: 1.2;
  min-width: 0;
}
.branch-right {
  flex: 1;
  min-width: 0;
}
.alt-tag {
  margin: 2px;
}
.chart {
  width: 100%;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 6px;
  background: var(--el-bg-color);
}
.chart-branch {
  height: 460px;
}
.chart-graph {
  height: 480px;
}
.graph-toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}
.graph-hint {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}
.persp-select {
  width: 200px;
}
.graph-layout {
  display: flex;
  gap: 16px;
}
.graph-layout .chart-graph {
  flex: 2;
  min-width: 0;
}
.persp-panel {
  flex: 1;
  min-width: 0;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 6px;
  padding: 10px 12px;
  max-height: 480px;
  overflow-y: auto;
}
.persp-empty {
  color: var(--el-text-color-secondary);
  font-size: 13px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.persp-belief {
  padding: 6px 0;
  border-bottom: 1px dashed var(--el-border-color-lighter);
}
.persp-belief .belief-content {
  display: block;
  margin-top: 2px;
}
</style>
