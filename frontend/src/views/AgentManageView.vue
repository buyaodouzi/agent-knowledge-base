<!-- AgentManageView.vue —— Agent 管理（静态页）：智能体配置入口，具体功能后续开发。 -->
<template>
  <div class="page">
    <div class="page-header">
      <div>
        <h2 class="page-title">Agent 管理</h2>
        <p class="page-desc">配置智能体：使用哪个模型、系统提示词、可用工具。</p>
      </div>
      <div class="header-actions">
        <el-tag type="info" effect="plain">静态页面 · 功能开发中</el-tag>
        <el-button type="primary" @click="notReady">新增 Agent</el-button>
      </div>
    </div>

    <el-table :data="rows" class="table" empty-text="暂无 Agent">
      <el-table-column prop="name" label="名称" min-width="140" />
      <el-table-column prop="description" label="简介" min-width="200" />
      <el-table-column prop="model" label="模型" width="170" />
      <el-table-column prop="temperature" label="温度" width="80" />
      <el-table-column prop="tools" label="工具" min-width="170" />
      <el-table-column label="默认" width="80">
        <template #default="{ row }">
          <el-tag v-if="row.isDefault" size="small" type="warning">默认</el-tag>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag size="small" :type="row.enabled ? 'success' : 'danger'">
            {{ row.enabled ? '启用' : '禁用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="150">
        <template #default>
          <el-button link type="primary" @click="notReady">编辑</el-button>
          <el-button link type="danger" @click="notReady">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { ElMessage } from 'element-plus'

interface AgentRow {
  id: number
  name: string
  description: string
  model: string
  temperature: number
  tools: string
  isDefault: boolean
  enabled: boolean
}

// 静态演示数据：接入后端后替换为 /api/v1/agents 的返回
const rows: AgentRow[] = [
  {
    id: 1,
    name: '通用助手',
    description: '默认问答智能体',
    model: 'deepseek-chat',
    temperature: 0.7,
    tools: 'calculator、kb_search',
    isDefault: true,
    enabled: true,
  },
  {
    id: 2,
    name: '知识库问答',
    description: '只基于知识库检索作答',
    model: 'deepseek-chat',
    temperature: 0.3,
    tools: 'kb_search',
    isDefault: false,
    enabled: true,
  },
]

function notReady() {
  ElMessage.info('功能开发中，敬请期待')
}
</script>

<style scoped>
.page-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
}
.page-title {
  margin: 0 0 4px;
}
.page-desc {
  margin: 0;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}
.header-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}
.table {
  background: #fff;
  border-radius: 8px;
}
</style>
