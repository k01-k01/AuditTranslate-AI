import { createRouter, createWebHistory } from 'vue-router';
import { getToken } from '../api';
import TranslationView from '../views/TranslationView.vue';
import AgentReportView from '../views/AgentReportView.vue';
import KnowledgeBaseView from '../views/KnowledgeBaseView.vue';
import LoginView from '../views/LoginView.vue';
import ProfileView from '../views/ProfileView.vue';

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      redirect: '/translate'
    },
    {
      path: '/login',
      name: 'login',
      component: LoginView,
      meta: { requiresAuth: false }
    },
    {
      path: '/translate',
      name: 'translate',
      component: TranslationView,
      meta: { requiresAuth: true }
    },
    {
      path: '/agent-report',
      name: 'agent-report',
      component: AgentReportView,
      meta: { requiresAuth: true }
    },
    {
      path: '/knowledge-base',
      name: 'knowledge-base',
      component: KnowledgeBaseView,
      meta: { requiresAuth: true }
    },
    {
      path: '/profile',
      name: 'profile',
      component: ProfileView,
      meta: { requiresAuth: true }
    }
  ]
});

// 路由守卫
router.beforeEach((to, from, next) => {
  const token = getToken();
  const requiresAuth = to.meta.requiresAuth !== false;
  
  if (requiresAuth && !token) {
    // 需要认证但没有token，跳转到登录页
    next('/login');
  } else if (to.path === '/login' && token) {
    // 已登录则跳转到首页
    next('/');
  } else {
    next();
  }
});

export default router;
