<!-- ToolManageView.vue —— 工具管理：内置工具注册表（声明式 http/expression），供新增 Agent 时选择。 -->
<template>
  <div class="page">
    <div class="page-header">
      <h2 class="page-title">工具管理</h2>
      <div class="header-actions">
        <el-input v-model="keyword" placeholder="搜索工具编码 / 名称" clearable class="search" :prefix-icon="Search" />
        <el-button type="primary" @click="openCreate">新增工具</el-button>
      </div>
    </div>

    <el-table :data="filtered" class="table" empty-text="暂无工具">
      <el-table-column prop="code" label="编码" min-width="140" />
      <el-table-column prop="name" label="名称" min-width="120" />
      <el-table-column prop="description" label="描述" min-width="220" show-overflow-tooltip />
      <el-table-column label="类型" width="100">
        <template #default="{ row }">
          <el-tag size="small" :type="row.tool_type === 'http' ? 'primary' : 'warning'">
            {{ row.tool_type === 'http' ? 'HTTP' : '表达式' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag size="small" :type="row.enabled === 1 ? 'success' : 'danger'">
            {{ row.enabled === 1 ? '启用' : '禁用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="140">
        <template #default="{ row }">
          <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
          <el-button link type="danger" @click="onDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 新增/编辑弹窗 -->
    <el-dialog v-model="dialogVisible" :title="editingId ? '编辑工具' : '新增工具'" width="620px">
      <el-form label-width="100px">
        <el-form-item label="编码" required>
          <el-input v-model="form.code" placeholder="如 get_weather（唯一标识，字母数字下划线）" :disabled="!!editingId" />
        </el-form-item>
        <el-form-item label="名称" required>
          <el-input v-model="form.name" placeholder="给模型看的函数名" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="2" placeholder="说明什么场景该用它，会进提示词" />
        </el-form-item>
        <el-form-item label="类型" required>
          <el-radio-group v-model="form.tool_type">
            <el-radio value="http">HTTP 调用</el-radio>
            <el-radio value="expression">表达式</el-radio>
          </el-radio-group>
        </el-form-item>

        <template v-if="form.tool_type === 'http'">
          <el-form-item label="方法">
            <el-select v-model="form.method" style="width: 160px">
              <el-option value="GET" label="GET" />
              <el-option value="POST" label="POST" />
            </el-select>
          </el-form-item>
          <el-form-item label="地址" required>
            <el-input v-model="form.url" placeholder="/api/xxx 或 http://...，可用 {{参数}} 占位" />
          </el-form-item>
          <el-form-item label="请求头(JSON)">
            <el-input v-model="form.headersText" type="textarea" :rows="2" placeholder='可选，如 {"Content-Type":"application/json"}' />
          </el-form-item>
          <el-form-item label="请求体模板">
            <el-input v-model="form.body_template" type="textarea" :rows="3" placeholder='POST 时填，可用 {{参数}} 占位，如 {"query":"{{query}}"}' />
          </el-form-item>
        </template>
        <template v-else>
          <el-form-item label="表达式模板" required>
            <el-input v-model="form.expression_template" placeholder='如 {{expression}}，支持 + - * / // % ** 和括号' />
          </el-form-item>
        </template>

        <el-form-item label="启用">
          <el-switch v-model="form.enabled" :active-value="1" :inactive-value="0" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import {
  createTool,
  deleteTool,
  listTools,
  updateTool,
  type AgentTool,
  type ToolPayload,
} from '@/api/admin'

const rows = ref<AgentTool[]>([])
const keyword = ref('')

const filtered = computed(() => {
  const k = keyword.value.trim().toLowerCase()
  if (!k) return rows.value
  return rows.value.filter(
    (t) => t.code.toLowerCase().includes(k) || t.name.toLowerCase().includes(k),
  )
})

async function load() {
  try {
    rows.value = await listTools()
  } catch {
    ElMessage.error('加载工具列表失败')
  }
}
onMounted(load)

// ---------- 弹窗 ----------
const dialogVisible = ref(false)
const editingId = ref<number | null>(null)
const form = reactive({
  code: '',
  name: '',
  description: '',
  tool_type: 'http',
  method: 'POST',
  url: '',
  headersText: '',
  body_template: '',
  expression_template: '',
  enabled: 1,
})

function resetForm() {
  form.code = ''
  form.name = ''
  form.description = ''
  form.tool_type = 'http'
  form.method = 'POST'
  form.url = ''
  form.headersText = ''
  form.body_template = ''
  form.expression_template = ''
  form.enabled = 1
}

function openCreate() {
  editingId.value = null
  resetForm()
  dialogVisible.value = true
}

function openEdit(row: AgentTool) {
  editingId.value = row.id
  form.code = row.code
  form.name = row.name
  form.description = row.description ?? ''
  form.tool_type = row.tool_type
  form.method = row.method ?? 'POST'
  form.url = row.url ?? ''
  form.headersText = row.headers ? JSON.stringify(row.headers) : ''
  form.body_template = row.body_template ?? ''
  form.expression_template = row.expression_template ?? ''
  form.enabled = row.enabled
  dialogVisible.value = true
}

function buildPayload(): ToolPayload {
  let headers: Record<string, unknown> | undefined
  if (form.headersText.trim()) {
    try {
      headers = JSON.parse(form.headersText.trim())
    } catch {
      ElMessage.warning('请求头不是合法 JSON')
      throw new Error('bad headers')
    }
  }
  return {
    code: form.code.trim(),
    name: form.name.trim(),
    description: form.description.trim() || null,
    tool_type: form.tool_type,
    method: form.tool_type === 'http' ? form.method : null,
    url: form.tool_type === 'http' ? form.url.trim() : null,
    headers: form.tool_type === 'http' ? headers : null,
    body_template: form.tool_type === 'http' ? form.body_template : null,
    expression_template: form.tool_type === 'expression' ? form.expression_template : null,
    enabled: form.enabled,
  }
}

async function save() {
  if (!form.code.trim() || !form.name.trim()) {
    ElMessage.warning('请填写编码和名称')
    return
  }
  try {
    const payload = buildPayload()
    if (editingId.value) {
      await updateTool(editingId.value, payload)
    } else {
      await createTool(payload)
    }
    ElMessage.success('已保存')
    dialogVisible.value = false
    await load()
  } catch (e) {
    if ((e as Error).message !== 'bad headers') ElMessage.error('保存失败')
  }
}

async function onDelete(row: AgentTool) {
  try {
    await deleteTool(row.id)
    ElMessage.success('已删除')
    await load()
  } catch {
    ElMessage.error('删除失败')
  }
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
.search {
  width: 240px;
}
.table {
  background: #fff;
  border-radius: 8px;
}
</style>
