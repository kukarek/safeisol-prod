import fs from 'node:fs'
import path from 'node:path'
import type { ContentData } from '../types/content'
import { PUBLIC_DIR } from './content'
import { categoryUrl, productUrl, productsOfCategory, serviceUrl } from './routes'

export const SITE_URL = 'https://safeisol.ru'

function xmlEscape(value: string): string {
  return value
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&apos;')
}

interface SitemapEntry {
  path: string
  changefreq: string
  priority: string
}

/** Mirrors main/sitemaps.py (changefreq/priority per section). */
function sitemapEntries(content: ContentData): SitemapEntry[] {
  const entries: SitemapEntry[] = []

  for (const product of content.products) {
    entries.push({ path: productUrl(product.slug), changefreq: 'weekly', priority: '0.9' })
  }
  for (const category of content.categories) {
    // Categories that contain exactly one product 301-redirect to the product
    // page and must not be advertised to search engines.
    if (productsOfCategory(content, category.id).length === 1) continue
    entries.push({ path: categoryUrl(category.slug), changefreq: 'weekly', priority: '0.7' })
  }
  for (const service of content.services) {
    entries.push({ path: serviceUrl(service.slug), changefreq: 'monthly', priority: '0.8' })
  }

  const staticPages: Array<[string, string]> = [
    ['/', '1.0'],
    ['/catalog/', '0.9'],
    ['/services/', '0.8'],
    ['/about/', '0.6'],
    ['/about/certificates/', '0.5'],
    ['/contacts/', '0.5'],
    ['/delivery/', '0.5'],
    ['/complete_projects/', '0.5'],
  ]
  for (const [pagePath, priority] of staticPages) {
    entries.push({ path: pagePath, changefreq: 'monthly', priority })
  }
  return entries
}

export function buildSitemapXml(content: ContentData): string {
  const urls = sitemapEntries(content)
    .map(
      (entry) =>
        `  <url>\n    <loc>${xmlEscape(SITE_URL + entry.path)}</loc>\n    <changefreq>${entry.changefreq}</changefreq>\n    <priority>${entry.priority}</priority>\n  </url>`,
    )
    .join('\n')
  return `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls}\n</urlset>\n`
}

/** Same directives/semantics as main/views/robots.py, with the production host. */
export function buildRobotsTxt(): string {
  const content = [
    'User-agent: *',
    'Disallow: /admin/',
    'Disallow: /api/',
    'Disallow: /form/',
    'Disallow: /media/',
    'Allow: /static/main/css/',
    'Allow: /static/main/js/',
    'Allow: /static/main/media/',
    'Allow: /static/main/documents/',
    'Allow: /',
    `Host: ${SITE_URL}`,
    '',
    '# Yandex-specific directives',
    'User-agent: Yandex',
    'Disallow: /admin/',
    'Disallow: /api/',
    'Disallow: /form/',
    'Disallow: /media/',
    'Clean-param: utm_source&utm_medium&utm_campaign&utm_content&utm_term',
    'Clean-param: yclid&gclid&fbclid',
    '',
    `Sitemap: ${SITE_URL}/sitemap.xml`,
  ]
  return content.join('\n')
}

/** Same text as main/views/llms.py, with the production host. */
export function buildLlmsTxt(): string {
  const baseUrl = SITE_URL
  const content = `# SAFEISOL

> Производство съёмной теплоизоляции (термочехлов) для промышленного оборудования.

## О компании

Компания SAFEISOL специализируется на производстве съёмных теплоизоляционных чехлов (термочехлов) для трубопроводной арматуры, оборудования и промышленных объектов. Продукция обеспечивает энергосбережение, защиту персонала от ожогов и снижение теплопотерь.

## Разделы сайта

- [Главная](${baseUrl}/)
- [Каталог продукции](${baseUrl}/catalog/)
- [О компании](${baseUrl}/about/)
- [Сертификаты](${baseUrl}/about/certificates/)
- [Доставка](${baseUrl}/delivery/)
- [Реализованные проекты](${baseUrl}/complete_projects/)
- [Услуги](${baseUrl}/services/)
- [Контакты](${baseUrl}/contacts/)

## Контакты

- Телефон: +7 (499) 403-17-52
- Email: info@safeisol.ru
- Сайт: ${baseUrl}`
  return content.trim()
}

function writeIfChanged(file: string, data: string) {
  const existing = fs.existsSync(file) ? fs.readFileSync(file, 'utf8') : null
  if (existing !== data) fs.writeFileSync(file, data, 'utf8')
}

/**
 * Writes /sitemap.xml, /robots.txt and /llms.txt into the Nuxt public dir
 * so they are served in dev/preview and copied into the static output.
 * Called from nuxt.config.ts on every dev/build/generate start.
 */
export function writeSeoFiles(content: ContentData): void {
  fs.mkdirSync(PUBLIC_DIR, { recursive: true })
  writeIfChanged(path.join(PUBLIC_DIR, 'sitemap.xml'), buildSitemapXml(content))
  writeIfChanged(path.join(PUBLIC_DIR, 'robots.txt'), buildRobotsTxt())
  writeIfChanged(path.join(PUBLIC_DIR, 'llms.txt'), buildLlmsTxt())
}
