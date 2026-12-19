import sqlite3, sys
from pathlib import Path
QA = Path(__file__).resolve().parent
tmp = Path((QA / "tmpdir.txt").read_text(encoding="utf-8").strip())
p = tmp / "qa-throwaway.db"
print("tmp=", repr(str(tmp)))
print("db=", repr(str(p)), "exists=", p.exists(), "size=", p.stat().st_size if p.exists() else None)
try:
    c = sqlite3.connect(str(p))
    print("tables=", [r[0] for r in c.execute("select name from sqlite_master where type='table'")])
    print("contacts=", c.execute("select count(*) from contact_requests").fetchone())
    print("trackers=", c.execute("select count(*) from tracker_events").fetchone())
except Exception as e:
    print("ERR", type(e).__name__, e)
