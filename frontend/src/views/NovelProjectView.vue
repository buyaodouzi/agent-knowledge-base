<!-- NovelProjectView.vue —— 小说项目详情：四本台账（人物库/事实/伏笔/章节）编辑与查看。 -->
<template>
  <div class="page">
    <div class="page-header">
      <div class="header-left">
        <el-button text @click="goBack">
          <el-icon style="margin-right: 2px"><ArrowLeft /></el-icon>返回
        </el-button>
        <div>
          <h2 class="page-title">{{ project?.name || '加载中…' }}</h2>
          <p class="page-desc">
            <el-tag v-if="project" size="small" :type="statusType(project.status)" effect="plain">{{ statusLabel(project.status) }}</el-tag>
            <span v-if="project" class="meta">环节：<b>{{ project.current_stage }}</b> · 当前章节：<b>{{ project.current_chapter }}</b> · 题材：{{ project.genre || '-' }}</span>
          </p>
        </div>
      </div>
      <div class="header-actions">
        <el-button type="primary" :loading="advancing" :disabled="!project" @click="advance">
          <el-icon style="margin-right: 4px"><VideoPlay /></el-icon>推进
        </el-button>
        <el-button @click="loadAll" :loading="loading">
          <el-icon style="margin-right: 4px"><Refresh /></el-icon>刷新
        </el-button>
      </div>
    </div>

    <el-tabs v-model="activeTab">
      <!-- 人物库 -->
      <el-tab-pane label="人物库" name="characters">
        <el-card class="panel" shadow="never">
          <div class="tab-toolbar">
            <el-button type="primary" size="small" @click="openCharacter()">
              <el-icon style="margin-right: 4px"><Plus /></el-icon>新增人物
            </el-button>
          </div>
          <el-table :data="ledgers.characters" size="small">
            <el-table-column prop="name" label="角色名" width="140" />
            <el-table-column label="别名" width="140">
              <template #default="{ row }">{{ (row.aliases || []).join('、') || '-' }}</template>
            </el-table-column>
            <el-table-column prop="personality" label="性格" min-width="180" show-overflow-tooltip />
            <el-table-column prop="abilities" label="能力" min-width="140" show-overflow-tooltip />
            <el-table-column prop="arc" label="人物弧线" min-width="180" show-overflow-tooltip />
            <el-table-column label="关系" width="220">
              <template #default="{ row }">
                <span v-if="(row.relationships || []).length" class="rel-cell">{{ fmtRel(row.relationships) }}</span>
                <span v-else class="rel-empty">-</span>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="130" fixed="right">
              <template #default="{ row }">
                <el-button size="small" text @click="openCharacter(row)">编辑</el-button>
                <el-button size="small" text type="danger" @click="delCharacter(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="!ledgers.characters.length" description="暂无人物" :image-size="70" />
        </el-card>
      </el-tab-pane>

      <!-- 事实台账 -->
      <el-tab-pane label="事实台账" name="facts">
        <el-card class="panel" shadow="never">
          <div class="tab-toolbar">
            <el-button type="primary" size="small" @click="openFact()">
              <el-icon style="margin-right: 4px"><Plus /></el-icon>新增事实
            </el-button>
          </div>
          <el-table :data="ledgers.facts" size="small">
            <el-table-column prop="fact_key" label="事实键" min-width="180" show-overflow-tooltip />
            <el-table-column prop="value" label="值" min-width="220" show-overflow-tooltip />
            <el-table-column prop="source_chapter" label="来源章" width="90" />
            <el-table-column label="操作" width="130" fixed="right">
              <template #default="{ row }">
                <el-button size="small" text @click="openFact(row)">编辑</el-button>
                <el-button size="small" text type="danger" @click="delFact(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="!ledgers.facts.length" description="暂无事实" :image-size="70" />
        </el-card>
      </el-tab-pane>

      <!-- 伏笔台账 -->
      <el-tab-pane label="伏笔台账" name="foreshadows">
        <el-card class="panel" shadow="never">
          <div class="tab-toolbar">
            <el-button type="primary" size="small" @click="openForeshadow()">
              <el-icon style="margin-right: 4px"><Plus /></el-icon>新增伏笔
            </el-button>
          </div>
          <el-table :data="ledgers.foreshadows" size="small">
            <el-table-column prop="name" label="伏笔名" width="150" />
            <el-table-column prop="form" label="形式/内容" min-width="200" show-overflow-tooltip />
            <el-table-column prop="planted_chapter" label="埋设章" width="90" />
            <el-table-column label="状态" width="90">
              <template #default="{ row }">
                <el-tag size="small" :type="row.status ? 'success' : 'warning'" effect="plain">
                  {{ row.status ? '已回收' : '埋设中' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="recycled_chapter" label="回收章" width="90" />
            <el-table-column label="操作" width="180" fixed="right">
              <template #default="{ row }">
                <el-button v-if="!row.status" size="small" text type="success" @click="recycleForeshadow(row)">标记回收</el-button>
                <el-button size="small" text type="danger" @click="delForeshadow(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="!ledgers.foreshadows.length" description="暂无伏笔" :image-size="70" />
        </el-card>
      </el-tab-pane>

      <!-- 章节列表 -->
      <el-tab-pane label="章节列表" name="chapters">
        <el-card class="panel" shadow="never">
          <el-table :data="ledgers.chapters" size="small">
            <el-table-column prop="chapter_no" label="章号" width="80" />
            <el-table-column prop="title" label="标题" min-width="180" show-overflow-tooltip />
            <el-table-column prop="summary" label="摘要" min-width="260" show-overflow-tooltip />
            <el-table-column prop="tokens" label="Token" width="90" />
            <el-table-column label="状态" width="90">
              <template #default="{ row }">
                <el-tag size="small" :type="row.status ? 'success' : 'info'" effect="plain">
                  {{ row.status ? '定稿' : '草稿' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="100" fixed="right">
              <template #default="{ row }">
                <el-button size="small" text type="primary" @click="viewChapter(row)">查看</el-button>
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="!ledgers.chapters.length" description="暂无章节" :image-size="70" />
        </el-card>
      </el-tab-pane>
    </el-tabs>

    <!-- 人物编辑弹窗 -->
    <el-dialog v-model="charDialog" :title="charEditing ? '编辑人物' : '新增人物'" width="600px">
      <el-form :model="charForm" label-width="90px">
        <el-form-item label="角色名" required>
          <el-input v-model="charForm.name" />
        </el-form-item>
        <el-form-item label="别名">
          <el-input v-model="charForm.aliasesText" placeholder="逗号分隔，如：阿九,九爷" />
        </el-form-item>
        <el-form-item label="性格">
          <el-input v-model="charForm.personality" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="能力">
          <el-input v-model="charForm.abilities" placeholder="如：御剑术,读心" />
        </el-form-item>
        <el-form-item label="人物弧线">
          <el-input v-model="charForm.arc" type="textarea" :rows="2" placeholder="起点 → 转变 → 终点" />
        </el-form-item>
        <el-form-item label="关系">
          <el-input v-model="charForm.relationshipsText" type="textarea" :rows="3" placeholder='JSON，如 [{"target":"李四","relation":"宿敌"}]' />
        </el-form-item>
        <el-form-item label="事实">
          <el-input v-model="charForm.factsText" type="textarea" :rows="2" placeholder='JSON，如 {"father_alive":"false"}' />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="charDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveCharacter">保存</el-button>
      </template>
    </el-dialog>

    <!-- 事实编辑弹窗 -->
    <el-dialog v-model="factDialog" :title="factEditing ? '编辑事实' : '新增事实'" width="520px">
      <el-form :model="factForm" label-width="90px">
        <el-form-item label="事实键" required>
          <el-input v-model="factForm.fact_key" placeholder="如 father_alive" :disabled="!!factEditing" />
        </el-form-item>
        <el-form-item label="值">
          <el-input v-model="factForm.value" type="textarea" :rows="3" placeholder="如 false（确定态）" />
        </el-form-item>
        <el-form-item label="来源章">
          <el-input-number v-model="factForm.source_chapter" :min="0" controls-position="right" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="factDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveFact">保存</el-button>
      </template>
    </el-dialog>

    <!-- 伏笔编辑弹窗 -->
    <el-dialog v-model="fsDialog" :title="fsEditing ? '编辑伏笔' : '新增伏笔'" width="520px">
      <el-form :model="fsForm" label-width="90px">
        <el-form-item label="伏笔名" required>
          <el-input v-model="fsForm.name" />
        </el-form-item>
        <el-form-item label="形式/内容">
          <el-input v-model="fsForm.form" type="textarea" :rows="3" placeholder="埋下的线索/暗示" />
        </el-form-item>
        <el-form-item label="埋设章">
          <el-input-number v-model="fsForm.planted_chapter" :min="0" controls-position="right" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="fsDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveForeshadow">保存</el-button>
      </template>
    </el-dialog>

    <!-- 章节内容抽屉 -->
    <el-drawer v-model="chapterDrawer" :title="`第 ${viewingChapter?.chapter_no ?? ''} 章 ${viewingChapter?.title ?? ''}`" size="60%">
      <div class="chapter-content">{{ viewingChapter?.content || '（空）' }}</div>
      <div v-if="viewingChapter?.summary" class="chapter-summary">
        <div class="summary-title">摘要</div>
        {{ viewingChapter.summary }}
      </div>
    </el-drawer>

    <!-- 状态机推进抽屉 -->
    <el-drawer v-model="advanceDrawer" title="状态机推进中" size="55%" :close-on-click-modal="false">
      <div class="advance-stage">
        <el-tag type="primary" effect="dark">{{ advanceStage || '准备中…' }}</el-tag>
        <span v-if="!advancing" class="advance-done-tip">已结束</span>
      </div>
      <div v-if="advanceText" class="advance-text">{{ advanceText }}</div>
      <div v-if="advanceLog.length" class="advance-log">
        <div v-for="(l, i) in advanceLog" :key="i" class="log-line">{{ l }}</div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowLeft, Plus, Refresh, VideoPlay } from '@element-plus/icons-vue'
import {
  advanceNovel,
  createNovelCharacter,
  createNovelForeshadow,
  deleteNovelCharacter,
  deleteNovelFact,
  deleteNovelForeshadow,
  getNovel,
  getNovelLedgers,
  updateNovelCharacter,
  updateNovelForeshadow,
  upsertNovelFact,
  type NovelCharacter,
  type NovelChapter,
  type NovelFact,
  type NovelForeshadow,
  type NovelLedgers,
  type NovelProject,
} from '@/api/novel'

const route = useRoute()
const router = useRouter()
const projectId = computed(() => Number(route.params.id))

const project = ref<NovelProject | null>(null)
const ledgers = ref<NovelLedgers>({ characters: [], facts: [], foreshadows: [], chapters: [] })
const loading = ref(false)
const activeTab = ref('characters')

function statusLabel(s: number) {
  return s === 0 ? '草稿' : s === 1 ? '连载中' : '完结'
}
function statusType(s: number): 'info' | 'success' | 'warning' {
  return s === 0 ? 'info' : s === 1 ? 'success' : 'warning'
}

function fmtRel(rels: Array<{ target: string; relation: string; note?: string }>): string {
  return rels
    .map((r) => `${r.target}${r.relation ? `（${r.relation}）` : ''}`)
    .join('、')
}

async function loadAll() {
  loading.value = true
  try {
    project.value = await getNovel(projectId.value)
    ledgers.value = await getNovelLedgers(projectId.value)
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

function goBack() {
  router.push('/novels')
}

// ---------- 人物 ----------
const charDialog = ref(false)
const charEditing = ref<NovelCharacter | null>(null)
const saving = ref(false)
const charForm = reactive({ name: '', aliasesText: '', personality: '', abilities: '', arc: '', relationshipsText: '', factsText: '' })

function parseJson(text: string): unknown | null | undefined {
  const t = text.trim()
  if (!t) return null
  try {
    return JSON.parse(t)
  } catch {
    ElMessage.error('JSON 格式不正确')
    return undefined
  }
}

function openCharacter(row?: NovelCharacter) {
  charEditing.value = row || null
  charForm.name = row?.name || ''
  charForm.aliasesText = (row?.aliases || []).join(',')
  charForm.personality = row?.personality || ''
  charForm.abilities = row?.abilities || ''
  charForm.arc = row?.arc || ''
  charForm.relationshipsText = row?.relationships ? JSON.stringify(row.relationships) : ''
  charForm.factsText = row?.facts ? JSON.stringify(row.facts) : ''
  charDialog.value = true
}

async function saveCharacter() {
  if (!charForm.name.trim()) {
    ElMessage.warning('请填写角色名')
    return
  }
  const relationships = parseJson(charForm.relationshipsText)
  const facts = parseJson(charForm.factsText)
  if (relationships === undefined || facts === undefined) return
  saving.value = true
  try {
    const payload = {
      name: charForm.name.trim(),
      aliases: charForm.aliasesText.split(',').map((s) => s.trim()).filter(Boolean),
      personality: charForm.personality || null,
      abilities: charForm.abilities || null,
      arc: charForm.arc || null,
      relationships: relationships as NovelCharacter['relationships'],
      facts: facts as NovelCharacter['facts'],
    }
    if (charEditing.value) {
      await updateNovelCharacter(projectId.value, charEditing.value.id, payload)
      ElMessage.success('已保存')
    } else {
      await createNovelCharacter(projectId.value, payload)
      ElMessage.success('已新增')
    }
    charDialog.value = false
    ledgers.value = await getNovelLedgers(projectId.value)
  } catch {
    /* 拦截器已提示 */
  } finally {
    saving.value = false
  }
}

async function delCharacter(row: NovelCharacter) {
  await ElMessageBox.confirm(`确认删除人物「${row.name}」？`, '删除确认', { type: 'warning' })
  await deleteNovelCharacter(projectId.value, row.id)
  ElMessage.success('已删除')
  ledgers.value = await getNovelLedgers(projectId.value)
}

// ---------- 事实 ----------
const factDialog = ref(false)
const factEditing = ref<NovelFact | null>(null)
const factForm = reactive({ fact_key: '', value: '', source_chapter: null as number | null })

function openFact(row?: NovelFact) {
  factEditing.value = row || null
  factForm.fact_key = row?.fact_key || ''
  factForm.value = row?.value || ''
  factForm.source_chapter = row?.source_chapter ?? null
  factDialog.value = true
}

async function saveFact() {
  if (!factForm.fact_key.trim()) {
    ElMessage.warning('请填写事实键')
    return
  }
  saving.value = true
  try {
    await upsertNovelFact(projectId.value, {
      fact_key: factForm.fact_key.trim(),
      value: factForm.value || null,
      source_chapter: factForm.source_chapter,
    })
    ElMessage.success('已保存')
    factDialog.value = false
    ledgers.value = await getNovelLedgers(projectId.value)
  } catch {
    /* 拦截器已提示 */
  } finally {
    saving.value = false
  }
}

async function delFact(row: NovelFact) {
  await ElMessageBox.confirm(`确认删除事实「${row.fact_key}」？`, '删除确认', { type: 'warning' })
  await deleteNovelFact(projectId.value, row.id)
  ElMessage.success('已删除')
  ledgers.value = await getNovelLedgers(projectId.value)
}

// ---------- 伏笔 ----------
const fsDialog = ref(false)
const fsEditing = ref<NovelForeshadow | null>(null)
const fsForm = reactive({ name: '', form: '', planted_chapter: null as number | null })

function openForeshadow(row?: NovelForeshadow) {
  fsEditing.value = row || null
  fsForm.name = row?.name || ''
  fsForm.form = row?.form || ''
  fsForm.planted_chapter = row?.planted_chapter ?? null
  fsDialog.value = true
}

async function saveForeshadow() {
  if (!fsForm.name.trim()) {
    ElMessage.warning('请填写伏笔名')
    return
  }
  saving.value = true
  try {
    const payload = { name: fsForm.name.trim(), form: fsForm.form || null, planted_chapter: fsForm.planted_chapter }
    if (fsEditing.value) {
      await updateNovelForeshadow(projectId.value, fsEditing.value.id, payload)
      ElMessage.success('已保存')
    } else {
      await createNovelForeshadow(projectId.value, payload)
      ElMessage.success('已新增')
    }
    fsDialog.value = false
    ledgers.value = await getNovelLedgers(projectId.value)
  } catch {
    /* 拦截器已提示 */
  } finally {
    saving.value = false
  }
}

async function recycleForeshadow(row: NovelForeshadow) {
  const { value } = await ElMessageBox.prompt('该伏笔在哪一章回收？', '标记回收', {
    inputPattern: /^\d+$/,
    inputErrorMessage: '请输入章节号（数字）',
  })
  await updateNovelForeshadow(projectId.value, row.id, { status: 1, recycled_chapter: Number(value) })
  ElMessage.success('已标记回收')
  ledgers.value = await getNovelLedgers(projectId.value)
}

async function delForeshadow(row: NovelForeshadow) {
  await ElMessageBox.confirm(`确认删除伏笔「${row.name}」？`, '删除确认', { type: 'warning' })
  await deleteNovelForeshadow(projectId.value, row.id)
  ElMessage.success('已删除')
  ledgers.value = await getNovelLedgers(projectId.value)
}

// ---------- 章节 ----------
const chapterDrawer = ref(false)
const viewingChapter = ref<NovelChapter | null>(null)

function viewChapter(row: NovelChapter) {
  viewingChapter.value = row
  chapterDrawer.value = true
}

// ---------- 推进（8 环节状态机，SSE） ----------
const advanceDrawer = ref(false)
const advancing = ref(false)
const advanceStage = ref('')
const advanceText = ref('')
const advanceLog = ref<string[]>([])

function truncate(s: string, n: number) {
  return s.length > n ? s.slice(0, n) + '…' : s
}

async function advance() {
  if (!project.value || advancing.value) return
  advancing.value = true
  advanceDrawer.value = true
  advanceStage.value = ''
  advanceText.value = ''
  advanceLog.value = []
  try {
    await advanceNovel(projectId.value, (evt) => {
      if (evt.type === 'stage') {
        advanceStage.value = `${evt.stage}（第 ${evt.chapter} 章）`
        advanceText.value = ''
        advanceLog.value.push(`▶ 进入环节：${evt.stage}`)
      } else if (evt.type === 'delta') {
        advanceText.value += evt.content
      } else if (evt.type === 'stage_done') {
        advanceLog.value.push(`✅ ${evt.stage} 完成 → ${evt.next_stage}`)
        if (evt.summary) {
          if (advanceStage.value.startsWith('初稿')) {
            advanceLog.value.push(`   摘要：${truncate(evt.summary, 200)}`)
          } else {
            advanceText.value = evt.summary
          }
        }
      } else if (evt.type === 'done') {
        advanceLog.value.push(`🎉 推进完成，当前环节：${evt.next_stage}（第 ${evt.next_chapter} 章）`)
        ElMessage.success('推进完成')
      } else if (evt.type === 'error') {
        advanceLog.value.push(`❌ ${evt.content}`)
        ElMessage.error(evt.content)
      }
    })
  } catch (e) {
    ElMessage.error((e as Error)?.message || '推进失败')
  } finally {
    advancing.value = false
    await loadAll()
  }
}

onMounted(loadAll)
</script>

<style scoped>
.page-header { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 8px; }
.header-left { display: flex; align-items: flex-start; gap: 8px; }
.header-actions { display: flex; gap: 8px; }
.page-title { margin: 0; }
.page-desc { margin: 4px 0 0; color: var(--el-text-color-secondary); font-size: 13px; display: flex; align-items: center; gap: 8px; }
.meta { font-size: 13px; }
.panel { border-radius: 10px; }
.panel :deep(.el-card__body) { padding: 16px; }
.tab-toolbar { display: flex; justify-content: flex-end; margin-bottom: 12px; }
.chapter-content { white-space: pre-wrap; line-height: 1.9; font-size: 14px; }
.chapter-summary { margin-top: 20px; padding: 12px; background: var(--el-fill-color-light); border-radius: 8px; font-size: 13px; color: var(--el-text-color-secondary); line-height: 1.7; }
.summary-title { font-weight: 600; color: var(--el-text-color-primary); margin-bottom: 4px; }
.advance-stage { display: flex; align-items: center; gap: 8px; margin-bottom: 12px; }
.advance-done-tip { font-size: 13px; color: var(--el-text-color-secondary); }
.advance-text { white-space: pre-wrap; line-height: 1.8; font-size: 13px; padding: 12px; background: var(--el-fill-color-light); border-radius: 8px; max-height: 60vh; overflow-y: auto; margin-bottom: 12px; }
.advance-log { font-size: 13px; color: var(--el-text-color-regular); }
.log-line { line-height: 1.8; white-space: pre-wrap; word-break: break-all; }
.rel-cell { font-size: 12px; color: var(--el-text-color-regular); }
.rel-empty { color: var(--el-text-color-placeholder); }
</style>
