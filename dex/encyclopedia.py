"""
Loader & Helfer für den Fähigkeiten-Dex (`data/abilities_catalog.json`)
und den Item-Dex (`data/items_catalog.json`).
"""

from __future__ import annotations

import json
from typing import Any

from dex.storage import DATA_DIR

ABILITIES_PATH = DATA_DIR / "abilities_catalog.json"
ITEMS_PATH = DATA_DIR / "items_catalog.json"

_ABILITIES_CACHE: list[dict[str, Any]] | None = None
_ITEMS_CACHE: list[dict[str, Any]] | None = None

ITEM_GROUPS_ORDER: list[str] = [
    "Alle",
    "Pokébälle",
    "Kampf- & Trageitems",
    "Entwicklung & Steine",
    "Medizin",
    "Beeren",
    "Basis-Items",
    "Schätze & Sonstiges",
    "TMs / TPs",
    "Sonstiges",
]

ITEM_GROUP_ACCENTS: dict[str, str] = {
    "Pokébälle": "#ef4444",
    "Kampf- & Trageitems": "#f97316",
    "Entwicklung & Steine": "#a855f7",
    "Medizin": "#22c55e",
    "Beeren": "#ec4899",
    "Basis-Items": "#38bdf8",
    "Schätze & Sonstiges": "#eab308",
    "TMs / TPs": "#6366f1",
    "Sonstiges": "#94a3b8",
}


def load_abilities_catalog() -> list[dict[str, Any]]:
    global _ABILITIES_CACHE
    if _ABILITIES_CACHE is None:
        if ABILITIES_PATH.exists():
            try:
                _ABILITIES_CACHE = json.loads(ABILITIES_PATH.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                _ABILITIES_CACHE = []
        else:
            _ABILITIES_CACHE = []
    return _ABILITIES_CACHE


def load_items_catalog() -> list[dict[str, Any]]:
    global _ITEMS_CACHE
    if _ITEMS_CACHE is None:
        if ITEMS_PATH.exists():
            try:
                _ITEMS_CACHE = json.loads(ITEMS_PATH.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                _ITEMS_CACHE = []
        else:
            _ITEMS_CACHE = []
    return _ITEMS_CACHE
