#!/usr/bin/env python
"""Check certificate image box reservation with image requests blocked, in system Chrome."""
from __future__ import annotations
import json, shutil, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
SITE="http://127.0.0.1:8080"
def run(block, label):
    prof=tempfile.mkdtemp(prefix="safeisol-qa-r2-imgs-")
    with sync_playwright() as pw:
        ctx=pw.chromium.launch_persistent_context(prof, channel="chrome", headless=True, viewport={"width":1366,"height":900}, locale="ru-RU")
        ctx.route("**/api/track/**", lambda route: route.fulfill(status=200, content_type="application/json", body='{"success":true}'))
        if block:
            ctx.route("**/static/main/media/certificates/**", lambda route: route.abort())
        page=ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto(SITE+"/about/certificates/", wait_until="load"); page.wait_for_timeout(800)
        data=page.evaluate("""() => {
          const imgs=[...document.querySelectorAll('.certificates-content img')];
          const box=(i)=>{const r=i.getBoundingClientRect();return {top:Math.round(r.top),h:Math.round(r.height),w:Math.round(r.width)};};
          return {scrollHeight:document.documentElement.scrollHeight, h1Top:Math.round(document.querySelector('.section-title').getBoundingClientRect().top),
            mainTop:Math.round(document.querySelector('.main').getBoundingClientRect().top), footerTop:Math.round(document.querySelector('.footer').getBoundingClientRect().top),
            imgs:imgs.map(i=>({...box(i),complete:i.complete,nw:i.naturalWidth,ah:i.getAttribute('height'),aw:i.getAttribute('width')})).slice(0,3),
            imgCount:imgs.length, cls:window.__cls||null};
        }""")
        print("=====",label,"====="); print(json.dumps(data,ensure_ascii=False,indent=1))
        if block: page.screenshot(path=str(Path(__file__).resolve().parent.parent/"screenshots"/"r2-cert-images-blocked.png"))
        ctx.close()
    shutil.rmtree(prof, ignore_errors=True)
run(False,"normal")
run(True,"certificate images blocked")
