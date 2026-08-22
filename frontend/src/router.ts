import type { Component } from 'vue'
import {
  createRouter,
  createWebHistory,
  type Router,
  type RouterHistory,
} from 'vue-router'

import { type Session, useSession } from '@/composables/useSession'

interface AppViews {
  login: Component
  app: Component
}

const defaultViews: AppViews = {
  login: () => import('@/views/LoginView.vue'),
  app: () => import('@/views/AppView.vue'),
}

export function createAppRouter(
  history: RouterHistory = createWebHistory(),
  session: Session = useSession(),
  views: AppViews = defaultViews,
): Router {
  const router = createRouter({
    history,
    routes: [
      { path: '/login', name: 'login', component: views.login },
      {
        path: '/app',
        name: 'app',
        component: views.app,
        meta: { requiresAuth: true },
      },
      { path: '/:pathMatch(.*)*', redirect: '/login' },
    ],
  })

  router.beforeEach(async (to) => {
    if (session.status.value === 'unknown') {
      await session.restore()
    }
    if (to.meta.requiresAuth && session.status.value !== 'authenticated') {
      return { name: 'login' }
    }
    if (to.name === 'login' && session.status.value === 'authenticated') {
      return { name: 'app' }
    }
    return true
  })

  return router
}

export const router = createAppRouter()
