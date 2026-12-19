#!/usr/bin/env python
"""Round-2 QA: one notification for a new lead, none for a duplicate (isolated API C + temp Mailpit)."""
from __future__ import annotations
import json, sqlite3, sys, time
from pathlib import Path
import httpx

try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
QA=Path(__file__).resolve().parent
RUN=Path((QA/"r2-rundir.txt").read_text().strip()); DB=RUN/"notify.db"
BASE="http://127.0.0.1:8202"; MAIL="http://127.0.0.1:8026"
EXPECTED_409='{"success":false,"code":"duplicate","message":"Заявка уже отправлена."}'
c=httpx.Client(base_url=BASE, timeout=30.0, trust_env=False)
m=httpx.Client(base_url=MAIL, timeout=20.0, trust_env=False)
checks=[]
def rec(name, ok, detail=""):
    checks.append({"check":name,"ok":bool(ok),"detail":str(detail)})
    print(("PASS " if ok else "FAIL ")+name+": "+str(detail)[:500])
def db_state():
    con=sqlite3.connect(DB); rows=con.execute("select id,name,email,status,error_message from contact_requests order by id").fetchall(); con.close(); return rows
def mail_total():
    r=m.get("/api/v1/messages?limit=50"); d=r.json() if r.status_code==200 else {}; return d.get("total"), d.get("messages",[])
N={"name":"QA R2 Notify Lead","phone":"+7 (903) 300-00-01","email":"qa.r2.notify@example.com",
   "comment":"one notification only","page_title":"Notify Page"}
total0,_=mail_total(); rec("Temp Mailpit starts empty", total0==0, f"total={total0}")
r=c.post("/api/send_contacts/", data=N)
rec("New lead accepted (200)", r.status_code==200, f"status={r.status_code} body={r.text[:120]}")
if r.status_code==200:
    # Eager task runs inside the request; poll briefly in case of async completion.
    for _ in range(30):
        rows=db_state(); total,msgs=mail_total()
        if total==1 and len(rows)==1 and rows[0][3]=="sent": break
        time.sleep(0.2)
    rows=db_state(); total,msgs=mail_total()
    rec("One DB row, status sent, no error", len(rows)==1 and rows[0][3]=="sent" and rows[0][4]=="", f"rows={rows}")
    rec("Exactly one Mailpit message after new lead", total==1 and len(msgs)==1, f"total={total} subjects={[x.get('Subject') for x in msgs]}")
    if msgs:
        msg=msgs[0]
        to=",".join(x.get("Address","") for x in (msg.get("To") or []))
        rec("Mailpit message has expected subject/from/to",
            msg.get("Subject")=="Новая заявка!" and (msg.get("From") or {}).get("Address")=="site@safeisol.local" and to=="owner@safeisol.local",
            f"subject={msg.get('Subject')!r} from={(msg.get('From') or {}).get('Address')} to={to}")
    dup={**N,"name":"  qa   r2 notify lead ","phone":"7 903 300 00 01","email":"QA.R2.NOTIFY@EXAMPLE.COM","comment":"  ONE   NOTIFICATION ONLY ","page_title":"Different"}
    r2=c.post("/api/send_contacts/", data=dup)
    rec("Identical duplicate -> 409 exact body", r2.status_code==409 and r2.text==EXPECTED_409, f"status={r2.status_code} body={r2.text!r}")
    time.sleep(1.2)
    rows2=db_state(); total2,msgs2=mail_total()
    rec("Still one DB row after duplicate", len(rows2)==1, f"rows={rows2}")
    rec("Still exactly one Mailpit message after duplicate (no duplicate notification)", total2==1 and len(msgs2)==1, f"total={total2} rows={len(rows2)}")
else:
    rec("Lead submission failed; cannot verify notification", False, f"status={r.status_code} body={r.text[:300]}")
out={"base":BASE,"mailpit":MAIL,"db":str(DB),"checks":checks,"mail_total":mail_total()[0],"rows":db_state()}
(QA/"r2-notify-results.json").write_text(json.dumps(out,ensure_ascii=False,indent=2,default=str),encoding="utf-8")
print("RESULT:", "PASS" if all(x["ok"] for x in checks) else "FAIL", "checks=",len(checks),"failed=",sum(1 for x in checks if not x["ok"]))
