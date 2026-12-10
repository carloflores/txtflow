import introduction from './docs/introduction.md?raw'
import gettingStarted from './docs/getting-started.md?raw'
import androidApp from './docs/android-app.md?raw'
import dashboard from './docs/dashboard.md?raw'
import devices from './docs/devices.md?raw'
import messages from './docs/messages.md?raw'
import api from './docs/api.md?raw'
import deviceProtocol from './docs/device-protocol.md?raw'
import security from './docs/security.md?raw'
import buildWithTxtflow from './docs/build-with-txtflow.md?raw'
import aiAssistedIntegration from './docs/ai-assisted-integration.md?raw'
import integrationRecipes from './docs/integration-recipes.md?raw'
import troubleshooting from './docs/troubleshooting.md?raw'
import faq from './docs/faq.md?raw'
import roadmap from './docs/roadmap.md?raw'

export type DocGroup = 'Start here' | 'Using TxtFlow' | 'Developers' | 'Guides' | 'Help'

export type DocPage = {
  slug: string
  title: string
  description: string
  group: DocGroup
  content: string
}

export const docPages: DocPage[] = [
  {
    slug: 'introduction',
    title: 'Introduction',
    description: 'What TxtFlow is, how the pieces fit together, and what you can do today.',
    group: 'Start here',
    content: introduction,
  },
  {
    slug: 'getting-started',
    title: 'Getting Started',
    description: 'Create an account, install the gateway, pair a phone, and send your first SMS.',
    group: 'Start here',
    content: gettingStarted,
  },
  {
    slug: 'android-app',
    title: 'Android App',
    description: 'Install, pair, permissions, background behavior, updates, and removal.',
    group: 'Start here',
    content: androidApp,
  },
  {
    slug: 'dashboard',
    title: 'Web Dashboard',
    description: 'A tour of the overview, devices, messages, API keys, and onboarding screens.',
    group: 'Using TxtFlow',
    content: dashboard,
  },
  {
    slug: 'devices',
    title: 'Devices',
    description: 'Gateway health, polling, SIM selection, configuration, and device lifecycle.',
    group: 'Using TxtFlow',
    content: devices,
  },
  {
    slug: 'messages',
    title: 'Messages',
    description: 'Compose, queue, delivery states, retries, inbound SMS, and best practices.',
    group: 'Using TxtFlow',
    content: messages,
  },
  {
    slug: 'api',
    title: 'Public API',
    description: 'API keys, sending messages, reading status, errors, rate limits, and examples.',
    group: 'Developers',
    content: api,
  },
  {
    slug: 'device-protocol',
    title: 'Device Protocol',
    description: 'Build a custom gateway client against the same device API the Android app uses.',
    group: 'Developers',
    content: deviceProtocol,
  },
  {
    slug: 'security',
    title: 'Security',
    description: 'How accounts, sessions, device tokens, API keys, and tenant isolation work.',
    group: 'Developers',
    content: security,
  },
  {
    slug: 'build-with-txtflow',
    title: 'Build with TxtFlow',
    description: 'A guided path from API key to your first send, status tracking, and production checks.',
    group: 'Guides',
    content: buildWithTxtflow,
  },
  {
    slug: 'ai-assisted-integration',
    title: 'AI-Assisted Integration',
    description: 'A copy-ready prompt that lets Claude or another coding assistant integrate TxtFlow safely.',
    group: 'Guides',
    content: aiAssistedIntegration,
  },
  {
    slug: 'integration-recipes',
    title: 'Integration Recipes',
    description: 'Practical patterns for OTPs, reminders, alerts, delivery tracking, and idempotency.',
    group: 'Guides',
    content: integrationRecipes,
  },
  {
    slug: 'troubleshooting',
    title: 'Troubleshooting',
    description: 'Fast answers for connection, pairing, permissions, delivery, and API issues.',
    group: 'Help',
    content: troubleshooting,
  },
  {
    slug: 'faq',
    title: 'FAQ',
    description: 'Direct answers to the questions people ask before using TxtFlow.',
    group: 'Help',
    content: faq,
  },
  {
    slug: 'roadmap',
    title: 'Roadmap',
    description: 'What exists today, what is being built, and what is intentionally out of scope.',
    group: 'Help',
    content: roadmap,
  },
]

export const docGroups: DocGroup[] = ['Start here', 'Using TxtFlow', 'Developers', 'Guides', 'Help']

export function docBySlug(slug: string) {
  return docPages.find((page) => page.slug === slug) ?? docPages[0]
}

export function docHref(slug: string) {
  return slug === 'introduction' ? '/docs' : `/docs/${slug}`
}

export function docsForGroup(group: DocGroup) {
  return docPages.filter((page) => page.group === group)
}
