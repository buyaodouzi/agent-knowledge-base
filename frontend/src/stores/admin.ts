// stores/admin.ts —— 管理后台状态：用户/角色/权限/skill/mcp/插件，从后端 API 加载并联动。
import { defineStore } from 'pinia'
import { ref } from 'vue'

import * as api from '@/api/admin'
import type { AdminPermission, AdminRole, AdminUser, CatalogItem } from '@/api/admin'

export const useAdminStore = defineStore('admin', () => {
  const users = ref<AdminUser[]>([])
  const roles = ref<AdminRole[]>([])
  const permissions = ref<AdminPermission[]>([])
  const skills = ref<CatalogItem[]>([])
  const mcps = ref<CatalogItem[]>([])
  const plugins = ref<CatalogItem[]>([])
  const loaded = ref(false)

  async function loadAll() {
    const [u, r, p, s, m, pl] = await Promise.all([
      api.listUsers(),
      api.listRoles(),
      api.listPermissions(),
      api.skillsApi.list(),
      api.mcpsApi.list(),
      api.pluginsApi.list(),
    ])
    users.value = u
    roles.value = r
    permissions.value = p
    skills.value = s
    mcps.value = m
    plugins.value = pl
    loaded.value = true
  }

  // ---------- 查询辅助 ----------
  function roleName(roleId: number): string {
    return roles.value.find((r) => r.id === roleId)?.name ?? '-'
  }
  function permissionName(pid: number): string {
    return permissions.value.find((p) => p.id === pid)?.name ?? '-'
  }
  function isPermissionActive(pid: number): boolean {
    return permissions.value.find((p) => p.id === pid)?.is_active ?? true
  }
  function usersOfRole(roleId: number): AdminUser[] {
    return users.value.filter((u) => u.role_ids.includes(roleId))
  }
  function rolesOfPermission(pid: number): AdminRole[] {
    return roles.value.filter((r) => r.permission_ids.includes(pid))
  }

  // 用户/角色/权限三者联动，任一变更后一起刷新
  async function reloadAdmin() {
    const [u, r, p] = await Promise.all([api.listUsers(), api.listRoles(), api.listPermissions()])
    users.value = u
    roles.value = r
    permissions.value = p
  }

  // ---------- 用户操作 ----------
  async function toggleUserActive(id: number) {
    await api.toggleUserStatus(id)
    await reloadAdmin()
  }
  async function updateUserRoles(id: number, roleIds: number[]) {
    await api.updateUserRoles(id, roleIds)
    await reloadAdmin()
  }

  // ---------- 角色操作 ----------
  async function addRole(name: string) {
    await api.createRole(name)
    await reloadAdmin()
  }
  async function toggleRoleActive(id: number) {
    await api.toggleRoleStatus(id)
    await reloadAdmin()
  }
  async function updateRole(id: number, name: string, permissionIds: number[]) {
    await api.updateRole(id, { name, permission_ids: permissionIds })
    await reloadAdmin()
  }
  async function deleteRole(id: number) {
    await api.deleteRole(id)
    await reloadAdmin()
  }

  // ---------- 权限操作 ----------
  async function addPermission(name: string) {
    await api.createPermission(name)
    await reloadAdmin()
  }
  async function togglePermissionActive(id: number) {
    await api.togglePermissionStatus(id)
    await reloadAdmin()
  }

  // ---------- catalog 通用操作（skill/mcp/plugin）----------
  function makeCatalogOps(catalog: typeof api.skillsApi, listRef: { value: CatalogItem[] }) {
    return {
      async add(payload: { name: string; version?: string; description?: string | null }) {
        await catalog.create(payload)
        listRef.value = await catalog.list()
      },
      async publish(id: number) {
        await catalog.publish(id)
        listRef.value = await catalog.list()
      },
      async uninstall(id: number) {
        await catalog.uninstall(id)
        listRef.value = await catalog.list()
      },
      async remove(id: number) {
        await catalog.remove(id)
        listRef.value = await catalog.list()
      },
    }
  }

  const skillOps = makeCatalogOps(api.skillsApi, skills)
  const mcpOps = makeCatalogOps(api.mcpsApi, mcps)
  const pluginOps = makeCatalogOps(api.pluginsApi, plugins)

  return {
    users,
    roles,
    permissions,
    skills,
    mcps,
    plugins,
    loaded,
    loadAll,
    roleName,
    permissionName,
    isPermissionActive,
    usersOfRole,
    rolesOfPermission,
    toggleUserActive,
    updateUserRoles,
    addRole,
    toggleRoleActive,
    updateRole,
    deleteRole,
    addPermission,
    togglePermissionActive,
    addSkill: skillOps.add,
    publishSkill: skillOps.publish,
    uninstallSkill: skillOps.uninstall,
    removeSkill: skillOps.remove,
    addMcp: mcpOps.add,
    publishMcp: mcpOps.publish,
    uninstallMcp: mcpOps.uninstall,
    removeMcp: mcpOps.remove,
    addPlugin: pluginOps.add,
    publishPlugin: pluginOps.publish,
    uninstallPlugin: pluginOps.uninstall,
    removePlugin: pluginOps.remove,
  }
})
