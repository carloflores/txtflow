const fallback = import.meta.env.DEV
  ? 'http://localhost:4321'
  : 'https://txtflow.carlodflores.me'

export const siteUrl = (import.meta.env.VITE_SITE_URL || fallback).replace(/\/+$/, '')

export function siteLink(path: string) {
  return `${siteUrl}${path.startsWith('/') ? path : `/${path}`}`
}
