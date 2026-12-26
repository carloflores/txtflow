import { createRouter, createWebHistory } from 'vue-router'

import { ensureInstance, instanceState } from './services/instance'
import { ensurePlugins } from './services/pluginState'
import { ensureSession, sessionState } from './services/session'
import ApiKeysView from './views/ApiKeysView.vue'
import DevicesView from './views/DevicesView.vue'
import ForgotPasswordView from './views/ForgotPasswordView.vue'
import LoginView from './views/LoginView.vue'
import MessagesView from './views/MessagesView.vue'
import OnboardingView from './views/OnboardingView.vue'
import OverviewView from './views/OverviewView.vue'
import PluginHostView from './views/PluginHostView.vue'
import PluginsView from './views/PluginsView.vue'
import PluginStudioView from './views/PluginStudioView.vue'
import ResetPasswordView from './views/ResetPasswordView.vue'
import SignupView from './views/SignupView.vue'
import VerifyEmailView from './views/VerifyEmailView.vue'

const router = createRouter({
  history: createWebHistory(),
  scrollBehavior: (to) => {
    if (to.hash) {
      return { el: to.hash, top: 88, behavior: 'smooth' }
    }
    return { top: 0 }
  },
  routes: [
    { path: '/', redirect: '/dashboard' },
    { path: '/login', name: 'login', component: LoginView, meta: { guestOnly: true } },
    { path: '/signup', name: 'signup', component: SignupView, meta: { guestOnly: true } },
    { path: '/verify-email', name: 'verify-email', component: VerifyEmailView },
    { path: '/forgot-password', name: 'forgot-password', component: ForgotPasswordView, meta: { guestOnly: true } },
    { path: '/reset-password', name: 'reset-password', component: ResetPasswordView },
    { path: '/onboarding', name: 'onboarding', component: OnboardingView, meta: { requiresAuth: true } },
    { path: '/dashboard', name: 'dashboard', component: OverviewView, meta: { requiresAuth: true } },
    { path: '/devices', name: 'devices', component: DevicesView, meta: { requiresAuth: true } },
    { path: '/messages', name: 'messages', component: MessagesView, meta: { requiresAuth: true } },
    { path: '/api-keys', name: 'api-keys', component: ApiKeysView, meta: { requiresAuth: true } },
    { path: '/plugins', name: 'plugins', component: PluginsView, meta: { requiresAuth: true } },
    {
      path: '/plugins/studio/:id?',
      name: 'plugin-studio',
      component: PluginStudioView,
      meta: { requiresAuth: true },
    },
    {
      path: '/plugins/:pluginId/:page?',
      name: 'plugin',
      component: PluginHostView,
      meta: { requiresAuth: true },
    },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.beforeEach(async (to) => {
  await Promise.all([ensureSession(), ensureInstance()])

  if (to.name === 'signup' && !instanceState.signupOpen) {
    return { name: 'login', query: { closed: '1' } }
  }

  if (to.meta.requiresAuth && !sessionState.user) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }

  if (to.meta.guestOnly && sessionState.user) {
    return { name: 'dashboard' }
  }

  if (to.meta.requiresAuth && sessionState.user) {
    await ensurePlugins()
  }

  return true
})

export default router
