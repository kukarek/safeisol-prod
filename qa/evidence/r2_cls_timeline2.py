#!/usr/bin/env python
"""Timeline of layout changes on /about/certificates/ in system Chrome (fixed key)."""
from __future__ import annotations
import shutil, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
SITE="http://127.0.0.1:8080"; OUT=Path(__file__).resolve().parent.parent/"screenshots"
INIT="""
window.__r2log=[]; window.__r2last='';
function snap(){
  if(!document.body) return null;
  const rect=(sel)=>{const e=document.querySelector(sel); if(!e) return null; const r=e.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.height), Math.round(r.width)];};
  const imgs=[...document.querySelectorAll('.certificates-content img')];
  return {y:Math.round(window.scrollY), sh:document.documentElement.scrollHeight,
    header:rect('.header'), navbar:rect('.navbar'), crumbs:rect('.breadcrumbs'), h1:rect('.section-title'), main:rect('.main'),
    certContent:rect('.certificates-content'), footer:rect('.footer'), sidebar:rect('.about-side-bar'),
    imgsComplete:imgs.filter(i=>i.complete).length, nImgs:imgs.length, imgHeights:imgs.map(i=>Math.round(i.getBoundingClientRect().height)).slice(0,4),
    vueApp:!!(document.querySelector('#__nuxt') && document.querySelector('#__nuxt').__vue_app__),
    mounted:document.body.getAttribute('data-mounted')||'', cssLink:!!document.querySelector('link[href*="/css/pages/"]'), bodyClass:document.body.className};
}
setInterval(()=>{ const s=snap(); if(!s) return; const k=JSON.stringify(s); if(k!==window.__r2last){window.__r2last=k; s.t=Math.round(performance.now()); window.__r2log.push(s);} }, 20);
"""
profile=tempfile.mkdtemp(prefix="safeisol-qa-r2-timeline-")
with sync_playwright() as pw:
    ctx=pw.chromium.launch_persistent_context(profile, channel="chrome", headless=True, viewport={"width":1366,"height":900}, locale="ru-RU")
    ctx.route("**/api/track/**", lambda route: route.fulfill(status=200, content_type="application/json", body='{"success":true}'))
    page=ctx.pages[0] if ctx.pages else ctx.new_page()
    page.add_init_script(INIT)
    page.goto(SITE+"/about/certificates/", wait_until="commit")
    for i,delay in enumerate((80,200,400,600,900,1400)):
        prev=(0,80,200,400,600,900)[i]
        page.wait_for_timeout(delay-prev)
        try: page.screenshot(path=str(OUT/f"r2-cls2-{delay:04d}.png"))
        except Exception as e: print("screenshot err",delay,e)
    page.wait_for_timeout(400)
    log=page.evaluate("window.__r2log")
    print("log entries:", len(log))
    for e in log:
        print(f"t={e['t']} y={e['y']} sh={e['sh']} vue={e['vueApp']} imgs={e['imgsComplete']}/{e['nImgs']} h={e['imgHeights']} header={e['header']} navbar={e['navbar']} crumbs={e['crumbs']} h1={e['h1']} main={e['main']} cert={e['certContent']} footer={e['footer']} sidebar={e['sidebar']}")
    ctx.close()
shutil.rmtree(profile, ignore_errors=True)
