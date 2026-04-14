<template>
  <div class="agent-report-container">
    <div class="header">
      <h1>🤖 智能审计报告生成</h1>
      <p class="subtitle">基于知识库的智能报告生成助手</p>
    </div>

    <!-- 模式切换 -->
    <div class="mode-tabs">
      <el-radio-group v-model="currentMode">
        <el-radio-button label="generate">📝 生成报告</el-radio-button>
        <el-radio-button label="history">📋 报告历史</el-radio-button>
      </el-radio-group>
    </div>

    <!-- 生成报告模式 -->
    <div v-if="currentMode === 'generate'" class="generate-section">
      <!-- 输入区域 -->
      <div class="input-section">
        <div class="input-wrapper">
          <textarea
            v-model="query"
            placeholder="请输入问题，例如：生成商誉减值测试的审计翻译实操报告"
            @keydown.enter.ctrl="handleSubmit"
            rows="3"
          ></textarea>
          <button @click="handleSubmit" :disabled="loading">
            {{ loading ? '生成中...' : '生成报告' }}
          </button>
        </div>
      </div>

      <!-- 中间步骤展示 -->
      <div v-if="intermediateSteps.length > 0" class="steps-section">
        <h3>📋 执行步骤</h3>
        <div class="steps-list">
          <div v-for="(step, index) in intermediateSteps" :key="index" class="step-item">
            <div class="step-header">
              <span class="step-number">{{ index + 1 }}</span>
              <span class="step-action">{{ formatAction(step.action) }}</span>
            </div>
            <div class="step-observation" v-if="step.observation">
              {{ step.observation }}
            </div>
          </div>
        </div>
      </div>

      <!-- 结果展示 -->
      <div v-if="result || error" class="result-section">
        <div v-if="error" class="error-message">
          <span class="error-icon">❌</span>
          {{ error }}
        </div>

        <div v-if="result" class="result-content">
          <div class="result-header">
            <h3>📄 生成结果</h3>
            <div class="result-actions">
              <el-button type="success" @click="copyResult">📋 复制报告</el-button>
              <el-button type="primary" @click="downloadResult">📥 下载报告</el-button>
            </div>
          </div>
          <div class="result-text" v-html="formatMarkdown(result)"></div>
        </div>

        <div v-if="processingTime" class="meta-info">
          <span>⏱️ 处理时间: {{ processingTime }}秒</span>
        </div>
      </div>

      <!-- 可用工具展示 -->
      <div class="tools-section">
        <h3>🔧 可用工具</h3>
        <div class="tools-list">
          <div class="tool-item">
            <span class="tool-name">rag_search</span>
            <span class="tool-desc">RAG文档检索 - 执行完整RAG流程获取知识库文档</span>
          </div>
        </div>
      </div>
    </div>

    <!-- 报告历史模式 -->
    <div v-if="currentMode === 'history'" class="history-section">
      <div class="history-header">
        <span>报告历史记录</span>
        <el-button type="danger" size="small" @click="handleClearHistory" :loading="clearing">
          🗑️ 清空全部
        </el-button>
      </div>
      
      <el-table :data="historyList" style="width: 100%" v-loading="loadingHistory" stripe>
        <el-table-column prop="createdAt" label="时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.createdAt) }}
          </template>
        </el-table-column>
        <el-table-column prop="query" label="查询内容" show-overflow-tooltip />
        <el-table-column prop="processingTime" label="耗时(秒)" width="100">
          <template #default="{ row }">
            {{ row.processingTime ? row.processingTime.toFixed(2) : '-' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="viewHistoryDetail(row)">
              查看
            </el-button>
            <el-button type="success" link size="small" @click="downloadReport(row)">
              下载
            </el-button>
            <el-button type="danger" link size="small" @click="deleteHistory(row.id)">
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      
      <el-empty v-if="!loadingHistory && historyList.length === 0" description="暂无报告记录" />
    </div>

    <!-- 报告详情弹窗 -->
    <el-dialog v-model="detailDialogVisible" title="报告详情" width="900px">
      <div class="detail-content">
        <el-descriptions :column="1" border size="small">
          <el-descriptions-item label="查询内容">
            {{ currentReport?.query }}
          </el-descriptions-item>
          <el-descriptions-item label="生成时间">
            {{ formatDate(currentReport?.createdAt) }}
          </el-descriptions-item>
          <el-descriptions-item label="处理时间">
            {{ currentReport?.processingTime ? currentReport.processingTime.toFixed(2) + '秒' : '-' }}
          </el-descriptions-item>
        </el-descriptions>
        
        <div class="report-content" v-html="formatMarkdown(currentReport?.reportContent || '')"></div>
      </div>
      <template #footer>
        <el-button @click="detailDialogVisible = false">关闭</el-button>
        <el-button type="success" @click="copyReportText">📋 复制报告</el-button>
        <el-button type="primary" @click="downloadCurrentReport">📥 下载报告</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import { generateReport, getAgentTools, getReportHistory, getReportById, deleteReportHistory, clearReportHistory } from '../api';
import type { AgentResponse, ToolInfo, ReportHistoryItem } from '../api';

const currentMode = ref('generate');
const query = ref('');
const loading = ref(false);
const result = ref('');
const error = ref('');
const processingTime = ref<number | null>(null);
const intermediateSteps = ref<Array<{ action: string; observation: string }>>([]);
const tools = ref<ToolInfo[]>([]);

// 历史记录相关
const historyList = ref<ReportHistoryItem[]>([]);
const loadingHistory = ref(false);
const clearing = ref(false);
const detailDialogVisible = ref(false);
const currentReport = ref<ReportHistoryItem | null>(null);

// 加载可用工具
async function loadTools() {
  const response = await getAgentTools();
  if (response.success && response.data) {
    tools.value = response.data.tools;
  }
}

// 加载报告历史
async function loadHistory() {
  loadingHistory.value = true;
  try {
    const res = await getReportHistory();
    if (res.success && res.data) {
      historyList.value = res.data;
    }
  } catch (e) {
    ElMessage.error('加载报告历史失败');
  } finally {
    loadingHistory.value = false;
  }
}

// 格式化日期
function formatDate(dateStr: string | undefined) {
  if (!dateStr) return '-';
  const date = new Date(dateStr);
  return date.toLocaleString('zh-CN');
}

// 提交查询
async function handleSubmit() {
  if (!query.value.trim() || loading.value) return;

  loading.value = true;
  error.value = '';
  result.value = '';
  processingTime.value = null;
  intermediateSteps.value = [];

  try {
    const response = await generateReport({ query: query.value });

    if (response.success && response.data) {
      const data = response.data as AgentResponse & { historyId?: number };
      result.value = data.output;
      processingTime.value = data.processing_time;
      intermediateSteps.value = data.intermediate_steps || [];
      ElMessage.success('报告生成成功');
      // 刷新历史记录
      loadHistory();
    } else {
      error.value = response.error || '生成失败';
    }
  } catch (e) {
    error.value = e instanceof Error ? e.message : '未知错误';
  } finally {
    loading.value = false;
  }
}

// 查看历史详情
async function viewHistoryDetail(item: ReportHistoryItem) {
  // 如果只有摘要数据，重新获取完整内容
  if (!item.reportContent) {
    const res = await getReportById(item.id);
    if (res.success && res.data) {
      currentReport.value = res.data;
    }
  } else {
    currentReport.value = item;
  }
  detailDialogVisible.value = true;
}

// 下载报告
function downloadReport(item: ReportHistoryItem) {
  const content = item.reportContent || '';
  downloadFile(content, `审计报告_${formatDate(item.createdAt).replace(/[/:]/g, '-')}.md`);
}

// 下载当前弹窗中的报告
function downloadCurrentReport() {
  if (!currentReport.value?.reportContent) return;
  downloadFile(currentReport.value.reportContent, `审计报告_${formatDate(currentReport.value.createdAt).replace(/[/:]/g, '-')}.md`);
}

// 下载结果（当前生成的）
function downloadResult() {
  if (!result.value) return;
  const timestamp = new Date().toLocaleString('zh-CN').replace(/[/:]/g, '-');
  downloadFile(result.value, `审计报告_${timestamp}.md`);
}

// 通用下载文件方法
function downloadFile(content: string, filename: string) {
  const blob = new Blob([content], { type: 'text/markdown;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
  ElMessage.success('报告已下载');
}

// 复制报告文本
function copyReportText() {
  if (!currentReport.value?.reportContent) return;
  navigator.clipboard.writeText(currentReport.value.reportContent);
  ElMessage.success('已复制到剪贴板');
}

// 删除单条历史
async function deleteHistory(id: number) {
  try {
    await ElMessageBox.confirm('确定要删除这条报告记录吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    });
    
    const res = await deleteReportHistory(id);
    if (res.success) {
      ElMessage.success('删除成功');
      loadHistory();
    } else {
      ElMessage.error(res.error || '删除失败');
    }
  } catch {}
}

// 清空全部历史
async function handleClearHistory() {
  try {
    await ElMessageBox.confirm('确定要清空所有报告记录吗？此操作不可恢复！', '警告', {
      confirmButtonText: '确定清空',
      cancelButtonText: '取消',
      type: 'warning'
    });
    
    clearing.value = true;
    const res = await clearReportHistory();
    if (res.success) {
      ElMessage.success('已清空全部报告记录');
      loadHistory();
    } else {
      ElMessage.error(res.error || '清空失败');
    }
  } catch {} finally {
    clearing.value = false;
  }
}

// 复制结果
function copyResult() {
  if (!result.value) return;
  navigator.clipboard.writeText(result.value);
  ElMessage.success('已复制到剪贴板');
}

// 格式化操作描述
function formatAction(action: string): string {
  if (!action) return '处理中...';
  const match = action.match(/Action:?\s*(.+?)(?:\n|$)/i);
  return match ? match[1].trim() : action.substring(0, 50);
}

// 简单的 Markdown 格式化
function formatMarkdown(text: string): string {
  if (!text) return '';
  
  return text
    .replace(/^### (.+)$/gm, '<h4>$1</h4>')
    .replace(/^## (.+)$/gm, '<h3>$1</h3>')
    .replace(/^# (.+)$/gm, '<h2>$1</h2>')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/^- (.+)$/gm, '<li>$1</li>')
    .replace(/\n\n/g, '</p><p>')
    .replace(/^(?!<[h|p|l])/gm, '<p>')
    .replace(/$(?!<)/gm, '</p>');
}

// 监听模式切换
watch(currentMode, (newMode) => {
  if (newMode === 'history') {
    loadHistory();
  }
});

// 初始化
loadTools();
</script>

<style scoped>
.agent-report-container {
  max-width: 1000px;
  margin: 0 auto;
  padding: 2rem;
}

.header {
  text-align: center;
  margin-bottom: 2rem;
}

.header h1 {
  font-size: 2rem;
  color: #333;
  margin-bottom: 0.5rem;
}

.subtitle {
  color: #666;
  font-size: 1rem;
}

.mode-tabs {
  margin-bottom: 2rem;
  text-align: center;
}

.generate-section {
  /* 生成模式样式 */
}

.input-section {
  margin-bottom: 2rem;
}

.input-wrapper {
  display: flex;
  gap: 1rem;
}

.input-wrapper textarea {
  flex: 1;
  padding: 1rem;
  border: 1px solid #ddd;
  border-radius: 8px;
  font-size: 1rem;
  resize: vertical;
  font-family: inherit;
}

.input-wrapper button {
  padding: 0 2rem;
  background: #4a90d9;
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 1rem;
  cursor: pointer;
  transition: background 0.2s;
}

.input-wrapper button:hover:not(:disabled) {
  background: #3a7fc9;
}

.input-wrapper button:disabled {
  background: #ccc;
  cursor: not-allowed;
}

.steps-section {
  margin-bottom: 2rem;
  padding: 1rem;
  background: #f5f5f5;
  border-radius: 8px;
}

.steps-section h3 {
  margin-bottom: 1rem;
  color: #333;
}

.step-item {
  padding: 0.75rem;
  margin-bottom: 0.5rem;
  background: white;
  border-radius: 4px;
  border-left: 3px solid #4a90d9;
}

.step-header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.step-number {
  width: 24px;
  height: 24px;
  background: #4a90d9;
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.8rem;
}

.step-action {
  font-weight: 600;
  color: #333;
}

.step-observation {
  margin-top: 0.5rem;
  padding: 0.5rem;
  background: #fafafa;
  border-radius: 4px;
  font-size: 0.9rem;
  color: #666;
  white-space: pre-wrap;
}

.result-section {
  margin-bottom: 2rem;
}

.error-message {
  padding: 1rem;
  background: #ffe6e6;
  border: 1px solid #ffcccc;
  border-radius: 8px;
  color: #d63031;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.result-content {
  padding: 1.5rem;
  background: white;
  border: 1px solid #ddd;
  border-radius: 8px;
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
}

.result-header h3 {
  margin: 0;
  color: #333;
}

.result-actions {
  display: flex;
  gap: 0.5rem;
}

.result-text {
  line-height: 1.8;
  color: #444;
}

.result-text :deep(h2),
.result-text :deep(h3),
.result-text :deep(h4) {
  margin-top: 1.5rem;
  margin-bottom: 0.75rem;
  color: #333;
}

.result-text :deep(li) {
  margin-left: 1.5rem;
  margin-bottom: 0.25rem;
}

.meta-info {
  margin-top: 1rem;
  padding: 0.75rem;
  background: #f5f5f5;
  border-radius: 4px;
  color: #666;
  font-size: 0.9rem;
}

.tools-section {
  padding: 1rem;
  background: #f9f9f9;
  border-radius: 8px;
}

.tools-section h3 {
  margin-bottom: 1rem;
  color: #333;
}

.tool-item {
  padding: 0.75rem;
  background: white;
  border-radius: 4px;
  display: flex;
  gap: 1rem;
  align-items: flex-start;
}

.tool-name {
  background: #4a90d9;
  color: white;
  padding: 0.25rem 0.5rem;
  border-radius: 4px;
  font-size: 0.85rem;
  font-family: monospace;
}

.tool-desc {
  color: #666;
  font-size: 0.9rem;
}

/* 历史记录样式 */
.history-section {
  margin-top: 20px;
}

.history-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  font-size: 16px;
  font-weight: bold;
}

.detail-content {
  max-height: 60vh;
  overflow-y: auto;
}

.report-content {
  margin-top: 16px;
  padding: 16px;
  background: #f9f9f9;
  border-radius: 8px;
  line-height: 1.8;
  max-height: 400px;
  overflow-y: auto;
}

.report-content :deep(h2),
.report-content :deep(h3),
.report-content :deep(h4) {
  margin-top: 1.5rem;
  margin-bottom: 0.75rem;
  color: #333;
}

.report-content :deep(li) {
  margin-left: 1.5rem;
  margin-bottom: 0.25rem;
}
</style>
