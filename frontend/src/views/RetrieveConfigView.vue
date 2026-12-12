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
      <div class="panel-title">常用选项（保存后立即生效）</div>
      <el-form label-width="180px" class="config-form">
        <el-form-item label="查找方式">
          <el-radio-group v-model="form.retrieve_mode">
            <el-radio-button value="hybrid">智能混合（推荐）</el-radio-button>
            <el-radio-button value="dense">理解意思</el-radio-button>
            <el-radio-button value="sparse">精确搜词</el-radio-button>
          </el-radio-group>
          <div class="form-hint form-hint-block">智能混合：两种一起找最稳；精确搜词：只认你输入的原话；理解意思：换个说法也能找到</div>
        </el-form-item>

        <el-form-item label="自动换个问法再搜">
          <el-switch v-model="form.retrieve_query_rewrite" />
          <span class="form-hint">开启后，AI 会把你的问题改写成几种问法一起搜，找到的更多，但速度稍慢</span>
        </el-form-item>

        <el-form-item label="让 AI 先猜答案再搜">
          <el-switch v-model="form.retrieve_hyde" />
          <span class="form-hint">开启后，AI 先猜一个可能的答案，再拿它去匹配文档；对简短问题更灵，但更慢</span>
        </el-form-item>

        <el-form-item label="用关系网补充查找">
          <el-switch v-model="form.graph_retrieval_enabled" />
          <span class="form-hint">开启后，命中一个概念会「顺藤摸瓜」找出相关文档，还能回答「谁和谁什么关系」这类问题</span>
        </el-form-item>

        <el-form-item label="关系网补充几条">
          <el-input-number v-model="form.graph_retrieval_top_k" :min="1" :max="20" />
          <span class="form-hint">开启「关系网补充」后，额外再补几条相关文档，数字越大补得越多</span>
        </el-form-item>

        <el-form-item label="混合查找平衡度">
          <el-input-number v-model="form.rrf_k" :min="1" :max="200" />
          <span class="form-hint">只在「智能混合」下生效：数字越大越看重「两个方式都命中」的结果，越稳</span>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card shadow="never" class="panel read-only-panel">
      <div class="panel-title">高级设置（由管理员统一配置，这里仅供查看）</div>
      <el-descriptions :column="3" border>
        <el-descriptions-item label="候选数量（retrieve_top_n）">{{ config.retrieve_top_n }}</el-descriptions-item>
        <el-descriptions-item label="返回条数（retrieve_top_k）">{{ config.retrieve_top_k }}</el-descriptions-item>
        <el-descriptions-item label="相似度门槛（retrieve_score_threshold）">{{ config.retrieve_score_threshold }}</el-descriptions-item>
        <el-descriptions-item label="分块方式（chunk_strategy）">{{ config.chunk_strategy }}</el-descriptions-item>
        <el-descriptions-item label="每块大小（chunk_size）">{{ config.chunk_size }}</el-descriptions-item>
        <el-descriptions-item label="块与块重叠（chunk_overlap）">{{ config.chunk_overlap }}</el-descriptions-item>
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
.config-form { max-width: 720px; }
.form-hint { margin-left: 12px; font-size: 12px; color: var(--el-text-color-secondary); }
.form-hint-block { display: block; margin-left: 0; margin-top: 8px; width: 100%; line-height: 1.6; }
.read-only-panel :deep(.el-descriptions) { margin-top: 4px; }
</style>
