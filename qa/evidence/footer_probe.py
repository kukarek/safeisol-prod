
from playwright.sync_api import sync_playwright
import tempfile, shutil, sys
sys.stdout.reconfigure(encoding="utf-8")
with sync_playwright() as pw:
    prof = tempfile.mkdtemp(prefix="safeisol-qa-probe-")
    ctx = pw.chromium.launch_persistent_context(prof, headless=True, viewport={"width":1366,"height":900})
    page = ctx.pages[0]
    reqs=[]
    page.on("request", lambda r: reqs.append((r.resource_type, r.url)) if r.resource_type=="document" else None)
    page.goto("http://127.0.0.1:3000/about/", wait_until="networkidle")
    page.wait_for_timeout(800)
    for sel in [".footer", ".footer a[href='/about/certificates/']", ".footer-nav", ".navbar a[href='/contacts/']"]:
        info = page.evaluate("""(sel) => { const e=document.querySelector(sel); if(!e) return {missing:true}; const cs=getComputedStyle(e); const r=e.getBoundingClientRect(); return {display:cs.display, visibility:cs.visibility, opacity:cs.opacity, w:r.width, h:r.height, top:r.top, position:cs.position, overflow:cs.overflow, offsetParent: !!e.offsetParent, parentDisplay: e.parentElement ? getComputedStyle(e.parentElement).display : null, parentClass: e.parentElement ? e.parentElement.className : null, html: e.outerHTML.slice(0,200)} }""", sel)
        print(sel, "=>", info)
    print("doc requests after goto:", reqs)
    # count header nav -> contacts doc requests
    reqs.clear()
    page.locator(".navbar .header-ul a", has_text="Контакты").first.click()
    page.wait_for_timeout(1200)
    print("url after contacts click:", page.url)
    print("doc requests after contacts click:", reqs)
    print("marker test: evaluating window.__nuxt? ", page.evaluate("typeof window.__NUXT__"))
    # try footer click via evaluate (bypass visibility)
    page.goto("http://127.0.0.1:3000/complete_projects/", wait_until="networkidle")
    page.evaluate("window.__qaMarker='alive'")
    reqs.clear()
    page.evaluate("document.querySelector(\".footer a[href='/category/sistemy-asu-tp/']\").click()")
    page.wait_for_timeout(1500)
    print("after footer category evaluate click url:", page.url)
    print("marker:", page.evaluate("window.__qaMarker || null"), "doc reqs:", reqs)
    page.screenshot(path="qa/screenshots/probe-about-or-footer.png", full_page=False)
    ctx.close()
    shutil.rmtree(prof, ignore_errors=True)
