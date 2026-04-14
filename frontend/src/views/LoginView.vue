<template>
  <div class="login-container">
    <div class="login-card">
      <h2 class="login-title">审计翻译系统</h2>
      <p class="login-subtitle">请登录以继续</p>
      
      <form @submit.prevent="handleLogin" class="login-form">
        <div class="form-group">
          <label for="username">用户名</label>
          <input
            id="username"
            v-model="username"
            type="text"
            placeholder="请输入用户名"
            required
            :disabled="loading"
          />
        </div>
        
        <div class="form-group">
          <label for="password">密码</label>
          <input
            id="password"
            v-model="password"
            type="password"
            placeholder="请输入密码"
            required
            :disabled="loading"
          />
        </div>
        
        <div v-if="errorMessage" class="error-message">
          {{ errorMessage }}
        </div>
        
        <button type="submit" class="login-button" :disabled="loading">
          {{ loading ? '登录中...' : '登录' }}
        </button>
      </form>
      
      <div class="login-footer">
        <span>还没有账号？</span>
        <a href="#" @click.prevent="goToRegister">立即注册</a>
      </div>
    </div>

    <!-- 注册弹窗 -->
    <div v-if="showRegister" class="modal-overlay" @click.self="showRegister = false">
      <div class="modal-card">
        <h3 class="modal-title">注册新账号</h3>
        
        <form @submit.prevent="handleRegister" class="register-form">
          <div class="form-group">
            <label for="reg-username">用户名</label>
            <input
              id="reg-username"
              v-model="registerData.username"
              type="text"
              placeholder="请输入用户名"
              required
              :disabled="registerLoading"
            />
          </div>
          
          <div class="form-group">
            <label for="reg-password">密码</label>
            <input
              id="reg-password"
              v-model="registerData.password"
              type="password"
              placeholder="请输入密码"
              required
              :disabled="registerLoading"
            />
          </div>
          
          <div class="form-group">
            <label for="reg-email">邮箱（可选）</label>
            <input
              id="reg-email"
              v-model="registerData.email"
              type="email"
              placeholder="请输入邮箱"
              :disabled="registerLoading"
            />
          </div>
          
          <div v-if="registerError" class="error-message">
            {{ registerError }}
          </div>
          
          <div class="modal-actions">
            <button type="button" class="cancel-button" @click="showRegister = false" :disabled="registerLoading">
              取消
            </button>
            <button type="submit" class="confirm-button" :disabled="registerLoading">
              {{ registerLoading ? '注册中...' : '注册' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue';
import { useRouter } from 'vue-router';
import { login, register } from '../api';

const router = useRouter();

const username = ref('');
const password = ref('');
const loading = ref(false);
const errorMessage = ref('');

const showRegister = ref(false);
const registerLoading = ref(false);
const registerError = ref('');
const registerData = reactive({
  username: '',
  password: '',
  email: ''
});

async function handleLogin() {
  errorMessage.value = '';
  loading.value = true;
  
  try {
    const response = await login({
      username: username.value,
      password: password.value
    });
    
    if (response.success) {
      router.push('/');
    } else {
      errorMessage.value = response.error || '登录失败';
    }
  } catch (error) {
    errorMessage.value = '登录失败，请稍后重试';
  } finally {
    loading.value = false;
  }
}

function goToRegister() {
  showRegister.value = true;
  registerError.value = '';
  registerData.username = '';
  registerData.password = '';
  registerData.email = '';
}

async function handleRegister() {
  registerError.value = '';
  registerLoading.value = true;
  
  try {
    const response = await register({
      username: registerData.username,
      password: registerData.password,
      email: registerData.email || undefined
    });
    
    if (response.success) {
      alert('注册成功，请登录');
      showRegister.value = false;
      username.value = registerData.username;
      password.value = '';
    } else {
      registerError.value = response.error || '注册失败';
    }
  } catch (error) {
    registerError.value = '注册失败，请稍后重试';
  } finally {
    registerLoading.value = false;
  }
}
</script>

<style scoped>
.login-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.login-card {
  background: white;
  padding: 40px;
  border-radius: 12px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
  width: 100%;
  max-width: 400px;
}

.login-title {
  text-align: center;
  color: #333;
  margin-bottom: 8px;
  font-size: 24px;
}

.login-subtitle {
  text-align: center;
  color: #666;
  margin-bottom: 30px;
  font-size: 14px;
}

.login-form {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.form-group label {
  font-size: 14px;
  color: #555;
  font-weight: 500;
}

.form-group input {
  padding: 12px 16px;
  border: 1px solid #ddd;
  border-radius: 6px;
  font-size: 14px;
  transition: border-color 0.3s;
}

.form-group input:focus {
  outline: none;
  border-color: #667eea;
}

.form-group input:disabled {
  background: #f5f5f5;
  cursor: not-allowed;
}

.error-message {
  color: #e74c3c;
  font-size: 14px;
  text-align: center;
  padding: 10px;
  background: #fee;
  border-radius: 4px;
}

.login-button {
  padding: 14px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 6px;
  font-size: 16px;
  font-weight: 500;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
}

.login-button:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
}

.login-button:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.login-footer {
  margin-top: 20px;
  text-align: center;
  font-size: 14px;
  color: #666;
}

.login-footer a {
  color: #667eea;
  text-decoration: none;
  margin-left: 4px;
}

.login-footer a:hover {
  text-decoration: underline;
}

/* 弹窗样式 */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
}

.modal-card {
  background: white;
  padding: 30px;
  border-radius: 12px;
  width: 100%;
  max-width: 400px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
}

.modal-title {
  text-align: center;
  color: #333;
  margin-bottom: 24px;
  font-size: 20px;
}

.register-form {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.modal-actions {
  display: flex;
  gap: 12px;
  margin-top: 10px;
}

.cancel-button {
  flex: 1;
  padding: 12px;
  background: #f5f5f5;
  color: #666;
  border: none;
  border-radius: 6px;
  font-size: 14px;
  cursor: pointer;
  transition: background 0.2s;
}

.cancel-button:hover:not(:disabled) {
  background: #e5e5e5;
}

.confirm-button {
  flex: 1;
  padding: 12px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 6px;
  font-size: 14px;
  cursor: pointer;
  transition: transform 0.2s;
}

.confirm-button:hover:not(:disabled) {
  transform: translateY(-1px);
}

.confirm-button:disabled,
.cancel-button:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}
</style>
