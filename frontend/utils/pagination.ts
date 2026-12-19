import type { PagerEntry } from '~/types/ui'

export const PAGE_ELLIPSIS = '\u2026'

export interface PaginatedResult<T> {
  items: T[]
  page: number
  perPage: number
  total: number
  numPages: number
  hasPrevious: boolean
  hasNext: boolean
  previousPage: number | null
  nextPage: number | null
  pageRange: PagerEntry[]
}

/**
 * Django's Paginator.get_page(): a non-integer (or absent) number means
 * page 1, an out-of-range number (including 0 and negatives) means the
 * last page. Query params that repeat keep the last value, like QueryDict.
 */
export function resolvePageNumber(raw: unknown, numPages: number): number {
  const value = Array.isArray(raw) ? raw[raw.length - 1] : raw
  if (value === undefined || value === null) return 1
  const text = String(value).trim()
  if (!/^[+-]?\d+$/.test(text)) return 1
  let page = Number.parseInt(text, 10)
  if (!Number.isFinite(page)) return 1
  if (page < 1) page = numPages
  if (page > numPages) page = numPages
  return Math.max(1, page)
}

/** Port of Paginator.get_elided_page_range(number, on_each_side=1, on_ends=1). */
export function elidedPageRange(
  current: number,
  numPages: number,
  onEachSide = 1,
  onEnds = 1,
): PagerEntry[] {
  const pages: PagerEntry[] = []
  if (numPages <= (onEachSide + onEnds) * 2) {
    for (let i = 1; i <= numPages; i++) pages.push(i)
    return pages
  }
  if (current > 1 + onEachSide + onEnds + 1) {
    for (let i = 1; i <= onEnds; i++) pages.push(i)
    pages.push(PAGE_ELLIPSIS)
    for (let i = current - onEachSide; i <= current; i++) pages.push(i)
  } else {
    for (let i = 1; i <= current; i++) pages.push(i)
  }
  if (current < numPages - onEachSide - onEnds - 1) {
    for (let i = current + 1; i <= current + onEachSide; i++) pages.push(i)
    pages.push(PAGE_ELLIPSIS)
    for (let i = numPages - onEnds + 1; i <= numPages; i++) pages.push(i)
  } else {
    for (let i = current + 1; i <= numPages; i++) pages.push(i)
  }
  return pages
}

export function paginate<T>(items: T[], rawPage: unknown, perPage: number): PaginatedResult<T> {
  const total = items.length
  const numPages = Math.max(1, Math.ceil(total / perPage))
  const page = resolvePageNumber(rawPage, numPages)
  const start = (page - 1) * perPage
  return {
    items: items.slice(start, start + perPage),
    page,
    perPage,
    total,
    numPages,
    hasPrevious: page > 1,
    hasNext: page < numPages,
    previousPage: page > 1 ? page - 1 : null,
    nextPage: page < numPages ? page + 1 : null,
    pageRange: elidedPageRange(page, numPages),
  }
}
