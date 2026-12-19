#!/usr/bin/env python
"""CDP screencast of /about/certificates/ load in system Chrome to check for a painted FOUC."""
from __future__ import annotations
import base64, json, shutil, sys, tempfile, time
from pathlib import Path
from playwright.sync_api import sync_playwright
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
SITE="http://127.0.0.1:8080"; OUT=Path(__file__).resolve().parent.parent/"screenshots"/"r2-screencast"
OUT.mkdir(parents=True, exist_ok=True)
for p in OUT.glob("*.png"): p.unlink()
profile=tempfile.mkdtemp(prefix="safeisol-qa-r2-screencast-")
frames=[]
with sync_playwright() as pw:
    ctx=pw.chromium.launch_persistent_context(profile, channel="chrome", headless=True, viewport={"width":1366,"height":900}, locale="ru-RU")
    ctx.route("**/api/track/**", lambda route: route.fulfill(status=200, content_type="application/json", body='{"success":true}'))
    page=ctx.pages[0] if ctx.pages else ctx.new_page()
    cdp=ctx.new_cdp_session(page)
    def on_frame(params):
        try:
            frames.append({"data": params.get("data"), "sessionId": params.get("sessionId"), "meta": params.get("metadata")})
            cdp.send("Page.screencastFrameAck", {"sessionId": params["sessionId"]})
        except Exception as e:
            print("frame handler error", e)
    cdp.on("Page.screencastFrame", on_frame)
    cdp.send("Page.startScreencast", {"format":"png","quality":90,"everyNthFrame":1,"maxWidth":1366,"maxHeight":900})
    page.goto(SITE+"/about/certificates/", wait_until="load")
    page.wait_for_timeout(1500)
    cdp.send("Page.stopScreencast")
    ctx.close()
shutil.rmtree(profile, ignore_errors=True)
print("frames captured:", len(frames))
ts=[f["meta"]["timestamp"] if f["meta"] else None for f in frames]
if ts and ts[0] is not None:
    base=ts[0]
    print("frame times:", [round((t-base)*1000) for t in ts][:60])
# save first 8, middle, last to files
idxs=sorted(set(list(range(min(8,len(frames)))) + [len(frames)//2, len(frames)-1])) if frames else []
for n,i in enumerate(idxs):
    if 0 <= i < len(frames) and frames[i]["data"]:
        path=OUT/f"frame-{i:03d}.png"
        path.write_bytes(base64.b64decode(frames[i]["data"]))
        print("saved", path.name, "index", i, "time_ms", round((ts[i]-ts[0])*1000) if ts and ts[0] is not None else None)
# Also save a duplicate of the first frame and a late frame with simple names
if frames:
    for label,i in (("first",0),("last",len(frames)-1)):
        if frames[i]["data"]:
            (OUT/f"{label}.png").write_bytes(base64.b64decode(frames[i]["data"]))
