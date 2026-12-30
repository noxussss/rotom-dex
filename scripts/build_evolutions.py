#!/usr/bin/env python3
"""
Builds data/evolution_chains.json from official PokéAPI v2 CSV tables on GitHub.
Includes full branching evolution trees and German/English evolution conditions
for all Gen 1–9 Pokémon (#0001–#1025).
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
OUT_PATH = Path(__file__).resolve().parent.parent / "data" / "evolution_chains.json"
SSL_CTX = ssl.create_default_context(cafile=certifi.where())

LANG_DE = "6"
LANG_EN = "9"

TRIGGER_DE = {
    "1": "Level-Up",
    "2": "Tausch",
    "3": "Item",
    "4": "Freier Platz + Pokéball",
    "5": "Drehen (Zucker-Item)",
    "6": "Turm der Finsternis",
    "7": "Turm des Wassers",
    "8": "3× Volltreffer im Kampf",
    "9": "49+ KP Schaden (Sandbrücke)",
    "10": "Spezial-Bedingung",
    "11": "20× Kraftstil-Attacke",
    "12": "294+ Rückstoßschaden",
    "13": "999 Gierspenst-Münzen",
}

TRIGGER_EN = {
    "1": "Level up",
    "2": "Trade",
    "3": "Use item",
    "4": "Empty slot + Poké Ball",
    "5": "Spin (Sweet item)",
    "6": "Tower of Darkness",
    "7": "Tower of Waters",
    "8": "3 critical hits in battle",
    "9": "49+ HP damage (Dusty Bowl)",
    "10": "Special condition",
    "11": "Use Agile/Strong style 20×",
    "12": "294+ recoil damage",
    "13": "999 Gimmighoul Coins",
}

TIME_DE = {"day": "Tag", "night": "Nacht", "dusk": "Abenddämmerung", "full-moon": "Vollmond"}
TIME_EN = {"day": "Day", "night": "Night", "dusk": "Dusk", "full-moon": "Full Moon"}


def fetch_csv(filename: str) -> list[dict[str, str]]:
    url = f"{BASE_URL}/{filename}"
    req = urllib.request.Request(url, headers={"User-Agent": "ShinyLivingDexEvoBuilder/1.0"})
    with urllib.request.urlopen(req, timeout=30, context=SSL_CTX) as resp:
        text = resp.read().decode("utf-8")
    return list(csv.DictReader(io.StringIO(text)))


def format_condition(
    evo: dict[str, str],
    *,
    lang: str,
    items: dict[str, str],
    moves: dict[str, str],
    types: dict[str, str],
    locations: dict[str, str],
    species_names: dict[int, str],
) -> str:
    trig = evo.get("evolution_trigger_id", "")
    parts: list[str] = []

    min_lvl = evo.get("minimum_level", "")
    trigger_item = evo.get("trigger_item_id", "")
    held_item = evo.get("held_item_id", "")
    known_move = evo.get("known_move_id", "")
    known_type = evo.get("known_move_type_id", "")
    min_happy = evo.get("minimum_happiness", "")
    min_beauty = evo.get("minimum_beauty", "")
    min_aff = evo.get("minimum_affection", "")
    time_of_day = evo.get("time_of_day", "")
    gender = evo.get("gender_id", "")
    location = evo.get("location_id", "")
    rel_stats = evo.get("relative_physical_stats", "")
    party_sp = evo.get("party_species_id", "")
    party_type = evo.get("party_type_id", "")
    trade_sp = evo.get("trade_species_id", "")
    overworld_rain = evo.get("needs_overworld_rain", "") == "1"
    upside_down = evo.get("turn_upside_down", "") == "1"

    if trig == "3" and trigger_item:
        parts.append(items.get(trigger_item, "Item"))
    elif trig == "2":
        if trade_sp and trade_sp.isdigit():
            sp_lbl = species_names.get(int(trade_sp), f"#{trade_sp}")
            parts.append(f"Tausch gegen {sp_lbl}" if lang == "de" else f"Trade for {sp_lbl}")
        else:
            parts.append("Tausch" if lang == "de" else "Trade")
    elif trig == "1":
        if min_lvl:
            parts.append(f"Lv. {min_lvl}")
    else:
        tmap = TRIGGER_DE if lang == "de" else TRIGGER_EN
        if trig in tmap:
            parts.append(tmap[trig])

    if held_item:
        iname = items.get(held_item, "Item")
        parts.append(f"trägt {iname}" if lang == "de" else f"holding {iname}")
    if min_happy:
        parts.append("Freundschaft" if lang == "de" else "Friendship")
    if min_aff:
        parts.append("Zuneigung" if lang == "de" else "Affection")
    if min_beauty:
        parts.append("Schönheit" if lang == "de" else "Beauty")
    if known_move:
        mname = moves.get(known_move, "Attacke")
        parts.append(f"Attacke {mname}" if lang == "de" else f"Move {mname}")
    if known_type:
        tname = types.get(known_type, "Typ")
        parts.append(f"{tname}-Attacke" if lang == "de" else f"{tname} move")
    if time_of_day:
        tmap = TIME_DE if lang == "de" else TIME_EN
        parts.append(tmap.get(time_of_day, time_of_day))
    if gender == "1":
        parts.append("♀")
    elif gender == "2":
        parts.append("♂")
    if location and location in locations:
        parts.append(locations[location])
    if rel_stats == "1":
        parts.append("Angr > Vert" if lang == "de" else "Atk > Def")
    elif rel_stats == "-1":
        parts.append("Angr < Vert" if lang == "de" else "Atk < Def")
    elif rel_stats == "0":
        parts.append("Angr = Vert" if lang == "de" else "Atk = Def")
    if party_sp and party_sp.isdigit():
        sp_lbl = species_names.get(int(party_sp), f"#{party_sp}")
        parts.append(f"{sp_lbl} im Team" if lang == "de" else f"{sp_lbl} in party")
    if party_type and party_type in types:
        parts.append(f"{types[party_type]}-Typ im Team" if lang == "de" else f"{types[party_type]}-type in party")
    if overworld_rain:
        parts.append("Regen" if lang == "de" else "Rain")
    if upside_down:
        parts.append("Konsole umdrehen" if lang == "de" else "Hold upside down")

    if not parts:
        return "Level-Up" if lang == "de" else "Level up"
    return " · ".join(parts)


def main() -> None:
    print("Fetching PokéAPI evolution CSV tables...")
    species_rows = fetch_csv("pokemon_species.csv")
    species_names_rows = fetch_csv("pokemon_species_names.csv")
    evo_rows = fetch_csv("pokemon_evolution.csv")
    item_names_rows = fetch_csv("item_names.csv")
    move_names_rows = fetch_csv("move_names.csv")
    type_names_rows = fetch_csv("type_names.csv")
    loc_names_rows = fetch_csv("location_names.csv")

    sp_de: dict[int, str] = {}
    sp_en: dict[int, str] = {}
    for r in species_names_rows:
        sid = int(r["pokemon_species_id"])
        if r["local_language_id"] == LANG_DE:
            sp_de[sid] = r["name"]
        elif r["local_language_id"] == LANG_EN:
            sp_en[sid] = r["name"]

    def build_lang_map(rows: list[dict[str, str]], id_col: str) -> tuple[dict[str, str], dict[str, str]]:
        m_de: dict[str, str] = {}
        m_en: dict[str, str] = {}
        for r in rows:
            if r["local_language_id"] == LANG_DE:
                m_de[r[id_col]] = r["name"]
            elif r["local_language_id"] == LANG_EN:
                m_en[r[id_col]] = r["name"]
        # Fallback EN into DE if missing
        for k, v in m_en.items():
            m_de.setdefault(k, v)
        return m_de, m_en

    items_de, items_en = build_lang_map(item_names_rows, "item_id")
    moves_de, moves_en = build_lang_map(move_names_rows, "move_id")
    types_de, types_en = build_lang_map(type_names_rows, "type_id")
    locs_de, locs_en = build_lang_map(loc_names_rows, "location_id")

    # Map species -> evolution conditions
    evo_by_species: dict[int, list[dict[str, str]]] = {}
    for r in evo_rows:
        sid = int(r["evolved_species_id"])
        if sid <= 1025:
            evo_by_species.setdefault(sid, []).append(r)

    # Group species by evolution_chain_id
    chains_species: dict[str, list[dict[str, Any]]] = {}
    species_to_chain: dict[str, str] = {}
    for r in species_rows:
        sid = int(r["id"])
        if sid > 1025:
            continue
        cid = r["evolution_chain_id"]
        parent = int(r["evolves_from_species_id"]) if r["evolves_from_species_id"] else None
        species_to_chain[str(sid)] = cid
        chains_species.setdefault(cid, []).append({
            "dex_num": sid,
            "parent": parent,
        })

    # Build structured tree per chain
    chains_out: dict[str, Any] = {}
    for cid, members in chains_species.items():
        children_map: dict[int | None, list[int]] = {}
        for m in members:
            children_map.setdefault(m["parent"], []).append(m["dex_num"])
        for k in children_map:
            children_map[k].sort()

        def build_node(sid: int) -> dict[str, Any]:
            evos = evo_by_species.get(sid, [])
            conds_de = []
            conds_en = []
            for ev in evos:
                c_de = format_condition(
                    ev, lang="de", items=items_de, moves=moves_de,
                    types=types_de, locations=locs_de, species_names=sp_de,
                )
                c_en = format_condition(
                    ev, lang="en", items=items_en, moves=moves_en,
                    types=types_en, locations=locs_en, species_names=sp_en,
                )
                if c_de not in conds_de:
                    conds_de.append(c_de)
                if c_en not in conds_en:
                    conds_en.append(c_en)

            return {
                "dex_num": sid,
                "cond_de": " / ".join(conds_de[:2]),
                "cond_en": " / ".join(conds_en[:2]),
                "evolves_to": [build_node(ch) for ch in children_map.get(sid, [])],
            }

        roots = children_map.get(None, [])
        if not roots and members:
            roots = [min(m["dex_num"] for m in members)]
        chains_out[cid] = [build_node(r) for r in roots]

    payload = {
        "species_to_chain": species_to_chain,
        "chains": chains_out,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Saved {len(chains_out)} evolution chains covering {len(species_to_chain)} species to {OUT_PATH}")


if __name__ == "__main__":
    main()
