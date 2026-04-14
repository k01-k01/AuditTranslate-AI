<template>
  <div class="translation-container">
    <el-card class="main-card">
      <template #header>
        <div class="card-header">
          <span>🤖 RAG增强审计翻译</span>
          <el-tag type="success">DeepSeek + BGE-M3</el-tag>
        </div>
      </template>
      
      <!-- 服务状态信息 -->
      <div v-if="statusInfo" class="status-info">
        <el-descriptions :column="2" border size="small">
          <el-descriptions-item label="服务状态">
            <el-tag :type="statusInfo.status === 'healthy' ? 'success' : 'danger'">
              {{ statusInfo.status === 'healthy' ? '正常' : '异常' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="文档数量">
            {{ statusInfo.vectorstore_docs || 0 }}
          </el-descriptions-item>
          <el-descriptions-item label="RAG服务">
            <el-tag :type="statusInfo.rag_service_ready ? 'success' : 'warning'">
              {{ statusInfo.rag_service_ready ? '已就绪' : '未就绪' }}
            </el-tag>
          </el-descriptions-item>
        </el-descriptions>
      </div>
      
      <el-divider />
      
      <!-- 翻译功能区 -->
      <div class="mode-tabs">
        <el-radio-group v-model="currentMode">
          <el-radio-button label="translate">📝 翻译模式</el-radio-button>
          <el-radio-button label="query">🔍 RAG查询模式</el-radio-button>
          <el-radio-button label="history">📋 翻译历史</el-radio-button>
        </el-radio-group>
      </div>
      
      <!-- 翻译模式 -->
      <div v-if="currentMode === 'translate'" class="translate-section">
        <el-form :model="translateForm" label-width="120px">
          <el-form-item label="翻译方向">
            <el-radio-group v-model="translateForm.direction">
              <el-radio label="zh2en">🇨🇳 中文 → 🇬🇧 英文</el-radio>
              <el-radio label="en2zh">🇬🇧 英文 → 🇨🇳 中文</el-radio>
            </el-radio-group>
          </el-form-item>
          
          <el-form-item label="原文">
            <el-input
              v-model="translateForm.text"
              type="textarea"
              :rows="6"
              placeholder="请输入要翻译的审计文本..."
              @keyup.ctrl.enter="handleTranslate"
            />
          </el-form-item>
          
          <el-form-item>
            <el-button 
              type="primary" 
              :loading="loading" 
              @click="handleTranslate"
              size="large"
            >
              {{ loading ? '翻译中...' : '🚀 开始翻译' }}
            </el-button>
            <el-button @click="handleClear">清空</el-button>
          </el-form-item>
        </el-form>
        
        <el-divider v-if="result.translated" />
        
        <div v-if="result.translated" class="result-section">
          <h3>📖 翻译结果</h3>
          <el-input
            v-model="result.translated"
            type="textarea"
            :rows="6"
            readonly
          />
          <div class="result-actions">
            <el-button type="success" @click="copyResult">📋 复制结果</el-button>
          </div>
          
          <!-- 参考文档 -->
          <div v-if="result.documents && result.documents.length > 0" class="reference-docs">
            <h4>📚 参考文档</h4>
            <el-collapse>
              <el-collapse-item 
                v-for="(doc, index) in result.documents" 
                :key="index"
                :title="`文档 ${index + 1}: ${doc.source || '未知来源'}`"
              >
                <div class="doc-content">{{ doc.content }}</div>
              </el-collapse-item>
            </el-collapse>
          </div>
        </div>
      </div>
      
      <!-- RAG查询模式 -->
      <div v-if="currentMode === 'query'" class="query-section">
        <el-form :model="queryForm" label-width="120px">
          <el-form-item label="查询内容">
            <el-input
              v-model="queryForm.text"
              type="textarea"
              :rows="4"
              placeholder="请输入查询内容..."
              @keyup.ctrl.enter="handleQuery"
            />
          </el-form-item>
          
          <el-form-item label="返回数量">
            <el-slider v-model="queryForm.topK" :min="1" :max="10" show-stops />
          </el-form-item>
          
          <el-form-item>
            <el-button 
              type="primary" 
              :loading="loading" 
              @click="handleQuery"
              size="large"
            >
              {{ loading ? '查询中...' : '🔍 开始查询' }}
            </el-button>
            <el-button @click="handleClear">清空</el-button>
          </el-form-item>
        </el-form>
        
        <el-divider v-if="result.answer" />
        
        <div v-if="result.answer" class="result-section">
          <h3>💡 回答结果</h3>
          <el-input
            v-model="result.answer"
            type="textarea"
            :rows="6"
            readonly
          />
          <div class="result-actions">
            <el-button type="success" @click="copyResult">📋 复制结果</el-button>
          </div>
          
          <!-- 意图识别结果 -->
          <div v-if="result.intent" class="intent-info">
            <h4>🎯 意图识别</h4>
            <el-descriptions :column="1" border size="small">
              <el-descriptions-item label="查询类型">
                {{ result.intent.intent || '未知' }}
              </el-descriptions-item>
              <el-descriptions-item label="置信度">
                {{ result.intent.confidence || 0 }}
              </el-descriptions-item>
            </el-descriptions>
          </div>
          
          <!-- 检索文档 -->
          <div v-if="result.documents && result.documents.length > 0" class="reference-docs">
            <h4>📚 检索到的文档 ({{ result.documentCount }} 条)</h4>
            <el-collapse>
              <el-collapse-item 
                v-for="(doc, index) in result.documents" 
                :key="index"
                :title="`文档 ${index + 1}: ${doc.source || '未知来源'}`"
              >
                <div class="doc-content">{{ doc.content }}</div>
              </el-collapse-item>
            </el-collapse>
          </div>
          
          <!-- 处理时间 -->
          <div class="processing-time">
            处理时间: {{ result.processingTime }}s
          </div>
        </div>
      </div>
      
      <!-- 翻译历史 -->
      <div v-if="currentMode === 'history'" class="history-section">
        <div class="history-header">
          <span>翻译历史记录</span>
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
          <el-table-column prop="translationType" label="方向" width="120">
            <template #default="{ row }">
              <el-tag :type="row.translationType === 'zh2en' ? 'primary' : 'success'">
                {{ row.translationType === 'zh2en' ? '🇨🇳→🇬🇧' : '🇬🇧→🇨🇳' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="sourceText" label="原文" show-overflow-tooltip />
          <el-table-column prop="translatedText" label="译文" show-overflow-tooltip />
          <el-table-column label="操作" width="120" fixed="right">
            <template #default="{ row }">
              <el-button type="primary" link size="small" @click="viewHistoryDetail(row)">
                查看
              </el-button>
              <el-button type="danger" link size="small" @click="deleteHistory(row.id)">
                删除
              </el-button>
            </template>
          </el-table-column>
        </el-table>
        
        <el-empty v-if="!loadingHistory && historyList.length === 0" description="暂无翻译记录" />
      </div>
      
      <el-empty v-if="!loading && !translateForm.text && !queryForm.text && currentMode === 'translate'" description="请输入要翻译或查询的文本" />
    </el-card>
    
    <!-- 翻译历史详情弹窗 -->
    <el-dialog v-model="detailDialogVisible" title="翻译详情" width="800px">
      <el-descriptions :column="1" border>
        <el-descriptions-item label="翻译方向">
          {{ currentHistory?.translationType === 'zh2en' ? '🇨🇳 中文 → 🇬🇧 英文' : '🇬🇧 英文 → 🇨🇳 中文' }}
        </el-descriptions-item>
        <el-descriptions-item label="翻译时间">
          {{ formatDate(currentHistory?.createdAt) }}
        </el-descriptions-item>
        <el-descriptions-item label="原文">
          <div class="text-content">{{ currentHistory?.sourceText }}</div>
        </el-descriptions-item>
        <el-descriptions-item label="译文">
          <div class="text-content">{{ currentHistory?.translatedText }}</div>
        </el-descriptions-item>
      </el-descriptions>
      <template #footer>
        <el-button @click="detailDialogVisible = false">关闭</el-button>
        <el-button type="success" @click="copyHistoryText">📋 复制译文</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { translate, ragQuery, healthCheck, getTranslationHistory, deleteTranslationHistory, clearTranslationHistory } from '../api'
import type { TranslationHistoryItem } from '../api'

const loading = ref(false)
const loadingHistory = ref(false)
const clearing = ref(false)
const currentMode = ref('translate')
const statusInfo = ref<any>(null)
const historyList = ref<TranslationHistoryItem[]>([])
const detailDialogVisible = ref(false)
const currentHistory = ref<TranslationHistoryItem | null>(null)

const translateForm = reactive({
  text: '',
  direction: 'zh2en'
})

const queryForm = reactive({
  text: '',
  topK: 5
})

const result = reactive({
  translated: '',
  answer: '',
  documents: [] as any[],
  intent: null as any,
  documentCount: 0,
  processingTime: 0
})

// 检查服务状态
const checkStatus = async () => {
  try {
    const res = await healthCheck()
    if (res.success && res.data) {
      statusInfo.value = res.data
    }
  } catch (error: any) {
    ElMessage.error('服务连接失败，请确保后端服务已启动')
    statusInfo.value = { status: 'unhealthy', rag_service_ready: false }
  }
}

// 加载翻译历史
const loadHistory = async () => {
  loadingHistory.value = true
  try {
    const res = await getTranslationHistory()
    if (res.success && res.data) {
      historyList.value = res.data
    }
  } catch (error: any) {
    ElMessage.error('加载翻译历史失败')
  } finally {
    loadingHistory.value = false
  }
}

// 查看历史详情
const viewHistoryDetail = (item: TranslationHistoryItem) => {
  currentHistory.value = item
  detailDialogVisible.value = true
}

// 复制历史译文
const copyHistoryText = async () => {
  if (!currentHistory.value?.translatedText) return
  try {
    await navigator.clipboard.writeText(currentHistory.value.translatedText)
    ElMessage.success('已复制到剪贴板')
  } catch {
    ElMessage.error('复制失败')
  }
}

// 删除单条历史
const deleteHistory = async (id: number) => {
  try {
    await ElMessageBox.confirm('确定要删除这条翻译记录吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    const res = await deleteTranslationHistory(id)
    if (res.success) {
      ElMessage.success('删除成功')
      loadHistory()
    } else {
      ElMessage.error(res.error || '删除失败')
    }
  } catch {}
}

// 清空全部历史
const handleClearHistory = async () => {
  try {
    await ElMessageBox.confirm('确定要清空所有翻译记录吗？此操作不可恢复！', '警告', {
      confirmButtonText: '确定清空',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    clearing.value = true
    const res = await clearTranslationHistory()
    if (res.success) {
      ElMessage.success('已清空全部翻译记录')
      loadHistory()
    } else {
      ElMessage.error(res.error || '清空失败')
    }
  } catch {} finally {
    clearing.value = false
  }
}

// 格式化日期
const formatDate = (dateStr: string | undefined | null) => {
  if (!dateStr) return '-'
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}

// 处理翻译
const handleTranslate = async () => {
  if (!translateForm.text.trim()) {
    ElMessage.warning('请输入要翻译的文本')
    return
  }
  
  loading.value = true
  result.translated = ''
  result.documents = []
  
  try {
    const sourceLang = translateForm.direction === 'zh2en' ? '中文' : '英文'
    const targetLang = translateForm.direction === 'zh2en' ? '英文' : '中文'
    
    const res = await translate({ text: translateForm.text, source_lang: sourceLang, target_lang: targetLang })
    
    if (res.success && res.data) {
      result.translated = res.data.translated_text
      result.documents = res.data.documents || []
      ElMessage.success('翻译完成')
      // 刷新历史记录
      loadHistory()
    } else {
      ElMessage.error(res.error || '翻译失败')
    }
  } catch (error: any) {
    ElMessage.error(error.message || '翻译服务异常')
  } finally {
    loading.value = false
  }
}

// 处理RAG查询
const handleQuery = async () => {
  if (!queryForm.text.trim()) {
    ElMessage.warning('请输入查询内容')
    return
  }
  
  loading.value = true
  result.answer = ''
  result.documents = []
  result.intent = null
  
  try {
    const res = await ragQuery({ query: queryForm.text, top_k: queryForm.topK })
    
    if (res.success && res.data) {
      result.answer = res.data.answer
      result.documents = res.data.documents || []
      result.intent = res.data.intent
      result.documentCount = res.data.document_count
      result.processingTime = res.data.processing_time
      ElMessage.success('查询完成')
    } else {
      ElMessage.error(res.error || '查询失败')
    }
  } catch (error: any) {
    ElMessage.error(error.message || '查询服务异常')
  } finally {
    loading.value = false
  }
}

// 清空表单和结果
const handleClear = () => {
  if (currentMode.value === 'translate') {
    translateForm.text = ''
  } else {
    queryForm.text = ''
  }
  result.translated = ''
  result.answer = ''
  result.documents = []
  result.intent = null
  result.documentCount = 0
  result.processingTime = 0
}

// 复制结果
const copyResult = async () => {
  const textToCopy = currentMode.value === 'translate' ? result.translated : result.answer
  if (!textToCopy) return
  
  try {
    await navigator.clipboard.writeText(textToCopy)
    ElMessage.success('已复制到剪贴板')
  } catch {
    ElMessage.error('复制失败')
  }
}

// 监听模式切换
watch(currentMode, (newMode) => {
  if (newMode === 'history') {
    loadHistory()
  }
})

// 页面加载时检查状态
onMounted(() => {
  checkStatus()
})
</script>

<style scoped>
.translation-container {
  max-width: 1200px;
  margin: 0 auto;
}

.main-card {
  border-radius: 12px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 18px;
  font-weight: bold;
}

.status-info {
  margin: 16px 0;
}

.mode-tabs {
  margin-bottom: 20px;
}

.translate-section,
.query-section {
  margin-top: 20px;
}

.result-section {
  margin-top: 20px;
}

.result-section h3 {
  margin-bottom: 12px;
  color: #409eff;
}

.result-section h4 {
  margin: 16px 0 12px 0;
  color: #67c23a;
}

.result-actions {
  margin-top: 12px;
  text-align: right;
}

.reference-docs {
  margin-top: 20px;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
}

.doc-content {
  white-space: pre-wrap;
  word-break: break-word;
  font-size: 13px;
  line-height: 1.6;
  color: #606266;
}

.intent-info {
  margin-top: 20px;
  padding: 12px;
  background: #f0f9ff;
  border-radius: 8px;
}

.intent-info h4 {
  margin-bottom: 12px;
  color: #409eff;
}

.processing-time {
  margin-top: 16px;
  text-align: right;
  color: #909399;
  font-size: 13px;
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

.text-content {
  white-space: pre-wrap;
  word-break: break-word;
  max-height: 300px;
  overflow-y: auto;
  padding: 8px;
  background: #f5f7fa;
  border-radius: 4px;
}
</style>
