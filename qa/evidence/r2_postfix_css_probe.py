import re,sys,httpx
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
print("=== source nuxt.css ===")
print(Path("frontend/assets/css/nuxt.css").read_text(encoding="utf-8"))
print("=== host .output inline CSS contains fix? ===")
for p in ["frontend/.output/public/about/certificates/index.html","frontend/.output/public/index.html"]:
    h=Path(p).read_text(encoding="utf-8",errors="ignore")
    print(p, "minmax(0,1fr):", "minmax(0,1fr)" in h, "| min-width:0:", "min-width:0" in h, "| .content .main:", ".content .main" in h or ".content .main{" in h)
print("=== live 8080 certificates page fix snippets ===")
r=httpx.get("http://127.0.0.1:8080/about/certificates/", trust_env=False, timeout=20)
h=r.text
print("status", r.status_code, "bytes", len(h))
for pat in ["minmax(0,1fr)","minmax(0, 1fr)","min-width:0","min-width: 0",".content .main",".content>.main",".content .main{"]:
    print(pat, "->", pat in h)
for m in re.finditer(r"[^{}]{0,80}certificates-content[^{}]{0,160}\{[^}]{0,250}\}", h):
    print("CSS-SNIP:", m.group(0)[:360].replace("\n"," "))
