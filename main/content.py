"""Общие помощники для подготовки контента к выводу в шаблонах."""

from __future__ import annotations


def group_content_blocks(items):
    """Склеивает абзац-заголовок с идущим сразу за ним списком.

    В данных услуги/товара заголовок списка часто лежит отдельным абзацем
    («Основные этапы работы:»), а сам список — следующим элементом.
    В шаблоне каждый элемент оборачивается в карточку, поэтому заголовок
    и список оказывались в разных блоках. Здесь они объединяются в один.

    Правило простое и предсказуемое: абзац, который заканчивается двоеточием
    и стоит непосредственно перед списком, становится заголовком этого списка.
    """
    if not items:
        return []

    blocks: list[dict] = []
    for item in items:
        prev = blocks[-1] if blocks else None

        if (
            item.get("type") == "list"
            and prev is not None
            and prev.get("type") == "paragraph"
            and str(prev.get("value", "")).strip().endswith(":")
            and not (prev.get("value") or "").strip().endswith("::")
        ):
            merged = dict(item)
            merged["value"] = dict(item.get("value") or {})
            merged["value"]["title"] = str(prev["value"]).strip()
            blocks[-1] = merged
            continue

        blocks.append(item)

    return blocks
