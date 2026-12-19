#!/usr/bin/env python
import sys, tempfile, shutil
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
sys.stdout.reconfigure(encoding="utf-8")
prof=tempfile.mkdtemp(prefix="safeisol-qa-local-ctrl-")
errs=[]; blocked=[]; track=[]
SITE = sys.argv[1] if len(sys.argv)>1 else "http://127.0.0.1:3200"
with sync_playwright() as pw:
    ctx=pw.chromium.launch_persistent_context(prof, channel="chrome", headless=True, viewport={"width":1366,"height":900}, locale="ru-RU")
    def handler(route):
        req=route.request; url=req.url
        try: host=urlsplit(url).hostname or ""
        except Exception: host=""
        if host in ("127.0.0.1","localhost") and urlsplit(url).path.rstrip("/")=="/api/track":
            track.append(url); route.fulfill(status=200, content_type="application/json", body='{"success":true}'); return
        if host not in ("127.0.0.1","localhost"):
            blocked.append(url); route.fulfill(status=200, content_type="application/javascript", body="") if req.resource_type=="script" else route.fulfill(status=204, body=""); return
        route.continue_()
    ctx.route("**/*", handler)
    page=ctx.pages[0] if ctx.pages else ctx.new_page()
    page.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
    page.goto(SITE, wait_until="domcontentloaded", timeout=45000)
    page.wait_for_selector(".header")
    page.wait_for_function("() => { const r=document.querySelector('#__nuxt'); return !!(r && r.__vue_app__) }", timeout=30000)
    page.wait_for_timeout(1200)
    print("local URL", SITE); print("local buildId/config:", page.evaluate("() => window.__NUXT__ && window.__NUXT__.config && window.__NUXT__.config.public"))
    print("console_errors:", len(errs), errs[:5], "blocked:", len(blocked), "tracker:", len(track))
    ctx.close()
shutil.rmtree(prof, ignore_errors=True)
