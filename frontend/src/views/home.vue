<template>
  <!--
    frontend/src/views/home.vue
    三栏布局：左（Smart Library）/ 中（开工任务清单）/ 右（对话）
    - 左右栏可收起（收起后显示窄条 + 展开按钮 + 竖排标签）
    - 左右分隔条可拖拽调节宽度，各栏有最小宽度
    - 左栏分上（标题）/ 中（待定）/ 下（上传按钮）三部分
    - 中栏展示按环节排列的开工任务清单
  -->
  <div ref="layoutRef" class="layout" :class="{ dragging: isDragging }">
    <!-- ===== 左栏：Smart Library ===== -->
    <aside class="panel panel-side" :style="leftStyle">
      <template v-if="!leftCollapsed">
        <!-- 上：Smart Library + 收起图标 -->
        <header class="panel-header">
          <span class="panel-title">Smart Library</span>
          <button class="icon-btn" title="收起" @click="leftCollapsed = true">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 18 9 12 15 6" /></svg>
          </button>
        </header>

        <!-- 中：待定 -->
        <div class="panel-body">
          <p class="tbd-text">待定</p>
        </div>

        <!-- 下：上传按钮（仅 UI，暂无事件） -->
        <footer class="panel-footer">
          <button class="upload-btn" type="button">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><polyline points="17 8 12 3 7 8" /><line x1="12" y1="3" x2="12" y2="15" /></svg>
            <span>上传文件</span>
          </button>
        </footer>
      </template>
      <template v-else>
        <div class="rail">
          <button class="rail-btn" title="展开左侧" @click="leftCollapsed = false">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 18 15 12 9 6" /></svg>
          </button>
          <span class="rail-label">Smart Library</span>
        </div>
      </template>
    </aside>

    <!-- 左分隔条 -->
    <div class="divider" @mousedown.prevent="startDrag('left', $event)"><span class="grip"></span></div>

    <!-- ===== 中栏：开工任务清单 ===== -->
    <main class="panel panel-center">
      <header class="panel-header">
        <span class="panel-title">开工任务清单</span>
        <span class="panel-sub">待实现 {{ stats.todo }} · 需前置 {{ stats.blocked }} · 已具备 {{ stats.done }}</span>
      </header>
      <div class="panel-body">
        <section v-for="(stage, si) in taskStages" :key="si" class="stage">
          <div class="stage-head">
            <span class="stage-name">{{ stage.name }}</span>
            <span class="stage-meta">{{ stage.items.length }} 项</span>
          </div>
          <ul class="tasks">
            <li v-for="(t, ti) in stage.items" :key="ti" class="task" :class="'is-' + t.status">
              <span class="badge">{{ statusLabel[t.status] }}</span>
              <div class="task-main">
                <div class="task-title">{{ t.title }}</div>
                <code v-if="t.path" class="task-path">{{ t.path }}</code>
                <div v-if="t.note" class="task-note">{{ t.note }}</div>
              </div>
            </li>
          </ul>
        </section>
      </div>
    </main>

    <!-- 右分隔条 -->
    <div class="divider" @mousedown.prevent="startDrag('right', $event)"><span class="grip"></span></div>

    <!-- ===== 右栏：对话 ===== -->
    <aside class="panel panel-side" :style="rightStyle">
      <template v-if="!rightCollapsed">
        <header class="panel-header">
          <button class="icon-btn" title="收起" @click="rightCollapsed = true">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 18 15 12 9 6" /></svg>
          </button>
          <span class="panel-title">右侧对话</span>
        </header>
        <div class="panel-body">
          <div class="sk-bubble sk-ai"></div>
          <div class="sk-bubble sk-user"></div>
          <div class="sk-bubble sk-ai"></div>
          <div class="sk-bubble sk-user"></div>
        </div>
      </template>
      <template v-else>
        <div class="rail">
          <button class="rail-btn" title="展开右侧" @click="rightCollapsed = false">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 18 9 12 15 6" /></svg>
          </button>
          <span class="rail-label">对话</span>
        </div>
      </template>
    </aside>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from 'vue'

/* ==================== 布局：宽度 / 收起 / 拖拽 ==================== */

// 最小宽度（px）
const MIN_LEFT = 220
const MIN_RIGHT = 260
const MIN_CENTER = 420 // 与下方 CSS 的 .panel-center { min-width } 保持一致
const COLLAPSED_W = 40 // 收起后的窄条宽度
const DIVIDER_W = 10 // 两根分隔条总宽（5px * 2）

const leftWidth = ref(280)
const rightWidth = ref(340)
const leftCollapsed = ref(false)
const rightCollapsed = ref(false)
const isDragging = ref(false)
const layoutRef = ref<HTMLElement | null>(null)

const leftStyle = computed(() => ({
  width: `${leftCollapsed.value ? COLLAPSED_W : leftWidth.value}px`,
}))
const rightStyle = computed(() => ({
  width: `${rightCollapsed.value ? COLLAPSED_W : rightWidth.value}px`,
}))

function clamp(v: number, min: number, max: number): number {
  const lo = Math.min(min, max)
  const hi = Math.max(min, max)
  return Math.min(Math.max(v, lo), hi)
}

let cleanup: (() => void) | null = null
onBeforeUnmount(() => cleanup?.())

/** 开始拖拽分隔条：side = 'left' 拖左分隔条（调左栏宽），'right' 拖右分隔条（调右栏宽） */
function startDrag(side: 'left' | 'right', e: MouseEvent) {
  const container = layoutRef.value
  if (!container) return

  // 收起状态下拖动 = 先展开到最小宽度
  if (side === 'left' && leftCollapsed.value) {
    leftCollapsed.value = false
    leftWidth.value = MIN_LEFT
  }
  if (side === 'right' && rightCollapsed.value) {
    rightCollapsed.value = false
    rightWidth.value = MIN_RIGHT
  }

  const startX = e.clientX
  const startLeft = leftWidth.value
  const startRight = rightWidth.value

  isDragging.value = true
  document.body.style.cursor = 'col-resize'
  document.body.style.userSelect = 'none'

  const onMove = (ev: MouseEvent) => {
    const dx = ev.clientX - startX
    const cw = container.clientWidth
    if (side === 'left') {
      const rightEff = rightCollapsed.value ? COLLAPSED_W : rightWidth.value
      const maxLeft = cw - MIN_CENTER - rightEff - DIVIDER_W
      leftWidth.value = clamp(startLeft + dx, MIN_LEFT, maxLeft)
    } else {
      const leftEff = leftCollapsed.value ? COLLAPSED_W : leftWidth.value
      const maxRight = cw - MIN_CENTER - leftEff - DIVIDER_W
      rightWidth.value = clamp(startRight - dx, MIN_RIGHT, maxRight)
    }
  }

  const onUp = () => {
    isDragging.value = false
    document.body.style.cursor = ''
    document.body.style.userSelect = ''
    window.removeEventListener('mousemove', onMove)
    window.removeEventListener('mouseup', onUp)
    cleanup = null
  }

  window.addEventListener('mousemove', onMove)
  window.addEventListener('mouseup', onUp)
  cleanup = onUp
}

/* ==================== 开工任务清单（按环节排列） ==================== */

type TaskStatus = 'done' | 'todo' | 'blocked'

interface TaskItem {
  title: string
  status: TaskStatus
  path?: string
  note?: string
}

interface TaskStage {
  name: string
  items: TaskItem[]
}

const statusLabel: Record<TaskStatus, string> = {
  done: '已具备',
  todo: '待实现',
  blocked: '需前置',
}

const taskStages: TaskStage[] = [
  {
    name: '阶段 0 · 环境准备（开工前必做）',
    items: [
      {
        title: '启动 Docker Desktop 并拉起 MySQL 容器',
        status: 'blocked',
        path: 'docker desktop start → docker compose up -d',
        note: '当前 Docker 引擎未运行，需确认为 ai-kb-mysql healthy',
      },
      {
        title: '决定嵌入方案：local 还是 api',
        status: 'blocked',
        path: 'backend/.env → EMBEDDING_PROVIDER',
        note: 'local 需 torch + sentence-transformers（体积大）；api 可复用已装的 httpx',
      },
      {
        title: '补装解析与向量依赖',
        status: 'blocked',
        path: 'numpy / pypdf / python-docx / faiss-cpu',
        note: 'requirements.txt 已声明，但 venv 中均未安装',
      },
    ],
  },
  {
    name: '阶段 1 · 基础工具层',
    items: [
      { title: '统一日志：控制台 + 文件双输出', status: 'todo', path: 'app/core/logging.py' },
      { title: '统一异常与全局异常处理器', status: 'todo', path: 'app/core/exceptions.py' },
      { title: 'UUID 生成工具', status: 'todo', path: 'app/utils/id.py' },
      { title: '文本清洗与分段', status: 'todo', path: 'app/utils/text.py' },
      {
        title: '文件落盘 + 类型/大小校验 + SHA-256',
        status: 'todo',
        path: 'app/utils/file.py',
        note: '上传功能直接依赖，建议最先做',
      },
    ],
  },
  {
    name: '阶段 2 · RAG 核心链路（项目灵魂）',
    items: [
      {
        title: '文档解析：抽象基类 + PDF / Word / 文本',
        status: 'todo',
        path: 'app/rag/loader/{base,pdf_loader,docx_loader,text_loader}.py',
      },
      { title: '递归字符切片（含重叠窗口）', status: 'todo', path: 'app/rag/splitter/recursive_splitter.py' },
      {
        title: '向量化：抽象基类 + 本地 / 云端实现',
        status: 'todo',
        path: 'app/rag/embedding/{base,local_embedding,api_embedding}.py',
      },
      {
        title: '向量存取：抽象基类 + MySQL / FAISS',
        status: 'todo',
        path: 'app/rag/vectorstore/{base,mysql_store,faiss_store}.py',
      },
      { title: '索引流水线编排：解析→切片→向量化→入库', status: 'todo', path: 'app/rag/pipeline.py' },
    ],
  },
  {
    name: '阶段 3 · 服务层',
    items: [
      {
        title: '文档服务：落库 + 触发索引 + 状态流转',
        status: 'todo',
        path: 'app/services/document_service.py',
        note: 'pending → parsing → indexing → ready / failed',
      },
      { title: '文档出入参模型（与 ORM 分离）', status: 'todo', path: 'app/schemas/document.py' },
    ],
  },
  {
    name: '阶段 4 · 接口层（打通上传）',
    items: [
      { title: 'FastAPI 实例 + 中间件 + 路由注册', status: 'todo', path: 'app/main.py' },
      { title: '依赖注入：DB 会话 / 配置 / 当前用户', status: 'todo', path: 'app/api/deps.py' },
      {
        title: '文档接口：上传 / 列表 / 详情 / 删除 / 重建索引',
        status: 'todo',
        path: 'app/api/v1/documents.py',
      },
      { title: 'v1 路由汇总', status: 'todo', path: 'app/api/v1/router.py' },
    ],
  },
  {
    name: '阶段 5 · 前端对接（上传闭环）',
    items: [
      { title: '文档接口请求封装', status: 'todo', path: 'frontend/src/api/document.ts' },
      {
        title: '上传组件（对接左栏「上传文件」按钮）',
        status: 'todo',
        path: 'frontend/src/components/FileUploader.vue',
      },
      { title: '知识库管理页：文档列表 + 状态展示', status: 'todo', path: 'frontend/src/views/KnowledgeBaseView.vue' },
    ],
  },
  {
    name: '阶段 6 · 检索与问答（下一阶段）',
    items: [
      {
        title: '检索与重排：相似度查询 / top_k / 阈值 / 精排',
        status: 'todo',
        path: 'app/rag/retriever/{vector_retriever,reranker}.py',
      },
      { title: '大模型统一客户端 + 问答提示词', status: 'todo', path: 'app/llm/client.py、app/llm/prompts/qa.py' },
      { title: '问答服务：检索→拼提示词→调模型→存历史', status: 'todo', path: 'app/services/chat_service.py' },
      { title: '问答接口（含 SSE 流式）', status: 'todo', path: 'app/api/v1/chat.py' },
      {
        title: '对话页与流式渲染',
        status: 'todo',
        path: 'ChatView.vue + MessageBubble.vue + CitationCard.vue + useChatStream.ts',
      },
    ],
  },
  {
    name: '阶段 7 · 验证与收尾',
    items: [
      { title: '文档链路与问答链路测试', status: 'todo', path: 'backend/tests/' },
      { title: '批量导入建索引脚本', status: 'todo', path: 'scripts/ingest_docs.py' },
      { title: '重建索引脚本（换模型/切片策略后）', status: 'todo', path: 'scripts/rebuild_index.py' },
      { title: '环境自检脚本', status: 'todo', path: 'scripts/check_env.py' },
      { title: '权限初始化数据（角色 / 权限点）', status: 'todo', path: 'role / permission / role_permission seed' },
    ],
  },
  {
    name: '已具备的地基（无需开工，仅供对照）',
    items: [
      {
        title: '22 张表 + ORM 模型 + 带注释 DDL（已在容器验证）',
        status: 'done',
        path: 'app/models/、migrations/sql/001_schema_init.sql',
      },
      { title: '数据库连接层：配置 / 基类 / 会话 / 建表', status: 'done', path: 'app/core/config.py、app/db/' },
      {
        title: '环境配置已填（LLM Key 已设置、切片与检索参数就绪）',
        status: 'done',
        path: 'backend/.env',
      },
      { title: '接口契约文档', status: 'done', path: 'docs/接口约定.md' },
      {
        title: '可插拔目录骨架（解析器 / 嵌入 / 向量库三处可替换）',
        status: 'done',
        path: 'app/rag/ 各模块文件已建',
      },
      { title: '运行期目录与前端骨架', status: 'done', path: 'storage/、frontend/' },
    ],
  },
]

const stats = computed(() => {
  let todo = 0
  let done = 0
  let blocked = 0
  for (const stage of taskStages) {
    for (const item of stage.items) {
      if (item.status === 'todo') todo++
      else if (item.status === 'done') done++
      else blocked++
    }
  }
  return { todo, done, blocked }
})
</script>

<style>
html,
body,
#app {
  margin: 0;
  height: 100%;
}
body {
  font-family: system-ui, -apple-system, 'Segoe UI', Roboto, 'PingFang SC', 'Microsoft YaHei', sans-serif;
}
</style>

<style scoped>
.layout {
  display: flex;
  height: 100vh;
  overflow: hidden;
  background: #eef1f5;
  color: #1f2937;
}

.panel {
  display: flex;
  flex-direction: column;
  min-width: 0;
  overflow: hidden;
  background: #fff;
  transition: width 0.22s cubic-bezier(0.4, 0, 0.2, 1);
}
.layout.dragging .panel {
  transition: none;
}

.panel-side {
  flex: 0 0 auto;
}
.panel-center {
  flex: 1 1 auto;
  min-width: 420px;
  background: #fcfdff;
}

.panel-header {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 0 0 auto;
  height: 48px;
  padding: 0 14px;
  border-bottom: 1px solid #e7eaf0;
  background: #fafbfc;
}
.panel-title {
  flex: 0 0 auto;
  font-size: 14px;
  font-weight: 600;
  color: #111827;
  letter-spacing: 0.2px;
}
.panel-sub {
  flex: 1 1 auto;
  text-align: right;
  font-size: 12px;
  color: #9aa3b2;
}

.icon-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 26px;
  height: 26px;
  border: 1px solid transparent;
  border-radius: 6px;
  background: transparent;
  cursor: pointer;
  color: #6b7280;
  transition: all 0.15s;
}
.icon-btn:hover {
  background: #eef2f7;
  color: #111827;
}

.panel-body {
  flex: 1 1 auto;
  overflow: auto;
  padding: 18px;
}

/* ===== 左栏：中（待定）/ 下（上传） ===== */
.tbd-text {
  margin: 0;
  padding-top: 36px;
  text-align: center;
  font-size: 13px;
  color: #c0c6cf;
}

.panel-footer {
  flex: 0 0 auto;
  padding: 14px;
  border-top: 1px solid #e7eaf0;
}
.upload-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  width: 100%;
  height: 40px;
  border: 1px dashed #c3cbd6;
  border-radius: 8px;
  background: #fafbfc;
  color: #4b5563;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.15s;
}
.upload-btn:hover {
  border-color: #818cf8;
  background: #eef2ff;
  color: #4f46e5;
}

/* ===== 中栏：任务清单 ===== */
.stage {
  margin-bottom: 24px;
}
.stage:last-child {
  margin-bottom: 4px;
}
.stage-head {
  display: flex;
  align-items: center;
  gap: 8px;
  padding-bottom: 8px;
  margin-bottom: 10px;
  border-bottom: 1px solid #eef1f5;
}
.stage-name {
  flex: 1 1 auto;
  font-size: 13px;
  font-weight: 600;
  color: #111827;
}
.stage-meta {
  font-size: 12px;
  color: #9aa3b2;
}

.tasks {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.task {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 9px 11px;
  border: 1px solid #eef1f5;
  border-radius: 8px;
  background: #fafbfc;
  transition: all 0.15s;
}
.task:hover {
  border-color: #dbe2ea;
  background: #f6f9fc;
}
.badge {
  flex: 0 0 auto;
  height: 18px;
  padding: 0 7px;
  border-radius: 5px;
  font-size: 11px;
  line-height: 18px;
  white-space: nowrap;
}
.is-done .badge {
  background: #dcfce7;
  color: #15803d;
}
.is-todo .badge {
  background: #eef2f7;
  color: #64748b;
}
.is-blocked .badge {
  background: #fef3c7;
  color: #b45309;
}

.task-main {
  min-width: 0;
}
.task-title {
  font-size: 13px;
  line-height: 1.45;
  color: #1f2937;
}
.is-done .task-title {
  color: #6b7280;
}
.task-path {
  display: inline-block;
  margin-top: 4px;
  padding: 1px 6px;
  border-radius: 4px;
  background: #f1f4f9;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 11.5px;
  color: #4f46e5;
  word-break: break-all;
}
.task-note {
  margin-top: 4px;
  font-size: 12px;
  line-height: 1.5;
  color: #94a3b8;
}

/* ===== 收起后的窄条 ===== */
.rail {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 14px;
  padding-top: 14px;
  height: 100%;
  width: 100%;
  background: #f4f6f9;
}
.rail-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border: 1px solid #d6dbe3;
  border-radius: 7px;
  background: #fff;
  cursor: pointer;
  color: #4b5563;
  box-shadow: 0 1px 2px rgba(16, 24, 40, 0.06);
  transition: all 0.15s;
}
.rail-btn:hover {
  background: #eef2ff;
  border-color: #818cf8;
  color: #4f46e5;
}
.rail-label {
  writing-mode: vertical-rl;
  font-size: 12px;
  color: #9aa3b2;
  letter-spacing: 3px;
}

/* ===== 分隔条 ===== */
.divider {
  flex: 0 0 5px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: col-resize;
  background: transparent;
  transition: background 0.15s;
}
.divider:hover,
.divider:active {
  background: #c7d2fe;
}
.grip {
  width: 3px;
  height: 40px;
  border-radius: 2px;
  background: #cbd2dc;
  transition: background 0.15s;
}
.divider:hover .grip,
.divider:active .grip {
  background: #6366f1;
}

/* ===== 骨架占位（右栏对话用） ===== */
.sk-bubble {
  border-radius: 10px;
  height: 46px;
  margin-bottom: 16px;
}
.sk-ai {
  width: 72%;
  background: #eef1f5;
}
.sk-user {
  width: 60%;
  margin-left: auto;
  background: #e0e7ff;
}
</style>
