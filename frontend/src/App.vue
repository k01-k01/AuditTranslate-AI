<template>
  <div id="app">
    <header class="app-header">
      <nav>
        <router-link to="/translate">翻译</router-link>
        <router-link to="/agent-report">智能报告</router-link>
        <router-link to="/knowledge-base">知识库</router-link>
        <router-link to="/profile">个人中心</router-link>
      </nav>
      <div class="user-info" v-if="username">
        <span class="username">{{ username }}</span>
        <button @click="handleLogout" class="logout-btn">退出</button>
      </div>
    </header>
    <main class="app-main">
      <router-view />
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { getToken, logout, getProfile, removeToken } from './api';

const router = useRouter();
const username = ref('');

onMounted(() => {
  // 检查是否已登录
  if (getToken()) {
    loadUserInfo();
  }
});

async function loadUserInfo() {
  const response = await getProfile();
  if (response.success && response.data) {
    username.value = response.data.username || '';
  }
}

async function handleLogout() {
  await logout();
  removeToken();
  router.push('/login');
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  background: #f5f5f5;
  color: #333;
}

#app {
  min-height: 100vh;
}

.app-header {
  background: white;
  border-bottom: 1px solid #e0e0e0;
  padding: 1rem 2rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.app-header nav {
  display: flex;
  gap: 2rem;
}

.app-header nav a {
  text-decoration: none;
  color: #666;
  font-size: 1rem;
  padding: 0.5rem 1rem;
  border-radius: 4px;
  transition: all 0.2s;
}

.app-header nav a:hover {
  color: #4a90d9;
  background: #f5f5f5;
}

.app-header nav a.router-link-active {
  color: #4a90d9;
  background: #e8f4fc;
  font-weight: 500;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.username {
  color: #666;
  font-size: 0.9rem;
}

.logout-btn {
  padding: 0.4rem 1rem;
  background: #f5f5f5;
  color: #666;
  border: 1px solid #ddd;
  border-radius: 4px;
  cursor: pointer;
  font-size: 0.85rem;
  transition: all 0.2s;
}

.logout-btn:hover {
  background: #e74c3c;
  color: white;
  border-color: #e74c3c;
}

.app-main {
  padding: 2rem;
}
</style>
