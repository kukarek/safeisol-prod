import json,sys
sys.stdout.reconfigure(encoding="utf-8")
ps=json.load(open("content/products.json",encoding="utf-8"))
for p in ps:
    c=p.get("content",{})
    print(p["slug"], "| tables_key=", "tables" in c, "docs_key=", "documents" in c, "n_img=", len(c.get("images",[])))
