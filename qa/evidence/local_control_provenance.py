import re, sys, httpx
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
h=httpx.get("http://127.0.0.1:3200/",trust_env=False,timeout=20).text
i=Path("frontend/.output/public/index.html").read_text(encoding="utf-8",errors="ignore")
mb=lambda s: re.search(r'buildId:"([^"]+)', s)
ma=lambda s: re.search(r'/_nuxt/([A-Za-z0-9_-]+\.js)', s)
print("3200 buildId", mb(h).group(1) if mb(h) else None)
print("local buildId", mb(i).group(1) if mb(i) else None)
print("3200 asset", ma(h).group(1) if ma(h) else None)
print("local asset", ma(i).group(1) if ma(i) else None)
