#!/usr/bin/env python
"""QA HTTP probe for the local Safeisol API on 127.0.0.1:8100.

Uses only the throwaway SQLite DB created for QA; sends no real email.
Run: backend/.venv/Scripts/python.exe qa/evidence/api_probe.py
"""
from __future__ import annotations
import json, sqlite3, sys
from pathlib import Path
import httpx

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE = "http://127.0.0.1:8100"
QA = Path(__file__).resolve().parent
tmp = Path((QA / "tmpdir.txt").read_text(encoding="utf-8-sig").strip())
db_path = tmp / "qa-throwaway.db"
# Reset only the QA throwaway tables so the probe is repeatable (never production).
_init = sqlite3.connect(str(db_path))
_init.execute("DELETE FROM tracker_events")
_init.execute("DELETE FROM contact_requests")
_init.commit()
_init.close()
client = httpx.Client(base_url=BASE, timeout=15.0, trust_env=False)
log = []

def rec(name, status, detail):
    log.append({"check": name, "status": status, "detail": detail})
    print(f"[{status}] {name}: {detail}")

# --- health / products ---
r = client.get("/healthz")
rec("GET /healthz", r.status_code, r.text[:200])

r = client.get("/api/products/")
data = r.json() if r.headers.get("content-type","").startswith("application/json") else None
if isinstance(data, list):
    keys = sorted(data[0].keys()) if data else []
    rec("GET /api/products/", r.status_code,
        f"count={len(data)} keys={keys} first_url={data[0].get('url') if data else None} "
        f"all_urls_ok={all(isinstance(p.get('url'),str) and p['url'].startswith('/product/') and p['url'].endswith('/') for p in data)}")
else:
    rec("GET /api/products/", r.status_code, r.text[:300])

# --- no admin / auth / wildcard CORS ---
for path in ("/admin/", "/admin", "/api/admin/", "/django-admin/", "/api/auth/login/"):
    r = client.get(path)
    rec(f"GET {path} (must not exist)", r.status_code, r.text[:80].replace("\n"," "))

r = client.get("/openapi.json")
paths = sorted(r.json().get("paths", {}).keys()) if r.status_code == 200 else []
rec("OpenAPI paths", r.status_code, json.dumps(paths))
security = r.json().get("components", {}).get("securitySchemes", {}) if r.status_code == 200 else {}
rec("OpenAPI securitySchemes (expect none)", 200, json.dumps(security))

r = client.get("/api/products/", headers={"Origin": "https://evil.example"})
acao = r.headers.get("access-control-allow-origin")
rec("CORS: GET with Origin", r.status_code, f"ACAO={acao!r} (expect None)")
r = client.options("/api/send_contacts/", headers={
    "Origin": "https://evil.example",
    "Access-Control-Request-Method": "POST",
    "Access-Control-Request-Headers": "content-type",
})
rec("CORS: OPTIONS preflight", r.status_code,
    f"ACAO={r.headers.get('access-control-allow-origin')!r} ACAM={r.headers.get('access-control-allow-methods')!r} body={r.text[:100]!r}")

# --- contacts: 5/hour/IP, alias /form/, valid + invalid ---
c1 = client.post("/api/send_contacts/", data={
    "name": "QA Probe A", "phone": "+7 900 000-00-01", "email": "qa-a@example.com",
    "comment": "QA throwaway", "page_title": "QA Catalog"})
rec("POST /api/send_contacts/ valid (A)", c1.status_code, c1.text[:200])

c2 = client.post("/api/send_contacts/", data={
    "name": "QA Invalid", "phone": "+7 900 000-00-02", "email": "not-an-email"})
rec("POST /api/send_contacts/ invalid email", c2.status_code, c2.text[:300])

c3 = client.post("/form/", data={
    "name": "QA Probe B", "phone": "+7 900 000-00-03", "email": "qa-b@example.com"})
rec("POST /form/ alias valid (B)", c3.status_code, c3.text[:200])

c4 = client.post("/api/send_contacts/", json={
    "name": "QA Probe C", "phone": "+7 900 000-00-04", "email": "qa-c@example.com"})
rec("POST /api/send_contacts/ JSON valid (C)", c4.status_code, c4.text[:200])

c5 = client.post("/form/", data={
    "name": "QA Probe D", "phone": "+7 900 000-00-05", "email": "qa-d@example.com"})
rec("POST /form/ alias valid (D)", c5.status_code, c5.text[:200])

c6 = client.post("/api/send_contacts/", data={
    "name": "QA Over Limit", "phone": "+7 900 000-00-06", "email": "qa-e@example.com"})
rec("POST /api/send_contacts/ over limit (E)", c6.status_code,
    f"Retry-After={c6.headers.get('retry-after')} body={c6.text[:200]}")

# --- tracker: valid, invalid, cookies ---
t1 = client.post("/api/track/", cookies={"visitor_id": "qa-visitor-123", "session_id": "qa-session-456"},
                 headers={"User-Agent": "QA-Probe/1.0"},
                 json={"event_type": "page_view", "url": "/catalog/",
                       "metadata": {"source": "qa", "n": 7}, "product": "qa-product", "category": "1"})
rec("POST /api/track/ valid with cookies", t1.status_code, t1.text[:200])

t2 = client.post("/api/track/", json={"event_type": "page_view"})
rec("POST /api/track/ missing url", t2.status_code, t2.text[:200])

t3 = client.post("/api/track/", json={"url": "/catalog/"})
rec("POST /api/track/ missing event_type", t3.status_code, t3.text[:200])

t4 = client.post("/api/track/", json={"event_type": "definitely_not_real", "url": "/catalog/"})
rec("POST /api/track/ unknown event_type", t4.status_code, t4.text[:200])

t5 = client.post("/api/track/", content=b"{not json", headers={"Content-Type": "application/json"})
rec("POST /api/track/ malformed JSON", t5.status_code, t5.text[:200])

# Tracker rate limit: 120/min. 5 calls above consumed 5 tokens (all pass the limiter first).
allowed = 0
first_429 = None
for i in range(125):
    rr = client.post("/api/track/", json={"event_type": "scroll_depth", "url": f"/qa-rate/{i}/",
                                          "metadata": {"i": i}})
    if rr.status_code == 200:
        allowed += 1
    else:
        first_429 = {"i": i, "status": rr.status_code, "retry_after": rr.headers.get("retry-after"),
                     "body": rr.text[:160]}
        break
rec("Tracker rate limit (120/min incl. earlier 5 calls)", 200,
    f"additional_allowed={allowed} first_rejected={first_429} total_allowed={5+allowed}")

# --- DB inspection ---
con = sqlite3.connect(db_path)
con.row_factory = sqlite3.Row
contacts = [dict(x) for x in con.execute(
    "SELECT id,name,phone,email,comment,page_title,status,error_message,created_at FROM contact_requests ORDER BY id")]
trackers = [dict(x) for x in con.execute(
    "SELECT id,event_type,url,product,category,metadata,ip_address,user_agent,visitor_id,session_id FROM tracker_events ORDER BY id")]
tables = [x[0] for x in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
con.close()
rec("SQLite tables", 200, json.dumps(tables))
rec("SQLite contact_requests", 200,
    f"count={len(contacts)} names={[c['name'] for c in contacts]} statuses={[c['status'] for c in contacts]} "
    f"errors={[c['error_message'] for c in contacts]}")
first = trackers[0] if trackers else {}
rec("SQLite tracker_events", 200,
    f"count={len(trackers)} first={{event_type:{first.get('event_type')},url:{first.get('url')},"
    f"visitor_id:{first.get('visitor_id')},session_id:{first.get('session_id')},metadata:{first.get('metadata')},"
    f"ip:{first.get('ip_address')},ua:{first.get('user_agent')},product:{first.get('product')},category:{first.get('category')}}}")
rec("SQLite tracker distinct event types", 200,
    json.dumps(sorted({t['event_type'] for t in trackers})))

out = {"base": BASE, "db": str(db_path), "checks": log,
       "contacts_rows": contacts, "tracker_count": len(trackers), "tracker_first": first}
(QA / "api_probe_results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"\nWrote {QA / 'api_probe_results.json'}")