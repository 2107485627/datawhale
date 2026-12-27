import { createRouter, createWebHistory } from 'vue-router'
import { useSessionStore } from '@/stores/session'

const router = createRouter({
  history: createWebHistory(),
  linkActiveClass: 'active',
  routes: [
    { path: '/', redirect: '/login' },
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/LoginView.vue'),
      meta: { title: '登录' },
    },
    {
      path: '/activities',
      name: 'activities',
      component: () => import('@/views/ActivitiesView.vue'),
      meta: { title: '助教招募' },
    },
    {
      path: '/activities/:id/workbench',
      name: 'workbench',
      component: () => import('@/views/WorkbenchView.vue'),
      meta: { title: '助教平台' },
    },
    {
      path: '/me/applications',
      name: 'my-signups',
      component: () => import('@/views/MySignupsView.vue'),
      meta: { title: '我的报名' },
    },
    {
      path: '/admin/applications',
      name: 'admin-signups',
      component: () => import('@/views/AdminSignupsView.vue'),
      meta: { title: '报名审核' },
    },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.beforeEach(async to => {
  const session = useSessionStore()
  if (!session.ready) {
    try {
      await session.restore()
    } catch {
      // 后端未启动时仍允许打开登录页或浏览活动页。
      session.$reset()
    }
  }
  // 工作台按活动单独鉴权，已登录但没有权限时显示后端的拒绝原因。
  if (to.name === 'workbench' && session.username) return
  if (session.role === 'admin') {
    if (to.name !== 'admin-signups') return { name: 'admin-signups' }
  } else if (session.role === 'learner') {
    if (to.name !== 'activities' && to.name !== 'my-signups') return '/activities'
  } else if (to.name !== 'login' && to.name !== 'activities') {
    return '/login'
  }
})

router.afterEach(to => {
  document.title = to.meta.title + ' · Datawhale'
})

export default router
