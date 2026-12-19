#!/usr/bin/env python
"""Compare generated SSR meta with values dictated by legacy Django templates."""
from __future__ import annotations
import json, sys
from pathlib import Path
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
QA = Path(__file__).resolve().parent
gen = json.loads((QA/"generated-meta-dump.json").read_text(encoding="utf-8"))
content = Path(__file__).resolve().parents[2] / "content"
products = json.loads((content/"products.json").read_text(encoding="utf-8"))
services = json.loads((content/"services.json").read_text(encoding="utf-8"))
categories = json.loads((content/"categories.json").read_text(encoding="utf-8"))
SITE = "https://safeisol.ru"
LOGO = SITE + "/static/main/media/logo-ico.png"
p = products[0]
cat = [c for c in categories if c["slug"] == "termochehly"][0]
svc = [s for s in services if s["slug"] == "sborka-i-montazh-oborudovaniya-po-proektu-zakazchika"][0]
p_img = SITE + "/static/main/media/" + p["content"]["images"][0]["src"]

expected = {
 "home": {
  "title":"Термочехлы SAFEISOL — купить съёмную теплоизоляцию от производителя | Москва",
  "description":"Производство съёмных термочехлов SAFEISOL для арматуры, КИПиА, фланцев, турбин. Цена от производителя, расчёт теплопотерь, монтаж, доставка по РФ. 10 лет опыта, 1000+ проектов.",
  "keywords":"термочехлы купить, съёмная теплоизоляция, термочехлы для арматуры цена, теплоизоляция КИПиА, термочехлы от производителя, теплоизоляция трубопроводов, утепление арматуры, теплоизоляция фланцев, термочехлы Москва, SAFEISOL",
  "robots":"index, follow","canonical":SITE+"/",
  "og:type":"website","og:title":"Термочехлы SAFEISOL — съёмная теплоизоляция от производителя",
  "og:description":"Производство термочехлов для арматуры, КИПиА, фланцев, турбин. Цена от производителя, расчёт, монтаж, доставка по РФ.",
  "og:url":SITE+"/","og:site_name":"SAFEISOL — Безопасная теплоизоляция","og:locale":"ru_RU","og:image":LOGO,
  "twitter:card":"summary","twitter:title":"Термочехлы SAFEISOL — съёмная теплоизоляция от производителя",
  "twitter:description":"Производство термочехлов для арматуры, КИПиА, фланцев, турбин. Цена от производителя, доставка по РФ.","twitter:image":LOGO},
 "catalog": {
  "title":"Каталог термочехлов и теплоизоляционной продукции | SAFEISOL",
  "description":"Каталог термочехлов SAFEISOL: съёмная теплоизоляция для арматуры, КИПиА, фланцев, турбин. Взрывозащищённые, огнестойкие, логистические термочехлы. Цены от производителя.",
  "keywords":"каталог термочехлов, термочехлы SAFEISOL купить, теплоизоляция арматуры каталог, взрывозащищённые термочехлы, огнестойкие термочехлы, термочехлы для логистики, съёмная изоляция цена",
  "author":"ООО «Безопасная теплоизоляция»","robots":"index, follow","canonical":SITE+"/catalog/",
  "og:type":"website","og:title":"Каталог термочехлов SAFEISOL — цены от производителя",
  "og:description":"Съёмная теплоизоляция для арматуры, КИПиА, фланцев, турбин. Взрывозащищённые, огнестойкие, логистические термочехлы.",
  "og:image":SITE+"/static/logo.webp","og:url":SITE+"/catalog/","og:site_name":"SAFEISOL","og:locale":"ru_RU",
  "twitter:card":"summary","twitter:title":"Каталог термочехлов SAFEISOL — цены от производителя",
  "twitter:description":"Съёмная теплоизоляция для арматуры, КИПиА, фланцев, турбин."},
 "category": {
  "title":f"{cat['title']} — купить от производителя | SAFEISOL",
  "description":f"{cat['title']} от производителя SAFEISOL — купить съёмную теплоизоляцию с доставкой по РФ. Расчёт, проектирование, монтаж. Цены на сайте.",
  "keywords":f"{cat['title']} купить, {cat['title']} цена, {cat['title']} от производителя, съёмная теплоизоляция, SAFEISOL",
  "robots":"index, follow","canonical":SITE+f"/category/{cat['slug']}/",
  "og:title":f"{cat['title']} — купить от производителя | SAFEISOL",
  "og:description":f"{cat['title']} от SAFEISOL. Цена от производителя, расчёт теплопотерь, доставка по РФ.",
  "og:type":"website","og:url":SITE+f"/category/{cat['slug']}/","og:image":LOGO,"og:site_name":"SAFEISOL","og:locale":"ru_RU",
  "twitter:card":"summary","twitter:title":f"{cat['title']} — купить от производителя | SAFEISOL",
  "twitter:description":f"{cat['title']} от SAFEISOL. Цена от производителя, доставка по РФ.","twitter:image":LOGO},
 "product": {
  "title":f"{p['title']} — купить от производителя, цена | SAFEISOL",
  "description":f"{p['description']} Цена от производителя, расчёт и доставка по РФ.",
  "keywords":f"{p['keywords']}, {p['title']} купить, {p['title']} цена",
  "robots":"index, follow","canonical":SITE+f"/product/{p['slug']}/",
  "og:type":"product","og:title":f"{p['title']} — купить от производителя | SAFEISOL",
  "og:description":f"{p['description']} Цена от производителя, доставка по РФ.",
  "og:url":SITE+f"/product/{p['slug']}/","og:site_name":"SAFEISOL","og:locale":"ru_RU","og:image":p_img,
  "twitter:card":"summary_large_image","twitter:title":f"{p['title']} — купить от производителя | SAFEISOL",
  "twitter:description":f"{p['description']} Цена от производителя, доставка по РФ.","twitter:image":p_img},
 "services": {
  "title":"Услуги по теплоизоляции оборудования | SAFEISOL",
  "description":"Услуги по теплоизоляции: расчёт теплопотерь, предпроектное обследование, проектирование, монтаж термочехлов, производство под заказ. Заказать расчёт бесплатно.",
  "keywords":"расчёт теплопотерь заказать, монтаж теплоизоляции, проектирование теплоизоляции, обследование оборудования, установка термочехлов, теплоизоляционные работы цена",
  "robots":"index, follow","canonical":SITE+"/services/",
  "og:title":"Услуги по теплоизоляции оборудования — SAFEISOL",
  "og:description":"Расчёт теплопотерь, обследование, проектирование, монтаж термочехлов. Производство под заказ по чертежам.",
  "og:image":LOGO,"og:url":SITE+"/services/","og:type":"website","og:site_name":"SAFEISOL","og:locale":"ru_RU",
  "twitter:card":"summary","twitter:title":"Услуги по теплоизоляции оборудования — SAFEISOL",
  "twitter:description":"Расчёт теплопотерь, обследование, проектирование, монтаж термочехлов.","twitter:image":LOGO},
 "service": {
  "title":f"{svc['name']} — заказать услугу | SAFEISOL",
  "description":f"{svc['name']} от SAFEISOL. Профессиональное выполнение работ по теплоизоляции промышленного оборудования. Бесплатный расчёт, гарантия качества.",
  "keywords":f"{svc['name']}, заказать теплоизоляцию, услуги теплоизоляции, SAFEISOL услуги, теплоизоляционные работы заказать",
  "robots":"index, follow","canonical":SITE+f"/services/{svc['slug']}/",
  "og:title":f"{svc['name']} — SAFEISOL","og:description":f"{svc['name']}. Профессиональные услуги по теплоизоляции от производителя SAFEISOL.",
  "og:type":"website","og:url":SITE+f"/services/{svc['slug']}/","og:site_name":"SAFEISOL","og:image":LOGO,"og:locale":"ru_RU",
  "twitter:card":"summary","twitter:title":f"{svc['name']} — SAFEISOL",f"twitter:description":f"{svc['name']}. Профессиональные услуги по теплоизоляции."},
 "about": {
  "title":"О компании «Безопасная теплоизоляция» — производитель термочехлов | SAFEISOL",
  "description":"ООО «Безопасная теплоизоляция» — производитель термочехлов SAFEISOL. 10 лет на рынке, 1000+ проектов. Собственное производство в Москве, полный цикл от расчёта до монтажа.",
  "keywords":"безопасная теплоизоляция производитель, SAFEISOL компания, производство термочехлов Москва, завод теплоизоляции, съёмная теплоизоляция производитель",
  "author":"ООО «Безопасная теплоизоляция»","robots":"index, follow","canonical":SITE+"/about/",
  "og:type":"website","og:title":"О компании SAFEISOL — производитель термочехлов с 2015 года",
  "og:description":"Собственное производство в Москве. 1000+ реализованных проектов. Полный цикл: расчёт, проектирование, изготовление, монтаж.",
  "og:image":SITE+"/static/logo.webp","og:url":SITE+"/about/","og:site_name":"SAFEISOL","og:locale":"ru_RU",
  "twitter:card":"summary","twitter:title":"О компании SAFEISOL — производитель термочехлов",
  "twitter:description":"Собственное производство в Москве. 1000+ реализованных проектов.","twitter:image":LOGO},
 "certificates": {
  "title":"Сертификаты качества термочехлов | SAFEISOL",
  "description":"Сертификаты качества термочехлов SAFEISOL. Соответствие ГОСТ, ТУ 5760-001-44498679-2015, ТУ 5760-002-44498679-2017. Сертифицированное взрывозащищённое оборудование.",
  "keywords":"сертификаты термочехлы, ГОСТ теплоизоляция, сертификат SAFEISOL, ТУ термочехлы, сертификат взрывозащита, качество теплоизоляции",
  "robots":"index, follow","canonical":SITE+"/about/certificates/",
  "og:type":"website","og:title":"Сертификаты качества термочехлов | SAFEISOL",
  "og:description":"Сертификаты соответствия ГОСТ, ТУ для термочехлов SAFEISOL.","og:url":SITE+"/about/certificates/",
  "og:site_name":"SAFEISOL","og:locale":"ru_RU","og:image":LOGO,
  "twitter:card":"summary","twitter:title":"Сертификаты качества термочехлов | SAFEISOL",
  "twitter:description":"Сертификаты ГОСТ, ТУ для термочехлов SAFEISOL.","twitter:image":LOGO},
 "contacts": {
  "title":"Контакты ООО «Безопасная теплоизоляция» | SAFEISOL",
  "description":"Контакты производителя термочехлов SAFEISOL. Телефон +7 (499) 499-21-27, email sale@safeisol.ru. Москва, Варшавское шоссе. Бесплатная консультация и расчёт.",
  "keywords":"SAFEISOL контакты, безопасная теплоизоляция телефон, заказать термочехлы Москва, производитель теплоизоляции контакты, купить термочехлы телефон",
  "robots":"index, follow","canonical":SITE+"/contacts/",
  "og:type":"website","og:title":"Контакты SAFEISOL — телефон, email, адрес",
  "og:description":"Контакты производителя термочехлов SAFEISOL. +7 (499) 499-21-27.","og:url":SITE+"/contacts/",
  "og:image":LOGO,"og:site_name":"SAFEISOL","og:locale":"ru_RU",
  "twitter:card":"summary","twitter:title":"Контакты SAFEISOL — телефон, email, адрес",
  "twitter:description":"Контакты производителя термочехлов SAFEISOL. +7 (499) 499-21-27.","twitter:image":LOGO},
 "delivery": {
  "title":"Доставка термочехлов по всей России — сроки и условия | SAFEISOL",
  "description":"Доставка термочехлов SAFEISOL по всей России транспортными компаниями. Отправка из Москвы, быстрые сроки, надёжная упаковка. Доставка теплоизоляции в любой регион РФ.",
  "keywords":"доставка термочехлов, доставка теплоизоляции по России, отправка термочехлов, SAFEISOL доставка, транспортировка теплоизоляции",
  "robots":"index, follow","canonical":SITE+"/delivery/",
  "og:type":"website","og:title":"Доставка термочехлов по России — SAFEISOL",
  "og:description":"Доставка термочехлов SAFEISOL по всей России. Отправка из Москвы.","og:url":SITE+"/delivery/",
  "og:image":LOGO,"og:site_name":"SAFEISOL","og:locale":"ru_RU",
  "twitter:card":"summary","twitter:title":"Доставка термочехлов по России — SAFEISOL",
  "twitter:description":"Доставка термочехлов SAFEISOL по всей России. Отправка из Москвы.","twitter:image":LOGO},
 "projects": {
  "title":"Выполненные проекты по теплоизоляции | SAFEISOL",
  "description":"Более 1000 реализованных проектов по теплоизоляции оборудования. Термочехлы SAFEISOL для нефтегазовой, химической, энергетической промышленности. Фото выполненных работ.",
  "keywords":"выполненные проекты теплоизоляция, примеры работ термочехлы, портфолио SAFEISOL, реализованные проекты изоляция, теплоизоляция промышленного оборудования",
  "robots":"index, follow","canonical":SITE+"/complete_projects/",
  "og:type":"website","og:title":"Выполненные проекты по теплоизоляции — SAFEISOL",
  "og:description":"1000+ реализованных проектов. Термочехлы SAFEISOL для промышленности.","og:url":SITE+"/complete_projects/",
  "og:image":LOGO,"og:site_name":"SAFEISOL","og:locale":"ru_RU",
  "twitter:card":"summary","twitter:title":"Выполненные проекты по теплоизоляции — SAFEISOL",
  "twitter:description":"1000+ реализованных проектов. Термочехлы SAFEISOL для промышленности.","twitter:image":LOGO},
 "404": {
  "title":"Страница не найдена",
  "description":"Извините, страница не найдена. Возможно, она была удалена или перемещена.",
  "robots":"noindex, follow","og:title":"Страница не найдена | SafeIsol",
  "og:description":"Ошибка 404. Такой страницы на сайте SafeIsol не существует.","og:image":LOGO,
  "og:url":SITE+"/404","og:type":"website","og:site_name":"SafeIsol"},
}
# Fields that the legacy template must NOT emit.
expected_absent = {
 "catalog":["twitter:image"], "service":["twitter:image"], "404":["canonical","twitter:card","og:locale"],
}
total=0; mismatches=[]; absent_errors=[]
for page, fields in expected.items():
    meta = gen[page]["meta"]; links = gen[page]["links"]
    for key, want in fields.items():
        total += 1
        if key == "canonical":
            got = next((l["href"] for l in links if l["rel"]=="canonical"), None)
        elif key == "title":
            # title lives in <title>, not meta; pull it from the raw dump via probe results
            got = None
        else:
            vals = meta.get(key)
            got = vals[0] if vals else None
        if key == "title":
            pj = json.loads((QA/"preview_probe_results.json").read_text(encoding="utf-8"))
            pathmap = {"home":"/","catalog":"/catalog/","category":"/category/termochehly/","product":f"/product/{p['slug']}/",
                       "services":"/services/","service":f"/services/{svc['slug']}/","about":"/about/","certificates":"/about/certificates/",
                       "contacts":"/contacts/","delivery":"/delivery/","projects":"/complete_projects/","404":"/404/"}
            if page == "404":
                import re
                h = (Path(__file__).resolve().parents[2] / "frontend" / ".output" / "public" / "404" / "index.html").read_text(encoding="utf-8")
                got = re.search(r"<title>(.*?)</title>", h, re.S).group(1)
            else:
                got = pj["pages"][pathmap[page]]["title"]
        if got != want:
            mismatches.append({"page":page,"field":key,"expected":want,"got":got})
    for key in expected_absent.get(page, []):
        if key == "canonical":
            got = next((l["href"] for l in links if l["rel"]=="canonical"), None)
        else:
            got = (meta.get(key) or [None])[0]
        if got not in (None,):
            absent_errors.append({"page":page,"field":key,"unexpected":got})
print(f"SEO fields compared: {total} across {len(expected)} representative pages")
print(f"mismatches: {len(mismatches)}")
for m in mismatches: print(m)
print(f"unexpected legacy-absent fields: {len(absent_errors)}")
for m in absent_errors: print(m)
out={"total_fields_compared":total,"pages":list(expected),"mismatches":mismatches,"unexpected_absent_fields":absent_errors}
(QA/"seo_parity_results.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")