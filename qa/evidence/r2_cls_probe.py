#!/usr/bin/env python
"""Inspect CLS sources on /about/certificates/ (Docker :8080). Tracker intercepted."""
from __future__ import annotations
import json, shutil, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
SITE="http://127.0.0.1:8080"
INIT="""
window.__r2shift=[]; window.__r2cls=0;
try {
  new PerformanceObserver((list)=>{ for (const e of list.getEntries()) {
    if (e.hadRecentInput) continue;
    window.__r2cls += e.value;
    const src=(e.sources||[]).map(s=>({node: s.node ? (s.node.tagName||'')+'#'+(s.node.id||'')+'.'+(typeof s.node.className==='string'?s.node.className:'') : null,
      prev: s.previousRect ? [s.previousRect.x,s.previousRect.y,s.previousRect.width,s.previousRect.height] : null,
      curr: s.currentRect ? [s.currentRect.x,s.currentRect.y,s.currentRect.width,s.currentRect.height] : null}));
    window.__r2shift.push({t:e.startTime,value:e.value,sources:src});
  }}).observe({type:'layout-shift',buffered:true});
} catch(e) { window.__r2shiftError=String(e); }
"""
def run(channel=None, label=""):
    prof=tempfile.mkdtemp(prefix="safeisol-qa-r2-cls-")
    with sync_playwright() as pw:
        args={"headless":True,"viewport":{"width":1366,"height":900},"locale":"ru-RU"}
        if channel: args["channel"]=channel
        ctx=pw.chromium.launch_persistent_context(prof, **args)
        ctx.route("**/api/track/**", lambda route: route.fulfill(status=200, content_type="application/json", body='{"success":true}'))
        page=ctx.pages[0] if ctx.pages else ctx.new_page()
        page.add_init_script(INIT)
        errs=[]; page.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
        page.goto(SITE+"/about/certificates/", wait_until="networkidle"); page.wait_for_timeout(2000)
        data=page.evaluate("""() => ({
          cls: window.__r2cls, shifts: window.__r2shift, err: window.__r2shiftError||null,
          css: [...document.querySelectorAll('link[rel=stylesheet]')].map(l=>({href:l.getAttribute('href'), media:l.media, disabled:l.disabled})),
          fonts: {status: document.fonts.status, faces: [...document.fonts].map(f=>({family:f.family,status:f.status,weight:f.weight}))},
          resources: performance.getEntriesByType('resource').filter(r=>r.initiatorType==='css'||r.name.endsWith('.css')||r.name.includes('/css/')).map(r=>({name:r.name,start:Math.round(r.startTime),duration:Math.round(r.duration)})),
          images: [...document.querySelectorAll('.certificates-content img')].map(i=>({src:i.getAttribute('src'),w:i.getAttribute('width'),h:i.getAttribute('height'),nw:i.naturalWidth,nh:i.naturalHeight,complete:i.complete,top:Math.round(i.getBoundingClientRect().top),heightPx:Math.round(i.getBoundingClientRect().height)})),
          scrollHeight: document.documentElement.scrollHeight, viewport: innerHeight,
          nav: performance.getEntriesByType('navigation').map(n=>({domContentLoaded:Math.round(n.domContentLoadedEventEnd),load:Math.round(n.loadEventEnd),type:n.type}))
        })""")
        print("=====",label,channel or "bundled chromium","=====")
        print("CLS:", data["cls"], "shifts:", len(data["shifts"]), "err:", data["err"])
        for s in data["shifts"][:15]:
            print("  shift", round(s["t"]), "value", s["value"], "sources", s["sources"])
        print("css:", data["css"])
        print("fonts:", data["fonts"])
        print("css resources:", data["resources"])
        print("images:", data["images"][:2], "...", len(data["images"]))
        print("scrollHeight/viewport:", data["scrollHeight"], data["viewport"], "nav:", data["nav"])
        print("console errors:", errs[:5])
        ctx.close()
    shutil.rmtree(prof, ignore_errors=True)

run(None, "bundled")
run("chrome", "system Chrome")
