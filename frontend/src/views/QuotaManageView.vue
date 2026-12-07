<!-- QuotaManageView.vue —— 额度管理：额度=积分(1元=100积分)，消费按模型积分率扣积分。 -->
<template>
  <div class="page">
    <div class="page-header">
      <h2 class="page-title">额度管理</h2>
      <div class="header-actions">
        <el-input
          v-model="keyword"
          placeholder="搜索用户名 / 用户账号"
          clearable
          class="search"
          :prefix-icon="Search"
        />
        <el-button type="primary" @click="openCreate">新增额度</el-button>
      </div>
    </div>

    <!-- 额度概览 -->
    <div class="quota-summary">
      <div class="summary-item">
        <span class="summary-label">
          总额度
          <el-icon class="edit-icon" @click="openPoolEdit"><Edit /></el-icon>
        </span>
        <span class="summary-value">{{ formatQuota(totalQuota) }}</span>
      </div>
      <div class="summary-item">
        <span class="summary-label">已分配额度</span>
        <span class="summary-value">{{ formatQuota(allocated) }}</span>
      </div>
      <div class="summary-item">
        <span class="summary-label">剩余额度</span>
        <span class="summary-value">{{ formatQuota(remaining) }}</span>
      </div>
    </div>

    <el-table :data="filtered" class="table" empty-text="暂无数据">
      <el-table-column prop="name" label="用户名" min-width="120" />
      <el-table-column prop="username" label="用户账号" min-width="120" />
      <el-table-column label="模型" min-width="240">
        <template #default="{ row }">
          <el-tag v-for="m in row.models" :key="m" size="small" class="model-tag">{{ m }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="总额度" width="130" align="right">
        <template #default="{ row }">{{ formatQuota(row.quotaPoints) }}</template>
      </el-table-column>
      <el-table-column label="已用" width="130" align="right">
        <template #default="{ row }">{{ formatQuota(row.usedPoints) }}</template>
      </el-table-column>
      <el-table-column label="剩余" width="130" align="right">
        <template #default="{ row }">{{ formatQuota(row.quotaPoints - row.usedPoints) }}</template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag size="small" :type="row.enabled ? 'success' : 'danger'">
            {{ row.enabled ? '启用' : '停用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="190">
        <template #default="{ row }">
          <el-button link type="primary" :disabled="!row.enabled" @click="openEdit(row)">编辑</el-button>
          <el-button link :type="row.enabled ? 'warning' : 'success'" @click="toggleEnabled(row)">
            {{ row.enabled ? '停用' : '启用' }}
          </el-button>
          <el-button link type="primary" @click="openUsage(row)">用量</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 设置总额度弹窗 -->
    <el-dialog v-model="poolVisible" title="设置总额度（额度）" width="420px">
      <el-form label-width="90px">
        <el-form-item label="总额度">
          <el-input-number
            v-model="poolForm.total"
            :min="0"
            :step="1000"
            :precision="2"
            :controls="false"
            style="width: 100%"
            placeholder="额度（积分）"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="poolVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmPool">保存</el-button>
      </template>
    </el-dialog>

    <!-- 新增额度弹窗 -->
    <el-dialog v-model="createVisible" title="新增额度" width="520px">
      <el-form label-width="80px">
        <el-form-item label="用户" required>
          <el-select v-model="createForm.userId" placeholder="请选择用户" style="width: 100%">
            <el-option
              v-for="u in availableForCreate"
              :key="u.user_id"
              :label="`${u.name}（${u.username}）`"
              :value="u.user_id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="模型">
          <div class="model-list">
            <template v-if="selectedUser?.models.length">
              <el-tag v-for="m in selectedUser.models" :key="m" size="small" class="model-tag">{{ m }}</el-tag>
            </template>
            <span v-else class="model-empty">该用户未分配模型</span>
          </div>
        </el-form-item>
        <el-form-item label="额度" required>
          <el-select v-model="createForm.quotaPoints" style="width: 100%">
            <el-option v-for="n in QUOTA_OPTIONS" :key="n" :label="String(n)" :value="n" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmCreate">确定</el-button>
      </template>
    </el-dialog>

    <!-- 编辑额度弹窗：追加额度 -->
    <el-dialog v-model="editVisible" title="编辑额度" width="520px">
      <el-form label-width="80px">
        <el-form-item label="用户">
          <el-input :model-value="editingRow ? `${editingRow.name}（${editingRow.username}）` : ''" disabled />
        </el-form-item>
        <el-form-item label="模型">
          <el-input :model-value="editingRow?.models.join('、')" disabled />
        </el-form-item>
        <el-form-item label="追加额度">
          <el-select v-model="editForm.addPoints" style="width: 100%">
            <el-option v-for="n in QUOTA_OPTIONS" :key="n" :label="String(n)" :value="n" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmEdit">保存</el-button>
      </template>
    </el-dialog>

    <!-- 用量明细弹窗 -->
    <el-dialog v-model="usageVisible" :title="`用量明细：${usageUser?.name ?? ''}`" width="820px">
      <div class="usage-toolbar">
        <el-select v-model="usageTimeRange" style="width: 140px">
          <el-option v-for="p in TIME_PRESETS" :key="p.value" :label="p.label" :value="p.value" />
        </el-select>
        <el-date-picker
          v-if="usageTimeRange === 'custom'"
          v-model="usageCustomRange"
          type="daterange"
          value-format="YYYY-MM-DD"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          style="width: 260px"
        />
      </div>
      <el-table :data="usageRows" v-loading="usageLoading" class="usage-table" empty-text="暂无用量数据">
        <el-table-column prop="model" label="模型" min-width="150" />
        <el-table-column prop="count" label="请求次数" width="90" align="right" />
        <el-table-column label="输入 token" width="110" align="right">
          <template #default="{ row }">{{ formatInt(row.promptTokens) }}</template>
        </el-table-column>
        <el-table-column label="输出 token" width="110" align="right">
          <template #default="{ row }">{{ formatInt(row.completionTokens) }}</template>
        </el-table-column>
        <el-table-column label="合计 token" width="110" align="right">
          <template #default="{ row }">{{ formatInt(row.totalTokens) }}</template>
        </el-table-column>
        <el-table-column label="消耗额度" width="130" align="right">
          <template #default="{ row }">{{ formatQuota(row.points) }}</template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Edit, Search } from '@element-plus/icons-vue'
import {
  getQuotaPool,
  listQuota,
  listUsersWithModels,
  queryUsage,
  setQuotaPool,
  upsertQuota,
  type UserWithModels,
} from '@/api/admin'

interface QuotaRow {
  userId: number
  name: string
  username: string
  models: string[]
  modelIds: number[]
  quotaPoints: number
  usedPoints: number
  enabled: boolean
}

interface UsageRow {
  model: string
  count: number
  promptTokens: number
  completionTokens: number
  totalTokens: number
  points: number
}

// 额度档位下拉（额度=积分）
const QUOTA_OPTIONS = [1000, 3000, 5000, 10000]

const TIME_PRESETS = [
  { value: 'today', label: '今天' },
  { value: 'yesterday', label: '昨天' },
  { value: 'last3days', label: '近三天' },
  { value: 'last7days', label: '近7天' },
  { value: 'last30days', label: '近30天' },
  { value: 'thisMonth', label: '本月' },
  { value: 'lastMonth', label: '上月' },
  { value: 'custom', label: '自定义' },
]

const rows = ref<QuotaRow[]>([])
const usersWithModels = ref<UserWithModels[]>([])
const totalQuota = ref(0)

const allocated = computed(() => rows.value.reduce((sum, r) => sum + r.quotaPoints, 0))
const remaining = computed(() => totalQuota.value - allocated.value)

const keyword = ref('')

const filtered = computed(() => {
  const k = keyword.value.trim().toLowerCase()
  const list = [...rows.value].sort((a, b) => a.name.localeCompare(b.name, 'zh-Hans-CN'))
  if (!k) return list
  return list.filter(
    (r) => r.name.toLowerCase().includes(k) || r.username.toLowerCase().includes(k),
  )
})

function formatQuota(n: number): string {
  return n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}
function formatInt(n: number): string {
  return n.toLocaleString('en-US')
}

async function load() {
  try {
    const [quotaList, uwm, pool] = await Promise.all([
      listQuota(),
      listUsersWithModels(),
      getQuotaPool(),
    ])
    rows.value = quotaList.map((q) => ({
      userId: q.user_id,
      name: q.name,
      username: q.username,
      models: q.models,
      modelIds: q.model_ids,
      quotaPoints: q.quota_points,
      usedPoints: q.used_points,
      enabled: q.enabled === 1,
    }))
    usersWithModels.value = uwm
    totalQuota.value = pool.total_quota
  } catch {
    ElMessage.error('加载额度列表失败')
  }
}

onMounted(load)

// ---------- 总额度设置 ----------
const poolVisible = ref(false)
const poolForm = reactive({ total: 0 })

function openPoolEdit() {
  poolForm.total = totalQuota.value
  poolVisible.value = true
}

async function confirmPool() {
  try {
    await setQuotaPool(poolForm.total)
    totalQuota.value = poolForm.total
    ElMessage.success('已保存')
    poolVisible.value = false
  } catch {
    ElMessage.error('保存失败')
  }
}

// ---------- 新增 ----------
const createVisible = ref(false)
const createForm = reactive<{ userId: number | undefined; quotaPoints: number }>({
  userId: undefined,
  quotaPoints: 1000,
})
const selectedUser = computed(() =>
  usersWithModels.value.find((u) => u.user_id === createForm.userId),
)

// 新增额度下拉：已启用 + 已配置模型 + 无额度（尚未出现在额度列表中）
const availableForCreate = computed(() =>
  usersWithModels.value.filter((u) => !rows.value.some((r) => r.userId === u.user_id)),
)

function openCreate() {
  createForm.userId = availableForCreate.value[0]?.user_id
  createForm.quotaPoints = 1000
  createVisible.value = true
}

async function confirmCreate() {
  if (!createForm.userId) {
    ElMessage.warning('请选择用户')
    return
  }
  const user = selectedUser.value
  if (!user || user.model_ids.length === 0) {
    ElMessage.warning('该用户未分配模型')
    return
  }
  try {
    await upsertQuota(createForm.userId, {
      quota_points: createForm.quotaPoints,
      enabled: 1,
      model_ids: user.model_ids,
    })
    ElMessage.success('已保存')
    createVisible.value = false
    await load()
  } catch {
    ElMessage.error('保存失败')
  }
}

// ---------- 编辑（追加额度）----------
const editVisible = ref(false)
const editingId = ref<number | null>(null)
const editingRow = ref<QuotaRow | null>(null)
const editForm = reactive({ addPoints: 1000 })

function openEdit(row: QuotaRow) {
  editingId.value = row.userId
  editingRow.value = row
  editForm.addPoints = 1000
  editVisible.value = true
}

async function confirmEdit() {
  const row = rows.value.find((r) => r.userId === editingId.value)
  if (!row) return
  if (editForm.addPoints > remaining.value) {
    ElMessage.warning('剩余额度不足')
    return
  }
  try {
    await upsertQuota(row.userId, {
      quota_points: row.quotaPoints + editForm.addPoints,
      enabled: row.enabled ? 1 : 0,
      model_ids: row.modelIds,
    })
    ElMessage.success('已追加额度')
    editVisible.value = false
    await load()
  } catch {
    ElMessage.error('保存失败')
  }
}

// ---------- 启用/停用 ----------
async function toggleEnabled(row: QuotaRow) {
  try {
    await upsertQuota(row.userId, {
      quota_points: row.quotaPoints,
      enabled: row.enabled ? 0 : 1,
      model_ids: row.modelIds,
    })
    ElMessage.success(row.enabled ? '已停用' : '已启用')
    await load()
  } catch {
    ElMessage.error('操作失败')
  }
}

// ---------- 用量 ----------
const usageVisible = ref(false)
const usageUser = ref<QuotaRow | null>(null)
const usageTimeRange = ref('today')
const usageCustomRange = ref<string[]>([])
const usageRows = ref<UsageRow[]>([])
const usageLoading = ref(false)

function fmt(d: Date): string {
  const p = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`
}

function presetRange(preset: string): { start: string | null; end: string | null } {
  const now = new Date()
  const startOfDay = (d: Date) => {
    const x = new Date(d)
    x.setHours(0, 0, 0, 0)
    return x
  }
  switch (preset) {
    case 'today':
      return { start: fmt(startOfDay(now)), end: null }
    case 'yesterday': {
      const y = new Date(now)
      y.setDate(y.getDate() - 1)
      return { start: fmt(startOfDay(y)), end: fmt(startOfDay(now)) }
    }
    case 'last3days': {
      const d = new Date(now)
      d.setDate(d.getDate() - 2)
      return { start: fmt(startOfDay(d)), end: null }
    }
    case 'last7days': {
      const d = new Date(now)
      d.setDate(d.getDate() - 6)
      return { start: fmt(startOfDay(d)), end: null }
    }
    case 'last30days': {
      const d = new Date(now)
      d.setDate(d.getDate() - 29)
      return { start: fmt(startOfDay(d)), end: null }
    }
    case 'thisMonth': {
      const d = new Date(now.getFullYear(), now.getMonth(), 1)
      return { start: fmt(startOfDay(d)), end: null }
    }
    case 'lastMonth': {
      const s = new Date(now.getFullYear(), now.getMonth() - 1, 1)
      const e = new Date(now.getFullYear(), now.getMonth(), 1)
      return { start: fmt(s), end: fmt(e) }
    }
    case 'custom': {
      const [s, e] = usageCustomRange.value ?? []
      return { start: s ? `${s}T00:00:00` : null, end: e ? `${e}T23:59:59` : null }
    }
    default:
      return { start: null, end: null }
  }
}

function openUsage(row: QuotaRow) {
  usageUser.value = row
  usageTimeRange.value = 'today'
  usageCustomRange.value = []
  usageVisible.value = true
  loadUsage()
}

async function loadUsage() {
  if (!usageUser.value) return
  usageLoading.value = true
  try {
    const { start, end } = presetRange(usageTimeRange.value)
    const items = await queryUsage(usageUser.value.userId, start ?? undefined, end ?? undefined)
    const byModel = new Map(items.map((i) => [i.model, i]))
    usageRows.value = usageUser.value.models.map((m) => {
      const u = byModel.get(m)
      return {
        model: m,
        count: u?.count ?? 0,
        promptTokens: u?.prompt_tokens ?? 0,
        completionTokens: u?.completion_tokens ?? 0,
        totalTokens: u?.total_tokens ?? 0,
        points: u?.points ?? 0,
      }
    })
  } catch {
    ElMessage.error('加载用量失败')
  } finally {
    usageLoading.value = false
  }
}

watch(usageTimeRange, () => {
  if (usageVisible.value) loadUsage()
})
watch(usageCustomRange, () => {
  if (usageVisible.value && usageTimeRange.value === 'custom') loadUsage()
})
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
  width: 260px;
}
.quota-summary {
  display: flex;
  gap: 24px;
  margin-bottom: 16px;
  padding: 12px 16px;
  background: #fff;
  border-radius: 8px;
}
.summary-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.summary-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.summary-value {
  font-size: 20px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}
.edit-icon {
  cursor: pointer;
  margin-left: 4px;
  vertical-align: -1px;
}
.table {
  background: #fff;
  border-radius: 8px;
}
.model-tag {
  margin-right: 6px;
}
.model-list {
  min-height: 24px;
}
.model-empty {
  color: var(--el-text-color-secondary);
  font-size: 13px;
}
.usage-toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}
.usage-table {
  background: #fff;
  border-radius: 8px;
}
</style>
