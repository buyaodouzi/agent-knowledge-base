<!-- AgentManageView.vue —— Agent 管理：配置智能体（模型 + 系统提示词 + 工具/skill/mcp/知识库）。 -->
<template>
  <div class="page">
    <div class="page-header">
      <div>
        <h2 class="page-title">Agent 管理</h2>
        <p class="page-desc">配置智能体：使用哪个模型、系统提示词、可用工具。</p>
      </div>
      <div class="header-actions">
        <el-button type="primary" @click="openCreate">新增 Agent</el-button>
      </div>
    </div>

    <el-table :data="rows" class="table" empty-text="暂无 Agent">
      <el-table-column prop="name" label="名称" min-width="110" fixed="left" />
      <el-table-column prop="description" label="简介" min-width="150" show-overflow-tooltip />
      <el-table-column prop="model" label="模型" width="150" show-overflow-tooltip />
      <el-table-column prop="temperature" label="温度" width="70" />
      <el-table-column prop="system_prompt" label="系统提示词" min-width="200" show-overflow-tooltip />
      <el-table-column label="工具（内置）" min-width="130">
        <template #default="{ row }">
          <template v-if="row.tool_ids.length">
            <el-tag v-for="id in row.tool_ids" :key="id" size="small" class="cell-tag">{{ toolName(id) }}</el-tag>
          </template>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="Skill" min-width="110">
        <template #default="{ row }">
          <template v-if="row.skill_ids.length">
            <el-tag v-for="id in row.skill_ids" :key="id" size="small" class="cell-tag">{{ skillName(id) }}</el-tag>
          </template>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="MCP" min-width="110">
        <template #default="{ row }">
          <template v-if="row.mcp_ids.length">
            <el-tag v-for="id in row.mcp_ids" :key="id" size="small" class="cell-tag">{{ mcpName(id) }}</el-tag>
          </template>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="知识库" min-width="130">
        <template #default="{ row }">
          <template v-if="row.kb_ids.length">
            <el-tag v-for="id in row.kb_ids" :key="id" size="small" class="cell-tag">{{ kbName(id) }}</el-tag>
          </template>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="80">
        <template #default="{ row }">
          <el-tag size="small" :type="row.enabled === 1 ? 'success' : 'danger'">
            {{ row.enabled === 1 ? '启用' : '禁用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="150" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
          <el-button link type="danger" @click="onDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 新增/编辑弹窗 -->
    <el-dialog v-model="dialogVisible" :title="editingId ? '编辑 Agent' : '新增 Agent'" width="640px">
      <el-form label-width="100px">
        <el-form-item label="名称" required>
          <el-input v-model="form.name" placeholder="Agent 名称" />
        </el-form-item>
        <el-form-item label="简介">
          <el-input v-model="form.description" placeholder="一句话描述这个 Agent" />
        </el-form-item>
        <el-form-item label="模型" required>
          <el-select v-model="form.model" placeholder="选择模型" style="width: 100%">
            <el-option
              v-for="m in models"
              :key="m.model"
              :label="`${m.provider}${m.provider.toLowerCase() === 'ollama' ? '（本地）' : ''} / ${m.model}`"
              :value="m.model"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="系统提示词">
          <el-input v-model="form.system_prompt" type="textarea" :rows="3" placeholder="人设 / 角色 / 约束" />
        </el-form-item>
        <el-form-item label="温度">
          <el-select v-model="form.temperature" placeholder="采样温度" style="width: 100%">
            <el-option v-for="t in tempOptions" :key="t.v" :label="t.label" :value="t.v" />
          </el-select>
        </el-form-item>
        <el-form-item label="内置工具">
          <el-select v-model="form.tool_ids" multiple placeholder="选择内置工具" style="width: 100%">
            <el-option v-for="t in tools" :key="t.id" :label="t.name" :value="t.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="Skill">
          <el-select v-model="form.skill_ids" multiple placeholder="选择已发布 Skill" style="width: 100%">
            <el-option v-for="s in publishedSkills" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="MCP">
          <el-select v-model="form.mcp_ids" multiple placeholder="选择已发布 MCP" style="width: 100%">
            <el-option v-for="m in publishedMcps" :key="m.id" :label="m.name" :value="m.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="知识库">
          <el-select v-model="form.kb_ids" multiple placeholder="选择知识库" style="width: 100%">
            <el-option v-for="k in kbs" :key="k.id" :label="k.name" :value="k.id" />
          </el-select>
        </el-form-item>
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
import {
  createAgent,
  deleteAgent,
  listAgents,
  listKnowledgeBases,
  listLlmProviders,
  listTools,
  mcpsApi,
  skillsApi,
  updateAgent,
  type Agent,
  type AgentTool,
  type CatalogItem,
  type KnowledgeBaseItem,
  type LlmProvider,
} from '@/api/admin'

const rows = ref<Agent[]>([])
const models = ref<LlmProvider[]>([])
const tools = ref<AgentTool[]>([])
const skills = ref<CatalogItem[]>([])
const mcps = ref<CatalogItem[]>([])
const kbs = ref<KnowledgeBaseItem[]>([])

// Agent 采样温度下拉（温度越低越稳定——客服类；越高越发散——创意类）
const tempOptions = [
  { v: 0, label: '0 —— 最稳定（客服类 Agent）' },
  { v: 0.1, label: '0.1 —— 较稳定（合规/查询类）' },
  { v: 0.2, label: '0.2 —— 偏稳定（知识问答）' },
  { v: 0.3, label: '0.3 —— 均衡偏稳' },
  { v: 0.5, label: '0.5 —— 均衡（通用助手）' },
  { v: 0.7, label: '0.7 —— 较灵活（默认）' },
  { v: 1.0, label: '1.0 —— 灵活（创意写作）' },
  { v: 1.5, label: '1.5 —— 很灵活（头脑风暴）' },
  { v: 2.0, label: '2.0 —— 最发散（创意类 Agent）' },
]

const publishedSkills = computed(() => skills.value.filter((s) => s.status === 'published'))
const publishedMcps = computed(() => mcps.value.filter((m) => m.status === 'published'))

const toolName = (id: number) => tools.value.find((t) => t.id === id)?.name ?? `#${id}`
const skillName = (id: number) => skills.value.find((s) => s.id === id)?.name ?? `#${id}`
const mcpName = (id: number) => mcps.value.find((m) => m.id === id)?.name ?? `#${id}`
const kbName = (id: number) => kbs.value.find((k) => k.id === id)?.name ?? `#${id}`

async function load() {
  try {
    const [a, m, t, s, mc, k] = await Promise.all([
      listAgents(),
      listLlmProviders(),
      listTools(),
      skillsApi.list(),
      mcpsApi.list(),
      listKnowledgeBases(),
    ])
    rows.value = a
    models.value = m
    tools.value = t
    skills.value = s
    mcps.value = mc
    kbs.value = k
  } catch {
    ElMessage.error('加载失败')
  }
}
onMounted(load)

// ---------- 弹窗 ----------
const dialogVisible = ref(false)
const editingId = ref<number | null>(null)
const form = reactive({
  name: '',
  description: '',
  model: '',
  system_prompt: '',
  temperature: 0.7,
  tool_ids: [] as number[],
  skill_ids: [] as number[],
  mcp_ids: [] as number[],
  kb_ids: [] as number[],
  is_default: false,
  enabled: 1,
})

function resetForm() {
  form.name = ''
  form.description = ''
  form.model = models.value[0]?.model ?? ''
  form.system_prompt = ''
  form.temperature = 0.7
  form.tool_ids = []
  form.skill_ids = []
  form.mcp_ids = []
  form.kb_ids = []
  form.is_default = false
  form.enabled = 1
}

function openCreate() {
  editingId.value = null
  resetForm()
  dialogVisible.value = true
}

function openEdit(row: Agent) {
  editingId.value = row.id
  form.name = row.name
  form.description = row.description ?? ''
  form.model = row.model
  form.system_prompt = row.system_prompt ?? ''
  form.temperature = row.temperature
  form.tool_ids = [...row.tool_ids]
  form.skill_ids = [...row.skill_ids]
  form.mcp_ids = [...row.mcp_ids]
  form.kb_ids = [...row.kb_ids]
  form.is_default = row.is_default
  form.enabled = row.enabled
  dialogVisible.value = true
}

async function save() {
  if (!form.name.trim() || !form.model) {
    ElMessage.warning('请填写名称和模型')
    return
  }
  try {
    const payload = {
      name: form.name.trim(),
      description: form.description.trim() || null,
      model: form.model,
      system_prompt: form.system_prompt.trim() || null,
      temperature: form.temperature,
      tool_ids: form.tool_ids,
      skill_ids: form.skill_ids,
      mcp_ids: form.mcp_ids,
      kb_ids: form.kb_ids,
      is_default: form.is_default,
      enabled: form.enabled,
    }
    if (editingId.value) {
      await updateAgent(editingId.value, payload)
    } else {
      await createAgent(payload)
    }
    ElMessage.success('已保存')
    dialogVisible.value = false
    await load()
  } catch {
    ElMessage.error('保存失败')
  }
}

async function onDelete(row: Agent) {
  try {
    await deleteAgent(row.id)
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
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
}
.page-title {
  margin: 0 0 4px;
}
.page-desc {
  margin: 0;
  color: var(--el-text-color-secondary);
  font-size: 13px;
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
.cell-tag {
  margin-right: 4px;
}
</style>
