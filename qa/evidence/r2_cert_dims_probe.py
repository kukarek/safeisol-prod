import json,re,sys,httpx
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
certs=json.load(open("content/certificates.json",encoding="utf-8"))
print("content cert count",len(certs),"keys",sorted(certs[0].keys()))
for base,label in [("frontend/.output/public/about/certificates/index.html","host-build"),(None,"docker")]:
    if base:
        html=Path(base).read_text(encoding="utf-8")
    else:
        r=httpx.get("http://127.0.0.1:8080/about/certificates/",trust_env=False,timeout=20); html=r.text
    m=re.search(r'<div class="certificates-content">(.*?)</div>\s*</div>\s*</div>', html, re.S)
    print("===",label,"===")
    print("section found", bool(m))
    seg = m.group(1) if m else html
    imgs=re.findall(r'<img[^>]*>', seg)
    print("imgs",len(imgs))
    for tag in imgs[:4]: print(" ",tag[:260])
    print("with width attr:",sum(1 for t in imgs if ' width=' in t),"with height:",sum(1 for t in imgs if ' height=' in t))
grep=[]
import subprocess
for root in ["frontend/lib","frontend/modules","frontend/utils","frontend/components","frontend/pages"]:
    p=Path(root)
    for f in p.rglob("*"):
        if f.suffix in (".ts",".vue"):
            t=f.read_text(encoding="utf-8",errors="ignore")
            if "cert.width" in t or "cert.height" in t or "certificates.json" in t and "width" in t:
                grep.append(str(f))
print("files referencing cert width/height:",grep)
