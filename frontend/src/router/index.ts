import { createRouter, createWebHistory } from 'vue-router'
import { isLoggedIn } from '@/auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/library' },
    { path: '/library', component: () => import('@/views/LibraryView.vue'), meta: { title: '人物库' } },
    { path: '/library/:id', component: () => import('@/views/PersonArchiveView.vue'), meta: { title: '人物档案' } },
    { path: '/login', component: () => import('@/views/AuthView.vue'), meta: { title: '登录', requiresAuth: false, hideShell: true } },
    { path: '/extract', component: () => import('@/views/ExtractView.vue'), meta: { title: '录入与提取' } },
    { path: '/search', component: () => import('@/views/SearchView.vue'), meta: { title: '检索筛选' } },
    { path: '/network', component: () => import('@/views/NetworkView.vue'), meta: { title: '关系网络' } },
    { path: '/ai-settings', component: () => import('@/views/AISettingsView.vue'), meta: { title: 'AI 设置' } },
    { path: '/opinions-center', component: () => import('@/views/OpinionsCenterView.vue'), meta: { title: '政策主张与观点分析' } },
    { path: '/report-center', component: () => import('@/views/ReportCenterView.vue'), meta: { title: '人物画像与报告生成' } },
    { path: '/persons/:id', component: () => import('@/views/PersonDetail.vue'), meta: { title: '人物详情' } },
    { path: '/compare', component: () => import('@/views/CompareView.vue'), meta: { title: '对比分析' } },
    { path: '/opinions/:id', component: () => import('@/views/OpinionsView.vue'), meta: { title: '观点分析' } },
    { path: '/report/:id', component: () => import('@/views/ReportView.vue'), meta: { title: '画像报告' } },
  ]
})

router.beforeEach((to) => {
  const requiresAuth = to.meta.requiresAuth !== false
  if (requiresAuth && !isLoggedIn()) {
    return '/login'
  }
  if (to.path === '/login' && isLoggedIn()) {
    return '/library'
  }
  return true
})

router.onError((error) => {
  console.error('[Router Error]', error)
})

export default router
