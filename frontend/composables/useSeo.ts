import { toValue, type MaybeRefOrGetter } from 'vue'
import { SITE_URL, serializeJsonLd } from '~/utils/seo'

/** Canonical URL exactly as the legacy templates emitted it (https://safeisol.ru + path). */
export function useCanonicalUrl(path: MaybeRefOrGetter<string>) {
  useHead(() => ({
    link: [{ rel: 'canonical', href: SITE_URL + toValue(path) }],
  }))
}

/** JSON-LD block rendered in <head> with safe serialization (reactive). */
export function useJsonLd(key: string, data: MaybeRefOrGetter<unknown>) {
  useHead(() => ({
    script: [
      {
        key: `jsonld-${key}`,
        type: 'application/ld+json',
        innerHTML: serializeJsonLd(toValue(data)),
      },
    ],
  }))
}
