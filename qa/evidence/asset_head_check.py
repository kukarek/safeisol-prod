#!/usr/bin/env python
"""HEAD every file in the generated public output through the preview server."""
from __future__ import annotations
import sys, json
from pathlib import Path
from urllib.parse import quote
import httpx
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
BASE="http://127.0.0.1:3000"
PUB=Path(__file__).resolve().parents[2]/"frontend"/".output"/"public"
QA=Path(__file__).resolve().parent
files=sorted(p for p in PUB.rglob("*") if p.is_file())
client=httpx.Client(base_url=BASE, timeout=20.0, trust_env=False)
bad=[]; by_ext={}
for p in files:
    rel=p.relative_to(PUB).as_posix()
    url="/"+quote(rel)
    try:
        r=client.head(url)
        status=r.status_code
    except Exception as e:
        status=f"ERR {e}"
    ext=p.suffix.lower()
    by_ext.setdefault(ext, {"count":0,"bad":0})
    by_ext[ext]["count"]+=1
    if status!=200:
        by_ext[ext]["bad"]+=1
        bad.append({"path":rel,"status":status})
print("files_checked=", len(files))
print("by_ext=", json.dumps(by_ext, ensure_ascii=False))
print("non_200_count=", len(bad))
for b in bad[:50]: print(b)
# targeted content reference checks (media/doc/cert/project URLs built from content)
content=Path(__file__).resolve().parents[2]/"content"
products=json.loads((content/"products.json").read_text(encoding="utf-8"))
projects=json.loads((content/"projects.json").read_text(encoding="utf-8"))
certs=json.loads((content/"certificates.json").read_text(encoding="utf-8"))
refs=set()
for p in products:
    c=p.get("content",{})
    for im in c.get("images",[]):
        if im.get("src"): refs.add("/static/main/media/"+im["src"])
        if im.get("thumbnail"): refs.add("/static/main/media/"+im["thumbnail"])
        if im.get("src"): refs.add("/static/main/media/thumbnails/"+im["src"])
    for d in c.get("description",[]):
        if d.get("type")=="img" and d.get("value"): refs.add("/static/main/media/"+d["value"])
    for doc in c.get("documents",[]):
        if doc.get("src"): refs.add("/static/main/documents/"+doc["src"])
for pr in projects:
    refs.add("/static/main/media/complete projects/"+pr["image_path"])
    refs.add("/static/main/media/thumbnails/complete projects/"+pr["image_path"])
for ce in certs:
    refs.add("/static/main/media/certificates/"+ce["title"])
missing=[]
for u in sorted(refs):
    r=client.head("/"+quote(u.lstrip("/")))
    if r.status_code!=200: missing.append({"url":u,"status":r.status_code})
print("content_refs_checked=", len(refs), "missing=", len(missing))
for m in missing[:30]: print(m)
# fonts referenced from generated css
import re
fonts=set()
for css in (PUB/"css").rglob("*.css"):
    txt=css.read_text(encoding="utf-8", errors="ignore")
    for m in re.findall(r"url\((['\"]?)(/fonts/[^)'\"]+)\1\)", txt):
        fonts.add(m[1])
print("font_urls_in_css=", len(fonts))
fmissing=[]
for u in sorted(fonts):
    r=client.head("/"+quote(u.lstrip("/")))
    if r.status_code!=200: fmissing.append({"url":u,"status":r.status_code})
print("font_missing=", len(fmissing), fmissing[:20])
(QA/"asset_head_results.json").write_text(json.dumps({"files_checked":len(files),"by_ext":by_ext,"non_200":bad,"content_refs_checked":len(refs),"content_missing":missing,"font_urls":sorted(fonts),"font_missing":fmissing}, ensure_ascii=False, indent=2), encoding="utf-8")
