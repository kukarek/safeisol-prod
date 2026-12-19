export const MEDIA_BASE = '/static/main/media/'
export const THUMBNAIL_BASE = '/static/main/media/thumbnails/'
export const DOCUMENT_BASE = '/static/main/documents/'
export const CERTIFICATE_BASE = '/static/main/media/certificates/'
export const PROJECT_THUMBNAIL_BASE = '/static/main/media/thumbnails/complete projects/'
export const PROJECT_FULL_BASE = '/static/main/media/complete projects/'

export function mediaUrl(path: string): string {
  return MEDIA_BASE + (path || '')
}

export function thumbnailUrl(path: string): string {
  return THUMBNAIL_BASE + (path || '')
}

export function documentUrl(path: string): string {
  return DOCUMENT_BASE + (path || '')
}

export function certificateUrl(title: string): string {
  return CERTIFICATE_BASE + (title || '')
}

export function projectThumbnailUrl(imagePath: string): string {
  return PROJECT_THUMBNAIL_BASE + (imagePath || '')
}

/**
 * Port of the legacy `webp` template filter: use a sibling .webp only when
 * it actually exists in the copied static tree (listed at build time),
 * otherwise keep the original path. Only .png paths are considered, exactly
 * like the legacy filter.
 */
export function toWebpPath(path: string, webpFiles: string[]): string {
  if (!path || typeof path !== 'string') return path
  const lower = path.toLowerCase()
  if (lower.endsWith('.webp')) return path
  if (!lower.endsWith('.png')) return path
  const candidate = path.slice(0, -4) + '.webp'
  return Array.isArray(webpFiles) && webpFiles.includes(candidate) ? candidate : path
}
