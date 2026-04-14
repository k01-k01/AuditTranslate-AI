/**
 * API 接口封装
 */
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '';

export interface ApiResponse<T = any> {
  success: boolean;
  data?: T;
  error?: string;
}

// ============ Token 管理 ============
const TOKEN_KEY = 'auth_token';

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token);
}

export function removeToken(): void {
  localStorage.removeItem(TOKEN_KEY);
}

// ============ 通用请求方法 ============
async function request<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<ApiResponse<T>> {
  const url = `${API_BASE_URL}${endpoint}`;
  const token = getToken();
  
  try {
    const response = await fetch(url, {
      headers: {
        'Content-Type': 'application/json',
        ...(token && { 'Authorization': `Bearer ${token}` }),
        ...options.headers,
      },
      ...options,
    });

    // 处理401未授权
    if (response.status === 401) {
      removeToken();
      window.location.href = '/login';
      return {
        success: false,
        error: '登录已过期，请重新登录',
      };
    }

    const data = await response.json();

    // 兼容后端Result格式 {code, message, data}
    if (data.code !== undefined) {
      if (data.code === 200) {
        return {
          success: true,
          data: data.data,
        };
      } else {
        return {
          success: false,
          error: data.message || '请求失败',
        };
      }
    }

    if (!response.ok) {
      return {
        success: false,
        error: data.message || data.error || '请求失败',
      };
    }

    return {
      success: true,
      data,
    };
  } catch (error) {
    console.error('API 请求错误:', error);
    return {
      success: false,
      error: error instanceof Error ? error.message : '网络错误',
    };
  }
}

// ============ 健康检查 ============
export async function healthCheck() {
  return request<{
    status: string;
    vectorstore_docs: number;
    rag_service_ready: boolean;
  }>('/health');
}

// ============ 认证接口 ============
export interface LoginRequest {
  username: string;
  password: string;
}

export interface RegisterRequest {
  username: string;
  password: string;
  email?: string;
}

export interface AuthResponse {
  token?: string;
  id?: number;
  username?: string;
  email?: string;
}

export async function login(params: LoginRequest): Promise<ApiResponse<AuthResponse>> {
  const response = await request<AuthResponse>('/api/auth/login', {
    method: 'POST',
    body: JSON.stringify(params),
  });
  
  if (response.success && response.data?.token) {
    setToken(response.data.token);
  }
  
  return response;
}

export async function register(params: RegisterRequest): Promise<ApiResponse<AuthResponse>> {
  return request<AuthResponse>('/api/auth/register', {
    method: 'POST',
    body: JSON.stringify(params),
  });
}

export async function logout(): Promise<ApiResponse<any>> {
  const response = await request<any>('/api/auth/logout', {
    method: 'POST',
  });
  removeToken();
  return response;
}

export interface UserProfile {
  id?: number;
  username?: string;
  email?: string;
  createdAt?: string;
}

export async function getProfile(): Promise<ApiResponse<UserProfile>> {
  return request<UserProfile>('/api/auth/profile');
}

// ============ 会话管理接口 ============
export interface SessionInfo {
  sessionId: string;
  token: string;
  device: string;
  ip: string;
  loginTime: string;
  active: string;
}

export async function getSessionList(): Promise<ApiResponse<SessionInfo[]>> {
  return request<SessionInfo[]>('/api/session/list');
}

export async function logoutAllDevices(): Promise<ApiResponse<any>> {
  return request<any>('/api/session/logout-all', {
    method: 'POST',
  });
}

export async function logoutSession(sessionId: string): Promise<ApiResponse<any>> {
  return request<any>(`/api/session/logout/${sessionId}`, {
    method: 'POST',
  });
}

// ============ 翻译接口 ============
export interface TranslateRequest {
  text: string;
  source_lang?: string;
  target_lang?: string;
}

export interface TranslateResponse {
  success: boolean;
  original_text: string;
  translated_text: string;
  source_lang: string;
  target_lang: string;
  documents: Array<{
    content: string;
    source: string;
    retrieval_path?: string;
    path_label?: string;
  }>;
}

export async function translate(params: TranslateRequest) {
  return request<TranslateResponse>('/api/v1/translate', {
    method: 'POST',
    body: JSON.stringify(params),
  });
}

// ============ Agent 报告生成接口 ============
export interface AgentRequest {
  query: string;
}

export interface AgentResponse {
  success: boolean;
  query: string;
  output: string;
  intermediate_steps: Array<{
    action: string;
    observation: string;
  }>;
  processing_time: number;
}

export async function generateReport(params: AgentRequest) {
  return request<AgentResponse>('/api/v1/agent/report', {
    method: 'POST',
    body: JSON.stringify(params),
  });
}

// ============ Agent 工具列表 ============
export interface ToolInfo {
  name: string;
  description: string;
}

export async function getAgentTools() {
  return request<{
    success: boolean;
    tools: ToolInfo[];
  }>('/api/v1/agent/tools');
}

// ============ 检索接口 ============
export interface SearchRequest {
  query: string;
  top_k?: number;
}

export interface SearchResponse {
  success: boolean;
  query: string;
  results: Array<{
    rank: number;
    content: string;
    source: string;
    chunk_id: number;
  }>;
}

export async function search(params: SearchRequest) {
  return request<SearchResponse>('/api/v1/search', {
    method: 'POST',
    body: JSON.stringify(params),
  });
}

// ============ RAG 查询接口 ============
export interface QueryRequest {
  query: string;
  use_reranker?: boolean;
  top_k?: number;
}

export interface QueryResponse {
  success: boolean;
  query: string;
  answer: string;
  intent?: {
    intent: string;
    confidence: number;
  };
  entities?: {
    entities: Array<{
      name: string;
      type: string;
      english?: string;
      chinese?: string;
    }>;
  };
  document_count: number;
  documents: Array<{
    content: string;
    source: string;
    chunk_id: number;
  }>;
  processing_time: number;
}

export async function ragQuery(params: QueryRequest) {
  return request<QueryResponse>('/api/v1/query', {
    method: 'POST',
    body: JSON.stringify(params),
  });
}

// ============ 翻译历史接口 ============
export interface TranslationHistoryItem {
  id: number;
  sourceText: string;
  translatedText: string;
  sourceLanguage: string;
  targetLanguage: string;
  translationType: string;
  createdAt: string;
}

export async function getTranslationHistory() {
  return request<TranslationHistoryItem[]>('/api/history/translations');
}

export async function deleteTranslationHistory(id: number) {
  return request<{ message: string }>(`/api/history/translations/${id}`, {
    method: 'DELETE',
  });
}

export async function clearTranslationHistory() {
  return request<{ message: string }>('/api/history/translations/clear', {
    method: 'DELETE',
  });
}

// ============ 报告历史接口 ============
export interface ReportHistoryItem {
  id: number;
  query: string;
  reportContent: string;
  processingTime: number;
  createdAt: string;
}

export async function getReportHistory() {
  return request<ReportHistoryItem[]>('/api/history/reports');
}

export async function getReportById(id: number) {
  return request<ReportHistoryItem>(`/api/history/reports/${id}`);
}

export async function deleteReportHistory(id: number) {
  return request<{ message: string }>(`/api/history/reports/${id}`, {
    method: 'DELETE',
  });
}

export async function clearReportHistory() {
  return request<{ message: string }>('/api/history/reports/clear', {
    method: 'DELETE',
  });
}

// ============ 知识库文档管理接口 ============
export interface DocumentInfo {
  source: string;
  file_type: string;
  chunk_count: number;
}

export interface DocumentUploadResponse {
  success: boolean;
  uploaded: number;
  total_chunks: number;
  files: Array<{
    filename: string;
    success: boolean;
    paragraphs?: number;
    chunks?: number;
    error?: string;
  }>;
}

export interface DocumentListResponse {
  success: boolean;
  total_count: number;
  documents: DocumentInfo[];
}

export interface DocumentDeleteResponse {
  success: boolean;
  source: string;
  deleted: number;
  message?: string;
}

/**
 * 上传文档到向量数据库
 * @param files 文件列表
 */
export async function uploadDocuments(files: File[]): Promise<ApiResponse<DocumentUploadResponse>> {
  const formData = new FormData();
  files.forEach((file) => {
    formData.append('files', file);
  });

  const url = `${API_BASE_URL}/api/documents/upload`;
  const token = getToken();

  try {
    const response = await fetch(url, {
      method: 'POST',
      body: formData,
      headers: {
        ...(token && { 'Authorization': `Bearer ${token}` }),
      },
    });

    // 处理401未授权
    if (response.status === 401) {
      removeToken();
      window.location.href = '/login';
      return {
        success: false,
        error: '登录已过期，请重新登录',
      };
    }

    const data = await response.json();

    if (!response.ok) {
      return {
        success: false,
        error: data.error || '上传失败',
      };
    }

    return {
      success: true,
      data,
    };
  } catch (error) {
    console.error('文档上传错误:', error);
    return {
      success: false,
      error: error instanceof Error ? error.message : '网络错误',
    };
  }
}

/**
 * 获取已索引的文档列表
 */
export async function getDocuments(): Promise<ApiResponse<DocumentListResponse>> {
  return request<DocumentListResponse>('/api/documents');
}

/**
 * 删除指定文档
 * @param source 文档来源（文件名）
 */
export async function deleteDocument(source: string): Promise<ApiResponse<DocumentDeleteResponse>> {
  const encodedSource = encodeURIComponent(source);
  return request<DocumentDeleteResponse>(`/api/documents/${encodedSource}`, {
    method: 'DELETE',
  });
}

export default {
  // Token管理
  getToken,
  setToken,
  removeToken,
  // 认证
  login,
  register,
  logout,
  getProfile,
  // 会话管理
  getSessionList,
  logoutAllDevices,
  logoutSession,
  // 其他API
  healthCheck,
  translate,
  generateReport,
  getAgentTools,
  search,
  ragQuery,
  getTranslationHistory,
  deleteTranslationHistory,
  clearTranslationHistory,
  getReportHistory,
  getReportById,
  deleteReportHistory,
  clearReportHistory,
  uploadDocuments,
  getDocuments,
  deleteDocument,
};
