#!/usr/bin/env python
"""Light Playwright smoke + direct-URL redirect check against Docker site :8080.

/api/track/ is intercepted with a 200 so this smoke adds no tracker rows.
"""
from __future__ import annotations
import json, shutil, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
BASE="http://127.0.0.1:8080"; QA=Path(__file__).resolve().parent; SHOTS=QA.parent/"screenshots"
profile=tempfile.mkdtemp(prefix="safeisol-qa-docker-smoke-")
out={"checks":[], "console_errors":[], "page_errors":[], "failed_requests":[]}
def check(name, ok, detail=""):
    out["checks"].append({"check":name,"ok":bool(ok),"detail":str(detail)})
    print(("PASS " if ok else "FAIL ")+name+": "+str(detail)[:500])

with sync_playwright() as pw:
    ctx=pw.chromium.launch_persistent_context(profile, headless=True, viewport={"width":1366,"height":900}, locale="ru-RU")
    def track_ok(route):
        route.fulfill(status=200, content_type="application/json", body='{"success":true}')
    ctx.route("**/api/track/**", track_ok)
    page=ctx.pages[0] if ctx.pages else ctx.new_page()
    page.on("console", lambda m: out["console_errors"].append(m.text) if m.type=="error" else None)
    page.on("pageerror", lambda e: out["page_errors"].append(str(e)))
    page.on("requestfailed", lambda r: out["failed_requests"].append({"url":r.url,"failure":r.failure}))
    docs=[]
    page.on("request", lambda r: docs.append(r.url) if r.resource_type=="document" and r.url.startswith(BASE) else None)
    try:
        resp=page.goto(BASE+"/", wait_until="networkidle"); page.wait_for_timeout(700)
        check("Docker site home 200 with title", resp is not None and resp.status==200 and page.title()=="Термочехлы SAFEISOL — купить съёмную теплоизоляцию от производителя | Москва", f"status={resp.status if resp else None} title={page.title()}")
        check("Docker home header/footer + no site Metrika",
              page.locator(".header").count()==1 and page.locator(".footer").count()==1 and page.evaluate("document.querySelectorAll('script[src*=\"mc.yandex.ru\"]').length")==0 and page.evaluate("typeof window.ym === 'undefined'"), "ok")
        page.screenshot(path=str(SHOTS/"13-docker-home.png"))
        page.evaluate("window.__qaMarker='alive'; window.__qaHeader=document.querySelector('.header')")
        before=len(docs)
        page.locator(".navbar .header-ul a", has_text="Каталог товаров").first.click()
        page.wait_for_function("location.pathname==='/catalog/'"); page.wait_for_timeout(700)
        check("Docker client nav home->catalog without reload, title/active nav",
              len(docs)-before==0 and page.evaluate("window.__qaMarker")=="alive" and page.evaluate("document.querySelector('.header')===window.__qaHeader") and page.title()=="Каталог термочехлов и теплоизоляционной продукции | SAFEISOL" and page.locator(".navbar .navbar-a-selected").all_inner_texts()==["Каталог товаров"],
              f"doc_delta={len(docs)-before} title={page.title()} active={page.locator('.navbar .navbar-a-selected').all_inner_texts()}")
        page.screenshot(path=str(SHOTS/"14-docker-catalog.png"))
        page.locator(".header-search__btn").click(); page.wait_for_function("getComputedStyle(document.querySelector('#searchPopup')).display==='flex'")
        page.locator("#searchInput").fill("термочехлы"); page.wait_for_timeout(1300)
        check("Docker search shows 5 products", page.locator("#searchResults li a").count()==5, page.locator("#searchResults li a").count())
        page.locator("#searchResults li a").first.click()
        page.wait_for_function("location.pathname.startsWith('/product/')"); page.wait_for_timeout(700)
        check("Docker search result -> product (client nav, popup closed)",
              page.url.endswith("/product/tiermochiekhly-vzryvozashchishchionnyie-safeisol-ex/") and page.evaluate("getComputedStyle(document.querySelector('#searchPopup')).display")=="none" and page.evaluate("window.__qaMarker")=="alive",
              f"url={page.url}")
        # single-product category via visible catalog category link (NuxtLink client nav)
        page.locator(".navbar .header-ul a", has_text="Каталог товаров").first.click()
        page.wait_for_function("location.pathname==='/catalog/'"); page.wait_for_timeout(500)
        page.evaluate("window.__qaMarker2='alive'"); before=len(docs)
        page.locator(".products-title a[href='/category/sistemy-asu-tp/']").first.click()
        page.wait_for_function("location.pathname==='/product/avtomatizirovannye-sistemy-upravleniya-tehnologicheskimi-processami-i-zashity/'", timeout=10000)
        page.wait_for_timeout(500)
        check("Docker catalog link -> single-product category client-side redirect to product",
              len(docs)-before==0 and page.evaluate("window.__qaMarker2")=="alive",
              f"url={page.url} doc_delta={len(docs)-before}")
    except Exception as e:
        check("Docker smoke navigation exception", False, repr(e))
        page.screenshot(path=str(SHOTS/"docker-smoke-error.png"))
    # Direct URL redirects (top-level requests) via APIRequestContext
    try:
        target="/product/avtomatizirovannye-sistemy-upravleniya-tehnologicheskimi-processami-i-zashity/"
        r=ctx.request.get(BASE+"/category/sistemy-asu-tp/", max_redirects=0)
        loc=r.headers.get("location")
        check("Direct /category/sistemy-asu-tp/ returns 301 with relative product Location",
              r.status==301 and loc==target,
              f"status={r.status} location={loc}")
        r2=ctx.request.get(BASE+"/about", max_redirects=0)
        loc2=r2.headers.get("location")
        check("Direct /about returns 301 with relative /about/ Location",
              r2.status==301 and loc2=="/about/",
              f"status={r2.status} location={loc2}")
        r3=ctx.request.get(BASE+"/category/sistemy-asu-tp/", max_redirects=20)
        r4=ctx.request.get(BASE+"/about", max_redirects=20)
        check("Following redirects stays on loopback :8080 and returns 200",
              r3.status==200 and (BASE+target)==r3.url and r4.status==200 and (BASE+"/about/")==r4.url,
              f"product_final={r3.url} status={r3.status} about_final={r4.url} status={r4.status}")
    except Exception as e:
        check("Direct redirect inspection exception", False, repr(e))
    # Browser attempts the direct single-product URL (follows Nginx 301 to port 80)
    try:
        p2=ctx.new_page()
        err=None
        try:
            p2.goto(BASE+"/category/sistemy-asu-tp/", wait_until="networkidle", timeout=8000)
            final=p2.url
        except Exception as e:
            err=repr(e); final=p2.url
        check("Browser can follow direct /category/sistemy-asu-tp/ in Docker stack", err is None and final.startswith(BASE+"/product/"), f"error={err} final={final}")
        p2.screenshot(path=str(SHOTS/"15-docker-direct-redirect.png"))
    except Exception as e:
        print("direct browser test exception:", repr(e))
    # 404
    try:
        p3=ctx.new_page()
        r=p3.goto(BASE+"/qa-docker-unknown/", wait_until="networkidle")
        ok=r.status==404 and p3.locator("[class~='404_mess']").count()==1 and p3.locator("[class~='404_mess']").is_visible()
        check("Docker unknown URL -> styled 404 with HTTP 404", ok, f"status={r.status} title={p3.title()} url={p3.url}")
        p3.screenshot(path=str(SHOTS/"16-docker-404.png"))
    except Exception as e:
        check("Docker 404 check exception", False, repr(e))
    ctx.close()

shutil.rmtree(profile, ignore_errors=True)
out["result"]="PASS" if all(c["ok"] for c in out["checks"]) else "FAIL"
(QA/"docker_browser_smoke_results.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print("\nRESULT:", out["result"], "checks=", len(out["checks"]), "failed=", sum(1 for c in out["checks"] if not c["ok"]))
print("console_errors=", out["console_errors"])
print("page_errors=", out["page_errors"])
print("failed_requests=", out["failed_requests"][:5])