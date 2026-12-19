#!/usr/bin/env python
"""Round-2 QA: duplicate contract on isolated FastAPI/SQLite instance A (8200)."""
from __future__ import annotations
import json, sqlite3, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
import httpx

try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
QA = Path(__file__).resolve().parent
RUN = Path((QA/"r2-rundir.txt").read_text().strip())
DB = RUN/"dupe.db"
BASE = "http://127.0.0.1:8200"
EXPECTED_409 = '{"success":false,"code":"duplicate","message":"Заявка уже отправлена."}'
c = httpx.Client(base_url=BASE, timeout=20.0, trust_env=False)
checks=[]
def rec(name, ok, detail=""):
    checks.append({"check":name,"ok":bool(ok),"detail":str(detail)})
    print(("PASS " if ok else "FAIL ")+name+": "+str(detail)[:500])
def db_count():
    con=sqlite3.connect(DB); n=con.execute("select count(*) from contact_requests").fetchone()[0]; con.close(); return n
def db_rows():
    con=sqlite3.connect(DB); rows=con.execute("select id,name,phone,email,comment,page_title,status,fingerprint,created_at from contact_requests order by id").fetchall(); con.close(); return rows

A = {"name":"QA R2 Lead A","phone":"+7 (900) 111-22-33","email":"QA.R2.A@Example.com",
     "comment":"Хочу КП срочно","page_title":"QA Round2 Dupe Page A"}
r=c.post("/api/send_contacts/", data=A)
rec("First lead A accepted", r.status_code==200 and r.json()=={"success":True}, f"status={r.status_code} body={r.text[:160]} count={db_count()}")
rec("Exactly one row after first lead", db_count()==1, f"count={db_count()}")

DUP = {"name":"  qa   r2 lead a  ","phone":"7 900 111 22 33","email":"qa.r2.a@example.com",
       "comment":"  хочу   кп\nсрочно  ","page_title":"Different Page Title"}
r=c.post("/api/send_contacts/", data=DUP, headers={"User-Agent":"QA-R2-Duplicate-Caller/2","X-Forwarded-For":"203.0.113.9"})
rec("Identical lead with case/whitespace/phone formatting changes -> 409",
    r.status_code==409 and r.text==EXPECTED_409, f"status={r.status_code} body={r.text!r} count={db_count()}")
rec("Different page_title still duplicate (409) in same request", r.status_code==409, f"status={r.status_code}")
rec("No second row after duplicate", db_count()==1, f"count={db_count()}")
r=c.post("/api/send_contacts/", data={**A, "page_title":"Yet Another Title"})
rec("Duplicate with another page_title -> 409", r.status_code==409 and r.text==EXPECTED_409, f"status={r.status_code} body={r.text!r}")
r=c.post("/form/", data=DUP)
rec("Duplicate via /form/ alias -> 409 (same body)", r.status_code==409 and r.text==EXPECTED_409, f"status={r.status_code} body={r.text!r} count={db_count()}")
rec("Still one row after alias duplicate", db_count()==1, f"count={db_count()}")

# Different identifiers must be allowed.
B = {**A, "email":"qa.r2.b@example.com"}
r=c.post("/api/send_contacts/", data=B)
rec("Different email allowed -> 200", r.status_code==200, f"status={r.status_code} count={db_count()}")
C = {**A, "phone":"+7 (900) 111-22-44"}
r=c.post("/api/send_contacts/", data=C)
rec("Different phone allowed -> 200", r.status_code==200, f"status={r.status_code} count={db_count()}")
D = {**A, "name":"QA R2 Lead D"}
r=c.post("/api/send_contacts/", data=D)
rec("Different name allowed -> 200", r.status_code==200, f"status={r.status_code} count={db_count()}")
rec("Four rows total after four distinct leads (A,B,C,D)", db_count()==4, f"count={db_count()}")

# Window expiry: age A beyond 24h, then the identical lead must be accepted again.
rows=db_rows()
Arow=[x for x in rows if x[1]=="QA R2 Lead A"][0]
aged=(datetime.now(timezone.utc)-timedelta(hours=25)).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S.%f")
con=sqlite3.connect(DB); con.execute("update contact_requests set created_at=? where id=?", (aged, Arow[0])); con.commit(); con.close()
r=c.post("/api/send_contacts/", data={**A, "page_title":"After Window"})
rec("Identical lead after 24h window -> accepted again (200)", r.status_code==200, f"status={r.status_code} count={db_count()} body={r.text[:120]}")
rec("Row count increased by one after window expiry", db_count()==5, f"count={db_count()}")

rows=db_rows()
print("rows:")
for row in rows: print(" ", row[:7], "fp="+str(row[7])[:12], "created="+str(row[8]))
out={"base":BASE,"db":str(DB),"expected_409":EXPECTED_409,"checks":checks,"rows":rows}
(QA/"r2-dup-contract-results.json").write_text(json.dumps(out,ensure_ascii=False,indent=2,default=str),encoding="utf-8")
print("RESULT:", "PASS" if all(x["ok"] for x in checks) else "FAIL", "checks=",len(checks),"failed=",sum(1 for x in checks if not x["ok"]))
