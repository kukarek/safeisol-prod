import json,re,sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
root=Path("."); PUB=root/"frontend/.output/public"
content=root/"content"
cats=json.loads((content/"categories.json").read_text(encoding="utf-8"))
products=json.loads((content/"products.json").read_text(encoding="utf-8"))
services=json.loads((content/"services.json").read_text(encoding="utf-8"))
SITE="https://safeisol.ru"
sitemap=(PUB/"sitemap.xml").read_text(encoding="utf-8")
locs=set(re.findall(r"<loc>([^<]+)</loc>",sitemap))
expected={SITE+"/",SITE+"/catalog/",SITE+"/about/",SITE+"/about/certificates/",SITE+"/contacts/",SITE+"/delivery/",SITE+"/complete_projects/",SITE+"/services/"}
for c in cats:
    n=sum(1 for p in products if str(p["category"])==str(c["id"]))
    if n!=1: expected.add(SITE+f"/category/{c['slug']}/")
expected|={SITE+f"/product/{p['slug']}/" for p in products}
expected|={SITE+f"/services/{s['slug']}/" for s in services}
print("sitemap_urls=",len(locs),"expected=",len(expected))
print("missing_from_sitemap=",sorted(expected-locs))
print("extra_in_sitemap=",sorted(locs-expected))
print("sitemap_has_404=", any("404" in x for x in locs))
print("sitemap_has_single_product_category=", any("sistemy-asu-tp" in x for x in locs))
# every sitemap URL -> generated index.html (except home)
bad=[]
for loc in locs:
    path=loc[len(SITE):]
    if path=="/": f=PUB/"index.html"
    else: f=PUB/path.lstrip("/")/"index.html"
    if not f.exists(): bad.append(path)
print("sitemap_urls_without_generated_page=",bad)
# canonical self-check over all generated pages
pages=[]
for f in PUB.rglob("index.html"):
    rel=f.relative_to(PUB).parent.as_posix()
    path="/" if rel=="." else "/"+rel+"/"
    if path=="/404/": continue
    pages.append((path, f))
canon_bad=[]
for path,f in pages:
    html=f.read_text(encoding="utf-8")
    m=re.search(r'<link rel="canonical" href="([^"]+)"',html)
    if not m or m.group(1)!=SITE+path: canon_bad.append((path, m.group(1) if m else None))
print("generated_pages_checked=",len(pages),"canonical_mismatch=",canon_bad)
# no admin links in generated html
admins=[]
for f in PUB.rglob("*.html"):
    if "/admin/" in f.read_text(encoding="utf-8"): admins.append(str(f.relative_to(PUB)))
print("html_with_admin_path=",admins)