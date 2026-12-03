<!-- McpManageView.vue —— MCP 管理：新增（配置）/上传第三方（zip）/发布/卸载/删除。 -->
<template>
  <div class="page">
    <div class="page-header">
      <h2 class="page-title">MCP 管理</h2>
      <div class="header-actions">
        <el-button type="primary" @click="openConfig">
          <el-icon><Plus /></el-icon>
          <span>注册连接</span>
        </el-button>
        <el-button @click="openUpload">
          <el-icon><Upload /></el-icon>
          <span>上传代码包</span>
        </el-button>
      </div>
    </div>

    <el-table :data="store.mcps" class="table" empty-text="暂无 MCP">
      <el-table-column prop="name" label="名称" min-width="140" />
      <el-table-column label="来源" width="110">
        <template #default="{ row }">
          <el-tag size="small" :type="row.storage_path ? 'warning' : 'success'">
            {{ row.storage_path ? '上传代码包' : '注册连接' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="类型" width="80">
        <template #default="{ row }">
          <el-tag size="small" :type="row.mcp_type === 'http' ? 'warning' : 'info'">
            {{ row.mcp_type === 'http' ? 'http' : 'stdio' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="version" label="版本" width="90" />
      <el-table-column prop="description" label="简介" min-width="140" show-overflow-tooltip />
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" size="small">{{ statusText(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="uploaded_at" label="上传时间" width="180" />
      <el-table-column label="操作" width="210">
        <template #default="{ row }">
          <el-button v-if="row.status === 'draft'" link type="success" @click="store.publishMcp(row.id)">发布</el-button>
          <el-button v-else-if="row.status === 'published'" link type="danger" @click="confirmUninstall(row)">卸载</el-button>
          <el-button v-else link type="success" @click="store.publishMcp(row.id)">重新发布</el-button>
          <el-button link type="danger" @click="removeMcp(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 注册连接（连接远程 http 端点） -->
    <el-dialog v-model="configVisible" title="注册 MCP 连接" width="560px">
      <el-form label-width="90px">
        <el-form-item>
          <template #label>名称<span class="req">*</span></template>
          <el-input v-model="form.name" placeholder="请输入 MCP 名称" />
        </el-form-item>
        <el-form-item label="版本">
          <el-input v-model="form.version" placeholder="默认 1.0.0" />
        </el-form-item>
        <el-form-item>
          <template #label>简介<span class="req">*</span></template>
          <el-input v-model="form.description" placeholder="一句话说明这个 MCP 提供什么能力" />
        </el-form-item>
        <el-form-item>
          <template #label>端点 URL<span class="req">*</span></template>
          <el-input v-model="form.url" placeholder="如 http://mcp.example.com:8080/mcp" />
          <div class="field-tip">需以 http:// 或 https:// 开头</div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="configVisible = false">取消</el-button>
        <el-button type="primary" @click="saveConfig">保存</el-button>
      </template>
    </el-dialog>

    <!-- 上传代码包（zip） -->
    <el-dialog v-model="uploadVisible" title="上传 MCP 代码包" width="560px">
      <el-form label-width="90px">
        <el-form-item label="名称">
          <el-input v-model="uploadForm.name" placeholder="请输入 MCP 名称" />
        </el-form-item>
        <el-form-item label="版本">
          <el-input v-model="uploadForm.version" placeholder="默认 1.0.0" />
        </el-form-item>
        <el-form-item label="简介">
          <el-input v-model="uploadForm.description" placeholder="一句话说明" />
        </el-form-item>
        <el-form-item label="实现包">
          <el-upload
            :auto-upload="false"
            :limit="1"
            accept=".zip"
            :on-change="onFileChange"
            :on-remove="onFileRemove"
          >
            <el-button>选择 .zip 文件</el-button>
            <template #tip>
              <div class="upload-tip">
                zip 内需含 mcp.json（command/args/env）或默认按 python server.py 启动
              </div>
            </template>
          </el-upload>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="uploadVisible = false">取消</el-button>
        <el-button type="primary" @click="saveUpload">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Upload } from '@element-plus/icons-vue'
import type { UploadFile } from 'element-plus'

import { createMcpConfig, uploadMcp, type CatalogItem } from '@/api/admin'
import { useAdminStore } from '@/stores/admin'

const store = useAdminStore()

const configVisible = ref(false)
const uploadVisible = ref(false)
const form = ref({ name: '', version: '1.0.0', description: '', url: '' })
const uploadForm = ref({ name: '', version: '1.0.0', description: '' })
const file = ref<File | null>(null)

function statusText(s: string): string {
  return { draft: '草稿', published: '已发布', uninstalled: '已卸载' }[s] ?? s
}
function statusType(s: string): string {
  return { draft: 'info', published: 'success', uninstalled: 'danger' }[s] ?? 'info'
}

function openConfig() {
  form.value = { name: '', version: '1.0.0', description: '', url: '' }
  configVisible.value = true
}

async function saveConfig() {
  if (!form.value.name.trim()) {
    ElMessage.warning('请输入名称')
    return
  }
  if (!form.value.description.trim()) {
    ElMessage.warning('请输入简介')
    return
  }
  const url = form.value.url.trim()
  if (!url) {
    ElMessage.warning('请输入端点 URL')
    return
  }
  if (!url.startsWith('http://') && !url.startsWith('https://')) {
    ElMessage.warning('端点 URL 需以 http:// 或 https:// 开头')
    return
  }
  await createMcpConfig({
    name: form.value.name.trim(),
    version: form.value.version.trim() || '1.0.0',
    description: form.value.description.trim(),
    url,
  })
  ElMessage.success('已新增（草稿状态）')
  configVisible.value = false
  await store.loadAll()
}

function openUpload() {
  uploadForm.value = { name: '', version: '1.0.0', description: '' }
  file.value = null
  uploadVisible.value = true
}

function onFileChange(uploadFile: UploadFile) {
  file.value = uploadFile.raw ?? null
}
function onFileRemove() {
  file.value = null
}

async function saveUpload() {
  if (!uploadForm.value.name.trim()) {
    ElMessage.warning('请输入名称')
    return
  }
  if (!file.value) {
    ElMessage.warning('请选择 .zip 文件')
    return
  }
  await uploadMcp({
    file: file.value,
    name: uploadForm.value.name.trim(),
    version: uploadForm.value.version.trim() || '1.0.0',
    description: uploadForm.value.description.trim() || null,
  })
  ElMessage.success('已上传（草稿状态）')
  uploadVisible.value = false
  await store.loadAll()
}

async function confirmUninstall(row: CatalogItem) {
  try {
    await ElMessageBox.confirm(
      `确定卸载「${row.name}」吗？卸载后助手平台将不可再调用该 MCP。`,
      '卸载确认',
      { type: 'warning', confirmButtonText: '卸载', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  await store.uninstallMcp(row.id)
  ElMessage.success('已卸载')
}

async function removeMcp(row: CatalogItem) {
  try {
    await ElMessageBox.confirm(
      `确定删除「${row.name}」吗？此操作不可恢复。`,
      '删除确认',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  await store.removeMcp(row.id)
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
.header-actions {
  display: flex;
  gap: 8px;
}
.table {
  background: #fff;
  border-radius: 8px;
}
.upload-tip {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  line-height: 1.5;
}
/* 必填项红色星号 */
.req {
  margin-left: 2px;
  color: var(--el-color-danger);
}
.field-tip {
  width: 100%;
  margin-top: 4px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
</style>
