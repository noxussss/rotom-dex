"""
Persistenz, Katalog-Lader, Spiel-/Methoden-Katalog und CSV-Import/-Export
für die Shiny Living Dex App.
"""

from __future__ import annotations

import csv
import io
import json
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

APP_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = APP_DIR / "data"
CATALOG_PATH = DATA_DIR / "pokedex_catalog.json"
PROGRESS_PATH = DATA_DIR / "progress.json"
DEFAULT_SOURCE_CSV = APP_DIR.parent / "Shiny Living Dex.csv"

REGIONS_ORDER = [
    "Kanto",
    "Johto",
    "Hoenn",
    "Sinnoh",
    "Einall",
    "Kalos",
    "Alola",
    "Galar",
    "Hisui",
    "Paldea",
]

REGION_LABELS_EN = {
    "Kanto": "Kanto",
    "Johto": "Johto",
    "Hoenn": "Hoenn",
    "Sinnoh": "Sinnoh",
    "Einall": "Unova",
    "Kalos": "Kalos",
    "Alola": "Alola",
    "Galar": "Galar",
    "Hisui": "Hisui",
    "Paldea": "Paldea",
}

ALL_TYPES_DE = [
    "Normal", "Feuer", "Wasser", "Pflanze", "Elektro", "Eis",
    "Kampf", "Gift", "Boden", "Flug", "Psycho", "Käfer",
    "Gestein", "Geist", "Drache", "Unlicht", "Stahl", "Fee",
]

TYPE_DE_TO_EN = {
    "Normal": "Normal",
    "Feuer": "Fire",
    "Wasser": "Water",
    "Pflanze": "Grass",
    "Elektro": "Electric",
    "Eis": "Ice",
    "Kampf": "Fighting",
    "Gift": "Poison",
    "Boden": "Ground",
    "Flug": "Flying",
    "Psycho": "Psychic",
    "Käfer": "Bug",
    "Gestein": "Rock",
    "Geist": "Ghost",
    "Drache": "Dragon",
    "Unlicht": "Dark",
    "Stahl": "Steel",
    "Fee": "Fairy",
}

TYPE_COLORS = {
    "Normal": "#A8A77A",
    "Feuer": "#EF4444",
    "Wasser": "#3B82F6",
    "Pflanze": "#22C55E",
    "Elektro": "#FACC15",
    "Eis": "#67E8F9",
    "Kampf": "#EA580C",
    "Gift": "#A855F7",
    "Boden": "#D97706",
    "Flug": "#818CF8",
    "Psycho": "#EC4899",
    "Käfer": "#84CC16",
    "Gestein": "#B6A136",
    "Geist": "#7C3AED",
    "Drache": "#6366F1",
    "Unlicht": "#8B7361",
    "Stahl": "#94A3B8",
    "Fee": "#F472B6",
}

DEFAULT_GAMES = [
    "Karmesin / Purpur",
    "Pokémon-Legenden: Z-A",
    "Pokémon-Legenden: Arceus",
    "Strahlender Diamant / Leuchtende Perle",
    "Schwert / Schild",
    "Let's Go, Pikachu! / Evoli!",
    "Pokémon GO",
    "Pokémon HOME / Event",
    "Ultrasonne / Ultramond",
    "Sonne / Mond",
    "Omega Rubin / Alpha Saphir",
    "X / Y",
    "Schwarz 2 / Weiß 2",
    "Schwarz / Weiß",
    "HeartGold / SoulSilver",
    "Diamant / Perl / Platin",
    "Rubin / Saphir / Smaragd",
    "Feuerrot / Blattgrün",
    "Gold / Silber / Kristall",
    "Rot / Blau / Gelb",
]

GAME_ALIAS_MAP = {
    "karmesin": "Karmesin / Purpur",
    "purpur": "Karmesin / Purpur",
    "karmesin & purpur": "Karmesin / Purpur",
    "scarlet": "Karmesin / Purpur",
    "violet": "Karmesin / Purpur",
    "scarlet / violet": "Karmesin / Purpur",
    "schwert": "Schwert / Schild",
    "schild": "Schwert / Schild",
    "schwert & schild": "Schwert / Schild",
    "sword": "Schwert / Schild",
    "shield": "Schwert / Schild",
    "sword / shield": "Schwert / Schild",
    "strahlender diamant": "Strahlender Diamant / Leuchtende Perle",
    "leuchtende perle": "Strahlender Diamant / Leuchtende Perle",
    "bdsp": "Strahlender Diamant / Leuchtende Perle",
    "let's go, pikachu!": "Let's Go, Pikachu! / Evoli!",
    "let's go, evoli!": "Let's Go, Pikachu! / Evoli!",
    "lets go pikachu": "Let's Go, Pikachu! / Evoli!",
    "lets go evoli": "Let's Go, Pikachu! / Evoli!",
    "ultrasonne": "Ultrasonne / Ultramond",
    "ultramond": "Ultrasonne / Ultramond",
    "usum": "Ultrasonne / Ultramond",
    "sonne": "Sonne / Mond",
    "mond": "Sonne / Mond",
    "omega rubin": "Omega Rubin / Alpha Saphir",
    "alpha saphir": "Omega Rubin / Alpha Saphir",
    "oras": "Omega Rubin / Alpha Saphir",
    "x": "X / Y",
    "y": "X / Y",
    "xy": "X / Y",
    "schwarz 2": "Schwarz 2 / Weiß 2",
    "weiß 2": "Schwarz 2 / Weiß 2",
    "weiss 2": "Schwarz 2 / Weiß 2",
    "schwarz": "Schwarz / Weiß",
    "weiß": "Schwarz / Weiß",
    "weiss": "Schwarz / Weiß",
    "heartgold": "HeartGold / SoulSilver",
    "soulsilver": "HeartGold / SoulSilver",
    "hgss": "HeartGold / SoulSilver",
    "diamant": "Diamant / Perl / Platin",
    "perl": "Diamant / Perl / Platin",
    "platin": "Diamant / Perl / Platin",
    "rubin": "Rubin / Saphir / Smaragd",
    "saphir": "Rubin / Saphir / Smaragd",
    "smaragd": "Rubin / Saphir / Smaragd",
    "feuerrot": "Feuerrot / Blattgrün",
    "blattgrün": "Feuerrot / Blattgrün",
    "gold": "Gold / Silber / Kristall",
    "silber": "Gold / Silber / Kristall",
    "kristall": "Gold / Silber / Kristall",
    "rot": "Rot / Blau / Gelb",
    "blau": "Rot / Blau / Gelb",
    "gelb": "Rot / Blau / Gelb",
    "arceus": "Pokémon-Legenden: Arceus",
    "pla": "Pokémon-Legenden: Arceus",
    "legenden arceus": "Pokémon-Legenden: Arceus",
    "legenden z-a": "Pokémon-Legenden: Z-A",
    "go": "Pokémon GO",
    "pogo": "Pokémon GO",
}


def normalize_game_name(game: str) -> str:
    clean = (game or "").strip()
    if not clean:
        return ""
    return GAME_ALIAS_MAP.get(clean.lower(), clean)

DEFAULT_METHODS = [
    "Outbreak + Sandwich",
    "Sandwich",
    "Mass Outbreak",
    "Massive Mass Outbreak",
    "Masuda",
    "Random Encounter",
    "Full Odds",
    "Soft Reset",
    "Dynamax Adventure",
    "Tera-Raid / Raid",
    "SOS-Chaining",
    "PokéRadar",
    "DexNav",
    "Chain Fishing",
    "Horde Encounter",
    "Friend Safari",
    "Ultra Wormhole",
    "Catch Combo",
    "Community Day (GO)",
    "GO Wild / Research / Raid",
    "Event / Mystery Gift",
    "Entwicklung",
    "Tausch / Trade",
]


def _normalize_text(value: str) -> str:
    txt = unicodedata.normalize("NFKD", (value or "").strip().lower())
    return "".join(ch for ch in txt if not unicodedata.combining(ch))


def load_catalog() -> list[dict[str, Any]]:
    if not CATALOG_PATH.exists():
        return []
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _default_progress_payload() -> dict[str, Any]:
    return {
        "entries": {},
        "entry_ts": {},
        "custom_games": [],
        "custom_methods": [],
        "last_updated": _utc_now_iso(),
    }


def load_progress() -> dict[str, Any]:
    if not PROGRESS_PATH.exists():
        return _default_progress_payload()
    try:
        data = json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return _default_progress_payload()
        data.setdefault("entries", {})
        data.setdefault("entry_ts", {})
        data.setdefault("custom_games", [])
        data.setdefault("custom_methods", [])

        # Normalize legacy single-edition names into paired edition titles
        migrated = False
        for rec in data["entries"].values():
            old_g = (rec.get("game") or "").strip()
            if old_g:
                new_g = normalize_game_name(old_g)
                if new_g != old_g:
                    rec["game"] = new_g
                    migrated = True
        norm_custom_games = []
        for g in data["custom_games"]:
            ng = normalize_game_name(g)
            if ng and ng not in DEFAULT_GAMES and ng not in norm_custom_games:
                norm_custom_games.append(ng)
        if norm_custom_games != data["custom_games"]:
            data["custom_games"] = norm_custom_games
            migrated = True
        if migrated:
            save_progress(data, sync_remote=False)

        return data
    except (OSError, json.JSONDecodeError):
        return _default_progress_payload()


def save_progress(progress: dict[str, Any], *, sync_remote: bool = True) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if sync_remote or not progress.get("last_updated"):
        progress["last_updated"] = _utc_now_iso()
    progress.setdefault("entry_ts", {})
    tmp = PROGRESS_PATH.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(progress, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    tmp.replace(PROGRESS_PATH)
    if sync_remote:
        from dex.cloud_sync import push_current_bundle_async

        push_current_bundle_async()


def get_all_games(progress: dict[str, Any]) -> list[str]:
    seen = set(DEFAULT_GAMES)
    result = list(DEFAULT_GAMES)
    for g in progress.get("custom_games", []):
        if g and g not in seen:
            result.append(g)
            seen.add(g)
    for rec in progress.get("entries", {}).values():
        g = (rec.get("game") or "").strip()
        if g and g not in seen:
            result.append(g)
            seen.add(g)
    return result


def get_all_methods(progress: dict[str, Any]) -> list[str]:
    seen = set(DEFAULT_METHODS)
    result = list(DEFAULT_METHODS)
    for m in progress.get("custom_methods", []):
        if m and m not in seen:
            result.append(m)
            seen.add(m)
    for rec in progress.get("entries", {}).values():
        m = (rec.get("method") or "").strip()
        if m and m not in seen:
            result.append(m)
            seen.add(m)
    return result


def update_entry(
    progress: dict[str, Any],
    entry_id: str,
    *,
    caught: bool,
    game: str = "",
    method: str = "",
    caught_date: str = "",
    encounters: int | None = None,
    notes: str = "",
    origin: str | None = None,
) -> dict[str, Any]:
    entries = progress.setdefault("entries", {})
    entry_ts = progress.setdefault("entry_ts", {})
    existing = entries.get(entry_id, {})
    game_clean = normalize_game_name(game)
    method_clean = (method or "").strip()
    notes_clean = (notes or "").strip()
    date_clean = (caught_date or "").strip()
    origin_clean = (existing.get("origin", "") if origin is None else (origin or "").strip())
    if origin_clean not in ("caught", "evolved"):
        origin_clean = ""

    if not caught and not game_clean and not method_clean and not notes_clean and not encounters:
        entries.pop(entry_id, None)
    else:
        entries[entry_id] = {
            "caught": bool(caught),
            "game": game_clean,
            "method": method_clean,
            "caught_date": date_clean,
            "encounters": int(encounters) if encounters is not None and encounters > 0 else None,
            "notes": notes_clean,
            "origin": origin_clean,
        }
        if game_clean and game_clean not in DEFAULT_GAMES and game_clean not in progress["custom_games"]:
            progress["custom_games"].append(game_clean)
        if method_clean and method_clean not in DEFAULT_METHODS and method_clean not in progress["custom_methods"]:
            progress["custom_methods"].append(method_clean)

    entry_ts[entry_id] = _utc_now_iso()
    save_progress(progress)
    return progress


def _is_truthy_caught(raw: str) -> bool:
    val = (raw or "").strip().lower()
    return val in {"x", "ja", "yes", "true", "1", "gefangen", "caught", "✓", "✔"}


def import_csv_text(
    csv_text: str,
    catalog: list[dict[str, Any]],
    progress: dict[str, Any],
    *,
    merge: bool = True,
) -> dict[str, Any]:
    """
    Importiert Shiny-Daten aus dem ursprünglichen CSV-Format (,Pokemon,Gefangen,Methode,Edition)
    oder aus einem generischen CSV-Export.
    """
    # Detect delimiter (, or ;)
    sample = csv_text[:2048]
    delimiter = ";" if sample.count(";") > sample.count(",") else ","
    reader = csv.reader(io.StringIO(csv_text), delimiter=delimiter)
    rows = list(reader)
    if not rows:
        return {"imported": 0, "caught": 0, "skipped": 0, "unmatched": []}

    # Build lookup maps from catalog
    by_id: dict[str, dict[str, Any]] = {c["id"]: c for c in catalog}
    base_by_dex: dict[int, dict[str, Any]] = {
        c["dex_num"]: c for c in catalog if c["form_category"] == "Basis"
    }
    by_name: dict[str, dict[str, Any]] = {}
    for c in catalog:
        if c["form_category"] == "Basis":
            by_name[_normalize_text(c["name_de"])] = c
            by_name[_normalize_text(c["name_en"])] = c
        else:
            full_de = f"{c['name_de']} ({c['form_name_de']})"
            full_en = f"{c['name_en']} ({c['form_name_en']})"
            by_name[_normalize_text(full_de)] = c
            by_name[_normalize_text(full_en)] = c

    header = [h.strip().lower() for h in rows[0]]
    # Column index detection
    idx_id = None
    idx_dex = 0
    idx_name = 1
    idx_caught = 2
    idx_method = 3
    idx_game = 4
    idx_date = None
    idx_encounters = None
    idx_notes = None

    for i, col in enumerate(header):
        if col in {"id", "entry_id"}:
            idx_id = i
        elif col in {"", "#", "nr", "dex", "dex_num", "nummer"}:
            idx_dex = i
        elif col in {"pokemon", "pokémon", "name", "name_de", "name_en"}:
            idx_name = i
        elif col in {"gefangen", "caught", "shiny", "status"}:
            idx_caught = i
        elif col in {"methode", "method", "hunt_method"}:
            idx_method = i
        elif col in {"edition", "spiel", "game"}:
            idx_game = i
        elif col in {"datum", "date", "caught_date"}:
            idx_date = i
        elif col in {"encounters", "versuche", "resets"}:
            idx_encounters = i
        elif col in {"notizen", "notes", "kommentar"}:
            idx_notes = i

    if not merge:
        progress["entries"] = {}

    entries = progress.setdefault("entries", {})
    entry_ts = progress.setdefault("entry_ts", {})
    import_now = _utc_now_iso()
    imported = 0
    caught_count = 0
    skipped = 0
    unmatched: list[str] = []

    def _cell(row: list[str], idx: int | None) -> str:
        if idx is None or idx >= len(row):
            return ""
        return row[idx].strip()

    for row in rows[1:]:
        if not row or not any(c.strip() for c in row):
            continue

        raw_id = _cell(row, idx_id)
        raw_dex = _cell(row, idx_dex)
        raw_name = _cell(row, idx_name)

        # Skip region section header rows like ",Kanto:,,,"
        if not raw_id and not raw_dex.isdigit() and raw_name.rstrip(":") in set(REGIONS_ORDER) | set(REGION_LABELS_EN.values()):
            continue

        target = None
        if raw_id and raw_id in by_id:
            target = by_id[raw_id]
        elif raw_dex.isdigit() and int(raw_dex) in base_by_dex:
            target = base_by_dex[int(raw_dex)]
        elif raw_name:
            target = by_name.get(_normalize_text(raw_name))

        if target is None:
            if raw_dex or raw_name:
                skipped += 1
                if len(unmatched) < 20:
                    unmatched.append(f"{raw_dex} {raw_name}".strip())
            continue

        caught = _is_truthy_caught(_cell(row, idx_caught))
        method = _cell(row, idx_method)
        game = normalize_game_name(_cell(row, idx_game))
        caught_date = _cell(row, idx_date)
        raw_enc = _cell(row, idx_encounters)
        encounters = int(raw_enc) if raw_enc.isdigit() else None
        notes = _cell(row, idx_notes)

        eid = target["id"]
        imported += 1

        if caught or method or game or notes or encounters:
            if caught:
                caught_count += 1
            existing = entries.get(eid, {}) if merge else {}
            entries[eid] = {
                "caught": caught or bool(existing.get("caught")),
                "game": game or existing.get("game", ""),
                "method": method or existing.get("method", ""),
                "caught_date": caught_date or existing.get("caught_date", ""),
                "encounters": encounters if encounters is not None else existing.get("encounters"),
                "notes": notes or existing.get("notes", ""),
            }
            entry_ts[eid] = import_now
            if game and game not in DEFAULT_GAMES and game not in progress["custom_games"]:
                progress["custom_games"].append(game)
            if method and method not in DEFAULT_METHODS and method not in progress["custom_methods"]:
                progress["custom_methods"].append(method)
        elif not merge:
            entries.pop(eid, None)
            entry_ts[eid] = import_now

    save_progress(progress)
    return {
        "imported": imported,
        "caught": caught_count,
        "skipped": skipped,
        "unmatched": unmatched,
    }


def ensure_initial_import(catalog: list[dict[str, Any]]) -> dict[str, Any]:
    """Lädt progress.json oder importiert beim ersten Start automatisch die lokale CSV."""
    if PROGRESS_PATH.exists():
        return load_progress()
    progress = _default_progress_payload()
    if DEFAULT_SOURCE_CSV.exists():
        try:
            text = DEFAULT_SOURCE_CSV.read_text(encoding="utf-8-sig")
            import_csv_text(text, catalog, progress, merge=False)
            return load_progress()
        except OSError:
            pass
    save_progress(progress)
    return progress


def export_progress_csv(catalog: list[dict[str, Any]], progress: dict[str, Any]) -> str:
    """Exportiert den gesamten Shiny Living Dex Fortschritt als UTF-8 CSV."""
    entries = progress.get("entries", {})
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "id", "dex_num", "Pokemon", "Form", "Kategorie", "Region",
        "Gefangen", "Methode", "Edition", "Datum", "Versuche", "Notizen",
    ])
    for item in catalog:
        rec = entries.get(item["id"], {})
        writer.writerow([
            item["id"],
            item["dex_num"],
            item["name_de"],
            item["form_name_de"],
            item["form_category"],
            item["region"],
            "x" if rec.get("caught") else "",
            rec.get("method", ""),
            rec.get("game", ""),
            rec.get("caught_date", ""),
            rec.get("encounters") or "",
            rec.get("notes", ""),
        ])
    return buf.getvalue()
