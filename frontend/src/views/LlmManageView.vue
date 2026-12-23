<!-- LlmManageView.vue —— 模型管理：新增（按厂商批量）/ 编辑（Key 与启停）/ 删除，已接后端。 -->
<template>
  <div class="page">
    <div class="page-header">
      <div>
        <h2 class="page-title">模型管理</h2>
      </div>
      <div class="header-actions">
        <el-button type="primary" @click="openCreate">新增模型</el-button>
      </div>
    </div>

    <el-table :data="sortedRows" class="table" empty-text="暂无模型">
      <el-table-column prop="provider" label="厂商" width="140" />
      <el-table-column prop="model" label="模型名" min-width="180" />
      <el-table-column prop="api_base" label="接口地址" min-width="240" />
      <el-table-column label="密钥" width="130">
        <template #default="{ row }">
          {{ row.has_key ? row.api_key_masked : '-' }}
        </template>
      </el-table-column>
      <el-table-column label="默认" width="80">
        <template #default="{ row }">
          <el-tag v-if="row.is_default === 1" size="small" type="warning">默认</el-tag>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag size="small" :type="row.enabled === 1 ? 'success' : 'danger'">
            {{ row.enabled === 1 ? '启用' : '停用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="150">
        <template #default="{ row }">
          <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
          <el-button link type="danger" @click="onDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 新增模型弹窗：选厂商 → 静态展示该厂商所有模型 → 填 Key 一次性批量入库 -->
    <el-dialog v-model="createVisible" title="新增模型" width="520px">
      <el-form label-width="70px" autocomplete="off">
        <el-form-item label="厂商" required>
          <el-select v-model="createForm.vendor" placeholder="请选择厂商" style="width: 100%">
            <el-option v-for="v in vendorOptions" :key="v" :label="v" :value="v" />
          </el-select>
        </el-form-item>
        <el-form-item label="模型" required>
          <el-select
            v-if="isOllama"
            v-model="createForm.customModel"
            placeholder="选择本地 Ollama 模型"
            :loading="ollamaLoading"
            filterable
            clearable
            style="width: 100%"
          >
            <el-option v-for="m in ollamaModels" :key="m" :label="m" :value="m" />
          </el-select>
          <div v-else-if="modelOptions.length" class="model-list">
            <el-tag v-for="m in modelOptions" :key="m" size="small" class="model-tag">{{ m }}</el-tag>
          </div>
          <el-input
            v-else
            v-model="createForm.customModel"
            placeholder="输入模型名，如 qwen3:32b / bge-m3"
          />
          <div v-if="modelHint" class="model-hint">{{ modelHint }}</div>
        </el-form-item>
        <el-form-item label="密钥">
          <el-input
            v-model="createForm.apiKey"
            type="text"
            :class="{ 'masked-input': !revealCreateKey }"
            autocomplete="off"
            placeholder="API Key（加密存储，本地模型可留空）"
          >
            <template #suffix>
              <el-icon class="eye-toggle" @click="revealCreateKey = !revealCreateKey">
                <Hide v-if="revealCreateKey" />
                <View v-else />
              </el-icon>
            </template>
          </el-input>
        </el-form-item>
        <el-form-item v-if="isOllama" label="温度">
          <el-select v-model="createForm.temperature" placeholder="全局默认" clearable style="width: 100%">
            <el-option v-for="t in tempOptions" :key="t" :label="String(t)" :value="t" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="isOllama" label="上下文">
          <el-select v-model="createForm.num_ctx" placeholder="全局默认" clearable style="width: 100%">
            <el-option v-for="c in ctxOptions" :key="c.value" :label="c.label" :value="c.value" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmCreate">确定</el-button>
      </template>
    </el-dialog>

    <!-- 编辑模型弹窗：只改 Key 与 启用/停用 -->
    <el-dialog v-model="editVisible" title="编辑模型" width="520px">
      <el-form label-width="70px" autocomplete="off">
        <el-form-item label="厂商">
          <el-input :model-value="editingRow?.provider" disabled />
        </el-form-item>
        <el-form-item label="模型">
          <el-input :model-value="editingRow?.model" disabled />
        </el-form-item>
        <el-form-item label="密钥">
          <el-input
            v-model="editForm.apiKey"
            type="text"
            :class="{ 'masked-input': !revealEditKey }"
            autocomplete="off"
            placeholder="留空则不修改"
          >
            <template #suffix>
              <el-icon class="eye-toggle" @click="revealEditKey = !revealEditKey">
                <Hide v-if="revealEditKey" />
                <View v-else />
              </el-icon>
            </template>
          </el-input>
        </el-form-item>
        <el-form-item v-if="isEditingOllama" label="温度">
          <el-select v-model="editForm.temperature" placeholder="全局默认" clearable style="width: 100%">
            <el-option v-for="t in tempOptions" :key="t" :label="String(t)" :value="t" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="isEditingOllama" label="上下文">
          <el-select v-model="editForm.num_ctx" placeholder="全局默认" clearable style="width: 100%">
            <el-option v-for="c in ctxOptions" :key="c.value" :label="c.label" :value="c.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="editForm.enabled" active-text="启用" inactive-text="停用" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmEdit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Hide, View } from '@element-plus/icons-vue'
import {
  createLlmProvider,
  deleteLlmProvider,
  getLlmCatalog,
  getOllamaModels,
  listLlmProviders,
  updateLlmProvider,
  type LlmProvider,
  type ModelCatalogItem,
} from '@/api/admin'

const rows = ref<LlmProvider[]>([])
const catalog = ref<ModelCatalogItem[]>([])

const vendorOptions = computed(() => catalog.value.map((c) => c.provider))
const vendorModels = computed<Record<string, string[]>>(() =>
  Object.fromEntries(catalog.value.map((c) => [c.provider, c.models])),
)
const vendorApiBase = computed<Record<string, string>>(() =>
  Object.fromEntries(catalog.value.map((c) => [c.provider, c.api_base])),
)

const sortedRows = computed(() =>
  [...rows.value].sort(
    (a, b) => a.provider.localeCompare(b.provider) || a.model.localeCompare(b.model),
  ),
)

async function load() {
  try {
    const [list, cat] = await Promise.all([listLlmProviders(), getLlmCatalog()])
    rows.value = list
    catalog.value = cat
  } catch {
    ElMessage.error('加载模型列表失败')
  }
}

onMounted(load)

// ---------- 温度 / 上下文 下拉选项（仅本地 Ollama 对话模型）----------
const tempOptions = [0, 0.1, 0.2, 0.3, 0.5, 0.7, 1.0, 1.5, 2.0]
const ctxOptions = [
  { label: '2048 —— 最快、显存最低，适合短问答', value: 2048 },
  { label: '4096 —— 较短上下文', value: 4096 },
  { label: '8192 —— 中等，适合一般文档', value: 8192 },
  { label: '16384 —— 适合较长文档', value: 16384 },
  { label: '32768 —— 长文档/长对话，更耗显存', value: 32768 },
  { label: '65536 —— 很长上下文，显存占用高、速度慢', value: 65536 },
  { label: '131072 —— 最大上下文，最慢、显存最高', value: 131072 },
]

// ---------- 新增（按厂商批量入库）----------
const createVisible = ref(false)
const createForm = reactive({
  vendor: '',
  apiKey: '',
  customModel: '',
  temperature: null as number | null,
  num_ctx: null as number | null,
})
const revealCreateKey = ref(false)

const modelOptions = computed(() => vendorModels.value[createForm.vendor] ?? [])
const isOllama = computed(() => createForm.vendor === 'Ollama')

const ollamaModels = ref<string[]>([])
const ollamaLoading = ref(false)
const ollamaError = ref(false)

const modelHint = computed(() => {
  if (isOllama.value) {
    if (ollamaLoading.value) return ''
    if (ollamaError.value) {
      return '无法连接本地 Ollama（请确认 Ollama 已启动且 backend 可访问 host.docker.internal:11434）'
    }
    return ollamaModels.value.length ? '' : '本地 Ollama 暂无模型'
  }
  return modelOptions.value.length ? '' : '本地 / 自定义厂商需手动输入模型名'
})

async function loadOllamaModels() {
  ollamaLoading.value = true
  ollamaError.value = false
  ollamaModels.value = []
  try {
    ollamaModels.value = await getOllamaModels()
  } catch {
    ollamaError.value = true
  } finally {
    ollamaLoading.value = false
  }
}

watch(
  () => createForm.vendor,
  (v) => {
    createForm.customModel = ''
    createForm.temperature = null
    createForm.num_ctx = null
    if (v === 'Ollama') {
      loadOllamaModels()
    }
  },
)

function openCreate() {
  createForm.vendor = catalog.value[0]?.provider ?? ''
  createForm.apiKey = ''
  createForm.customModel = ''
  createForm.temperature = null
  createForm.num_ctx = null
  revealCreateKey.value = false
  createVisible.value = true
}

async function confirmCreate() {
  if (!createForm.vendor) {
    ElMessage.warning('请选择厂商')
    return
  }
  const models = vendorModels.value[createForm.vendor] ?? []
  const existing = new Set(
    rows.value.filter((r) => r.provider === createForm.vendor).map((r) => r.model),
  )

  let toCreate: string[]
  if (models.length > 0) {
    // 目录厂商（云）：批量入库该厂商全部未存在的模型；需要 API Key
    if (!createForm.apiKey) {
      ElMessage.warning('请输入密钥')
      return
    }
    toCreate = models.filter((m) => !existing.has(m))
  } else {
    // 本地 / 自定义厂商（如 Ollama）：手动输入单个模型名；Key 可留空
    const name = createForm.customModel.trim()
    if (!name) {
      ElMessage.warning('请输入模型名')
      return
    }
    if (existing.has(name)) {
      ElMessage.info('该模型已存在')
      return
    }
    toCreate = [name]
  }

  if (toCreate.length === 0) {
    ElMessage.info('该厂商的模型已全部存在')
    createVisible.value = false
    return
  }
  try {
    await Promise.all(
      toCreate.map((m) =>
        createLlmProvider({
          provider: createForm.vendor,
          model: m,
          api_base: vendorApiBase.value[createForm.vendor] ?? '',
          api_key: createForm.apiKey || undefined,
          temperature: createForm.temperature ?? undefined,
          num_ctx: createForm.num_ctx ?? undefined,
        }),
      ),
    )
    ElMessage.success(`已新增 ${toCreate.length} 个模型`)
    createVisible.value = false
    await load()
  } catch {
    ElMessage.error('新增失败')
  }
}

// ---------- 编辑（仅 Key 与 启用/停用）----------
const editVisible = ref(false)
const editingId = ref<number | null>(null)
const editingRow = ref<LlmProvider | null>(null)
const editForm = reactive({
  apiKey: '',
  enabled: true,
  temperature: null as number | null,
  num_ctx: null as number | null,
})
const revealEditKey = ref(false)
const isEditingOllama = computed(() => editingRow.value?.provider === 'Ollama')

function openEdit(row: LlmProvider) {
  editingId.value = row.id
  editingRow.value = row
  editForm.apiKey = ''
  editForm.enabled = row.enabled === 1
  editForm.temperature = row.temperature ?? null
  editForm.num_ctx = row.num_ctx ?? null
  revealEditKey.value = false
  editVisible.value = true
}

async function confirmEdit() {
  const row = rows.value.find((r) => r.id === editingId.value)
  if (!row) return
  try {
    await updateLlmProvider(row.id, {
      api_key: editForm.apiKey || undefined,
      temperature: isEditingOllama.value ? editForm.temperature ?? null : null,
      num_ctx: isEditingOllama.value ? editForm.num_ctx ?? null : null,
      enabled: editForm.enabled ? 1 : 0,
    })
    ElMessage.success('已保存')
    editVisible.value = false
    await load()
  } catch {
    ElMessage.error('保存失败')
  }
}

// ---------- 删除（二次确认）----------
function onDelete(row: LlmProvider) {
  ElMessageBox.confirm(`确定删除模型「${row.model}」吗？删除后不可恢复。`, '删除确认', {
    confirmButtonText: '删除',
    cancelButtonText: '取消',
    type: 'warning',
  })
    .then(async () => {
      await deleteLlmProvider(row.id)
      ElMessage.success('已删除')
      await load()
    })
    .catch(() => {})
}
</script>

<style scoped>
.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
}
.page-title {
  margin: 0;
}
.header-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}
.table {
  background: #fff;
  border-radius: 8px;
}
.model-list {
  min-height: 24px;
}
.model-hint {
  color: var(--el-text-color-secondary);
  font-size: 12px;
  margin-top: 4px;
}
.model-tag {
  margin-right: 6px;
}
.model-empty {
  color: var(--el-text-color-secondary);
  font-size: 13px;
}
.eye-toggle {
  cursor: pointer;
  color: var(--el-text-color-secondary);
}
/* 用 type=text + CSS 掩码规避浏览器密码管理器 */
.masked-input :deep(.el-input__inner) {
  -webkit-text-security: disc;
}
</style>
