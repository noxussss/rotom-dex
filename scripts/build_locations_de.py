#!/usr/bin/env python3
"""
Builds data/locations_de.json mapping every PokéAPI location_area identifier
to its official German location name (+ translated sub-area label if present).
"""

from __future__ import annotations

import csv
import io
import json
import re
import ssl
import urllib.request
from pathlib import Path

import certifi

BASE_URL = "https://raw.githubusercontent.com/PokeAPI/pokeapi/master/data/v2/csv"
OUT_PATH = Path(__file__).resolve().parent.parent / "data" / "locations_de.json"
SSL_CTX = ssl.create_default_context(cafile=certifi.where())

LANG_DE = "6"
LANG_EN = "9"

SUBAREA_REPLACEMENTS = [
    (r"\bnorth\b", "Nord"),
    (r"\bsouth\b", "Süd"),
    (r"\beast\b", "Ost"),
    (r"\bwest\b", "West"),
    (r"\bnortheast\b", "Nordost"),
    (r"\bnorthwest\b", "Nordwest"),
    (r"\bsoutheast\b", "Südost"),
    (r"\bsouthwest\b", "Südwest"),
    (r"\bcentral\b", "Zentrum"),
    (r"\bexterior\b", "Außenbereich"),
    (r"\binterior\b", "Innenbereich"),
    (r"\bentrance\b", "Eingang"),
    (r"\bsummit\b", "Gipfel"),
    (r"\bpeak\b", "Gipfel"),
    (r"\bbase\b", "Fuß"),
    (r"\blower\b", "Unten"),
    (r"\bupper\b", "Oben"),
    (r"\bmiddle\b", "Mitte"),
    (r"\bmain\b", "Hauptbereich"),
    (r"\bcave\b", "Höhle"),
    (r"\bforest\b", "Wald"),
    (r"\bdesert\b", "Wüste"),
    (r"\bsea\b", "Meer"),
    (r"\blake\b", "See"),
    (r"\briver\b", "Fluss"),
    (r"\bbeach\b", "Strand"),
    (r"\bshore\b", "Ufer"),
    (r"\bbridge\b", "Brücke"),
    (r"\bgrass\b", "Gras"),
    (r"\bwater\b", "Wasser"),
    (r"\bnormal\b", "Normal"),
    (r"\bdark\b", "Dunkel"),
    (r"\blight\b", "Hell"),
    (r"\bsmall\b", "Klein"),
    (r"\blarge\b", "Groß"),
    (r"\broom\b", "Raum"),
    (r"\bfloor\b", "Etage"),
    (r"\bside\b", "Seite"),
    (r"\bpart\b", "Abschnitt"),
    (r"\bzone\b", "Zone"),
    (r"\barea\b", ""),
    (r"\bb(\d+)f\b", r"\1. UG"),
    (r"\b1f\b", "EG"),
    (r"\b(\d+)f\b", lambda m: f"{int(m.group(1)) - 1}. OG"),
]


def fetch_csv(filename: str) -> list[dict[str, str]]:
    url = f"{BASE_URL}/{filename}"
    req = urllib.request.Request(url, headers={"User-Agent": "ShinyLivingDexLocBuilder/1.0"})
    with urllib.request.urlopen(req, timeout=30, context=SSL_CTX) as resp:
        text = resp.read().decode("utf-8")
    return list(csv.DictReader(io.StringIO(text)))


def translate_subarea(sub: str) -> str:
    txt = sub.replace("-", " ").strip().lower()
    if not txt or txt == "area":
        return ""
    for pat, repl in SUBAREA_REPLACEMENTS:
        txt = re.sub(pat, repl, txt)
    txt = " ".join(txt.split()).strip()
    if not txt:
        return ""
    # Capitalize words nicely while keeping EG/OG/UG
    words = []
    for w in txt.split():
        if w in ("EG", "OG", "UG") or w.endswith("."):
            words.append(w)
        else:
            words.append(w[:1].upper() + w[1:])
    return " ".join(words)


def main() -> None:
    print("Fetching PokéAPI location CSV tables...")
    loc_rows = fetch_csv("locations.csv")
    loc_name_rows = fetch_csv("location_names.csv")
    area_rows = fetch_csv("location_areas.csv")

    loc_ident: dict[str, str] = {r["id"]: r["identifier"] for r in loc_rows}
    loc_de: dict[str, str] = {}
    loc_en: dict[str, str] = {}
    for r in loc_name_rows:
        if r["local_language_id"] == LANG_DE:
            loc_de[r["location_id"]] = r["name"]
        elif r["local_language_id"] == LANG_EN:
            loc_en[r["location_id"]] = r["name"]

    area_map_de: dict[str, str] = {}
    loc_slug_de: dict[str, str] = {}
    for lid, loc_slug in loc_ident.items():
        base_de = loc_de.get(lid) or loc_en.get(lid) or loc_slug.replace("-", " ").title()
        loc_slug_de[loc_slug] = base_de
        area_map_de[f"{loc_slug}-area"] = base_de

    for r in area_rows:
        lid = r["location_id"]
        loc_slug = loc_ident.get(lid, "")
        sub_slug = (r["identifier"] or "").strip()
        if not loc_slug:
            continue

        base_de = loc_de.get(lid) or loc_en.get(lid) or loc_slug.replace("-", " ").title()
        sub_de = translate_subarea(sub_slug)
        full_de = f"{base_de} ({sub_de})" if (sub_de and sub_de.lower() not in base_de.lower()) else base_de

        if not sub_slug:
            area_map_de[f"{loc_slug}-area"] = full_de
        else:
            area_map_de[f"{loc_slug}-{sub_slug}"] = full_de
            area_map_de[f"{loc_slug}-{sub_slug}-area"] = full_de

    payload = {
        "areas": area_map_de,
        "locations": loc_slug_de,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Saved {len(area_map_de)} German areas and {len(loc_slug_de)} locations to {OUT_PATH}")


if __name__ == "__main__":
    main()
