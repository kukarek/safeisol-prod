/** Content schema shared by the build-time loader and the Vue app. */

export interface ProductImage {
  src: string
  alt?: string
  type?: string
  thumbnail?: string
  [key: string]: unknown
}

export interface ProductTable {
  header?: string
  columns?: string[]
  rows?: string[][]
  [key: string]: unknown
}

export interface ProductDocument {
  src: string
  name?: string
  format?: string
  size?: string
  [key: string]: unknown
}

export type ContentBlockValue = string | { title?: string; values?: string[] }

export interface ContentBlock {
  type?: string
  value?: ContentBlockValue
  alt?: string
  [key: string]: unknown
}

export interface ProductContent {
  title?: string
  images?: ProductImage[]
  tables?: ProductTable[]
  documents?: ProductDocument[]
  brief_desc?: string
  description?: ContentBlock[]
  [key: string]: unknown
}

export interface Product {
  id: number | string
  title: string
  slug: string
  category?: number | string | null
  keywords?: string | null
  description?: string | null
  content: ProductContent
}

export interface Category {
  id: number | string
  title: string
  slug: string
}

export interface Service {
  id: number | string
  name: string
  slug: string
  content?: ContentBlock[]
}

export interface Project {
  id: number | string
  name: string
  image_path: string
}

export interface Certificate {
  id: number | string
  title: string
  /** Build-derived intrinsic size (the files may be WebP under a .jpg name). */
  width?: number
  height?: number
}

export interface ContentData {
  categories: Category[]
  products: Product[]
  services: Service[]
  projects: Project[]
  certificates: Certificate[]
  /** Relative paths (below main/media) of every .webp file present at build time. */
  webp: string[]
}