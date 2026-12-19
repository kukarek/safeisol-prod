#!/usr/bin/env node
/**
 * Safeisol content + static mirror validation.
 *
 * Usage: node content/validate.mjs
 *
 * Validates:
 *  - content JSON parses, UTF-8/Cyrillic, exact schemas and counts;
 *  - live display order, slugs, category references;
 *  - legacy fixture preservation (data.json main.* only);
 *  - every referenced media/document/certificate asset resolves under
 *    frontend/public/static/main;
 *  - no auth/session/contact-request/admin data or PII leaks into content;
 *  - the static mirror is complete and byte-for-byte identical to
 *    main/static/main.
 */
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";

const CONTENT_DIR = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(CONTENT_DIR, "..");
const STATIC_ROOT = path.join(REPO_ROOT, "frontend", "public", "static", "main");
const LEGACY_STATIC_ROOT = path.join(REPO_ROOT, "main", "static", "main");
const DATA_JSON = path.join(REPO_ROOT, "data.json");

const EXPECTED_COUNTS = {
  categories: 2,
  products: 7,
  services: 4,
  projects: 37,
  certificates: 11,
};
const EXPECTED_CATEGORIES = [
  { slug: "termochehly", title: "Термочехлы" },
  { slug: "sistemy-asu-tp", title: "Системы АСУ ТП" },
];
const EXPECTED_PRODUCT_ORDER = [
  "tiermochiekhly-vzryvozashchishchionnyie-safeisol-ex",
  "termochehly-safeisol-dlya-zaporno-reguliruyushej-armatury",
  "termochehly-ognestojkie-safeisol",
  "termochehly-safeisol-dlya-parovyh-i-gazovyh-turbin",
  "korobki-soedinitelnye-vzryvozashishennye-safeisol-ex",
  "termochehly-safeisol-fl-dlya-evropallet-i-roll-kontejnerov",
  "avtomatizirovannye-sistemy-upravleniya-tehnologicheskimi-processami-i-zashity",
];
const EXPECTED_SERVICE_ORDER = [
  "sborka-i-montazh-oborudovaniya-po-proektu-zakazchika",
  "predproektnoe-obsledovanie-i-montazhnye-raboty",
  "proizvodstvo-termochehlov-pod-vashim-brendom",
  "kompleksnye-uslugi-svyazannye-s-proektirovaniem-i-vnedreniem-teploizolyacii",
];
const EXPECTED_SERVICE_NAMES = [
  "Сборка и монтаж оборудования по проекту заказчика.",
  "Предпроектное обследование и монтажные работы.",
  "Производство термочехлов под вашим брендом.",
  "Комплексные услуги связанные с проектированием и внедрением теплоизоляции.",
];
const EXPECTED_CERTIFICATE_ORDER = [
  "iso_ooo_bezopasnaya_teploizolyaciya.jpg",
  "iso_ooo_bezopasnaya_teploizolyaciya2.jpg",
  "otkaznoye_kachestvo.jpg",
  "sert_iso_audit_bt.jpg",
  "sertifikat_safeisol_fl_2020.jpg",
  "sertifikat_safeisol_ng.jpg",
  "sertifikat_termochekhly_vzryvozashchishchennyye_safeisol_ex_bezopasnaya_teploizolyatsiya.jpg",
  "sertifikat_termochekhly_vzryvozashchishchennyye_safeisol_ex_bezopasnaya_teploizolyatsiya_pril1.jpg",
  "sertifikat_termochekhly_vzryvozashchishchennyye_safeisol_ex_bezopasnaya_teploizolyatsiya_pril2.jpg",
  "sertifikat_termochekhly_vzryvozashchishchennyye_safeisol_ex_bezopasnaya_teploizolyatsiya_pril3.jpg",
  "sertifikat_termochekhly_vzryvozashchishchennyye_safeisol_ex_bezopasnaya_teploizolyatsiya_pril4.jpg",
];
const EXPECTED_STATIC_FILE_COUNT = 347;

const PRODUCT_CONTENT_KEYS = new Set(["images", "tables", "documents", "brief_desc", "description", "title"]);
const IMAGE_KEYS = new Set(["alt", "src", "type", "thumbnail"]);
const TABLE_KEYS = new Set(["header", "rows", "columns"]);
const DOCUMENT_KEYS = new Set(["src", "name", "size", "format"]);
const ALLOWED_PUBLIC_EMAILS = new Set(["service@safeisol.ru", "sale@safeisol.ru"]);
const FORBIDDEN_MARKERS = [
  "admin.logentry",
  "auth.user",
  "auth.permission",
  "sessions.session",
  "main.contactrequest",
  "contactrequest",
  "session_key",
  "session_data",
  "pbkdf2_",
  "password",
];

const errors = [];
const notes = [];
const stats = { checks: 0, assetRefs: 0, assetMissing: 0, staticCompared: 0, sensitiveValues: 0 };

function check(condition, message) {
  stats.checks++;
  if (!condition) errors.push(message);
}
function isObject(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}
function isNonEmptyString(value) {
  return typeof value === "string" && value.trim().length > 0;
}
function isStringArray(value) {
  return Array.isArray(value) && value.every((item) => typeof item === "string");
}
function isInt(value) {
  return typeof value === "number" && Number.isInteger(value);
}
function sameJson(a, b) {
  return JSON.stringify(a) === JSON.stringify(b);
}
function keysAreSubset(obj, allowed) {
  return Object.keys(obj).every((key) => allowed.has(key));
}
function keysExactly(obj, expected) {
  const keys = Object.keys(obj);
  return keys.length === expected.length && expected.every((key) => keys.includes(key));
}
function hasOwn(obj, key) {
  return Object.prototype.hasOwnProperty.call(obj, key);
}
function isSafeRelativePath(value) {
  return isNonEmptyString(value) && !value.startsWith("/") && !value.includes("\\") && !value.split("/").includes("..");
}
function staticFileExists(rel) {
  if (typeof rel !== "string" || rel.length === 0) return false;
  const full = path.resolve(STATIC_ROOT, rel);
  const rootWithSep = STATIC_ROOT.endsWith(path.sep) ? STATIC_ROOT : STATIC_ROOT + path.sep;
  if (!full.startsWith(rootWithSep)) return false;
  return fs.existsSync(full) && fs.statSync(full).isFile();
}
function checkAsset(rel, context) {
  stats.assetRefs++;
  if (!staticFileExists(rel)) {
    stats.assetMissing++;
    errors.push("missing asset: " + rel + " (" + context + ")");
  }
}

function readContentFiles() {
  const out = { raw: {}, data: {} };
  for (const name of Object.keys(EXPECTED_COUNTS)) {
    const file = path.join(CONTENT_DIR, name + ".json");
    check(fs.existsSync(file), name + ".json exists");
    if (!fs.existsSync(file)) continue;
    const raw = fs.readFileSync(file, "utf8");
    out.raw[name] = raw;
    check(raw.charCodeAt(0) !== 0xfeff, name + ".json has no UTF-8 BOM");
    check(!raw.includes("\ufffd"), name + ".json has no replacement characters");
    check(!/\\u04[0-9a-fA-F]{2}/.test(raw), name + ".json has no \\u04xx escaped Cyrillic");
    try {
      out.data[name] = JSON.parse(raw);
    } catch (error) {
      errors.push(name + ".json parses as JSON: " + error.message);
    }
  }
  return out;
}

function validateCategories(categories) {
  const categoryIds = new Set();
  if (!Array.isArray(categories)) {
    check(false, "categories.json is an array");
    return categoryIds;
  }
  check(categories.length === EXPECTED_COUNTS.categories, "categories count is " + categories.length + " (expected " + EXPECTED_COUNTS.categories + ")");
  const ids = new Set();
  const slugs = new Set();
  categories.forEach((item, index) => {
    const ctx = "categories[" + index + "]";
    check(isObject(item), ctx + " is an object");
    if (!isObject(item)) return;
    check(keysExactly(item, ["id", "title", "slug"]), ctx + " has exact keys id,title,slug");
    check(isInt(item.id), ctx + ".id is an integer");
    check(isNonEmptyString(item.title), ctx + ".title is a non-empty string");
    check(isNonEmptyString(item.slug) && /^[a-z0-9-]+$/.test(item.slug), ctx + ".slug is a URL slug");
    check(!ids.has(item.id), ctx + ".id is unique");
    check(!slugs.has(item.slug), ctx + ".slug is unique");
    ids.add(item.id);
    slugs.add(item.slug);
    categoryIds.add(item.id);
  });
  const order = categories.map((item) => item && item.slug);
  check(sameJson(order, EXPECTED_CATEGORIES.map((item) => item.slug)), "categories order matches live: " + JSON.stringify(order));
  categories.forEach((item, index) => {
    const expected = EXPECTED_CATEGORIES[index];
    if (expected && item) {
      check(item.title === expected.title, "categories[" + index + "].title matches live (" + expected.title + ")");
    }
  });
  return categoryIds;
}

function validateProductImages(images, ctx) {
  check(Array.isArray(images) && images.length > 0, ctx + ".content.images is a non-empty array");
  if (!Array.isArray(images)) return;
  const seen = new Set();
  images.forEach((image, index) => {
    const ictx = ctx + ".content.images[" + index + "]";
    check(isObject(image), ictx + " is an object");
    if (!isObject(image)) return;
    check(keysAreSubset(image, IMAGE_KEYS), ictx + " has only legacy keys " + Array.from(IMAGE_KEYS).join(","));
    check(isNonEmptyString(image.src), ictx + ".src is a non-empty string");
    check(image.type === "image", ictx + ".type is 'image'");
    check(isNonEmptyString(image.thumbnail), ictx + ".thumbnail is a non-empty string");
    check(image.alt === undefined || typeof image.alt === "string", ictx + ".alt is a string when present");
    if (!isNonEmptyString(image.src)) return;
    check(!seen.has(image.src), ictx + ".src is unique within the product");
    seen.add(image.src);
    check(isSafeRelativePath(image.src), ictx + ".src is a safe relative path");
    check(image.thumbnail === "thumbnails/" + image.src, ictx + ".thumbnail equals thumbnails/<src>");
    checkAsset("media/" + image.src, ictx + ".src");
    if (isNonEmptyString(image.thumbnail)) checkAsset("media/" + image.thumbnail, ictx + ".thumbnail");
    checkAsset("media/thumbnails/" + image.src, ictx + " generated thumbnail");
  });
}

function validateProductDescription(blocks, ctx) {
  check(Array.isArray(blocks) && blocks.length > 0, ctx + ".content.description is a non-empty array");
  if (!Array.isArray(blocks)) return;
  blocks.forEach((block, index) => {
    const bctx = ctx + ".content.description[" + index + "]";
    check(isObject(block), bctx + " is an object");
    if (!isObject(block)) return;
    check(["paragraph", "list", "img"].includes(block.type), bctx + ".type is paragraph|list|img");
    if (block.type === "paragraph") {
      check(keysExactly(block, ["type", "value"]), bctx + " paragraph keys");
      check(isNonEmptyString(block.value), bctx + ".value is a non-empty string");
    } else if (block.type === "list") {
      check(isObject(block.value), bctx + ".value is an object");
      if (isObject(block.value)) {
        check(hasOwn(block.value, "values") && isStringArray(block.value.values), bctx + ".value.values is a string array");
        check(block.value.title === undefined || typeof block.value.title === "string", bctx + ".value.title is a string when present");
        check(keysAreSubset(block.value, new Set(["title", "values"])), bctx + ".value has only title,values");
      }
    } else {
      check(keysAreSubset(block, new Set(["type", "value", "alt"])), bctx + " img keys");
      check(isNonEmptyString(block.value), bctx + ".value is a non-empty string");
      check(block.alt === undefined || typeof block.alt === "string", bctx + ".alt is a string when present");
      if (isNonEmptyString(block.value)) {
        check(isSafeRelativePath(block.value), bctx + ".value is a safe relative path");
        checkAsset("media/" + block.value, bctx + ".value");
      }
    }
  });
}

function validateProductTables(tables, ctx) {
  if (tables === undefined) return;
  check(Array.isArray(tables), ctx + ".content.tables is an array when present");
  if (!Array.isArray(tables)) return;
  tables.forEach((table, index) => {
    const tctx = ctx + ".content.tables[" + index + "]";
    check(isObject(table), tctx + " is an object");
    if (!isObject(table)) return;
    check(keysAreSubset(table, TABLE_KEYS), tctx + " has only header,rows,columns");
    check(typeof table.header === "string", tctx + ".header is a string");
    check(Array.isArray(table.rows) && table.rows.every((row) => isStringArray(row)), tctx + ".rows is a string[][]");
    check(table.columns === undefined || isStringArray(table.columns), tctx + ".columns is a string[] when present");
  });
}

function validateProductDocuments(documents, ctx) {
  if (documents === undefined) return;
  check(Array.isArray(documents), ctx + ".content.documents is an array when present");
  if (!Array.isArray(documents)) return;
  documents.forEach((doc, index) => {
    const dctx = ctx + ".content.documents[" + index + "]";
    check(isObject(doc), dctx + " is an object");
    if (!isObject(doc)) return;
    check(keysExactly(doc, ["src", "name", "size", "format"]), dctx + " has keys src,name,size,format");
    check(isNonEmptyString(doc.src), dctx + ".src is a non-empty string");
    check(isNonEmptyString(doc.name), dctx + ".name is a non-empty string");
    check(isNonEmptyString(doc.size), dctx + ".size is a non-empty string");
    check(isNonEmptyString(doc.format), dctx + ".format is a non-empty string");
    if (isNonEmptyString(doc.src)) {
      check(isSafeRelativePath(doc.src), dctx + ".src is a safe relative path");
      checkAsset("documents/" + doc.src, dctx + ".src");
    }
  });
}

function validateProducts(products, categoryIds) {
  if (!Array.isArray(products)) {
    check(false, "products.json is an array");
    return;
  }
  check(products.length === EXPECTED_COUNTS.products, "products count is " + products.length + " (expected " + EXPECTED_COUNTS.products + ")");
  const ids = new Set();
  const slugs = new Set();
  products.forEach((product, index) => {
    const ctx = "products[" + index + "]";
    check(isObject(product), ctx + " is an object");
    if (!isObject(product)) return;
    check(keysExactly(product, ["id", "title", "slug", "category", "keywords", "description", "content"]), ctx + " has exact top-level keys");
    check(isInt(product.id), ctx + ".id is an integer");
    check(isNonEmptyString(product.title), ctx + ".title is a non-empty string");
    check(isNonEmptyString(product.slug) && /^[a-z0-9-]+$/.test(product.slug), ctx + ".slug is a URL slug");
    check(isInt(product.category), ctx + ".category is an integer");
    check(categoryIds.has(product.category), ctx + ".category refers to an existing category id");
    check(isNonEmptyString(product.keywords), ctx + ".keywords is a non-empty string");
    check(isNonEmptyString(product.description), ctx + ".description is a non-empty string");
    check(!ids.has(product.id), ctx + ".id is unique");
    check(!slugs.has(product.slug), ctx + ".slug is unique");
    ids.add(product.id);
    slugs.add(product.slug);
    if (isObject(product.content)) {
      const contentCtx = ctx;
      check(keysAreSubset(product.content, PRODUCT_CONTENT_KEYS), contentCtx + ".content has only legacy keys");
      check(hasOwn(product.content, "images"), contentCtx + ".content.images key exists");
      check(hasOwn(product.content, "description"), contentCtx + ".content.description key exists");
      check(hasOwn(product.content, "brief_desc"), contentCtx + ".content.brief_desc key exists");
      check(typeof product.content.brief_desc === "string" && product.content.brief_desc.length > 0, contentCtx + ".content.brief_desc is a non-empty string");
      check(product.content.title === undefined || typeof product.content.title === "string", contentCtx + ".content.title is a string when present");
      validateProductImages(product.content.images, contentCtx);
      validateProductDescription(product.content.description, contentCtx);
      validateProductTables(product.content.tables, contentCtx);
      validateProductDocuments(product.content.documents, contentCtx);
    } else {
      check(false, ctx + ".content is an object");
    }
  });
  check(sameJson(products.map((item) => item && item.slug), EXPECTED_PRODUCT_ORDER), "products order matches live catalog");
}

function validateServiceContent(blocks, ctx) {
  check(Array.isArray(blocks) && blocks.length > 0, ctx + ".content is a non-empty array");
  if (!Array.isArray(blocks)) return;
  blocks.forEach((block, index) => {
    const bctx = ctx + ".content[" + index + "]";
    check(isObject(block), bctx + " is an object");
    if (!isObject(block)) return;
    check(["paragraph", "list"].includes(block.type), bctx + ".type is paragraph|list");
    if (block.type === "paragraph") {
      check(keysExactly(block, ["type", "value"]), bctx + " paragraph keys");
      check(isNonEmptyString(block.value), bctx + ".value is a non-empty string");
    } else if (block.type === "list") {
      check(keysExactly(block, ["type", "value"]), bctx + " list keys");
      check(isObject(block.value), bctx + ".value is an object");
      if (isObject(block.value)) {
        check(keysAreSubset(block.value, new Set(["title", "values"])), bctx + ".value has only title,values");
        check(hasOwn(block.value, "values") && isStringArray(block.value.values) && block.value.values.length > 0, bctx + ".value.values is a non-empty string array");
        check(block.value.title === undefined || typeof block.value.title === "string", bctx + ".value.title is a string when present");
      }
    }
  });
}

function validateServices(services) {
  if (!Array.isArray(services)) {
    check(false, "services.json is an array");
    return;
  }
  check(services.length === EXPECTED_COUNTS.services, "services count is " + services.length + " (expected " + EXPECTED_COUNTS.services + ")");
  const ids = new Set();
  const slugs = new Set();
  services.forEach((service, index) => {
    const ctx = "services[" + index + "]";
    check(isObject(service), ctx + " is an object");
    if (!isObject(service)) return;
    check(keysExactly(service, ["id", "name", "slug", "content"]), ctx + " has exact top-level keys");
    check(isInt(service.id), ctx + ".id is an integer");
    check(isNonEmptyString(service.name), ctx + ".name is a non-empty string");
    check(isNonEmptyString(service.slug) && /^[a-z0-9-]+$/.test(service.slug), ctx + ".slug is a URL slug");
    check(!ids.has(service.id), ctx + ".id is unique");
    check(!slugs.has(service.slug), ctx + ".slug is unique");
    ids.add(service.id);
    slugs.add(service.slug);
    validateServiceContent(service.content, ctx);
  });
  check(sameJson(services.map((item) => item && item.slug), EXPECTED_SERVICE_ORDER), "services order matches live list");
  check(sameJson(services.map((item) => item && item.name), EXPECTED_SERVICE_NAMES), "services names match live pages");
}

function validateProjects(projects) {
  if (!Array.isArray(projects)) {
    check(false, "projects.json is an array");
    return;
  }
  check(projects.length === EXPECTED_COUNTS.projects, "projects count is " + projects.length + " (expected " + EXPECTED_COUNTS.projects + ")");
  const ids = new Set();
  const paths = new Set();
  projects.forEach((project, index) => {
    const ctx = "projects[" + index + "]";
    check(isObject(project), ctx + " is an object");
    if (!isObject(project)) return;
    check(keysExactly(project, ["id", "name", "image_path"]), ctx + " has exact keys id,name,image_path");
    check(isInt(project.id), ctx + ".id is an integer");
    check(isNonEmptyString(project.name), ctx + ".name is a non-empty string");
    check(isNonEmptyString(project.image_path), ctx + ".image_path is a non-empty string");
    check(!ids.has(project.id), ctx + ".id is unique");
    check(!paths.has(project.image_path), ctx + ".image_path is unique");
    ids.add(project.id);
    paths.add(project.image_path);
    check(project.name === "Проект " + (index + 1), ctx + ".name uses live alt text 'Проект N'");
    check(project.image_path === (index + 1) + ".png", ctx + ".image_path is N.png in live order");
    if (isNonEmptyString(project.image_path)) {
      check(isSafeRelativePath(project.image_path), ctx + ".image_path is a safe relative path");
      checkAsset("media/complete projects/" + project.image_path, ctx + ".image_path");
      checkAsset("media/thumbnails/complete projects/" + project.image_path, ctx + " generated thumbnail");
    }
  });
}

function validateCertificates(certificates) {
  if (!Array.isArray(certificates)) {
    check(false, "certificates.json is an array");
    return;
  }
  check(certificates.length === EXPECTED_COUNTS.certificates, "certificates count is " + certificates.length + " (expected " + EXPECTED_COUNTS.certificates + ")");
  const ids = new Set();
  const titles = new Set();
  certificates.forEach((certificate, index) => {
    const ctx = "certificates[" + index + "]";
    check(isObject(certificate), ctx + " is an object");
    if (!isObject(certificate)) return;
    check(keysExactly(certificate, ["id", "title"]), ctx + " has exact keys id,title");
    check(isInt(certificate.id), ctx + ".id is an integer");
    check(isNonEmptyString(certificate.title), ctx + ".title is a non-empty string");
    check(!ids.has(certificate.id), ctx + ".id is unique");
    check(!titles.has(certificate.title), ctx + ".title is unique");
    ids.add(certificate.id);
    titles.add(certificate.title);
    if (isNonEmptyString(certificate.title)) {
      check(isSafeRelativePath(certificate.title), ctx + ".title is a safe relative path");
      checkAsset("media/certificates/" + certificate.title, ctx + ".title");
    }
  });
  check(sameJson(certificates.map((item) => item && item.title), EXPECTED_CERTIFICATE_ORDER), "certificates order matches live");
}

function scanFullStaticReferences(rawText) {
  const found = rawText.match(/\/static\/main\/[^"'\s<>]+/g) || [];
  for (const reference of found) {
    const clean = reference.split("?")[0].split("#")[0];
    let decoded = clean;
    try {
      decoded = decodeURIComponent(clean);
    } catch (error) {
      // keep raw reference for the failure message
    }
    const relative = decoded.replace(/^\/static\/main\//, "");
    checkAsset(relative, "full /static/main reference");
  }
}

function scanSensitive(rawAll) {
  for (const marker of FORBIDDEN_MARKERS) {
    check(!rawAll.toLowerCase().includes(marker.toLowerCase()), "content contains forbidden admin/auth/session marker: " + marker);
  }
  const emails = rawAll.match(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g) || [];
  for (const email of Array.from(new Set(emails))) {
    check(ALLOWED_PUBLIC_EMAILS.has(email), "content contains non-public email address: " + email);
  }
  const phones = rawAll.match(/\+7[\s\-()]*\d{3}[\s\-()]*\d{3}[\s\-]*\d{2}[\s\-]*\d{2}/g) || [];
  for (const phone of Array.from(new Set(phones))) {
    const digits = phone.replace(/\D/g, "");
    check(digits === "74994992127", "content contains a non-public phone number: " + phone);
  }
  if (!fs.existsSync(DATA_JSON)) {
    check(false, "data.json exists for fixture/PII checks");
    return null;
  }
  let records;
  try {
    records = JSON.parse(fs.readFileSync(DATA_JSON, "utf8"));
  } catch (error) {
    check(false, "data.json parses: " + error.message);
    return null;
  }
  const sensitiveFields = new Map([
    ["auth.user", ["password", "username", "email", "first_name", "last_name"]],
    ["sessions.session", ["session_key", "session_data"]],
    ["main.contactrequest", ["name", "phone", "email", "comment", "page_title", "error_message"]],
  ]);
  for (const record of records) {
    if (record.model === "sessions.session" && typeof record.pk === "string" && record.pk.length >= 4) {
      stats.sensitiveValues++;
      check(!rawAll.includes(record.pk), "content contains value from data.json sessions.session.pk");
    }
    const fields = sensitiveFields.get(record.model);
    if (!fields || !record.fields) continue;
    for (const field of fields) {
      const value = record.fields[field];
      if (typeof value === "string" && value.length >= 4) {
        stats.sensitiveValues++;
        check(!rawAll.includes(value), "content contains value from data.json " + record.model + "." + field);
      }
    }
  }
  return records;
}

function validateFixturePreservation(records, files) {
  if (!records) return;
  const fixture = {
    categories: records.filter((record) => record.model === "main.category"),
    products: records.filter((record) => record.model === "main.product"),
    services: records.filter((record) => record.model === "main.service"),
    projects: records.filter((record) => record.model === "main.completeproject"),
    certificates: records.filter((record) => record.model === "main.certificate"),
  };

  if (Array.isArray(files.categories)) {
    const bySlug = new Map(files.categories.map((item) => [item.slug, item]));
    check(fixture.categories.length === files.categories.length, "category count matches fixture");
    for (const record of fixture.categories) {
      const item = bySlug.get(record.fields.slug);
      check(!!item, "fixture category present: " + record.fields.slug);
      if (item) {
        check(item.id === record.pk, "category " + record.fields.slug + " id mirrors fixture");
        check(item.title === record.fields.title, "category " + record.fields.slug + " title preserved");
      }
    }
  }

  if (Array.isArray(files.products)) {
    const bySlug = new Map(files.products.map((item) => [item.slug, item]));
    check(fixture.products.length === files.products.length, "product count matches fixture");
    for (const record of fixture.products) {
      const fields = record.fields;
      const item = bySlug.get(fields.slug);
      const ctx = "product " + fields.slug;
      check(!!item, ctx + " present");
      if (!item) continue;
      check(item.id === record.pk, ctx + " id mirrors fixture");
      check(item.title === fields.title, ctx + " title preserved");
      check(item.category === fields.category, ctx + " category preserved");
      check(sameJson(Object.keys(item.content).sort(), Object.keys(fields.content).sort()), ctx + " preserves all legacy content keys");
      const finalBySrc = new Map((item.content.images || []).map((image) => [image.src, image]));
      check(fields.content.images.length === (item.content.images || []).length, ctx + " image count preserved");
      for (const fixtureImage of fields.content.images) {
        const finalImage = finalBySrc.get(fixtureImage.src);
        check(!!finalImage, ctx + " image preserved: " + fixtureImage.src);
        if (!finalImage) continue;
        for (const key of Object.keys(fixtureImage)) {
          if (key === "alt") continue;
          check(sameJson(finalImage[key], fixtureImage[key]), ctx + " image " + fixtureImage.src + " legacy key preserved: " + key);
        }
        check(isNonEmptyString(finalImage.alt), ctx + " image " + fixtureImage.src + " has live alt text");
      }
      check(sameJson(item.content.tables, fields.content.tables), ctx + " tables preserved");
      check(sameJson(item.content.documents, fields.content.documents), ctx + " documents preserved");
      check(item.content.brief_desc === fields.content.brief_desc, ctx + " brief_desc preserved");
      if (hasOwn(fields.content, "title")) {
        check(item.content.title === fields.content.title, ctx + " legacy content.title preserved");
      }
    }
  }

  if (Array.isArray(files.services)) {
    const bySlug = new Map(files.services.map((item) => [item.slug, item]));
    check(fixture.services.length === files.services.length, "service count matches fixture");
    for (const record of fixture.services) {
      const fields = record.fields;
      const item = bySlug.get(fields.slug);
      const ctx = "service " + fields.slug;
      check(!!item, ctx + " present");
      if (!item) continue;
      check(item.id === record.pk, ctx + " id mirrors fixture");
      check(item.slug === fields.slug, ctx + " slug preserved");
      check(Array.isArray(item.content) && item.content.length === fields.content.length, ctx + " block count preserved");
      if (!Array.isArray(item.content) || item.content.length !== fields.content.length) continue;
      item.content.forEach((block, index) => {
        const fixtureBlock = fields.content[index];
        check(block.type === fixtureBlock.type, ctx + " block " + index + " type preserved");
        if (block.type === "list" && fixtureBlock.type === "list") {
          check(sameJson(block.value.values.length, fixtureBlock.value.values.length), ctx + " block " + index + " list value count preserved");
          check(hasOwn(block.value, "title") === hasOwn(fixtureBlock.value, "title"), ctx + " block " + index + " list title key presence preserved");
        }
      });
    }
  }

  if (Array.isArray(files.projects)) {
    const fixturePairs = fixture.projects.map((record) => record.pk + "|" + record.fields.image_path).sort();
    const finalPairs = files.projects.map((item) => item.id + "|" + item.image_path).sort();
    check(sameJson(fixturePairs, finalPairs), "project ids/image_paths mirror fixture");
  }

  if (Array.isArray(files.certificates)) {
    const fixturePairs = fixture.certificates.map((record) => ({ id: record.pk, title: record.fields.title }));
    check(sameJson(files.certificates, fixturePairs), "certificates ids/titles/order mirror fixture");
  }
}

function walkFiles(root) {
  const result = [];
  function walk(dir) {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) {
        walk(full);
      } else if (entry.isFile()) {
        result.push(path.relative(root, full).split(path.sep).join("/"));
      }
    }
  }
  walk(root);
  return result.sort();
}
function sha256(fullPath) {
  return crypto.createHash("sha256").update(fs.readFileSync(fullPath)).digest("hex");
}

function validateStaticMirror() {
  check(fs.existsSync(STATIC_ROOT), "frontend/public/static/main exists");
  if (!fs.existsSync(STATIC_ROOT)) return;
  const destFiles = walkFiles(STATIC_ROOT);
  check(destFiles.length === EXPECTED_STATIC_FILE_COUNT, "static mirror file count is " + destFiles.length + " (expected " + EXPECTED_STATIC_FILE_COUNT + ")");
  if (!fs.existsSync(LEGACY_STATIC_ROOT)) {
    check(false, "legacy static tree exists at main/static/main for copy verification");
    return;
  }
  const sourceFiles = walkFiles(LEGACY_STATIC_ROOT);
  check(sourceFiles.length === EXPECTED_STATIC_FILE_COUNT, "legacy static file count is " + sourceFiles.length + " (expected " + EXPECTED_STATIC_FILE_COUNT + ")");
  const destSet = new Set(destFiles);
  const sourceSet = new Set(sourceFiles);
  for (const relative of sourceFiles) {
    check(destSet.has(relative), "static mirror contains: " + relative);
    if (!destSet.has(relative)) continue;
    stats.staticCompared++;
    check(sha256(path.join(LEGACY_STATIC_ROOT, relative)) === sha256(path.join(STATIC_ROOT, relative)), "static mirror file is byte-identical: " + relative);
  }
  const extra = destFiles.filter((relative) => !sourceSet.has(relative));
  if (extra.length > 0) notes.push("static mirror has " + extra.length + " extra file(s) not in main/static/main");
  const topLevel = {};
  for (const relative of destFiles) {
    const top = relative.split("/")[0];
    topLevel[top] = (topLevel[top] || 0) + 1;
  }
  notes.push("static mirror files: " + destFiles.length + " | " + JSON.stringify(topLevel));
  notes.push("static SHA-256 comparisons: " + stats.staticCompared + "/" + sourceFiles.length);
}

function main() {
  const content = readContentFiles();
  const rawAll = Object.values(content.raw).join("\n");
  const categoryIds = validateCategories(content.data.categories);
  validateProducts(content.data.products, categoryIds);
  validateServices(content.data.services);
  validateProjects(content.data.projects);
  validateCertificates(content.data.certificates);
  scanSensitive(rawAll);
  scanFullStaticReferences(rawAll);
  const records = fs.existsSync(DATA_JSON) ? (() => {
    try {
      return JSON.parse(fs.readFileSync(DATA_JSON, "utf8"));
    } catch (error) {
      return null;
    }
  })() : null;
  validateFixturePreservation(records, content.data);
  validateStaticMirror();

  console.log("Safeisol content validation");
  console.log("content files: " + Object.keys(content.data).map((name) => name + "=" + (Array.isArray(content.data[name]) ? content.data[name].length : "?")).join(", "));
  console.log("asset references checked: " + stats.assetRefs + " (missing " + stats.assetMissing + ")");
  console.log("sensitive source values checked: " + stats.sensitiveValues);
  for (const note of notes) console.log("note: " + note);
  if (errors.length > 0) {
    console.error("RESULT: FAIL (" + errors.length + " errors, " + stats.checks + " checks)");
    for (const error of errors) console.error("  - " + error);
    process.exitCode = 1;
  } else {
    console.log("RESULT: PASS (" + stats.checks + " checks, 0 errors)");
  }
}

main();
