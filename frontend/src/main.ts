import { VueQueryPlugin } from '@tanstack/vue-query'
import { createPinia } from 'pinia'
import { createApp } from 'vue'
import App from './App.vue'
import './assets/main.css'
import { i18n } from './i18n'
import { router } from './router'

document.documentElement.lang = i18n.global.locale.value

import { setUnauthorizedHandler } from './services/api'
import { useAuthStore } from './stores/auth'

const app = createApp(App).use(createPinia())
setUnauthorizedHandler(() => {
  const auth = useAuthStore()
  if (!auth.me) return // already signed out (e.g. a request racing a deliberate logout)
  auth.sessionExpired()
  void router.push({ name: 'login', query: { redirect: router.currentRoute.value.fullPath, expired: '1' } })
})
app.use(router).use(i18n).use(VueQueryPlugin).mount('#app')
