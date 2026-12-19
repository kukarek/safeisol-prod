#!/usr/bin/env python
"""Timeline of layout changes on /about/certificates/ in system Chrome (tracker intercepted)."""
from __future__ import annotations
import json, shutil, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
SITE="http://127.0.0.1:8080"; OUT=Path(__file__).resolve().parent.parent/"screenshots"
INIT="""
window.__r2log=[]; window.__r2last='';
const sels={header:'.header', headerInfo:'.header-info', navbar:'.navbar', breadcrumbs:'.breadcrumbs', content:'.content', h1:'.section-title', main:'.main', certs:'#certificates', certContent:'.certificates-content', sidebar:'.about-side-bar', footer:'.footer'};
function snap(){
  if(!document.body) return null;
  const rect=(sel)=>{const e=document.querySelector(sel); if(!e) return null; const r=e.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.height), Math.round(r.width)];};
  const imgs=[...document.querySelectorAll('.certificates-content img')];
  return {t:Math.round(performance.now()), y:Math.round(window.scrollY), sh:document.documentElement.scrollHeight,
    header:rect('.header'), navbar:rect('.navbar'), crumbs:rect('.breadcrumbs'), h1:rect('.section-title'), main:rect('.main'),
    certs:rect('#certificates'), certContent:rect('.certificates-content'), footer:rect('.footer'), sidebar:rect('.about-side-bar'),
    imgsComplete:imgs.filter(i=>i.complete).length, imgHeights:imgs.map(i=>Math.round(i.getBoundingClientRect().height)).slice(0,3),
    vueApp:!!(document.querySelector('#__nuxt') && document.querySelector('#__nuxt').__vue_app__),
    cssLink:!!document.querySelector('link[href*="/css/pages/"]'), bodyClass:document.body.className,
    containers:[...document.querySelectorAll('.container')].map(e=>{const r=e.getBoundingClientRect();return [Math.round(r.top),Math.round(r.height)];})};
}
setInterval(()=>{ const s=snap(); if(!s) return; const k=JSON.stringify(s); if(k!==window.__r2last){window.__r2last=k; s.t=Math.round(performance.now()); window.__r2log.push(s);} }, 25);
"""
profile=tempfile.mkdtemp(prefix="safeisol-qa-r2-timeline-")
with sync_playwright() as pw:
    ctx=pw.chromium.launch_persistent_context(profile, channel="chrome", headless=True, viewport={"width":1366,"height":900}, locale="ru-RU")
    ctx.route("**/api/track/**", lambda route: route.fulfill(status=200, content_type="application/json", body='{"success":true}'))
    page=ctx.pages[0] if ctx.pages else ctx.new_page()
    page.add_init_script(INIT)
    page.goto(SITE+"/about/certificates/", wait_until="commit")
    for i,delay in enumerate((150,300,500,800,1200)):
        page.wait_for_timeout(delay if i==0 else delay-(150,300,500,800,1200)[i-1])
        try: page.screenshot(path=str(OUT/f"r2-cls-{delay:04d}.png"))
        except Exception as e: print("screenshot err",delay,e)
    page.wait_for_timeout(500)
    log=page.evaluate("window.__r2log")
    print("log entries:", len(log))
    for e in log:
        if e["t"] < 1200 or e["vueApp"]:
            print(e["t"], "y",e["y"],"sh",e["sh"],"vue",e["vueApp"],"css",e["cssLink"],"imgs",e["imgsComplete"],"/",len(e["imgHeights"])*0+e.get("imgHeights",[]).__len__() if False else e["imgsComplete"], "header",e["header"],"navbar",e["navbar"],"crumbs",e["crumbs"],"h1",e["h1"],"main",e["main"],"certContent",e["certContent"],"footer",e["footer"],"containers",e["containers"],"imgsH",e["imgHeights"])
    ctx.close()
shutil.rmtree(profile, ignore_errors=True)
