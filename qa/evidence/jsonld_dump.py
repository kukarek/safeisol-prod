import json, sys
from pathlib import Path
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
PUB = Path(__file__).resolve().parents[2] / "frontend" / ".output" / "public"
for name, rel in [("home","index.html"),("catalog","catalog/index.html"),("category","category/termochehly/index.html"),("product","product/tiermochiekhly-vzryvozashchishchionnyie-safeisol-ex/index.html"),("about","about/index.html"),("contacts","contacts/index.html"),("services","services/index.html"),("service","services/sborka-i-montazh-oborudovaniya-po-proektu-zakazchika/index.html"),("404","404/index.html")]:
    html = (PUB/rel).read_text(encoding="utf-8")
    import re
    lds = re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S)
    print(f"\n===== {name} =====")
    for blob in lds:
        try:
            print(json.dumps(json.loads(blob), ensure_ascii=False)[:1600])
        except Exception as e:
            print("UNPARSEABLE", e, blob[:200])
