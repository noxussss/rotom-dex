"""
Attacken-Dex Katalog & Pokémon-Learnset-Lader (pro Edition, getrennt nach
Level-Aufstieg, TM/TP, Ei-Attacken und Attacken-Lehrer) mit lokalem Cache.
"""

from __future__ import annotations

import json
import ssl
import urllib.request
from typing import Any

import certifi

from dex.storage import DATA_DIR

MOVES_CATALOG_PATH = DATA_DIR / "moves_catalog.json"
LEARNSETS_CACHE_PATH = DATA_DIR / "learnsets_cache.json"
SSL_CTX = ssl.create_default_context(cafile=certifi.where())

# Geordnet von den neuesten Switch-/HOME-Editionen bis zu Gen 1
VERSION_GROUP_ORDER_DE: list[tuple[str, str]] = [
    ("legends-za", "Pokémon-Legenden: Z-A"),
    ("scarlet-violet", "Karmesin / Purpur"),
    ("the-indigo-disk", "Ka/Pu: Indigoblaue Scheibe"),
    ("the-teal-mask", "Ka/Pu: Türkisgrüne Maske"),
    ("legends-arceus", "Pokémon-Legenden: Arceus"),
    ("brilliant-diamond-and-shining-pearl", "Strahlender Diamant / Leuchtende Perle"),
    ("sword-shield", "Schwert / Schild"),
    ("lets-go-pikachu-lets-go-eevee", "Let's Go, Pikachu! / Evoli!"),
    ("ultra-sun-ultra-moon", "Ultrasonne / Ultramond"),
    ("sun-moon", "Sonne / Mond"),
    ("omega-ruby-alpha-sapphire", "Omega Rubin / Alpha Saphir"),
    ("x-y", "X / Y"),
    ("black-2-white-2", "Schwarz 2 / Weiß 2"),
    ("black-white", "Schwarz / Weiß"),
    ("heartgold-soulsilver", "HeartGold / SoulSilver"),
    ("platinum", "Platin"),
    ("diamond-pearl", "Diamant / Perl"),
    ("firered-leafgreen", "Feuerrot / Blattgrün"),
    ("emerald", "Smaragd"),
    ("ruby-sapphire", "Rubin / Saphir"),
    ("crystal", "Kristall"),
    ("gold-silver", "Gold / Silber"),
    ("yellow", "Gelb"),
    ("red-blue", "Rot / Blau"),
]

VERSION_GROUP_LABELS_DE: dict[str, str] = dict(VERSION_GROUP_ORDER_DE)
VERSION_GROUP_RANK: dict[str, int] = {k: i for i, (k, _) in enumerate(VERSION_GROUP_ORDER_DE)}

_MOVES_CACHE: list[dict[str, Any]] | None = None
_MOVES_BY_IDENT: dict[str, dict[str, Any]] | None = None


def load_moves_catalog() -> list[dict[str, Any]]:
    global _MOVES_CACHE, _MOVES_BY_IDENT
    if _MOVES_CACHE is None:
        if MOVES_CATALOG_PATH.exists():
            try:
                raw = json.loads(MOVES_CATALOG_PATH.read_text(encoding="utf-8"))
                _MOVES_CACHE = raw if isinstance(raw, list) else []
            except (OSError, json.JSONDecodeError):
                _MOVES_CACHE = []
        else:
            _MOVES_CACHE = []
        _MOVES_BY_IDENT = {m["identifier"]: m for m in _MOVES_CACHE if "identifier" in m}
    return _MOVES_CACHE


def get_moves_by_identifier() -> dict[str, dict[str, Any]]:
    if _MOVES_BY_IDENT is None:
        load_moves_catalog()
    return _MOVES_BY_IDENT or {}


def _load_learnsets_cache() -> dict[str, Any]:
    if not LEARNSETS_CACHE_PATH.exists():
        return {}
    try:
        raw = json.loads(LEARNSETS_CACHE_PATH.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _save_learnsets_cache(cache: dict[str, Any]) -> None:
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        LEARNSETS_CACHE_PATH.write_text(
            json.dumps(cache, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
    except OSError:
        pass


def fetch_pokemon_learnset(pokeapi_id: int) -> dict[str, dict[str, list[dict[str, Any]]]]:
    """
    Lädt alle lernbaren Attacken eines Pokémon pro Edition (Version-Group) von PokéAPI
    und speichert sie dauerhaft in `data/learnsets_cache.json`.
    Rückgabe: {version_group_slug: {"level_up": [...], "machine": [...], "egg": [...], "tutor": [...]}}
    """
    pid_key = str(int(pokeapi_id))
    cache = _load_learnsets_cache()
    if pid_key in cache:
        return cache[pid_key]

    url = f"https://pokeapi.co/api/v2/pokemon/{int(pokeapi_id)}"
    req = urllib.request.Request(url, headers={"User-Agent": "RotomDexApp/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=8, context=SSL_CTX) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return {}

    by_vg: dict[str, dict[str, list[dict[str, Any]]]] = {}
    seen: set[tuple[str, str, str, int]] = set()

    for m_entry in raw.get("moves", []):
        m_ident = (m_entry.get("move") or {}).get("name", "")
        if not m_ident:
            continue
        for vgd in m_entry.get("version_group_details", []):
            vg = (vgd.get("version_group") or {}).get("name", "")
            method = (vgd.get("move_learn_method") or {}).get("name", "")
            lvl = int(vgd.get("level_learned_at") or 0)
            if not vg:
                continue

            if method == "level-up":
                bucket = "level_up"
            elif method == "machine":
                bucket = "machine"
            elif method == "egg":
                bucket = "egg"
            else:
                bucket = "tutor"

            sig = (vg, bucket, m_ident, lvl if bucket == "level_up" else 0)
            if sig in seen:
                continue
            seen.add(sig)

            vg_map = by_vg.setdefault(vg, {"level_up": [], "machine": [], "egg": [], "tutor": []})
            vg_map[bucket].append({"move": m_ident, "level": lvl})

    # Sort level_up by level asc, others alphabetically by move identifier
    for vg_map in by_vg.values():
        vg_map["level_up"].sort(key=lambda x: (x["level"], x["move"]))
        for b in ("machine", "egg", "tutor"):
            vg_map[b].sort(key=lambda x: x["move"])

    # Order version groups newest first
    ordered = {
        vg: by_vg[vg]
        for vg in sorted(by_vg.keys(), key=lambda g: VERSION_GROUP_RANK.get(g, 999))
    }

    if ordered:
        cache[pid_key] = ordered
        _save_learnsets_cache(cache)
    return ordered
