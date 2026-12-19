#!/usr/bin/env python
"""Dump all <meta>/<link rel> and JSON-LD blocks from the generated HTML (SSR output)."""
from __future__ import annotations
import json, re, sys
from html.parser import HTMLParser
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

PUB = Path(__file__).resolve().parents[2] / "frontend" / ".output" / "public"
PAGES = {
  "home": "index.html",
  "catalog": "catalog/index.html",
  "category": "category/termochehly/index.html",
  "product": "product/tiermochiekhly-vzryvozashchishchionnyie-safeisol-ex/index.html",
  "service": "services/sborka-i-montazh-oborudovaniya-po-proektu-zakazchika/index.html",
  "services": "services/index.html",
  "about": "about/index.html",
  "certificates": "about/certificates/index.html",
  "contacts": "contacts/index.html",
  "delivery": "delivery/index.html",
  "projects": "complete_projects/index.html",
  "404": "404/index.html",
}
class P(HTMLParser):
    def __init__(self):
        super().__init__(); self.meta=[]; self.links=[]; self.ld=[]; self._in_ld=False; self._buf=[]; self.title=None; self._in_title=False
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta": self.meta.append(a)
        elif tag == "link": self.links.append(a)
        elif tag == "title": self._in_title=True
        elif tag == "script" and a.get("type") == "application/ld+json": self._in_ld=True; self._buf=[]
    def handle_endtag(self, tag):
        if tag == "title": self._in_title=False
        elif tag == "script" and self._in_ld: self._in_ld=False; self.ld.append("".join(self._buf))
    def handle_data(self, data):
        if self._in_ld: self._buf.append(data)

out = {}
for name, rel in PAGES.items():
    html = (PUB / rel).read_text(encoding="utf-8")
    p = P(); p.feed(html)
    metas = {}
    for m in p.meta:
        k = m.get("name") or m.get("property") or m.get("http-equiv") or m.get("charset")
        if not k: continue
        metas.setdefault(k, []).append(m.get("content"))
    links = [{"rel": l.get("rel"), "href": l.get("href")} for l in p.links if l.get("rel") in ("canonical","icon","alternate")]
    out[name] = {"meta": metas, "links": links, "jsonld": p.ld}
    print(f"\n===== {name} =====")
    for k in sorted(metas): print(f"  {k}: {metas[k]}")
    print("  links:", json.dumps(links, ensure_ascii=False))
    for i, blob in enumerate(p.ld):
        try:
            obj = json.loads(blob)
            print(f"  ld[{i}]: @type={obj.get('@type')} keys={sorted(obj.keys())}")
        except Exception as e:
            print(f"  ld[{i}]: UNPARSEABLE {e}")
(Path(__file__).resolve().parent / "generated-meta-dump.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("\nWrote generated-meta-dump.json")
