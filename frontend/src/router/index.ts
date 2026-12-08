import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'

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
    ],
  },
  { path: '/:pathMatch(.*)*', component: () => import('@/layouts/PublicLayout.vue'), children: [{ path: '', name: 'not-found', component: () => import('@/views/public/NotFoundView.vue') }] },
]

export const router = createRouter({ history: createWebHistory(), routes })
// Route protection (requiresAuth → /login) is wired in T-B02 once /auth/me exists (ADR-007).
// It is UX only; the backend enforces authorization on every request.
