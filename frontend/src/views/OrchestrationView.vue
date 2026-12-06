<!-- OrchestrationView.vue —— 多 Agent 编排：指定主 Agent（分发）+ 子 Agent（执行）。 -->
<template>
  <div class="page">
    <div class="page-header">
      <div>
        <h2 class="page-title">多 Agent 编排</h2>
        <p class="page-desc">指定一个主 Agent 负责拆解与分发，若干子 Agent 负责具体执行。</p>
      </div>
      <el-button type="primary" @click="openCreate">
        <el-icon><Plus /></el-icon>
        <span>新建编排</span>
      </el-button>
    </div>

    <el-table v-loading="loading" :data="list" class="table" empty-text="暂无编排">
      <el-table-column prop="name" label="编排名称" min-width="180" />
      <el-table-column label="主 Agent" min-width="160">
        <template #default="{ row }">
          <span>{{ agentName(row.supervisor_agent_id) }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="member_count" label="子 Agent 数" width="110" align="center" />
      <el-table-column label="预算(积分)" width="110" align="center">
        <template #default="{ row }">{{ row.budget_points || '不限' }}</template>
      </el-table-column>
      <el-table-column label="人机审批" width="100" align="center">
        <template #default="{ row }">
          <el-tag :type="row.human_review ? 'warning' : 'info'" size="small">{{ row.human_review ? '开启' : '关闭' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="启用" width="80" align="center">
        <template #default="{ row }">
          <el-tag :type="row.enabled ? 'success' : 'info'" size="small">{{ row.enabled ? '启用' : '停用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="140">
        <template #default="{ row }">
          <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
          <el-button link type="danger" @click="remove(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 新建/编辑弹窗 -->
    <el-dialog v-model="dialogVisible" :title="editingId ? '编辑编排' : '新建编排'" width="640px">
      <el-form label-width="96px">
        <el-form-item label="编排名称" required>
          <el-input v-model="form.name" placeholder="如：客服问答团队" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="2" placeholder="这个编排负责什么" />
        </el-form-item>
        <el-form-item label="主 Agent" required>
          <el-select v-model="form.supervisor_agent_id" placeholder="负责协作/任务分发" style="width: 100%">
            <el-option v-for="a in agents" :key="a.id" :label="`${a.name}（${a.model}）`" :value="a.id" />
          </el-select>
          <div class="field-hint">主 Agent 负责拆解用户需求、分发给子 Agent、汇总结果。</div>
        </el-form-item>
        <el-form-item label="子 Agent">
          <div class="member-list">
            <div v-for="(m, i) in form.members" :key="i" class="member-row">
              <el-select v-model="m.agent_id" placeholder="选择子 Agent" class="member-agent">
                <el-option v-for="a in agents" :key="a.id" :label="a.name" :value="a.id" />
              </el-select>
              <el-select v-model="m.role" class="member-role">
                <el-option label="执行(worker)" value="worker" />
                <el-option label="审核(reviewer)" value="reviewer" />
              </el-select>
              <el-button link type="danger" @click="form.members.splice(i, 1)">移除</el-button>
            </div>
            <el-button size="small" @click="form.members.push({ agent_id: 0, role: 'worker', order_seq: form.members.length })">
              <el-icon><Plus /></el-icon> 添加子 Agent
            </el-button>
          </div>
          <div class="field-hint">子 Agent 负责执行主 Agent 分派的具体任务（各自绑定工具/知识库）。</div>
        </el-form-item>
        <el-form-item label="预算上限">
          <el-input-number v-model="form.budget_points" :min="0" :step="0.1" :precision="4" />
          <span class="field-hint">0 表示不限（积分）</span>
        </el-form-item>
        <el-form-item label="人机审批">
          <el-switch v-model="form.human_review" :active-value="1" :inactive-value="0" />
          <span class="field-hint">汇总完成后、返回用户前，人工确认一次</span>
        </el-form-item>
        <el-form-item label="启用">
          <el-switch v-model="form.enabled" :active-value="1" :inactive-value="0" />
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
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import {
  listOrchestrations,
  getOrchestration,
  createOrchestration,
  updateOrchestration,
  deleteOrchestration,
  listAgents,
  type OrchestrationBrief,
  type OrchestrationPayload,
} from '@/api/admin'

const loading = ref(false)
const saving = ref(false)
const list = ref<OrchestrationBrief[]>([])
const agents = ref<Array<{ id: number; name: string; model: string }>>([])

const dialogVisible = ref(false)
const editingId = ref<number | null>(null)

const form = reactive<OrchestrationPayload>({
  name: '',
  description: '',
  supervisor_agent_id: 0,
  budget_points: 0,
  human_review: 0,
  enabled: 1,
  members: [],
})

const agentMap = computed(() => new Map(agents.value.map((a) => [a.id, a.name])))
function agentName(id: number): string {
  return agentMap.value.get(id) ?? `#${id}`
}

async function load() {
  loading.value = true
  try {
    list.value = await listOrchestrations()
    agents.value = await listAgents()
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

function openCreate() {
  editingId.value = null
  Object.assign(form, {
    name: '', description: '', supervisor_agent_id: 0,
    budget_points: 0, human_review: 0, enabled: 1, members: [],
  })
  dialogVisible.value = true
}

async function openEdit(row: OrchestrationBrief) {
  editingId.value = row.id
  const d = await getOrchestration(row.id)
  Object.assign(form, {
    name: d.name, description: d.description ?? '', supervisor_agent_id: d.supervisor_agent_id,
    budget_points: d.budget_points, human_review: d.human_review, enabled: d.enabled,
    members: d.members.map((m) => ({ agent_id: m.agent_id, role: m.role, order_seq: m.order_seq })),
  })
  dialogVisible.value = true
}

async function save() {
  if (!form.name.trim()) {
    ElMessage.warning('请填写编排名称')
    return
  }
  if (!form.supervisor_agent_id) {
    ElMessage.warning('请选择主 Agent')
    return
  }
  const validMembers = form.members.filter((m) => m.agent_id)
  saving.value = true
  try {
    const payload: OrchestrationPayload = {
      name: form.name.trim(),
      description: form.description || null,
      supervisor_agent_id: form.supervisor_agent_id,
      budget_points: form.budget_points,
      human_review: form.human_review,
      enabled: form.enabled,
      members: validMembers.map((m, i) => ({ agent_id: m.agent_id, role: m.role, order_seq: i })),
    }
    if (editingId.value) {
      await updateOrchestration(editingId.value, payload)
    } else {
      await createOrchestration(payload)
    }
    ElMessage.success('已保存')
    dialogVisible.value = false
    await load()
  } catch {
    /* 拦截器已提示 */
  } finally {
    saving.value = false
  }
}

async function remove(row: OrchestrationBrief) {
  await ElMessageBox.confirm(`确定删除「${row.name}」吗？`, '删除确认', { type: 'warning' })
  await deleteOrchestration(row.id)
  ElMessage.success('已删除')
  await load()
}

onMounted(load)
</script>

<style scoped>
.page-header { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 16px; }
.page-title { margin: 0 0 4px; }
.page-desc { margin: 0; color: var(--el-text-color-secondary); font-size: 13px; }
.table { background: #fff; border-radius: 10px; }
.field-hint { font-size: 12px; color: var(--el-text-color-secondary); margin-left: 8px; }
.member-list { display: flex; flex-direction: column; gap: 8px; width: 100%; }
.member-row { display: flex; align-items: center; gap: 8px; }
.member-agent { flex: 1; }
.member-role { width: 160px; }
</style>
