import type { ContentData } from '../types/content'

export interface RedirectRule {
  from: string
  to: string
}

/** Every product in a category, in content order. */
export function productsOfCategory(content: Pick<ContentData, 'products'>, categoryId: number | string) {
  return content.products.filter((product) => String(product.category) === String(categoryId))
}

export function productUrl(slug: string): string {
  return `/product/${slug}/`
}

export function categoryUrl(slug: string): string {
  return `/category/${slug}/`
}

export function serviceUrl(slug: string): string {
  return `/services/${slug}/`
}

/** Categories with exactly one product redirect (legacy 301) to that product. */
export function singleProductCategories(content: ContentData) {
  return content.categories
    .map((category) => ({ category, products: productsOfCategory(content, category.id) }))
    .filter((entry) => entry.products.length === 1)
}

export function redirectRules(content: ContentData): RedirectRule[] {
  const rules: RedirectRule[] = []
  for (const { category, products } of singleProductCategories(content)) {
    const target = productUrl(products[0]!.slug)
    rules.push({ from: categoryUrl(category.slug), to: target })
    rules.push({ from: `/category/${category.slug}`, to: target })
  }
  return rules
}

/** Routes that nuxi generate must write as static HTML. */
export function pageRoutes(content: ContentData): string[] {
  const routes = [
    '/',
    '/catalog/',
    '/about/',
    '/about/certificates/',
    '/contacts/',
    '/delivery/',
    '/complete_projects/',
    '/services/',
    '/404',
  ]
  for (const category of content.categories) {
    // Single-product categories are HTTP 301 redirects (Nginx in production,
    // Nitro route rules locally) and are therefore not generated as pages.
    if (productsOfCategory(content, category.id).length === 1) continue
    routes.push(categoryUrl(category.slug))
  }
  for (const product of content.products) routes.push(productUrl(product.slug))
  for (const service of content.services) routes.push(serviceUrl(service.slug))
  return Array.from(new Set(routes))
}