import content from 'virtual:content'
import type { ContentData } from '~/types/content'

/** Build-time content (content/*.json) exposed through virtual:content. */
export function useContent(): ContentData {
  return content as ContentData
}
