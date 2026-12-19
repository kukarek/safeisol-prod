import type { ContentBlock } from '~/types/content'

/**
 * Port of main/content.py:group_content_blocks.
 * A paragraph ending with a single ":" directly before a list becomes the
 * list title (and the paragraph is folded into the list block).
 */
export function groupContentBlocks(items?: ContentBlock[] | null): ContentBlock[] {
  if (!Array.isArray(items) || items.length === 0) return []
  const blocks: ContentBlock[] = []
  for (const item of items) {
    if (!item || typeof item !== 'object') continue
    const prev = blocks[blocks.length - 1]
    if (
      item.type === 'list' &&
      prev &&
      prev.type === 'paragraph' &&
      typeof prev.value === 'string' &&
      prev.value.trim().endsWith(':') &&
      !prev.value.trim().endsWith('::')
    ) {
      const previousValue = typeof item.value === 'object' && item.value !== null ? item.value : {}
      const merged: ContentBlock = {
        ...item,
        value: { ...previousValue, title: prev.value.trim() },
      }
      blocks[blocks.length - 1] = merged
      continue
    }
    blocks.push(item)
  }
  return blocks
}

export function listValues(block: ContentBlock): string[] {
  const value = block?.value
  if (value && typeof value === 'object' && Array.isArray(value.values)) {
    return value.values.map((entry) => String(entry))
  }
  return []
}

export function listTitle(block: ContentBlock): string {
  const value = block?.value
  if (value && typeof value === 'object' && typeof value.title === 'string') return value.title
  return ''
}

export function paragraphText(block: ContentBlock): string {
  const value = block?.value
  if (value === null || value === undefined) return ''
  if (typeof value === 'string') return value
  return String(value)
}

export function descriptionImagePath(block: ContentBlock): string {
  const value = block?.value
  if (typeof value === 'string') return value
  if (value === null || value === undefined) return ''
  return String(value)
}
