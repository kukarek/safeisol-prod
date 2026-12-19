#!/usr/bin/env node
/**
 * Dependency-free local preview of the generated static site (.output/public).
 *
 * It mirrors the production Nginx behaviour the local review depends on:
 *  - directory URLs (/about/) serve <dir>/index.html, /about redirects to /about/
 *  - single-product categories issue a real HTTP 301 (computed from content/)
 *  - unknown routes return the styled /404.html with status 404
 *  - /api and /form are reverse-proxied to the local FastAPI (127.0.0.1:8100
 *    by default; override with API_ORIGIN / API_HOST / API_PORT)
 *
 * Production Nginx must implement the same 301 + 404.html rules (Lead-owned).
 * Usage: npm run preview -- --port 3000
 */
import http from 'node:http'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const here = path.dirname(fileURLToPath(import.meta.url))
const root = path.resolve(here, '..')
const publicDir = path.join(root, '.output', 'public')
const contentDir = path.resolve(root, '..', 'content')
const apiUrl = new URL(process.env.API_ORIGIN || 'http://127.0.0.1:8100')
const API = {
  hostname: process.env.API_HOST || apiUrl.hostname,
  port: Number(process.env.API_PORT || apiUrl.port || 80),
}

function parseArgs(argv) {
  const result = { port: Number(process.env.PORT || 3000), host: process.env.HOST || '127.0.0.1' }
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i]
    if (arg === '--port' || arg === '-p') result.port = Number(argv[++i])
    else if (arg.startsWith('--port=')) result.port = Number(arg.split('=')[1])
    else if (arg === '--host') result.host = argv[++i]
    else if (arg.startsWith('--host=')) result.host = arg.split('=')[1]
  }
  return result
}

function readJson(name) {
  try {
    return JSON.parse(fs.readFileSync(path.join(contentDir, `${name}.json`), 'utf8'))
  } catch {
    return []
  }
}

/** Same rule as nuxt.config routeRules: a category with one product 301-redirects. */
function buildRedirects() {
  const categories = readJson('categories')
  const products = readJson('products')
  const redirects = new Map()
  for (const category of categories) {
    const items = products.filter((product) => String(product.category) === String(category.id))
    if (items.length !== 1) continue
    const target = `/product/${items[0].slug}/`
    redirects.set(`/category/${category.slug}/`, target)
    redirects.set(`/category/${category.slug}`, target)
  }
  return redirects
}

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.xml': 'application/xml; charset=utf-8',
  '.txt': 'text/plain; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.gif': 'image/gif',
  '.ico': 'image/x-icon',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
  '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  '.pdf': 'application/pdf',
}

function sendFile(req, res, filePath, status = 200) {
  const stat = fs.statSync(filePath)
  res.writeHead(status, {
    'Content-Type': MIME[path.extname(filePath).toLowerCase()] || 'application/octet-stream',
    'Content-Length': stat.size,
    'Cache-Control': 'no-cache',
  })
  if (req.method === 'HEAD') {
    res.end()
    return
  }
  fs.createReadStream(filePath).pipe(res)
}

function send404(req, res) {
  const notFound = path.join(publicDir, '404.html')
  if (fs.existsSync(notFound)) {
    sendFile(req, res, notFound, 404)
  } else {
    res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' })
    res.end('404 Not Found')
  }
}

function proxy(req, res) {
  const headers = { ...req.headers, host: `${API.hostname}:${API.port}` }
  const upstream = http.request(
    { hostname: API.hostname, port: API.port, path: req.url, method: req.method, headers },
    (upstreamRes) => {
      res.writeHead(upstreamRes.statusCode || 502, upstreamRes.headers)
      upstreamRes.pipe(res)
    },
  )
  upstream.on('error', () => {
    if (!res.headersSent) {
      res.writeHead(502, { 'Content-Type': 'application/json; charset=utf-8' })
    }
    res.end(JSON.stringify({ success: false, message: `Локальный API (${API.hostname}:${API.port}) недоступен` }))
  })
  req.pipe(upstream)
}

if (!fs.existsSync(path.join(publicDir, 'index.html'))) {
  console.error(`Static output not found at ${publicDir}. Run "npm run generate" first.`)
  process.exit(1)
}

const redirects = buildRedirects()
const { port, host } = parseArgs(process.argv.slice(2))

const server = http.createServer((req, res) => {
  let url
  try {
    url = new URL(req.url || '/', 'http://localhost')
  } catch {
    res.writeHead(400)
    res.end('Bad Request')
    return
  }

  if (
    url.pathname === '/api' ||
    url.pathname.startsWith('/api/') ||
    url.pathname === '/form' ||
    url.pathname.startsWith('/form/')
  ) {
    proxy(req, res)
    return
  }

  if (req.method !== 'GET' && req.method !== 'HEAD') {
    res.writeHead(405, { Allow: 'GET, HEAD' })
    res.end('Method Not Allowed')
    return
  }

  let decoded
  try {
    decoded = decodeURIComponent(url.pathname)
  } catch {
    res.writeHead(400)
    res.end('Bad Request')
    return
  }

  const redirect = redirects.get(decoded)
  if (redirect) {
    res.writeHead(301, { Location: redirect })
    res.end()
    return
  }

  const relative = decoded.replace(/^\/+/, '')
  const candidate = path.resolve(publicDir, relative)
  if (candidate !== publicDir && !candidate.startsWith(publicDir + path.sep)) {
    res.writeHead(403)
    res.end('Forbidden')
    return
  }

  let filePath = candidate
  if (decoded.endsWith('/')) filePath = path.join(candidate, 'index.html')

  if (fs.existsSync(filePath) && fs.statSync(filePath).isFile()) {
    sendFile(req, res, filePath)
    return
  }

  // /about -> /about/ (same as Nginx directory handling)
  const indexFile = path.join(candidate, 'index.html')
  if (!decoded.endsWith('/') && fs.existsSync(indexFile)) {
    res.writeHead(301, { Location: decoded + '/' + url.search })
    res.end()
    return
  }

  send404(req, res)
})

server.listen(port, host, () => {
  console.log(`Safeisol static preview: http://${host}:${port}/`)
  console.log(`  static root: ${publicDir}`)
  console.log(`  redirects: ${[...redirects.keys()].join(', ') || 'none'}`)
  console.log(`  proxy: /api, /form -> http://${API.hostname}:${API.port}`)
})