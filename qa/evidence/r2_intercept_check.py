#!/usr/bin/env python
"""Verify tracker route interception pattern against the isolated preview (no owner data)."""
from __future__ import annotations
import json, shutil, sqlite3, sys, tempfile, uuid
from pathlib import Path
from playwright.sync_api import sync_playwright
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
QA=Path(__file__).resolve().parent; RUN=Path((QA/"r2-rundir.txt").read_text().strip())
marker="http://127.0.0.1:3100/__qa_intercept_test_"+uuid.uuid4().hex+"__/"
prof=tempfile.mkdtemp(prefix="safeisol-qa-r2-intercept-")
with sync_playwright() as pw:
    ctx=pw.chromium.launch_persistent_context(prof, headless=True, viewport={"width":1366,"height":900})
    ctx.route("**/api/track/**", lambda route: route.fulfill(status=200, content_type="application/json", body='{"success":true}'))
    page=ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto("http://127.0.0.1:3100/", wait_until="domcontentloaded"); page.wait_for_timeout(500)
    status=page.evaluate("""async (marker) => { const r=await fetch('/api/track/', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({event_type:'page_view', url: marker, metadata:{source:'qa-intercept-test'}})}); return r.status; }""", marker)
    page.wait_for_timeout(300)
    ctx.close()
shutil.rmtree(prof, ignore_errors=True)
con=sqlite3.connect(RUN/"dupe.db"); n=con.execute("select count(*) from tracker_events where url=?",(marker,)).fetchone()[0]; con.close()
print("fetch_status=", status, "rows_for_marker_in_isolated_db=", n, "=> interception", "WORKS" if n==0 else "FAILED")
(QA/"r2-intercept-check.txt").write_text(f"pattern=**/api/track/**\nfetch_status={status}\nrows_for_marker_in_isolated_db={n}\ninterception={'WORKS' if n==0 else 'FAILED'}\n",encoding="utf-8")
