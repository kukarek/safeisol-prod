import re,httpx,sys
sys.stdout.reconfigure(encoding="utf-8")
for host in ("https://safeisol.ru/","https://safeisol.ru/about/"):
    h=httpx.get(host,trust_env=False,timeout=30).text
    print("=====",host,"=====")
    for m in re.finditer(r'111835805|mc\.yandex\.ru|ym\(', h):
        ctx=h[max(0,m.start()-550):m.start()+700].replace("\n"," ")
        print("SNIP:",ctx[:1400])
        print("---")
        break
    # print script tags containing 111835805 or mc.yandex
    for tag in re.findall(r'<script[^>]*>.*?</script>', h, re.S):
        if '111835805' in tag or 'mc.yandex.ru' in tag:
            print("SCRIPT:", tag[:1500])
    for tag in re.findall(r'<noscript[^>]*>.*?</noscript>', h, re.S):
        if '111835805' in tag or 'mc.yandex.ru' in tag:
            print("NOSCRIPT:", tag[:500])
