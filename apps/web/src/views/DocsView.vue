<script setup lang="ts">
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  ChevronRight,
  Menu,
  Search,
  X,
} from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import {
  docBySlug,
  docGroups,
  docHref,
  docPages,
  docsForGroup,
} from '../content/docs'
import { makeSnippet, renderMarkdown, stripMarkdown } from '../services/markdown'
import { sessionState } from '../services/session'

const route = useRoute()
const router = useRouter()
const mobileNavOpen = ref(false)
const searchQuery = ref('')

const currentSlug = computed(() => (route.params.slug as string) || 'introduction')
const page = computed(() => docBySlug(currentSlug.value))
const rendered = computed(() => renderMarkdown(page.value.content))
const currentIndex = computed(() => docPages.findIndex((item) => item.slug === page.value.slug))
const previousPage = computed(() => (currentIndex.value > 0 ? docPages[currentIndex.value - 1] : null))
const nextPage = computed(() =>
  currentIndex.value >= 0 && currentIndex.value < docPages.length - 1
    ? docPages[currentIndex.value + 1]
    : null,
)
const actionRoute = computed(() => (sessionState.user ? '/dashboard' : '/signup'))
const actionLabel = computed(() => (sessionState.user ? 'Open dashboard' : 'Start free'))

const searchIndex = docPages.map((item) => ({
  page: item,
  text: `${item.title} ${item.description} ${stripMarkdown(item.content)}`.toLowerCase(),
}))

const searchResults = computed(() => {
  const query = searchQuery.value.trim().toLowerCase()
  if (query.length < 2) return []
  return searchIndex
    .filter((item) => item.text.includes(query))
    .slice(0, 6)
    .map((item) => ({
      page: item.page,
      href: docHref(item.page.slug),
      snippet: makeSnippet(item.page.content, query),
    }))
})

watch(
  () => page.value.slug,
  () => {
    mobileNavOpen.value = false
    searchQuery.value = ''
    window.scrollTo({ top: 0, behavior: 'auto' })
    document.title = `${page.value.title} — TxtFlow Docs`
    const meta = document.querySelector('meta[name="description"]')
    if (meta) meta.setAttribute('content', page.value.description)
  },
  { immediate: true },
)

function scrollToHeading(id: string) {
  const element = document.getElementById(id)
  if (!element) return
  element.scrollIntoView({ behavior: 'smooth', block: 'start' })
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

function closeSearch() {
  searchQuery.value = ''
  mobileNavOpen.value = false
}
</script>

<template>
  <div class="doc-shell">
    <header class="doc-header">
      <div class="doc-header-inner">
        <router-link class="doc-brand" to="/" aria-label="TxtFlow home">
          <span class="doc-brand-mark"><img src="/logo.svg" alt="" /></span>
          <span class="doc-brand-copy">
            <strong>TxtFlow</strong>
            <span>Documentation</span>
          </span>
        </router-link>

        <nav class="doc-header-nav" aria-label="Documentation navigation">
          <router-link to="/" class="doc-header-link">Home</router-link>
          <router-link to="/download" class="doc-header-link">Android app</router-link>
          <router-link to="/docs/api" class="doc-header-link">API</router-link>
          <router-link to="/docs/faq" class="doc-header-link">FAQ</router-link>
        </nav>

        <div class="doc-header-actions">
          <router-link v-if="!sessionState.user" class="doc-login-link" to="/login">Login</router-link>
          <router-link class="button primary doc-header-cta" :to="actionRoute">{{ actionLabel }}</router-link>
          <button
            class="doc-mobile-toggle"
            type="button"
            aria-label="Open documentation navigation"
            :aria-expanded="mobileNavOpen"
            @click="mobileNavOpen = !mobileNavOpen"
          >
            <X v-if="mobileNavOpen" :size="19" />
            <Menu v-else :size="19" />
          </button>
        </div>
      </div>
    </header>

    <div v-if="mobileNavOpen" class="doc-scrim" @click="mobileNavOpen = false" />

    <div class="doc-layout">
      <aside class="doc-sidebar" :class="{ 'is-open': mobileNavOpen }" aria-label="Docs sections">
        <div class="doc-sidebar-top">
          <span class="doc-sidebar-title"><BookOpen :size="15" /> Browse docs</span>
          <button class="doc-sidebar-close" type="button" aria-label="Close documentation navigation" @click="mobileNavOpen = false">
            <X :size="16" />
          </button>
        </div>

        <div class="doc-search-wrap">
          <label class="doc-search">
            <Search :size="15" />
            <input v-model="searchQuery" type="search" placeholder="Search the docs" aria-label="Search the docs" />
          </label>
          <div v-if="searchQuery.trim().length >= 2" class="doc-search-results">
            <router-link
              v-for="result in searchResults"
              :key="result.page.slug"
              :to="result.href"
              class="doc-search-result"
              @click="closeSearch"
            >
              <span class="doc-search-result-title">{{ result.page.title }}</span>
              <span class="doc-search-result-snippet">{{ result.snippet }}</span>
            </router-link>
            <p v-if="!searchResults.length" class="doc-search-empty">No matching pages. Try a different word.</p>
          </div>
        </div>

        <nav class="doc-nav">
          <div v-for="group in docGroups" :key="group" class="doc-nav-group">
            <p class="doc-nav-label">{{ group }}</p>
            <router-link
              v-for="item in docsForGroup(group)"
              :key="item.slug"
              :to="docHref(item.slug)"
              :class="['doc-nav-link', page.slug === item.slug && 'is-active']"
              @click="mobileNavOpen = false"
            >
              <span>{{ item.title }}</span>
              <ChevronRight :size="14" />
            </router-link>
          </div>
        </nav>

        <div class="doc-sidebar-help">
          <p class="doc-sidebar-help-title">Need a hand?</p>
          <p>Read the troubleshooting decision tree or contact support.</p>
          <router-link class="doc-sidebar-help-link" to="/docs/troubleshooting">
            Troubleshooting
            <ArrowRight :size="13" />
          </router-link>
          <a class="doc-sidebar-help-link" href="mailto:support@txtflow.app">
            support@txtflow.app
          </a>
        </div>

        <div class="doc-sidebar-legal">
          <router-link to="/privacy">Privacy Policy</router-link>
          <span>·</span>
          <router-link to="/terms">Terms of Use</router-link>
        </div>
      </aside>

      <main class="doc-main">
        <div class="doc-breadcrumb">
          <router-link to="/docs">Docs</router-link>
          <ChevronRight :size="13" />
          <span>{{ page.group }}</span>
          <ChevronRight :size="13" />
          <strong>{{ page.title }}</strong>
        </div>

        <article class="doc-article">
          <header class="doc-article-head">
            <p class="doc-eyebrow">{{ page.group }}</p>
            <h1>{{ page.title }}</h1>
            <p class="doc-lede">{{ page.description }}</p>
          </header>
          <div class="doc-prose" v-html="rendered.html" @click="handleArticleClick" />
        </article>

        <nav class="doc-pager" aria-label="Previous and next documentation">
          <router-link v-if="previousPage" class="doc-pager-card" :to="docHref(previousPage.slug)">
            <span><ArrowLeft :size="14" /> Previous</span>
            <strong>{{ previousPage.title }}</strong>
          </router-link>
          <span v-else />
          <router-link v-if="nextPage" class="doc-pager-card doc-pager-card--next" :to="docHref(nextPage.slug)">
            <span>Next <ArrowRight :size="14" /></span>
            <strong>{{ nextPage.title }}</strong>
          </router-link>
        </nav>
      </main>

      <aside v-if="rendered.headings.length" class="doc-toc" aria-label="On this page">
        <p class="doc-toc-title">On this page</p>
        <button
          v-for="heading in rendered.headings"
          :key="heading.id"
          type="button"
          :class="['doc-toc-link', heading.level === 3 && 'is-sub']"
          @click="scrollToHeading(heading.id)"
        >
          {{ heading.text }}
        </button>
      </aside>
    </div>

    <footer class="doc-footer">
      <div class="doc-footer-inner">
        <div>
          <router-link class="doc-footer-brand" to="/">
            <img src="/logo.svg" alt="" />
            TxtFlow Docs
          </router-link>
          <p>Turn your own Android phone into an SMS gateway.</p>
        </div>
        <nav class="doc-footer-links" aria-label="Footer">
          <router-link to="/">Home</router-link>
          <router-link to="/download">Android app</router-link>
          <router-link to="/docs/api">API</router-link>
          <router-link to="/privacy">Privacy</router-link>
          <router-link to="/terms">Terms</router-link>
          <a href="mailto:support@txtflow.app">Support</a>
        </nav>
      </div>
    </footer>
  </div>
</template>
