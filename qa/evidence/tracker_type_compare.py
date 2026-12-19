import re,sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0,"backend")
legacy=open("main/models.py",encoding="utf-8").read()
m=re.search(r"EVENT_TYPES\s*=\s*\[(.*?)\]",legacy,re.S)
items=re.findall(r"\(\s*['\"]([a-z_]+)['\"]\s*,",m.group(1)) if m else []
print("legacy_event_types_count=",len(items))
print("legacy_event_types=",items)
from app.models import TRACKER_EVENT_TYPE_VALUES
print("new_event_types_count=",len(TRACKER_EVENT_TYPE_VALUES))
print("same_as_legacy=", list(TRACKER_EVENT_TYPE_VALUES)==items)
