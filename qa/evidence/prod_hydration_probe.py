#!/usr/bin/env python
"""Diagnose production hydration-mismatch console errors; read-only, third-party blocked, tracker fulfilled."""
from __future__ import annotations
import json, re, shutil, sys, tempfile
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
SITE="https://safeisol.ru"
def run(variant):
    prof=tempfile.mkdtemp(prefix="safeisol-qa-prod-hyd-")
    errs=[]; blocked=[]; track=[]; rejected=[]
    with sync_playwright() as pw:
        ctx=pw.chromium.launch_persistent_context(prof, channel="chrome", headless=True, viewport={"width":1366,"height":900}, locale="ru-RU")
        def handler(route):
            req=route.request; url=req.url
            try: host=urlsplit(url).hostname or ""
            except Exception: host=""
            if host=="safeisol.ru" and urlsplit(url).path.rstrip("/")=="/api/track":
                track.append(url); route.fulfill(status=200, content_type="application/json", body='{"success":true}'); return
            if host!="safeisol.ru":
                blocked.append(url)
                route.fulfill(status=200, content_type="application/javascript", body="") if req.resource_type=="script" else route.fulfill(status=204, body="")
                return
            if variant in ("noscript_removed","both_removed") and req.resource_type=="document" and urlsplit(url).path=="/":
                try:
                    resp=route.fetch()
                    body=resp.text()
                    body=re.sub(r"<noscript>.*?111835805.*?</noscript>", "", body, flags=re.S)
                    if variant=="both_removed":
                        body=body.replace("metrikaEnabled:true", "metrikaEnabled:false")
                    route.fulfill(status=resp.status, content_type="text/html; charset=utf-8", body=body)
                except Exception as e:
                    rejected.append(repr(e)); route.continue_()
                return
            route.continue_()
        ctx.route("**/*", handler)
        page=ctx.pages[0] if ctx.pages else ctx.new_page()
        page.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
        page.goto(SITE+"/", wait_until="domcontentloaded", timeout=45000)
        page.wait_for_selector(".header")
        page.wait_for_function("() => { const r=document.querySelector('#__nuxt'); return !!(r && r.__vue_app__) }", timeout=30000)
        page.wait_for_timeout(1200)
        title=page.title()
        noscript_count=page.evaluate("document.querySelectorAll('noscript').length")
        state=page.evaluate("() => ({metrikaEnabled: !!(window.__NUXT__ && window.__NUXT__.config && window.__NUXT__.config.public && window.__NUXT__.config.public.metrikaEnabled), ymType: typeof window.ym})")
        print(f"variant={variant}: console_errors={len(errs)} errors={errs[:4]} blocked={len(blocked)} tracker={len(track)} noscript_count={noscript_count} state={state} title_ok={title.startswith('Термочехлы SAFEISOL')}")
        if rejected: print("  rejected:", rejected[:2])
        ctx.close()
    shutil.rmtree(prof, ignore_errors=True)
for v in ("baseline","noscript_removed","both_removed"):
    run(v)
