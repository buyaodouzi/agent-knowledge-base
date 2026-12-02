<!-- KnowledgeBaseView.vue —— 知识库管理：列表 / 新增 / 删除。 -->
<template>
  <div class="page">
    <div class="page-header">
      <h2 class="page-title">知识库管理</h2>
      <el-button type="primary" @click="openAdd">
        <el-icon><Plus /></el-icon>
        <span>新增知识库</span>
      </el-button>
    </div>

    <el-table :data="kbs" v-loading="loading" class="table" empty-text="暂无知识库">
      <el-table-column prop="name" label="名称" min-width="140" />
      <el-table-column prop="description" label="描述" min-width="180" show-overflow-tooltip />
      <el-table-column prop="doc_count" label="文档数" width="90" />
      <el-table-column label="操作" width="90">
        <template #default="{ row }">
          <el-button link type="danger" @click="removeKb(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" title="新增知识库" width="480px">
      <el-form label-width="55px">
        <el-form-item label="名称">
          <el-input v-model="form.name" placeholder="请输入知识库名称" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" placeholder="描述（可选）" />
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
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'

import {
  createKnowledgeBase,
  deleteKnowledgeBase,
  listKnowledgeBases,
  type KnowledgeBaseItem,
} from '@/api/admin'

const kbs = ref<KnowledgeBaseItem[]>([])
const loading = ref(false)
const dialogVisible = ref(false)
const form = ref({ name: '', description: '' })

async function loadKbs() {
  loading.value = true
  try {
    kbs.value = await listKnowledgeBases()
  } finally {
    loading.value = false
  }
}

function openAdd() {
  form.value = { name: '', description: '' }
  dialogVisible.value = true
}

async function save() {
  if (!form.value.name.trim()) {
    ElMessage.warning('请输入知识库名称')
    return
  }
  await createKnowledgeBase(form.value.name.trim(), form.value.description.trim() || undefined)
  ElMessage.success('已新增')
  dialogVisible.value = false
  await loadKbs()
}

async function removeKb(row: KnowledgeBaseItem) {
  await ElMessageBox.confirm(
    `确定删除知识库「${row.name}」吗？（库内有文档时不可删除）`,
    '删除确认',
    { type: 'warning' },
  )
  await deleteKnowledgeBase(row.id)
  ElMessage.success('已删除')
  await loadKbs()
}

onMounted(loadKbs)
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
