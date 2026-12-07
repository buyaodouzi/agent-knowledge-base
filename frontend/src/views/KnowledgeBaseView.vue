<!-- KnowledgeBaseView.vue —— 知识库平台：真实统计看板（对接 /knowledge-bases/overview）。 -->
<template>
  <div class="page">
    <div class="page-header">
      <div>
        <h2 class="page-title">知识库平台</h2>
        <p class="page-desc">知识库整体规模、文档处理状态与部门分布一览。</p>
      </div>
      <el-button type="primary" @click="refresh">
        <el-icon><Refresh /></el-icon>
        <span>刷新</span>
      </el-button>
    </div>

    <!-- 规模统计 -->
    <div class="stat-grid">
      <div v-for="s in statCards" :key="s.label" class="stat-card">
        <div class="stat-icon" :style="{ color: s.color, background: s.bg }"><el-icon><component :is="s.icon" /></el-icon></div>
        <div>
          <div class="stat-value" :style="{ color: s.color }">{{ s.value }}</div>
          <div class="stat-label">{{ s.label }}</div>
        </div>
      </div>
    </div>

    <!-- 状态分布 + 部门分布 -->
    <div class="row-2">
      <el-card class="panel" shadow="never">
        <div class="panel-title">文档处理状态</div>
        <div class="status-grid">
          <div class="status-item">
            <div class="status-num emerald">{{ overview?.ready_count ?? 0 }}</div>
            <div class="muted">已完成</div>
          </div>
          <div class="status-item">
            <div class="status-num amber">{{ overview?.processing_count ?? 0 }}</div>
            <div class="muted">处理中</div>
          </div>
          <div class="status-item">
            <div class="status-num rose">{{ overview?.failed_count ?? 0 }}</div>
            <div class="muted">异常</div>
          </div>
        </div>
      </el-card>

      <el-card class="panel" shadow="never">
        <div class="panel-title">部门分布</div>
        <div v-if="overview && overview.departments.length" class="dept-list">
          <div v-for="d in overview.departments" :key="d.department" class="dept-item">
            <div class="dept-label"><span>{{ d.department }}</span><span class="muted">{{ d.count }} 份</span></div>
            <div class="dept-track"><div class="dept-fill" :style="{ width: deptWidth(d.count) + '%' }" /></div>
          </div>
        </div>
        <el-empty v-else description="暂无部门数据" :image-size="70" />
      </el-card>
    </div>

    <!-- 最近文档 -->
    <el-card class="panel" shadow="never">
      <div class="panel-head">
        <div class="panel-title">最近文档</div>
        <a class="link" href="/documents">进入资料中心 →</a>
      </div>
      <el-table :data="overview?.recent_documents ?? []" class="recent-table" empty-text="暂无文档">
        <el-table-column label="资料名称" min-width="240">
          <template #default="{ row }">
            <span class="doc-name">{{ stripExt(row.name) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="类型" width="80">
          <template #default="{ row }">
            <span :class="['kind', 'k-' + (row.ext ?? '')]">{{ (row.ext ?? '').toUpperCase() }}</span>
          </template>
        </el-table-column>
        <el-table-column label="部门" width="130">
          <template #default="{ row }">
            <span v-if="row.department">{{ row.department }}</span>
            <span v-else class="muted">—</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="更新时间" width="160">
          <template #default="{ row }">
            <span class="muted">{{ formatDate(row.created_at) }}</span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Refresh, Folder, Document, Grid, CircleCheck } from '@element-plus/icons-vue'
import { getKnowledgeBaseOverview, type KnowledgeOverview } from '@/api/admin'

const overview = ref<KnowledgeOverview | null>(null)
const loading = ref(false)

const statCards = computed(() => [
  { label: '知识库', value: overview.value?.kb_count ?? 0, icon: Folder, color: 'var(--el-color-primary)', bg: 'var(--el-color-primary-light-9)' },
  { label: '文档', value: overview.value?.doc_count ?? 0, icon: Document, color: 'var(--el-color-success)', bg: '#f0faeb' },
  { label: '切片', value: overview.value?.chunk_count ?? 0, icon: Grid, color: 'var(--el-color-warning)', bg: '#fdf7e6' },
  { label: '已完成文档', value: overview.value?.ready_count ?? 0, icon: CircleCheck, color: 'var(--el-color-success)', bg: '#f0faeb' },
])

function stripExt(name: string): string {
  return name.replace(/\.[^.]+$/, '')
}
function formatDate(iso: string): string {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  const p = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}/${p(d.getMonth() + 1)}/${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}
function statusLabel(s: string): string {
  return { ready: '已完成', pending: '处理中', parsing: '处理中', indexing: '处理中', failed: '异常' }[s] ?? s
}
function statusType(s: string): 'success' | 'warning' | 'danger' | 'info' {
  if (s === 'ready') return 'success'
  if (s === 'failed') return 'danger'
  return 'warning'
}
function deptWidth(count: number): number {
  const max = Math.max(...(overview.value?.departments.map((d) => d.count) ?? [1]), 1)
  return Math.round((count / max) * 100)
}

async function refresh() {
  loading.value = true
  try {
    overview.value = await getKnowledgeBaseOverview()
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

onMounted(refresh)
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
.row-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 16px; }
.panel { border-radius: 10px; }
.panel :deep(.el-card__body) { padding: 16px; }
.panel-title { font-size: 15px; font-weight: 600; margin-bottom: 12px; }
.panel-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.panel-head .panel-title { margin-bottom: 0; }
.link { font-size: 13px; color: var(--el-color-warning); }
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
.status-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
.status-item { border: 1px solid #eef1f6; border-radius: 10px; padding: 12px; text-align: center; }
.status-num { font-size: 24px; font-weight: 600; }
.emerald { color: var(--el-color-success); } .amber { color: var(--el-color-warning); } .rose { color: var(--el-color-danger); }
.dept-list { display: flex; flex-direction: column; gap: 8px; }
.dept-label { display: flex; justify-content: space-between; font-size: 13px; margin-bottom: 4px; }
.dept-track { height: 6px; border-radius: 999px; background: #f2f5f9; overflow: hidden; }
.dept-fill { height: 100%; border-radius: 999px; background: var(--el-color-primary); }
.doc-name { font-size: 13px; color: var(--el-text-color-primary); }
.kind { display: inline-block; padding: 0 5px; border-radius: 4px; font-size: 12px; font-weight: 600; }
.k-pdf { color: #c45656; background: #fdf0f0; } .k-md { color: #7a5bd6; background: #f2eefc; }
.k-docx { color: #337ecc; background: #eef4fd; } .k-txt { color: var(--el-text-color-secondary); background: #f4f5f7; }
</style>
