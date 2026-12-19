
import sqlite3, sys, json
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
QA=Path("qa/evidence").resolve()
tmp=Path((QA/"tmpdir.txt").read_text(encoding="utf-8-sig").strip())
con=sqlite3.connect(str(tmp/"qa-throwaway.db")); con.row_factory=sqlite3.Row
print("--- all rows with the mismatch cookie pair ---")
for r in con.execute("select id,event_type,url,visitor_id,session_id,created_at from tracker_events where visitor_id=? order by id", ("3fa6e132732eb187df299a1001a1d39d",)):
    print(dict(r))
print("--- rows 190..212 ---")
for r in con.execute("select id,event_type,url,visitor_id,session_id,created_at from tracker_events where id between 190 and 212 order by id"):
    print(dict(r))
