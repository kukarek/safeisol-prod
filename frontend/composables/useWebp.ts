import { toWebpPath } from '~/utils/url'

/** Returns the legacy `webp` filter behaviour bound to the build-time file list. */
export function useWebpPath() {
  const content = useContent()
  return (path: string): string => toWebpPath(path, content.webp)
}
