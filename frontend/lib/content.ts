/**
 * Build-time content loader.
 *
 * Reads the versioned JSON in <repo>/content at build/dev-server start.
 * The same loader feeds the virtual:content module used by the Vue app,
 * the prerender route list and the generated sitemap/robots/llms files.
 * It never invents content: a missing file yields an empty list (and a
 * build warning) so the rest of the site can still be generated.
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import type {
  Category,
  Certificate,
  ContentData,
  Product,
  Project,
  Service,
} from '../types/content'

const here = path.dirname(fileURLToPath(import.meta.url))

function findFrontendRoot(): string {
  const candidates = [
    path.resolve(here, '..'),
    process.cwd(),
    path.resolve(process.cwd(), 'frontend'),
  ]
  for (const candidate of candidates) {
    if (fs.existsSync(path.join(candidate, 'nuxt.config.ts'))) return candidate
  }
  return path.resolve(here, '..')
}

export const FRONTEND_ROOT = findFrontendRoot()
export const REPO_ROOT = path.resolve(FRONTEND_ROOT, '..')
export const CONTENT_DIR = path.join(REPO_ROOT, 'content')
export const PUBLIC_DIR = path.join(FRONTEND_ROOT, 'public')
export const MEDIA_DIR = path.join(PUBLIC_DIR, 'static', 'main', 'media')

const CONTENT_FILES = ['categories', 'products', 'services', 'projects', 'certificates'] as const

function readArray<T>(name: (typeof CONTENT_FILES)[number]): T[] {
  const file = path.join(CONTENT_DIR, `${name}.json`)
  if (!fs.existsSync(file)) {
    console.warn(`[content] ${file} is missing — using an empty list`)
    return []
  }
  let parsed: unknown
  try {
    parsed = JSON.parse(fs.readFileSync(file, 'utf8'))
  } catch (error) {
    throw new Error(`[content] ${file} is not valid JSON: ${(error as Error).message}`)
  }
  if (!Array.isArray(parsed)) {
    throw new Error(`[content] ${file} must contain a top-level array`)
  }
  return parsed as T[]
}

/** Recursively list every .webp below main/media, relative to that folder. */
export function listWebpFiles(dir: string = MEDIA_DIR): string[] {
  const result: string[] = []
  if (!fs.existsSync(dir)) return result
  const walk = (current: string, prefix: string) => {
    for (const entry of fs.readdirSync(current, { withFileTypes: true })) {
      const rel = prefix ? `${prefix}/${entry.name}` : entry.name
      const full = path.join(current, entry.name)
      if (entry.isDirectory()) walk(full, rel)
      else if (entry.isFile() && entry.name.toLowerCase().endsWith('.webp')) result.push(rel)
    }
  }
  walk(dir, '')
  return result.sort()
}

/**
 * Minimal intrinsic-dimension reader for the certificate files. They are
 * WebP images served under legacy .jpg names (plus JPEG/PNG support for
 * future content), so the format is detected from magic bytes rather than
 * the extension. Used only to emit width/height attributes that reserve
 * layout space before images load (prevents scroll clamping / CLS).
 */
export function readImageDimensions(file: string): { width: number; height: number } | null {
  let buffer: Buffer
  try {
    buffer = fs.readFileSync(file)
  } catch {
    return null
  }
  if (buffer.length >= 24 && buffer[0] === 0x89 && buffer[1] === 0x50 && buffer[2] === 0x4e && buffer[3] === 0x47) {
    return { width: buffer.readUInt32BE(16), height: buffer.readUInt32BE(20) }
  }
  if (buffer.length >= 4 && buffer[0] === 0xff && buffer[1] === 0xd8) {
    let offset = 2
    while (offset + 3 < buffer.length) {
      if (buffer[offset] !== 0xff) {
        offset += 1
        continue
      }
      const marker = buffer[offset + 1]!
      if (marker === 0xff) {
        offset += 1
        continue
      }
      offset += 2
      if (marker === 0xd8 || marker === 0x01 || (marker >= 0xd0 && marker <= 0xd7)) continue
      if (marker === 0xd9 || marker === 0xda) break
      if (offset + 2 > buffer.length) break
      const length = buffer.readUInt16BE(offset)
      if (length < 2) break
      const isSof =
        (marker >= 0xc0 && marker <= 0xc3) ||
        (marker >= 0xc5 && marker <= 0xc7) ||
        (marker >= 0xc9 && marker <= 0xcb) ||
        (marker >= 0xcd && marker <= 0xcf)
      if (isSof && offset + 7 <= buffer.length) {
        return { height: buffer.readUInt16BE(offset + 3), width: buffer.readUInt16BE(offset + 5) }
      }
      offset += length
    }
    return null
  }
  if (buffer.length >= 30 && buffer.toString('latin1', 0, 4) === 'RIFF' && buffer.toString('latin1', 8, 12) === 'WEBP') {
    const chunk = buffer.toString('latin1', 12, 16)
    if (chunk === 'VP8 ') {
      if (buffer[23] !== 0x9d || buffer[24] !== 0x01 || buffer[25] !== 0x2a) return null
      return { width: buffer.readUInt16LE(26) & 0x3fff, height: buffer.readUInt16LE(28) & 0x3fff }
    }
    if (chunk === 'VP8L') {
      if (buffer[20] !== 0x2f) return null
      const bits = buffer.readUInt32LE(21)
      return { width: (bits & 0x3fff) + 1, height: ((bits >> 14) & 0x3fff) + 1 }
    }
    if (chunk === 'VP8X') {
      return {
        width: 1 + buffer[24]! + (buffer[25]! << 8) + (buffer[26]! << 16),
        height: 1 + buffer[27]! + (buffer[28]! << 8) + (buffer[29]! << 16),
      }
    }
  }
  return null
}

export function loadContent(): ContentData {
  const categories = readArray<Category>('categories').filter(
    (category) => category && category.slug && category.id !== undefined && category.id !== null,
  )
  const products = readArray<Product>('products')
    .filter((product) => product && product.slug)
    .map((product) => ({
      ...product,
      content: product.content && typeof product.content === 'object' ? product.content : {},
    }))
  const services = readArray<Service>('services').filter((service) => service && service.slug)
  const projects = readArray<Project>('projects').filter((project) => project && project.image_path)
  const certificates = readArray<Certificate>('certificates')
    .filter((certificate) => certificate && certificate.title)
    .map((certificate) => {
      const size = readImageDimensions(path.join(MEDIA_DIR, 'certificates', certificate.title))
      return size ? { ...certificate, width: size.width, height: size.height } : certificate
    })
  return {
    categories,
    products,
    services,
    projects,
    certificates,
    webp: listWebpFiles(),
  }
}