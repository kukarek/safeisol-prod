#!/usr/bin/env python
"""Read-only production verification for safeisol.ru (HTTP/2, TLS, routes, headers)."""
from __future__ import annotations
import json, re, socket, ssl, sys
from pathlib import Path
import httpx

try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
QA = Path(__file__).resolve().parent
SITE = "https://safeisol.ru"
EXPECT_LOCAL = Path(__file__).resolve().parents[2]
cats = json.loads((EXPECT_LOCAL/"content/categories.json").read_text(encoding="utf-8"))
prods = json.loads((EXPECT_LOCAL/"content/products.json").read_text(encoding="utf-8"))
svcs = json.loads((EXPECT_LOCAL/"content/services.json").read_text(encoding="utf-8"))
single = [c for c in cats if sum(1 for p in prods if str(p["category"]) == str(c["id"])) == 1]
expected = {"/", "/catalog/", "/about/", "/about/certificates/", "/contacts/", "/delivery/", "/complete_projects/", "/services/"}
expected |= {f"/category/{c['slug']}/" for c in cats if c not in single}
expected |= {f"/product/{p['slug']}/" for p in prods}
expected |= {f"/services/{s['slug']}/" for s in svcs}
assert len(expected) == 20, len(expected)
checks = []
def rec(name, ok, detail=""):
    checks.append({"check": name, "ok": bool(ok), "detail": str(detail)})
    print(("PASS " if ok else "FAIL ") + name + ": " + str(detail)[:700])

client = httpx.Client(http2=True, timeout=30.0, follow_redirects=False, trust_env=False)
def get(path, **kw):
    return client.get(SITE + path, **kw)
def head(path):
    return client.head(SITE + path)

# --- TLS certificate + ALPN ---
tls = {}
for host in ("safeisol.ru", "www.safeisol.ru"):
    try:
        ctx = ssl.create_default_context()
        ctx.set_alpn_protocols(["h2", "http/1.1"])
        with socket.create_connection((host, 443), timeout=20) as raw:
            with ctx.wrap_socket(raw, server_hostname=host) as ss:
                cert = ss.getpeercert()
                tls[host] = {"version": ss.version(), "cipher": ss.cipher()[0] if ss.cipher() else None,
                             "alpn": ss.selected_alpn_protocol(),
                             "subject": cert.get("subject"), "issuer": cert.get("issuer"),
                             "notBefore": cert.get("notBefore"), "notAfter": cert.get("notAfter"),
                             "san": cert.get("subjectAltName")}
        san = cert.get("subjectAltName", ())
        names = [v for k, v in san if k == "DNS"]
        rec(f"TLS verify + ALPN for {host}", tls[host]["alpn"] == "h2", f"{tls[host]['version']} alpn={tls[host]['alpn']} cipher={tls[host]['cipher']} notAfter={tls[host]['notAfter']} san={tls[host]['san']}")
        rec(f"Certificate SAN covers {host}", host in names, f"SAN DNS={names}")
    except Exception as e:
        tls[host] = {"error": repr(e)}
        rec(f"TLS verify for {host}", False, repr(e))

# --- root / redirects ---
r = get("/")
root = r
rec("HTTPS root 200 over HTTP/2", r.status_code == 200 and r.http_version == "HTTP/2", f"status={r.status_code} http={r.http_version}")
home = r.text
rec("Home title matches Nuxt build", "Термочехлы SAFEISOL — купить съёмную теплоизоляцию от производителя | Москва" in home,
    (re.search(r"<title>(.*?)</title>", home, re.S).group(1) if re.search(r"<title>(.*?)</title>", home, re.S) else "NO TITLE"))
rec("Home is new Nuxt markup", 'id="__nuxt"' in home and '/_nuxt/' in home, f"__nuxt={('id=\"__nuxt\"' in home)} _nuxt={('/_nuxt/' in home)}")
legacy_markers = ["csrfmiddlewaretoken", "/static/main/js/base.js", "/static/main/js/tracker.js", "{%", "{{"]
bad_home = [m for m in legacy_markers if m in home]
rec("Home has no legacy Django template/script markers", not bad_home, f"found={bad_home}")
rec("Production build enables Metrika counter 111835805 in HTML", "111835805" in home and "mc.yandex.ru" in home,
    f"counter={('111835805' in home)} mc_yandex={('mc.yandex.ru' in home)}")

for label, url, expect in [
    ("HTTP apex -> HTTPS", "http://safeisol.ru/", "https://safeisol.ru/"),
    ("HTTPS www -> apex", "https://www.safeisol.ru/", "https://safeisol.ru/"),
]:
    try:
        rr = httpx.Client(http2=True, timeout=30.0, follow_redirects=False, trust_env=False).get(url)
        loc = rr.headers.get("location", "")
        rec(label + " 301", rr.status_code in (301, 308) and loc.rstrip("/") == expect.rstrip("/"), f"status={rr.status_code} location={loc!r} http={rr.http_version}")
    except Exception as e:
        rec(label + " 301", False, f"request failed before redirect could be evaluated: {type(e).__name__}: {e}")
try:
    rr = httpx.Client(http2=True, timeout=30.0, follow_redirects=False, trust_env=False).get("http://www.safeisol.ru/")
    loc = rr.headers.get("location", "")
    rec("HTTP www -> HTTPS apex 301 (plain HTTP path)", rr.status_code in (301, 308) and loc.rstrip("/") == "https://safeisol.ru", f"status={rr.status_code} location={loc!r} http={rr.http_version}")
except Exception as e:
    rec("HTTP www -> HTTPS apex 301 (plain HTTP path)", False, f"{type(e).__name__}: {e}")

for path in ("/about", "/catalog", "/product/" + prods[0]["slug"]):
    rr = get(path)
    loc = rr.headers.get("location", "")
    rec(f"{path} (no slash) -> 301 (relative or absolute)", rr.status_code == 301 and loc.rstrip("/") in {path.rstrip("/"), (SITE + path).rstrip("/")}, f"status={rr.status_code} location={loc!r}")
    rr2 = httpx.Client(http2=True, timeout=30.0, follow_redirects=True, trust_env=False).get(SITE + path)
    rec(f"{path} follows to 200 at trailing-slash URL", rr2.status_code == 200 and str(rr2.url).rstrip("/") == (SITE + path).rstrip("/"), f"status={rr2.status_code} final={rr2.url}")

target = "/product/" + next(p["slug"] for p in prods if str(p["category"]) == str(single[0]["id"]))
for path in ("/category/" + single[0]["slug"] + "/", "/category/" + single[0]["slug"]):
    rr = get(path)
    loc = rr.headers.get("location", "")
    rec(f"{path} -> 301 single-product category target (relative or absolute)", rr.status_code == 301 and loc.rstrip("/") in {target.rstrip("/"), (SITE + target).rstrip("/")}, f"status={rr.status_code} location={loc!r}")
    rr2 = httpx.Client(http2=True, timeout=30.0, follow_redirects=True, trust_env=False).get(SITE + path)
    rec(f"{path} follows to product 200", rr2.status_code == 200 and str(rr2.url).rstrip("/") == (SITE + target).rstrip("/"), f"status={rr2.status_code} final={rr2.url}")

# --- 404s / health / admin ---
for path, label in [("/admin/", "/admin/ is 404"), ("/admin", "/admin is 404"), ("/healthz", "/healthz not exposed"), ("/api/healthz", "/api/healthz not exposed")]:
    rr = get(path)
    rec(label, rr.status_code == 404, f"status={rr.status_code} content_type={rr.headers.get('content-type')} bytes={len(rr.content)}")
rr = get("/healthz")
rec("/healthz is not a 200 JSON health endpoint", not (rr.status_code == 200 and "application/json" in rr.headers.get("content-type", "")), f"status={rr.status_code} type={rr.headers.get('content-type')}")
rr = get("/__qa_prod_unknown__/")
rec("Unknown URL -> styled 404 with HTTP 404", rr.status_code == 404 and ("Страница не найдена" in rr.text or "404_mess" in rr.text), f"status={rr.status_code} bytes={len(rr.content)}")
rec("Unknown 404 HTML is new Nuxt build (not Django)", 'id="__nuxt"' in rr.text and not any(m in rr.text for m in legacy_markers), f"nuxt={('id=\"__nuxt\"' in rr.text)}")
rr = get("/sitemap.xml")
locs = re.findall(r"<loc>([^<]+)</loc>", rr.text)
rec("sitemap.xml 200 with exactly 20 URLs", rr.status_code == 200 and len(locs) == 20, f"status={rr.status_code} locs={len(locs)}")
actual = {loc[len(SITE):] if loc.startswith(SITE) else loc for loc in locs}
rec("Sitemap URL set equals the 20 public routes", actual == expected, f"missing={sorted(expected-actual)} extra={sorted(actual-expected)}")
rec("Sitemap excludes 404 and single-product category", not any("404" in x or single[0]["slug"] in x for x in locs), f"excluded_ok")
for path in ("/robots.txt", "/llms.txt"):
    rr = get(path)
    rec(f"{path} 200", rr.status_code == 200, f"status={rr.status_code} bytes={len(rr.content)}")
rob = get("/robots.txt").text
rec("robots.txt names the production sitemap", "Sitemap: https://safeisol.ru/sitemap.xml" in rob, "ok" if "Sitemap: https://safeisol.ru/sitemap.xml" in rob else rob[:200])

# --- 20 sitemap pages ---
page_results = []
for path in sorted(expected):
    rr = get(path)
    t = re.search(r"<title>(.*?)</title>", rr.text, re.S)
    canon = re.search(r'<link rel="canonical" href="([^"]+)"', rr.text)
    nux = 'id="__nuxt"' in rr.text and "/_nuxt/" in rr.text
    legacy = [m for m in legacy_markers if m in rr.text]
    page_results.append({"path": path, "status": rr.status_code, "title": t.group(1) if t else None,
                         "canonical": canon.group(1) if canon else None, "nuxt": nux, "legacy": legacy})
bad = [p for p in page_results if p["status"] != 200 or not p["nuxt"] or p["legacy"] or p["canonical"] != SITE + p["path"]]
rec("All 20 sitemap URLs: 200, new Nuxt, correct canonical, no legacy markers", not bad, f"count={len(page_results)} bad={bad[:3]}")

# --- API ---
rr = get("/api/products/")
try: data = rr.json(); n = len(data) if isinstance(data, list) else None
except Exception: data = None; n = None
rec("GET /api/products/ via public site: 200 JSON, 7 products", rr.status_code == 200 and n == 7 and "application/json" in rr.headers.get("content-type", ""), f"status={rr.status_code} count={n} type={rr.headers.get('content-type')} http={rr.http_version}")
if isinstance(data, list) and data:
    rec("API items keep legacy fields", set(data[0].keys()) >= {"id","title","url","slug","content","category","keywords","description"} and all(str(p.get("url","")).startswith("/product/") for p in data), f"keys={sorted(data[0].keys())}")
rr = get("/api/products/", headers={"Origin":"https://evil.example"})
rec("API does not send wildcard CORS", rr.headers.get("access-control-allow-origin") is None, f"ACAO={rr.headers.get('access-control-allow-origin')!r}")

# --- security / cache headers ---
headers = {k.lower(): v for k, v in root.headers.items()}
for h in ("strict-transport-security", "x-content-type-options", "referrer-policy", "x-frame-options", "x-xss-protection", "x-permitted-cross-domain-policies", "content-security-policy"):
    print("HEADER", h, "=", headers.get(h))
hsts = headers.get("strict-transport-security", "")
rec("HSTS present with long max-age + includeSubDomains", "max-age=31536000" in hsts and "includeSubDomains" in hsts, hsts)
rec("X-Content-Type-Options nosniff and Referrer-Policy present", headers.get("x-content-type-options") == "nosniff" and headers.get("referrer-policy") == "strict-origin-when-cross-origin", f"xcto={headers.get('x-content-type-options')} ref={headers.get('referrer-policy')}")
rec("Server header hides nginx version", headers.get("server", "") == "nginx", headers.get("server"))
# static cache
nuxt_asset = re.search(r'(/_nuxt/[^"\']+\.js)', home)
if nuxt_asset:
    rr = head(nuxt_asset.group(1))
    rec("_nuxt asset: 200 immutable cache + security headers", rr.status_code == 200 and "immutable" in (rr.headers.get("cache-control") or "") and rr.headers.get("x-content-type-options") == "nosniff" and rr.headers.get("strict-transport-security"), f"path={nuxt_asset.group(1)} status={rr.status_code} cache={rr.headers.get('cache-control')} hsts={rr.headers.get('strict-transport-security')} xcto={rr.headers.get('x-content-type-options')}")
rr = head("/static/logo.webp")
rec("Static asset: 200 long cache + security headers", rr.status_code == 200 and "max-age=2592000" in (rr.headers.get("cache-control") or "") and rr.headers.get("x-content-type-options") == "nosniff", f"status={rr.status_code} cache={rr.headers.get('cache-control')} expires={rr.headers.get('expires')} hsts={rr.headers.get('strict-transport-security')}")
css_asset = re.search(r'(/css/pages/[^"\']+\.css\?[^"\']+)', home)
if css_asset:
    rr = head(css_asset.group(1))
    print("HEADER css cache:", rr.status_code, rr.headers.get("cache-control"), rr.headers.get("expires"))
    rec("Page CSS asset 200", rr.status_code == 200, f"path={css_asset.group(1)} cache={rr.headers.get('cache-control')} expires={rr.headers.get('expires')}")

# --- sensitive paths (status only; do not store/print bodies) ---
sensitive = ["/.env", "/backend/.env", "/docker-compose.prod.yml", "/content/products.json", "/.git/config", "/deploy/nginx/production.conf", "/docs", "/openapi.json", "/api/docs"]
for path in sensitive:
    rr = get(path)
    rec(f"Sensitive path {path} is not served (expect 404)", rr.status_code in (404, 403), f"status={rr.status_code} type={rr.headers.get('content-type')} length={rr.headers.get('content-length')}")
    if rr.status_code == 200:
        # Do not print or save the body.
        print("WARNING PUBLICLY SERVED:", path, "status 200")
# public HTML should not carry backend credential strings
secret_markers = ["SMTP_PASSWORD", "DATABASE_URL", "SECRET_KEY", "postgresql://", "redis://"]
found = [m for m in secret_markers if m in home]
rec("Public home HTML exposes no obvious backend credential markers", not found, f"found={found}")

out = {"site": SITE, "tls": tls, "root_headers": headers, "page_results": page_results, "checks": checks}
(QA/"prod-http-results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("RESULT:", "PASS" if all(c["ok"] for c in checks) else "FAIL", "checks=", len(checks), "failed=", sum(1 for c in checks if not c["ok"]))
