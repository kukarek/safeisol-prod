export const SITE_URL = 'https://safeisol.ru'
export const SITE_NAME = 'SAFEISOL'
export const LOGO_ICON_URL = SITE_URL + '/static/main/media/logo-ico.png'
export const ORG_NAME = 'ООО «Безопасная теплоизоляция»'

export function absoluteUrl(path: string): string {
  return SITE_URL + path
}

/** JSON-LD serialization that is safe to embed inside a <script> element. */
export function serializeJsonLd(data: unknown): string {
  return JSON.stringify(data)
    .replace(/</g, '\\u003c')
    .replace(/>/g, '\\u003e')
    .replace(/&/g, '\\u0026')
    .replace(/\u2028/g, '\\u2028')
    .replace(/\u2029/g, '\\u2029')
}
