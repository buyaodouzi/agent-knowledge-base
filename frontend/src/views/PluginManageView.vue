<!-- PluginManageView.vue —— 插件管理：上传/发布/卸载/删除（对接后端 API）。 -->
<template>
  <div class="page">
    <div class="page-header">
      <h2 class="page-title">插件管理</h2>
      <el-button type="primary" @click="openUpload">
        <el-icon><Upload /></el-icon>
        <span>上传插件</span>
      </el-button>
    </div>

    <el-table :data="store.plugins" class="table" empty-text="暂无插件">
      <el-table-column prop="name" label="名称" min-width="140" />
      <el-table-column prop="version" label="版本" width="90" />
      <el-table-column prop="description" label="简介" min-width="160" show-overflow-tooltip />
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" size="small">{{ statusText(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="uploaded_at" label="上传时间" width="180" />
      <el-table-column label="操作" width="210">
        <template #default="{ row }">
          <el-button v-if="row.status === 'draft'" link type="success" @click="store.publishPlugin(row.id)">发布</el-button>
          <el-button v-else-if="row.status === 'published'" link type="danger" @click="store.uninstallPlugin(row.id)">卸载</el-button>
          <el-button v-else link type="success" @click="store.publishPlugin(row.id)">重新发布</el-button>
          <el-button link type="danger" @click="removePlugin(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" title="上传插件" width="480px">
      <el-form label-width="55px">
        <el-form-item label="名称">
          <el-input v-model="form.name" placeholder="请输入插件名称" />
        </el-form-item>
        <el-form-item label="版本">
          <el-input v-model="form.version" placeholder="如 1.0.0" />
        </el-form-item>
        <el-form-item label="简介">
          <el-input v-model="form.description" placeholder="简介（可选）" />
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
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Upload } from '@element-plus/icons-vue'

import type { CatalogItem } from '@/api/admin'
import { useAdminStore } from '@/stores/admin'

const store = useAdminStore()

const dialogVisible = ref(false)
const form = ref({ name: '', version: '1.0.0', description: '' })

function statusText(s: string): string {
  return { draft: '草稿', published: '已发布', uninstalled: '已卸载' }[s] ?? s
}
function statusType(s: string): string {
  return { draft: 'info', published: 'success', uninstalled: 'danger' }[s] ?? 'info'
}

function openUpload() {
  form.value = { name: '', version: '1.0.0', description: '' }
  dialogVisible.value = true
}

async function save() {
  if (!form.value.name.trim()) {
    ElMessage.warning('请输入名称')
    return
  }
  await store.addPlugin({
    name: form.value.name.trim(),
    version: form.value.version.trim() || '1.0.0',
    description: form.value.description.trim() || null,
  })
  ElMessage.success('已上传（草稿状态）')
  dialogVisible.value = false
}

async function removePlugin(row: CatalogItem) {
  await store.removePlugin(row.id)
  ElMessage.success('已删除')
}

onMounted(() => store.loadAll())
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
.table {
  background: #fff;
  border-radius: 8px;
}
</style>
