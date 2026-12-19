#!/usr/bin/env python
"""Round-2 QA: shared contact rate limit (5/hour) on isolated instance B (8201)."""
from __future__ import annotations
import json, sqlite3, sys
from pathlib import Path
import httpx

try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
QA=Path(__file__).resolve().parent
RUN=Path((QA/"r2-rundir.txt").read_text().strip()); DB=RUN/"rate.db"
BASE="http://127.0.0.1:8201"
EXPECTED_409='{"success":false,"code":"duplicate","message":"Заявка уже отправлена."}'
EXPECTED_429={"detail":"Слишком много заявок. Попробуйте позже."}
c=httpx.Client(base_url=BASE, timeout=20.0, trust_env=False)
checks=[]
def rec(name, ok, detail=""):
    checks.append({"check":name,"ok":bool(ok),"detail":str(detail)})
    print(("PASS " if ok else "FAIL ")+name+": "+str(detail)[:500])
def count():
    con=sqlite3.connect(DB); n=con.execute("select count(*) from contact_requests").fetchone()[0]; con.close(); return n
def lead(n):
    return {"name":f"QA R2 Rate {n}","phone":f"+7 (902) 200-00-0{n}","email":f"qa.r2.rate{n}@example.com",
            "comment":f"rate limit test {n}","page_title":f"Rate Page {n}"}
A=lead(1); B=lead(2); C=lead(3); D=lead(4); E=lead(5)
# 1
r=c.post("/api/send_contacts/", data=A); rec("1: valid lead A via /api/send_contacts/", r.status_code==200, f"status={r.status_code} count={count()}")
# 2
r=c.post("/form/", data=B); rec("2: valid lead B via /form/", r.status_code==200, f"status={r.status_code} count={count()}")
# 3 duplicate of A (consumes quota)
dup={"name":"  qa r2 rate 1 ","phone":"7 902 200 00 01","email":"QA.R2.RATE1@example.com","comment":"  RATE LIMIT TEST 1 ","page_title":"Different"}
r=c.post("/api/send_contacts/", data=dup)
rec("3: duplicate of A via /api/send_contacts/ -> 409", r.status_code==409 and r.text==EXPECTED_409, f"status={r.status_code} body={r.text!r} count={count()}")
# 4
r=c.post("/form/", data=C); rec("4: valid lead C via /form/ (duplicate attempt counted)", r.status_code==200, f"status={r.status_code} count={count()}")
# 5
r=c.post("/api/send_contacts/", data=D); rec("5: valid lead D via /api/send_contacts/", r.status_code==200, f"status={r.status_code} count={count()}")
# 6 -> 429
r=c.post("/form/", data=E)
try: body=r.json()
except Exception: body=None
retry=r.headers.get("retry-after")
rec("6: sixth request across both endpoints -> 429 with Retry-After + detail",
    r.status_code==429 and body==EXPECTED_429 and retry is not None and retry.isdigit() and int(retry)>0,
    f"status={r.status_code} body={body} Retry-After={retry!r} count={count()}")
# 7 -> other endpoint still 429 (shared bucket proven)
r=c.post("/api/send_contacts/", data=E)
try: body2=r.json()
except Exception: body2=None
rec("7: other endpoint also 429 (shared bucket)", r.status_code==429 and body2==EXPECTED_429, f"status={r.status_code} body={body2} Retry-After={r.headers.get('retry-after')!r}")
rec("Only four rows created (A,B,C,D); duplicate and 429s added none", count()==4, f"count={count()}")
con=sqlite3.connect(DB); rows=con.execute("select id,name,email,status from contact_requests order by id").fetchall(); con.close()
out={"base":BASE,"db":str(DB),"checks":checks,"rows":rows,"expected_429":EXPECTED_429}
(QA/"r2-rate-limit-results.json").write_text(json.dumps(out,ensure_ascii=False,indent=2,default=str),encoding="utf-8")
print("rows:", rows)
print("RESULT:", "PASS" if all(x["ok"] for x in checks) else "FAIL", "checks=",len(checks),"failed=",sum(1 for x in checks if not x["ok"]))
