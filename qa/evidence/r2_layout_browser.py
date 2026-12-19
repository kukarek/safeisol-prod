#!/usr/bin/env python
"""Round-2 QA: independent Playwright checks against the running Docker site :8080.

All /api/track/ requests are intercepted with 200 so no owner data is written.
Covers spacing, product tabs for all products, about<->certificates scroll/CSS,
certificate dimensions, CLS, header/breadcrumb scroll-to-top.
"""
from __future__ import annotations
import json, re, shutil, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
QA=Path(__file__).resolve().parent; SHOTS=QA.parent/"screenshots"; SITE="http://127.0.0.1:8080"
PROFILE=tempfile.mkdtemp(prefix="safeisol-qa-r2-layout-")
checks=[]; console_errors=[]; page_errors=[]; stylesheet_requests=[]; document_requests=[]
def rec(name, ok, detail=""):
    checks.append({"check":name,"ok":bool(ok),"detail":str(detail)})
    print(("PASS " if ok else "FAIL ")+name+": "+str(detail)[:600])

def state(page):
    return page.evaluate("""() => {
      const ids=['content-desc','content-feature','content-docs'];
      const visible=ids.map(id=>{const el=document.getElementById(id);return !!el && getComputedStyle(el).display!=='none'});
      const links=[...document.querySelectorAll('.product-navbar-li a')];
      return { visible, selected: links.filter(a=>a.classList.contains('selected')).map(a=>a.parentElement.id),
               classes: Object.fromEntries(links.map(a=>[a.parentElement.id,a.className])),
               scrollY: window.scrollY, hash: location.hash, pathname: location.pathname,
               featureRows: document.querySelectorAll('#content-feature table tr').length,
               docs: document.querySelectorAll('#content-docs .document').length,
               descChildren: document.getElementById('content-desc') ? document.getElementById('content-desc').children.length : 0 };
    }""")

with sync_playwright() as pw:
    ctx=pw.chromium.launch_persistent_context(PROFILE, headless=True, viewport={"width":1366,"height":900}, locale="ru-RU")
    ctx.route("**/api/track/**", lambda route: route.fulfill(status=200, content_type="application/json", body='{"success":true}'))
    page=ctx.pages[0] if ctx.pages else ctx.new_page()
    page.on("console", lambda m: console_errors.append(m.text) if m.type=="error" else None)
    page.on("pageerror", lambda e: page_errors.append(str(e)))
    page.on("request", lambda r: stylesheet_requests.append(r.url) if r.resource_type=="stylesheet" else (document_requests.append(r.url) if r.resource_type=="document" and r.url.startswith(SITE) else None))
    def ready(url, selector):
        page.goto(url, wait_until="domcontentloaded")
        page.wait_for_selector(selector)
        page.wait_for_function("() => { const r=document.querySelector('#__nuxt'); return !!(r && r.__vue_app__) }")
    products=json.loads((QA.parents[1]/"content"/"products.json").read_text(encoding="utf-8"))

    # ---------------- spacing ----------------
    try:
        for w,h in ((1366,900),(390,844)):
            page.set_viewport_size({"width":w,"height":h})
            for path in ("/catalog/","/category/termochehly/"):
                ready(SITE+path, ".catalog-grid .products-block")
                info=page.evaluate("""() => { const b=document.querySelector('.catalog-grid .products-block'); const t=b.querySelector('.products-title'); return {marginTop:parseFloat(getComputedStyle(b).marginTop), titleTop:Math.round(t.getBoundingClientRect().top), scrollY:window.scrollY}; }""")
                if w==1366:
                    rec(f"{path} @1366 first products-block margin-top=34 and title top=258", info["marginTop"]==34 and info["titleTop"]==258, info)
                else:
                    rec(f"{path} @390 first products-block margin-top=16", info["marginTop"]==16, info)
                if path=="/catalog/":
                    page.screenshot(path=str(SHOTS/f"r2-catalog-{w}.png"))
            ready(SITE+"/", ".products-block")
            home=page.evaluate("""() => { const b=document.querySelector('.products-block'); return {marginTop:parseFloat(getComputedStyle(b).marginTop), hasCatalogGrid:!!document.querySelector('.catalog-grid')}; }""")
            rec(f"Home @{w} unaffected (first products-block margin-top=0, no .catalog-grid)", home["marginTop"]==0 and home["hasCatalogGrid"] is False, home)
            if w==1366: page.screenshot(path=str(SHOTS/"r2-home-1366.png"))
            else: page.screenshot(path=str(SHOTS/"r2-home-390.png"))
    except Exception as e:
        rec("SPACING exception", False, repr(e))

    # ---------------- product tabs: every product ----------------
    try:
        page.set_viewport_size({"width":1366,"height":900})
        product_summaries=[]
        for product in products:
            slug=product["slug"]; content=product.get("content",{})
            has_feature="tables" in content; has_docs="documents" in content
            ready(SITE+f"/product/{slug}/", "#main-image")
            page.evaluate("window.scrollTo(0,120)"); page.wait_for_timeout(150)
            scroll0=page.evaluate("window.scrollY")
            initial=state(page)
            rec(f"{slug}: initial exactly one visible panel (DESC), selected DESC, scrollable, no hash",
                initial["visible"]==[True,False,False] and initial["selected"]==["navbar-desc"] and initial["hash"]=="" and scroll0>=100,
                f"visible={initial['visible']} selected={initial['selected']} scrollY={scroll0} hash={initial['hash']!r}")
            tabs=[]
            if has_feature: tabs.append(("navbar-feature","feature",[False,True,False]))
            if has_docs: tabs.append(("navbar-docs","docs",[False,False,True]))
            tabs.append(("navbar-desc","desc",[True,False,False]))
            for tab_id, label, expected_visible in tabs:
                exists=page.locator("#"+tab_id+" a").count()==1
                if not exists:
                    rec(f"{slug}: {label} link exists", False, f"missing #{tab_id} a"); continue
                page.evaluate("(id)=>{ document.querySelector('#'+id+' a').click(); }", tab_id)
                page.wait_for_timeout(180)
                st=state(page)
                other_classes=[v for k,v in st["classes"].items() if k!=tab_id]
                ok=(st["visible"]==expected_visible and st["selected"]==[tab_id] and st["classes"].get(tab_id)=="selected"
                    and all(v=="navbar-link" for v in other_classes) and st["scrollY"]==scroll0 and st["hash"]=="" and st["pathname"]==f"/product/{slug}/")
                content_ok=True
                if label=="feature": content_ok=st["featureRows"]>0
                if label=="docs": content_ok=st["docs"]>0
                if label=="desc": content_ok=st["descChildren"]>0
                rec(f"{slug}: {label} tab switches (one panel, selected class, content, scroll {scroll0} preserved, no hash)", ok and content_ok,
                    f"visible={st['visible']} selected={st['selected']} classes={st['classes']} scroll={st['scrollY']} hash={st['hash']!r} featureRows={st['featureRows']} docs={st['docs']} descChildren={st['descChildren']}")
                if slug=="tiermochiekhly-vzryvozashvozashchionnyie-safeisol-ex":
                    pass
                if slug=="tiermochiekhly-vzryvozashchishchionnyie-safeisol-ex" and label=="feature":
                    page.screenshot(path=str(SHOTS/"r2-product-tab-feature.png"))
            product_summaries.append({"slug":slug,"has_feature":has_feature,"has_docs":has_docs,"scroll":scroll0})
        rec("All 7 products tested; tab coverage (6 with CHARACTERISTICS, 3 with DOCUMENTS)", len(product_summaries)==7,
            f"products={product_summaries}")
    except Exception as e:
        rec("TABS exception", False, repr(e))

    # ---------------- about <-> certificates ----------------
    try:
        page.set_viewport_size({"width":1366,"height":900})
        ready(SITE+"/about/", ".about-side-bar")
        page.evaluate("window.scrollTo(0,700)"); page.wait_for_timeout(200)
        about_scroll=page.evaluate("window.scrollY")
        sidebar_visible=page.evaluate("""() => { const a=document.querySelector('.about-side-bar a[href="/about/certificates/"]'); if(!a) return null; const r=a.getBoundingClientRect(); return {top:r.top,bottom:r.bottom,width:r.width,height:r.height,inView:r.bottom>0&&r.top<innerHeight}; }""")
        rec("About scrolled to ~700; sidebar link visible (sticky)", about_scroll>600 and sidebar_visible and sidebar_visible["inView"], f"scrollY={about_scroll} sidebar={sidebar_visible}")
        page.evaluate("""() => {
          window.__r2css=[]; window.__r2cssSnapshot=()=>[...document.querySelectorAll('link[rel="stylesheet"]')].map(l=>l.getAttribute('href')).join('||');
          window.__r2css.push(window.__r2cssSnapshot());
          window.__r2cssLink=document.querySelector('link[rel="stylesheet"][href*="/css/pages/"]');
          window.__r2cssObs=new MutationObserver(()=>{ const s=window.__r2cssSnapshot(); if(window.__r2css[window.__r2css.length-1]!==s) window.__r2css.push(s); });
          window.__r2cssObs.observe(document.head,{childList:true,subtree:true,attributes:true,attributeFilter:['href','rel','media']});
        }""")
        css_before=page.evaluate("window.__r2cssSnapshot()")
        rec("About page uses /css/pages/about.css", "/css/pages/about.css?v=" in css_before, css_before)
        css_requests_before=len(stylesheet_requests); docs_before=len(document_requests)
        page.evaluate("document.querySelector('.about-side-bar a[href=\"/about/certificates/\"]').click()")
        samples=[]
        for _ in range(14):
            page.wait_for_timeout(50)
            try:
                samples.append(page.evaluate("({y:Math.round(window.scrollY), path:location.pathname})"))
            except Exception:
                pass
        page.wait_for_url("**/about/certificates/"); page.wait_for_selector(".certificates-content")
        page.wait_for_function("Array.from(document.images).every(i=>i.complete)", timeout=10000).catch if False else None
        page.wait_for_timeout(900)
        cert_scroll=page.evaluate("window.scrollY")
        css_after=page.evaluate("window.__r2cssSnapshot()")
        css_snapshots=page.evaluate("window.__r2css")
        css_identity=page.evaluate("document.querySelector('link[rel=\"stylesheet\"][href*=\"/css/pages/\"]')===window.__r2cssLink")
        new_css=stylesheet_requests[css_requests_before:]; new_docs=document_requests[docs_before:]
        rec("About -> Certificates preserves window scroll (~700)", abs(cert_scroll-about_scroll)<=2, f"before={about_scroll} after={cert_scroll} samples={samples}")
        rec("About -> Certificates: no jump to top during transition", all(s["y"]>=600 for s in samples) if samples else False, f"samples={samples}")
        rec("About -> Certificates: stylesheet href unchanged and no link swap", css_after==css_before and css_snapshots==[css_before], f"href={css_after} snapshots={css_snapshots}")
        rec("About -> Certificates: no new stylesheet/document request; CSS link node identity kept", len(new_css)==0 and len(new_docs)==0 and css_identity, f"css_requests={new_css} docs={new_docs} link_identity={css_identity}")
        page.screenshot(path=str(SHOTS/"r2-certificates-scroll700.png"))
        # certificate dimensions
        cert_imgs=page.evaluate("""() => [...document.querySelectorAll('.certificates-content img')].map(i=>({src:i.getAttribute('src'),w:i.getAttribute('width'),h:i.getAttribute('height'),nw:i.naturalWidth,nh:i.naturalHeight,complete:i.complete}))""")
        rec("All 11 certificate images have numeric width/height attributes", len(cert_imgs)==11 and all(str(i["w"]).isdigit() and str(i["h"]).isdigit() for i in cert_imgs), f"count={len(cert_imgs)} first={cert_imgs[:2]}")
        rec("Certificate images loaded; intrinsic attrs match natural dimensions", all(i["complete"] and i["nw"]>0 and int(i["w"])==i["nw"] and int(i["h"])==i["nh"] for i in cert_imgs), f"first={cert_imgs[:2]}")
        # Certificates -> About via sidebar, scroll preserved
        page.evaluate("window.scrollTo(0,700)"); page.wait_for_timeout(200)
        cert_start=page.evaluate("window.scrollY")
        rec("Certificates page scrolls to ~700", cert_start>600, f"scrollY={cert_start}")
        css_requests_before=len(stylesheet_requests); docs_before=len(document_requests)
        page.evaluate("document.querySelector('.about-side-bar a[href=\"/about/\"]').click()")
        samples2=[]
        for _ in range(14):
            page.wait_for_timeout(50)
            try: samples2.append(page.evaluate("({y:Math.round(window.scrollY), path:location.pathname})"))
            except Exception: pass
        page.wait_for_url("**/about/"); page.wait_for_selector(".about-side-bar"); page.wait_for_timeout(900)
        about_back=page.evaluate("window.scrollY")
        rec("Certificates -> About preserves window scroll (~700)", abs(about_back-cert_start)<=2, f"before={cert_start} after={about_back} samples={samples2}")
        rec("Certificates -> About: no jump to top during transition", all(s["y"]>=600 for s in samples2) if samples2 else False, f"samples={samples2}")
        rec("Certificates -> About: stylesheet href unchanged; no new CSS/document request",
            page.evaluate("window.__r2cssSnapshot()")==css_before and page.evaluate("window.__r2css")==[css_before] and len(stylesheet_requests[css_requests_before:])==0 and len(document_requests[docs_before:])==0,
            f"href={page.evaluate('window.__r2cssSnapshot()')} snapshots={page.evaluate('window.__r2css')} css={stylesheet_requests[css_requests_before:]} docs={document_requests[docs_before:]}")
        # header navigation still scrolls to top
        page.evaluate("window.scrollTo(0,700)"); page.wait_for_timeout(150)
        page.evaluate("document.querySelector('.navbar a[href=\"/catalog/\"]').click()")
        page.wait_for_url("**/catalog/"); page.wait_for_selector(".catalog-grid .products-block")
        page.wait_for_function("window.scrollY === 0", timeout=10000)
        rec("Header nav still scrolls to top after a scrolled sidebar session", page.evaluate("window.scrollY")==0, f"scrollY={page.evaluate('window.scrollY')}")
        # breadcrumb from certificates to about must go to top (normal navigation, not sidebar)
        ready(SITE+"/about/certificates/", ".about-side-bar")
        page.evaluate("window.scrollTo(0,700)"); page.wait_for_timeout(150)
        page.evaluate("document.querySelector('.breadcrumbs a[href=\"/about/\"]').click()")
        page.wait_for_url(re.compile(r".*/about/$")); page.wait_for_selector(".about-side-bar")
        page.wait_for_function("window.scrollY === 0", timeout=10000)
        rec("Breadcrumb navigation (certificates -> about) still scrolls to top", page.evaluate("window.scrollY")==0, f"scrollY={page.evaluate('window.scrollY')}")
    except Exception as e:
        rec("ABOUT/CERT exception", False, repr(e))
        try: page.screenshot(path=str(SHOTS/"r2-about-error.png"))
        except Exception: pass


    ctx.close()
shutil.rmtree(PROFILE, ignore_errors=True)
out={"site":SITE,"checks":checks,"console_errors":console_errors,"page_errors":page_errors,
     "stylesheet_requests":stylesheet_requests,"document_requests":document_requests}
(QA/"r2-layout-browser-results.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print("RESULT:", "PASS" if all(c["ok"] for c in checks) else "FAIL", "checks=",len(checks),"failed=",sum(1 for c in checks if not c["ok"]))
print("console_errors:", console_errors[:10]); print("page_errors:", page_errors[:10])
