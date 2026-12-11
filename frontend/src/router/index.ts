import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

declare module 'vue-router' {
  interface RouteMeta {
    requiresAuth?: boolean
  }
}

export const routes: RouteRecordRaw[] = [
  {
    path: '/',
    component: () => import('@/layouts/PublicLayout.vue'),
    children: [
      { path: '', name: 'home', component: () => import('@/views/public/HomeView.vue') },
      { path: 'login', name: 'login', component: () => import('@/views/public/LoginView.vue') },
      // Stable public QR target (IDENTIFIER_STRATEGY.md): never versioned, never tokenised
      { path: 'p/:publicId', name: 'passport', props: true, component: () => import('@/views/public/PublicPassportView.vue') },
    ],
  },
  {
    path: '/app',
    component: () => import('@/layouts/AppLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      { path: '', redirect: '/app/dashboard' },
      { path: 'dashboard', name: 'dashboard', component: () => import('@/views/app/DashboardView.vue') },
      { path: 'products', name: 'products', component: () => import('@/views/app/ProductsView.vue') },
      { path: 'products/new', name: 'product-new', component: () => import('@/views/app/ProductEditorView.vue') },
      { path: 'products/:id', name: 'product-edit', props: true, component: () => import('@/views/app/ProductEditorView.vue') },
      { path: 'passports', name: 'passports', component: () => import('@/views/app/PassportsView.vue') },
      { path: 'certificates', name: 'certificates', component: () => import('@/views/app/CertificatesView.vue') },
      { path: 'qr-codes', name: 'qr-codes', component: () => import('@/views/app/QrCodesView.vue') },
      { path: 'activity', name: 'activity', component: () => import('@/views/app/ActivityView.vue') },
      { path: 'organization', name: 'organization', component: () => import('@/views/app/OrganizationView.vue') },
    ],
  },
  { path: '/:pathMatch(.*)*', component: () => import('@/layouts/PublicLayout.vue'), children: [{ path: '', name: 'not-found', component: () => import('@/views/public/NotFoundView.vue') }] },
]

export const router = createRouter({ history: createWebHistory(), routes })

/** Only same-app paths are accepted as post-login targets (no open redirect). */
export function safeRedirect(value: unknown): string {
  return typeof value === 'string' && value.startsWith('/app') && !value.startsWith('//') ? value : '/app/dashboard'
}

// UX only: the backend enforces authentication and roles on every request (ADR-007).
router.beforeEach(async (to) => {
  const needsAuth = to.matched.some((r) => r.meta.requiresAuth)
  if (!needsAuth && to.name !== 'login') return true
  const auth = useAuthStore()
  if (!auth.loaded) {
    try {
      await auth.fetchMe()
    } catch {
      // API unreachable: treat as signed out; the login view shows the error on submit
    }
  }
  if (to.name === 'login') return auth.me ? safeRedirect(to.query.redirect) : true
  return auth.me ? true : { name: 'login', query: { redirect: to.fullPath } }
})
