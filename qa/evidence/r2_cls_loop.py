#!/usr/bin/env python
"""Repeat CLS measurements on /about/certificates/ with system Chrome, fresh profile, cold cache."""
from __future__ import annotations
import json, shutil, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
SITE="http://127.0.0.1:8080"
INIT="""
window.__r2shifts=[]; window.__r2cls=0;
try { new PerformanceObserver((list)=>{ for(const e of list.getEntries()){ if(e.hadRecentInput) continue; window.__r2cls+=e.value; window.__r2shifts.push({t:Math.round(e.startTime),v:e.value,src:(e.sources||[]).map(s=>({n:s.node?(s.node.tagName||'')+'#'+(s.node.id||'')+'.'+(typeof s.node.className==='string'?s.node.className:''):null,prev:s.previousRect?[Math.round(s.previousRect.y),Math.round(s.previousRect.height)]:null,curr:s.currentRect?[Math.round(s.currentRect.y),Math.round(s.currentRect.height)]:null}))}); } }).observe({type:'layout-shift',buffered:true}); } catch(e){}
"""
runs=[]
for i in range(5):
    prof=tempfile.mkdtemp(prefix="safeisol-qa-r2-clsloop-")
    with sync_playwright() as pw:
        ctx=pw.chromium.launch_persistent_context(prof, channel="chrome", headless=True, viewport={"width":1366,"height":900}, locale="ru-RU")
        ctx.route("**/api/track/**", lambda route: route.fulfill(status=200, content_type="application/json", body='{"success":true}'))
        page=ctx.pages[0] if ctx.pages else ctx.new_page()
        page.add_init_script(INIT)
        page.goto(SITE+"/about/certificates/", wait_until="load")
        page.wait_for_timeout(1500)
        data=page.evaluate("""() => {
          const nav=performance.getEntriesByType('navigation')[0]||{};
          const paints=Object.fromEntries(performance.getEntriesByType('paint').map(e=>[e.name,Math.round(e.startTime)]));
          const res=performance.getEntriesByType('resource').filter(r=>r.name.includes('/css/pages/')||r.name.includes('/certificates/')||r.name.includes('header-logo')).map(r=>({name:r.name.split('/').pop(), start:Math.round(r.startTime), end:Math.round(r.responseEnd), dur:Math.round(r.duration)}));
          return {cls:window.__r2cls, shifts:window.__r2shifts, paints, domContentLoaded:Math.round(nav.domContentLoadedEventEnd||0), load:Math.round(nav.loadEventEnd||0), resources:res.slice(0,8), cssCount:res.filter(r=>r.name==='about.css?v=20261219b').length};
        }""")
        runs.append(data)
        print(f"run {i+1}: CLS={data['cls']:.4f} shifts={data['shifts']} paints={data['paints']} dcl={data['domContentLoaded']} load={data['load']} css={[r for r in data['resources'] if 'about.css' in r['name']]}")
        ctx.close()
    shutil.rmtree(prof, ignore_errors=True)
out={"site":SITE,"runs":runs,"max_cls":max(r["cls"] for r in runs)}
(Path(__file__).resolve().parent/"r2-cls-loop-results.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print("max_cls=", out["max_cls"])
