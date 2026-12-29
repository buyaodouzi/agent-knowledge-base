<!-- UserManageView.vue —— 用户管理：查询 + 用户列表 + 启用禁用 + 编辑角色 + 分配模型（落库）。 -->
<template>
  <div class="page">
    <div class="page-header">
      <h2 class="page-title">用户管理</h2>
      <el-input
        v-model="keyword"
        placeholder="搜索账号 / 名称 / 邮箱"
        clearable
        class="search"
        :prefix-icon="Search"
      />
    </div>

    <el-table :data="filteredUsers" class="table" empty-text="暂无用户">
      <el-table-column prop="username" label="用户账号" min-width="120" />
      <el-table-column prop="name" label="用户名称" min-width="100" />
      <el-table-column prop="email" label="邮箱" min-width="180" />
      <el-table-column label="角色" min-width="160">
        <template #default="{ row }">
          <template v-if="row.role_ids.length">
            <el-tag
              v-for="rid in row.role_ids"
              :key="rid"
              size="small"
              class="role-tag"
            >
              {{ store.roleName(rid) }}
            </el-tag>
          </template>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'danger'" size="small">
            {{ row.is_active ? '启用' : '禁用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="模型" min-width="200">
        <template #default="{ row }">
          <template v-if="row.models?.length">
            <el-tag v-for="m in row.models" :key="m" size="small" class="model-tag">{{ m }}</el-tag>
          </template>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="Agent" min-width="220">
        <template #default="{ row }">
          <template v-if="row.agents?.length">
            <el-tag v-for="a in row.agents" :key="a" size="small" class="model-tag">{{ a }}</el-tag>
          </template>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="300">
        <template #default="{ row }">
          <el-button
            link
            :type="row.is_active ? 'warning' : 'success'"
            @click="store.toggleUserActive(row.id)"
          >
            {{ row.is_active ? '禁用' : '启用' }}
          </el-button>
          <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
          <el-button link type="primary" @click="openModel(row)">模型</el-button>
          <el-button link type="primary" @click="openAgent(row)">Agent</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 编辑角色对话框 -->
    <el-dialog v-model="editVisible" title="更改角色" width="480px">
      <p class="dialog-user">
        用户：{{ editingUser?.name }}（{{ editingUser?.username }}）
      </p>
      <el-form label-width="55px">
        <el-form-item label="角色">
          <el-select v-model="editRoleIds" multiple placeholder="选择角色（可多选）">
            <el-option v-for="r in store.roles" :key="r.id" :label="r.name" :value="r.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editVisible = false">取消</el-button>
        <el-button type="primary" @click="saveEdit">保存</el-button>
      </template>
    </el-dialog>

    <!-- 分配模型对话框 -->
    <el-dialog v-model="modelVisible" title="分配模型" width="480px">
      <p class="dialog-user">
        用户：{{ modelUser?.name }}（{{ modelUser?.username }}）
      </p>
      <el-form label-width="55px">
        <el-form-item label="模型">
          <el-select
            v-model="editModelIds"
            multiple
            placeholder="选择已启用的模型（可多选）"
            style="width: 100%"
          >
            <el-option v-for="m in enabledModels" :key="m.id" :label="m.model" :value="m.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="modelVisible = false">取消</el-button>
        <el-button type="primary" @click="saveModels">保存</el-button>
      </template>
    </el-dialog>

    <!-- 分配 Agent 对话框 -->
    <el-dialog v-model="agentVisible" title="分配 Agent" width="520px">
      <p class="dialog-user">
        用户：{{ agentUser?.name }}（{{ agentUser?.username }}）
      </p>
      <el-form label-width="55px">
        <el-form-item label="Agent">
          <el-select
            v-model="editAgentIds"
            multiple
            placeholder="选择已启用的 Agent（可多选）"
            style="width: 100%"
          >
            <el-option
              v-for="a in enabledAgents"
              :key="a.id"
              :label="a.name"
              :value="a.id"
            >
              <span class="agent-opt-name">{{ a.name }}</span>
              <el-tag
                size="small"
                :type="agentKindMeta(a.kind).type"
                class="agent-opt-tag"
              >
                {{ agentKindMeta(a.kind).label }}
              </el-tag>
              <el-tag v-if="a.model" size="small" type="info" class="agent-opt-tag">
                {{ a.model }}
              </el-tag>
            </el-option>
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="agentVisible = false">取消</el-button>
        <el-button type="primary" @click="saveAgents">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Search } from '@element-plus/icons-vue'

import {
  getUserAgents,
  getUserModels,
  listAgents,
  listLlmProviders,
  setUserAgents,
  setUserModels,
  type AdminUser,
  type Agent,
  type LlmProvider,
} from '@/api/admin'
import { useAdminStore } from '@/stores/admin'

const store = useAdminStore()

onMounted(() => {
  store.loadAll()
})

const keyword = ref('')
const editVisible = ref(false)
const editingUser = ref<AdminUser | null>(null)
const editRoleIds = ref<number[]>([])

// 已启用的模型（来自后端 /llm-providers，enabled=1）
const enabledModels = ref<LlmProvider[]>([])

// 分配模型弹窗
const modelVisible = ref(false)
const modelUser = ref<AdminUser | null>(null)
const editModelIds = ref<number[]>([])

// 已启用的 Agent（来自后端 /agents，enabled=1）
const enabledAgents = ref<Agent[]>([])

// 分配 Agent 弹窗
const agentVisible = ref(false)
const agentUser = ref<AdminUser | null>(null)
const editAgentIds = ref<number[]>([])

const filteredUsers = computed(() => {
  const k = keyword.value.trim().toLowerCase()
  if (!k) return store.users
  return store.users.filter(
    (u) =>
      u.username.toLowerCase().includes(k) ||
      u.name.toLowerCase().includes(k) ||
      (u.email ?? '').toLowerCase().includes(k),
  )
})

function openEdit(row: AdminUser) {
  editingUser.value = row
  editRoleIds.value = [...row.role_ids]
  editVisible.value = true
}

function saveEdit() {
  if (editingUser.value) {
    store.updateUserRoles(editingUser.value.id, editRoleIds.value)
    ElMessage.success('角色已更新')
  }
  editVisible.value = false
}

async function openModel(row: AdminUser) {
  modelUser.value = row
  try {
    const [all, assigned] = await Promise.all([
      listLlmProviders(),
      getUserModels(row.id),
    ])
    enabledModels.value = all.filter((m) => m.enabled === 1)
    // 已分配则回显；否则默认选择第一个已启用模型
    editModelIds.value = assigned.length
      ? [...assigned]
      : enabledModels.value[0]
        ? [enabledModels.value[0].id]
        : []
  } catch {
    enabledModels.value = []
    editModelIds.value = []
  }
  modelVisible.value = true
}

async function saveModels() {
  if (!modelUser.value) return
  try {
    await setUserModels(modelUser.value.id, editModelIds.value)
    ElMessage.success('已保存')
    modelVisible.value = false
    await store.reloadAdmin()
  } catch {
    ElMessage.error('保存失败')
  }
}

function agentKindMeta(kind: string): { type: string; label: string } {
  if (kind === 'supervisor') return { type: 'warning', label: '多Agent·主控' }
  if (kind === 'member') return { type: 'info', label: '多Agent·成员' }
  return { type: 'success', label: '单Agent' }
}

async function openAgent(row: AdminUser) {
  agentUser.value = row
  try {
    const [all, assigned] = await Promise.all([
      listAgents(),
      getUserAgents(row.id),
    ])
    enabledAgents.value = all.filter((a) => a.enabled === 1)
    editAgentIds.value = [...assigned]
  } catch {
    enabledAgents.value = []
    editAgentIds.value = []
  }
  agentVisible.value = true
}

async function saveAgents() {
  if (!agentUser.value) return
  try {
    await setUserAgents(agentUser.value.id, editAgentIds.value)
    ElMessage.success('已保存')
    agentVisible.value = false
    await store.reloadAdmin()
  } catch {
    ElMessage.error('保存失败')
  }
}
</script>

<style scoped>
.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}
.page-title {
  margin: 0;
}
.search {
  width: 280px;
}
.table {
  background: #fff;
  border-radius: 8px;
}
.role-tag,
.model-tag {
  margin-right: 6px;
}
.dialog-user {
  margin: 0 0 12px;
  color: var(--el-text-color-secondary);
}
.agent-opt-name {
  margin-right: 8px;
}
.agent-opt-tag {
  margin-right: 6px;
}
</style>
