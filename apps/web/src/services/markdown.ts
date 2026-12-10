import DOMPurify from 'dompurify'
import { marked } from 'marked'

export type DocHeading = {
  id: string
  text: string
  level: number
}

export function slugify(value: string) {
  return value
    .toLowerCase()
    .normalize('NFKD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 80)
}

function decodeEntities(value: string) {
  return value
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/&#x27;/g, "'")
    .replace(/&nbsp;/g, ' ')
}

function plainText(value: string) {
  return decodeEntities(value.replace(/<[^>]+>/g, '')).trim()
}

export function renderMarkdown(markdown: string): { html: string; headings: DocHeading[] } {
  const headings: DocHeading[] = []
  let html = marked.parse(markdown, { gfm: true, breaks: false }) as string

  html = html.replace(/<h([23])>([\s\S]*?)<\/h\1>/g, (_, level: string, inner: string) => {
    const text = plainText(inner)
    const id = slugify(text)
    headings.push({ id, text, level: Number(level) })
    return `<h${level} id="${id}">${inner}</h${level}>`
  })

  // Documentation is repository-authored, but sanitize anyway. This is the
  // second line of defense if content is ever generated or contributed.
  html = DOMPurify.sanitize(html, {
    USE_PROFILES: { html: true },
    FORBID_TAGS: ['style', 'form', 'textarea', 'select', 'option', 'iframe', 'object', 'embed', 'link', 'meta', 'base'],
    FORBID_ATTR: ['style'],
    ALLOW_DATA_ATTR: false,
  })

  return { html, headings }
}

export function stripMarkdown(markdown: string) {
  return markdown
    .replace(/```[\s\S]*?```/g, ' ')
    .replace(/`[^`]*`/g, ' ')
    .replace(/!\[[^\]]*\]\([^)]*\)/g, ' ')
    .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
    .replace(/^#{1,6}\s+/gm, ' ')
    .replace(/[>*_~|]/g, ' ')
    .replace(/<[^>]+>/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
}

export function makeSnippet(content: string, query: string, length = 150) {
  const plain = stripMarkdown(content)
  const index = plain.toLowerCase().indexOf(query.toLowerCase())
  if (index < 0) {
    return plain.slice(0, length) + (plain.length > length ? '…' : '')
  }
  const start = Math.max(0, index - 45)
  const end = Math.min(plain.length, index + query.length + length - 45)
  return `${start > 0 ? '…' : ''}${plain.slice(start, end)}${end < plain.length ? '…' : ''}`
}
