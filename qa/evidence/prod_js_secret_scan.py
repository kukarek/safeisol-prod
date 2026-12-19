import re, sys, httpx
from urllib.parse import urljoin
sys.stdout.reconfigure(encoding="utf-8")
SITE="https://safeisol.ru"
markers=["SMTP_PASSWORD","DATABASE_URL","SECRET_KEY","postgresql://","redis://","AWS_SECRET_ACCESS_KEY"]
h=httpx.get(SITE+"/",trust_env=False,timeout=30).text
assets=sorted(set(re.findall(r'(/_nuxt/[^"\']+\.js)', h)))
found=[]; scanned=0; total=0
for a in assets:
    r=httpx.get(SITE+a,trust_env=False,timeout=30)
    scanned+=1; total+=len(r.content)
    hits=[m for m in markers if m in r.text]
    if hits: found.append((a,hits))
print("js_assets_scanned:", scanned, "bytes:", total, "credential_markers_found:", found)
# scan the document HTML itself too
print("home_markers_found:", [m for m in markers if m in h])
