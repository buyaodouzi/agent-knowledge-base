<!-- PermissionView.vue —— 权限管理：含「角色管理」「权限管理」两个子菜单，与用户管理联动。 -->
<template>
  <div class="page">
    <h2 class="page-title">权限管理</h2>

    <el-tabs v-model="activeTab">
      <!-- ============ 角色管理 ============ -->
      <el-tab-pane label="角色管理" name="roles">
        <div class="tab-header">
          <el-input
            v-model="roleKeyword"
            placeholder="搜索角色名称"
            clearable
            class="search"
            :prefix-icon="Search"
          />
          <el-button type="primary" @click="openAddRole">新增角色</el-button>
        </div>

        <el-table :data="filteredRoles" class="table" empty-text="暂无角色">
          <el-table-column prop="name" label="角色名称" min-width="110" />
          <el-table-column label="角色包含的权限" min-width="220">
            <template #default="{ row }">
              <template v-if="row.permission_ids.length">
                <el-tag
                  v-for="pid in row.permission_ids"
                  :key="pid"
                  size="small"
                  class="tag"
                  :type="store.isPermissionActive(pid) ? '' : 'info'"
                >
                  {{ store.permissionName(pid) }}
                </el-tag>
              </template>
              <span v-else>-</span>
            </template>
          </el-table-column>
          <el-table-column label="角色用户" min-width="160">
            <template #default="{ row }">
              <template v-if="store.usersOfRole(row.id).length">
                <el-tag
                  v-for="u in store.usersOfRole(row.id)"
                  :key="u.id"
                  size="small"
                  class="tag"
                  type="info"
                >
                  {{ u.username }}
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
          <el-table-column label="操作" width="210">
            <template #default="{ row }">
              <el-button
                link
                :type="row.is_active ? 'warning' : 'success'"
                @click="store.toggleRoleActive(row.id)"
              >
                {{ row.is_active ? '禁用' : '启用' }}
              </el-button>
              <el-button link type="primary" @click="openEditRole(row)">编辑</el-button>
              <el-button link type="danger" @click="confirmDeleteRole(row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- ============ 权限管理 ============ -->
      <el-tab-pane label="权限管理" name="permissions">
        <div class="tab-header">
          <el-input
            v-model="permKeyword"
            placeholder="搜索权限名称"
            clearable
            class="search"
            :prefix-icon="Search"
          />
          <el-button type="primary" @click="openAddPermission">新增权限</el-button>
        </div>

        <el-table :data="filteredPermissions" class="table" empty-text="暂无权限">
          <el-table-column prop="name" label="权限名称" min-width="160" />
          <el-table-column label="所属角色" min-width="260">
            <template #default="{ row }">
              <template v-if="store.rolesOfPermission(row.id).length">
                <el-tag
                  v-for="r in store.rolesOfPermission(row.id)"
                  :key="r.id"
                  size="small"
                  class="tag"
                  type="warning"
                >
                  {{ r.name }}
                </el-tag>
              </template>
              <span v-else>-</span>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="120">
            <template #default="{ row }">
              <el-button
                link
                :type="row.is_active ? 'warning' : 'success'"
                @click="store.togglePermissionActive(row.id)"
              >
                {{ row.is_active ? '禁用' : '启用' }}
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
    </el-tabs>

    <!-- 新增/编辑角色对话框 -->
    <el-dialog
      v-model="roleDialogVisible"
      :title="editingRole ? '编辑角色' : '新增角色'"
      width="480px"
    >
      <el-form label-width="55px">
        <el-form-item label="名称">
          <el-input v-model="roleForm.name" placeholder="请输入角色名称" />
        </el-form-item>
        <el-form-item label="权限">
          <el-select v-model="roleForm.permissionIds" multiple placeholder="选择权限（可多选）">
            <el-option v-for="p in store.permissions" :key="p.id" :label="p.name" :value="p.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="roleDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveRole">保存</el-button>
      </template>
    </el-dialog>

    <!-- 新增权限对话框 -->
    <el-dialog v-model="permDialogVisible" title="新增权限" width="480px">
      <el-form label-width="55px">
        <el-form-item label="名称">
          <el-input v-model="permForm.name" placeholder="请输入权限名称" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="permDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="savePermission">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search } from '@element-plus/icons-vue'

import type { AdminRole } from '@/api/admin'
import { useAdminStore } from '@/stores/admin'

const store = useAdminStore()

onMounted(() => {
  store.loadAll()
})

const activeTab = ref('roles')

// ---------- 角色管理 ----------
const roleKeyword = ref('')
const roleDialogVisible = ref(false)
const editingRole = ref<AdminRole | null>(null)
const roleForm = ref({ name: '', permissionIds: [] as number[] })

const filteredRoles = computed(() => {
  const k = roleKeyword.value.trim().toLowerCase()
  if (!k) return store.roles
  return store.roles.filter((r) => r.name.toLowerCase().includes(k))
})

function openAddRole() {
  editingRole.value = null
  roleForm.value = { name: '', permissionIds: [] }
  roleDialogVisible.value = true
}

function openEditRole(row: AdminRole) {
  editingRole.value = row
  roleForm.value = { name: row.name, permissionIds: [...row.permission_ids] }
  roleDialogVisible.value = true
}

function saveRole() {
  const name = roleForm.value.name.trim()
  if (!name) {
    ElMessage.warning('请输入角色名称')
    return
  }
  if (editingRole.value) {
    store.updateRole(editingRole.value.id, name, roleForm.value.permissionIds)
    ElMessage.success('角色已更新')
  } else {
    store.addRole(name)
    ElMessage.success('角色已新增')
  }
  roleDialogVisible.value = false
}

async function confirmDeleteRole(row: AdminRole) {
  await ElMessageBox.confirm(
    `确定删除角色「${row.name}」吗？删除后，分配了该角色的用户将同步移除该角色。`,
    '删除确认',
    { type: 'warning' },
  )
  store.deleteRole(row.id)
  ElMessage.success('已删除')
}

// ---------- 权限管理 ----------
const permKeyword = ref('')
const permDialogVisible = ref(false)
const permForm = ref({ name: '' })

const filteredPermissions = computed(() => {
  const k = permKeyword.value.trim().toLowerCase()
  if (!k) return store.permissions
  return store.permissions.filter((p) => p.name.toLowerCase().includes(k))
})

function openAddPermission() {
  permForm.value = { name: '' }
  permDialogVisible.value = true
}

function savePermission() {
  const name = permForm.value.name.trim()
  if (!name) {
    ElMessage.warning('请输入权限名称')
    return
  }
  store.addPermission(name)
  ElMessage.success('权限已新增')
  permDialogVisible.value = false
}
</script>

<style scoped>
.page-title {
  margin: 0 0 16px;
}
.tab-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}
.search {
  width: 280px;
}
.table {
  background: #fff;
  border-radius: 8px;
}
.tag {
  margin-right: 6px;
  margin-bottom: 2px;
}
</style>
