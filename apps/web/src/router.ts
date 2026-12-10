import { createRouter, createWebHistory } from 'vue-router'

import { ensureSession, sessionState } from './services/session'
import ApiKeysView from './views/ApiKeysView.vue'
import DevicesView from './views/DevicesView.vue'
import DocsView from './views/DocsView.vue'
import DownloadView from './views/DownloadView.vue'
import ForgotPasswordView from './views/ForgotPasswordView.vue'
import LandingView from './views/LandingView.vue'
import LegalView from './views/LegalView.vue'
import LoginView from './views/LoginView.vue'
import MessagesView from './views/MessagesView.vue'
import OnboardingView from './views/OnboardingView.vue'
import OverviewView from './views/OverviewView.vue'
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
    { path: '/', name: 'home', component: LandingView },
    { path: '/docs', name: 'docs', component: DocsView },
    { path: '/docs/:slug', name: 'doc-page', component: DocsView },
    { path: '/privacy', name: 'privacy', component: LegalView, props: { page: 'privacy' } },
    { path: '/terms', name: 'terms', component: LegalView, props: { page: 'terms' } },
    { path: '/download', name: 'download', component: DownloadView },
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
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.beforeEach(async (to) => {
  await ensureSession()

  if (to.meta.requiresAuth && !sessionState.user) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }

  if (to.meta.guestOnly && sessionState.user) {
    return { name: 'dashboard' }
  }

  return true
})

export default router
