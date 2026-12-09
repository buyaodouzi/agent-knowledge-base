<!-- RetrieveQueryView.vue —— 检索问答：调用 /retrieve 实测 RAG 检索 + 实体关系问答。 -->
<template>
  <div class="page">
    <div class="page-header">
      <div>
        <h2 class="page-title">检索问答</h2>
        <p class="page-desc">输入问题实测知识库检索，查看命中文档切片与实体关系答案（含证据溯源）。</p>
      </div>
    </div>

    <!-- 查询输入 -->
    <el-card class="panel" shadow="never">
      <div class="query-bar">
        <el-input
          v-model="query"
          placeholder="例如：向量数据库和 Qdrant 是什么关系？"
          clearable
          @keyup.enter="run"
        />
        <el-button type="primary" :loading="loading" @click="run">检索</el-button>
      </div>
    </el-card>

    <!-- 无结果 -->
    <el-empty
      v-if="!loading && !result && !errorMsg"
      description="输入问题开始检索"
      :image-size="100"
    />
    <el-alert v-if="errorMsg" :title="errorMsg" type="error" show-icon :closable="false" />

    <template v-if="result">
      <!-- 实体关系自然语言答案 -->
      <el-card v-if="result.relationship_answer" class="panel answer-card" shadow="never">
        <div class="panel-sub">关系答案</div>
        <div class="answer-text">{{ result.relationship_answer }}</div>
      </el-card>

      <!-- 实体关系结构化路径 -->
      <el-card v-if="result.relationships.length" class="panel" shadow="never">
        <div class="panel-sub">实体关系（{{ result.relationships.length }}）</div>
        <div v-for="(rel, i) in result.relationships" :key="i" class="rel-item">
          <div class="rel-head">
            <span class="rel-entity">{{ rel.source }}</span>
            <el-tag size="small" :type="kindType(rel.kind)" effect="plain">{{ kindLabel(rel.kind) }}</el-tag>
            <span class="rel-arrow">→</span>
            <span class="rel-entity">{{ rel.target }}</span>
          </div>
          <div class="rel-desc">{{ rel.description }}</div>
          <div class="rel-path">路径：{{ rel.path.join(' → ') }}</div>
          <div v-if="rel.evidence.length" class="rel-evidence">
            <span class="evidence-label">证据：</span>
            <el-tag v-for="ev in rel.evidence" :key="ev.document_id" size="small" type="info" effect="plain">
              {{ ev.document_name }}
            </el-tag>
          </div>
        </div>
      </el-card>

      <!-- 命中文档切片 -->
      <el-card class="panel" shadow="never">
        <div class="panel-sub">命中文档切片（{{ result.chunks.length }}）</div>
        <div v-for="(c, i) in result.chunks" :key="i" class="chunk-item">
          <div class="chunk-head">
            <el-icon class="chunk-icon"><Document /></el-icon>
            <span class="chunk-name">{{ c.document_name || `文档 #${c.document_id}` }}</span>
            <span class="chunk-idx">#{{ c.chunk_index }}</span>
            <el-tag size="small" type="success" effect="plain">score {{ c.score }}</el-tag>
          </div>
          <div class="chunk-content">{{ c.content }}</div>
        </div>
      </el-card>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { Document } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { retrieveQuery, type RetrieveResponse } from '@/api/admin'

const query = ref('')
const loading = ref(false)
const result = ref<RetrieveResponse | null>(null)
const errorMsg = ref('')

function kindLabel(kind: string) {
  return { direct: '直接关系', path: '多跳路径', cooccur: '共现' }[kind] ?? kind
}
function kindType(kind: string) {
  return { direct: 'success', path: 'warning', cooccur: 'info' }[kind] ?? 'info'
}

async function run() {
  const q = query.value.trim()
  if (!q) {
    ElMessage.warning('请输入问题')
    return
  }
  loading.value = true
  errorMsg.value = ''
  result.value = null
  try {
    result.value = await retrieveQuery(q)
    if (!result.value.chunks.length && !result.value.relationships.length) {
      ElMessage.info('未检索到相关内容')
    }
  } catch (e: any) {
    errorMsg.value = e?.message || '检索失败'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.page-header { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 16px; }
.page-title { margin: 0 0 4px; }
.page-desc { margin: 0; color: var(--el-text-color-secondary); font-size: 13px; }
.panel { border-radius: 10px; margin-bottom: 16px; }
.panel :deep(.el-card__body) { padding: 16px; }
.panel-sub { font-size: 14px; font-weight: 600; margin-bottom: 12px; }
.query-bar { display: flex; gap: 12px; }
.answer-card { border-left: 3px solid var(--el-color-primary); }
.answer-text { font-size: 15px; line-height: 1.7; white-space: pre-wrap; }
.rel-item { padding: 12px 0; border-bottom: 1px solid #f0f2f5; }
.rel-item:last-child { border-bottom: none; }
.rel-head { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.rel-entity { font-weight: 600; }
.rel-arrow { color: var(--el-text-color-secondary); }
.rel-desc { margin: 6px 0 2px; font-size: 13px; color: var(--el-text-color-regular); }
.rel-path { font-size: 12px; color: var(--el-text-color-secondary); margin-bottom: 4px; }
.rel-evidence { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.evidence-label { font-size: 12px; color: var(--el-text-color-secondary); }
.chunk-item { padding: 12px 0; border-bottom: 1px solid #f0f2f5; }
.chunk-item:last-child { border-bottom: none; }
.chunk-head { display: flex; align-items: center; gap: 8px; margin-bottom: 6px; }
.chunk-icon { color: var(--el-color-primary); }
.chunk-name { font-weight: 600; font-size: 13px; }
.chunk-idx { font-size: 12px; color: var(--el-text-color-secondary); }
.chunk-content { font-size: 13px; line-height: 1.7; color: var(--el-text-color-regular); white-space: pre-wrap; }
</style>
