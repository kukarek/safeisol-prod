#!/usr/bin/env python
"""Round-2 QA: real-API lead modal UI against isolated previews 3100 (dedupe) and 3101 (rate limit)."""
from __future__ import annotations
import json, shutil, sqlite3, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
QA=Path(__file__).resolve().parent; RUN=Path((QA/"r2-rundir.txt").read_text().strip())
PROFILE=tempfile.mkdtemp(prefix="safeisol-qa-r2-modal-")
SHOTS=QA.parent/"screenshots"
checks=[]; dialogs=[]; responses=[]; console_errors=[]; page_errors=[]
def rec(name, ok, detail=""):
    checks.append({"check":name,"ok":bool(ok),"detail":str(detail)})
    print(("PASS " if ok else "FAIL ")+name+": "+str(detail)[:500])
def rows(db, email):
    con=sqlite3.connect(RUN/db); n=con.execute("select count(*) from contact_requests where email=?", (email,)).fetchone()[0]; total=con.execute("select count(*) from contact_requests").fetchone()[0]; con.close(); return n,total
def fill(page, name, phone, email, comment):
    page.locator("#contactForm input[name=name]").fill(name)
    page.locator("#contactForm input[name=phone]").fill(phone)
    page.locator("#contactForm input[name=email]").fill(email)
    page.locator("#contactForm textarea[name=comment]").fill(comment)
def open_modal(page):
    page.locator(".openModalForm").first.click()
    page.wait_for_function("getComputedStyle(document.querySelector('#modal-form')).display === 'flex'")
    page.wait_for_timeout(300)

with sync_playwright() as pw:
    ctx=pw.chromium.launch_persistent_context(PROFILE, headless=True, viewport={"width":1366,"height":900}, locale="ru-RU")
    page=ctx.pages[0] if ctx.pages else ctx.new_page()
    page.on("console", lambda m: console_errors.append(m.text) if m.type=="error" else None)
    page.on("pageerror", lambda e: page_errors.append(str(e)))
    page.on("dialog", lambda d: (dialogs.append(d.message), d.accept()))
    page.on("response", lambda r: responses.append({"status": r.status, "url": r.url}) if r.request.method=="POST" and r.url.endswith("/api/send_contacts/") else None)

    # --- Duplicate UI on preview 3100 -> isolated dedupe API 8200 ---
    try:
        page.goto("http://127.0.0.1:3100/product/tiermochiekhly-vzryvozashchishchionnyie-safeisol-ex/", wait_until="networkidle")
        page.wait_for_selector(".openModalForm")
        open_modal(page)
        name="QA R2 Modal Duplicate"; phone="+7 (904) 400-00-01"; email="qa.r2.modal.duplicate@example.com"; comment="modal duplicate test"
        fill(page, name, phone, email, comment)
        n0,total0=rows("dupe.db", email)
        page.locator("#contactForm .submit-btn").click()
        page.wait_for_function("getComputedStyle(document.querySelector('#modal-form')).display === 'none'", timeout=15000)
        page.wait_for_timeout(500)
        rec("Modal first submit shows success text", "Заявка принята!" in dialogs, f"dialogs={dialogs}")
        rec("Modal first submit returned 200", any(x["status"]==200 for x in responses), f"responses={responses}")
        n1,total1=rows("dupe.db", email)
        rec("Modal first submit inserted exactly one row", n1==1 and total1==total0+1, f"by_email={n1} total {total0}->{total1}")

        open_modal(page)
        fill(page, name, phone, email, comment)
        dialogs_before=len(dialogs); responses_before=len(responses)
        page.locator("#contactForm .submit-btn").click()
        # wait for a new dialog and response
        deadline=0
        while len(dialogs)==dialogs_before and deadline<100:
            page.wait_for_timeout(100); deadline+=1
        page.wait_for_timeout(600)
        new_dialogs=dialogs[dialogs_before:]
        new_responses=responses[responses_before:]
        visible=page.evaluate("getComputedStyle(document.querySelector('#modal-form')).display")=="flex"
        rec("Modal duplicate shows exact 'Заявка уже отправлена.'", new_dialogs==["Заявка уже отправлена."], f"new_dialogs={new_dialogs} all={dialogs}")
        rec("Modal duplicate request returned 409", any(x["status"]==409 for x in new_responses), f"new_responses={new_responses}")
        rec("Modal stays open after duplicate", visible, f"display={'flex' if visible else 'not-flex'}")
        n2,total2=rows("dupe.db", email)
        rec("Duplicate modal submit added no row", n2==1 and total2==total1, f"by_email={n2} total {total1}->{total2}")
        page.screenshot(path=str(SHOTS/"r2-modal-duplicate-stays-open.png"))
    except Exception as e:
        rec("Modal duplicate section exception", False, repr(e))
        page.screenshot(path=str(SHOTS/"r2-modal-duplicate-error.png"))

    # --- 429 UI on preview 3101 -> isolated rate-limit API 8201 (already exhausted by HTTP sequence) ---
    try:
        page2=ctx.new_page()
        page2.on("console", lambda m: console_errors.append(m.text) if m.type=="error" else None)
        page2.on("pageerror", lambda e: page_errors.append(str(e)))
        page2.on("dialog", lambda d: (dialogs.append(d.message), d.accept()))
        responses2=[]
        page2.on("response", lambda r: responses2.append({"status": r.status, "url": r.url}) if r.request.method=="POST" and r.url.endswith("/api/send_contacts/") else None)
        page2.goto("http://127.0.0.1:3101/product/korobki-soedinitelnye-vzryvozashishennye-safeisol-ex/", wait_until="networkidle")
        open_modal(page2)
        fill(page2, "QA R2 Modal 429", "+7 (904) 400-00-02", "qa.r2.modal.429@example.com", "modal 429 test")
        dialogs_before=len(dialogs)
        page2.locator("#contactForm .submit-btn").click()
        deadline=0
        while len(dialogs)==dialogs_before and deadline<100:
            page2.wait_for_timeout(100); deadline+=1
        page2.wait_for_timeout(500)
        new_dialogs=dialogs[dialogs_before:]
        visible=page2.evaluate("getComputedStyle(document.querySelector('#modal-form')).display")=="flex"
        rec("Modal 429 shows server rate-limit detail exactly", new_dialogs==["Слишком много заявок. Попробуйте позже."], f"new_dialogs={new_dialogs}")
        rec("Modal 429 request returned 429", any(x["status"]==429 for x in responses2), f"responses={responses2}")
        rec("Modal stays open after 429", visible, f"display={'flex' if visible else 'not-flex'}")
        n3,total3=rows("rate.db", "qa.r2.modal.429@example.com")
        rec("429 modal submit added no row (rate DB still 4 rows)", n3==0 and total3==4, f"by_email={n3} total={total3}")
        page2.screenshot(path=str(SHOTS/"r2-modal-429-stays-open.png"))
    except Exception as e:
        rec("Modal 429 section exception", False, repr(e))
    ctx.close()
shutil.rmtree(PROFILE, ignore_errors=True)
out={"checks":checks,"dialogs":dialogs,"responses":responses,"console_errors":console_errors,"page_errors":page_errors}
(QA/"r2-modal-browser-results.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print("RESULT:", "PASS" if all(c["ok"] for c in checks) else "FAIL", "checks=",len(checks),"failed=",sum(1 for c in checks if not c["ok"]))
print("console_errors:",console_errors); print("page_errors:",page_errors)
