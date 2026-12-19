import json,re,sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
QA=Path("qa/evidence").resolve(); PUB=Path("frontend/.output/public")
pages={"home":"index.html","catalog":"catalog/index.html","category":"category/termochehly/index.html",
"product":"product/tiermochiekhly-vzryvozashchishchionnyie-safeisol-ex/index.html","services":"services/index.html",
"service":"services/sborka-i-montazh-oborudovaniya-po-proektu-zakazchika/index.html","about":"about/index.html",
"certificates":"about/certificates/index.html","contacts":"contacts/index.html","delivery":"delivery/index.html",
"projects":"complete_projects/index.html","404":"404/index.html"}
legacy_types={"home":{"Organization","WebSite","FAQPage"},"catalog":{"CollectionPage"},"category":{"CollectionPage"},
"product":{"Product"},"services":{"Service"},"service":{"Service"},"about":{"AboutPage"},"certificates":set(),
"contacts":{"LocalBusiness"},"delivery":set(),"projects":{"CollectionPage"},"404":set()}
ok=True; rows=[]
for name,rel in pages.items():
    html=(PUB/rel).read_text(encoding="utf-8")
    lds=re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>',html,re.S)
    types=set()
    for blob in lds:
        try: types.add(json.loads(blob).get("@type"))
        except Exception: pass
    missing=legacy_types[name]-types
    extra=types-legacy_types[name]
    ok = ok and not missing
    rows.append({"page":name,"legacy_types":sorted(legacy_types[name]),"generated_types":sorted(t for t in types if t),"missing":sorted(missing),"extra":sorted(extra)})
    print(name,"legacy=",sorted(legacy_types[name]),"generated=",sorted(t for t in types if t),"missing=",sorted(missing),"extra=",sorted(extra))
print("all_legacy_jsonld_types_present=",ok)
(QA/"jsonld_types_results.json").write_text(json.dumps({"ok":ok,"rows":rows},ensure_ascii=False,indent=2),encoding="utf-8")
