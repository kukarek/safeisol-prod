/** Bump when any /css/pages bundle changes, so browsers refetch it. */
export const PAGE_CSS_VERSION = '20261219b'

export type PageCssKey =
  | 'home'
  | 'catalog'
  | 'category'
  | 'product'
  | 'about'
  | 'certificates'
  | 'contacts'
  | 'delivery'
  | 'complete-projects'
  | 'services'
  | 'service'
  | '404'

/** Normalise a route path (drop the trailing slash, keep the root). */
export function normalizeRoutePath(path: string): string {
  let value = path || '/'
  try {
    value = decodeURI(value)
  } catch {
    // keep the raw value
  }
  if (!value.startsWith('/')) value = '/' + value
  if (value.length > 1 && value.endsWith('/')) value = value.slice(0, -1)
  return value
}

/** Which legacy page stylesheet applies to a route. */
export function pageCssKeyForPath(path: string): PageCssKey {
  const p = normalizeRoutePath(path)
  if (p === '/') return 'home'
  if (p === '/catalog') return 'catalog'
  if (p.startsWith('/category/')) return 'category'
  if (p.startsWith('/product/')) return 'product'
  if (p === '/about') return 'about'
  if (p === '/about/certificates') return 'certificates'
  if (p === '/contacts') return 'contacts'
  if (p === '/delivery') return 'delivery'
  if (p === '/complete_projects') return 'complete-projects'
  if (p === '/services') return 'services'
  if (p.startsWith('/services/')) return 'service'
  return '404'
}