<!-- RetrieveConfigView.vue —— 检索策略配置：运行时调整 RAG 检索模式，无需重启。 -->
<template>
  <div class="page">
    <div class="page-header">
      <div>
        <h2 class="page-title">检索策略配置</h2>
        <p class="page-desc">运行时调整检索模式 / 查询改写 / HyDE / GraphRAG，保存后即时生效，无需重启服务。</p>
      </div>
      <div class="header-actions">
        <el-button @click="load" :loading="loading">重置</el-button>
        <el-button type="primary" :loading="saving" @click="onSave">保存配置</el-button>
      </div>
    </div>

    <el-card shadow="never" class="panel">
      <div class="panel-title">可调参数（运行时生效）</div>
      <el-form label-width="150px" class="config-form">
        <el-form-item label="检索模式">
          <el-radio-group v-model="form.retrieve_mode">
            <el-radio-button value="hybrid">混合（Dense+BM25）</el-radio-button>
            <el-radio-button value="dense">向量</el-radio-button>
            <el-radio-button value="sparse">关键词</el-radio-button>
          </el-radio-group>
        </el-form-item>

        <el-form-item label="查询改写">
          <el-switch v-model="form.retrieve_query_rewrite" />
          <span class="form-hint">LLM 改写多路 query 召回融合，召回更全但更慢</span>
        </el-form-item>

        <el-form-item label="HyDE 假设文档">
          <el-switch v-model="form.retrieve_hyde" />
          <span class="form-hint">LLM 生成假设文档替代 query 向量做 dense 检索</span>
        </el-form-item>

        <el-form-item label="GraphRAG 图谱增强">
          <el-switch v-model="form.graph_retrieval_enabled" />
          <span class="form-hint">命中图谱概念实体后，沿边扩散补充关联文档切片</span>
        </el-form-item>

        <el-form-item label="图谱补充条数">
          <el-input-number v-model="form.graph_retrieval_top_k" :min="1" :max="20" />
        </el-form-item>

        <el-form-item label="RRF 融合系数 k">
          <el-input-number v-model="form.rrf_k" :min="1" :max="200" />
          <span class="form-hint">混合检索 RRF 融合的分母平滑系数，越大融合越平缓</span>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card shadow="never" class="panel read-only-panel">
      <div class="panel-title">只读参数（由服务端配置固定，需重启或改环境变量）</div>
      <el-descriptions :column="3" border>
        <el-descriptions-item label="向量召回候选数 retrieve_top_n">{{ config.retrieve_top_n }}</el-descriptions-item>
        <el-descriptions-item label="返回条数 retrieve_top_k">{{ config.retrieve_top_k }}</el-descriptions-item>
        <el-descriptions-item label="相似度阈值">{{ config.retrieve_score_threshold }}</el-descriptions-item>
        <el-descriptions-item label="分块策略 chunk_strategy">{{ config.chunk_strategy }}</el-descriptions-item>
        <el-descriptions-item label="分块大小 chunk_size">{{ config.chunk_size }}</el-descriptions-item>
        <el-descriptions-item label="分块重叠 chunk_overlap">{{ config.chunk_overlap }}</el-descriptions-item>
      </el-descriptions>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import {
  getRetrieveConfig,
  updateRetrieveConfig,
  type RetrieveConfig,
} from '@/api/admin'

const config = ref<RetrieveConfig>({
  retrieve_mode: 'hybrid',
  retrieve_query_rewrite: false,
  retrieve_hyde: false,
  graph_retrieval_enabled: false,
  graph_retrieval_top_k: 3,
  rrf_k: 60,
  retrieve_top_n: 20,
  retrieve_top_k: 5,
  retrieve_score_threshold: 0.3,
  chunk_strategy: 'semantic',
  chunk_size: 500,
  chunk_overlap: 50,
})

const form = reactive({
  retrieve_mode: 'hybrid',
  retrieve_query_rewrite: false,
  retrieve_hyde: false,
  graph_retrieval_enabled: false,
  graph_retrieval_top_k: 3,
  rrf_k: 60,
})

const loading = ref(false)
const saving = ref(false)

function sync() {
  form.retrieve_mode = config.value.retrieve_mode
  form.retrieve_query_rewrite = config.value.retrieve_query_rewrite
  form.retrieve_hyde = config.value.retrieve_hyde
  form.graph_retrieval_enabled = config.value.graph_retrieval_enabled
  form.graph_retrieval_top_k = config.value.graph_retrieval_top_k
  form.rrf_k = config.value.rrf_k
}

async function load() {
  loading.value = true
  try {
    config.value = await getRetrieveConfig()
    sync()
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

async function onSave() {
  saving.value = true
  try {
    config.value = await updateRetrieveConfig({ ...form })
    sync()
    ElMessage.success('检索策略已保存并即时生效')
  } catch {
    /* 拦截器已提示 */
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.page-header { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 16px; }
.header-actions { display: flex; gap: 8px; flex-shrink: 0; }
.page-title { margin: 0; }
.page-desc { margin: 4px 0 0; color: var(--el-text-color-secondary); font-size: 13px; }
.panel { margin-bottom: 16px; border-radius: 10px; }
.panel :deep(.el-card__body) { padding: 16px 20px; }
.panel-title { font-size: 15px; font-weight: 600; margin-bottom: 16px; }
.config-form { max-width: 720px; }
.form-hint { margin-left: 12px; font-size: 12px; color: var(--el-text-color-secondary); }
.read-only-panel :deep(.el-descriptions) { margin-top: 4px; }
</style>
