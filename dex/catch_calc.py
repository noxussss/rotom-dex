"""
Fangraten- & Geschlechts-Metadaten sowie generationsgenauer Pokéball-/Premierball-
Catch-Rate-Rechner (Gen 1 bis Gen 9) für den Shiny Living Dex.
"""

from __future__ import annotations

import json
import math
from typing import Any

from dex.storage import DATA_DIR

SPECIES_META_PATH = DATA_DIR / "species_meta.json"

CATCH_EDITIONS: list[dict[str, str]] = [
    {
        "id": "gen8_9",
        "label": "Gen 8–9 · Karmesin / Purpur, Schwert / Schild, SD/LP",
        "formula_note_de": "Moderne 4096-Fixpunkt-Formel (2,5× Schlaf/Frost · 1,5× Paralyse/Gift/Brand · 4 Wackler · Poké-/Premierball 1,0×).",
    },
    {
        "id": "gen6_7",
        "label": "Gen 6–7 · X/Y, OR/AS, Sonne/Mond, US/UM",
        "formula_note_de": "Gen 6–7 Formel (2,5× Schlaf/Frost · 1,5× Paralyse/Gift/Brand · 4 Wackler mit (a/255)^(3/16)).",
    },
    {
        "id": "gen5",
        "label": "Gen 5 · Schwarz / Weiß & S2 / W2",
        "formula_note_de": "Gen 5 Besonderheit: 2,5× Schlaf/Frost, 1,5× übrige Status & nur 3 Wackel-Checks statt 4!",
    },
    {
        "id": "gen3_4",
        "label": "Gen 3–4 · R/S/Sm, FR/BG, D/P/Pt, HG/SS",
        "formula_note_de": "Klassische Gen 3–4 Formel (2,0× Schlaf/Frost · 1,5× Paralyse/Gift/Brand · 4 Wackler).",
    },
    {
        "id": "gen2",
        "label": "Gen 2 · Gold / Silber / Kristall",
        "formula_note_de": "Gen 2 Besonderheit: Schlaf/Frost gibt +10 Bonus; Paralyse/Gift/Brand geben wegen eines bekannten Spiel-Bugs +0!",
    },
    {
        "id": "gen1",
        "label": "Gen 1 · Rot / Blau / Gelb",
        "formula_note_de": "Original Gen 1 Formel: Direkte Status-Schwelle (25 Schlaf/Frost · 12 übrige) + KP-Faktor bis 255.",
    },
]

CATCH_EDITION_BY_ID: dict[str, dict[str, str]] = {e["id"]: e for e in CATCH_EDITIONS}

STATUS_OPTIONS: list[tuple[str, str]] = [
    ("none", "Kein Status"),
    ("para_burn_psn", "Paralyse / Gift / Brand"),
    ("sleep_freeze", "Schlaf / Gefroren"),
]


def load_species_meta() -> dict[str, dict[str, Any]]:
    if not SPECIES_META_PATH.exists():
        return {}
    try:
        raw = json.loads(SPECIES_META_PATH.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def format_gender_info(gender_rate: int, lang: str = "de") -> dict[str, Any]:
    """Wandelt PokéAPI `gender_rate` (-1 bis 8) in klare Prozent-Infos um."""
    if gender_rate < 0:
        return {
            "genderless": True,
            "male_pct": 0.0,
            "female_pct": 0.0,
            "label": "Geschlechtslos" if lang == "de" else "Genderless",
        }
    f_pct = gender_rate * 12.5
    m_pct = 100.0 - f_pct

    def _fmt(v: float) -> str:
        if abs(v - round(v)) < 0.01:
            return f"{int(round(v))} %"
        return f"{v:.1f} %".replace(".", ",") if lang == "de" else f"{v:.1f}%"

    if gender_rate == 0:
        lbl = f"♂ {_fmt(100.0)}"
    elif gender_rate == 8:
        lbl = f"♀ {_fmt(100.0)}"
    else:
        lbl = f"♂ {_fmt(m_pct)} · ♀ {_fmt(f_pct)}"
    return {
        "genderless": False,
        "male_pct": m_pct,
        "female_pct": f_pct,
        "label": lbl,
    }


def calculate_pokeball_catch_rate(
    capture_rate: int,
    *,
    edition_id: str = "gen8_9",
    hp_pct: float = 100.0,
    one_hp: bool = False,
    status: str = "none",
) -> dict[str, Any]:
    """
    Berechnet die exakte Fangwahrscheinlichkeit eines normalen Pokéballs / Premierballs
    (Ball-Multiplikator = 1,0) für die gewählte Generation, verbleibende KP & Status.
    """
    c = max(1, min(255, int(capture_rate)))
    # Repräsentative Max-KP (Lv. 70 Durchschnitt = 240 KP) für exakte Ganzzahl-Rundung
    max_hp = 240
    cur_hp = 1 if one_hp else max(1, min(max_hp, int(round(max_hp * (hp_pct / 100.0)))))

    if edition_id == "gen1":
        s_thresh = 25 if status == "sleep_freeze" else (12 if status == "para_burn_psn" else 0)
        p_instant = min(1.0, s_thresh / 256.0)
        # R1 in [s_thresh .. min(255, s_thresh + c)] passes initial catch-rate check
        hi = min(255, s_thresh + c)
        valid_r1 = max(0, hi - s_thresh + 1)
        p_r1 = valid_r1 / 256.0
        hp_div = max(1, cur_hp // 4)
        f_val = min(255, max(1, (max_hp * 255 // 12) // hp_div))
        p_r2 = min(256, f_val + 1) / 256.0
        prob = min(1.0, p_instant + p_r1 * p_r2)

    elif edition_id == "gen2":
        x = max(1, min(255, ((3 * max_hp - 2 * cur_hp) * c) // (3 * max_hp)))
        bonus = 10 if status == "sleep_freeze" else 0
        a = min(255, x + bonus)
        prob = min(1.0, (a + 1) / 256.0)

    elif edition_id == "gen3_4":
        status_mult = 2.0 if status == "sleep_freeze" else (1.5 if status == "para_burn_psn" else 1.0)
        base = ((3 * max_hp - 2 * cur_hp) * c) // (3 * max_hp)
        a = max(1, int(base * status_mult))
        if a >= 255:
            prob = 1.0
        else:
            b = int(1048560 / math.sqrt(math.sqrt(16711680 / a)))
            prob = min(1.0, (b / 65536.0) ** 4)

    elif edition_id == "gen5":
        status_fp = 10240 if status == "sleep_freeze" else (6144 if status == "para_burn_psn" else 4096)
        a_fp = (((3 * max_hp - 2 * cur_hp) * 4096 * c) // (3 * max_hp)) * status_fp // 4096
        a_255 = a_fp / 4096.0
        if a_255 >= 255.0:
            prob = 1.0
        else:
            b = int(65536.0 / ((255.0 / max(1.0 / 4096.0, a_255)) ** 0.25))
            prob = min(1.0, (b / 65536.0) ** 3)

    else:
        # Gen 6-7 & Gen 8-9: 4096 fixed-point, 2.5x sleep/freeze, 1.5x para/burn/psn, 4 shakes (3/16)
        status_fp = 10240 if status == "sleep_freeze" else (6144 if status == "para_burn_psn" else 4096)
        a_fp = (((3 * max_hp - 2 * cur_hp) * 4096 * c) // (3 * max_hp)) * status_fp // 4096
        a_255 = a_fp / 4096.0
        if a_255 >= 255.0:
            prob = 1.0
        else:
            b = int(65536.0 * ((max(1.0 / 4096.0, a_255) / 255.0) ** (3.0 / 16.0)))
            prob = min(1.0, (b / 65536.0) ** 4)

    prob = max(0.0, min(1.0, prob))
    avg_balls = (1.0 / prob) if prob > 0 else float("inf")
    p5 = 1.0 - ((1.0 - prob) ** 5)
    p10 = 1.0 - ((1.0 - prob) ** 10)
    p20 = 1.0 - ((1.0 - prob) ** 20)
    return {
        "prob": prob,
        "pct": prob * 100.0,
        "avg_balls": avg_balls,
        "p5_pct": p5 * 100.0,
        "p10_pct": p10 * 100.0,
        "p20_pct": p20 * 100.0,
        "formula_note_de": CATCH_EDITION_BY_ID.get(edition_id, CATCH_EDITIONS[0])["formula_note_de"],
    }
