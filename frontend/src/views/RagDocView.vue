<!-- RagDocView.vue —— 资料中心：企业资料统一管理 + 真实导入/详情（对接后端）。 -->
<template>
  <div class="page">
    <div class="page-header">
      <div>
        <h2 class="page-title">资料中心</h2>
        <p class="page-desc">统一管理企业资料，导入、查找与处理进度一目了然。</p>
      </div>
      <el-tag type="info" effect="plain">已接入后端 · 数据落库</el-tag>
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

    <!-- 筛选栏 -->
    <div class="filter-bar">
      <el-input v-model="keyword" placeholder="搜索资料名称" clearable class="search" :prefix-icon="Search" />
      <div class="tabs">
        <span v-for="t in tabs" :key="t" :class="['tab', activeTab === t ? 'active' : '']" @click="activeTab = t">{{ t }}</span>
      </div>
      <el-select v-model="kindFilter" placeholder="全部类型" class="mini-select" clearable>
        <el-option v-for="k in ['pdf', 'docx', 'md', 'txt']" :key="k" :label="k.toUpperCase()" :value="k" />
      </el-select>
      <el-select v-model="deptFilter" placeholder="全部部门" class="mini-select" clearable>
        <el-option v-for="d in deptOptions" :key="d" :label="d" :value="d" />
      </el-select>
      <el-button type="primary" @click="openImport">
        <el-icon><Upload /></el-icon>
        <span>导入资料</span>
      </el-button>
    </div>

    <!-- 表格 -->
    <el-table v-loading="loading" :data="filteredDocs" class="table" empty-text="暂无资料">
      <el-table-column label="资料名称" min-width="220">
        <template #default="{ row }">
          <div class="doc-title">{{ row.title }}</div>
        </template>
      </el-table-column>
      <el-table-column prop="summary" label="简介" min-width="220" show-overflow-tooltip />
      <el-table-column label="类型" width="80">
        <template #default="{ row }">
          <span :class="['kind', 'k-' + row.kind]">{{ row.kind.toUpperCase() }}</span>
        </template>
      </el-table-column>
      <el-table-column label="部门" width="110">
        <template #default="{ row }">
          <span v-if="row.department">{{ row.department }}</span>
          <span v-else class="muted">—</span>
        </template>
      </el-table-column>
      <el-table-column label="权限" width="80">
        <template #default="{ row }">
          <el-tag size="small" type="info" effect="plain">{{ row.permission_level }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="size" label="大小" width="90" align="right" />
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="updated" label="更新时间" width="150" />
      <el-table-column label="操作" width="130">
        <template #default="{ row }">
          <el-button link type="primary" @click="openDetail(row)">查看</el-button>
          <el-button link type="danger" @click="removeDoc(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 资料详情 -->
    <el-dialog v-model="detailVisible" title="资料详情" width="560px">
      <template v-if="currentDoc">
        <div class="detail-block">
          <div class="detail-block-head">
            <span class="detail-block-title">基本信息</span>
            <el-tag :type="statusType(currentDoc.status)" size="small">{{ statusLabel(currentDoc.status) }}</el-tag>
          </div>
          <h4 class="detail-doc-title">{{ currentDoc.title }}</h4>
          <div class="detail-meta">
            <span :class="['kind', 'k-' + currentDoc.kind]">{{ currentDoc.kind.toUpperCase() }}</span>
            <el-tag v-if="currentDoc.department" size="small" effect="plain" type="primary">{{ currentDoc.department }}</el-tag>
            <el-tag size="small" type="info" effect="plain">{{ currentDoc.permission_level }}</el-tag>
            <span class="muted">{{ currentDoc.size }}</span>
            <span class="muted">{{ currentDoc.updated }}</span>
          </div>
          <p class="detail-desc">{{ currentDoc.summary || '暂无简介' }}</p>
        </div>
        <div class="detail-meta-nums">
          <div class="num-item"><span class="num">{{ currentDoc.chunk_count }}</span><span class="muted">切片数</span></div>
        </div>
      </template>
    </el-dialog>

    <!-- 导入资料 -->
    <el-dialog v-model="importVisible" :title="importDialogTitle" width="580px" @closed="stopPolling">
      <!-- 选择文件 -->
      <template v-if="importStep === 'select'">
        <el-upload
          drag
          :auto-upload="false"
          :show-file-list="false"
          accept=".pdf,.docx,.md,.txt"
          :on-change="onFileChange"
          class="upload-area"
        >
          <el-icon class="upload-icon"><UploadFilled /></el-icon>
          <div class="upload-text">拖拽文件到此处，或点击选择</div>
          <div class="upload-hint">支持 PDF / DOCX / MD / TXT，单文件 ≤ 50 MB</div>
        </el-upload>

        <div class="or-row"><span>或</span></div>
        <el-button class="demo-btn" @click="useDemoFile">使用演示文件</el-button>

        <div v-if="importForm.fileName" class="meta-preview">
          <div class="meta-row"><span class="muted">资料名称</span><span>{{ importForm.title }}</span></div>
          <div class="meta-row"><span class="muted">类型</span><span>{{ importForm.kind.toUpperCase() }}</span></div>
          <div class="meta-row"><span class="muted">大小</span><span>{{ importForm.size }}</span></div>
        </div>
      </template>

      <!-- 数据处理（阶段 3） -->
      <template v-else-if="importStep === 'data'">
        <div class="import-progress-head">
          <span class="muted">阶段 3 / 6 · 数据处理</span>
          <span class="import-progress-val">{{ importProgress }}%</span>
        </div>
        <div class="import-progress-track"><div class="import-progress-fill" :style="{ width: importProgress + '%' }" /></div>
        <div class="import-tip">内容解析与清洗已完成，请确认资料元数据后继续：</div>
        <el-form label-width="88px" class="data-form">
          <el-form-item label="资料名称">
            <span class="static-field">{{ importForm.title }}</span>
          </el-form-item>
          <el-form-item label="简介" required>
            <el-input v-model="dataForm.summary" type="textarea" :rows="3" placeholder="按文档内容自动生成，可修改" />
          </el-form-item>
          <el-form-item label="所属部门" required>
            <el-select v-model="dataForm.department" placeholder="请选择部门" style="width: 100%">
              <el-option v-for="d in deptOptions" :key="d" :label="d" :value="d" />
            </el-select>
          </el-form-item>
          <el-form-item label="权限" required>
            <el-select v-model="dataForm.permission_level" placeholder="请选择权限" style="width: 100%">
              <el-option v-for="l in levelOptions" :key="l.value" :label="l.label" :value="l.value" />
            </el-select>
          </el-form-item>
        </el-form>
      </template>

      <!-- 处理中 / 完成 -->
      <template v-else>
        <div class="import-progress-head">
          <span class="muted">{{ importStep === 'done' ? '导入完成' : '正在处理…' }}</span>
          <span class="import-progress-val">{{ importProgress }}%</span>
        </div>
        <div class="import-progress-track"><div class="import-progress-fill" :style="{ width: importProgress + '%' }" /></div>
        <div class="import-stages">
          <div v-for="(st, i) in importStages" :key="st.key" :class="['import-stage', 'is-' + st.status]">
            <div class="import-stage-no">{{ String(i + 1).padStart(2, '0') }}</div>
            <div class="import-stage-main">
              <div class="import-stage-label">{{ st.label }}</div>
            </div>
            <el-tag v-if="st.status === 'done'" size="small" type="success" effect="plain">完成</el-tag>
            <el-tag v-else-if="st.status === 'running'" size="small" type="warning" effect="plain">进行中</el-tag>
            <el-tag v-else-if="st.status === 'waiting_input'" size="small" type="warning" effect="plain">待确认</el-tag>
            <el-tag v-else-if="st.status === 'failed'" size="small" type="danger" effect="plain">失败</el-tag>
            <el-tag v-else size="small" type="info" effect="plain">等待</el-tag>
          </div>
        </div>
        <el-alert v-if="importError" type="error" :title="importError" :closable="false" class="import-error" />
      </template>

      <template #footer>
        <template v-if="importStep === 'select'">
          <el-button @click="importVisible = false">取消</el-button>
          <el-button type="primary" :disabled="!selectedFile" @click="startImport">开始导入</el-button>
        </template>
        <template v-else-if="importStep === 'data'">
          <el-button @click="importVisible = false">取消</el-button>
          <el-button type="primary" :loading="submitting" @click="continueImport">下一步</el-button>
        </template>
        <template v-else>
          <el-button type="primary" :disabled="importStep !== 'done'" @click="importVisible = false">完成</el-button>
        </template>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Upload, UploadFilled, Document, CircleCheck, Loading, Folder } from '@element-plus/icons-vue'
import {
  listDocuments,
  uploadDocument,
  getDocumentProcessing,
  submitDocumentMetadata,
  deleteDocument,
  type DocumentItem,
  type ProcessStage,
} from '@/api/admin'

interface DocRow {
  id: number
  title: string
  kind: string
  department: string | null
  permission_level: string
  summary: string | null
  size: string
  status: string
  updated: string
  chunk_count: number
}

const deptOptions = ['产品部', '研发部', '客服部', '安全部', '运维部', '人力资源部']
const levelOptions = [
  { value: 'L0', label: 'L0 · 所有人可看' },
  { value: 'L1', label: 'L1 · 正式员工' },
  { value: 'L2', label: 'L2 · 部门经理或负责人' },
  { value: 'L3', label: 'L3 · 业务主管' },
  { value: 'L4', label: 'L4 · 总经理' },
  { value: 'L5', label: 'L5 · 董事长' },
]

const loading = ref(false)
const keyword = ref('')
const activeTab = ref('全部')
const kindFilter = ref('')
const deptFilter = ref('')
const tabs = ['全部', '已完成', '处理中', '异常']

const docs = ref<DocRow[]>([])

function stripExt(name: string): string {
  return name.replace(/\.[^.]+$/, '')
}
function formatBytes(bytes: number | null): string {
  if (bytes == null) return '—'
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / 1024 / 1024).toFixed(1) + ' MB'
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
function toRow(d: DocumentItem): DocRow {
  return {
    id: d.id,
    title: stripExt(d.name),
    kind: d.ext ?? '',
    department: d.department,
    permission_level: d.permission_level,
    summary: d.summary,
    size: formatBytes(d.size),
    status: d.status,
    updated: formatDate(d.updated_at),
    chunk_count: d.chunk_count,
  }
}

async function loadDocs() {
  loading.value = true
  try {
    const list = await listDocuments()
    docs.value = list.map(toRow)
  } catch {
    /* 错误已由拦截器提示 */
  } finally {
    loading.value = false
  }
}

const stats = computed(() => [
  { label: '总资料', value: docs.value.length, icon: Folder, color: 'var(--el-color-primary)', bg: 'var(--el-color-primary-light-9)' },
  { label: '已完成', value: docs.value.filter((d) => d.status === 'ready').length, icon: CircleCheck, color: 'var(--el-color-success)', bg: '#f0faeb' },
  { label: '处理中', value: docs.value.filter((d) => d.status !== 'ready' && d.status !== 'failed').length, icon: Loading, color: 'var(--el-color-warning)', bg: '#fdf7e6' },
  { label: '异常', value: docs.value.filter((d) => d.status === 'failed').length, icon: Document, color: 'var(--el-color-danger)', bg: '#fdf0f0' },
])

const filteredDocs = computed(() =>
  docs.value.filter((d) => {
    const k = keyword.value.trim().toLowerCase()
    if (k && !d.title.toLowerCase().includes(k)) return false
    if (activeTab.value === '已完成' && d.status !== 'ready') return false
    if (activeTab.value === '处理中' && !(d.status !== 'ready' && d.status !== 'failed')) return false
    if (activeTab.value === '异常' && d.status !== 'failed') return false
    if (kindFilter.value && d.kind !== kindFilter.value) return false
    if (deptFilter.value && d.department !== deptFilter.value) return false
    return true
  }),
)

// ---------- 详情 ----------
const detailVisible = ref(false)
const currentDoc = ref<DocRow | null>(null)
function openDetail(row: DocRow) {
  currentDoc.value = row
  detailVisible.value = true
}
async function removeDoc(row: DocRow) {
  await ElMessageBox.confirm(`确定删除「${row.title}」吗？`, '删除确认', { type: 'warning' })
  await deleteDocument(row.id)
  ElMessage.success('已删除')
  await loadDocs()
}

// ---------- 导入流程 ----------
const importVisible = ref(false)
const importStep = ref<'select' | 'processing' | 'data' | 'done'>('select')
const importProgress = ref(0)
const importStages = ref<ProcessStage[]>([])
const importError = ref('')
const importDocId = ref<number | null>(null)
const submitting = ref(false)
const selectedFile = ref<File | null>(null)

const importForm = reactive({ fileName: '', title: '', kind: 'pdf', size: '' })
const dataForm = reactive({ summary: '', department: '', permission_level: 'L1' })

let pollTimer: number | null = null

const importDialogTitle = computed(() => (importStep.value === 'data' ? '数据处理' : '导入资料'))

function openImport() {
  importStep.value = 'select'
  importProgress.value = 0
  importStages.value = []
  importError.value = ''
  importDocId.value = null
  selectedFile.value = null
  importForm.fileName = ''
  importForm.title = ''
  importForm.kind = 'pdf'
  importForm.size = ''
  dataForm.summary = ''
  dataForm.department = ''
  dataForm.permission_level = 'L1'
  importVisible.value = true
}

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

function onFileChange(file: any) {
  const raw: File | undefined = file?.raw
  if (!raw) return
  selectedFile.value = raw
  const ext = (raw.name.split('.').pop() ?? 'pdf').toLowerCase()
  importForm.fileName = raw.name
  importForm.title = stripExt(raw.name)
  importForm.kind = ext
  importForm.size = formatBytes(raw.size)
}

function useDemoFile() {
  const content = '# 演示资料\n\n这是一份用于演示导入流程的资料，涵盖接口鉴权与权限管理。\n\n## 要点\n- 接口鉴权由网关统一完成\n- 权限遵循最小权限原则\n'
  const blob = new Blob([content], { type: 'text/markdown' })
  const file = new File([blob], '演示资料-导入流程.md', { type: 'text/markdown' })
  selectedFile.value = file
  importForm.fileName = file.name
  importForm.title = stripExt(file.name)
  importForm.kind = 'md'
  importForm.size = formatBytes(file.size)
}

function autoSummary(): string {
  return `《${importForm.title}》是一份${importForm.kind.toUpperCase()}资料，主要介绍相关规范、流程与执行要点，供内部查阅与知识沉淀使用。`
}

async function startImport() {
  if (!selectedFile.value) return
  importStep.value = 'processing'
  importProgress.value = 0
  importError.value = ''
  try {
    const doc = await uploadDocument(selectedFile.value)
    importDocId.value = doc.id
    startPolling()
  } catch (e: any) {
    importError.value = e?.response?.data?.detail ?? '导入失败'
    importStep.value = 'select'
  }
}

function startPolling() {
  stopPolling()
  pollTimer = window.setInterval(async () => {
    if (!importDocId.value) return
    try {
      const p = await getDocumentProcessing(importDocId.value)
      importProgress.value = p.progress
      importStages.value = p.stages
      importError.value = p.error_msg ?? ''
      if (p.status === 'failed') {
        stopPolling()
        return
      }
      if (p.status === 'waiting_input' && p.current_stage === 'data') {
        stopPolling()
        enterDataStep()
        return
      }
      if (p.status === 'done') {
        stopPolling()
        finishImport()
      }
    } catch {
      /* 轮询失败不中断，下一轮重试 */
    }
  }, 800)
}

function enterDataStep() {
  importStep.value = 'data'
  dataForm.summary = autoSummary()
  dataForm.department = deptOptions[0]
  dataForm.permission_level = 'L1'
}

async function continueImport() {
  if (!dataForm.summary.trim() || !dataForm.department || !dataForm.permission_level) {
    ElMessage.warning('请填写简介、所属部门与权限')
    return
  }
  if (!importDocId.value) return
  submitting.value = true
  try {
    await submitDocumentMetadata(importDocId.value, {
      summary: dataForm.summary.trim(),
      department: dataForm.department,
      permission_level: dataForm.permission_level,
    })
    importStep.value = 'processing'
    startPolling()
  } catch {
    /* 拦截器已提示 */
  } finally {
    submitting.value = false
  }
}

function finishImport() {
  importStep.value = 'done'
  importProgress.value = 100
  ElMessage.success('资料导入成功')
  loadDocs()
}

onMounted(loadDocs)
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
.filter-bar { display: flex; align-items: center; gap: 12px; background: #fff; border-radius: 10px; padding: 12px 16px; margin-bottom: 16px; flex-wrap: wrap; }
.search { width: 220px; }
.tabs { display: flex; gap: 4px; }
.tab { padding: 4px 12px; border-radius: 6px; font-size: 13px; color: var(--el-text-color-regular); cursor: pointer; }
.tab.active { background: var(--el-color-primary-light-9); color: var(--el-color-primary); font-weight: 500; }
.mini-select { width: 130px; }
.table { background: #fff; border-radius: 10px; }
.doc-title { font-size: 14px; color: var(--el-text-color-primary); }
.kind { display: inline-block; padding: 0 6px; border-radius: 4px; font-size: 12px; font-weight: 600; }
.k-pdf { color: #c45656; background: #fdf0f0; } .k-md { color: #7a5bd6; background: #f2eefc; }
.k-docx { color: #337ecc; background: #eef4fd; } .k-txt { color: var(--el-text-color-secondary); background: #f4f5f7; }
.muted { color: var(--el-text-color-secondary); font-size: 12px; }

.detail-block { border: 1px solid #eef1f6; border-radius: 10px; padding: 12px 14px; }
.detail-block-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; }
.detail-block-title { font-size: 13px; font-weight: 600; color: var(--el-text-color-primary); }
.detail-doc-title { margin: 4px 0 6px; font-size: 18px; font-weight: 600; }
.detail-meta { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.detail-desc { margin: 8px 0 0; font-size: 13px; color: var(--el-text-color-regular); }
.detail-meta-nums { display: flex; gap: 24px; margin-top: 12px; }
.num-item { display: flex; flex-direction: column; gap: 2px; }
.num { font-size: 20px; font-weight: 600; color: var(--el-text-color-primary); }

.upload-area :deep(.el-upload-dragger) { padding: 22px; }
.upload-icon { font-size: 36px; color: var(--el-text-color-placeholder); }
.upload-text { font-size: 13px; color: var(--el-text-color-regular); margin-top: 6px; }
.upload-hint { font-size: 12px; color: var(--el-text-color-secondary); margin-top: 4px; }
.or-row { text-align: center; color: var(--el-text-color-secondary); font-size: 12px; margin: 10px 0; }
.demo-btn { width: 100%; }
.meta-preview { margin-top: 12px; border: 1px solid #eef1f6; border-radius: 10px; padding: 8px 12px; }
.meta-row { display: flex; justify-content: space-between; font-size: 13px; padding: 3px 0; }
.import-progress-head { display: flex; justify-content: space-between; margin-bottom: 6px; }
.import-progress-val { font-size: 15px; font-weight: 600; color: var(--el-color-primary); }
.import-progress-track { height: 8px; border-radius: 999px; background: #f2f5f9; overflow: hidden; }
.import-progress-fill { height: 100%; border-radius: 999px; background: var(--el-color-primary); transition: width 0.5s; }
.import-tip { font-size: 13px; color: var(--el-text-color-secondary); margin: 12px 0; }
.data-form { margin-top: 4px; }
.static-field { color: var(--el-text-color-primary); font-size: 13px; }
.import-stages { display: flex; flex-direction: column; gap: 6px; margin-top: 12px; }
.import-stage { display: flex; align-items: center; gap: 10px; padding: 8px 10px; border: 1px solid #eef1f6; border-radius: 8px; }
.import-stage.is-running { border-color: #f0d58a; background: #fdf9ee; }
.import-stage.is-waiting_input { border-color: #f0d58a; background: #fdf9ee; }
.import-stage.is-done { border-color: #c8e6c9; background: #f3faf3; }
.import-stage.is-failed { border-color: #f5d3d3; background: #fdf7f7; }
.import-stage-no { font-size: 11px; color: var(--el-text-color-placeholder); }
.import-stage-main { flex: 1; min-width: 0; }
.import-stage-label { font-size: 13px; font-weight: 500; color: var(--el-text-color-primary); }
.import-error { margin-top: 12px; }
</style>
