#!/usr/bin/env python
"""Round-2 QA: all public routes + Docker API/Mailpit smoke (tracker intercepted)."""
from __future__ import annotations
import json, re, shutil, sys, tempfile
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
SITE="http://127.0.0.1:8080"; QA=Path(__file__).resolve().parent
checks=[]; console_errors=[]; page_errors=[]; per_page=[]
def rec(name, ok, detail=""):
    checks.append({"check":name,"ok":bool(ok),"detail":str(detail)})
    print(("PASS " if ok else "FAIL ")+name+": "+str(detail)[:500])
h=httpx.Client(timeout=20.0, trust_env=False)
sm=h.get(SITE+"/sitemap.xml"); locs=re.findall(r"<loc>([^<]+)</loc>", sm.text)
rec("sitemap has 20 URLs", sm.status_code==200 and len(locs)==20, f"status={sm.status_code} count={len(locs)}")
# API / Mailpit / health (read-only)
for name,url,expect in [("API health","http://127.0.0.1:8100/healthz",200),("API products via Nginx","http://127.0.0.1:8080/api/products/",200),("Mailpit API","http://127.0.0.1:8025/api/v1/messages?limit=1",200)]:
    try:
        r=h.get(url); ok=r.status_code==expect
        detail=f"status={r.status_code}"
        if name=="API products via Nginx":
            try: detail += " count="+str(len(r.json()))
            except Exception: pass
        rec(name, ok, detail)
    except Exception as e:
        rec(name, False, repr(e))
# Browser all routes
prof=tempfile.mkdtemp(prefix="safeisol-qa-r2-smoke-")
with sync_playwright() as pw:
    ctx=pw.chromium.launch_persistent_context(prof, channel="chrome", headless=True, viewport={"width":1366,"height":900}, locale="ru-RU")
    ctx.route("**/api/track/**", lambda route: route.fulfill(status=200, content_type="application/json", body='{"success":true}'))
    page=ctx.pages[0] if ctx.pages else ctx.new_page()
    def on_console(m):
        if m.type=="error": console_errors.append(m.text)
    page.on("console", on_console); page.on("pageerror", lambda e: page_errors.append(str(e)))
    for loc in locs:
        path=loc[len("https://safeisol.ru"):]
        ce_before=len(console_errors); pe_before=len(page_errors)
        try:
            resp=page.goto(SITE+path, wait_until="domcontentloaded")
            page.wait_for_selector(".header")
            page.wait_for_function("() => { const r=document.querySelector('#__nuxt'); return !!(r && r.__vue_app__) }")
            page.wait_for_timeout(250)
            t=page.title()
            per_page.append({"path":path,"status":resp.status if resp else None,"title":t,
                             "console_errors":console_errors[ce_before:],"page_errors":page_errors[pe_before:],
                             "has_header":page.locator(".header").count()==1,"has_footer":page.locator(".footer").count()==1})
        except Exception as e:
            per_page.append({"path":path,"error":repr(e)})
    ctx.close()
shutil.rmtree(prof, ignore_errors=True)
bad=[p for p in per_page if p.get("error") or p.get("status")!=200 or p.get("console_errors") or p.get("page_errors") or not p.get("has_header") or not p.get("has_footer")]
rec("All 20 public routes render in Chrome with header/footer, no console/page errors", len(per_page)==20 and not bad,
    f"pages={len(per_page)} bad={bad[:3]} console={console_errors[:5]} page_errors={page_errors[:5]}")
out={"site":SITE,"checks":checks,"pages":per_page,"console_errors":console_errors,"page_errors":page_errors}
(QA/"r2-route-smoke-results.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print("RESULT:", "PASS" if all(c["ok"] for c in checks) else "FAIL", "checks=",len(checks))
