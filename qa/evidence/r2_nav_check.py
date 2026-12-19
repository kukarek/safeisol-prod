#!/usr/bin/env python
"""Focused round-2 QA: breadcrumb/header scroll-to-top checks after the sidebar scroll feature."""
from __future__ import annotations
import json, re, shutil, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
SITE="http://127.0.0.1:8080"; QA=Path(__file__).resolve().parent; SHOTS=QA.parent/"screenshots"
checks=[]; console_errors=[]; page_errors=[]
def rec(name, ok, detail=""):
    checks.append({"check":name,"ok":bool(ok),"detail":str(detail)})
    print(("PASS " if ok else "FAIL ")+name+": "+str(detail)[:400])
prof=tempfile.mkdtemp(prefix="safeisol-qa-r2-nav-")
with sync_playwright() as pw:
    ctx=pw.chromium.launch_persistent_context(prof, channel="chrome", headless=True, viewport={"width":1366,"height":900}, locale="ru-RU")
    ctx.route("**/api/track/**", lambda route: route.fulfill(status=200, content_type="application/json", body='{"success":true}'))
    page=ctx.pages[0] if ctx.pages else ctx.new_page()
    page.on("console", lambda m: console_errors.append(m.text) if m.type=="error" else None)
    page.on("pageerror", lambda e: page_errors.append(str(e)))
    def ready(url, selector):
        page.goto(url, wait_until="domcontentloaded"); page.wait_for_selector(selector)
        page.wait_for_function("() => { const r=document.querySelector('#__nuxt'); return !!(r && r.__vue_app__) }")
    dummy=re.compile(r".*")
    # breadcrumb from certificates to about must scroll to top (normal navigation, not the sidebar preservation)
    try:
        ready(SITE+"/about/certificates/", ".about-side-bar")
        page.evaluate("window.scrollTo(0,700)"); page.wait_for_timeout(150)
        before=page.evaluate("window.scrollY")
        page.evaluate("document.querySelector('.breadcrumbs a[href=\"/about/\"]').click()")
        page.wait_for_url(re.compile(r".*/about/$")); page.wait_for_selector(".about-side-bar")
        page.wait_for_function("window.scrollY === 0", timeout=10000)
        rec("Breadcrumb certificates -> about scrolls to top", before>600 and page.evaluate("window.scrollY")==0, f"before={before} after={page.evaluate('window.scrollY')}")
    except Exception as e:
        rec("Breadcrumb certificates -> about exception", False, repr(e))
    # header nav from a scrolled certificates page must scroll to top
    try:
        ready(SITE+"/about/certificates/", ".about-side-bar")
        page.evaluate("window.scrollTo(0,700)"); page.wait_for_timeout(150)
        page.evaluate("document.querySelector('.navbar a[href=\"/services/\"]').click()")
        page.wait_for_url(re.compile(r".*/services/$")); page.wait_for_selector(".products-title, .services, main, h1")
        page.wait_for_function("window.scrollY === 0", timeout=10000)
        rec("Header nav from scrolled certificates -> services scrolls to top", page.evaluate("window.scrollY")==0, f"scrollY={page.evaluate('window.scrollY')}")
    except Exception as e:
        rec("Header nav from certificates exception", False, repr(e))
    # breadcrumb from about to home must scroll to top
    try:
        ready(SITE+"/about/", ".about-side-bar")
        page.evaluate("window.scrollTo(0,700)"); page.wait_for_timeout(150)
        page.evaluate("document.querySelector('.breadcrumbs a[href=\"/\"]').click()")
        page.wait_for_url(re.compile(r".*/$")); page.wait_for_selector(".main-block")
        page.wait_for_function("window.scrollY === 0", timeout=10000)
        rec("Breadcrumb about -> home scrolls to top", page.evaluate("window.scrollY")==0, f"scrollY={page.evaluate('window.scrollY')}")
    except Exception as e:
        rec("Breadcrumb about -> home exception", False, repr(e))
    ctx.close()
shutil.rmtree(prof, ignore_errors=True)
out={"site":SITE,"checks":checks,"console_errors":console_errors,"page_errors":page_errors}
(QA/"r2-nav-results.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print("RESULT:", "PASS" if all(c["ok"] for c in checks) else "FAIL", "checks=",len(checks))
print("console_errors:",console_errors); print("page_errors:",page_errors)
