import { defineConfig } from 'astro/config'
import starlight from '@astrojs/starlight'
import sitemap from '@astrojs/sitemap'

export const SITE_URL = 'https://txtflow.carlodflores.me'
export const GITLAB_URL = 'https://gitlab.com/twoeight/txtflow'

export default defineConfig({
  site: SITE_URL,
  integrations: [
    starlight({
      title: 'TxtFlow',
      description:
        'Self-hosted SMS gateway for Android. Turn a phone and its SIM into an SMS API, managed from a clean web dashboard.',
      logo: {
        src: './src/assets/logo.svg',
        alt: 'TxtFlow',
      },
      favicon: '/favicon.svg',
      titleDelimiter: '·',
      social: [
        {
          icon: 'gitlab',
          label: 'GitLab',
          href: GITLAB_URL,
        },
      ],
      editLink: {
        baseUrl: `${GITLAB_URL}/-/edit/main/apps/site/`,
      },
      customCss: ['./src/styles/starlight.css'],
      disable404Route: true,
      head: [
        { tag: 'meta', attrs: { property: 'og:type', content: 'website' } },
        { tag: 'meta', attrs: { property: 'og:site_name', content: 'TxtFlow' } },
        { tag: 'meta', attrs: { name: 'twitter:card', content: 'summary_large_image' } },
      ],
      sidebar: [
        { label: 'Home', link: '/' },
        { label: 'Android app', link: '/download/' },
        {
          label: 'Start here',
          items: [
            { label: 'Introduction', link: '/docs/' },
            { label: 'Self-hosting quickstart', link: '/docs/self-hosting/' },
            { label: 'Configuration', link: '/docs/configuration/' },
            { label: 'Operations', link: '/docs/operations/' },
          ],
        },
        {
          label: 'Using TxtFlow',
          items: [
            { label: 'First message', link: '/docs/getting-started/' },
            { label: 'Web dashboard', link: '/docs/dashboard/' },
            { label: 'Plugins', link: '/docs/plugins/' },
            { label: 'Devices', link: '/docs/devices/' },
            { label: 'Messages', link: '/docs/messages/' },
          ],
        },
        {
          label: 'Android gateway',
          items: [
            { label: 'Install and pair', link: '/docs/android-app/' },
            { label: 'Provider integration', link: '/docs/provider-integration/' },
            { label: 'Build from source', link: '/docs/build-gateway/' },
          ],
        },
        {
          label: 'Developers',
          items: [
            { label: 'Public API', link: '/docs/api/' },
            { label: 'Device protocol', link: '/docs/device-protocol/' },
            { label: 'Security model', link: '/docs/security/' },
            { label: 'Build with TxtFlow', link: '/docs/build-with-txtflow/' },
            { label: 'AI-assisted integration', link: '/docs/ai-assisted-integration/' },
            { label: 'Integration recipes', link: '/docs/integration-recipes/' },
          ],
        },
        {
          label: 'Help',
          items: [
            { label: 'Troubleshooting', link: '/docs/troubleshooting/' },
            { label: 'FAQ', link: '/docs/faq/' },
            { label: 'License and project', link: '/docs/license/' },
          ],
        },
      ],
    }),
    sitemap(),
  ],
})
