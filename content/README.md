# Safeisol content handoff

Role: content-curator, stage parallel-1.  
Snapshot date: 2026-12-19 (Europe/Moscow).  
Live source: https://safeisol.ru/  
Status: content and static assets migrated for the Nuxt 3 + FastAPI stack. No deployment, no Django admin, no legacy files edited.

This directory is the versioned content layer. It is plain UTF-8 JSON, with unescaped Cyrillic, so content changes ship by rebuild/redeploy. The frontend must treat these files as read-only input.

## Deliverables

| Path | Contents |
|---|---|
| [categories.json](categories.json) | 2 categories, live display order |
| [products.json](products.json) | 7 products, live display order, legacy product content preserved |
| [services.json](services.json) | 4 services, live display order, legacy block arrays |
| [projects.json](projects.json) | 37 completed projects, live alt names, live order |
| [certificates.json](certificates.json) | 11 certificates, live order |
| [validate.mjs](validate.mjs) | dependency-free Node validation script |
| [../frontend/public/static/main/](../frontend/public/static/main/) | byte-for-byte copy of main/static/main (347 files) |

## Source and method

Primary structured source: **data.json**, restricted to the `main.*` content models:

- `main.category` -> categories.json
- `main.product` -> products.json
- `main.service` -> services.json
- `main.completeproject` -> projects.json
- `main.certificate` -> certificates.json

No `auth.*`, `sessions.session`, `admin.logentry`, `main.contactrequest`, tracker, or test data was extracted. The data.json records hold legacy primary keys; those primary keys are preserved as the JSON `id` values (including non-contiguous ids).

Current public text and display order were verified against the live site on 2026-12-19:

- https://safeisol.ru/catalog/ (category order, product order)
- all 7 product pages under https://safeisol.ru/product/<slug>/
- https://safeisol.ru/services/ and all 4 service pages under https://safeisol.ru/services/<slug>/
- https://safeisol.ru/about/certificates/
- https://safeisol.ru/complete_projects/?page=1 through ?page=5

Live product titles, brief descriptions, description blocks, tables and document lists matched the fixture except for the differences listed below. The live site was treated as authoritative for order, images/alts, metadata and changed text.

The legacy template/model references were main/models.py, main/templates/main/*.html, main/static/main/** and main/templatetags/main_tags.py. They determine how the frontend should assemble URLs from this JSON.

## Counts

| Content | Count | IDs |
|---|---:|---|
| Categories | 2 | 1, 5 |
| Products | 7 | 1, 2, 3, 4, 5, 6, 7 |
| Services | 4 | 0, 1, 2, 4 |
| Projects | 37 | 1..37 |
| Certificates | 11 | 0..10 |

Counts match both data.json and the live site; no live records are missing or extra. No products or services were invented.

## Display order

### Categories (live order)

| Position | id | slug | title |
|---:|---:|---|---|
| 1 | 1 | termochehly | Термочехлы |
| 2 | 5 | sistemy-asu-tp | Системы АСУ ТП |

### Products (live order)

| Position | id | slug | title |
|---:|---:|---|---|
| 1 | 1 | tiermochiekhly-vzryvozashchishchionnyie-safeisol-ex | Термочехлы взрывозащищенные SAFEISOL Ex |
| 2 | 2 | termochehly-safeisol-dlya-zaporno-reguliruyushej-armatury | Термочехлы SAFEISOL для запорно-регулирующей арматуры |
| 3 | 3 | termochehly-ognestojkie-safeisol | Термочехлы огнестойкие SAFEISOL |
| 4 | 5 | termochehly-safeisol-dlya-parovyh-i-gazovyh-turbin | Термочехлы SAFEISOL для паровых и газовых турбин |
| 5 | 6 | korobki-soedinitelnye-vzryvozashishennye-safeisol-ex | Коробки соединительные взрывозащищенные SAFEISOL Ex |
| 6 | 4 | termochehly-safeisol-fl-dlya-evropallet-i-roll-kontejnerov | Термочехлы SAFEISOL FL для европаллет и Ролл контейнеров |
| 7 | 7 | avtomatizirovannye-sistemy-upravleniya-tehnologicheskimi-processami-i-zashity | Системы АСУ ТП |

Category grouping uses the product `category` id: category 1 contains products 1,2,3,5,6,4 in that order; category 5 contains product 7.

### Services (live order)

| Position | id | slug | live name |
|---:|---:|---|---|
| 1 | 1 | sborka-i-montazh-oborudovaniya-po-proektu-zakazchika | Сборка и монтаж оборудования по проекту заказчика. |
| 2 | 2 | predproektnoe-obsledovanie-i-montazhnye-raboty | Предпроектное обследование и монтажные работы. |
| 3 | 4 | proizvodstvo-termochehlov-pod-vashim-brendom | Производство термочехлов под вашим брендом. |
| 4 | 0 | kompleksnye-uslugi-svyazannye-s-proektirovaniem-i-vnedreniem-teploizolyacii | Комплексные услуги связанные с проектированием и внедрением теплоизоляции. |

### Projects (live order)

37 entries. Names are the current live alts "Проект 1" .. "Проект 37"; `image_path` is "1.png" .. "37.png". The live pagination is 8 + 8 + 8 + 8 + 5 items. IDs and image paths match data.json.

### Certificates (live order)

Live order equals fixture order:

1. iso_ooo_bezopasnaya_teploizolyaciya.jpg (id 0)
2. iso_ooo_bezopasnaya_teploizolyaciya2.jpg (id 1)
3. otkaznoye_kachestvo.jpg (id 2)
4. sert_iso_audit_bt.jpg (id 3)
5. sertifikat_safeisol_fl_2020.jpg (id 4)
6. sertifikat_safeisol_ng.jpg (id 5)
7. sertifikat_termochekhly_vzryvozashchishchennyye_safeisol_ex_bezopasnaya_teploizolyatsiya.jpg (id 6)
8. sertifikat_termochekhly_vzryvozashchishchennyye_safeisol_ex_bezopasnaya_teploizolyatsiya_pril1.jpg (id 7)
9. sertifikat_termochekhly_vzryvozashchishchennyye_safeisol_ex_bezopasnaya_teploizolyatsiya_pril2.jpg (id 8)
10. sertifikat_termochekhly_vzryvozashchishchennyye_safeisol_ex_bezopasnaya_teploizolyatsiya_pril3.jpg (id 9)
11. sertifikat_termochekhly_vzryvozashchishchennyye_safeisol_ex_bezopasnaya_teploizolyatsiya_pril4.jpg (id 10)

## JSON schemas

### categories.json

```json
[
  { "id": 1, "title": "Термочехлы", "slug": "termochehly" }
]
```

- `id`: integer legacy Category pk.
- `title`: display title.
- `slug`: unique category slug, used in `/category/<slug>/`.

### products.json

```json
[
  {
    "id": 1,
    "title": "Термочехлы взрывозащищенные SAFEISOL Ex",
    "slug": "tiermochiekhly-vzryvozashchishchionnyie-safeisol-ex",
    "category": 1,
    "keywords": "live product.keywords",
    "description": "live product.description",
    "content": {
      "images": [
        {
          "src": "explosion-proof thermal cover/1111.png",
          "type": "image",
          "thumbnail": "thumbnails/explosion-proof thermal cover/1111.png",
          "alt": "live alt text"
        }
      ],
      "tables": [
        { "header": "...", "columns": ["...", "..."], "rows": [["...", "..."]] }
      ],
      "documents": [
        { "src": "ОПРОСНЫЙ ЛИСТ ... .docx", "name": "...", "size": "...", "format": "DOCX" }
      ],
      "brief_desc": "legacy brief description",
      "description": [
        { "type": "paragraph", "value": "..." },
        { "type": "list", "value": { "title": "...", "values": ["..."] } },
        { "type": "img", "value": "explosion-proof thermal cover/IMG_20240213_180403.png", "alt": "" }
      ],
      "title": "legacy content title, present where data.json had it"
    }
  }
]
```

Legacy product content keys and values are preserved: `images`, `tables`, `documents`, `brief_desc`, `description`, and `title` where present. No content key was renamed or dropped. The top-level `keywords` and `description` fields are the current live product metadata (see the difference note below).

Image/document URL assembly must stay as in the legacy templates:

- product image full size: `/static/main/media/<src>`
- product thumbnail: `/static/main/media/thumbnails/<src>`
- the legacy `thumbnail` value itself is `thumbnails/<src>`; it resolves as `/static/main/media/<thumbnail>`. Do not prepend `thumbnails/` a second time; the legacy template used `image.src`, not `image.thumbnail`.
- description image block: `/static/main/media/<value>` (legacy `|webp` filter may swap a `.png` sibling for `.webp` when present)
- document: `/static/main/documents/<src>`
- product images are in live display order; `images[0]` is the main image and the live catalog thumbnail.

Supported description block shapes in these files: `paragraph` (`value` string), `list` (`value.title` optional, `value.values` string array), `img` (`value` relative media path, `alt` optional). The list object has no `title` key when the legacy value had none.

### services.json

```json
[
  {
    "id": 1,
    "name": "Сборка и монтаж оборудования по проекту заказчика.",
    "slug": "sborka-i-montazh-oborudovaniya-po-proektu-zakazchika",
    "content": [
      { "type": "paragraph", "value": "..." },
      { "type": "list", "value": { "title": "...", "values": ["..."] } },
      { "type": "paragraph", "value": "..." }
    ]
  }
]
```

`content` is the legacy block array, unchanged apart from the live text updates listed below. List blocks keep the legacy `title` key presence (for example, the "Комплексные услуги..." block has no `title` key). `id` is the legacy Service pk, so ids are not contiguous.

### projects.json

```json
[ { "id": 1, "name": "Проект 1", "image_path": "1.png" } ]
```

Image paths:

- full size: `/static/main/media/complete projects/<image_path>`
- thumbnail: `/static/main/media/thumbnails/complete projects/<image_path>`
- legacy full-size rendering uses the `.webp` sibling when present; the mirrored tree contains both `.png` and `.webp` for every project.

### certificates.json

```json
[ { "id": 0, "title": "iso_ooo_bezopasnaya_teploizolyaciya.jpg" } ]
```

Rendered as `/static/main/media/certificates/<title>`.

## Live-vs-fixture differences

These are the differences between data.json and the live site captured on 2026-12-19. Everything not listed here matched: product titles, brief descriptions, description paragraphs/lists (except ASUTP), all table headers/rows, all documents, service names/paragraphs/list values (except sborka), certificate order, category order and project images.

1. **Product display order changed.** data.json order is ids 1,2,3,4,5,6,7. Live order is 1,2,3,5,6,4,7 (Ex, zaporno, ognestojkie, parovye, korobki, FL, ASUTP). products.json follows live.
2. **Product image order changed on three products.** The image sets are the same, but the order (and therefore main/catalog image) now follows live:
   - Ex: fixture 4444,1111,2222,3333 -> live 1111,2222,3333,4444. The live page adds alt text to all four images: 1111/2222/3333 "Термочехол для прибора КИП с индикацией с прозрачным смотровым окном"; 4444 "Термочехол для рахсодомера ИРВИС" (live spelling kept verbatim).
   - Ognestojkie: fixture 1111,2222 -> live 2222,1111. Alts unchanged.
   - FL: fixture 3333,1111,2222 -> live 1111,2222,3333. Alts unchanged.
   - Zaporno, parovye, korobki and ASUTP image arrays matched live order already.
3. **Product `keywords` and `description` are populated from live metadata.** data.json product records have no top-level `keywords` or `description` at all, while live product pages expose both in meta tags. They were reconstructed by removing the suffixes added by the legacy product template:
   - description suffix: " Цена от производителя, расчёт и доставка по РФ."
   - keywords suffix: ", <product title> купить, <product title> цена"
   All 7 products now have non-empty values. The recovered values are current live public metadata, not invented copy. If the legacy meta suffix changes on the site, this reconstruction must be revisited.
4. **ASUTP description block structure changed.** Fixture had 6 blocks: a standalone paragraph "Основные этапы работы с автоматизированными системами:" followed by a list whose `title` was "". Live has 5 blocks: the list itself has the title "Основные этапы работы с автоматизированными системами:" and the standalone paragraph is gone. The 5 list values are unchanged. products.json follows live.
5. **Services order changed.** data.json record order is ids 2,0,4,1. Live order is 1,2,4,0 (sborka, predproektnoe, proizvodstvo, kompleksnye). services.json follows live.
6. **Service "Сборка и монтаж..." text changed.**
   - name: fixture "Сборка и монтаж оборудования для АСУ по проекту заказчика." -> live "Сборка и монтаж оборудования по проекту заказчика." (the words "для АСУ" are gone).
   - second block list title: fixture "Наши специалисты могут начать и продолжить работу на любой стадии проекта. Изучив монтажные схемы мы сможем осуществить:" -> live "Мы с радостью поможем и включимся в работу на любой стадии проекта. Изучив монтажные схемы мы сможем осуществить:".
   The rest of that service and the other three services are unchanged. Legacy double spaces (for example "СП 61.13330.2012  мы" in "Комплексные услуги...") were kept.
7. **Completed-project names are the live short alts.** data.json has longer descriptive names; the live pages render alt "Проект N" for N=1..37. projects.json uses "Проект N" as required. The longer descriptions were dropped from the new content because the schema only allows `id`, `name`, `image_path`; they remain available in data.json. Examples:
   - id 1: "Термочехол взрывозащищенный SAFEISOL Ex для датчика измерения расхода Ирвис" -> "Проект 1".
   - id 24: "Система АСУ ТП для управления узлом учета нефти с функцией управления через панель оператора" -> "Проект 24".
   - id 37: "Термочехлы SAFEISOL для теплового пункта" -> "Проект 37".
   IDs and image paths did not change.
8. **No changes** to category order/titles, certificate order/titles, product titles, project image paths, product tables, product documents, product brief descriptions, or product description paragraphs/lists other than the ASUTP structure above.

## Static mirror

Source: `main/static/main/`  
Destination: `frontend/public/static/main/`

The entire legacy tree was copied recursively, preserving paths, spaces and case. This deliberately includes CSS, JS, media, fonts, documents, thumbnails and the legacy root-level document, so every `/static/main/...` URL remains valid. No other legacy directory was copied.

- Files: **347** (css 20, documents 3, js 10, media 313, root-level DOCX 1).
- Total size: 117,840,493 bytes (~112.38 MiB).
- SHA-256 parity: **347/347** files are byte-identical to `main/static/main` (rechecked by validate.mjs).
- Case/space sanity: `media/complete projects/1.png`, `media/explosion-proof thermal cover/1111.png`, `media/thumbnails/complete projects/1.png` and the root-level `ОПРОСНЫЙ ЛИСТ ДЛЯ ТЕРМОЧЕХЛОВ SAFEISOL ГИБКАЯ ВСТАВКА.docx` all exist in the destination.
- The mirrored tree also contains `.webp` variants for most images (156 `.webp` vs 144 `.png`), matching the legacy `|webp` filter behavior.

Selected size/hash examples (same in source and destination):

| File | Bytes | SHA-256 |
|---|---:|---|
| css/base.css | 1,636 | 7661969252388b1164d759ddd5f56a3fb0f77a434d7a8672f9b3f39ec184d0dd |
| media/logo-ico.png | 4,896 | 54b7b3081b79004c0c16fb6c751fa9ca9dba2e58a93406133b0ab13955b2c4a3 |
| media/complete projects/1.png | 1,779,837 | ee55224ab035aa715b70f197f13833fd2bcbf5e23787d9b9c4a72e6cca9f9248 |
| documents/ОПРОСНЫЙ ЛИСТ ДЛЯ ТЕРМОЧЕХЛОВ ВЗРЫВОЗАЩИЩЕННЫЙ SAFEISOL Ex.docx | 304,023 | 29f0a9e6877a275dbd6f45264e7625d23e443284dbe388faee789c697dd49623 |

## Asset resolution and validation

Run from the repository root:

```bash
node content/validate.mjs
```

Result on 2026-12-19:

```text
Safeisol content validation
content files: categories=2, products=7, services=4, projects=37, certificates=11
asset references checked: 148 (missing 0)
sensitive source values checked: 21
note: static mirror files: 347 | {"css":20,"documents":3,"js":10,"media":313,"ОПРОСНЫЙ ЛИСТ ДЛЯ ТЕРМОЧЕХЛОВ SAFEISOL ГИБКАЯ ВСТАВКА.docx":1}
note: static SHA-256 comparisons: 347/347
RESULT: PASS (2025 checks, 0 errors)
```

The script:

- requires the five files to parse as UTF-8 JSON with no BOM, no replacement characters and no `\u04xx`-escaped Cyrillic;
- enforces the exact schemas, counts, live display order, unique per-entity slugs/ids and valid product category ids;
- checks every product image `src` and `thumbnail`, the generated thumbnail path, every product description image, every product document, every project full/thumbnail image and every certificate filename under `frontend/public/static/main`;
- checks the product image/document/table/brief sets and content keys against data.json, and verifies project ids/image paths and certificate order against the fixture;
- scans for values from data.json `auth.user`, `sessions.session` and `main.contactrequest` records, admin/auth/session markers, non-public email addresses and non-public phone numbers;
- verifies that all 347 legacy static files exist in the mirror with matching SHA-256 hashes.

The script is offline and deterministic. It requires `data.json` and `main/static/main` to remain in the repository for fixture and copy-parity checks. Expected order/name constants are snapshots of the live site; if the live site changes, refresh the content and those constants before rerunning.

**Missing assets: none.** All 148 explicit asset references resolved; 0 missing. This covers 19 product images (each checked as src + legacy thumbnail key + generated thumbnail), 3 product description images, 3 product documents, 37 project full/thumbnail pairs and 11 certificates.

## Unresolved gaps and notes for Lead / frontend-engineer

1. **Point-in-time content.** This is a 2026-12-19 snapshot. The architecture intentionally has no runtime content editor or live sync; later live changes need a new curation pass and validation update.
2. **Project alt names.** Per the task, the current live short "Проект N" names replace the longer fixture descriptions. If the owner later wants descriptive alt text back, it must be re-imported from data.json or the old site; it is not in the new projects.json.
3. **Product metadata reconstruction.** Product top-level `description`/`keywords` are not in data.json and were recovered from live meta tags by stripping the legacy template suffixes. This is correct for the current site; re-derive if the template suffix changes.
4. **First product image matters.** Live image order changed for Ex, ognestojkie and FL. The catalog thumbnail/main image must use `content.images[0]`; Ex now leads with 1111, ognestojkie with 2222, FL with 1111.
5. **Thumbnail field shape.** `image.thumbnail` already starts with `thumbnails/`. The legacy templates built thumbnails from `image.src`; the frontend should follow the legacy assembly and not double-prefix.
6. **WebP behavior.** The mirrored tree has `.webp` siblings for most PNG/JPG images. Content paths remain the legacy `.png`/`.jpg` paths; the frontend can reproduce the old `|webp` behavior (substitute `.webp` when the sibling exists) without changing any content path.
7. **No deployment, no admin.** Nothing here was deployed or committed. No Django admin/auth/session/contact-request data is present in the migrated content.
