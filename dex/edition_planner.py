"""
Editions-Planer & Shiny-Lock-Datenbank für den Shiny Living Dex.
Kombiniert reale Fundorte aus `data/encounters_cache.json` mit kuratierten
Editions-Profilen, besten Shiny-Methoden und einer aktuellen Shiny-Lock-Liste.
"""

from __future__ import annotations

import json
from typing import Any

from dex.storage import DATA_DIR

ENCOUNTERS_CACHE_PATH = DATA_DIR / "encounters_cache.json"
HOME_GAMES_DEX_PATH = DATA_DIR / "home_games_dex.json"

EDITION_PROFILES: list[dict[str, Any]] = [
    {
        "id": "legends_za",
        "label": "Pokémon-Legenden: Z-A",
        "short": "PLZ-A",
        "platform": "Nintendo Switch · HOME-kompatibel",
        "accent": "#10b981",
        "best_method": "Wildzonen-Spawns & Mega-Hunts (Illumina City)",
        "default_hunt_method": "Zufallsbegegnung",
        "best_odds": "1:4096 · bis 1:1024 (Schillerpin)",
        "tip_de": "Durchstreife die Wildzonen von Illumina City & Hyperspace — alle offiziellen Legenden: Z-A Pokédex-Einträge sind hier abgedeckt!",
        "home_dex_keys": ["legends_za", "legends_za_dlc"],
        "regions": ["Kalos"],
        "dex_max": 1025,
        "encounter_keys": ["Pokémon-Legenden: Z-A"],
    },
    {
        "id": "scarlet_violet",
        "label": "Karmesin / Purpur (+ DLCs)",
        "short": "Ka/Pu",
        "platform": "Nintendo Switch · HOME-kompatibel",
        "accent": "#ef4444",
        "best_method": "Massenauflauf + Schillerkraft-Sandwich",
        "default_hunt_method": "Massenauflauf (Ka/Pu)",
        "best_odds": "bis 1:512 (Overworld)",
        "tip_de": "60 Pokémon im Massenauflauf besiegen, Picknick-Reset nutzen und Schillerkraft Lv. 3 aktivieren — inkl. Paldea, Kitakami & Blaubeer-Akademie!",
        "home_dex_keys": ["scarlet_violet", "sv_teal_mask", "sv_indigo_disk"],
        "regions": ["Paldea"],
        "dex_max": 1025,
        "encounter_keys": [
            "Karmesin", "Purpur",
            "Karmesin: Die Türkisgrüne Maske", "Purpur: Die Türkisgrüne Maske",
            "Karmesin: Die Indigoblaue Scheibe", "Purpur: Die Indigoblaue Scheibe",
        ],
    },
    {
        "id": "legends_arceus",
        "label": "Pokémon-Legenden: Arceus",
        "short": "PLA",
        "platform": "Nintendo Switch · HOME-kompatibel",
        "accent": "#38bdf8",
        "best_method": "Massive Aufläufe & Perfekter Dex-Eintrag",
        "default_hunt_method": "Massive Aufläufe (PLA)",
        "best_odds": "bis 1:128 (mit Klingel-Sound)",
        "tip_de": "Perfektioniere den Pokédex-Eintrag (Lv. 10 / Perfekt) und halte bei Massiven Aufläufen die Ohren nach dem legendären Shiny-Klingeln offen!",
        "home_dex_keys": ["legends_arceus"],
        "regions": ["Hisui"],
        "dex_max": 905,
        "encounter_keys": ["Pokémon-Legenden: Arceus"],
    },
    {
        "id": "sword_shield",
        "label": "Schwert / Schild (+ DLCs)",
        "short": "Sw/Sh",
        "platform": "Nintendo Switch · HOME-kompatibel",
        "accent": "#06b6d4",
        "best_method": "Dynamax-Abenteuer (Legendäre) & Masuda",
        "default_hunt_method": "Dynamax-Abenteuer",
        "best_odds": "1:100 in Dynamax-Abenteuern!",
        "tip_de": "Kompletter Galar-, Rüstungsinsel- & Kronen-Schneelande-Dex plus die beste Chance (1:100) auf schillernde Legendäre aus Gen 1–7!",
        "home_dex_keys": ["sword_shield", "swsh_isle_armor", "swsh_crown_tundra"],
        "regions": ["Galar"],
        "dex_max": 898,
        "include_past_legendaries": True,
        "encounter_keys": [
            "Schwert", "Schild",
            "Schwert: Die Insel der Rüstung", "Schild: Die Insel der Rüstung",
            "Schwert: Die Schneelande der Krone", "Schild: Die Schneelande der Krone",
        ],
    },
    {
        "id": "bdsp",
        "label": "Strahlender Diamant / Leuchtende Perle",
        "short": "SD/LP",
        "platform": "Nintendo Switch · HOME-kompatibel",
        "accent": "#a855f7",
        "best_method": "PokéRadar (40er-Kette) & Soft-Reset",
        "default_hunt_method": "PokéRadar",
        "best_odds": "bis 1:99 (40er-Kette)",
        "tip_de": "Alle 493 Pokémon aus Gen 1–4 sind abgedeckt — ideal für PokéRadar-Ketten sowie Soft-Resets auf Shiny-Arceus, Darkrai & Shaymin!",
        "regions": ["Sinnoh", "Kanto", "Johto", "Hoenn"],
        "dex_max": 493,
        "encounter_keys": ["Strahlender Diamant", "Leuchtende Perle"],
    },
    {
        "id": "lets_go",
        "label": "Let's Go, Pikachu! / Evoli!",
        "short": "LGPE",
        "platform": "Nintendo Switch · HOME-kompatibel",
        "accent": "#facc15",
        "best_method": "Fangserie (31+) & Lockduft",
        "default_hunt_method": "Fangserie (Let's Go)",
        "best_odds": "bis 1:273 (Overworld)",
        "tip_de": "Perfekt zum schnellen Komplettieren der originalen 151 Kanto-Shinys — ab Fangserie 31 spawnen Shinys deutlich häufiger sichtbar auf der Karte!",
        "home_dex_keys": ["lets_go"],
        "regions": ["Kanto"],
        "dex_max": 151,
        "encounter_keys": ["Let's Go, Pikachu!", "Let's Go, Evoli!"],
    },
    {
        "id": "frlg",
        "label": "Feuerrot / Blattgrün (Switch-Neuauflage)",
        "short": "FR/BG",
        "platform": "Nintendo Switch · HOME-kompatibel",
        "accent": "#f43f5e",
        "best_method": "Klassisch / Soft-Reset & Sevii-Inseln",
        "default_hunt_method": "Soft-Reset",
        "best_odds": "1:8192 (Full-Odds Klassik)",
        "tip_de": "Die Switch-Neuauflage von Feuerrot & Blattgrün mit direkter Pokémon-HOME-Anbindung — ideal für Kanto-Klassiker & Soft-Resets!",
        "home_dex_keys": ["frlg"],
        "regions": ["Kanto"],
        "dex_max": 151,
        "encounter_keys": ["Feuerrot", "Blattgrün"],
    },
    {
        "id": "usum",
        "label": "Ultrasonne / Ultramond",
        "short": "US/UM",
        "platform": "Nintendo 3DS · Gen 7",
        "accent": "#f97316",
        "best_method": "SOS-Kette & Ultrapforte",
        "default_hunt_method": "SOS-Kette",
        "best_odds": "1:273 (SOS) · bis 36 % (Ultrapforte)",
        "tip_de": "SOS-Ketten ab 31 Hilferufen liefern Top-Odds, und in der Ultrapforte kannst du fast alle Legendären & Ultrabestien weich resetten!",
        "regions": ["Alola"],
        "dex_max": 807,
        "include_past_legendaries": True,
        "encounter_keys": ["Ultrasonne", "Ultramond", "Sonne", "Mond"],
    },
    {
        "id": "oras",
        "label": "Omega Rubin / Alpha Saphir",
        "short": "OR/AS",
        "platform": "Nintendo 3DS · Gen 6",
        "accent": "#10b981",
        "best_method": "DexNav, Kettenangeln & Massenbegegnung",
        "default_hunt_method": "DexNav",
        "best_odds": "bis 1:100 (Kettenangeln) · DexNav",
        "tip_de": "Hervorragend für Hoenn-Shinys, Wasser-Pokémon (Kettenangeln mit Saugnapf) und blitzschnelle Lockduft-Massenbegegnungen!",
        "regions": ["Hoenn"],
        "dex_max": 721,
        "encounter_keys": ["Omega Rubin", "Alpha Saphir"],
    },
    {
        "id": "xy",
        "label": "X / Y",
        "short": "X/Y",
        "platform": "Nintendo 3DS · Gen 6",
        "accent": "#3b82f6",
        "best_method": "Kontaktsafari & Kettenangeln",
        "default_hunt_method": "Kontaktsafari",
        "best_odds": "1:512 (Kontaktsafari, auch ohne Pin!)",
        "tip_de": "Die Kontaktsafari hat feste 1:512-Odds selbst ohne Schillerpin — super entspannt für Kalos- und Klassik-Shinys!",
        "regions": ["Kalos"],
        "dex_max": 721,
        "encounter_keys": ["X", "Y"],
    },
    {
        "id": "pokemon_go",
        "label": "Pokémon GO",
        "short": "GO",
        "platform": "Mobile · Alle Regionen",
        "accent": "#22c55e",
        "best_method": "Community Days & 5★-Raids",
        "default_hunt_method": "Pokémon GO",
        "best_odds": "1:20 (Raids) · 1:25 (Community Day)",
        "tip_de": "Unschlagbare 1:20-Chancen bei legendären 5★-Raids und 1:25 an Community Days — ideal für schwierige Starter & Legendäre!",
        "regions": ["Kanto", "Johto", "Hoenn", "Sinnoh", "Einall", "Kalos", "Alola", "Galar", "Hisui", "Paldea"],
        "dex_max": 1025,
        "encounter_keys": [],
    },
]

EDITION_BY_ID: dict[str, dict[str, Any]] = {e["id"]: e for e in EDITION_PROFILES}

# Kuratierte Shiny-Lock-Datenbank (Dex-Nr. -> Status & Hinweis)
SHINY_LOCKED_INFO: dict[int, dict[str, str]] = {
    494: {"status": "Komplett Shiny-Locked", "note_de": "Victini war bisher in keiner Edition legal als Shiny fangbar."},
    647: {"status": "Im Spiel gesperrt", "note_de": "In den Hauptspielen Shiny-Locked — nur als Pokémon-HOME-Dex-Belohnung erhältlich."},
    720: {"status": "Komplett Shiny-Locked", "note_de": "Hoopa wurde bisher weltweit noch nie legal als Shiny verteilt."},
    721: {"status": "Komplett Shiny-Locked", "note_de": "Volcanion ist in allen bisherigen Editionen komplett Shiny-Locked."},
    789: {"status": "Komplett Shiny-Locked", "note_de": "Cosmog ist in Sonne/Mond, US/UM und Schwert/Schild Shiny-Locked."},
    790: {"status": "Komplett Shiny-Locked", "note_de": "Cosmoem ist über Cosmog ebenfalls komplett Shiny-Locked."},
    801: {"status": "Komplett Shiny-Locked", "note_de": "Magearna (inkl. Originalfarbe) ist bisher komplett Shiny-Locked."},
    802: {"status": "Komplett Shiny-Locked", "note_de": "Marshadow wurde noch nie als Shiny freigeschaltet."},
    808: {"status": "Event-Limitiert (GO)", "note_de": "Shiny-Meltan ist nur während spezieller Pokémon-GO-Events über die Wunderbox aktiv."},
    809: {"status": "Event-Limitiert (GO)", "note_de": "Entsteht nur durch Entwicklung eines Event-Shiny-Meltans in Pokémon GO."},
    891: {"status": "Komplett Shiny-Locked", "note_de": "Dakuma ist in Schwert/Schild und Karmesin/Purpur komplett Shiny-Locked."},
    892: {"status": "Komplett Shiny-Locked", "note_de": "Wulaosu (beide Stile) ist bisher komplett Shiny-Locked."},
    893: {"status": "Komplett Shiny-Locked", "note_de": "Zarude wurde bisher nicht als Shiny veröffentlicht."},
    896: {"status": "Komplett Shiny-Locked", "note_de": "Polaross ist in den Schneelanden der Krone & Ka/Pu Shiny-Locked."},
    897: {"status": "Komplett Shiny-Locked", "note_de": "Phantoross ist in den Schneelanden der Krone & Ka/Pu Shiny-Locked."},
    898: {"status": "Komplett Shiny-Locked", "note_de": "Coronospa ist in allen Editionen komplett Shiny-Locked."},
    905: {"status": "Im Spiel gesperrt", "note_de": "In Legenden: Arceus Shiny-Locked — nur als Pokémon-HOME-Belohnung."},
    1001: {"status": "Shiny-Locked (Ka/Pu)", "note_de": "Chongjian ist im regulären Spielverlauf von Karmesin/Purpur Shiny-Locked."},
    1002: {"status": "Shiny-Locked (Ka/Pu)", "note_de": "Baojian ist im regulären Spielverlauf von Karmesin/Purpur Shiny-Locked."},
    1003: {"status": "Shiny-Locked (Ka/Pu)", "note_de": "Dinglu ist im regulären Spielverlauf von Karmesin/Purpur Shiny-Locked."},
    1004: {"status": "Shiny-Locked (Ka/Pu)", "note_de": "Yuyu ist im regulären Spielverlauf von Karmesin/Purpur Shiny-Locked."},
    1007: {"status": "Komplett Shiny-Locked", "note_de": "Koraidon ist in Karmesin komplett Shiny-Locked."},
    1008: {"status": "Komplett Shiny-Locked", "note_de": "Miraidon ist in Purpur komplett Shiny-Locked."},
    1009: {"status": "Komplett Shiny-Locked", "note_de": "Windewoge ist in allen bisherigen Tera-Raid-Events Shiny-Locked."},
    1010: {"status": "Komplett Shiny-Locked", "note_de": "Eisenblatt ist in allen bisherigen Tera-Raid-Events Shiny-Locked."},
    1014: {"status": "Komplett Shiny-Locked", "note_de": "Boninu (Die Türkisgrüne Maske) ist Shiny-Locked."},
    1015: {"status": "Komplett Shiny-Locked", "note_de": "Benesaru (Die Türkisgrüne Maske) ist Shiny-Locked."},
    1016: {"status": "Komplett Shiny-Locked", "note_de": "Beatori (Die Türkisgrüne Maske) ist Shiny-Locked."},
    1017: {"status": "Komplett Shiny-Locked", "note_de": "Ogerpon ist in Karmesin/Purpur komplett Shiny-Locked."},
    1020: {"status": "Komplett Shiny-Locked", "note_de": "Keilflamme (Die Indigoblaue Scheibe) ist Shiny-Locked."},
    1021: {"status": "Komplett Shiny-Locked", "note_de": "Furienblitz (Die Indigoblaue Scheibe) ist Shiny-Locked."},
    1022: {"status": "Komplett Shiny-Locked", "note_de": "Eisenfels (Die Indigoblaue Scheibe) ist Shiny-Locked."},
    1023: {"status": "Komplett Shiny-Locked", "note_de": "Eisenhaupt (Die Indigoblaue Scheibe) ist Shiny-Locked."},
    1024: {"status": "Komplett Shiny-Locked", "note_de": "Terapagos ist in Karmesin/Purpur komplett Shiny-Locked."},
    1025: {"status": "Komplett Shiny-Locked", "note_de": "Infamomo (Mochi-Chaos-Epilog) ist Shiny-Locked."},
}


def load_encounters_cache() -> dict[str, list[dict[str, Any]]]:
    if not ENCOUNTERS_CACHE_PATH.exists():
        return {}
    try:
        raw = json.loads(ENCOUNTERS_CACHE_PATH.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def load_home_games_dex() -> dict[str, list[str]]:
    if not HOME_GAMES_DEX_PATH.exists():
        return {}
    try:
        raw = json.loads(HOME_GAMES_DEX_PATH.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def get_edition_targets(
    catalog: list[dict[str, Any]],
    entries: dict[str, dict[str, Any]],
    edition_id: str,
    *,
    wishlist_ids: set[str],
    active_hunt_eids: set[str],
    encounters_cache: dict[str, list[dict[str, Any]]] | None = None,
    filter_mode: str = "all",
    hide_locked: bool = True,
) -> list[dict[str, Any]]:
    """Liefert offene (noch nicht gefangene) Basis-Pokémon passend zur gewählten Edition (exakte HOME-Dex-Abdeckung!)."""
    prof = EDITION_BY_ID.get(edition_id, EDITION_PROFILES[0])
    enc_cache = encounters_cache if encounters_cache is not None else load_encounters_cache()
    home_dex = load_home_games_dex()
    home_dex_keys = set(prof.get("home_dex_keys", []))
    enc_keys = set(prof.get("encounter_keys", []))
    native_regs = set(prof.get("regions", []))
    dex_max = int(prof.get("dex_max", 1025))
    inc_past_legs = bool(prof.get("include_past_legendaries", False))

    results: list[dict[str, Any]] = []
    for item in catalog:
        if item.get("form_category") != "Basis":
            continue
        eid = item["id"]
        if entries.get(eid, {}).get("caught"):
            continue

        dnum = int(item["dex_num"])
        lock_info = SHINY_LOCKED_INFO.get(dnum)
        if hide_locked and lock_info is not None:
            continue

        # Check exact cached encounter match for this edition
        exact_loc = ""
        exact_method = ""
        cached_rows = enc_cache.get(str(item.get("pokeapi_id", dnum)), [])
        for row in cached_rows:
            if row.get("Edition") in enc_keys:
                exact_loc = str(row.get("Fundort", ""))
                exact_method = str(row.get("Methode", ""))
                break

        sp_home_keys = set(home_dex.get(str(dnum), []))
        in_official_home_dex = bool(home_dex_keys and (sp_home_keys & home_dex_keys))
        in_native = (not home_dex_keys) and (item.get("region") in native_regs and dnum <= dex_max)
        in_past_leg = inc_past_legs and dnum <= dex_max and bool(item.get("is_legendary") or item.get("is_ultra_beast"))
        if not (exact_loc or in_official_home_dex or in_native or in_past_leg):
            continue

        in_wl = eid in wishlist_ids
        is_leg = bool(item.get("is_legendary") or item.get("is_mythical"))
        if filter_mode == "wishlist" and not in_wl:
            continue
        if filter_mode == "legendary" and not is_leg:
            continue

        results.append({
            "item": item,
            "exact_loc": exact_loc,
            "exact_method": exact_method,
            "in_wishlist": in_wl,
            "in_active_hunt": eid in active_hunt_eids,
            "lock_info": lock_info,
            "priority": (0 if in_wl else 1, 0 if exact_loc else 1, dnum),
        })

    results.sort(key=lambda r: r["priority"])
    return results
