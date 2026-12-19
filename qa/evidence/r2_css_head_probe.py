import re,httpx,sys
sys.stdout.reconfigure(encoding="utf-8")
for label,url in [("docker","http://127.0.0.1:8080/about/certificates/"),("host-file","file:///C:/Users/mik16/Documents/Projects/safeisol/frontend/.output/public/about/certificates/index.html")]:
    try:
        if url.startswith("http"):
            r=httpx.get(url,trust_env=False,timeout=20); html=r.text
        else:
            html=open(url.replace("file:///",""),encoding="utf-8").read()
    except Exception as e:
        print(label,"ERR",e); continue
    head=html.split("</head>")[0]
    print("===",label,"===")
    for m in re.findall(r'<(?:link|style)[^>]*>', head):
        if "stylesheet" in m or "style" in m: print(m[:300])
    print("has in body before hydration? page-css in head:", 'href="/css/pages/about.css' in head, "data-hid=page-css:", 'data-hid="page-css"' in head)
