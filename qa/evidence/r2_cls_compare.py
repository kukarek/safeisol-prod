#!/usr/bin/env python
"""Compare CLS on about vs certificates (system Chrome, fresh profile, cold)."""
from __future__ import annotations
import json, shutil, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
SITE="http://127.0.0.1:8080"
INIT="""
window.__r2cls=0; window.__r2shifts=[];
try { new PerformanceObserver((list)=>{ for(const e of list.getEntries()){ if(e.hadRecentInput) continue; window.__r2cls+=e.value; window.__r2shifts.push({t:Math.round(e.startTime),v:e.value,src:(e.sources||[]).map(s=>({n:s.node?(s.node.tagName||'')+'#'+(s.node.id||'')+'.'+(typeof s.node.className==='string'?s.node.className:''):null,prev:s.previousRect?[Math.round(s.previousRect.y),Math.round(s.previousRect.height)]:null,curr:s.currentRect?[Math.round(s.currentRect.y),Math.round(s.currentRect.height)]:null}))}); } }).observe({type:'layout-shift',buffered:true}); } catch(e){}
"""
def run(path, n):
    prof=tempfile.mkdtemp(prefix="safeisol-qa-r2-cls-cmp-")
    with sync_playwright() as pw:
        ctx=pw.chromium.launch_persistent_context(prof, channel="chrome", headless=True, viewport={"width":1366,"height":900}, locale="ru-RU")
        ctx.route("**/api/track/**", lambda route: route.fulfill(status=200, content_type="application/json", body='{"success":true}'))
        page=ctx.pages[0] if ctx.pages else ctx.new_page(); page.add_init_script(INIT)
        page.goto(SITE+path, wait_until="load"); page.wait_for_timeout(1500)
        d=page.evaluate("""() => { const nav=performance.getEntriesByType('navigation')[0]||{}; return {cls:window.__r2cls,shifts:window.__r2shifts,paint:Object.fromEntries(performance.getEntriesByType('paint').map(e=>[e.name,Math.round(e.startTime)])),dcl:Math.round(nav.domContentLoadedEventEnd||0),load:Math.round(nav.loadEventEnd||0)} }""")
        print(path, "run", n, "CLS", round(d["cls"],4), "shifts", d["shifts"], "paint", d["paint"], "dcl/load", d["dcl"], d["load"])
        ctx.close()
    shutil.rmtree(prof, ignore_errors=True)
for n in range(3):
    run("/about/", n+1)
for n in range(2):
    run("/about/certificates/", n+1)
