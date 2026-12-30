#!/usr/bin/env python3
"""
Builds data/pokedex_details.json containing Base Stats (HP, Atk, Def, SpA, SpD, Spe)
and Abilities (DE/EN names, hidden flag, short descriptions) for every pokeapi_id
in data/pokedex_catalog.json.
"""

from __future__ import annotations

import csv
import io
import json
import ssl
import urllib.request
from pathlib import Path
from typing import Any

import certifi

BASE_URL = "https://raw.githubusercontent.com/PokeAPI/pokeapi/master/data/v2/csv"
APP_DIR = Path(__file__).resolve().parent.parent
CATALOG_PATH = APP_DIR / "data" / "pokedex_catalog.json"
OUT_PATH = APP_DIR / "data" / "pokedex_details.json"
SSL_CTX = ssl.create_default_context(cafile=certifi.where())

LANG_DE = "6"
LANG_EN = "9"

STAT_KEYS = {
    "1": "hp",
    "2": "atk",
    "3": "def",
    "4": "spa",
    "5": "spd",
    "6": "spe",
}


def fetch_csv(filename: str) -> list[dict[str, str]]:
    url = f"{BASE_URL}/{filename}"
    req = urllib.request.Request(url, headers={"User-Agent": "ShinyLivingDexDetailsBuilder/1.0"})
    with urllib.request.urlopen(req, timeout=30, context=SSL_CTX) as resp:
        text = resp.read().decode("utf-8")
    return list(csv.DictReader(io.StringIO(text)))


def main() -> None:
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    needed_pids = {int(c["pokeapi_id"]) for c in catalog}

    print(f"Fetching PokéAPI stats & abilities for {len(needed_pids)} Pokémon IDs...")
    stats_rows = fetch_csv("pokemon_stats.csv")
    poke_ab_rows = fetch_csv("pokemon_abilities.csv")
    ab_names_rows = fetch_csv("ability_names.csv")
    ab_flavor_rows = fetch_csv("ability_flavor_text.csv")

    ab_de: dict[str, str] = {}
    ab_en: dict[str, str] = {}
    for r in ab_names_rows:
        if r["local_language_id"] == LANG_DE:
            ab_de[r["ability_id"]] = r["name"]
        elif r["local_language_id"] == LANG_EN:
            ab_en[r["ability_id"]] = r["name"]

    # Keep latest version_group flavor text per ability
    ab_desc_de: dict[str, tuple[int, str]] = {}
    ab_desc_en: dict[str, tuple[int, str]] = {}
    for r in ab_flavor_rows:
        aid = r["ability_id"]
        vg = int(r["version_group_id"])
        txt = " ".join(r["flavor_text"].split())
        if r["language_id"] == LANG_DE:
            if aid not in ab_desc_de or vg > ab_desc_de[aid][0]:
                ab_desc_de[aid] = (vg, txt)
        elif r["language_id"] == LANG_EN:
            if aid not in ab_desc_en or vg > ab_desc_en[aid][0]:
                ab_desc_en[aid] = (vg, txt)

    stats_by_pid: dict[int, dict[str, int]] = {}
    for r in stats_rows:
        pid = int(r["pokemon_id"])
        if pid not in needed_pids:
            continue
        sk = STAT_KEYS.get(r["stat_id"])
        if sk:
            stats_by_pid.setdefault(pid, {})[sk] = int(r["base_stat"])

    abilities_by_pid: dict[int, list[dict[str, Any]]] = {}
    for r in poke_ab_rows:
        pid = int(r["pokemon_id"])
        if pid not in needed_pids:
            continue
        aid = r["ability_id"]
        abilities_by_pid.setdefault(pid, []).append({
            "slot": int(r["slot"]),
            "is_hidden": r["is_hidden"] == "1",
            "name_de": ab_de.get(aid, ab_en.get(aid, "")),
            "name_en": ab_en.get(aid, ""),
            "desc_de": ab_desc_de.get(aid, (0, ""))[1] or ab_desc_en.get(aid, (0, ""))[1],
            "desc_en": ab_desc_en.get(aid, (0, ""))[1],
        })

    for pid in abilities_by_pid:
        abilities_by_pid[pid].sort(key=lambda x: x["slot"])

    details: dict[str, Any] = {}
    for pid in sorted(needed_pids):
        st = stats_by_pid.get(pid, {})
        details[str(pid)] = {
            "stats": {
                "hp": st.get("hp", 0),
                "atk": st.get("atk", 0),
                "def": st.get("def", 0),
                "spa": st.get("spa", 0),
                "spd": st.get("spd", 0),
                "spe": st.get("spe", 0),
            },
            "abilities": [
                {
                    "is_hidden": a["is_hidden"],
                    "name_de": a["name_de"],
                    "name_en": a["name_en"],
                    "desc_de": a["desc_de"],
                    "desc_en": a["desc_en"],
                }
                for a in abilities_by_pid.get(pid, [])
            ],
        }

    OUT_PATH.write_text(json.dumps(details, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Saved details for {len(details)} Pokémon IDs to {OUT_PATH}")


if __name__ == "__main__":
    main()
