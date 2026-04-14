<template>
  <div class="profile-container">
    <h1>个人中心</h1>

    <!-- 用户信息卡片 -->
    <div class="card user-info-card">
      <h2>个人信息</h2>
      <div class="info-grid">
        <div class="info-item">
          <span class="label">用户名：</span>
          <span class="value">{{ userInfo.username }}</span>
        </div>
        <div class="info-item">
          <span class="label">邮箱：</span>
          <span class="value">{{ userInfo.email || '未设置' }}</span>
        </div>
        <div class="info-item">
          <span class="label">注册时间：</span>
          <span class="value">{{ formatDate(userInfo.createdAt) }}</span>
        </div>
      </div>
    </div>

    <!-- 账户安全卡片 -->
    <div class="card security-card">
      <div class="card-header">
        <h2>账户安全</h2>
        <button class="btn btn-danger" @click="handleLogoutAll" :disabled="loading">
          使所有设备退出登录
        </button>
      </div>
      <p class="description">点击按钮后，除当前设备外的所有登录设备将被强制退出。</p>

      <!-- 会话列表 -->
      <div class="session-list">
        <h3>活跃会话</h3>
        <div v-if="loading" class="loading">加载中...</div>
        <div v-else-if="sessions.length === 0" class="empty">暂无会话记录</div>
        <div v-else>
          <div v-for="session in sessions" :key="session.sessionId" class="session-item">
            <div class="session-info">
              <div class="session-device">
                <span class="device-icon">{{ getDeviceIcon(session.device) }}</span>
                <span class="device-name">{{ session.device || '未知设备' }}</span>
                <span v-if="isCurrentSession(session)" class="current-badge">当前设备</span>
              </div>
              <div class="session-meta">
                <span class="ip">IP: {{ session.ip || '未知' }}</span>
                <span class="time">登录时间: {{ formatDateTime(session.loginTime) }}</span>
              </div>
            </div>
            <div class="session-actions">
              <button v-if="!isCurrentSession(session)" class="btn btn-small" @click="handleLogoutSession(session.sessionId)">
                使其退出
              </button>
              <span v-else class="online-status">在线</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue';
import api from '../api';

const userInfo = ref<any>({});
const sessions = ref<any[]>([]);
const loading = ref(false);
const currentToken = ref('');

onMounted(() => {
  currentToken.value = api.getToken() || '';
  loadUserInfo();
  loadSessions();
});

async function loadUserInfo() {
  const response = await api.getProfile();
  if (response.success && response.data) {
    userInfo.value = response.data;
  }
}

async function loadSessions() {
  loading.value = true;
  try {
    const response = await api.getSessionList();
    if (response.success && response.data) {
      sessions.value = response.data;
    }
  } catch (error) {
    console.error('加载会话列表失败:', error);
  } finally {
    loading.value = false;
  }
}

function isCurrentSession(session: any): boolean {
  return session.token === currentToken.value;
}

function getDeviceIcon(device: string): string {
  if (!device) return '💻';
  const d = device.toLowerCase();
  if (d.includes('mobile') || d.includes('iphone') || d.includes('android')) return '📱';
  if (d.includes('ipad') || d.includes('tablet')) return '📲';
  if (d.includes('mac') || d.includes('iphone')) return '🍎';
  if (d.includes('windows')) return '🪟';
  if (d.includes('linux')) return '🐧';
  return '💻';
}

function formatDate(dateStr: string): string {
  if (!dateStr) return '未知';
  const date = new Date(dateStr);
  return date.toLocaleDateString('zh-CN');
}

function formatDateTime(dateStr: string): string {
  if (!dateStr) return '未知';
  const date = new Date(dateStr);
  return date.toLocaleString('zh-CN');
}

async function handleLogoutAll() {
  if (!confirm('确定要使所有设备退出登录吗？这将清除其他设备的所有会话。')) {
    return;
  }

  const response = await api.logoutAllDevices();
  if (response.success) {
    alert('已成功使其他设备退出登录');
    loadSessions();
  } else {
    alert('操作失败: ' + response.error);
  }
}

async function handleLogoutSession(sessionId: string) {
  if (!confirm('确定要使该会话退出登录吗？')) {
    return;
  }

  const response = await api.logoutSession(sessionId);
  if (response.success) {
    alert('会话已失效');
    loadSessions();
  } else {
    alert('操作失败: ' + response.error);
  }
}
</script>

<style scoped>
.profile-container {
  max-width: 900px;
  margin: 0 auto;
}

h1 {
  margin-bottom: 1.5rem;
  color: #333;
}

h2 {
  margin: 0 0 1rem 0;
  font-size: 1.2rem;
  color: #333;
}

h3 {
  margin: 1rem 0 0.5rem 0;
  font-size: 1rem;
  color: #666;
}

.card {
  background: white;
  border-radius: 8px;
  padding: 1.5rem;
  margin-bottom: 1.5rem;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.5rem;
}

.card-header h2 {
  margin-bottom: 0;
}

.description {
  color: #666;
  font-size: 0.9rem;
  margin-bottom: 1rem;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1rem;
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.info-item .label {
  color: #666;
  font-size: 0.9rem;
}

.info-item .value {
  color: #333;
  font-weight: 500;
}

.btn {
  padding: 0.5rem 1rem;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 0.9rem;
  transition: all 0.2s;
}

.btn-danger {
  background: #e74c3c;
  color: white;
}

.btn-danger:hover {
  background: #c0392b;
}

.btn-danger:disabled {
  background: #ccc;
  cursor: not-allowed;
}

.btn-small {
  padding: 0.3rem 0.6rem;
  background: #f5f5f5;
  color: #666;
  border: 1px solid #ddd;
}

.btn-small:hover {
  background: #e74c3c;
  color: white;
  border-color: #e74c3c;
}

.session-list {
  margin-top: 1rem;
}

.loading,
.empty {
  padding: 2rem;
  text-align: center;
  color: #666;
  background: #f9f9f9;
  border-radius: 4px;
}

.session-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem;
  background: #f9f9f9;
  border-radius: 4px;
  margin-bottom: 0.5rem;
}

.session-info {
  flex: 1;
}

.session-device {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 0.25rem;
}

.device-icon {
  font-size: 1.2rem;
}

.device-name {
  font-weight: 500;
  color: #333;
}

.current-badge {
  background: #4a90d9;
  color: white;
  padding: 0.1rem 0.5rem;
  border-radius: 10px;
  font-size: 0.75rem;
}

.session-meta {
  display: flex;
  gap: 1rem;
  font-size: 0.85rem;
  color: #666;
}

.session-actions {
  margin-left: 1rem;
}

.online-status {
  color: #27ae60;
  font-weight: 500;
}
</style>
