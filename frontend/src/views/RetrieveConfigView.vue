<!-- RetrieveConfigView.vue —— 检索策略配置：运行时调整 RAG 检索模式，无需重启。 -->
<template>
  <div class="page">
    <div class="page-header">
      <div>
        <h2 class="page-title">检索策略配置</h2>
        <p class="page-desc">调整 AI 在知识库里「怎么找答案」，改完点「保存配置」马上生效，不用重启。</p>
      </div>
      <div class="header-actions">
        <el-button @click="load" :loading="loading">重置</el-button>
        <el-button type="primary" :loading="saving" @click="onSave">保存配置</el-button>
      </div>
    </div>

    <el-card shadow="never" class="panel">
      <div class="panel-title">可调参数（保存后立即生效）</div>
      <el-form label-width="200px" class="config-form">
        <el-form-item label="检索方式" class="row-wrap">
          <el-radio-group v-model="form.retrieve_mode">
            <el-radio-button value="hybrid">混合检索（推荐）</el-radio-button>
            <el-radio-button value="dense">语义检索</el-radio-button>
            <el-radio-button value="sparse">关键词检索</el-radio-button>
          </el-radio-group>
          <div class="form-hint form-hint-block">混合检索：关键词和语义两种一起找，最全面；语义检索：换个说法也能找到意思相近的内容；关键词检索：只按你输入的原词匹配。</div>
        </el-form-item>

        <el-form-item label="查询改写">
          <el-switch v-model="form.retrieve_query_rewrite" />
          <div class="form-hint">把一个问题换成几种问法分别再找一遍，找得更全，但速度稍慢。</div>
        </el-form-item>

        <el-form-item label="假设文档（HyDE）">
          <el-switch v-model="form.retrieve_hyde" />
          <div class="form-hint">先让 AI 猜一个答案，再拿它去匹配文档，短问题更准，但速度稍慢。</div>
        </el-form-item>

        <el-form-item label="图谱增强（GraphRAG）">
          <el-switch v-model="form.graph_retrieval_enabled" />
          <div class="form-hint">顺着知识图谱里的关系找相关文档，还能回答「谁和谁什么关系」。</div>
        </el-form-item>

        <el-form-item label="补充条数">
          <el-input-number v-model="form.graph_retrieval_top_k" :min="1" :max="20" />
          <div class="form-hint">图谱增强时额外再补几条相关文档，数字越大补得越多。</div>
        </el-form-item>

        <el-form-item label="融合系数（RRF）">
          <el-input-number v-model="form.rrf_k" :min="1" :max="200" />
          <div class="form-hint">只在混合检索下生效，越大越看重「两种方式都命中」的结果，越稳。</div>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card shadow="never" class="panel read-only-panel">
      <div class="panel-title">只读参数（由服务端配置固定）</div>
      <el-descriptions :column="3" border>
        <el-descriptions-item label="候选数量">{{ config.retrieve_top_n }}</el-descriptions-item>
        <el-descriptions-item label="返回条数">{{ config.retrieve_top_k }}</el-descriptions-item>
        <el-descriptions-item label="相似度门槛">{{ config.retrieve_score_threshold }}</el-descriptions-item>
        <el-descriptions-item label="分块方式">{{ strategyLabel }}</el-descriptions-item>
        <el-descriptions-item label="分块大小">{{ config.chunk_size }}</el-descriptions-item>
        <el-descriptions-item label="块间重叠">{{ config.chunk_overlap }}</el-descriptions-item>
      </el-descriptions>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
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

// 分块方式在库里存的是英文标识，展示时换成中文，避免普通用户看不懂
const strategyLabel = computed(() => {
  const map: Record<string, string> = {
    semantic: '按语义分块',
    fixed: '按固定长度分块',
    recursive: '按层级递归分块',
  }
  return map[config.value.chunk_strategy] ?? config.value.chunk_strategy
})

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
    ElMessage.success('已保存，马上生效')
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
.config-form { max-width: none; }
.config-form :deep(.el-form-item__content) { flex-wrap: nowrap; align-items: center; gap: 12px; }
.config-form :deep(.el-form-item) { margin-bottom: 18px; }
.form-hint { flex: 1; min-width: 0; font-size: 12px; color: var(--el-text-color-secondary); line-height: 1.6; }
.config-form :deep(.el-form-item.row-wrap .el-form-item__content) { flex-wrap: wrap; }
.form-hint-block { flex: 0 0 100%; margin-top: 6px; }
.read-only-panel :deep(.el-descriptions) { margin-top: 4px; }
</style>
