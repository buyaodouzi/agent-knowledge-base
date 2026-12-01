<!-- RagDocView.vue —— RAG 文档管理：上传（解析→切分→向量化→入库）+ 文档列表 + 删除。 -->
<template>
  <div class="page">
    <h2 class="page-title">RAG 文档管理</h2>

    <!-- 上传区 -->
    <div class="upload-section">
      <el-select
        v-model="kbId"
        placeholder="选择知识库（默认库）"
        class="kb-select"
        clearable
      >
        <el-option v-for="kb in kbs" :key="kb.id" :label="kb.name" :value="kb.id" />
      </el-select>
      <el-input
        v-model="description"
        placeholder="文档简介（可选）"
        class="desc-input"
        clearable
      />
      <el-upload
        :auto-upload="false"
        :show-file-list="false"
        accept=".pdf,.docx,.md,.txt"
        :on-change="onFileChange"
      >
        <el-button type="primary">
          <el-icon><Upload /></el-icon>
          <span>选择文档</span>
        </el-button>
      </el-upload>
      <el-button
        v-if="selectedFile"
        type="success"
        :loading="uploading"
        @click="onUpload"
      >
        上传
      </el-button>
      <span v-if="selectedFile" class="file-name" :title="selectedFile.name">
        {{ selectedFile.name }}
      </span>
    </div>

    <!-- 文档列表 -->
    <el-table :data="docs" v-loading="loading" class="table" empty-text="暂无文档">
      <el-table-column prop="name" label="文档名称" min-width="180" show-overflow-tooltip />
      <el-table-column prop="uploader_name" label="上传人" width="110" />
      <el-table-column label="上传时间" width="180">
        <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="切片数" width="80">
        <template #default="{ row }">{{ row.chunk_count }}</template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag
            :type="row.status === 'ready' ? 'success' : row.status === 'failed' ? 'danger' : 'warning'"
            size="small"
          >
            {{ statusText(row.status) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="90">
        <template #default="{ row }">
          <el-button link type="danger" @click="removeDoc(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Upload } from '@element-plus/icons-vue'
import type { UploadFile } from 'element-plus'

import {
  deleteDocument,
  listDocuments,
  listKnowledgeBases,
  uploadDocument,
  type DocumentItem,
  type KnowledgeBaseItem,
} from '@/api/admin'

const docs = ref<DocumentItem[]>([])
const kbs = ref<KnowledgeBaseItem[]>([])
const loading = ref(false)
const uploading = ref(false)
const description = ref('')
const selectedFile = ref<File | null>(null)
const kbId = ref<number | undefined>(undefined)

function statusText(s: string): string {
  return { pending: '待处理', processing: '处理中', ready: '已完成', failed: '失败' }[s] ?? s
}

function formatDate(s: string): string {
  if (!s) return '-'
  return new Date(s).toLocaleString('zh-CN', { hour12: false })
}

function onFileChange(file: UploadFile) {
  if (file.raw) selectedFile.value = file.raw
}

async function loadDocs() {
  loading.value = true
  try {
    docs.value = await listDocuments()
  } finally {
    loading.value = false
  }
}

async function loadKbs() {
  kbs.value = await listKnowledgeBases()
}

async function onUpload() {
  if (!selectedFile.value) return
  uploading.value = true
  try {
    await uploadDocument(selectedFile.value, description.value.trim() || undefined, kbId.value)
    ElMessage.success('上传成功')
    selectedFile.value = null
    description.value = ''
    await loadDocs()
  } finally {
    uploading.value = false
  }
}

async function removeDoc(row: DocumentItem) {
  await deleteDocument(row.id)
  ElMessage.success('已删除')
  await loadDocs()
}

onMounted(() => {
  loadDocs()
  loadKbs()
})
</script>

<style scoped>
.page-title {
  margin: 0 0 16px;
}
.upload-section {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  background: #fff;
  border-radius: 8px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}
.desc-input {
  width: 280px;
}
.kb-select {
  width: 180px;
}
.file-name {
  color: var(--el-text-color-secondary);
  font-size: 13px;
  max-width: 320px;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}
.table {
  background: #fff;
  border-radius: 8px;
}
</style>
