#!/usr/bin/env python
"""Production cold-load CLS check for /about/certificates/ with Metrika/ads blocked and tracker intercepted."""
from __future__ import annotations
import json, re, shutil, sys, tempfile, time
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
SITE="https://safeisol.ru"; QA=Path(__file__).resolve().parent
INIT="""
window.__r2cls=0; window.__r2shifts=[];
try { new PerformanceObserver((list)=>{ for(const e of list.getEntries()){ if(e.hadRecentInput) continue; window.__r2cls+=e.value; window.__r2shifts.push({t:Math.round(e.startTime),v:e.value,src:(e.sources||[]).map(s=>({n:s.node?(s.node.tagName||'')+'#'+(s.node.id||'')+'.'+(typeof s.node.className==='string'?s.node.className:''):null,prev:s.previousRect?[Math.round(s.previousRect.y),Math.round(s.previousRect.height)]:null,curr:s.currentRect?[Math.round(s.currentRect.y),Math.round(s.currentRect.height)]:null}))}); } }).observe({type:'layout-shift',buffered:true}); } catch(e){ window.__r2clsError=String(e); }
"""
runs=[]; blocked_count=0
for i in range(5):
    prof=tempfile.mkdtemp(prefix="safeisol-qa-prod-cls-")
    with sync_playwright() as pw:
        ctx=pw.chromium.launch_persistent_context(prof, channel="chrome", headless=True, viewport={"width":1366,"height":900}, locale="ru-RU")
        def handler(route):
            global blocked_count
            req=route.request; url=req.url
            try: host=urlsplit(url).hostname or ""
            except Exception: host=""
            if host=="safeisol.ru" and urlsplit(url).path.rstrip("/")=="/api/track":
                route.fulfill(status=200, content_type="application/json", body='{"success":true}'); return
            if host!="safeisol.ru":
                blocked_count += 1
                route.fulfill(status=200, content_type="application/javascript", body="") if req.resource_type=="script" else route.fulfill(status=204, body=""); return
            route.continue_()
        ctx.route("**/*", handler)
        page=ctx.pages[0] if ctx.pages else ctx.new_page()
        page.add_init_script(INIT)
        page.goto(SITE+"/about/certificates/", wait_until="load", timeout=60000)
        page.wait_for_timeout(1800)
        data=page.evaluate("""() => {
          const nav=performance.getEntriesByType('navigation')[0]||{};
          const paints=Object.fromEntries(performance.getEntriesByType('paint').map(e=>[e.name,Math.round(e.startTime)]));
          return {cls:window.__r2cls, shifts:window.__r2shifts, paints, dcl:Math.round(nav.domContentLoadedEventEnd||0), load:Math.round(nav.loadEventEnd||0),
                  h1Top:Math.round(document.querySelector('.section-title').getBoundingClientRect().top),
                  mainTop:Math.round(document.querySelector('.main').getBoundingClientRect().top),
                  certImgs:[...document.querySelectorAll('.certificates-content img')].length,
                  css:document.querySelector('link[href*="/css/pages/"]')?document.querySelector('link[href*="/css/pages/"]').getAttribute('href'):null};
        }""")
        runs.append(data)
        print(f"run {i+1}: CLS={data['cls']:.4f} shifts={data['shifts']} paints={data['paints']} dcl={data['dcl']} load={data['load']} h1={data['h1Top']} main={data['mainTop']} certImgs={data['certImgs']} css={data['css']}")
        ctx.close()
    shutil.rmtree(prof, ignore_errors=True)
out={"site":SITE,"runs":runs,"max_cls":max(r["cls"] for r in runs),"blocked_count":blocked_count}
(QA/"prod-cls-loop-results.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print("max_cls=", out["max_cls"], "blocked_requests=", blocked_count)
