#!/usr/bin/env python
"""Read-only production browser checks for safeisol.ru.

All non-safeisol.ru requests are intercepted/fulfilled (Metrika/ads never leave the browser);
/api/track/ is fulfilled with 200 so QA does not write analytics.
"""
from __future__ import annotations
import json, re, shutil, sys, tempfile
from pathlib import Path
from urllib.parse import urlsplit
import httpx
from playwright.sync_api import sync_playwright

try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
SITE="https://safeisol.ru"; QA=Path(__file__).resolve().parent; SHOTS=QA.parent/"screenshots"
profile=tempfile.mkdtemp(prefix="safeisol-qa-prod-")
checks=[]; console_errors=[]; page_errors=[]; failed_requests=[]; blocked=[]; tracker_intercepts=[]
def rec(name, ok, detail=""):
    checks.append({"check":name,"ok":bool(ok),"detail":str(detail)})
    print(("PASS " if ok else "FAIL ")+name+": "+str(detail)[:700])

# Get the production sitemap read-only for slugs/paths.
sm = httpx.get(SITE + "/sitemap.xml", timeout=30.0, trust_env=False)
locs = re.findall(r"<loc>([^<]+)</loc>", sm.text)
paths = [l[len(SITE):] for l in locs if l.startswith(SITE)]
product_paths = [p for p in paths if p.startswith("/product/")]
service_paths = [p for p in paths if p.startswith("/services/") and p != "/services/"]

with sync_playwright() as pw:
    ctx = pw.chromium.launch_persistent_context(profile, channel="chrome", headless=True, viewport={"width":1366,"height":900}, locale="ru-RU")
    def route_handler(route):
        req = route.request
        url = req.url
        try: host = urlsplit(url).hostname or ""
        except Exception: host = ""
        if host == "safeisol.ru" and urlsplit(url).path.rstrip("/") == "/api/track":
            tracker_intercepts.append({"url": url, "method": req.method})
            route.fulfill(status=200, content_type="application/json", body='{"success":true}')
            return
        if host != "safeisol.ru":
            blocked.append({"url": url, "type": req.resource_type})
            if req.resource_type == "script":
                route.fulfill(status=200, content_type="application/javascript", body="")
            else:
                route.fulfill(status=204, body="")
            return
        route.continue_()
    ctx.route("**/*", route_handler)
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.on("console", lambda m: console_errors.append(m.text) if m.type=="error" else None)
    page.on("pageerror", lambda e: page_errors.append(str(e)))
    page.on("requestfailed", lambda r: failed_requests.append({"url": r.url, "failure": r.failure}))
    stylesheet_requests=[]; document_requests=[]
    page.on("request", lambda r: stylesheet_requests.append(r.url) if r.resource_type=="stylesheet" else (document_requests.append(r.url) if r.resource_type=="document" and r.url.startswith(SITE) else None))

    def ready(url, selector):
        resp = page.goto(url, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_selector(selector, timeout=30000)
        page.wait_for_function("() => { const r=document.querySelector('#__nuxt'); return !!(r && r.__vue_app__) }", timeout=30000)
        return resp

    def state():
        return page.evaluate("""() => {
          const ids=['content-desc','content-feature','content-docs'];
          const visible=ids.map(id=>{const el=document.getElementById(id);return !!el && getComputedStyle(el).display!=='none'});
          const links=[...document.querySelectorAll('.product-navbar-li a')];
          return {visible, selected: links.filter(a=>a.classList.contains('selected')).map(a=>a.parentElement.id),
                  classes:Object.fromEntries(links.map(a=>[a.parentElement.id,a.className])),
                  scrollY:window.scrollY, hash:location.hash, pathname:location.pathname};
        }""")

    # --- home ---
    try:
        resp=page.goto(SITE+"/", wait_until="domcontentloaded", timeout=45000)
        page.wait_for_selector(".header"); page.wait_for_function("() => { const r=document.querySelector('#__nuxt'); return !!(r && r.__vue_app__) }")
        page.wait_for_timeout(800)
        title=page.title(); blocked_metrika=[b for b in blocked if "metrika" in b["url"] or "mc.yandex" in b["url"] or "an.yandex" in b["url"]]
        rec("Home 200 with expected title/header/footer/new Nuxt hydration",
            resp.status==200 and title=="Термочехлы SAFEISOL — купить съёмную теплоизоляцию от производителя | Москва" and page.locator(".header").count()==1 and page.locator(".footer").count()==1,
            f"status={resp.status} title={title}")
        rec("Production Metrika 111835805 tag request was intercepted (not sent)",
            len(blocked_metrika)>=1, f"blocked_metrika={blocked_metrika[:5]}")
        page.screenshot(path=str(SHOTS/"prod-home.png"))
    except Exception as e:
        rec("Home exception", False, repr(e))

    # --- product tabs: all product URLs from the production sitemap ---
    try:
        product_results=[]
        for path in product_paths:
            ready(SITE+path, "#main-image")
            page.evaluate("window.scrollTo(0,120)"); page.wait_for_timeout(150)
            scroll0=page.evaluate("window.scrollY"); initial=state()
            ok_initial = initial["visible"]==[True,False,False] and initial["selected"]==["navbar-desc"] and initial["hash"]=="" and scroll0>=100
            tab_ids=[a for a in ("navbar-desc","navbar-feature","navbar-docs") if page.locator("#"+a+" a").count()==1]
            tab_results=[]
            for tab_id in tab_ids:
                page.evaluate("(id)=>{ document.querySelector('#'+id+' a').click(); }", tab_id)
                page.wait_for_timeout(170)
                st=state()
                idx={"navbar-desc":0,"navbar-feature":1,"navbar-docs":2}[tab_id]
                expected=[i==idx for i in range(3)]
                other_ok=all(v=="navbar-link" for k,v in st["classes"].items() if k!=tab_id)
                tab_ok=(st["visible"]==expected and st["selected"]==[tab_id] and st["classes"].get(tab_id)=="selected" and other_ok and st["scrollY"]==scroll0 and st["hash"]=="" and st["pathname"]==path)
                tab_results.append({"tab":tab_id,"ok":tab_ok,"state":st})
            product_results.append({"path":path,"initial_ok":ok_initial,"scroll":scroll0,"tabs":tab_results,"tab_ids":tab_ids})
        rec("All production product tabs: one visible panel, selected class, scroll/hash unchanged",
            len(product_results)==7 and all(p["initial_ok"] and all(t["ok"] for t in p["tabs"]) for p in product_results),
            f"products={len(product_results)} tabs={sum(len(p['tabs']) for p in product_results)} bad={[p for p in product_results if not (p['initial_ok'] and all(t['ok'] for t in p['tabs']))][:1]}")
    except Exception as e:
        rec("Product tabs exception", False, repr(e))
        for p in product_paths:
            print("  product path:", p)

    # --- about <-> certificates ---
    try:
        ready(SITE+"/about/", ".about-side-bar")
        page.evaluate("window.scrollTo(0,700)"); page.wait_for_timeout(200)
        about_scroll=page.evaluate("window.scrollY")
        sidebar=page.evaluate("""() => { const a=document.querySelector('.about-side-bar a[href="/about/certificates/"]'); if(!a) return null; const r=a.getBoundingClientRect(); return {inView:r.bottom>0&&r.top<innerHeight, top:Math.round(r.top)}; }""")
        page.evaluate("""() => {
          window.__pCss=[]; window.__pSnap=()=>[...document.querySelectorAll('link[rel="stylesheet"]')].map(l=>l.getAttribute('href')).join('||');
          window.__pCss.push(window.__pSnap());
          window.__pObs=new MutationObserver(()=>{ const s=window.__pSnap(); if(window.__pCss[window.__pCss.length-1]!==s) window.__pCss.push(s); });
          window.__pObs.observe(document.head,{childList:true,subtree:true,attributes:true,attributeFilter:['href','rel','media']});
        }""")
        css_before=page.evaluate("window.__pSnap()")
        css_before_count=len(stylesheet_requests); doc_before_count=len(document_requests)
        page.evaluate("document.querySelector('.about-side-bar a[href=\"/about/certificates/\"]').click()")
        samples=[]
        for _ in range(14):
            page.wait_for_timeout(50)
            try: samples.append(page.evaluate("({y:Math.round(window.scrollY), path:location.pathname})"))
            except Exception: pass
        page.wait_for_url(re.compile(r".*/about/certificates/$")); page.wait_for_selector(".certificates-content")
        page.wait_for_function("Array.from(document.querySelectorAll('.certificates-content img')).every(i=>i.complete)", timeout=15000)
        page.wait_for_timeout(900)
        cert_scroll=page.evaluate("window.scrollY")
        css_after=page.evaluate("window.__pSnap()")
        new_css=stylesheet_requests[css_before_count:]; new_docs=document_requests[doc_before_count:]
        rec("About -> Certificates preserves scroll ~700, no jump-to-top during transition",
            about_scroll>600 and abs(cert_scroll-about_scroll)<=2 and bool(samples) and all(s["y"]>=600 for s in samples),
            f"before={about_scroll} after={cert_scroll} min={min([s['y'] for s in samples] or [0])} css={css_before}")
        rec("About -> Certificates: CSS href stable, no stylesheet/document request",
            css_after==css_before and page.evaluate("window.__pCss")==[css_before] and len(new_css)==0 and len(new_docs)==0,
            f"href={css_after} snapshots={page.evaluate('window.__pCss')} css_requests={new_css} docs={new_docs}")
        page.evaluate("window.scrollTo(0,700)"); page.wait_for_timeout(150)
        cert_start=page.evaluate("window.scrollY")
        page.evaluate("document.querySelector('.about-side-bar a[href=\"/about/\"]').click()")
        page.wait_for_url(re.compile(r".*/about/$")); page.wait_for_selector(".about-side-bar"); page.wait_for_timeout(900)
        about_back=page.evaluate("window.scrollY")
        rec("Certificates -> About preserves scroll both ways; CSS href stable",
            cert_start>600 and abs(about_back-cert_start)<=2 and page.evaluate("window.__pSnap()")==css_before,
            f"before={cert_start} after={about_back} href={page.evaluate('window.__pSnap()')}")
        # mobile CTA check is in a new mobile page below
    except Exception as e:
        rec("About/Certificates exception", False, repr(e))

    # --- mobile service detail CTA ---
    try:
        mobile=ctx.new_page(); mobile.set_viewport_size({"width":390,"height":844})
        mobile.on("console", lambda m: console_errors.append(m.text) if m.type=="error" else None)
        mobile.on("pageerror", lambda e: page_errors.append(str(e)))
        svc=service_paths[0]
        r=mobile.goto(SITE+svc, wait_until="domcontentloaded", timeout=45000)
        mobile.wait_for_selector(".service-description")
        mobile.wait_for_function("() => { const r=document.querySelector('#__nuxt'); return !!(r && r.__vue_app__) }")
        mobile.wait_for_timeout(700)
        info=mobile.evaluate("""() => {
          const bar=document.querySelector('.product-cta.mobile-only-cta'); const call=document.querySelector('.product-cta.mobile-only-cta .product-call');
          const inline=document.querySelector('.service-description > .form-button');
          const cs=bar?getComputedStyle(bar):null; const r=bar?bar.getBoundingClientRect():null; const rc=call?call.getBoundingClientRect():null;
          return {bar: !!bar, barDisplay: cs?cs.display:null, barPosition: cs?cs.position:null, barTop:r?Math.round(r.top):null, barBottom:r?Math.round(r.bottom):null,
                  call: !!call, callHref: call?call.getAttribute('href'):null, callVisible: !!(call && rc && rc.width>0 && rc.height>0), callW:rc?Math.round(rc.width):null, callH:rc?Math.round(rc.height):null,
                  inline: !!inline, inlineDisplay: inline?getComputedStyle(inline).display:null, atFooter: document.body.classList.contains('is-at-footer'),
                  innerWidth: innerWidth, innerHeight: innerHeight, scrollY: window.scrollY};
        }""")
        rec("Mobile service: fixed CTA visible, phone visible, inline CTA hidden",
            info["bar"] and info["barDisplay"]!="none" and info["barPosition"]=="fixed" and info["call"] and info["callVisible"] and info["callHref"]=="tel:+74994992127" and info["inline"] and info["inlineDisplay"]=="none" and not info["atFooter"],
            f"svc={svc} status={r.status} info={info}")
        mobile.screenshot(path=str(SHOTS/"prod-service-mobile.png"))
        mobile.close()
    except Exception as e:
        rec("Mobile service exception", False, repr(e))

    ctx.close()
shutil.rmtree(profile, ignore_errors=True)
out={"site":SITE,"checks":checks,"blocked_requests":blocked,"tracker_intercepts":tracker_intercepts,
     "console_errors":console_errors,"page_errors":page_errors,"failed_requests":failed_requests,
     "product_paths":product_paths,"service_paths":service_paths}
(QA/"prod-browser-results.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print("RESULT:", "PASS" if all(c["ok"] for c in checks) else "FAIL", "checks=",len(checks),"failed=",sum(1 for c in checks if not c["ok"]))
print("blocked_requests:", len(blocked), "tracker_intercepts:", len(tracker_intercepts),
      "console_errors:", console_errors[:5], "page_errors:", page_errors[:5], "failed_requests:", failed_requests[:5])
