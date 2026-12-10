<script setup lang="ts">
import { ArrowUp, Mail } from '@lucide/vue'
import { computed, watch } from 'vue'
import { useRouter } from 'vue-router'

import PublicShell from '../components/PublicShell.vue'
import privacyContent from '../content/legal/privacy.md?raw'
import termsContent from '../content/legal/terms.md?raw'
import { renderMarkdown } from '../services/markdown'

const props = defineProps<{
  page: 'privacy' | 'terms'
}>()

const router = useRouter()

const content = computed(() => (props.page === 'privacy' ? privacyContent : termsContent))
const title = computed(() => (props.page === 'privacy' ? 'Privacy Policy' : 'Terms of Use'))
const description = computed(() =>
  props.page === 'privacy'
    ? 'How TxtFlow collects, uses, stores, and protects account, device, and message information.'
    : 'The rules for using TxtFlow, including SMS consent, acceptable use, API limits, and liability.',
)
const rendered = computed(() => renderMarkdown(content.value))

watch(
  () => props.page,
  () => {
    window.scrollTo({ top: 0, behavior: 'auto' })
    document.title = `${title.value} — TxtFlow`
    const meta = document.querySelector('meta[name="description"]')
    if (meta) meta.setAttribute('content', description.value)
  },
  { immediate: true },
)

function scrollToHeading(id: string) {
  const element = document.getElementById(id)
  if (element) element.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

function handleArticleClick(event: MouseEvent) {
  const target = event.target as HTMLElement | null
  const anchor = target?.closest('a')
  if (!anchor) return
  const href = anchor.getAttribute('href')
  if (!href) return
  if (href.startsWith('#')) {
    event.preventDefault()
    scrollToHeading(href.slice(1))
    return
  }
  if (href.startsWith('/')) {
    event.preventDefault()
    router.push(href)
  }
}
</script>

<template>
  <PublicShell>
    <section id="top" class="legal-hero">
      <div class="legal-hero-inner">
        <p class="eyebrow">Legal</p>
        <h1>{{ title }}</h1>
        <p class="legal-lede">{{ description }}</p>
        <p class="legal-updated">Last updated December 11, 2026</p>
      </div>
    </section>

    <section class="legal-section">
      <div class="legal-layout">
        <article class="legal-article">
          <div class="legal-prose" v-html="rendered.html" @click="handleArticleClick" />
          <div class="legal-contact">
            <Mail :size="18" />
            <div>
              <strong>Questions about this page?</strong>
              <p>
                Email
                <a :href="`mailto:${page === 'privacy' ? 'privacy' : 'legal'}@txtflow.app`">
                  {{ page === 'privacy' ? 'privacy' : 'legal' }}@txtflow.app
                </a>
                and we will respond as soon as we can.
              </p>
            </div>
          </div>
        </article>

        <aside class="legal-toc" aria-label="On this page">
          <p>On this page</p>
          <button
            v-for="heading in rendered.headings"
            :key="heading.id"
            type="button"
            :class="['legal-toc-link', heading.level === 3 && 'is-sub']"
            @click="scrollToHeading(heading.id)"
          >
            {{ heading.text }}
          </button>
          <button class="legal-top-link" type="button" @click="scrollToHeading('top')">
            <ArrowUp :size="13" />
            Back to top
          </button>
        </aside>
      </div>
    </section>
  </PublicShell>
</template>
