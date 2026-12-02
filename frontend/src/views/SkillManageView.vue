<!-- SkillManageView.vue —— Skill 管理：上传（含 .py 实现文件）/发布/卸载/删除。 -->
<template>
  <div class="page">
    <div class="page-header">
      <h2 class="page-title">Skill 管理</h2>
      <el-button type="primary" @click="openUpload">
        <el-icon><Upload /></el-icon>
        <span>上传 Skill</span>
      </el-button>
    </div>

    <el-table :data="store.skills" class="table" empty-text="暂无 Skill">
      <el-table-column prop="name" label="名称" min-width="140" />
      <el-table-column prop="version" label="版本" width="90" />
      <el-table-column prop="description" label="简介" min-width="160" show-overflow-tooltip />
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" size="small">{{ statusText(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="uploaded_at" label="上传时间" width="180" />
      <el-table-column label="操作" width="210">
        <template #default="{ row }">
          <el-button v-if="row.status === 'draft'" link type="success" @click="store.publishSkill(row.id)">发布</el-button>
          <el-button v-else-if="row.status === 'published'" link type="danger" @click="store.uninstallSkill(row.id)">卸载</el-button>
          <el-button v-else link type="success" @click="store.publishSkill(row.id)">重新发布</el-button>
          <el-button link type="danger" @click="removeSkill(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" title="上传 Skill" width="620px">
      <el-form label-width="90px">
        <el-form-item>
          <template #label>名称<span class="req">*</span></template>
          <el-input v-model="form.name" placeholder="请输入 Skill 名称" />
        </el-form-item>
        <el-form-item label="版本">
          <el-input v-model="form.version" placeholder="默认 1.0.0" />
        </el-form-item>
        <el-form-item>
          <template #label>简介<span class="req">*</span></template>
          <el-input v-model="form.description" placeholder="一句话说明这个 Skill 做什么（会作为工具描述给大模型看）" />
        </el-form-item>
        <el-form-item>
          <template #label>实现文件<span class="req">*</span></template>
          <el-upload
            :auto-upload="false"
            :limit="1"
            accept=".py,.zip"
            :on-change="onFileChange"
            :on-remove="onFileRemove"
          >
            <el-button>选择 .py / .zip 文件</el-button>
            <template #tip>
              <div class="upload-tip">
                .py：单文件，须定义 run(**params) -&gt; str<br />
                .zip：包，须含 main.py（或 entry.py）或 SKILL.md；可选 requirements.txt 自动装依赖
              </div>
            </template>
          </el-upload>
        </el-form-item>
        <el-form-item label="入口函数">
          <el-input v-model="form.entrypoint" placeholder="默认 run（预留字段，当前固定执行 run）" />
        </el-form-item>
        <el-form-item>
          <template #label>参数 Schema<span class="req">*</span></template>
          <el-input
            v-model="form.parameters"
            type="textarea"
            :rows="4"
            placeholder="JSON Schema，描述 run() 的入参"
          />
          <div class="example-actions">
            <el-button link type="primary" size="small" @click="paramExampleVisible = true">查看示例</el-button>
          </div>
        </el-form-item>
        <el-form-item>
          <template #label>冒烟测试<span class="req">*</span></template>
          <el-input
            v-model="form.smoke_test"
            type="textarea"
            :rows="3"
            placeholder="发布前用样例参数真实跑一次，通过才允许发布"
          />
          <div class="example-actions">
            <el-button link type="primary" size="small" @click="smokeExampleVisible = true">查看示例</el-button>
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="save">保存</el-button>
      </template>
    </el-dialog>

    <!-- 参数 Schema 示例弹窗 -->
    <el-dialog v-model="paramExampleVisible" title="参数 Schema 示例" width="600px">
      <div class="ex">
        <h4 class="ex-h">用途</h4>
        <p class="ex-p">
          描述 <code>run()</code> 的入参。助手平台据此生成 Agent 工具的参数签名，
          大模型才知道该传什么参数；不填则该工具没有任何参数。
        </p>
        <h4 class="ex-h">字段说明</h4>
        <ul class="ex-ul">
          <li><code>type</code>：固定为 <code>object</code></li>
          <li><code>properties</code>：每个参数一个键，值是该参数的定义</li>
          <li><code>properties.&lt;name&gt;.type</code>：参数类型（string / number / integer / boolean）</li>
          <li><code>properties.&lt;name&gt;.description</code>：参数说明，会展示给大模型</li>
        </ul>
        <h4 class="ex-h">示例</h4>
        <pre class="example-code">{{ PARAM_EXAMPLE }}</pre>
      </div>
      <template #footer>
        <el-button @click="paramExampleVisible = false">关闭</el-button>
        <el-button type="primary" @click="applyParamExample">填入示例</el-button>
      </template>
    </el-dialog>

    <!-- 冒烟测试示例弹窗 -->
    <el-dialog v-model="smokeExampleVisible" title="冒烟测试示例" width="600px">
      <div class="ex">
        <h4 class="ex-h">用途</h4>
        <p class="ex-p">
          发布前用样例参数真实执行一次：不崩溃、不超时且符合预期，才允许发布，
          避免把一个跑不起来的 Skill 发布出去。
        </p>
        <h4 class="ex-h">字段说明</h4>
        <ul class="ex-ul">
          <li><code>params</code>：样例参数，键名须与参数 Schema 的 properties 一致</li>
          <li><code>expect.type</code>：<code>contains</code>（结果包含该值）/ <code>equals</code>（结果全等）</li>
          <li><code>expect.value</code>：期望匹配的字符串</li>
        </ul>
        <h4 class="ex-h">示例</h4>
        <pre class="example-code">{{ SMOKE_EXAMPLE }}</pre>
      </div>
      <template #footer>
        <el-button @click="smokeExampleVisible = false">关闭</el-button>
        <el-button type="primary" @click="applySmokeExample">填入示例</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Upload } from '@element-plus/icons-vue'
import type { UploadFile } from 'element-plus'

import { uploadSkill, type CatalogItem } from '@/api/admin'
import { useAdminStore } from '@/stores/admin'

const store = useAdminStore()

const dialogVisible = ref(false)
const form = ref({ name: '', version: '1.0.0', description: '', parameters: '', entrypoint: 'run', smoke_test: '' })
const file = ref<File | null>(null)

// 参数 Schema / 冒烟测试的示例（可一键填入）
const PARAM_EXAMPLE = JSON.stringify(
  { type: 'object', properties: { name: { type: 'string', description: '要问候的名字' } } },
  null,
  2,
)
const SMOKE_EXAMPLE = JSON.stringify(
  { params: { name: 'World' }, expect: { type: 'contains', value: 'Hello' } },
  null,
  2,
)

// 示例弹窗状态
const paramExampleVisible = ref(false)
const smokeExampleVisible = ref(false)

function applyParamExample() {
  form.value.parameters = PARAM_EXAMPLE
  paramExampleVisible.value = false
}
function applySmokeExample() {
  form.value.smoke_test = SMOKE_EXAMPLE
  smokeExampleVisible.value = false
}

function statusText(s: string): string {
  return { draft: '草稿', published: '已发布', uninstalled: '已卸载' }[s] ?? s
}
function statusType(s: string): string {
  return { draft: 'info', published: 'success', uninstalled: 'danger' }[s] ?? 'info'
}

function onFileChange(uploadFile: UploadFile) {
  file.value = uploadFile.raw ?? null
}
function onFileRemove() {
  file.value = null
}

function openUpload() {
  form.value = { name: '', version: '1.0.0', description: '', parameters: '', entrypoint: 'run', smoke_test: '' }
  file.value = null
  dialogVisible.value = true
}

async function save() {
  if (!form.value.name.trim()) {
    ElMessage.warning('请输入名称')
    return
  }
  if (!form.value.description.trim()) {
    ElMessage.warning('请输入简介')
    return
  }
  if (!file.value) {
    ElMessage.warning('请选择 .py 实现文件')
    return
  }
  const paramsStr = form.value.parameters.trim()
  if (!paramsStr) {
    ElMessage.warning('请填写参数 Schema')
    return
  }
  try {
    JSON.parse(paramsStr)
  } catch {
    ElMessage.warning('参数 Schema 不是合法 JSON')
    return
  }
  const smokeStr = form.value.smoke_test.trim()
  if (!smokeStr) {
    ElMessage.warning('请填写冒烟测试')
    return
  }
  try {
    JSON.parse(smokeStr)
  } catch {
    ElMessage.warning('冒烟测试不是合法 JSON')
    return
  }
  await uploadSkill({
    file: file.value,
    name: form.value.name.trim(),
    version: form.value.version.trim() || '1.0.0',
    description: form.value.description.trim(),
    parameters: paramsStr,
    entrypoint: form.value.entrypoint.trim() || 'run',
    smoke_test: smokeStr,
  })
  ElMessage.success('已上传（草稿状态）')
  dialogVisible.value = false
  await store.loadAll()
}

async function removeSkill(row: CatalogItem) {
  await store.removeSkill(row.id)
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
/* 示例触发按钮（放在字段下方） */
.example-actions {
  width: 100%;
  margin-top: 4px;
  text-align: right;
}
/* 示例弹窗内容 */
.ex-h {
  margin: 14px 0 6px;
  font-size: 14px;
  color: var(--el-text-color-primary);
}
.ex-h:first-child {
  margin-top: 0;
}
.ex-p {
  margin: 0;
  font-size: 13px;
  line-height: 1.7;
  color: var(--el-text-color-regular);
}
.ex-ul {
  margin: 0;
  padding-left: 18px;
  font-size: 13px;
  line-height: 1.9;
  color: var(--el-text-color-regular);
}
.ex-ul code,
.ex-p code {
  padding: 1px 4px;
  background: var(--el-fill-color-light);
  border-radius: 3px;
  font-size: 12px;
}
.example-code {
  margin: 0;
  padding: 8px 10px;
  background: var(--el-fill-color-light);
  border-radius: 6px;
  font-size: 12px;
  line-height: 1.6;
  color: var(--el-text-color-regular);
  white-space: pre-wrap;
  word-break: break-all;
}
</style>
