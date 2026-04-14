<template>
  <div class="knowledge-base">
    <div class="header">
      <h1>📚 知识库管理</h1>
      <p class="subtitle">上传和管理RAG知识库文档</p>
    </div>

    <!-- 上传区域 -->
    <div class="upload-section">
      <div 
        class="upload-area"
        :class="{ 'drag-over': isDragOver }"
        @dragover.prevent="isDragOver = true"
        @dragleave.prevent="isDragOver = false"
        @drop.prevent="handleDrop"
      >
        <div class="upload-content">
          <div class="upload-icon">📄</div>
          <p class="upload-text">拖拽文件到此处，或</p>
          <label class="upload-button">
            <input 
              type="file" 
              accept=".docx,.txt" 
              multiple 
              @change="handleFileSelect" 
              hidden
            />
            选择文件
          </label>
          <p class="upload-hint">支持 .docx 和 .txt 格式，单文件不超过 10MB</p>
        </div>
      </div>

      <!-- 待上传文件列表 -->
      <div v-if="pendingFiles.length > 0" class="pending-files">
        <h3>待上传文件 ({{ pendingFiles.length }})</h3>
        <div class="file-list">
          <div v-for="(file, index) in pendingFiles" :key="index" class="file-item">
            <span class="file-icon">📄</span>
            <span class="file-name">{{ file.name }}</span>
            <span class="file-size">{{ formatFileSize(file.size) }}</span>
            <button class="remove-btn" @click="removePendingFile(index)">×</button>
          </div>
        </div>
        <button class="upload-btn" @click="uploadFiles" :disabled="uploading">
          {{ uploading ? '上传中...' : `上传 ${pendingFiles.length} 个文件` }}
        </button>
      </div>
    </div>

    <!-- 上传结果 -->
    <div v-if="uploadResults.length > 0" class="upload-results">
      <h3>上传结果</h3>
      <div class="result-list">
        <div 
          v-for="(result, index) in uploadResults" 
          :key="index" 
          class="result-item"
          :class="{ success: result.success, error: !result.success }"
        >
          <span class="result-icon">{{ result.success ? '✅' : '❌' }}</span>
          <span class="result-name">{{ result.filename }}</span>
          <span v-if="result.success" class="result-info">
            {{ result.chunks }} 个文本块
          </span>
          <span v-else class="result-error">{{ result.error }}</span>
        </div>
      </div>
      <button class="clear-results-btn" @click="clearResults">清除结果</button>
    </div>

    <!-- 文档列表 -->
    <div class="documents-section">
      <div class="section-header">
        <h2>已索引文档 ({{ documents.length }})</h2>
        <button class="refresh-btn" @click="loadDocuments" :disabled="loading">
          🔄 刷新
        </button>
      </div>

      <div v-if="loading" class="loading">
        <div class="spinner"></div>
        <span>加载中...</span>
      </div>

      <div v-else-if="documents.length === 0" class="empty-state">
        <div class="empty-icon">📭</div>
        <p>暂无已索引的文档</p>
        <p class="empty-hint">上传文档后将显示在这里</p>
      </div>

      <div v-else class="document-list">
        <table class="document-table">
          <thead>
            <tr>
              <th>文件名</th>
              <th>类型</th>
              <th>文本块数</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="doc in documents" :key="doc.source">
              <td class="doc-name">
                <span class="doc-icon">📄</span>
                {{ doc.source }}
              </td>
              <td class="doc-type">
                <span class="type-badge">{{ doc.file_type.toUpperCase() }}</span>
              </td>
              <td class="doc-chunks">{{ doc.chunk_count }}</td>
              <td class="doc-actions">
                <button 
                  class="delete-btn" 
                  @click="confirmDelete(doc.source)"
                  :disabled="deleting === doc.source"
                >
                  {{ deleting === doc.source ? '删除中...' : '🗑️ 删除' }}
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- 删除确认对话框 -->
    <div v-if="showDeleteConfirm" class="modal-overlay" @click="showDeleteConfirm = false">
      <div class="modal" @click.stop>
        <h3>确认删除</h3>
        <p>确定要删除文档「{{ deleteTarget }}」吗？</p>
        <p class="warning">此操作不可恢复</p>
        <div class="modal-actions">
          <button class="cancel-btn" @click="showDeleteConfirm = false">取消</button>
          <button class="confirm-btn" @click="handleDelete">确认删除</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue';
import { uploadDocuments, getDocuments, deleteDocument } from "@/api";

interface DocumentInfo {
  source: string;
  file_type: string;
  chunk_count: number;
}

const isDragOver = ref(false);
const pendingFiles = ref<File[]>([]);
const uploading = ref(false);
const uploadResults = ref<Array<{
  filename: string;
  success: boolean;
  chunks?: number;
  error?: string;
}>>([]);

const loading = ref(false);
const documents = ref<DocumentInfo[]>([]);
const deleting = ref<string | null>(null);
const showDeleteConfirm = ref(false);
const deleteTarget = ref('');

const formatFileSize = (bytes: number): string => {
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
};

const handleFileSelect = (event: Event) => {
  const input = event.target as HTMLInputElement;
  if (input.files) {
    addFiles(Array.from(input.files));
  }
  input.value = '';
};

const handleDrop = (event: DragEvent) => {
  isDragOver.value = false;
  if (event.dataTransfer?.files) {
    addFiles(Array.from(event.dataTransfer.files));
  }
};

const addFiles = (files: File[]) => {
  const validFiles = files.filter(file => {
    const ext = file.name.toLowerCase().split('.').pop();
    return ext === 'docx' || ext === 'txt';
  });
  
  const invalidCount = files.length - validFiles.length;
  if (invalidCount > 0) {
    alert(`已跳过 ${invalidCount} 个不支持的文件（仅支持 .docx 和 .txt）`);
  }
  
  pendingFiles.value = [...pendingFiles.value, ...validFiles];
};

const removePendingFile = (index: number) => {
  pendingFiles.value.splice(index, 1);
};

const uploadFiles = async () => {
  if (pendingFiles.value.length === 0) return;
  
  uploading.value = true;
  uploadResults.value = [];
  
  try {
    const result = await uploadDocuments(pendingFiles.value);
    
    if (result.success && result.data) {
      uploadResults.value = result.data.files;
      pendingFiles.value = [];
      
      // 刷新文档列表
      await loadDocuments();
    } else {
      uploadResults.value = [{
        filename: '上传失败',
        success: false,
        error: result.error || '未知错误'
      }];
    }
  } catch (error) {
    uploadResults.value = [{
      filename: '上传失败',
      success: false,
      error: error instanceof Error ? error.message : '网络错误'
    }];
  } finally {
    uploading.value = false;
  }
};

const clearResults = () => {
  uploadResults.value = [];
};

const loadDocuments = async () => {
  loading.value = true;
  
  try {
    const result = await getDocuments();
    
    if (result.success && result.data) {
      documents.value = result.data.documents;
    } else {
      console.error('获取文档列表失败:', result.error);
    }
  } catch (error) {
    console.error('获取文档列表失败:', error);
  } finally {
    loading.value = false;
  }
};

const confirmDelete = (source: string) => {
  deleteTarget.value = source;
  showDeleteConfirm.value = true;
};

const handleDelete = async () => {
  if (!deleteTarget.value) return;
  
  deleting.value = deleteTarget.value;
  showDeleteConfirm.value = false;
  
  try {
    const result = await deleteDocument(deleteTarget.value);
    
    if (result.success) {
      await loadDocuments();
    } else {
      alert('删除失败: ' + (result.error || '未知错误'));
    }
  } catch (error) {
    alert('删除失败: ' + (error instanceof Error ? error.message : '网络错误'));
  } finally {
    deleting.value = null;
    deleteTarget.value = '';
  }
};

onMounted(() => {
  loadDocuments();
});
</script>

<style scoped>
.knowledge-base {
  padding: 24px;
  max-width: 1200px;
  margin: 0 auto;
}

.header {
  margin-bottom: 32px;
}

.header h1 {
  font-size: 28px;
  color: #1a1a2e;
  margin: 0 0 8px 0;
}

.subtitle {
  color: #666;
  margin: 0;
}

/* 上传区域 */
.upload-section {
  margin-bottom: 32px;
}

.upload-area {
  border: 2px dashed #ddd;
  border-radius: 12px;
  padding: 48px;
  text-align: center;
  background: #fafafa;
  transition: all 0.3s;
}

.upload-area.drag-over {
  border-color: #4f46e5;
  background: #f5f3ff;
}

.upload-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
}

.upload-icon {
  font-size: 48px;
}

.upload-text {
  color: #666;
  margin: 0;
}

.upload-button {
  padding: 10px 24px;
  background: #4f46e5;
  color: white;
  border-radius: 8px;
  cursor: pointer;
  font-weight: 500;
  transition: background 0.3s;
}

.upload-button:hover {
  background: #4338ca;
}

.upload-hint {
  color: #999;
  font-size: 12px;
  margin: 0;
}

/* 待上传文件列表 */
.pending-files {
  margin-top: 16px;
  padding: 16px;
  background: #f0f9ff;
  border-radius: 8px;
}

.pending-files h3 {
  margin: 0 0 12px 0;
  color: #1e40af;
}

.file-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 16px;
}

.file-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: white;
  border-radius: 6px;
}

.file-icon {
  font-size: 20px;
}

.file-name {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-size {
  color: #666;
  font-size: 12px;
}

.remove-btn {
  width: 24px;
  height: 24px;
  border: none;
  background: #fee2e2;
  color: #dc2626;
  border-radius: 50%;
  cursor: pointer;
  font-size: 16px;
  line-height: 1;
}

.upload-btn {
  width: 100%;
  padding: 12px;
  background: #4f46e5;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-weight: 500;
}

.upload-btn:disabled {
  background: #ccc;
  cursor: not-allowed;
}

/* 上传结果 */
.upload-results {
  margin-bottom: 32px;
  padding: 16px;
  background: #f0fdf4;
  border-radius: 8px;
}

.upload-results h3 {
  margin: 0 0 12px 0;
  color: #166534;
}

.result-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 12px;
}

.result-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: white;
  border-radius: 6px;
}

.result-item.error {
  background: #fef2f2;
}

.result-name {
  flex: 1;
}

.result-info {
  color: #22c55e;
  font-size: 12px;
}

.result-error {
  color: #dc2626;
  font-size: 12px;
}

.clear-results-btn {
  padding: 8px 16px;
  background: transparent;
  border: 1px solid #166534;
  color: #166534;
  border-radius: 6px;
  cursor: pointer;
}

/* 文档列表 */
.documents-section {
  background: white;
  border-radius: 12px;
  padding: 24px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.section-header h2 {
  margin: 0;
  font-size: 20px;
  color: #1a1a2e;
}

.refresh-btn {
  padding: 8px 16px;
  background: #f3f4f6;
  border: none;
  border-radius: 6px;
  cursor: pointer;
}

.refresh-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.loading {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 48px;
  color: #666;
}

.spinner {
  width: 20px;
  height: 20px;
  border: 2px solid #ddd;
  border-top-color: #4f46e5;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.empty-state {
  text-align: center;
  padding: 48px;
}

.empty-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.empty-state p {
  margin: 0;
  color: #666;
}

.empty-hint {
  color: #999 !important;
  font-size: 14px;
  margin-top: 8px !important;
}

.document-table {
  width: 100%;
  border-collapse: collapse;
}

.document-table th,
.document-table td {
  padding: 12px;
  text-align: left;
  border-bottom: 1px solid #eee;
}

.document-table th {
  color: #666;
  font-weight: 500;
  font-size: 14px;
}

.doc-name {
  display: flex;
  align-items: center;
  gap: 8px;
}

.doc-icon {
  font-size: 20px;
}

.type-badge {
  padding: 2px 8px;
  background: #e0e7ff;
  color: #4f46e5;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 500;
}

.doc-chunks {
  font-family: monospace;
}

.delete-btn {
  padding: 6px 12px;
  background: #fee2e2;
  border: none;
  border-radius: 6px;
  color: #dc2626;
  cursor: pointer;
}

.delete-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* 模态框 */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal {
  background: white;
  padding: 24px;
  border-radius: 12px;
  max-width: 400px;
  width: 90%;
}

.modal h3 {
  margin: 0 0 12px 0;
}

.modal p {
  margin: 0 0 8px 0;
  color: #666;
}

.warning {
  color: #dc2626 !important;
  font-size: 14px;
}

.modal-actions {
  display: flex;
  gap: 12px;
  margin-top: 20px;
}

.cancel-btn,
.confirm-btn {
  flex: 1;
  padding: 10px;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-weight: 500;
}

.cancel-btn {
  background: #f3f4f6;
  color: #666;
}

.confirm-btn {
  background: #dc2626;
  color: white;
}
</style>
