#!/usr/bin/env python
"""Verify the Metrika noscript is a single tag at end of body, outside #__nuxt, on production pages."""
from __future__ import annotations
import json, re, shutil, sys, tempfile
from pathlib import Path
from urllib.parse import urlsplit
import httpx
from playwright.sync_api import sync_playwright
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
SITE="https://safeisol.ru"; QA=Path(__file__).resolve().parent
sm=httpx.get(SITE+"/sitemap.xml",trust_env=False,timeout=30).text
paths=[l[len(SITE):] for l in re.findall(r"<loc>([^<]+)</loc>",sm) if l.startswith(SITE)]
product=next(p for p in paths if p.startswith("/product/"))
service=next(p for p in paths if p.startswith("/services/") and p!="/services/")
pages=["/","/catalog/","/about/","/about/certificates/","/services/",product,service]
profile=tempfile.mkdtemp(prefix="safeisol-qa-prod-noscript-")
rows=[]; all_console=[]; all_page_errors=[]
with sync_playwright() as pw:
    ctx=pw.chromium.launch_persistent_context(profile, channel="chrome", headless=True, viewport={"width":1366,"height":900}, locale="ru-RU")
    def handler(route):
        req=route.request; url=req.url
        try: host=urlsplit(url).hostname or ""
        except Exception: host=""
        if host=="safeisol.ru" and urlsplit(url).path.rstrip("/")=="/api/track":
            route.fulfill(status=200, content_type="application/json", body='{"success":true}'); return
        if host!="safeisol.ru":
            route.fulfill(status=200, content_type="application/javascript", body="") if req.resource_type=="script" else route.fulfill(status=204, body=""); return
        route.continue_()
    ctx.route("**/*", handler)
    page=ctx.pages[0] if ctx.pages else ctx.new_page()
    console=[]; page_errors=[]
    page.on("console", lambda m: console.append(m.text) if m.type=="error" else None)
    page.on("pageerror", lambda e: page_errors.append(str(e)))
    for path in pages:
        console.clear(); page_errors.clear()
        resp=page.goto(SITE+path, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_selector(".header")
        page.wait_for_function("() => { const r=document.querySelector('#__nuxt'); return !!(r && r.__vue_app__) }", timeout=30000)
        page.wait_for_timeout(900)
        info=page.evaluate("""() => {
          const ns=[...document.querySelectorAll('noscript')];
          return {count:ns.length, parents:ns.map(n=>n.parentElement?n.parentElement.tagName:null),
                  insideNuxt:document.querySelectorAll('#__nuxt noscript').length,
                  nuxtIsParent:ns.some(n=>!!n.closest('#__nuxt')),
                  lastChild: document.body.lastElementChild ? document.body.lastElementChild.tagName : null,
                  bodyChildren: [...document.body.children].map(e=>e.tagName+(e.id?'#'+e.id:'')).slice(-5)};
        }""")
        rows.append({"path":path,"status":resp.status,"noscript":info,"console_errors":list(console),"page_errors":list(page_errors)})
        all_console.extend(console); all_page_errors.extend(page_errors)
        print(f"{path}: status={resp.status} noscript={info['count']} parents={info['parents']} insideNuxt={info['insideNuxt']} parentChainContainsNuxt={info['nuxtIsParent']} console={len(console)} page_errors={len(page_errors)}")
    ctx.close()
shutil.rmtree(profile, ignore_errors=True)
ok=all(r["status"]==200 and r["noscript"]["count"]==1 and r["noscript"]["parents"]==["BODY"] and r["noscript"]["insideNuxt"]==0 and not r["noscript"]["nuxtIsParent"] and len(r["console_errors"])==0 and len(r["page_errors"])==0 for r in rows)
out={"site":SITE,"pages":rows,"console_errors":all_console,"page_errors":all_page_errors,"ok":ok}
(QA/"prod-noscript-results.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print("RESULT:", "PASS" if ok else "FAIL", "pages=",len(rows),"console_errors=",len(all_console),"page_errors=",len(all_page_errors))
