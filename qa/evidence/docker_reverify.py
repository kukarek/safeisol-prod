#!/usr/bin/env python
"""QA re-verification against the running Docker stack (loopback only)."""
from __future__ import annotations
import hashlib, json, re, sys
from pathlib import Path
import httpx

try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
SITE="http://127.0.0.1:8080"; API="http://127.0.0.1:8100"; MAILPIT="http://127.0.0.1:8025"
QA=Path(__file__).resolve().parent
c=httpx.Client(timeout=20.0, trust_env=False, follow_redirects=False)
api=httpx.Client(base_url=API, timeout=20.0, trust_env=False, follow_redirects=False)
rows=[]
def rec(name, ok, detail):
    rows.append({"check":name,"ok":bool(ok),"detail":str(detail)})
    print(("PASS " if ok else "FAIL ")+name+": "+str(detail)[:600])

# --- sitemap + all 20 pages
sm=c.get(SITE+"/sitemap.xml"); locs=re.findall(r"<loc>([^<]+)</loc>", sm.text)
rec("sitemap.xml 200 and 20 URLs", sm.status_code==200 and len(locs)==20, f"status={sm.status_code} locs={len(locs)}")
page_ok=[]; page_details={}
for loc in locs:
    path=loc[len("https://safeisol.ru"):]
    r=c.get(SITE+path)
    t=re.search(r"<title>(.*?)</title>", r.text, re.S)
    canon=re.search(r'<link rel="canonical" href="([^"]+)"', r.text)
    good = r.status_code==200 and bool(t) and canon is not None and canon.group(1)=="https://safeisol.ru"+path
    page_ok.append(good); page_details[path]={"status":r.status_code,"title":t.group(1) if t else None,"ok":good}
rec("All 20 sitemap pages 200 with matching canonical", all(page_ok), f"ok={sum(page_ok)}/20 failures={[p for p,v in page_details.items() if not v['ok']]}")

home=c.get(SITE+"/")
rec("Home 200, styled shell, Yandex verification, site Metrika off",
    home.status_code==200 and 'yandex-verification' in home.text and 'mc.yandex.ru' not in home.text and '111835805' not in home.text and 'class="header' in home.text and 'class="footer"' in home.text,
    f"status={home.status_code} title={re.search('<title>(.*?)</title>',home.text,re.S).group(1)}")
rec("HTML pages contain no site counter 111835805", all("111835805" not in c.get(SITE+p).text for p in ["/","/catalog/","/about/","/contacts/","/product/tiermochiekhly-vzryvozashchishchionnyie-safeisol-ex/"]), "checked 5 pages")

# redirects / 404
target="/product/avtomatizirovannye-sistemy-upravleniya-tehnologicheskimi-processami-i-zashity/"
for p in ("/about","/catalog"):
    r=c.get(SITE+p); loc=r.headers.get("location","")
    rec(f"GET {p} -> 301 relative {p}/", r.status_code==301 and loc==p+"/", f"status={r.status_code} location={loc}")
for p in ("/category/sistemy-asu-tp/","/category/sistemy-asu-tp"):
    r=c.get(SITE+p); loc=r.headers.get("location","")
    rec(f"GET {p} -> 301 relative ASUTP product", r.status_code==301 and loc==target, f"status={r.status_code} location={loc}")
cf=httpx.Client(timeout=20.0, trust_env=False, follow_redirects=True)
for p in ("/about","/catalog","/category/sistemy-asu-tp/","/category/sistemy-asu-tp"):
    rf=cf.get(SITE+p)
    want=SITE+(p+"/" if p in ("/about","/catalog") else target)
    rec(f"Follow {p} on :8080 -> 200 at {want}", rf.status_code==200 and str(rf.url)==want, f"status={rf.status_code} final={rf.url}")
cf.close()
r=c.get(SITE+"/qa-docker-unknown/")
rec("Unknown URL -> styled 404 with HTTP 404", r.status_code==404 and "404_mess" in r.text and "Страница не найдена" in r.text and "class=\"header" in r.text and "class=\"footer\"" in r.text, f"status={r.status_code} bytes={len(r.content)}")
rec("robots.txt / llms.txt", c.get(SITE+"/robots.txt").status_code==200 and "Sitemap: https://safeisol.ru/sitemap.xml" in c.get(SITE+"/robots.txt").text and c.get(SITE+"/llms.txt").status_code==200, "both 200")

# logo alias / og:image
a=c.get(SITE+"/static/logo.webp"); b=c.get(SITE+"/static/main/media/logo.webp")
sha=lambda x: hashlib.sha256(x).hexdigest()
rec("/static/logo.webp alias 200 and identical to media/logo.webp", a.status_code==200 and b.status_code==200 and sha(a.content)==sha(b.content), f"alias={a.status_code} {len(a.content)}B sha={sha(a.content)[:16]} media={b.status_code} {len(b.content)}B sha={sha(b.content)[:16]}")
cat=c.get(SITE+"/catalog/"); about=c.get(SITE+"/about/")
rec("catalog/about og:image uses /static/logo.webp and it resolves", "https://safeisol.ru/static/logo.webp" in cat.text and "https://safeisol.ru/static/logo.webp" in about.text and a.status_code==200, "og:image preserved; URL 200")

# headers
def hdrs(path):
    r=c.get(SITE+path); return r
r=hdrs("/"); rec("/ headers X-Content-Type-Options/Referrer-Policy", r.headers.get("x-content-type-options")=="nosniff" and "strict-origin-when-cross-origin" in (r.headers.get("referrer-policy") or ""), f"xcto={r.headers.get('x-content-type-options')} rp={r.headers.get('referrer-policy')}")
r=hdrs("/static/main/media/logo-ico.png"); rec("static file headers X-Content-Type-Options/Referrer-Policy", r.status_code==200 and r.headers.get("x-content-type-options")=="nosniff" and "strict-origin-when-cross-origin" in (r.headers.get("referrer-policy") or ""), f"status={r.status_code} cache={r.headers.get('cache-control')} xcto={r.headers.get('x-content-type-options')} rp={r.headers.get('referrer-policy')}")
m=re.search(r'src="(/_nuxt/[^"]+\.js)"', home.text); nuxt_path=m.group(1) if m else None
r=hdrs(nuxt_path) if nuxt_path else None
rec("_nuxt asset immutable cache + security headers", r is not None and r.status_code==200 and "immutable" in (r.headers.get("cache-control") or "") and r.headers.get("x-content-type-options")=="nosniff" and "strict-origin-when-cross-origin" in (r.headers.get("referrer-policy") or ""), f"path={nuxt_path} status={r.status_code if r else None} cache={r.headers.get('cache-control') if r else None}")

# API through Nginx
r=c.get(SITE+"/api/products/", headers={"Origin":"https://evil.example"})
try: n=len(r.json())
except Exception: n=None
rec("8080 /api/products/ 200, 7 products, no ACAO", r.status_code==200 and n==7 and r.headers.get("access-control-allow-origin") is None, f"status={r.status_code} count={n} ACAO={r.headers.get('access-control-allow-origin')!r}")
r=c.post(SITE+"/api/send_contacts/", data={"name":"QA Docker Invalid","phone":"+70000000000","email":"not-an-email"})
rec("8080 POST /api/send_contacts/ invalid -> 400 JSON", r.status_code==400 and r.json().get("success") is False and "email" in r.json().get("errors",{}), f"status={r.status_code} body={r.text[:160]}")
r=c.post(SITE+"/form/", data={"name":"QA Docker Alias","phone":"+70000000000","email":"not-an-email"})
rec("8080 POST /form/ alias invalid -> 400 JSON", r.status_code==400 and r.json().get("success") is False, f"status={r.status_code} body={r.text[:160]}")
r=c.post(SITE+"/api/track/", headers={"Content-Type":"application/json","User-Agent":"QA-Docker-Client/1.0"}, cookies={"visitor_id":"qa-docker-reverify","session_id":"qa-docker-session"}, json={"event_type":"page_view","url":"http://127.0.0.1:8080/qa-docker-reverify/","metadata":{"source":"qa-docker"}})
rec("8080 POST /api/track/ valid -> 200 (one QA tracker row added)", r.status_code==200 and r.json().get("success") is True, f"status={r.status_code} body={r.text[:120]}")
r=c.post(SITE+"/api/track/", json={"event_type":"not_a_real_type","url":"/x/"})
rec("8080 POST /api/track/ invalid -> 400", r.status_code==400 and r.json().get("success") is False, f"status={r.status_code} body={r.text[:120]}")

# API direct 8100
r=api.get("/healthz"); rec("8100 /healthz 200", r.status_code==200 and r.json().get("status")=="ok", f"status={r.status_code} body={r.text[:80]}")
r=api.get("/api/products/"); rec("8100 /api/products/ 200 x7", r.status_code==200 and len(r.json())==7, f"status={r.status_code} count={len(r.json())}")
r=api.get("/admin/"); rec("8100 /admin/ 404", r.status_code==404, f"status={r.status_code}")
r=api.get("/api/products/", headers={"Origin":"https://evil.example"}); rec("8100 no CORS wildcard", r.headers.get("access-control-allow-origin") is None, f"ACAO={r.headers.get('access-control-allow-origin')!r}")
r=api.get("/docs"); rec("8100 /docs reachable", r.status_code==200, f"status={r.status_code}")

# Mailpit
m=httpx.get(MAILPIT+"/api/v1/messages?limit=50", trust_env=False, timeout=20.0)
data=m.json() if m.status_code==200 else {}
msgs=data.get("messages",[])
rec("Mailpit API reachable with 3 messages", m.status_code==200 and data.get("total")==3 and len(msgs)==3, f"status={m.status_code} total={data.get('total')} count={data.get('count')}")
for msg in msgs:
    to=",".join(x.get("Address","") for x in (msg.get("To") or []))
    print("  mail:", msg.get("Subject"), "| to", to, "| from", (msg.get("From") or {}).get("Address"), "| created", msg.get("Created"))

out={"site":SITE,"api":API,"mailpit":MAILPIT,"checks":rows,"pages":page_details,"mailpit_total":data.get("total"),"mailpit_subjects":[x.get("Subject") for x in msgs],"nuxt_asset":nuxt_path}
(QA/"docker_reverify_results.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print("\nRESULT:", "PASS" if all(r["ok"] for r in rows) else "FAIL", f"checks={len(rows)} failed={sum(1 for r in rows if not r['ok'])}")