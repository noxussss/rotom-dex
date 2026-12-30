#!/usr/bin/env python3
"""
Builds the offline Pokédex & Forms catalog (Gen 1–9, #0001–#1025 + Regional,
Alternate, Legendary, Mega, Primal & Gigantamax Forms) from official PokéAPI v2 CSV data.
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
OUT_PATH = Path(__file__).resolve().parent.parent / "data" / "pokedex_catalog.json"
SSL_CTX = ssl.create_default_context(cafile=certifi.where())

LANG_DE = "6"
LANG_EN = "9"


def region_for_dex(dex_num: int) -> str:
    if 1 <= dex_num <= 151:
        return "Kanto"
    if 152 <= dex_num <= 251:
        return "Johto"
    if 252 <= dex_num <= 386:
        return "Hoenn"
    if 387 <= dex_num <= 493:
        return "Sinnoh"
    if 494 <= dex_num <= 649:
        return "Einall"
    if 650 <= dex_num <= 721:
        return "Kalos"
    if 722 <= dex_num <= 809:
        return "Alola"
    if 810 <= dex_num <= 898:
        return "Galar"
    if 899 <= dex_num <= 905:
        return "Hisui"
    return "Paldea"


REGION_EN_MAP = {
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

REGION_TO_GEN = {
    "Kanto": 1,
    "Johto": 2,
    "Hoenn": 3,
    "Sinnoh": 4,
    "Einall": 5,
    "Kalos": 6,
    "Alola": 7,
    "Galar": 8,
    "Hisui": 8,
    "Paldea": 9,
}

ULTRA_BEASTS = {793, 794, 795, 796, 797, 798, 799, 803, 804, 805, 806}
PARADOX_IDS = {
    984, 985, 986, 987, 988, 989, 990, 991, 992, 993, 994, 995,
    1005, 1006, 1007, 1008, 1009, 1010, 1020, 1021, 1022, 1023,
}

# Only exclude cosmetic duplicates / totem-only / ride-mode duplicates that clutter without distinct battle/visual identity
SKIP_FORM_TOKENS = {
    "-totem", "-totem-alola", "-starter", "-spiky-eared",
    "-cosplay", "-rock-star", "-belle", "-pop-star", "-phd", "-libre",
    "-original-cap", "-hoenn-cap", "-sinnoh-cap", "-unova-cap",
    "-kalos-cap", "-alola-cap", "-partner-cap", "-world-cap",
    "-limited-build", "-sprinting-build", "-swimming-build", "-gliding-build",
    "-low-power-mode", "-drive-mode", "-aquatic-mode", "-glide-mode",
    "-own-tempo", "-battle-bond", "-power-construct",
    "-red-meteor", "-orange-meteor", "-yellow-meteor", "-green-meteor",
    "-blue-meteor", "-indigo-meteor", "-violet-meteor",
    "-female", "-male",
}

REGIONAL_FORM_MAP = {
    "alola": ("Alola", "Alola-Form", "Alolan Form"),
    "galar": ("Galar", "Galar-Form", "Galarian Form"),
    "hisui": ("Hisui", "Hisui-Form", "Hisuian Form"),
    "paldea": ("Paldea", "Paldea-Form", "Paldean Form"),
    "paldea-combat-breed": ("Paldea", "Paldea-Form (Gefechtsvariante)", "Paldean (Combat Breed)"),
    "paldea-blaze-breed": ("Paldea", "Paldea-Form (Flammenvariante)", "Paldean (Blaze Breed)"),
    "paldea-aqua-breed": ("Paldea", "Paldea-Form (Flutenvariante)", "Paldean (Aqua Breed)"),
}

MEGA_GMAX_TOKENS = ("mega", "primal", "gmax", "eternamax")


def fetch_csv(filename: str) -> list[dict[str, str]]:
    url = f"{BASE_URL}/{filename}"
    req = urllib.request.Request(url, headers={"User-Agent": "ShinyLivingDexBuilder/2.0"})
    with urllib.request.urlopen(req, timeout=30, context=SSL_CTX) as resp:
        text = resp.read().decode("utf-8")
    return list(csv.DictReader(io.StringIO(text)))


def main() -> None:
    print("Fetching PokéAPI CSV tables (full forms)...")
    species_rows = fetch_csv("pokemon_species.csv")
    species_names_rows = fetch_csv("pokemon_species_names.csv")
    pokemon_rows = fetch_csv("pokemon.csv")
    pokemon_types_rows = fetch_csv("pokemon_types.csv")
    type_names_rows = fetch_csv("type_names.csv")
    forms_rows = fetch_csv("pokemon_forms.csv")
    form_names_rows = fetch_csv("pokemon_form_names.csv")

    type_de: dict[str, str] = {}
    type_en: dict[str, str] = {}
    for r in type_names_rows:
        if r["local_language_id"] == LANG_DE:
            type_de[r["type_id"]] = r["name"]
        elif r["local_language_id"] == LANG_EN:
            type_en[r["type_id"]] = r["name"]

    sp_name_de: dict[int, str] = {}
    sp_name_en: dict[int, str] = {}
    for r in species_names_rows:
        sid = int(r["pokemon_species_id"])
        if r["local_language_id"] == LANG_DE:
            sp_name_de[sid] = r["name"]
        elif r["local_language_id"] == LANG_EN:
            sp_name_en[sid] = r["name"]

    species_meta: dict[int, dict[str, Any]] = {}
    for r in species_rows:
        sid = int(r["id"])
        if sid > 1025:
            continue
        species_meta[sid] = {
            "dex_num": sid,
            "identifier": r["identifier"],
            "is_baby": r["is_baby"] == "1",
            "is_legendary": r["is_legendary"] == "1",
            "is_mythical": r["is_mythical"] == "1",
            "is_ultra_beast": sid in ULTRA_BEASTS,
            "is_paradox": sid in PARADOX_IDS,
        }

    poke_types: dict[int, list[tuple[int, str]]] = {}
    for r in pokemon_types_rows:
        pid = int(r["pokemon_id"])
        poke_types.setdefault(pid, []).append((int(r["slot"]), r["type_id"]))
    for pid in poke_types:
        poke_types[pid].sort(key=lambda x: x[0])

    pokemon_by_id: dict[int, dict[str, Any]] = {}
    default_poke_for_species: dict[int, int] = {}
    for r in pokemon_rows:
        pid = int(r["id"])
        sid = int(r["species_id"])
        if sid > 1025:
            continue
        is_def = r["is_default"] == "1"
        pokemon_by_id[pid] = {
            "id": pid,
            "identifier": r["identifier"],
            "species_id": sid,
            "is_default": is_def,
        }
        if is_def:
            default_poke_for_species[sid] = pid

    form_name_de: dict[int, str] = {}
    form_name_en: dict[int, str] = {}
    for r in form_names_rows:
        fid = int(r["pokemon_form_id"])
        fname = r["form_name"] or r["pokemon_name"]
        if r["local_language_id"] == LANG_DE and fname:
            form_name_de[fid] = fname
        elif r["local_language_id"] == LANG_EN and fname:
            form_name_en[fid] = fname

    def get_types(pid: int) -> tuple[list[str], list[str]]:
        tids = [t for _, t in poke_types.get(pid, [])]
        return (
            [type_de.get(t, type_en.get(t, "")) for t in tids],
            [type_en.get(t, "") for t in tids],
        )

    catalog: list[dict[str, Any]] = []

    # Step A: All 1025 base National Dex entries
    for sid in range(1, 1026):
        meta = species_meta[sid]
        pid = default_poke_for_species[sid]
        t_de, t_en = get_types(pid)
        reg = region_for_dex(sid)
        catalog.append({
            "id": f"{sid:04d}",
            "dex_num": sid,
            "pokeapi_id": pid,
            "form_identifier": pokemon_by_id[pid]["identifier"],
            "name_de": sp_name_de.get(sid, sp_name_en.get(sid, f"Pokemon #{sid}")),
            "name_en": sp_name_en.get(sid, f"Pokemon #{sid}"),
            "form_category": "Basis",
            "form_name_de": "",
            "form_name_en": "",
            "region": reg,
            "region_en": REGION_EN_MAP[reg],
            "generation": REGION_TO_GEN[reg],
            "types_de": t_de,
            "types_en": t_en,
            "is_legendary": meta["is_legendary"],
            "is_mythical": meta["is_mythical"],
            "is_ultra_beast": meta["is_ultra_beast"],
            "is_paradox": meta["is_paradox"],
            "is_baby": meta["is_baby"],
            "sprite_shiny": f"https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/home/shiny/{pid}.png",
            "sprite_shiny_fallback": f"https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/shiny/{pid}.png",
        })

    # Step B: ALL Regional Forms, Alternate/Legendary Forms, and Mega/Primal/Gmax Forms
    seen_ids = {entry["id"] for entry in catalog}
    seen_pids = {entry["pokeapi_id"] for entry in catalog}

    for r in forms_rows:
        fid = int(r["id"])
        pid = int(r["pokemon_id"])
        if pid not in pokemon_by_id:
            continue
        pinfo = pokemon_by_id[pid]
        sid = pinfo["species_id"]
        if sid > 1025:
            continue

        is_default_form = r["is_default"] == "1"
        f_ident = r["identifier"]
        f_suffix = r["form_identifier"]

        # Skip base default forms (already added in Step A)
        if pinfo["is_default"] and is_default_form:
            continue

        if not f_suffix:
            continue

        # Skip noisy cosmetic/cap/totem duplicates
        if any(tok in f"-{f_suffix}" or f_ident.endswith(tok) for tok in SKIP_FORM_TOKENS):
            continue

        # Skip Arceus/Silvally 17 identical type-plate/memory recolors (keep base only)
        if sid in (493, 773):
            continue
        # Skip Alcremie 63 cream/sweet combos (keep default only)
        if sid == 869 and f_suffix != "gmax":
            continue
        # Skip Scatterbug/Spewpa non-default duplicates and Furfrou trims
        if sid in (664, 665, 676):
            continue

        meta = species_meta[sid]
        t_de, t_en = get_types(pid)

        # 1. Regional Forms
        if f_suffix in REGIONAL_FORM_MAP:
            reg_de, default_fde, default_fen = REGIONAL_FORM_MAP[f_suffix]
            fde = form_name_de.get(fid) or default_fde
            fen = form_name_en.get(fid) or default_fen
            entry_id = f"{sid:04d}-{f_suffix}"
            if entry_id in seen_ids:
                continue
            seen_ids.add(entry_id)
            seen_pids.add(pid)
            catalog.append({
                "id": entry_id,
                "dex_num": sid,
                "pokeapi_id": pid,
                "form_identifier": f_ident,
                "name_de": sp_name_de.get(sid, sp_name_en.get(sid, "")),
                "name_en": sp_name_en.get(sid, ""),
                "form_category": "Regionalform",
                "form_name_de": fde,
                "form_name_en": fen,
                "region": reg_de,
                "region_en": REGION_EN_MAP[reg_de],
                "generation": REGION_TO_GEN[reg_de],
                "types_de": t_de,
                "types_en": t_en,
                "is_legendary": meta["is_legendary"],
                "is_mythical": meta["is_mythical"],
                "is_ultra_beast": meta["is_ultra_beast"],
                "is_paradox": meta["is_paradox"],
                "is_baby": meta["is_baby"],
                "sprite_shiny": f"https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/home/shiny/{pid}.png",
                "sprite_shiny_fallback": f"https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/shiny/{pid}.png",
            })
            continue

        # 2. Mega / Primal / Gmax Forms
        is_mega_gmax = any(
            f_suffix == tok or f_suffix.startswith(f"{tok}-") or f_suffix.endswith(f"-{tok}")
            for tok in MEGA_GMAX_TOKENS
        )
        form_cat = "Mega / Gmax" if is_mega_gmax else "Alternativform"

        entry_id = f"{sid:04d}-{f_suffix}"
        if entry_id in seen_ids:
            continue
        seen_ids.add(entry_id)
        seen_pids.add(pid)

        reg_de = region_for_dex(sid)
        if f_suffix == "bloodmoon":
            reg_de = "Paldea"
        elif f_suffix == "origin" and sid in (483, 484):
            reg_de = "Hisui"

        fde = form_name_de.get(fid) or form_name_en.get(fid) or f_suffix.replace("-", " ").title()
        fen = form_name_en.get(fid) or f_suffix.replace("-", " ").title()

        if pinfo["is_default"]:
            sprite_main = f"https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/home/shiny/{pid}-{f_suffix}.png"
            sprite_fb = f"https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/shiny/{pid}.png"
        else:
            sprite_main = f"https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/home/shiny/{pid}.png"
            sprite_fb = f"https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/shiny/{pid}.png"

        catalog.append({
            "id": entry_id,
            "dex_num": sid,
            "pokeapi_id": pid,
            "form_identifier": f_ident,
            "name_de": sp_name_de.get(sid, sp_name_en.get(sid, "")),
            "name_en": sp_name_en.get(sid, ""),
            "form_category": form_cat,
            "form_name_de": fde,
            "form_name_en": fen,
            "region": reg_de,
            "region_en": REGION_EN_MAP[reg_de],
            "generation": REGION_TO_GEN[reg_de],
            "types_de": t_de,
            "types_en": t_en,
            "is_legendary": meta["is_legendary"],
            "is_mythical": meta["is_mythical"],
            "is_ultra_beast": meta["is_ultra_beast"],
            "is_paradox": meta["is_paradox"],
            "is_baby": meta["is_baby"],
            "sprite_shiny": sprite_main,
            "sprite_shiny_fallback": sprite_fb,
        })

    cat_order = {"Basis": 0, "Regionalform": 1, "Alternativform": 2, "Mega / Gmax": 3}
    catalog.sort(key=lambda x: (cat_order[x["form_category"]], x["dex_num"], x["id"]))

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")

    counts = {c: sum(1 for x in catalog if x["form_category"] == c) for c in ("Basis", "Regionalform", "Alternativform", "Mega / Gmax")}
    print(f"Saved {len(catalog)} entries to {OUT_PATH}: {counts}")


if __name__ == "__main__":
    main()
