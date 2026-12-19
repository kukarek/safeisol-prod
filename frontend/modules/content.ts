import fs from 'node:fs'
import path from 'node:path'
import { addVitePlugin, defineNuxtModule } from '@nuxt/kit'
import { CONTENT_DIR, loadContent } from '../lib/content'

const VIRTUAL_ID = 'virtual:content'
const RESOLVED_ID = '\0' + VIRTUAL_ID
const CONTENT_FILES = ['categories', 'products', 'services', 'projects', 'certificates']

/**
 * Exposes the repo-root content/*.json (plus the list of available .webp
 * variants) to the Vue app as a build-time virtual module. This avoids
 * fragile relative JSON imports from outside the Nuxt root and lets the
 * build continue with empty lists if a content file is absent.
 */
export default defineNuxtModule({
  meta: { name: 'safeisol-content' },
  setup(_options, nuxt) {
    nuxt.options.build.transpile = nuxt.options.build.transpile || []
    addVitePlugin({
      name: 'safeisol-content-virtual',
      enforce: 'pre',
      resolveId(id: string) {
        if (id === VIRTUAL_ID) return RESOLVED_ID
      },
      load(this: { addWatchFile?: (file: string) => void }, id: string) {
        if (id !== RESOLVED_ID) return
        for (const name of CONTENT_FILES) {
          const file = path.join(CONTENT_DIR, `${name}.json`)
          if (fs.existsSync(file)) this.addWatchFile?.(file)
        }
        const content = loadContent()
        return `export default ${JSON.stringify(content)}`
      },
      handleHotUpdate({ file, server }: any) {
        if (!file.startsWith(CONTENT_DIR)) return
        const mod = server.moduleGraph.getModuleById(RESOLVED_ID)
        if (mod) {
          server.moduleGraph.invalidateModule(mod)
          return [mod]
        }
      },
    })
  },
})
