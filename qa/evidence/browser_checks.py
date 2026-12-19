#!/usr/bin/env python
"""Independent Playwright checks of the Safeisol static preview + real API.

Run: python qa/evidence/browser_checks.py  (system Python 3.13 with Playwright)
Uses a browser profile in the OS temp dir; never writes inside frontend/.
Screenshots go to qa/screenshots/.
"""
from __future__ import annotations
import json, sqlite3, sys, tempfile, time, shutil
from collections import Counter
from pathlib import Path
from playwright.sync_api import sync_playwright

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE = "http://127.0.0.1:3000"
QA = Path(__file__).resolve().parent
SHOTS = (QA.parent / "screenshots")
SHOTS.mkdir(parents=True, exist_ok=True)
tmpdir = Path((QA / "tmpdir.txt").read_text(encoding="utf-8-sig").strip())
db_path = tmpdir / "qa-throwaway.db"

def q(sql, args=()):
    con = sqlite3.connect(str(db_path)); con.row_factory = sqlite3.Row
    rows = [dict(r) for r in con.execute(sql, args)]; con.close(); return rows

start_id = q("SELECT COALESCE(MAX(id),0) m FROM tracker_events")[0]["m"]
start_contact = q("SELECT COALESCE(MAX(id),0) m FROM contact_requests")[0]["m"]

results = []
def check(name, cond, detail=""):
    results.append({"check": name, "ok": bool(cond), "detail": str(detail)})
    print(("PASS " if cond else "FAIL ") + name + ": " + str(detail))

console_errors, page_errors, failed_requests, http_errors = [], [], [], []
requests, document_requests, metrika_requests, third_party_metrika = [], [], [], []
dialogs = []
profile = tempfile.mkdtemp(prefix="safeisol-qa-profile-")

def shot(page, name):
    page.screenshot(path=str(SHOTS / name), full_page=False)

def canonical(page):
    return page.evaluate("document.querySelector('link[rel=canonical]')?.href || null")

def meta(page, name, prop=False):
    attr = "property" if prop else "name"
    return page.evaluate("([a,n]) => { const e=document.querySelector('meta['+a+'=\\\"'+n+'\\\"]'); return e ? e.getAttribute('content') : null }", [attr, name])

def wait_path(page, path, timeout=10000):
    page.wait_for_function("(p) => location.pathname === p", arg=path, timeout=timeout)

with sync_playwright() as pw:
    context = pw.chromium.launch_persistent_context(
        profile, headless=True, viewport={"width": 1366, "height": 900}, locale="ru-RU",
    )
    page = context.pages[0] if context.pages else context.new_page()

    def on_console(msg):
        if msg.type == "error":
            console_errors.append(msg.text)
    def on_pageerror(err):
        page_errors.append(str(err))
    def on_request(req):
        requests.append({"url": req.url, "type": req.resource_type})
        if req.resource_type == "document" and req.url.startswith(BASE):
            document_requests.append(req.url)
        if "111835805" in req.url:
            metrika_requests.append(req.url)
        elif "mc.yandex.ru" in req.url:
            third_party_metrika.append(req.url)
    def on_response(resp):
        if resp.status >= 400:
            http_errors.append({"status": resp.status, "url": resp.url, "type": resp.request.resource_type})
    def on_failed(req):
        failed_requests.append({"url": req.url, "failure": req.failure})
    def on_dialog(d):
        dialogs.append({"type": d.type, "message": d.message})
        d.accept()

    page.on("console", on_console); page.on("pageerror", on_pageerror)
    page.on("request", on_request); page.on("response", on_response)
    page.on("requestfailed", on_failed); page.on("dialog", on_dialog)

    # ------------------------------------------------------------------ HOME
    try:
        resp = page.goto(BASE + "/", wait_until="networkidle")
        check("Home returns 200", resp is not None and resp.status == 200, resp.status if resp else None)
        page.evaluate("window.__qaMarker = 'alive'; window.__qaHeader = document.querySelector('.header')")
        page.wait_for_timeout(1300)
        check("Home title", page.title() == "Термочехлы SAFEISOL — купить съёмную теплоизоляцию от производителя | Москва", page.title())
        check("Home header+footer rendered", page.locator(".header").count() == 1 and page.locator(".footer").count() == 1,
              f"header={page.locator('.header').count()} footer={page.locator('.footer').count()}")
        check("Home canonical", canonical(page) == "https://safeisol.ru/", canonical(page))
        active = page.locator(".navbar .navbar-a-selected").all_inner_texts()
        check("Home active-nav recorded", True, f"selected={active} (legacy home had no highlight)")
        n_scripts = page.evaluate("() => Array.from(document.scripts).filter(s => (s.src||'').includes('mc.yandex.ru')).length")
        check("Site Metrika script NOT loaded (default build)", n_scripts == 0 and page.evaluate("typeof window.ym === 'undefined'") and not metrika_requests,
              f"site_scripts={n_scripts} ym={page.evaluate('typeof window.ym')} counter111835805_requests={metrika_requests}")
        pv = q("SELECT COUNT(*) c FROM tracker_events WHERE id>? AND event_type='page_view'", (start_id,))[0]["c"]
        pr = q("SELECT COUNT(*) c FROM tracker_events WHERE id>? AND event_type='product_view'", (start_id,))[0]["c"]
        check("Initial home page_view emitted exactly once (no double count)", pv == 1 and pr == 0, f"page_view={pv} product_view={pr}")
        shot(page, "01-home-desktop.png")
    except Exception as e:
        check("HOME section exception", False, repr(e))

    # --------------------------------------------------- SPA NAV home -> catalog
    try:
        before_docs = len(document_requests)
        page.evaluate("window.__qaMarker2 = 'alive'; window.__qaHeader2 = document.querySelector('.header')")
        page.locator(".navbar .header-ul a", has_text="Каталог товаров").first.click()
        wait_path(page, "/catalog/"); page.wait_for_timeout(800)
        check("Client nav home->catalog made no document request", len(document_requests) - before_docs == 0, f"delta={len(document_requests)-before_docs}")
        check("Client nav home->catalog kept JS context/header DOM",
              page.evaluate("window.__qaMarker2") == "alive" and page.evaluate("document.querySelector('.header') === window.__qaHeader2"),
              "marker and header node preserved")
        check("Catalog title updated", page.title() == "Каталог термочехлов и теплоизоляционной продукции | SAFEISOL", page.title())
        check("Catalog canonical updated", canonical(page) == "https://safeisol.ru/catalog/", canonical(page))
        check("Catalog description updated", "Каталог термочехлов SAFEISOL" in (meta(page, "description") or ""), meta(page, "description"))
        active = page.locator(".navbar .navbar-a-selected").all_inner_texts()
        check("Active nav = Каталог товаров", active == ["Каталог товаров"], active)
        check("Header/footer still present after client nav", page.locator(".header").count() == 1 and page.locator(".footer").count() == 1, "ok")
        shot(page, "02-catalog-desktop.png")
    except Exception as e:
        check("SPA NAV section exception", False, repr(e))

    # ------------------------------------------------------- ACTIVE NAV sequence
    try:
        for label, path, expected in [
            ("О компании", "/about/", "О компании"),
            ("Услуги", "/services/", "Услуги"),
            ("Выполненные проекты", "/complete_projects/", "Выполненные проекты"),
            ("Доставка", "/delivery/", "Доставка"),
            ("Контакты", "/contacts/", "Контакты"),
            ("Главная", "/", None),
        ]:
            before_docs = len(document_requests)
            page.locator(".navbar .header-ul a", has_text=label).first.click()
            wait_path(page, path); page.wait_for_timeout(500)
            active = page.locator(".navbar .navbar-a-selected").all_inner_texts()
            check(f"Nav '{label}' -> {path}: no reload + active state",
                  len(document_requests) - before_docs == 0 and page.evaluate("window.__qaMarker2") == "alive" and active == ([expected] if expected else []),
                  f"doc_delta={len(document_requests)-before_docs} marker={page.evaluate('window.__qaMarker2')} active={active}")
        check("Home title restored after nav", page.title().startswith("Термочехлы SAFEISOL"), page.title())
    except Exception as e:
        check("ACTIVE NAV section exception", False, repr(e))

    # ------------------------------------------------------------- SEARCH POPUP
    try:
        page.locator(".header-search__btn").click()
        page.wait_for_function("getComputedStyle(document.querySelector('#searchPopup')).display === 'flex'")
        page.locator("#searchInput").fill("термочехлы")
        page.wait_for_timeout(1300)
        count = page.locator("#searchResults li a").count()
        titles = page.locator("#searchResults li a").all_inner_texts()
        check("Search popup opens and shows 5 matching products", count == 5, f"count={count} titles={titles}")
        shot(page, "03-search-popup.png")
        before_docs = len(document_requests)
        page.locator("#searchResults li a").first.click()
        page.wait_for_function("location.pathname.startsWith('/product/')"); wait_path(page, "/product/tiermochiekhly-vzryvozashchishchionnyie-safeisol-ex/")
        page.wait_for_timeout(700)
        popup_display = page.evaluate("getComputedStyle(document.querySelector('#searchPopup')).display")
        check("Search result click -> product page, popup closed, no reload",
              popup_display == "none" and len(document_requests) - before_docs == 0 and page.evaluate("window.__qaMarker2") == "alive",
              f"popup={popup_display} doc_delta={len(document_requests)-before_docs} marker={page.evaluate('window.__qaMarker2')}")
    except Exception as e:
        check("SEARCH section exception", False, repr(e))

    # ------------------------------------------------------------------ PRODUCT
    try:
        check("Product title", page.title() == "Термочехлы взрывозащищенные SAFEISOL Ex — купить от производителя, цена | SAFEISOL", page.title())
        check("Product canonical", canonical(page) == "https://safeisol.ru/product/tiermochiekhly-vzryvozashchishchionnyie-safeisol-ex/", canonical(page))
        mini = page.locator(".mini-img").count()
        check("Product has 4 mini images", mini == 4, mini)
        src0 = page.locator("#main-image").get_attribute("src")
        page.locator(".mini-img").nth(1).click(); page.wait_for_timeout(500)
        src1 = page.locator("#main-image").get_attribute("src")
        check("Clicking mini image changes main image", src0 != src1 and bool(src1), f"{src0} -> {src1}")
        page.locator("#main-image").click()
        page.wait_for_function("getComputedStyle(document.querySelector('#modal')).display === 'flex'")
        page.wait_for_timeout(600)
        natural = page.evaluate("document.querySelector('#modal-image').naturalWidth")
        check("Product lightbox opens with loaded full image", natural and natural > 0, f"naturalWidth={natural} src={page.locator('#modal-image').get_attribute('src')}")
        shot(page, "04-product-lightbox.png")
        page.locator("#modal .lightbox-close").click()
        page.wait_for_function("getComputedStyle(document.querySelector('#modal')).display === 'none'")
        check("Product lightbox closes", page.evaluate("document.body.classList.contains('no-scroll')") is False, "closed, no-scroll removed")

        page.locator("#navbar-feature a").click(); page.wait_for_timeout(300)
        feat = page.evaluate("getComputedStyle(document.querySelector('#content-feature')).display")
        rows = page.locator("#content-feature table tr").count()
        check("Characteristics tab shows table", feat == "block" and rows > 1, f"display={feat} rows={rows}")
        page.locator("#navbar-docs a").click(); page.wait_for_timeout(300)
        docs_vis = page.evaluate("getComputedStyle(document.querySelector('#content-docs')).display")
        docs = page.locator("#content-docs .document").count()
        check("Documents tab shows document(s)", docs_vis == "block" and docs >= 1, f"display={docs_vis} docs={docs}")
        page.locator("#navbar-desc a").click(); page.wait_for_timeout(200)

        page.locator(".openModalForm").first.click()
        page.wait_for_function("getComputedStyle(document.querySelector('#modal-form')).display === 'flex'")
        page.wait_for_timeout(500)
        qlinks = page.locator(".modal-form-content .questionnaire")
        qn = qlinks.count(); qhref = qlinks.first.get_attribute("href") if qn else None
        qresp = context.request.get(BASE + qhref) if qhref else None
        check("Questionnaire link present in lead modal and resolves", qn >= 1 and qresp is not None and qresp.status == 200,
              f"count={qn} href={qhref} http={qresp.status if qresp else None}")
        # Fire the delegated doc_download tracker without navigating away.
        page.evaluate("() => { const a=document.querySelector('.modal-form-content .questionnaire'); a.addEventListener('click', e => e.preventDefault(), {once:true}); a.click(); }")
        page.wait_for_timeout(400)
        shot(page, "05-lead-modal-questionnaire.png")
        page.locator("#closeFormBtn").click()
        page.wait_for_function("getComputedStyle(document.querySelector('#modal-form')).display === 'none'")
        check("Questionnaire modal closes", True, "closed")
    except Exception as e:
        check("PRODUCT section exception", False, repr(e))

    # --------------------------------------------------------------- LEAD SUBMIT
    try:
        page.locator(".openModalForm").first.click()
        page.wait_for_function("getComputedStyle(document.querySelector('#modal-form')).display === 'flex'")
        page.wait_for_timeout(400)
        page.locator("#contactForm input[name=name]").fill("QA Browser Lead")
        page.locator("#contactForm input[name=phone]").fill("+7 900 000-00-77")
        page.locator("#contactForm input[name=email]").fill("qa-browser@example.com")
        page.locator("#contactForm textarea[name=comment]").fill("QA browser modal submit (throwaway SQLite)")
        shot(page, "06-lead-modal-filled.png")
        page.locator("#contactForm .submit-btn").click()
        page.wait_for_function("getComputedStyle(document.querySelector('#modal-form')).display === 'none'", timeout=10000)
        page.wait_for_timeout(600)
        lead = q("SELECT * FROM contact_requests WHERE id>? ORDER BY id", (start_contact,))
        mine = [r for r in lead if r["name"] == "QA Browser Lead"]
        check("Lead modal submit shows success dialog and closes", any("Заявка принята" in d["message"] for d in dialogs),
              f"dialogs={dialogs}")
        check("Lead persisted in throwaway DB after browser submit",
              len(mine) == 1 and mine[0]["status"] == "pending" and mine[0]["email"] == "qa-browser@example.com" and mine[0]["page_title"],
              f"row={ {k: mine[0][k] for k in ('id','name','phone','email','status','page_title')} if mine else None }")

        # Modal must close on a client-side navigation.
        page.locator(".openModalForm").first.click()
        page.wait_for_function("getComputedStyle(document.querySelector('#modal-form')).display === 'flex'")
        page.evaluate("document.querySelector('.navbar a[href=\\\"/about/\\\"]').click()")
        wait_path(page, "/about/"); page.wait_for_timeout(700)
        md = page.evaluate("getComputedStyle(document.querySelector('#modal-form')).display")
        body_style = page.evaluate("({position: document.body.style.position, overflow: document.body.style.overflow, htmlOverflow: document.documentElement.style.overflow})")
        check("Lead modal closes on client navigation and unlocks scroll", md == "none" and body_style["position"] == "" and body_style["overflow"] == "",
              f"display={md} body={body_style}")
        check("About active nav after modal navigation", page.locator(".navbar .navbar-a-selected").all_inner_texts() == ["О компании"],
              page.locator(".navbar .navbar-a-selected").all_inner_texts())
    except Exception as e:
        check("LEAD section exception", False, repr(e))

    # ------------------------------------------------------------- CERTIFICATES
    try:
        before_docs = len(document_requests); page.evaluate("window.__qaMarker3 = 'alive'")
        page.locator(".about-side-bar a[href='/about/certificates/']").first.click()
        wait_path(page, "/about/certificates/"); page.wait_for_timeout(700)
        certs = page.locator(".certificates-content img").count()
        check("Certificates page has 11 images", certs == 11, certs)
        check("Sidebar client nav to certificates without reload",
              len(document_requests) - before_docs == 0 and page.evaluate("window.__qaMarker3") == "alive", "ok")
        check("Certificates active nav = О компании", page.locator(".navbar .navbar-a-selected").all_inner_texts() == ["О компании"],
              page.locator(".navbar .navbar-a-selected").all_inner_texts())
        page.locator(".certificates-content img").first.click()
        page.wait_for_function("getComputedStyle(document.querySelector('#modal')).display === 'flex'")
        page.wait_for_timeout(600)
        nat = page.evaluate("document.querySelector('#modalImage').naturalWidth")
        check("Certificate lightbox opens with loaded image", nat and nat > 0,
              f"naturalWidth={nat} src={page.locator('#modalImage').get_attribute('src')}")
        shot(page, "07-certificates-lightbox.png")
        page.locator("#modal .lightbox-close").click()
        page.wait_for_function("getComputedStyle(document.querySelector('#modal')).display === 'none'")
        check("Certificate lightbox closes", page.evaluate("document.body.classList.contains('no-scroll')") is False, "ok")
    except Exception as e:
        check("CERTIFICATES section exception", False, repr(e))

    # ----------------------------------------------------------------- PROJECTS
    try:
        page.locator(".navbar .header-ul a", has_text="Выполненные проекты").first.click()
        wait_path(page, "/complete_projects/"); page.wait_for_timeout(700)
        n1 = page.locator(".tile_goods .product").count()
        first1 = page.locator(".tile_goods .product img").first.get_attribute("src")
        check("Projects page 1 has 8 items", n1 == 8, n1)
        page.evaluate("window.__qaMarker4 = 'alive'")
        before_docs = len(document_requests)
        page.locator(".pager a.pager__page", has_text="2").first.click()
        page.wait_for_function("location.search.includes('page=2')"); page.wait_for_timeout(800)
        n2 = page.locator(".tile_goods .product").count()
        first2 = page.locator(".tile_goods .product img").first.get_attribute("src")
        check("Projects ?page=2 has 8 items and different images", n2 == 8 and first1 != first2, f"count={n2} first={first1} -> {first2}")
        check("Projects pager client navigation (no reload, title stable)",
              len(document_requests) - before_docs == 0 and page.evaluate("window.__qaMarker4") == "alive" and page.title() == "Выполненные проекты по теплоизоляции | SAFEISOL",
              f"doc_delta={len(document_requests)-before_docs} title={page.title()}")
        shot(page, "08-projects-page2.png")
        # page 5 (37 = 8*4 + 5)
        try:
            page.locator(".pager a.pager__page", has_text="5").first.click()
            page.wait_for_function("location.search.includes('page=5')"); page.wait_for_timeout(700)
            n5 = page.locator(".tile_goods .product").count()
            check("Projects ?page=5 has 5 items (37 total)", n5 == 5, n5)
        except Exception as e5:
            check("Projects page 5 check", False, repr(e5))
        # direct load of ?page=2 (hydration reads the query)
        r = page.goto(BASE + "/complete_projects/?page=2", wait_until="networkidle")
        page.wait_for_timeout(500)
        n2d = page.locator(".tile_goods .product").count()
        check("Direct load /complete_projects/?page=2 shows 8 items", r.status == 200 and n2d == 8, f"http={r.status} count={n2d}")
    except Exception as e:
        check("PROJECTS section exception", False, repr(e))

    # ------------------------------------------- SINGLE-PRODUCT CATEGORY (SPA)
    try:
        page.locator(".navbar .header-ul a", has_text="Каталог товаров").first.click()
        wait_path(page, "/catalog/"); page.wait_for_timeout(600)
        page.evaluate("window.__qaMarker5 = 'alive'")
        before_docs = len(document_requests)
        page.locator(".products-title a[href='/category/sistemy-asu-tp/']").first.click()
        wait_path(page, "/product/avtomatizirovannye-sistemy-upravleniya-tehnologicheskimi-processami-i-zashity/", timeout=15000)
        page.wait_for_timeout(700)
        check("Single-product category link ends on product page without document reload",
              len(document_requests) - before_docs == 0 and page.evaluate("window.__qaMarker5") == "alive",
              f"url={page.url} doc_delta={len(document_requests)-before_docs}")
        check("ASUTP product title after category redirect", page.title() == "Системы АСУ ТП — купить от производителя, цена | SAFEISOL", page.title())
        # normal category
        page.locator(".navbar .header-ul a", has_text="Каталог товаров").first.click()
        wait_path(page, "/catalog/"); page.wait_for_timeout(500)
        page.evaluate("window.__qaMarker6 = 'alive'")
        before_docs = len(document_requests)
        page.locator(".products-title a[href='/category/termochehly/']").first.click()
        wait_path(page, "/category/termochehly/"); page.wait_for_timeout(700)
        nc = page.locator(".product-cards-inner .product").count()
        check("Normal category shows 6 products without reload",
              nc == 6 and len(document_requests) - before_docs == 0 and page.evaluate("window.__qaMarker6") == "alive",
              f"cards={nc} doc_delta={len(document_requests)-before_docs}")
        active = page.locator(".navbar .navbar-a-selected").all_inner_texts()
        check("Category page has no active nav (legacy behavior)", active == [], active)
    except Exception as e:
        check("CATEGORY SPA section exception", False, repr(e))

    # -------------------------------------------------------------------- MOBILE
    try:
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(BASE + "/", wait_until="networkidle"); page.wait_for_timeout(600)
        page.evaluate("window.__qaMarkerM = 'alive'"); page.evaluate("window.__qaHeaderM = document.querySelector('.header')")
        shot(page, "09-home-mobile.png")
        btn_visible = page.locator("#mobile-menu-button").is_visible()
        page.locator("#mobile-menu-button").click(); page.wait_for_timeout(600)
        cls = page.locator("#mob-panel-nav").get_attribute("class")
        visible_left = page.evaluate("getComputedStyle(document.querySelector('#mob-panel-nav')).left")
        check("Mobile menu opens", btn_visible and "active" in (cls or ""), f"button_visible={btn_visible} class={cls} left={visible_left}")
        shot(page, "10-mobile-menu.png")
        before_docs = len(document_requests)
        page.locator(".lnav__link[href='/contacts/']").click()
        wait_path(page, "/contacts/"); page.wait_for_timeout(700)
        cls2 = page.locator("#mob-panel-nav").get_attribute("class")
        check("Mobile menu link navigates, menu closes, no reload",
              "active" not in (cls2 or "") and len(document_requests) - before_docs == 0 and page.evaluate("window.__qaMarkerM") == "alive",
              f"class={cls2} doc_delta={len(document_requests)-before_docs} title={page.title()}")
        check("Mobile contacts title", page.title() == "Контакты ООО «Безопасная теплоизоляция» | SAFEISOL", page.title())
        page.set_viewport_size({"width": 1366, "height": 900})
    except Exception as e:
        check("MOBILE section exception", False, repr(e))

    # ----------------------------------------------------------------------- 404
    try:
        r = page.goto(BASE + "/qa-missing-route/", wait_until="networkidle"); page.wait_for_timeout(600)
        has404 = page.locator("[class~='404_mess']").count() == 1 and page.locator("[class~='404_mess']").is_visible()
        check("Unknown URL returns styled 404 with HTTP 404", r.status == 404 and has404 and page.locator(".header").count() == 1 and page.locator(".footer").count() == 1,
              f"http={r.status} mess={has404} title={page.title()} header={page.locator('.header').count()} footer={page.locator('.footer').count()}")
        check("404 title/meta", page.title() == "Страница не найдена" and meta(page, "robots") == "noindex, follow", f"title={page.title()} robots={meta(page,'robots')}")
        shot(page, "11-404.png")
    except Exception as e:
        check("404 section exception", False, repr(e))

    # ---------------------------------------------------------- METRIKA / COOKIES
    try:
        page.goto(BASE + "/", wait_until="networkidle"); page.wait_for_timeout(600)
        n_scripts = page.evaluate("() => Array.from(document.scripts).filter(s => (s.src||'').includes('mc.yandex.ru')).length")
        check("Site Yandex Metrika counter 111835805 NOT loaded (default build)",
              not metrika_requests and n_scripts == 0 and page.evaluate("typeof window.ym === 'undefined'"),
              f"counter111835805_requests={len(metrika_requests)} site_scripts={n_scripts} ym={page.evaluate('typeof window.ym')} third_party_map_metrika={len(third_party_metrika)}")
        cookies = context.cookies()
        ck = {c["name"]: c["value"] for c in cookies}
        check("Tracker cookies set (visitor_id 365d, session_id)", bool(ck.get("visitor_id")) and bool(ck.get("session_id")),
              f"visitor_id={ck.get('visitor_id')} session_id={ck.get('session_id')}")
        shot(page, "12-home-final.png")
    except Exception as e:
        check("METRIKA/COOKIES section exception", False, repr(e))

    # -------------------------------------------------------------------- DB/LOG
    page.wait_for_timeout(1500)
    tr = q("SELECT id,event_type,url,product,category,metadata,visitor_id,session_id,ip_address,user_agent FROM tracker_events WHERE id>? ORDER BY id", (start_id,))
    types = Counter(r["event_type"] for r in tr)
    pvs = [r["url"] for r in tr if r["event_type"] == "page_view"]
    with_cookie = [r for r in tr if r["visitor_id"] and r["session_id"]]
    ck = {c["name"]: c["value"] for c in context.cookies()}
    match_cookie = [r for r in tr if r["visitor_id"] == ck.get("visitor_id") and r["session_id"] == ck.get("session_id")]
    required_types = ["page_view", "product_view", "catalog_view", "category_view", "search_query", "search_click",
                      "product_tab", "product_image_view", "doc_download", "lead_submit"]
    foreign = [r for r in tr if r not in match_cookie]
    check("Tracker events emitted by this browser carry its visitor/session cookies",
          len(match_cookie) >= 10 and len(with_cookie) == len(tr),
          f"this_browser_events={len(match_cookie)} all_events_have_cookie_ids={len(with_cookie)}/{len(tr)} "
          f"other_headless_client_rows={len(foreign)}")
    check("Tracker event types cover navigation/product/search/lead", all(t in types for t in required_types),
          f"counts={dict(sorted(types.items()))} missing={[t for t in required_types if t not in types]}")
    check("No tracked page_view for the 404 test URL", not any("qa-missing-route" in u for u in pvs), f"page_view_urls={pvs}")
    meta_ok = []
    for r in tr:
        try:
            m = json.loads(r["metadata"]) if isinstance(r["metadata"], str) else r["metadata"]
        except Exception:
            m = None
        meta_ok.append(isinstance(m, dict) and "screen" in m and "viewport" in m and "device_type" in m)
    check("Tracker metadata carries browser fields; search/tab payloads present",
          all(meta_ok) and any(r["event_type"] == "search_click" for r in tr),
          f"meta_with_browser_fields={sum(meta_ok)}/{len(tr)}")
    lead_rows = q("SELECT id,name,phone,email,comment,page_title,status FROM contact_requests WHERE id>? ORDER BY id", (start_contact,))
    check("Browser lead row saved once with pending status", len([r for r in lead_rows if r["name"] == "QA Browser Lead"]) == 1,
          f"new_contact_rows={lead_rows}")
    pv_initial = [u for u in pvs if u.rstrip("/") == BASE]
    check("Home page_view events across session (initial counted once; revisits are new navigations)", len(pv_initial) >= 1,
          f"home_page_views={len(pv_initial)} total_page_views={len(pvs)}")

    out = {
        "base": BASE, "profile": profile, "start_tracker_id": start_id, "start_contact_id": start_contact,
        "results": results,
        "console_errors": console_errors, "page_errors": page_errors,
        "failed_requests": failed_requests,
        "http_errors": http_errors, "metrika_requests": metrika_requests,
        "third_party_yandex_map_metrika_requests": third_party_metrika,
        "dialogs": dialogs,
        "tracker_event_counts": dict(types), "page_view_urls": pvs,
        "tracker_events_sample": tr[:3],
        "contact_rows_new": lead_rows,
        "foreign_tracker_rows": [{"id": r["id"], "event_type": r["event_type"], "url": r["url"], "visitor_id": r["visitor_id"]} for r in foreign],
        "cookies": ck,
        "screenshots": sorted(p.name for p in SHOTS.glob("*.png")),
        "document_request_count": len(document_requests),
    }
    (QA / "browser_results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    check("No page errors (uncaught exceptions)", len(page_errors) == 0, page_errors)
    unexpected_http = [e for e in http_errors if not ("qa-missing-route" in e["url"] and e["status"] == 404)]
    check("No unexpected HTTP >=400 responses during browsing", len(unexpected_http) == 0, unexpected_http[:10])
    errs = [e for e in console_errors if "status of 404" not in e]
    check("Console errors other than the intentional 404 document", len(errs) == 0, f"all_console_errors={console_errors}")
    context.close()

shutil.rmtree(profile, ignore_errors=True)
print("\nRESULT:", "PASS" if all(r["ok"] for r in results) else "FAIL/CHECK", f"checks={len(results)} failed={sum(1 for r in results if not r['ok'])}")