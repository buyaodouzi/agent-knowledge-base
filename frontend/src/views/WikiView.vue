<!-- WikiView.vue —— Wiki 知识库：知识页目录 + 详情（对接后端，随文档导入自动编译）。 -->
<template>
  <div class="page">
    <div class="page-header">
      <div>
        <h2 class="page-title">Wiki 知识库</h2>
        <p class="page-desc">文档完成处理后自动编译成可读、可追溯的知识页面。</p>
      </div>
      <el-tag type="info" effect="plain">已接入后端 · 自动编译</el-tag>
    </div>

    <!-- 概览 -->
    <div class="stat-grid">
      <div v-for="s in stats" :key="s.label" class="stat-card">
        <div class="stat-icon" :style="{ color: s.color, background: s.bg }"><el-icon><component :is="s.icon" /></el-icon></div>
        <div>
          <div class="stat-value" :style="{ color: s.color }">{{ s.value }}</div>
          <div class="stat-label">{{ s.label }}</div>
        </div>
      </div>
    </div>

    <div class="wiki-body">
      <!-- 左：目录 -->
      <el-card class="panel dir-panel" shadow="never" v-loading="loading">
        <el-input v-model="keyword" placeholder="搜索标题或简介" clearable class="dir-search" :prefix-icon="Search" />
        <div class="cat-tabs">
          <span v-for="c in categories" :key="c" :class="['cat-tab', activeCat === c ? 'active' : '']" @click="activeCat = c">{{ c }}</span>
        </div>
        <div class="dir-head"><span class="muted">知识页目录</span><span class="muted">{{ pages.length }} 页</span></div>
        <div class="dir-list">
          <div v-for="p in filteredPages" :key="p.id" :class="['dir-item', current?.id === p.id ? 'active' : '']" @click="selectPage(p)">
            <div class="dir-title">{{ p.title }}</div>
            <div class="dir-meta">
              <el-tag size="small" effect="plain" :type="pageType(p.page_type)">{{ p.page_type }}</el-tag>
              <span class="muted">{{ p.source_count }} 源</span>
            </div>
          </div>
          <el-empty v-if="!filteredPages.length" description="暂无知识页，导入并处理文档后自动生成" :image-size="70" />
        </div>
      </el-card>

      <!-- 右：详情 -->
      <el-card v-if="current" class="panel detail-panel" shadow="never" v-loading="detailLoading">
        <div class="detail-head">
          <div class="detail-title-row">
            <h3 class="detail-title">{{ current.title }}</h3>
            <el-tag size="small" effect="plain" :type="pageType(current.page_type)">{{ current.page_type }}</el-tag>
            <el-tag v-if="current.department" size="small" effect="plain" type="info">{{ current.department }}</el-tag>
          </div>
          <p class="detail-sub">{{ current.summary || '暂无简介' }}</p>
        </div>

        <div class="section-title">知识要点</div>
        <ul v-if="current.key_points?.length" class="key-points">
          <li v-for="(k, i) in current.key_points" :key="i">{{ k }}</li>
        </ul>
        <el-empty v-else description="暂无要点" :image-size="60" />

        <div class="section-title">正文</div>
        <div class="content-box">{{ current.content || '暂无正文' }}</div>
      </el-card>
      <el-card v-else class="panel detail-panel" shadow="never">
        <el-empty description="选择左侧知识页查看详情" :image-size="100" />
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Search, Reading, Link, Folder } from '@element-plus/icons-vue'
import { listWiki, getWikiDetail, type WikiPage, type WikiPageDetail } from '@/api/admin'

const loading = ref(false)
const detailLoading = ref(false)
const pages = ref<WikiPage[]>([])
const current = ref<WikiPageDetail | null>(null)
const keyword = ref('')
const activeCat = ref('全部')
const categories = ['全部', '概念', '系统', '手册', '策略']

const stats = computed(() => [
  { label: '知识页', value: pages.value.length, icon: Reading, color: 'var(--el-color-primary)', bg: 'var(--el-color-primary-light-9)' },
  { label: '来源引用', value: pages.value.reduce((s, p) => s + p.source_count, 0), icon: Link, color: 'var(--el-color-success)', bg: '#f0faeb' },
  { label: '部门', value: new Set(pages.value.map((p) => p.department).filter(Boolean)).size, icon: Folder, color: 'var(--el-color-warning)', bg: '#fdf7e6' },
])

const filteredPages = computed(() =>
  pages.value.filter((p) => {
    const k = keyword.value.trim().toLowerCase()
    if (k && !p.title.toLowerCase().includes(k) && !(p.summary ?? '').toLowerCase().includes(k)) return false
    if (activeCat.value !== '全部' && p.page_type !== activeCat.value) return false
    return true
  }),
)

function pageType(t: string) {
  return { 概念: 'primary', 系统: 'warning', 手册: 'info', 策略: 'success' }[t] ?? 'info'
}

async function loadPages() {
  loading.value = true
  try {
    pages.value = await listWiki()
    if (pages.value.length && !current.value) {
      await selectPage(pages.value[0])
    }
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

async function selectPage(p: WikiPage) {
  detailLoading.value = true
  try {
    current.value = await getWikiDetail(p.id)
  } catch {
    /* 拦截器已提示 */
  } finally {
    detailLoading.value = false
  }
}

onMounted(loadPages)
</script>

<style scoped>
.page-header { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 16px; }
.page-title { margin: 0 0 4px; }
.page-desc { margin: 0; color: var(--el-text-color-secondary); font-size: 13px; }
.stat-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-bottom: 16px; }
.stat-card { display: flex; align-items: center; gap: 12px; background: #fff; border-radius: 10px; padding: 14px 18px; }
.stat-icon { width: 40px; height: 40px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 20px; }
.stat-value { font-size: 22px; font-weight: 600; }
.stat-label { font-size: 13px; color: var(--el-text-color-secondary); margin-top: 2px; }
.wiki-body { display: grid; grid-template-columns: 360px minmax(0, 1fr); gap: 16px; align-items: start; }
.panel { border-radius: 10px; }
.panel :deep(.el-card__body) { padding: 14px; }
.dir-search { margin-bottom: 10px; }
.cat-tabs { display: flex; gap: 4px; flex-wrap: wrap; margin-bottom: 10px; }
.cat-tab { padding: 3px 10px; border-radius: 6px; font-size: 13px; color: var(--el-text-color-regular); cursor: pointer; }
.cat-tab.active { background: var(--el-color-primary-light-9); color: var(--el-color-primary); font-weight: 500; }
.dir-head { display: flex; justify-content: space-between; margin-bottom: 6px; }
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
.dir-list { display: flex; flex-direction: column; gap: 4px; max-height: 520px; overflow-y: auto; }
.dir-item { padding: 8px 10px; border-radius: 8px; border: 1px solid transparent; cursor: pointer; }
.dir-item:hover { background: #f7f9fc; }
.dir-item.active { background: var(--el-color-primary-light-9); border-color: #c6e2ff; }
.dir-title { font-size: 13px; color: var(--el-text-color-primary); }
.dir-meta { display: flex; align-items: center; gap: 6px; margin-top: 3px; }
.detail-head { margin-bottom: 12px; }
.detail-title-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.detail-title { margin: 0; font-size: 18px; font-weight: 600; }
.detail-sub { margin: 6px 0 0; font-size: 13px; color: var(--el-text-color-secondary); }
.section-title { font-size: 14px; font-weight: 600; margin: 14px 0 8px; }
.key-points { margin: 0; padding-left: 18px; color: var(--el-text-color-primary); font-size: 13px; line-height: 1.8; }
.content-box { white-space: pre-wrap; max-height: 360px; overflow-y: auto; background: #f8fafc; border-radius: 8px; padding: 12px; font-size: 13px; line-height: 1.7; color: var(--el-text-color-regular); }
</style>
