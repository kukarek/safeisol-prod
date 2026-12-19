#!/usr/bin/env python
"""QA HTTP probe of the local static preview (127.0.0.1:3000) and SEO basics."""
from __future__ import annotations
import json, re, sys
from pathlib import Path
from urllib.parse import urljoin, urlsplit
import httpx

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE = "http://127.0.0.1:3000"
QA = Path(__file__).resolve().parent
PUB = Path(__file__).resolve().parents[2] / "frontend" / ".output" / "public"
client = httpx.Client(base_url=BASE, timeout=20.0, trust_env=False, follow_redirects=False)
log = []
def rec(name, status, detail):
    log.append({"check": name, "status": status, "detail": detail})
    print(f"[{status}] {name}: {detail}")

PAGES = [
    "/", "/catalog/", "/category/termochehly/",
    "/product/tiermochiekhly-vzryvozashchishchionnyie-safeisol-ex/",
    "/product/termochehly-safeisol-dlya-zaporno-reguliruyushej-armatury/",
    "/product/termochehly-ognestojkie-safeisol/",
    "/product/termochehly-safeisol-dlya-parovyh-i-gazovyh-turbin/",
    "/product/korobki-soedinitelnye-vzryvozashishennye-safeisol-ex/",
    "/product/termochehly-safeisol-fl-dlya-evropallet-i-roll-kontejnerov/",
    "/product/avtomatizirovannye-sistemy-upravleniya-tehnologicheskimi-processami-i-zashity/",
    "/about/", "/about/certificates/", "/contacts/", "/delivery/", "/complete_projects/",
    "/services/",
    "/services/sborka-i-montazh-oborudovaniya-po-proektu-zakazchika/",
    "/services/predproektnoe-obsledovanie-i-montazhnye-raboty/",
    "/services/proizvodstvo-termochehlov-pod-vashim-brendom/",
    "/services/kompleksnye-uslugi-svyazannye-s-proektirovaniem-i-vnedreniem-teploizolyacii/",
]
assert len(PAGES) == 20

def meta(html, key, attr="name"):
    m = re.search(rf'<meta[^>]+{attr}="{re.escape(key)}"[^>]+content="([^"]*)"', html)
    if not m:
        m = re.search(rf'<meta[^>]+content="([^"]*)"[^>]+{attr}="{re.escape(key)}"', html)
    return m.group(1) if m else None

def linkrel(html, rel):
    m = re.search(rf'<link[^>]+rel="{re.escape(rel)}"[^>]+href="([^"]*)"', html)
    if not m:
        m = re.search(rf'<link[^>]+href="([^"]*)"[^>]+rel="{re.escape(rel)}"', html)
    return m.group(1) if m else None

seo = {}
for path in PAGES:
    r = client.get(path)
    html = r.text
    title = re.search(r"<title>(.*?)</title>", html, re.S)
    title = title.group(1) if title else None
    ld = re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S)
    ldtypes = []
    for blob in ld:
        try:
            obj = json.loads(blob)
            ldtypes.append(obj.get("@type") if isinstance(obj, dict) else type(obj).__name__)
        except Exception:
            ldtypes.append("UNPARSEABLE")
    info = {
        "status": r.status_code,
        "content_type": r.headers.get("content-type"),
        "title": title,
        "canonical": linkrel(html, "canonical"),
        "description": meta(html, "description"),
        "og_title": meta(html, "og:title", "property"),
        "og_description": meta(html, "og:description", "property"),
        "og_url": meta(html, "og:url", "property"),
        "og_image": meta(html, "og:image", "property"),
        "og_type": meta(html, "og:type", "property"),
        "og_site_name": meta(html, "og:site_name", "property"),
        "twitter_card": meta(html, "twitter:card"),
        "twitter_title": meta(html, "twitter:title"),
        "robots": meta(html, "robots"),
        "yandex_verification": meta(html, "yandex-verification"),
        "jsonld_count": len(ld),
        "jsonld_types": ldtypes,
        "has_header": ('class="header' in html or "navbar" in html or "<header" in html),
        "has_footer": ("footer" in html),
        "html_bytes": len(html.encode("utf-8")),
    }
    seo[path] = info
    rec("GET " + path, r.status_code,
        f"title={title!r} canonical={info['canonical']!r} desc={bool(info['description'])} "
        f"og_title={bool(info['og_title'])} twitter={info['twitter_card']!r} jsonld={info['jsonld_count']}{ldtypes} "
        f"yandex_verif={info['yandex_verification']!r}")

# trailing slash + redirects
for path in ("/about", "/catalog", "/product/termochehly-ognestojkie-safeisol"):
    r = client.get(path)
    rec("GET " + path + " (no slash -> 301)", r.status_code,
        f"location={r.headers.get('location')!r} body_len={len(r.text)}")

for path in ("/category/sistemy-asu-tp/", "/category/sistemy-asu-tp"):
    r = client.get(path)
    rec("GET " + path + " (single-product category -> 301)", r.status_code,
        f"location={r.headers.get('location')!r} body_len={len(r.text)}")

# 404
r = client.get("/definitely-not-a-real-route/")
html = r.text
t = re.search(r"<title>(.*?)</title>", html, re.S)
rec("GET unknown route (styled 404)", r.status_code,
    f"title={t.group(1) if t else None!r} has_header={'navbar' in html or 'header' in html} "
    f"has_404_text={'Страница не найдена' in html or 'страница не найдена' in html.lower()} bytes={len(html.encode())} "
    f"content_type={r.headers.get('content-type')}")
rec("GET /404.html direct", client.get("/404.html").status_code, "static file")
rec("GET /404/ route", client.get("/404/").status_code, "prerendered 404 route")
rec("GET /admin/", client.get("/admin/").status_code, "must be 404")

# SEO files
r = client.get("/sitemap.xml")
locs = re.findall(r"<loc>([^<]+)</loc>", r.text)
rec("GET /sitemap.xml", r.status_code, f"locs={len(locs)} content_type={r.headers.get('content-type')} "
    f"has_404={'404' in r.text} has_single_product_category={'sistemy-asu-tp' in r.text}")
r = client.get("/robots.txt")
rec("GET /robots.txt", r.status_code, f"len={len(r.text)} sitemap={'Sitemap: https://safeisol.ru/sitemap.xml' in r.text}")
r = client.get("/llms.txt")
rec("GET /llms.txt", r.status_code, f"len={len(r.text)} has_contacts={'info@safeisol.ru' in r.text}")
for name in ("/sitemap.xml", "/robots.txt", "/llms.txt"):
    rr = httpx.get(BASE + name, trust_env=False)
    out = PUB / name.lstrip("/")
    rec("SEO file matches generated " + name, 200 if rr.text == out.read_text(encoding="utf-8") else 500,
        f"served_bytes={len(rr.text.encode())} disk_bytes={out.stat().st_size}")

# Metrika absent in the default/local build
home = client.get("/").text
allhtml = "".join((PUB / "index.html").read_text(encoding="utf-8"))
rec("Metrika scripts in generated output (default build)", 200,
    f"home_has_mc_yandex={'mc.yandex.ru' in home} home_has_ym_id={'111835805' in home} "
    f"home_has_metrika_word={'metrika' in home.lower()}")
html_files = list(PUB.rglob("*.html"))
hits = [str(p.relative_to(PUB)) for p in html_files if "mc.yandex.ru" in p.read_text(encoding="utf-8", errors="ignore")]
rec("Generated HTML files containing mc.yandex.ru", 200, f"count={len(hits)} hits={hits[:10]}")

# Machine-specific paths in generated html
bad_patterns = ["mik16", "C:\\\\", "safeisol-qa", "AppData", "file:///", "127.0.0.1:8100", "localhost:8100", ".venv", "node_modules\\\\"]
found = {}
for p in html_files:
    txt = p.read_text(encoding="utf-8", errors="ignore")
    for pat in bad_patterns:
        if pat in txt:
            found.setdefault(pat, []).append(str(p.relative_to(PUB)))
rec("Machine-specific path scan in generated HTML", 200 if not found else 500,
    f"patterns={bad_patterns} found={json.dumps(found, ensure_ascii=False)[:700]}")

# internal asset references in generated HTML
missing = set()
refs = set()
for p in html_files:
    txt = p.read_text(encoding="utf-8", errors="ignore")
    for attr in re.findall(r'(?:src|href)="([^"]+)"', txt):
        if attr.startswith(("http://", "https://", "//", "mailto:", "tel:", "#", "data:", "javascript:")):
            continue
        clean = attr.split("#")[0].split("?")[0]
        if not clean or not clean.startswith("/"):
            continue
        refs.add(clean)
        target = PUB / clean.lstrip("/")
        if clean.endswith("/"):
            target = target / "index.html"
        if not target.exists():
            missing.add(clean)
rec("Internal HTML src/href references", 200 if not missing else 500,
    f"unique={len(refs)} missing={len(missing)} sample={sorted(missing)[:30]}")

# proxy checks through preview
r = client.get("/api/products/")
try:
    data = r.json()
    cnt = len(data) if isinstance(data, list) else None
except Exception:
    cnt = None
rec("GET /api/products/ through preview proxy", r.status_code, f"count={cnt} content_type={r.headers.get('content-type')}")
r = client.post("/form/", data={"name": "QA Preview Proxy", "phone": "+7 900 000-00-10", "email": "qa-proxy@example.com"})
rec("POST /form/ through preview proxy (valid lead)", r.status_code, r.text[:200])
r = client.post("/api/track/", json={"event_type": "page_view", "url": "/qa-proxy/"})
rec("POST /api/track/ through preview proxy", r.status_code, r.text[:200])

out = {"base": BASE, "pages": seo, "checks": log}
(QA / "preview_probe_results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"\nWrote {QA / 'preview_probe_results.json'}")
