import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import net from 'node:net'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'

const here = path.dirname(fileURLToPath(import.meta.url))
const root = path.resolve(here, '..')
const results = []

function getFreePort() {
  return new Promise((resolve, reject) => {
    const server = net.createServer()
    server.on('error', reject)
    server.listen(0, '127.0.0.1', () => {
      const address = server.address()
      server.close(() => resolve(address.port))
    })
  })
}

async function waitForServer(url, timeoutMs = 20000) {
  const started = Date.now()
  while (Date.now() - started < timeoutMs) {
    try {
      const response = await fetch(url)
      if (response.ok) return
    } catch {
      // not ready yet
    }
    await new Promise((resolve) => setTimeout(resolve, 200))
  }
  throw new Error('Preview server did not start: ' + url)
}

function findChrome() {
  const candidates = [
    process.env.CHROME_PATH,
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
  ].filter(Boolean)
  return candidates.find((candidate) => existsSync(candidate))
}

async function test(name, fn) {
  try {
    await fn()
    results.push({ name, ok: true })
    console.log('PASS ' + name)
  } catch (error) {
    results.push({ name, ok: false, error })
    console.log('FAIL ' + name)
    console.log('  ' + ((error && error.stack) || String(error)).split('\n').join('\n  '))
  }
}

async function main() {
  const outIndex = path.join(root, '.output', 'public', 'index.html')
  if (!existsSync(outIndex)) {
    console.error('Static output missing. Run "npm run generate" first.')
    process.exit(1)
  }

  const port = await getFreePort()
  const preview = spawn(process.execPath, ['scripts/preview.mjs', '--port', String(port)], {
    cwd: root,
    stdio: ['ignore', 'pipe', 'pipe'],
  })
  let previewLog = ''
  preview.stdout.on('data', (chunk) => { previewLog += String(chunk) })
  preview.stderr.on('data', (chunk) => { previewLog += String(chunk) })
  const base = 'http://127.0.0.1:' + port
  let browser

  try {
    await waitForServer(base + '/')
    const executablePath = findChrome()
    browser = await chromium.launch({
      headless: true,
      ...(executablePath ? { executablePath } : { channel: 'chrome' }),
    })
    const context = await browser.newContext({ viewport: { width: 1366, height: 900 } })
    await context.route('**/api/track/**', (route) =>
      route.fulfill({ status: 200, contentType: 'application/json', body: '{"success":true}' }),
    )

    const newPage = async () => {
      const page = await context.newPage()
      page.setDefaultTimeout(20000)
      return page
    }

    const gotoReady = async (page, urlPath, selector) => {
      await page.goto(base + urlPath, { waitUntil: 'domcontentloaded' })
      await page.waitForSelector(selector)
      await page.waitForFunction(() => {
        const rootEl = document.querySelector('#__nuxt')
        return !!(rootEl && rootEl.__vue_app__)
      })
    }

    await test('top spacing: catalog/category use 34px (title top 258px) at 1366x900; home unchanged', async () => {
      const page = await newPage()
      try {
        for (const urlPath of ['/catalog/', '/category/termochehly/']) {
          await gotoReady(page, urlPath, '.catalog-grid .products-block')
          const info = await page.evaluate(() => {
            const block = document.querySelector('.catalog-grid .products-block')
            const title = block ? block.querySelector('.products-title') : null
            return {
              marginTop: block ? parseFloat(getComputedStyle(block).marginTop) : null,
              titleTop: title ? Math.round(title.getBoundingClientRect().top) : null,
            }
          })
          assert.equal(info.marginTop, 34, urlPath + ' first .products-block margin-top')
          assert.equal(info.titleTop, 258, urlPath + ' first .products-title top')
        }
        await gotoReady(page, '/', '.products-block')
        const home = await page.evaluate(() => ({
          marginTop: parseFloat(getComputedStyle(document.querySelector('.products-block')).marginTop),
          hasCatalogGrid: !!document.querySelector('.catalog-grid'),
        }))
        assert.equal(home.marginTop, 0, 'home first .products-block margin-top must stay 0')
        assert.equal(home.hasCatalogGrid, false)
      } finally {
        await page.close()
      }
    })

    await test('top spacing: catalog/category use 16px at 390px; home unchanged', async () => {
      const page = await newPage()
      try {
        await page.setViewportSize({ width: 390, height: 844 })
        for (const urlPath of ['/catalog/', '/category/termochehly/']) {
          await gotoReady(page, urlPath, '.catalog-grid .products-block')
          const marginTop = await page.evaluate(() =>
            parseFloat(getComputedStyle(document.querySelector('.catalog-grid .products-block')).marginTop),
          )
          assert.equal(marginTop, 16, urlPath + ' mobile first .products-block margin-top')
        }
        await gotoReady(page, '/', '.products-block')
        const homeMargin = await page.evaluate(() =>
          parseFloat(getComputedStyle(document.querySelector('.products-block')).marginTop),
        )
        assert.equal(homeMargin, 0, 'mobile home first .products-block margin-top must stay 0')
      } finally {
        await page.close()
      }
    })

    await test('product tabs: exactly one panel visible, selected class correct, scroll/hash unchanged', async () => {
      const page = await newPage()
      try {
        await gotoReady(
          page,
          '/product/tiermochiekhly-vzryvozashchishchionnyie-safeisol-ex/',
          '#main-image',
        )
        const readState = () =>
          page.evaluate(() => {
            const ids = ['content-desc', 'content-feature', 'content-docs']
            const visible = ids.map((id) => {
              const el = document.getElementById(id)
              return !!el && getComputedStyle(el).display !== 'none'
            })
            const selected = [...document.querySelectorAll('.product-navbar-li a')]
              .filter((link) => link.classList.contains('selected'))
              .map((link) => (link.parentElement ? link.parentElement.id : ''))
            const selectedClasses = [...document.querySelectorAll('.product-navbar-li a')]
              .map((link) => link.className)
            return { visible, selected, selectedClasses, scrollY: window.scrollY, hash: window.location.hash }
          })

        let state = await readState()
        assert.deepEqual(state.visible, [true, false, false], 'initial panels')
        assert.deepEqual(state.selected, ['navbar-desc'], 'initial selected tab')

        await page.evaluate(() => window.scrollTo(0, 200))
        await page.waitForTimeout(150)
        const scrollBefore = await page.evaluate(() => window.scrollY)
        assert.ok(scrollBefore > 50, 'product page should be scrollable for this check, got ' + scrollBefore)

        const tabs = [
          { id: 'navbar-feature', visible: [false, true, false], linkClass: 'navbar-link' },
          { id: 'navbar-docs', visible: [false, false, true], linkClass: 'navbar-link' },
          { id: 'navbar-desc', visible: [true, false, false], linkClass: 'navbar-link' },
        ]
        for (const tab of tabs) {
          await page.evaluate((id) => {
            const link = document.querySelector('#' + id + ' a')
            if (!link) throw new Error('tab link missing: ' + id)
            link.click()
          }, tab.id)
          await page.waitForTimeout(150)
          state = await readState()
          assert.deepEqual(state.visible, tab.visible, 'visible panels after ' + tab.id)
          assert.deepEqual(state.selected, [tab.id], 'selected tab after ' + tab.id)
          const activeClass = await page.evaluate((id) => {
            const link = document.querySelector('#' + id + ' a')
            return link ? link.className : null
          }, tab.id)
          assert.equal(activeClass, 'selected', 'active link class after ' + tab.id)
          const others = await page.evaluate((id) => {
            return [...document.querySelectorAll('.product-navbar-li a')]
              .filter((link) => !(link.parentElement && link.parentElement.id === id))
              .map((link) => link.className)
          }, tab.id)
          assert.ok(others.every((name) => name === 'navbar-link'), 'other tabs must use navbar-link after ' + tab.id)
          assert.equal(state.scrollY, scrollBefore, 'scrollY must not change when clicking ' + tab.id)
          assert.equal(state.hash, '', 'no hash after clicking ' + tab.id)
        }
      } finally {
        await page.close()
      }
    })

    await test('about <-> certificates: sidebar preserves scroll and stylesheet; header/breadcrumbs still scroll top', async () => {
      const page = await newPage()
      try {
        await gotoReady(page, '/about/', '.about-side-bar')
        await page.evaluate(() => window.scrollTo(0, 700))
        await page.waitForTimeout(150)
        const aboutStart = await page.evaluate(() => window.scrollY)
        assert.ok(aboutStart > 600, 'about page should scroll to ~700, got ' + aboutStart)

        await page.evaluate(() => {
          window.__cssSnapshots = []
          window.__cssSnapshot = () =>
            [...document.querySelectorAll('link[rel="stylesheet"]')]
              .map((link) => link.getAttribute('href'))
              .join('||')
          window.__cssSnapshots.push(window.__cssSnapshot())
          window.__cssObserver = new MutationObserver(() => {
            const snapshot = window.__cssSnapshot()
            if (window.__cssSnapshots[window.__cssSnapshots.length - 1] !== snapshot) {
              window.__cssSnapshots.push(snapshot)
            }
          })
          window.__cssObserver.observe(document.head, {
            childList: true,
            subtree: true,
            attributes: true,
            attributeFilter: ['href', 'rel', 'media'],
          })
        })
        const cssBefore = await page.evaluate(() => window.__cssSnapshot())
        assert.match(cssBefore, /\/css\/pages\/about\.css\?v=/, 'about stylesheet href: ' + cssBefore)

        await page.evaluate(() =>
          document.querySelector('.about-side-bar a[href="/about/certificates/"]').click(),
        )
        await page.waitForURL('**/about/certificates/')
        await page.waitForSelector('.certificates-content')
        await page.waitForTimeout(500)
        const afterCertScroll = await page.evaluate(() => window.scrollY)
        assert.ok(
          Math.abs(afterCertScroll - aboutStart) <= 2,
          'scroll preserved about -> certificates: expected ~' + aboutStart + ', got ' + afterCertScroll,
        )
        const cssAfterCert = await page.evaluate(() => window.__cssSnapshot())
        assert.equal(cssAfterCert, cssBefore, 'stylesheet href must stay stable on certificates')
        assert.deepEqual(
          await page.evaluate(() => window.__cssSnapshots),
          [cssBefore],
          'no stylesheet link swap during about -> certificates',
        )

        await page.evaluate(() => window.scrollTo(0, 700))
        await page.waitForTimeout(150)
        const certStart = await page.evaluate(() => window.scrollY)
        assert.ok(certStart > 600, 'certificates page should scroll to ~700, got ' + certStart)

        await page.evaluate(() => document.querySelector('.about-side-bar a[href="/about/"]').click())
        await page.waitForURL((url) => url.pathname === '/about/')
        await page.waitForSelector('.about-side-bar')
        await page.waitForTimeout(500)
        const afterAboutScroll = await page.evaluate(() => window.scrollY)
        assert.ok(
          Math.abs(afterAboutScroll - certStart) <= 2,
          'scroll preserved certificates -> about: expected ~' + certStart + ', got ' + afterAboutScroll,
        )
        assert.equal(
          await page.evaluate(() => window.__cssSnapshot()),
          cssBefore,
          'stylesheet href must stay stable on about after returning',
        )
        assert.deepEqual(
          await page.evaluate(() => window.__cssSnapshots),
          [cssBefore],
          'no stylesheet link swap during certificates -> about',
        )

        await page.evaluate(() => document.querySelector('a.navbar-a[href="/catalog/"]').click())
        await page.waitForURL((url) => url.pathname === '/catalog/')
        await page.waitForSelector('.catalog-grid .products-block')
        await page.waitForFunction(() => window.scrollY === 0)
        assert.equal(
          await page.evaluate(() => window.scrollY),
          0,
          'header navigation must still scroll to top',
        )

        await gotoReady(page, '/about/', '.about-side-bar')
        await page.evaluate(() => window.scrollTo(0, 700))
        await page.waitForTimeout(150)
        await page.evaluate(() => document.querySelector('.breadcrumbs a[href="/"]').click())
        await page.waitForURL((url) => url.pathname === '/')
        await page.waitForSelector('.main-block')
        await page.waitForFunction(() => window.scrollY === 0)
        assert.equal(
          await page.evaluate(() => window.scrollY),
          0,
          'breadcrumb navigation must still scroll to top',
        )
      } finally {
        await page.close()
      }
    })

    await test('service pages on mobile: fixed lead CTA with phone; inline CTA hidden; desktop keeps inline CTA', async () => {
      const page = await newPage()
      try {
        await page.setViewportSize({ width: 390, height: 844 })
        const servicePaths = [
          '/services/sborka-i-montazh-oborudovaniya-po-proektu-zakazchika/',
          '/services/predproektnoe-obsledovanie-i-montazhnye-raboty/',
          '/services/proizvodstvo-termochehlov-pod-vashim-brendom/',
          '/services/kompleksnye-uslugi-svyazannye-s-proektirovaniem-i-vnedreniem-teploizolyacii/',
        ]

        for (const servicePath of servicePaths) {
          await gotoReady(page, servicePath, '.service-description')
          const state = await page.evaluate(() => {
            const bar = document.querySelector('.product-cta.mobile-only-cta')
            const inline = document.querySelector('.service-description > .form-button')
            const phone = bar ? bar.querySelector('a.product-call') : null
            return {
              count: document.querySelectorAll('.product-cta.mobile-only-cta').length,
              display: bar ? getComputedStyle(bar).display : null,
              position: bar ? getComputedStyle(bar).position : null,
              buttonText: bar ? (bar.querySelector('.form-button')?.textContent || '').trim() : null,
              phoneHref: phone ? phone.getAttribute('href') : null,
              inlineDisplay: inline ? getComputedStyle(inline).display : null,
            }
          })
          assert.equal(state.count, 1, servicePath + ' mobile lead CTA count')
          assert.equal(state.display, 'grid', servicePath + ' mobile lead CTA display')
          assert.equal(state.position, 'fixed', servicePath + ' mobile lead CTA position')
          assert.equal(state.buttonText, 'Оставить заявку', servicePath + ' mobile lead CTA text')
          assert.equal(state.phoneHref, 'tel:+74994992127', servicePath + ' mobile lead CTA phone link')
          assert.equal(state.inlineDisplay, 'none', servicePath + ' inline CTA must be hidden on mobile')
        }

        await gotoReady(page, servicePaths[0], '.service-description')
        await page.locator('.product-cta.mobile-only-cta .openModalForm').click()
        await page.locator('#modal-form').waitFor({ state: 'visible' })
        await page.keyboard.press('Escape')
        await page.locator('#modal-form').waitFor({ state: 'hidden' })

        await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight))
        await page.waitForFunction(() => document.body.classList.contains('is-at-footer'))
        await page.waitForFunction(() => {
          const bar = document.querySelector('.product-cta.mobile-only-cta')
          return !!bar && getComputedStyle(bar).opacity === '0'
        })
        const hiddenAtFooter = await page.evaluate(() => {
          const bar = document.querySelector('.product-cta.mobile-only-cta')
          return bar
            ? { opacity: getComputedStyle(bar).opacity, pointerEvents: getComputedStyle(bar).pointerEvents }
            : null
        })
        assert.equal(hiddenAtFooter.opacity, '0', 'mobile lead CTA hidden at footer')
        assert.equal(hiddenAtFooter.pointerEvents, 'none', 'mobile lead CTA not clickable at footer')

        await page.setViewportSize({ width: 1366, height: 900 })
        await gotoReady(page, servicePaths[0], '.service-description')
        const desktop = await page.evaluate(() => {
          const bar = document.querySelector('.product-cta.mobile-only-cta')
          const inline = document.querySelector('.service-description > .form-button')
          return {
            barDisplay: bar ? getComputedStyle(bar).display : null,
            inlineDisplay: inline ? getComputedStyle(inline).display : null,
          }
        })
        assert.equal(desktop.barDisplay, 'none', 'mobile lead CTA hidden on desktop')
        assert.equal(desktop.inlineDisplay, 'flex', 'desktop service page keeps the inline CTA')
      } finally {
        await page.close()
      }
    })

    await test('lead modal contract: 409 duplicate, 429 rate limit, validation, success, in-flight guard', async () => {
      const page = await newPage()
      try {
        const responseState = { status: 200, body: { success: true }, delay: 0, count: 0 }
        await page.route('**/api/send_contacts/**', async (route) => {
          responseState.count += 1
          if (responseState.delay > 0) {
            await new Promise((resolve) => setTimeout(resolve, responseState.delay))
          }
          await route.fulfill({
            status: responseState.status,
            contentType: 'application/json',
            body: JSON.stringify(responseState.body),
          })
        })

        await gotoReady(
          page,
          '/product/tiermochiekhly-vzryvozashchishchionnyie-safeisol-ex/',
          '#main-image',
        )

        const openModal = async () => {
          await page.locator('.form-button.openModalForm').click()
          await page.locator('#modal-form').waitFor({ state: 'visible' })
        }
        const fillForm = async () => {
          await page.locator('#contactForm input[name="name"]').fill('Playwright QA')
          await page.locator('#contactForm input[name="phone"]').fill('+7 499 000-00-03')
          await page.locator('#contactForm input[name="email"]').fill('playwright-qa@example.com')
          await page.locator('#contactForm textarea[name="comment"]').fill('Playwright mocked-backend regression')
        }
        const submitOnce = async () => {
          const dialogPromise = page.waitForEvent('dialog')
          // JS click avoids Playwright's click action waiting on the alert dialog.
          await page.evaluate(() => {
            const button = document.querySelector('#contactForm .submit-btn')
            if (!button) throw new Error('submit button missing')
            button.click()
          })
          const dialog = await dialogPromise
          const message = dialog.message()
          await dialog.accept()
          return message
        }
        const waitButtonEnabled = async () => {
          await page.waitForFunction(() => {
            const button = document.querySelector('#contactForm .submit-btn')
            return !!button && !button.disabled
          })
        }

        await openModal()
        await fillForm()

        responseState.status = 409
        responseState.body = { success: false, code: 'duplicate', message: 'Заявка уже отправлена.' }
        responseState.count = 0
        let message = await submitOnce()
        assert.equal(message, 'Заявка уже отправлена.', '409 alert wording')
        await waitButtonEnabled()
        assert.equal(await page.locator('#modal-form').isVisible(), true, 'modal stays open on 409')
        assert.equal(responseState.count, 1, '409 uses one request')

        responseState.status = 429
        responseState.body = { detail: 'Слишком много заявок. Попробуйте позже.' }
        responseState.count = 0
        message = await submitOnce()
        assert.equal(message, 'Слишком много заявок. Попробуйте позже.', '429 alert wording')
        await waitButtonEnabled()
        assert.equal(await page.locator('#modal-form').isVisible(), true, 'modal stays open on 429')
        assert.notEqual(message, 'Заявка уже отправлена.', '429 must not show the duplicate wording')
        assert.equal(responseState.count, 1, '429 uses one request')

        responseState.status = 400
        responseState.body = { success: false, errors: { email: ['Некорректный email.'] } }
        responseState.count = 0
        message = await submitOnce()
        assert.ok(message.startsWith('Ошибка: '), 'validation alert must keep the existing Ошибка: handling, got ' + message)
        assert.ok(message.includes('Некорректный email.'), 'validation alert includes the server error')
        await waitButtonEnabled()
        assert.equal(await page.locator('#modal-form').isVisible(), true, 'modal stays open on validation error')

        responseState.status = 500
        responseState.body = { success: false, message: 'boom' }
        responseState.count = 0
        message = await submitOnce()
        assert.equal(message, 'Ошибка: boom', 'other errors keep existing handling')
        await waitButtonEnabled()
        assert.equal(await page.locator('#modal-form').isVisible(), true, 'modal stays open on 500')

        responseState.status = 200
        responseState.body = { success: true }
        responseState.count = 0
        message = await submitOnce()
        assert.equal(message, 'Заявка принята!', 'success alert wording')
        await page.locator('#modal-form').waitFor({ state: 'hidden' })
        assert.equal(responseState.count, 1, 'success uses one request')

        await openModal()
        await fillForm()
        responseState.status = 200
        responseState.body = { success: true }
        responseState.delay = 900
        responseState.count = 0
        const dialogPromise = page.waitForEvent('dialog')
        await page.evaluate(() => {
          const button = document.querySelector('#contactForm .submit-btn')
          if (!button) throw new Error('submit button missing')
          button.click()
          button.click()
        })
        await page.waitForFunction(() => {
          const button = document.querySelector('#contactForm .submit-btn')
          return !!button && button.disabled
        })
        await page.waitForTimeout(200)
        assert.equal(responseState.count, 1, 'in-flight guard prevents a second request')
        const dialog = await dialogPromise
        message = dialog.message()
        await dialog.accept()
        assert.equal(message, 'Заявка принята!')
        await page.locator('#modal-form').waitFor({ state: 'hidden' })
        assert.equal(responseState.count, 1, 'still exactly one request after completion')
      } finally {
        await page.close()
      }
    })

    await browser.close()
    browser = undefined
  } finally {
    if (browser) await browser.close().catch(() => {})
    preview.kill()
    if (results.some((result) => !result.ok)) {
      console.log('--- preview log (tail) ---')
      console.log(previewLog.slice(-2500))
    }
  }

  const failed = results.filter((result) => !result.ok)
  console.log('')
  console.log((results.length - failed.length) + '/' + results.length + ' regression checks passed')
  if (failed.length) process.exitCode = 1
}

main().catch((error) => {
  console.error(error)
  process.exit(1)
})