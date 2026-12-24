<!-- NovelManageView.vue —— 小说项目管理：创建/编辑/删除，进入项目台账详情。 -->
<template>
  <div class="page">
    <div class="page-header">
      <div>
        <h2 class="page-title">小说创作</h2>
        <p class="page-desc">管理小说项目与四本台账（人物库/事实/伏笔/章节摘要），支持长篇一致性写作。</p>
      </div>
      <el-button type="primary" @click="openCreate">
        <el-icon style="margin-right: 4px"><Plus /></el-icon>新建小说
      </el-button>
    </div>

    <el-card class="panel" shadow="never">
      <el-table :data="items" size="small" v-loading="loading">
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="name" label="书名" min-width="160" show-overflow-tooltip />
        <el-table-column label="题材" width="100">
          <template #default="{ row }">{{ row.genre || '-' }}</template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="statusType(row.status)" effect="plain">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="当前环节" width="120">
          <template #default="{ row }">
            <span class="mono">{{ row.current_stage }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="current_chapter" label="当前章节" width="90" />
        <el-table-column label="更新时间" width="170">
          <template #default="{ row }">{{ fmtTime(row.updated_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button size="small" text type="primary" @click="enter(row)">进入</el-button>
            <el-button size="small" text @click="openEdit(row)">编辑</el-button>
            <el-button size="small" text type="danger" @click="onDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!items.length && !loading" description="暂无小说项目" :image-size="80" />

      <div class="pager">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next"
          @current-change="load"
          @size-change="onSizeChange"
        />
      </div>
    </el-card>

    <!-- 新建/编辑弹窗 -->
    <el-dialog v-model="dialogVisible" :title="editing ? '编辑小说' : '新建小说'" width="560px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="书名" required>
          <el-input v-model="form.name" placeholder="如：长夜余烬" />
        </el-form-item>
        <el-form-item label="题材">
          <el-input v-model="form.genre" placeholder="如：玄幻 / 都市 / 科幻 / 悬疑" />
        </el-form-item>
        <el-form-item label="风格锚点">
          <el-input
            v-model="styleAnchorText"
            type="textarea"
            :rows="4"
            placeholder='JSON 格式，如 {"人称":"第三人称","文风":"冷峻克制","避雷":["不写感情线"]}'
          />
          <div class="form-hint">留空即可；填了会作为全书风格约束注入每一环。</div>
        </el-form-item>
        <el-form-item label="全书规划">
          <el-input
            v-model="outlineText"
            type="textarea"
            :rows="5"
            placeholder='JSON 格式，如 {"故事核":"...","因果骨架":["..."],"分章目录":["第一章 ..."]}'
          />
          <div class="form-hint">留空即可；填了会作为全书骨架注入规划环。</div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import {
  createNovel,
  deleteNovel,
  listNovels,
  updateNovel,
  type NovelProject,
} from '@/api/novel'

const router = useRouter()
const items = ref<NovelProject[]>([])
const loading = ref(false)
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)

const dialogVisible = ref(false)
const editing = ref<NovelProject | null>(null)
const saving = ref(false)
const form = reactive({ name: '', genre: '' })
const styleAnchorText = ref('')
const outlineText = ref('')

function statusLabel(s: number) {
  return s === 0 ? '草稿' : s === 1 ? '连载中' : '完结'
}
function statusType(s: number): 'info' | 'success' | 'warning' {
  return s === 0 ? 'info' : s === 1 ? 'success' : 'warning'
}
function fmtTime(t: string) {
  return t ? t.replace('T', ' ').slice(0, 19) : '-'
}

async function load() {
  loading.value = true
  try {
    const res = await listNovels({ page: page.value, page_size: pageSize.value })
    items.value = res.items
    total.value = res.total
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

function openCreate() {
  editing.value = null
  form.name = ''
  form.genre = ''
  styleAnchorText.value = ''
  outlineText.value = ''
  dialogVisible.value = true
}

function openEdit(row: NovelProject) {
  editing.value = row
  form.name = row.name
  form.genre = row.genre || ''
  styleAnchorText.value = row.style_anchor ? JSON.stringify(row.style_anchor, null, 2) : ''
  outlineText.value = row.outline ? JSON.stringify(row.outline, null, 2) : ''
  dialogVisible.value = true
}

function parseJson(text: string): Record<string, unknown> | null | undefined {
  const t = text.trim()
  if (!t) return null
  try {
    return JSON.parse(t)
  } catch {
    ElMessage.error('JSON 格式不正确，请检查')
    return undefined
  }
}

async function save() {
  if (!form.name.trim()) {
    ElMessage.warning('请填写书名')
    return
  }
  const styleAnchor = parseJson(styleAnchorText.value)
  const outline = parseJson(outlineText.value)
  if (styleAnchor === undefined || outline === undefined) return
  saving.value = true
  try {
    const payload = { name: form.name.trim(), genre: form.genre.trim() || null, style_anchor: styleAnchor, outline }
    if (editing.value) {
      await updateNovel(editing.value.id, payload)
      ElMessage.success('已保存')
    } else {
      await createNovel(payload)
      ElMessage.success('已创建')
    }
    dialogVisible.value = false
    load()
  } catch {
    /* 拦截器已提示 */
  } finally {
    saving.value = false
  }
}

function enter(row: NovelProject) {
  router.push(`/novels/${row.id}`)
}

async function onDelete(row: NovelProject) {
  await ElMessageBox.confirm(`确认删除「${row.name}」？其四本台账将一并删除。`, '删除确认', {
    type: 'warning',
    confirmButtonText: '删除',
    cancelButtonText: '取消',
  })
  try {
    await deleteNovel(row.id)
    ElMessage.success('已删除')
    load()
  } catch {
    /* 拦截器已提示 */
  }
}

function onSizeChange() {
  page.value = 1
  load()
}

onMounted(load)
</script>

<style scoped>
.page-header { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 16px; }
.page-title { margin: 0; }
.page-desc { margin: 4px 0 0; color: var(--el-text-color-secondary); font-size: 13px; }
.panel { border-radius: 10px; }
.panel :deep(.el-card__body) { padding: 16px; }
.pager { display: flex; justify-content: flex-end; margin-top: 16px; }
.mono { font-family: monospace; font-size: 12px; }
.form-hint { width: 100%; font-size: 12px; color: var(--el-text-color-secondary); line-height: 1.5; }
</style>
