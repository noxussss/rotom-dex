"""
Fundort-Dex für alle Pokémon-HOME-kompatiblen Spiele (inkl. DLC-Maps & Mehrfach-Karten).
Nutzt echte PokéAPI-Begegnungsdaten aus `data/location_encounters.json` (SwSh + DLCs,
SD/LP, Let's Go, Feuerrot/Blattgrün) sowie exakte offizielle Regional-Dex-Zuweisungen
aus `data/home_games_dex.json` für Paldea/Kitakami/Tera-Kuppel, Legenden: Arceus (5 Gebiete)
und Legenden: Z-A (Illumina City & Hyperspace).
"""

from __future__ import annotations

import json
from typing import Any

from dex.details import METHOD_NAMES_DE, get_verified_encounters_for_pokemon
from dex.storage import DATA_DIR

LOC_ENCOUNTERS_PATH = DATA_DIR / "location_encounters.json"
HOME_DEX_PATH = DATA_DIR / "home_games_dex.json"

_LOC_ENC_CACHE: dict[str, Any] | None = None
_HOME_DEX_CACHE: dict[str, list[str]] | None = None

# Synonym-Mapping von Karten-Pin-IDs auf exakte PokéWiki-Ortsnamen (Karmesin / Purpur + DLCs)
_SV_PIN_MATCH_TERMS: dict[str, tuple[str, ...]] = {
    # Paldea (KA / PU)
    "paldea_south_1": ("südliche zone 1",),
    "paldea_south_2": ("südliche zone 2",),
    "paldea_south_3": ("südliche zone 3",),
    "paldea_south_4": ("südliche zone 4",),
    "paldea_south_5": ("südliche zone 5",),
    "paldea_south_6": ("südliche zone 6",),
    "paldea_west_1": ("westliche zone 1",),
    "paldea_desert": ("asado-wüste",),
    "paldea_west_2": ("westliche zone 2",),
    "paldea_west_3": ("westliche zone 3",),
    "paldea_east_1": ("östliche zone 1",),
    "paldea_east_2": ("östliche zone 2",),
    "paldea_east_3": ("östliche zone 3",),
    "paldea_tagtree": ("schmierhain",),
    "paldea_montenevera": ("montanata",),
    "paldea_lake": ("caldera-see",),
    "paldea_north_1": ("nördliche zone 1",),
    "paldea_north_2": ("nördliche zone 2",),
    "paldea_north_3": ("nördliche zone 3",),
    "paldea_area0": ("zone null",),
    # Kitakami (KAEX / PUEX)
    "kita_road": ("kitakami-straße",),
    "kita_apple": ("apfelhügel", "midoriya"),
    "kita_hall": ("kitakami-halle",),
    "kita_wistful": ("wisterienfelder", "wehmutsfelder"),
    "kita_fellhorn": ("felsenschlucht",),
    "kita_oni": ("oniyama", "oni-berg"),
    "kita_crystal": ("kristallsee",),
    "kita_infernal": ("höllenpass",),
    "kita_woods": ("ewiger wald", "wildnis von kitakami"),
    "kita_paradise": ("paradiesebene",),
    "kita_mossfell": ("moosbach",),
    # Blaubeer-Akademie / Tera-Kuppel (KAEX / PUEX)
    "bb_polar": ("polar-areal",),
    "bb_polar_peak": ("polar-areal", "polar-gipfel"),
    "bb_coastal": ("küsten-areal",),
    "bb_torchlit": ("küsten-areal", "küsten-labyrinth"),
    "bb_canyon": ("canyon-areal",),
    "bb_chargestone": ("elektrolithhöhle",),
    "bb_savanna": ("savannen-areal",),
    "bb_savanna_oasis": ("savannen-areal", "savannen-oase"),
    "bb_center": ("zentralplatz", "mr. mampf"),
}


def _sv_row_matches_pin(pin_id: str, locs_low: list[str], extra_low: list[str]) -> bool:
    terms = _SV_PIN_MATCH_TERMS.get(pin_id, ())
    if not terms:
        return False
    for loc in locs_low:
        for t in terms:
            if t in loc:
                return True
    if pin_id == "bb_center":
        for ex in extra_low:
            if "mr. mampf" in ex or "zentralplatz" in ex:
                return True
    return False


def _sv_pokewiki_locs_for_dex(dex_num: int, target_codes: set[str]) -> tuple[list[str], list[str], list[str]]:
    """Gibt (main_locs_raw, main_locs_low, extra_low) aus PokéWiki für KA/PU bzw. KAEX/PUEX zurück."""
    main_raw: list[str] = []
    extra_low: list[str] = []
    for r in get_verified_encounters_for_pokemon(dex_num):
        if not r.get("is_catchable"):
            continue
        if not (set(r.get("codes") or []) & target_codes):
            continue
        for ml in r.get("main_locs") or []:
            if ml not in main_raw:
                main_raw.append(ml)
        for ex in r.get("extra_lines") or []:
            extra_low.append(ex.lower())
    return main_raw, [m.lower() for m in main_raw], extra_low

CONDITION_LABELS_DE: dict[str, str] = {
    "time-morning": "🌅 Morgens",
    "time-day": "☀️ Tagsüber",
    "time-night": "🌙 Nur nachts",
    "radar-on": "📡 PokéRadar",
    "swarm-yes": "⚡ Schwarm-Event",
    "radio-hoenn": "📻 Hoenn-Sound",
    "radio-sinnoh": "📻 Sinnoh-Sound",
    "slot2-ruby": "🎮 Rubin-Modul",
    "slot2-sapphire": "🎮 Saphir-Modul",
    "slot2-emerald": "🎮 Smaragd-Modul",
    "slot2-firered": "🎮 Feuerrot-Modul",
    "slot2-leafgreen": "🎮 Blattgrün-Modul",
    "season-spring": "🌸 Frühling",
    "season-summer": "☀️ Sommer",
    "season-autumn": "🍂 Herbst",
    "season-winter": "❄️ Winter",
    "weather-rain": "🌧️ Bei Regen",
    "weather-thunderstorm": "⛈️ Bei Gewitter",
    "weather-snow": "❄️ Bei Schnee",
    "weather-blizzard": "🌨️ Schneesturm",
    "weather-sandstorm": "🏜️ Sandsturm",
    "weather-intense-sun": "☀️ Starker Sonnenschein",
    "weather-heavy-fog": "🌫️ Dichter Nebel",
    "weather-overcast": "☁️ Bewölkt",
    "weather-normal": "🌤️ Normales Wetter",
}


def format_conditions_de(raw_cond: str) -> list[str]:
    if not raw_cond:
        return []
    out: list[str] = []
    for tok in raw_cond.split(","):
        t = tok.strip()
        if not t:
            continue
        if t in CONDITION_LABELS_DE:
            out.append(CONDITION_LABELS_DE[t])
        elif "rain" in t:
            out.append("🌧️ Bei Regen")
        elif "thunder" in t:
            out.append("⛈️ Bei Gewitter")
        elif "snow" in t or "blizzard" in t:
            out.append("❄️ Bei Schnee")
        elif "sand" in t:
            out.append("🏜️ Sandsturm")
        elif "sun" in t:
            out.append("☀️ Sonnenschein")
        elif "fog" in t:
            out.append("🌫️ Nebel")
        elif "night" in t:
            out.append("🌙 Nur nachts")
        elif "day" in t:
            out.append("☀️ Tagsüber")
        elif "morning" in t:
            out.append("🌅 Morgens")
        elif "overcast" in t:
            out.append("☁️ Bewölkt")
        elif "once" in t or "static" in t:
            out.append("🔒 Einmalig")
        else:
            out.append(t.replace("-", " ").title())
    # Deduplicate preserving order
    return list(dict.fromkeys(out))


def _load_loc_encounters() -> dict[str, Any]:
    global _LOC_ENC_CACHE
    if _LOC_ENC_CACHE is None:
        if LOC_ENCOUNTERS_PATH.exists():
            try:
                _LOC_ENC_CACHE = json.loads(LOC_ENCOUNTERS_PATH.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                _LOC_ENC_CACHE = {}
        else:
            _LOC_ENC_CACHE = {}
    return _LOC_ENC_CACHE


def _load_home_dex() -> dict[str, list[str]]:
    global _HOME_DEX_CACHE
    if _HOME_DEX_CACHE is None:
        if HOME_DEX_PATH.exists():
            try:
                _HOME_DEX_CACHE = json.loads(HOME_DEX_PATH.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                _HOME_DEX_CACHE = {}
        else:
            _HOME_DEX_CACHE = {}
    return _HOME_DEX_CACHE


# Stylized dark Rotom-OS landmass SVG silhouettes per map
LAND_SVGS: dict[str, str] = {
    "paldea": (
        '<path d="M180 68L420 42L680 78L730 220L640 345L360 356L155 292L135 162Z" fill="#0d131a" stroke="#ef4444" stroke-opacity="0.45" stroke-width="2"/>'
        '<circle cx="430" cy="196" r="56" fill="#070a10" stroke="#38bdf8" stroke-opacity="0.55" stroke-width="1.8" stroke-dasharray="5 4"/>'
    ),
    "kitakami": (
        '<path d="M190 95L430 52L675 108L650 325L210 330Z" fill="#0d1412" stroke="#f97316" stroke-opacity="0.48" stroke-width="2"/>'
        '<polygon points="430,85 520,195 340,195" fill="#131c1a" stroke="#f97316" stroke-opacity="0.35" stroke-width="1.5"/>'
    ),
    "blueberry": (
        '<circle cx="430" cy="195" r="158" fill="#0b121c" stroke="#3b82f6" stroke-opacity="0.52" stroke-width="2.2"/>'
        '<line x1="430" y1="37" x2="430" y2="353" stroke="rgba(56,189,248,0.28)" stroke-width="1.5" stroke-dasharray="5 4"/>'
        '<line x1="272" y1="195" x2="588" y2="195" stroke="rgba(56,189,248,0.28)" stroke-width="1.5" stroke-dasharray="5 4"/>'
        '<circle cx="430" cy="195" r="34" fill="#0f172a" stroke="#38bdf8" stroke-opacity="0.6" stroke-width="1.5"/>'
    ),
    "hisui_zone": (
        '<path d="M110 95Q290 42 460 72Q650 54 755 130Q775 265 655 335Q435 358 215 322Q95 255 110 95Z" fill="#0c1319" stroke="#38bdf8" stroke-opacity="0.48" stroke-width="2"/>'
    ),
    "galar": (
        '<path d="M310 38L550 38L600 130L565 255L615 348L255 348L295 250L265 135Z" fill="#0c121a" stroke="#06b6d4" stroke-opacity="0.48" stroke-width="2"/>'
    ),
    "ioa": (
        '<path d="M220 110Q430 58 650 120Q695 225 585 315Q410 340 240 285Q165 205 220 110Z" fill="#0d1514" stroke="#22d3ee" stroke-opacity="0.5" stroke-width="2"/>'
    ),
    "ct": (
        '<path d="M185 88L455 52L695 102L655 328L235 335L165 215Z" fill="#0d131d" stroke="#67e8f9" stroke-opacity="0.5" stroke-width="2"/>'
    ),
    "sinnoh": (
        '<path d="M150 260L215 115L385 68L575 78L695 148L660 315L475 330L225 325Z" fill="#100e1a" stroke="#a855f7" stroke-opacity="0.48" stroke-width="2"/>'
        '<path d="M405 72L445 325" stroke="rgba(168,85,247,0.38)" stroke-width="14" stroke-linecap="round"/>'
    ),
    "underground": (
        '<rect x="115" y="48" width="630" height="294" rx="28" fill="#0c0b14" stroke="#a855f7" stroke-opacity="0.48" stroke-width="2" stroke-dasharray="8 5"/>'
    ),
    "kanto": (
        '<path d="M115 88L725 82L745 275L585 318L445 280L255 315L115 245Z" fill="#120e12" stroke="#facc15" stroke-opacity="0.48" stroke-width="2"/>'
    ),
    "sevii": (
        '<circle cx="195" cy="145" r="56" fill="#120e14" stroke="#f43f5e" stroke-opacity="0.48" stroke-width="1.8"/>'
        '<circle cx="425" cy="165" r="64" fill="#120e14" stroke="#f43f5e" stroke-opacity="0.48" stroke-width="1.8"/>'
        '<circle cx="655" cy="185" r="68" fill="#120e14" stroke="#f43f5e" stroke-opacity="0.48" stroke-width="1.8"/>'
        '<circle cx="315" cy="295" r="48" fill="#120e14" stroke="#f43f5e" stroke-opacity="0.48" stroke-width="1.8"/>'
        '<circle cx="555" cy="298" r="52" fill="#120e14" stroke="#f43f5e" stroke-opacity="0.48" stroke-width="1.8"/>'
    ),
    "lumiose": (
        '<circle cx="430" cy="195" r="154" fill="#0b1412" stroke="#10b981" stroke-opacity="0.52" stroke-width="2.2"/>'
        '<circle cx="430" cy="195" r="92" fill="none" stroke="rgba(16,185,129,0.28)" stroke-width="1.5" stroke-dasharray="5 4"/>'
        '<circle cx="430" cy="195" r="32" fill="#0f1f1b" stroke="#34d399" stroke-width="1.8"/>'
    ),
}


# All Pokémon HOME-compatible Games & their selectable Maps (+ DLC Maps / Multi-Maps)
# Pin coordinates are normalized percentages (x: 0..100, y: 0..100) calibrated
# directly to the official in-game region maps in `data/maps/*`.
HOME_MAP_GAMES: list[dict[str, Any]] = [
    {
        "id": "sv",
        "label": "Karmesin / Purpur (+ DLCs)",
        "accent": "#ef4444",
        "maps": [
            {
                "id": "sv_paldea",
                "label": "Paldea (Hauptspiel)",
                "source": "biome",
                "home_dex_key": "scarlet_violet",
                "pins": [
                    {"id": "paldea_south_1", "label": "Südliche Zone 1", "x": 54, "y": 87, "types": ["Normal", "Flug", "Käfer", "Pflanze"], "method": "Oberwelt", "cond": "☀️ Startgebiet · Tagsüber"},
                    {"id": "paldea_south_2", "label": "Südliche Zone 2", "x": 36, "y": 82, "types": ["Pflanze", "Käfer", "Normal", "Fee"], "method": "Oberwelt", "cond": "🫒 Olivenfelder · Moldrid"},
                    {"id": "paldea_south_3", "label": "Südliche Zone 3", "x": 65, "y": 77, "types": ["Gestein", "Boden", "Feuer", "Kampf"], "method": "Oberwelt", "cond": "🏜️ Felsen-Pfad · Klibbe-Gebiet"},
                    {"id": "paldea_south_4", "label": "Südliche Zone 4", "x": 42, "y": 90, "types": ["Normal", "Fee", "Kampf", "Flug"], "method": "Oberwelt", "cond": "🌤️ Hochebene"},
                    {"id": "paldea_south_5", "label": "Südliche Zone 5", "x": 62, "y": 88, "types": ["Wasser", "Gift", "Boden", "Käfer"], "method": "Oberwelt", "cond": "🌊 Sümpfe & Küste"},
                    {"id": "paldea_south_6", "label": "Südliche Zone 6", "x": 19, "y": 84, "types": ["Psycho", "Geist", "Fee", "Gestein"], "method": "Oberwelt", "cond": "🌙 Geist nachts · Alfornada"},
                    {"id": "paldea_west_1", "label": "Westliche Zone 1", "x": 20, "y": 65, "types": ["Flug", "Kampf", "Gestein", "Boden"], "method": "Oberwelt", "cond": "💨 Windmühlen-Hügel"},
                    {"id": "paldea_desert", "label": "Asado-Wüste", "x": 18, "y": 51, "types": ["Boden", "Gestein", "Feuer", "Unlicht"], "method": "Oberwelt", "cond": "🏜️ Sandsturm · Tagsüber"},
                    {"id": "paldea_west_2", "label": "Westliche Zone 2", "x": 14, "y": 44, "types": ["Wasser", "Elektro", "Flug", "Normal"], "method": "Oberwelt", "cond": "🏖️ Porto Marinada Küste"},
                    {"id": "paldea_west_3", "label": "Westliche Zone 3", "x": 34, "y": 46, "types": ["Normal", "Elektro", "Stahl", "Psycho"], "method": "Oberwelt", "cond": "🌤️ Rund um Mesclarra"},
                    {"id": "paldea_east_1", "label": "Östliche Zone 1", "x": 77, "y": 72, "types": ["Feuer", "Elektro", "Normal", "Pflanze"], "method": "Oberwelt", "cond": "⚡ Massenauflauf möglich"},
                    {"id": "paldea_east_2", "label": "Östliche Zone 2", "x": 81, "y": 60, "types": ["Elektro", "Wasser", "Stahl", "Flug"], "method": "Oberwelt", "cond": "🌊 Fermanca-Bucht"},
                    {"id": "paldea_east_3", "label": "Östliche Zone 3", "x": 75, "y": 49, "types": ["Boden", "Stahl", "Feuer", "Gestein"], "method": "Oberwelt", "cond": "⛏️ Minen-Gebiet"},
                    {"id": "paldea_tagtree", "label": "Schmierhain", "x": 65, "y": 43, "types": ["Gift", "Käfer", "Pflanze", "Unlicht"], "method": "Oberwelt", "cond": "🌲 Gift-Wald · Affiti"},
                    {"id": "paldea_montenevera", "label": "Montanata (Eisgipfel)", "x": 56, "y": 26, "types": ["Eis", "Geist", "Stahl", "Drache"], "method": "Oberwelt", "cond": "❄️ Bei Schnee · 🌙 Geist nachts"},
                    {"id": "paldea_lake", "label": "Caldera-See", "x": 23, "y": 30, "types": ["Wasser", "Drache", "Psycho", "Flug"], "method": "Oberwelt (Wasser)", "cond": "🌧️ Bei Regen häufiger"},
                    {"id": "paldea_north_1", "label": "Nördliche Zone 1", "x": 79, "y": 33, "types": ["Kampf", "Drache", "Unlicht", "Stahl"], "method": "Oberwelt", "cond": "🏔️ Hochland"},
                    {"id": "paldea_north_2", "label": "Nördliche Zone 2 (Bambus)", "x": 85, "y": 38, "types": ["Kampf", "Pflanze", "Unlicht", "Käfer"], "method": "Oberwelt", "cond": "🎋 Bambuswald · Gladimperio"},
                    {"id": "paldea_north_3", "label": "Nördliche Zone 3", "x": 45, "y": 14, "types": ["Fee", "Psycho", "Eis", "Normal"], "method": "Oberwelt", "cond": "🌸 Blumenfeld · Feen-Spawns"},
                    {"id": "paldea_area0", "label": "Zone Null (Schlund)", "x": 48, "y": 59, "types": ["Paradox"], "method": "Oberwelt (Zone Null)", "cond": "🌀 Paradox-Anomalien · Post-Game"},
                ],
            },
            {
                "id": "sv_kitakami",
                "label": "Kitakami-Provinz (DLC 1)",
                "source": "biome",
                "home_dex_key": "sv_teal_mask",
                "pins": [
                    {"id": "kita_road", "label": "Kitakami-Straße", "x": 46, "y": 85, "types": ["Normal", "Flug", "Käfer", "Pflanze"], "method": "Oberwelt", "cond": "☀️ Eingangsstraße"},
                    {"id": "kita_apple", "label": "Apfelhügel & Midoriya", "x": 53, "y": 75, "types": ["Pflanze", "Normal", "Käfer", "Flug"], "method": "Oberwelt", "cond": "🍎 Apfelbäume · Knapfel"},
                    {"id": "kita_hall", "label": "Kitakami-Halle", "x": 69, "y": 59, "types": ["Feuer", "Elektro", "Fee", "Normal"], "method": "Oberwelt", "cond": "🏮 Tempel-Anlage"},
                    {"id": "kita_wistful", "label": "Wehmutsfelder", "x": 77, "y": 71, "types": ["Wasser", "Boden", "Pflanze", "Gift"], "method": "Oberwelt", "cond": "🌾 Reisfelder & Fluss"},
                    {"id": "kita_fellhorn", "label": "Felsenschlucht", "x": 78, "y": 46, "types": ["Wasser", "Drache", "Gestein", "Kampf"], "method": "Oberwelt", "cond": "🌊 Flussschlucht"},
                    {"id": "kita_oni", "label": "Oni-Berg", "x": 38, "y": 45, "types": ["Gestein", "Feuer", "Kampf", "Boden"], "method": "Oberwelt", "cond": "🌤️ Berghänge & Höhlen"},
                    {"id": "kita_crystal", "label": "Kristallsee", "x": 48, "y": 50, "types": ["Wasser", "Fee", "Psycho", "Drache"], "method": "Oberwelt", "cond": "✨ Tera-Kristall-Aura"},
                    {"id": "kita_infernal", "label": "Höllenpass", "x": 57, "y": 32, "types": ["Feuer", "Gestein", "Unlicht", "Gift"], "method": "Oberwelt", "cond": "🔥 Krater-Pfad"},
                    {"id": "kita_woods", "label": "Ewiger Wald", "x": 75, "y": 21, "types": ["Geist", "Unlicht", "Gift", "Pflanze"], "method": "Oberwelt", "cond": "🌙 Nachts · Blutmond-Ursaluna"},
                    {"id": "kita_paradise", "label": "Paradiesebene", "x": 28, "y": 24, "types": ["Elektro", "Stahl", "Boden", "Gestein"], "method": "Oberwelt", "cond": "⚡ Massenaufläufe"},
                    {"id": "kita_mossfell", "label": "Moosbach-Zufluss", "x": 23, "y": 67, "types": ["Wasser", "Pflanze", "Käfer", "Fee"], "method": "Oberwelt", "cond": "💧 Südwest-Teich"},
                ],
            },
            {
                "id": "sv_blueberry",
                "label": "Tera-Kuppel (DLC 2)",
                "source": "biome",
                "home_dex_key": "sv_indigo_disk",
                "pins": [
                    {"id": "bb_polar", "label": "Polar-Areal", "x": 30, "y": 30, "types": ["Eis", "Psycho", "Geist", "Stahl"], "method": "Oberwelt", "cond": "❄️ Schnee-Biom"},
                    {"id": "bb_polar_peak", "label": "Polar-Gipfel", "x": 19, "y": 25, "types": ["Eis", "Drache", "Stahl", "Kampf"], "method": "Oberwelt", "cond": "❄️ Hochplateau"},
                    {"id": "bb_coastal", "label": "Küsten-Areal", "x": 66, "y": 35, "types": ["Wasser", "Elektro", "Flug", "Fee", "Käfer"], "method": "Oberwelt (Küste)", "cond": "🌊 Strand & Wasserfläche"},
                    {"id": "bb_torchlit", "label": "Küsten-Labyrinth", "x": 79, "y": 28, "types": ["Pflanze", "Wasser", "Drache", "Fee"], "method": "Oberwelt", "cond": "🌴 Inseln & Palmen"},
                    {"id": "bb_canyon", "label": "Canyon-Areal", "x": 29, "y": 71, "types": ["Gestein", "Drache", "Gift", "Stahl", "Unlicht"], "method": "Oberwelt", "cond": "🏜️ Klippen & Höhlen"},
                    {"id": "bb_chargestone", "label": "Elektrolithhöhle", "x": 36, "y": 58, "types": ["Elektro", "Stahl", "Gestein", "Psycho"], "method": "Höhle", "cond": "⚡ Magnet-Höhle"},
                    {"id": "bb_savanna", "label": "Savannen-Areal", "x": 70, "y": 70, "types": ["Normal", "Feuer", "Boden", "Kampf", "Pflanze"], "method": "Oberwelt", "cond": "☀️ Starter nach BP-Upgrade"},
                    {"id": "bb_savanna_oasis", "label": "Savannen-Oase", "x": 59, "y": 82, "types": ["Wasser", "Pflanze", "Boden", "Normal"], "method": "Oberwelt", "cond": "💧 Wasserstelle"},
                    {"id": "bb_center", "label": "Zentralplatz", "x": 50, "y": 49, "types": ["Legendär"], "method": "Statisch / Mr. Mampf", "cond": "🔒 Snacks von Mr. Mampf"},
                ],
            },
        ],
    },
    {
        "id": "pla",
        "label": "Pokémon-Legenden: Arceus",
        "accent": "#38bdf8",
        "maps": [
            {
                "id": "pla_obsidian",
                "label": "1. Obsidian-Grasland",
                "source": "biome",
                "home_dex_key": "legends_arceus",
                "pins": [
                    {"id": "pla_obs_camp", "label": "Feldlager", "x": 19, "y": 15, "types": ["Normal", "Flug", "Käfer"], "method": "Oberwelt", "cond": "☀️ Startgebiet"},
                    {"id": "pla_obs_horseshoe", "label": "Hufeisenwiesen", "x": 45, "y": 21, "types": ["Normal", "Flug", "Käfer", "Elektro"], "method": "Oberwelt / Auflauf", "cond": "👑 Alpha-Spawns · ☀️ Tagsüber"},
                    {"id": "pla_obs_deertrack", "label": "Hirschsprung-Hügel", "x": 56, "y": 39, "types": ["Psycho", "Normal", "Gestein", "Kampf"], "method": "Oberwelt", "cond": "🦌 Damhirplex-Hügel"},
                    {"id": "pla_obs_falls", "label": "Obsidian-Wasserfälle", "x": 82, "y": 25, "types": ["Wasser", "Flug", "Elektro", "Drache"], "method": "Oberwelt", "cond": "💧 Wasserfälle & Fluss"},
                    {"id": "pla_obs_heartwood", "label": "Herzwald", "x": 70, "y": 55, "types": ["Pflanze", "Käfer", "Gift", "Fee"], "method": "Oberwelt / Auflauf", "cond": "🌳 Bäume & Massive Aufläufe"},
                    {"id": "pla_obs_verity", "label": "See der Wahrheit", "x": 15, "y": 45, "types": ["Wasser", "Psycho", "Fee"], "method": "Oberwelt / Surfen", "cond": "🌧️ Bei Regen aktiv"},
                    {"id": "pla_obs_sandgem", "label": "Sandgemme-Ebenen", "x": 17, "y": 73, "types": ["Boden", "Gestein", "Gift", "Unlicht"], "method": "Oberwelt", "cond": "👑 Alpha-Simsala"},
                    {"id": "pla_obs_raman", "label": "Hamanasu-Insel", "x": 34, "y": 82, "types": ["Feuer", "Kampf", "Normal"], "method": "Oberwelt", "cond": "👑 Alpha-Panferno · Statisch"},
                    {"id": "pla_obs_arena", "label": "Großbaum-Arena", "x": 80, "y": 80, "types": ["Käfer", "Pflanze", "Gestein", "Kampf"], "method": "Oberwelt", "cond": "🪓 Axantor-Arena"},
                ],
            },
            {
                "id": "pla_crimson",
                "label": "2. Rotes Sumpfland",
                "source": "biome",
                "home_dex_key": "legends_arceus",
                "pins": [
                    {"id": "pla_cri_camp", "label": "Sumpflager", "x": 37, "y": 15, "types": ["Normal", "Käfer", "Pflanze"], "method": "Oberwelt", "cond": "🌤️ Eingangslager"},
                    {"id": "pla_cri_golden", "label": "Goldfelder", "x": 45, "y": 33, "types": ["Pflanze", "Normal", "Boden", "Feuer"], "method": "Oberwelt", "cond": "🌾 Hohes Gras"},
                    {"id": "pla_cri_mire", "label": "Sumpfmoor", "x": 29, "y": 59, "types": ["Gift", "Boden", "Wasser", "Käfer"], "method": "Oberwelt / Auflauf", "cond": "🌫️ Nebel · 🌙 Geist nachts"},
                    {"id": "pla_cri_ruins", "label": "Trostu-Ruinen", "x": 51, "y": 55, "types": ["Geist", "Psycho", "Unlicht", "Gestein"], "method": "Oberwelt", "cond": "🌙 Nur nachts (Geist)"},
                    {"id": "pla_cri_scarlet", "label": "Scharlachmoor", "x": 47, "y": 71, "types": ["Boden", "Gift", "Kampf", "Unlicht"], "method": "Oberwelt", "cond": "👑 Alpha-Hippoterus"},
                    {"id": "pla_cri_arena", "label": "Brava-Arena", "x": 62, "y": 85, "types": ["Pflanze", "Kampf", "Boden"], "method": "Oberwelt / Auflauf", "cond": "🌀 Raum-Zeit-Verzerrungen"},
                    {"id": "pla_cri_holm", "label": "Holm der Prüfungen", "x": 80, "y": 72, "types": ["Drache", "Stahl", "Boden", "Wasser"], "method": "Oberwelt", "cond": "👑 Alpha-Viscogon"},
                    {"id": "pla_cri_valor", "label": "See der Kühnheit", "x": 73, "y": 28, "types": ["Wasser", "Psycho", "Drache", "Fee"], "method": "Oberwelt / Surfen", "cond": "💧 Höhle & See-Insel"},
                ],
            },
            {
                "id": "pla_cobalt",
                "label": "3. Kobalt-Küstenland",
                "source": "biome",
                "home_dex_key": "legends_arceus",
                "pins": [
                    {"id": "pla_cob_camp", "label": "Strandlager", "x": 23, "y": 42, "types": ["Normal", "Flug", "Wasser"], "method": "Oberwelt", "cond": "🏖️ Eingangslager"},
                    {"id": "pla_cob_crossing", "label": "Übergangsküste", "x": 24, "y": 60, "types": ["Wasser", "Flug", "Elektro"], "method": "Oberwelt", "cond": "🌊 Küste & Wasser"},
                    {"id": "pla_cob_ginkgo", "label": "Ginkgo-Strand", "x": 38, "y": 82, "types": ["Wasser", "Käfer", "Flug", "Boden"], "method": "Oberwelt", "cond": "🐚 Strand-Spawns"},
                    {"id": "pla_cob_sandshand", "label": "Sandhand", "x": 83, "y": 78, "types": ["Wasser", "Geist", "Eis", "Unlicht"], "method": "Oberwelt", "cond": "🌙 Nachts · Zwirrklop"},
                    {"id": "pla_cob_veilstone", "label": "Schleiede-Kap", "x": 66, "y": 38, "types": ["Geist", "Unlicht", "Feuer", "Flug"], "method": "Oberwelt", "cond": "🌙 Nachts Geister-Spawns"},
                    {"id": "pla_cob_windbreak", "label": "Windbruch-Strand", "x": 22, "y": 24, "types": ["Feuer", "Elektro", "Gestein", "Kampf"], "method": "Oberwelt", "cond": "🔥 Hisui-Fukano"},
                    {"id": "pla_cob_seagrass", "label": "Seegras-Bucht", "x": 54, "y": 60, "types": ["Wasser", "Gift", "Eis", "Drache"], "method": "Surfen", "cond": "🌊 Offenes Meer"},
                    {"id": "pla_cob_firespit", "label": "Feuerspei-Insel", "x": 84, "y": 18, "types": ["Feuer", "Gestein", "Boden"], "method": "Oberwelt", "cond": "🔥 Vulkan-Insel · 👑 Alphas"},
                ],
            },
            {
                "id": "pla_coronet",
                "label": "4. Kraterberg-Hochland",
                "source": "biome",
                "home_dex_key": "legends_arceus",
                "pins": [
                    {"id": "pla_cor_camp", "label": "Hochlandlager", "x": 83, "y": 72, "types": ["Normal", "Flug", "Gestein"], "method": "Oberwelt", "cond": "🌤️ Basislager"},
                    {"id": "pla_cor_wayward", "label": "Irrwald-Höhle", "x": 70, "y": 76, "types": ["Geist", "Gift", "Gestein", "Unlicht"], "method": "Höhle", "cond": "🦇 Höhlen-Spawns"},
                    {"id": "pla_cor_quarry", "label": "Uralter Steinbruch", "x": 53, "y": 81, "types": ["Gestein", "Stahl", "Boden", "Kampf"], "method": "Oberwelt / Erz", "cond": "⛏️ Erzbrocken & Höhlen"},
                    {"id": "pla_cor_primeval", "label": "Urzeit-Höhle", "x": 31, "y": 80, "types": ["Boden", "Stahl", "Gestein", "Psycho"], "method": "Höhle", "cond": "💎 Kristall-Höhle"},
                    {"id": "pla_cor_celestica", "label": "Elyses-Ruinen", "x": 47, "y": 54, "types": ["Psycho", "Geist", "Elektro", "Stahl"], "method": "Oberwelt", "cond": "🌀 Raum-Zeit-Verzerrungen"},
                    {"id": "pla_cor_springs", "label": "Felsquelle", "x": 68, "y": 49, "types": ["Fee", "Geist", "Gift", "Wasser"], "method": "Oberwelt", "cond": "🌙 Nachts · 👑 Alpha-Spawns"},
                    {"id": "pla_cor_moonview", "label": "Mondschein-Arena", "x": 15, "y": 42, "types": ["Elektro", "Kampf", "Gestein", "Drache"], "method": "Oberwelt", "cond": "⚡ Lektrobal-Arena"},
                    {"id": "pla_cor_temple", "label": "Sinnoh-Tempel", "x": 22, "y": 16, "types": ["Drache", "Psycho", "Elektro", "Legendär"], "method": "Oberwelt / Statisch", "cond": "🏔️ Kraterberg-Gipfel"},
                ],
            },
            {
                "id": "pla_alabaster",
                "label": "5. Weißes Frostland",
                "source": "biome",
                "home_dex_key": "legends_arceus",
                "pins": [
                    {"id": "pla_ala_camp", "label": "Frostlager", "x": 23, "y": 79, "types": ["Eis", "Normal", "Flug"], "method": "Oberwelt", "cond": "❄️ Basislager"},
                    {"id": "pla_ala_wastes", "label": "Knochenöde", "x": 35, "y": 68, "types": ["Eis", "Geist", "Unlicht"], "method": "Oberwelt / Auflauf", "cond": "❄️ Schneesturm · Hisui-Zorua!"},
                    {"id": "pla_ala_avalanche", "label": "Lawinenhänge", "x": 54, "y": 78, "types": ["Eis", "Drache", "Kampf", "Gestein"], "method": "Oberwelt", "cond": "👑 Alpha-Knakrack"},
                    {"id": "pla_ala_heart", "label": "Herzensfels", "x": 45, "y": 51, "types": ["Eis", "Psycho", "Fee", "Geist"], "method": "Oberwelt", "cond": "❄️ Eishöhlen"},
                    {"id": "pla_ala_arena", "label": "Eisberg-Arena", "x": 79, "y": 42, "types": ["Eis", "Gestein", "Stahl"], "method": "Oberwelt", "cond": "🧊 Arktilas-Arena"},
                    {"id": "pla_ala_glacier", "label": "Gletscher-Terrasse", "x": 25, "y": 45, "types": ["Eis", "Elektro", "Stahl", "Unlicht"], "method": "Oberwelt", "cond": "🌀 Verzerrungen"},
                    {"id": "pla_ala_acuity", "label": "See der Stärke", "x": 48, "y": 16, "types": ["Eis", "Psycho", "Wasser", "Stahl"], "method": "Oberwelt", "cond": "❄️ Dauerfrost"},
                    {"id": "pla_ala_temple", "label": "Blizzach-Tempel", "x": 68, "y": 10, "types": ["Drache", "Eis", "Kampf", "Stahl", "Legendär"], "method": "Oberwelt / Statisch", "cond": "🔒 Regigigas · Tempel"},
                ],
            },
        ],
    },
    {
        "id": "swsh",
        "label": "Schwert / Schild (+ DLCs)",
        "accent": "#06b6d4",
        "maps": [
            {
                "id": "swsh_galar",
                "label": "Galar (Naturzone & Routen)",
                "source": "pokeapi",
                "bucket": "swsh_galar",
                "pins": [
                    {"id": "slumbering-weald", "label": "Schlummerwald", "x": 29, "y": 95},
                    {"id": "galar-route-1", "label": "Route 1", "x": 50, "y": 93},
                    {"id": "galar-route-2", "label": "Route 2", "x": 58, "y": 87},
                    {"id": "rolling-fields", "label": "Wonnewiesen", "x": 44, "y": 81},
                    {"id": "dappled-grove", "label": "Wipfelscheinwald", "x": 35, "y": 79},
                    {"id": "watchtower-ruins", "label": "Wachturmruine", "x": 35, "y": 75},
                    {"id": "west-lake-axewell", "label": "Milza-See (West)", "x": 41, "y": 74},
                    {"id": "axews-eye", "label": "Milza-See (Auge)", "x": 48, "y": 75},
                    {"id": "east-lake-axewell", "label": "Milza-See (Ost)", "x": 56, "y": 73},
                    {"id": "south-lake-miloch", "label": "Milotic-See (Süd)", "x": 58, "y": 78},
                    {"id": "north-lake-miloch", "label": "Milotic-See (Nord)", "x": 59, "y": 70},
                    {"id": "giants-seat", "label": "Sitz des Giganten", "x": 64, "y": 75},
                    {"id": "galar-route-3", "label": "Route 3", "x": 26, "y": 65},
                    {"id": "galar-mine", "label": "Galar-Mine", "x": 18, "y": 63},
                    {"id": "galar-route-4", "label": "Route 4", "x": 19, "y": 59},
                    {"id": "galar-route-5", "label": "Route 5", "x": 38, "y": 58},
                    {"id": "galar-mine-no-2", "label": "Galar-Mine 2", "x": 72, "y": 62},
                    {"id": "motostoke-outskirts", "label": "Engine-Ortsrand", "x": 64, "y": 65},
                    {"id": "motostoke-riverbank", "label": "Engine-Flussufer", "x": 52, "y": 62},
                    {"id": "bridge-field", "label": "Brückental", "x": 49, "y": 57},
                    {"id": "stony-wilderness", "label": "Megalithen-Ebene", "x": 56, "y": 54},
                    {"id": "dusty-bowl", "label": "Sandsturmkessel", "x": 41, "y": 54},
                    {"id": "giants-mirror", "label": "Spiegel des Giganten", "x": 50, "y": 51},
                    {"id": "hammerlocke-hills", "label": "Claw-Plateau", "x": 55, "y": 48},
                    {"id": "giants-cap", "label": "Hut des Giganten", "x": 45, "y": 47},
                    {"id": "lake-of-outrage", "label": "Wutanfall-See", "x": 37, "y": 49},
                    {"id": "galar-route-6", "label": "Route 6", "x": 28, "y": 47},
                    {"id": "glimwood-tangle", "label": "Wirrschein-Wald", "x": 23, "y": 38},
                    {"id": "galar-route-7", "label": "Route 7", "x": 66, "y": 49},
                    {"id": "galar-route-8", "label": "Route 8", "x": 69, "y": 43},
                    {"id": "galar-route-9", "label": "Route 9", "x": 85, "y": 44},
                    {"id": "galar-route-10", "label": "Route 10", "x": 49, "y": 32},
                ],
            },
            {
                "id": "swsh_ioa",
                "label": "Insel der Rüstung (DLC 1)",
                "source": "pokeapi",
                "bucket": "swsh_ioa",
                "pins": [
                    {"id": "fields-of-honor", "label": "Grußgefilde", "x": 54, "y": 64},
                    {"id": "soothing-wetlands", "label": "Balsamsumpf", "x": 63, "y": 49},
                    {"id": "forest-of-focus", "label": "Fokusforst", "x": 46, "y": 48},
                    {"id": "challenge-beach", "label": "Strand der Prüfung", "x": 34, "y": 51},
                    {"id": "brawlers-cave", "label": "Kämpfergrotte", "x": 42, "y": 57},
                    {"id": "challenge-road", "label": "Pfad der Prüfung", "x": 50, "y": 31},
                    {"id": "courageous-cavern", "label": "Tapferkeitshöhle", "x": 57, "y": 29},
                    {"id": "training-lowlands", "label": "Fleißebene", "x": 53, "y": 40},
                    {"id": "warm-up-tunnel", "label": "Aufwärmtunnel", "x": 64, "y": 38},
                    {"id": "potbottom-desert", "label": "Wüstensenke", "x": 58, "y": 24},
                    {"id": "loop-lagoon", "label": "Ringbucht", "x": 36, "y": 66},
                    {"id": "workout-sea", "label": "Fitnessmeer", "x": 22, "y": 56},
                    {"id": "stepping-stone-sea", "label": "Inselkettenmeer", "x": 28, "y": 31},
                    {"id": "insular-sea", "label": "Fernarchipel", "x": 44, "y": 21},
                    {"id": "honeycalm-sea", "label": "Wabenmeer", "x": 65, "y": 74},
                    {"id": "honeycalm-island", "label": "Wabeninsel", "x": 74, "y": 64},
                ],
            },
            {
                "id": "swsh_ct",
                "label": "Schneelande der Krone (DLC 2)",
                "source": "pokeapi",
                "bucket": "swsh_ct",
                "pins": [
                    {"id": "slippery-slope", "label": "Schlitterfeld", "x": 25, "y": 36},
                    {"id": "max-lair", "label": "Dyna-Riesennest", "x": 34, "y": 29},
                    {"id": "frostpoint-field", "label": "Frostfeld", "x": 29, "y": 47},
                    {"id": "giants-bed", "label": "Bett des Giganten", "x": 47, "y": 54},
                    {"id": "old-cemetery", "label": "Uralter Friedhof", "x": 46, "y": 62},
                    {"id": "snowslide-slope", "label": "Schneeschlucht", "x": 50, "y": 37},
                    {"id": "path-to-the-peak", "label": "Schneegipfelpfad", "x": 55, "y": 24},
                    {"id": "crown-shrine", "label": "Kronentempel", "x": 49, "y": 11},
                    {"id": "giants-foot", "label": "Sohle des Giganten", "x": 66, "y": 41},
                    {"id": "roaring-sea-caves", "label": "Rauschende Höhlen", "x": 65, "y": 54},
                    {"id": "three-point-pass", "label": "Dreiwegpass", "x": 73, "y": 52},
                    {"id": "frigid-sea", "label": "Schollenmeer", "x": 85, "y": 45},
                    {"id": "ballimere-lake", "label": "Ballsee-Ufer", "x": 50, "y": 79},
                    {"id": "dyna-tree-hill", "label": "Hügel des Dyna-Baums", "x": 50, "y": 85},
                    {"id": "lakeside-cave", "label": "Ballsee-Höhle", "x": 64, "y": 72},
                    {"id": "galar-iron-ruins", "label": "Eisen-Ruinen", "x": 55, "y": 41},
                ],
            },
        ],
    },
    {
        "id": "bdsp",
        "label": "Strahlender Diamant / Leuchtende Perle",
        "accent": "#a855f7",
        "maps": [
            {
                "id": "bdsp_sinnoh",
                "label": "Sinnoh (Oberwelt)",
                "source": "pokeapi",
                "bucket": "bdsp",
                "pins": [
                    {"id": "lake-verity", "label": "See der Wahrheit", "x": 23.5, "y": 80.5},
                    {"id": "sinnoh-route-201", "label": "Route 201", "x": 27.5, "y": 83.5},
                    {"id": "sinnoh-route-202", "label": "Route 202", "x": 30.5, "y": 77.0},
                    {"id": "sinnoh-route-203", "label": "Route 203", "x": 34.5, "y": 72.5},
                    {"id": "oreburgh-mine", "label": "Erzelingen-Mine", "x": 39.0, "y": 75.0},
                    {"id": "sinnoh-route-204", "label": "Route 204", "x": 30.5, "y": 65.5},
                    {"id": "sinnoh-route-205", "label": "Route 205", "x": 33.5, "y": 60.0},
                    {"id": "valley-windworks", "label": "Windkraftwerk", "x": 36.0, "y": 61.0},
                    {"id": "fuego-ironworks", "label": "Feurio-Hütte", "x": 31.5, "y": 53.5},
                    {"id": "eterna-forest", "label": "Ewigwald", "x": 34.0, "y": 49.5},
                    {"id": "old-chateau", "label": "Alte Villa", "x": 36.5, "y": 48.0},
                    {"id": "sinnoh-route-206", "label": "Route 206", "x": 39.5, "y": 58.0},
                    {"id": "wayward-cave", "label": "Bizarre Höhle", "x": 41.2, "y": 55.5},
                    {"id": "sinnoh-route-207", "label": "Route 207", "x": 40.5, "y": 67.0},
                    {"id": "sinnoh-route-208", "label": "Route 208", "x": 45.0, "y": 67.0},
                    {"id": "mt-coronet", "label": "Kraterberg", "x": 44.0, "y": 56.5},
                    {"id": "sinnoh-route-211", "label": "Route 211", "x": 43.5, "y": 49.0},
                    {"id": "sinnoh-route-209", "label": "Route 209", "x": 53.5, "y": 67.0},
                    {"id": "lost-tower", "label": "Turm der Ruhenden", "x": 55.5, "y": 64.0},
                    {"id": "sinnoh-route-210", "label": "Route 210", "x": 56.5, "y": 54.0},
                    {"id": "sinnoh-route-215", "label": "Route 215", "x": 60.0, "y": 54.0},
                    {"id": "sinnoh-route-214", "label": "Route 214", "x": 67.5, "y": 62.0},
                    {"id": "lake-valor", "label": "See der Kühnheit", "x": 65.5, "y": 70.0},
                    {"id": "sendoff-spring", "label": "Scheidequelle", "x": 71.0, "y": 65.5},
                    {"id": "sinnoh-route-213", "label": "Route 213", "x": 66.0, "y": 81.0},
                    {"id": "great-marsh", "label": "Großmoor", "x": 61.5, "y": 81.5},
                    {"id": "sinnoh-route-212", "label": "Route 212", "x": 50.5, "y": 81.5},
                    {"id": "trophy-garden", "label": "Pokémon-Landgut", "x": 49.5, "y": 74.5},
                    {"id": "sinnoh-route-218", "label": "Route 218", "x": 25.5, "y": 72.5},
                    {"id": "iron-island", "label": "Eiseninsel", "x": 27.0, "y": 44.5},
                    {"id": "sinnoh-route-216", "label": "Route 216", "x": 42.0, "y": 34.0},
                    {"id": "sinnoh-route-217", "label": "Route 217", "x": 39.5, "y": 24.0},
                    {"id": "lake-acuity", "label": "See der Stärke", "x": 39.5, "y": 11.5},
                    {"id": "snowpoint-temple", "label": "Blizzach-Tempel", "x": 43.5, "y": 9.0},
                    {"id": "sinnoh-route-222", "label": "Route 222", "x": 72.0, "y": 74.0},
                    {"id": "sinnoh-victory-road", "label": "Siegesstraße", "x": 75.0, "y": 52.0},
                    {"id": "sinnoh-route-225", "label": "Route 225", "x": 60.0, "y": 33.0},
                    {"id": "stark-mountain", "label": "Kahlberg", "x": 67.0, "y": 17.0},
                    {"id": "sinnoh-route-228", "label": "Route 228", "x": 69.0, "y": 34.0},
                ],
            },
            {
                "id": "bdsp_underground",
                "label": "Untergrundhöhlen",
                "source": "biome",
                "home_dex_key": "bdsp_all",
                "pins": [
                    {"id": "ug_spacious", "label": "Weitläufige Höhle", "x": 23, "y": 35, "types": ["Normal", "Kampf", "Flug"], "method": "Untergrund", "cond": "💎 Digda-Bonus (40/40)"},
                    {"id": "ug_grass", "label": "Graslandhöhle", "x": 33, "y": 50, "types": ["Pflanze", "Käfer", "Gift"], "method": "Untergrund", "cond": "💎 Pflanzen-Statuen erhöhen Rate"},
                    {"id": "ug_sunlit", "label": "Sonnenschein-Höhle", "x": 39, "y": 44, "types": ["Pflanze", "Feuer", "Käfer", "Flug"], "method": "Untergrund", "cond": "☀️ Starter-Spawns"},
                    {"id": "ug_volcano", "label": "Vulkanhöhle", "x": 59, "y": 66, "types": ["Feuer", "Boden", "Gestein"], "method": "Untergrund", "cond": "🔥 Hundemon, Magby & Starter"},
                    {"id": "ug_sand", "label": "Sand-Grotte", "x": 69, "y": 22, "types": ["Boden", "Gestein", "Stahl", "Kampf"], "method": "Untergrund", "cond": "🏜️ Nordost-Sektor"},
                    {"id": "ug_fountain", "label": "Quellhöhle", "x": 25, "y": 76, "types": ["Wasser", "Elektro", "Fee"], "method": "Untergrund", "cond": "💧 Wasser- & Elektro-Spawns"},
                    {"id": "ug_swamp", "label": "Sumpf-Höhle", "x": 79, "y": 72, "types": ["Gift", "Wasser", "Käfer", "Pflanze"], "method": "Untergrund", "cond": "🌿 Südost-Sektor"},
                    {"id": "ug_dazzling", "label": "Glitzergrotte", "x": 81, "y": 58, "types": ["Psycho", "Geist", "Unlicht", "Drache"], "method": "Untergrund", "cond": "✨ Trasla, Nebulak & Kaumalat"},
                    {"id": "ug_stargleam", "label": "Sternenlicht-Höhle", "x": 49, "y": 86, "types": ["Psycho", "Fee", "Unlicht", "Geist"], "method": "Untergrund", "cond": "🌟 Seltene Kristall-Spawns"},
                    {"id": "ug_frost", "label": "Frosthöhle", "x": 42, "y": 22, "types": ["Eis", "Stahl"], "method": "Untergrund", "cond": "❄️ Quiekel, Sniebel & Stollunior"},
                ],
            },
        ],
    },
    {
        "id": "lets_go",
        "label": "Let's Go, Pikachu! / Evoli!",
        "accent": "#facc15",
        "maps": [
            {
                "id": "lgpe_kanto",
                "label": "Kanto (Oberwelt)",
                "source": "pokeapi",
                "bucket": "lets_go",
                "pins": [
                    {"id": "kanto-route-1", "label": "Route 1", "x": 14, "y": 59},
                    {"id": "kanto-route-2", "label": "Route 2", "x": 14, "y": 43},
                    {"id": "viridian-forest", "label": "Vertania-Wald", "x": 14, "y": 34},
                    {"id": "kanto-route-3", "label": "Route 3", "x": 21, "y": 22},
                    {"id": "mt-moon", "label": "Mondberg", "x": 27, "y": 17},
                    {"id": "kanto-route-4", "label": "Route 4", "x": 33, "y": 17},
                    {"id": "cerulean-cave", "label": "Azuria-Höhle", "x": 36, "y": 15},
                    {"id": "kanto-route-24", "label": "Route 24", "x": 39, "y": 11},
                    {"id": "kanto-route-25", "label": "Route 25", "x": 45, "y": 7},
                    {"id": "kanto-route-5", "label": "Route 5", "x": 39, "y": 26},
                    {"id": "kanto-route-6", "label": "Route 6", "x": 39, "y": 44},
                    {"id": "kanto-route-7", "label": "Route 7", "x": 34, "y": 34},
                    {"id": "kanto-route-8", "label": "Route 8", "x": 45, "y": 34},
                    {"id": "kanto-route-9", "label": "Route 9", "x": 46, "y": 17},
                    {"id": "rock-tunnel", "label": "Felstunnel", "x": 51, "y": 22},
                    {"id": "kanto-power-plant", "label": "Kraftwerk", "x": 55, "y": 27},
                    {"id": "kanto-route-10", "label": "Route 10", "x": 51, "y": 29},
                    {"id": "pokemon-tower", "label": "Pokémon-Turm", "x": 51, "y": 35},
                    {"id": "kanto-route-11", "label": "Route 11", "x": 46, "y": 55},
                    {"id": "digletts-cave", "label": "Digda-Höhle", "x": 43, "y": 53},
                    {"id": "kanto-route-12", "label": "Route 12", "x": 51, "y": 51},
                    {"id": "kanto-route-13", "label": "Route 13", "x": 49, "y": 69},
                    {"id": "kanto-route-14", "label": "Route 14", "x": 44, "y": 73},
                    {"id": "kanto-route-15", "label": "Route 15", "x": 40, "y": 77},
                    {"id": "kanto-route-16", "label": "Route 16", "x": 24, "y": 34},
                    {"id": "kanto-route-17", "label": "Route 17 (Radweg)", "x": 20, "y": 56},
                    {"id": "kanto-route-18", "label": "Route 18", "x": 25, "y": 77},
                    {"id": "kanto-sea-route-19", "label": "Route 19", "x": 32, "y": 85},
                    {"id": "seafoam-islands", "label": "Seeschauminseln", "x": 23, "y": 89},
                    {"id": "pokemon-mansion", "label": "Pokémon-Villa", "x": 14, "y": 88},
                    {"id": "kanto-sea-route-21", "label": "Route 21", "x": 14, "y": 78},
                    {"id": "kanto-route-22", "label": "Route 22", "x": 10, "y": 50},
                    {"id": "kanto-route-23", "label": "Route 23", "x": 8, "y": 36},
                    {"id": "kanto-victory-road-1", "label": "Siegesstraße", "x": 8, "y": 27},
                ],
            },
        ],
    },
    {
        "id": "frlg",
        "label": "Feuerrot / Blattgrün (Switch-Neuauflage)",
        "accent": "#f43f5e",
        "maps": [
            {
                "id": "frlg_kanto",
                "label": "Kanto",
                "source": "pokeapi",
                "bucket": "frlg",
                "pins": [
                    {"id": "kanto-route-1", "label": "Route 1", "x": 23, "y": 66},
                    {"id": "kanto-route-2", "label": "Route 2", "x": 23, "y": 52},
                    {"id": "viridian-forest", "label": "Vertania-Wald", "x": 23, "y": 44},
                    {"id": "kanto-route-3", "label": "Route 3", "x": 32, "y": 36},
                    {"id": "mt-moon", "label": "Mondberg", "x": 44, "y": 31},
                    {"id": "kanto-route-4", "label": "Route 4", "x": 54, "y": 31},
                    {"id": "cerulean-cave", "label": "Azuria-Höhle", "x": 63, "y": 30},
                    {"id": "kanto-route-24", "label": "Route 24", "x": 64, "y": 22},
                    {"id": "kanto-route-25", "label": "Route 25", "x": 71, "y": 19},
                    {"id": "kanto-route-5", "label": "Route 5", "x": 64, "y": 40},
                    {"id": "kanto-route-6", "label": "Route 6", "x": 64, "y": 56},
                    {"id": "kanto-route-7", "label": "Route 7", "x": 58, "y": 48},
                    {"id": "kanto-route-8", "label": "Route 8", "x": 73, "y": 48},
                    {"id": "kanto-route-9", "label": "Route 9", "x": 73, "y": 31},
                    {"id": "rock-tunnel", "label": "Felstunnel", "x": 81, "y": 31},
                    {"id": "kanto-power-plant", "label": "Kraftwerk", "x": 81, "y": 37},
                    {"id": "kanto-route-10", "label": "Route 10", "x": 81, "y": 42},
                    {"id": "pokemon-tower", "label": "Pokémon-Turm", "x": 81, "y": 48},
                    {"id": "digletts-cave", "label": "Digda-Höhle", "x": 68, "y": 64},
                    {"id": "kanto-route-11", "label": "Route 11", "x": 74, "y": 64},
                    {"id": "kanto-route-12", "label": "Route 12", "x": 81, "y": 60},
                    {"id": "kanto-route-13", "label": "Route 13", "x": 76, "y": 75},
                    {"id": "kanto-route-14", "label": "Route 14", "x": 69, "y": 78},
                    {"id": "kanto-route-15", "label": "Route 15", "x": 63, "y": 80},
                    {"id": "kanto-safari-zone", "label": "Safari-Zone", "x": 56, "y": 80},
                    {"id": "kanto-route-16", "label": "Route 16", "x": 42, "y": 48},
                    {"id": "kanto-route-17", "label": "Route 17 (Radweg)", "x": 35, "y": 66},
                    {"id": "kanto-route-18", "label": "Route 18", "x": 45, "y": 80},
                    {"id": "kanto-sea-route-19", "label": "Route 19", "x": 56, "y": 89},
                    {"id": "seafoam-islands", "label": "Seeschauminseln", "x": 40, "y": 91},
                    {"id": "pokemon-mansion", "label": "Pokémon-Villa", "x": 23, "y": 91},
                    {"id": "kanto-sea-route-21", "label": "Route 21", "x": 23, "y": 83},
                    {"id": "kanto-route-22", "label": "Route 22", "x": 18, "y": 58},
                    {"id": "kanto-route-23", "label": "Route 23", "x": 15, "y": 47},
                    {"id": "kanto-victory-road-2", "label": "Siegesstraße", "x": 15, "y": 36},
                ],
            },
            {
                "id": "frlg_sevii",
                "label": "Sevii-Inseln",
                "source": "pokeapi",
                "bucket": "frlg",
                "pins": [
                    {"id": "mt-ember", "label": "Glutberg (Eiland 1)", "x": 23, "y": 8},
                    {"id": "kindle-road", "label": "Glühweg (Eiland 1)", "x": 22, "y": 15},
                    {"id": "one-island", "label": "Eiland Eins", "x": 20, "y": 20},
                    {"id": "treasure-beach", "label": "Schatzgestade (1)", "x": 19, "y": 25},
                    {"id": "cape-brink", "label": "Kap Kante (Eiland 2)", "x": 50, "y": 21},
                    {"id": "bond-bridge", "label": "Bundbrücke (3)", "x": 71, "y": 26},
                    {"id": "berry-forest", "label": "Beerenforst (Eiland 3)", "x": 66, "y": 25},
                    {"id": "icefall-cave", "label": "Eiskaskadenhöhle (4)", "x": 24, "y": 41},
                    {"id": "water-labyrinth", "label": "Wasserirrgarten (5)", "x": 74, "y": 49},
                    {"id": "resort-gorgeous", "label": "Ferienparadies (5)", "x": 83, "y": 49},
                    {"id": "five-isle-meadow", "label": "Eiland 5-Weide", "x": 79, "y": 54},
                    {"id": "memorial-pillar", "label": "Gedenksäule (5)", "x": 82, "y": 58},
                    {"id": "pattern-bush", "label": "Musterbuschwald (6)", "x": 66, "y": 73},
                    {"id": "water-path", "label": "Wasserweg (6)", "x": 71, "y": 76},
                    {"id": "ruin-valley", "label": "Ruinental (Eiland 6)", "x": 66, "y": 81},
                    {"id": "sevault-canyon", "label": "7-Schatzschlucht (7)", "x": 27, "y": 82},
                    {"id": "tanoby-ruins", "label": "Tanibo-Ruinen (7)", "x": 32, "y": 90},
                ],
            },
        ],
    },
    {
        "id": "za",
        "label": "Pokémon-Legenden: Z-A",
        "accent": "#10b981",
        "maps": [
            {
                "id": "za_lumiose",
                "label": "Illumina City (Wildzonen)",
                "source": "biome",
                "home_dex_key": "legends_za",
                "pins": [
                    {"id": "za_plaza", "label": "Prismaturm / Zentrum", "x": 50, "y": 50, "types": ["Elektro", "Stahl", "Psycho", "Legendär"], "method": "Wildzone Zentrum", "cond": "⚡ Mega-Energie-Zone"},
                    {"id": "za_north", "label": "Nord-Park Wildzone", "x": 56, "y": 17, "types": ["Drache", "Eis", "Flug", "Fee"], "method": "Oberwelt (Wildzone)", "cond": "🌤️ Dächer & Parks"},
                    {"id": "za_ne", "label": "Nordost-Wildzone", "x": 81, "y": 31, "types": ["Elektro", "Stahl", "Feuer", "Flug"], "method": "Oberwelt (Wildzone)", "cond": "🏙️ Hochhaus-Terrassen"},
                    {"id": "za_east", "label": "Ost-Plaza Wildzone", "x": 72, "y": 42, "types": ["Geist", "Unlicht", "Gift"], "method": "Oberwelt (Wildzone)", "cond": "🌙 Nachts besonders aktiv"},
                    {"id": "za_se", "label": "Südost-See Wildzone", "x": 63, "y": 66, "types": ["Pflanze", "Käfer", "Fee", "Normal"], "method": "Oberwelt (Wildzone)", "cond": "🌸 Gärten & Plazas"},
                    {"id": "za_south", "label": "Süd-Park Wildzone", "x": 42, "y": 84, "types": ["Normal", "Pflanze", "Käfer", "Feuer"], "method": "Oberwelt (Wildzone)", "cond": "☀️ Promenaden & Cafés"},
                    {"id": "za_sw", "label": "Südwest-Plaza Wildzone", "x": 36, "y": 67, "types": ["Kampf", "Gestein", "Boden", "Feuer"], "method": "Oberwelt (Wildzone)", "cond": "🏗️ Baustellen-Sektor"},
                    {"id": "za_west", "label": "West-Kanal Wildzone", "x": 28, "y": 43, "types": ["Wasser", "Boden", "Gestein", "Kampf"], "method": "Oberwelt (Wildzone)", "cond": "🌊 Kanäle & Ufer"},
                    {"id": "za_nw", "label": "Nord-Plaza Wildzone", "x": 50, "y": 27, "types": ["Psycho", "Fee", "Geist", "Eis"], "method": "Oberwelt (Wildzone)", "cond": "🏛️ Museums-Viertel"},
                    {"id": "za_underground", "label": "Illumina-Kanäle", "x": 75, "y": 57, "types": ["Geist", "Unlicht", "Gift", "Boden"], "method": "Untergrund", "cond": "🕳️ Kanalsystem"},
                ],
            },
            {
                "id": "za_hyperspace",
                "label": "Hyperspace (DLC)",
                "source": "biome",
                "is_hyperspace": True,
                "home_dex_key": "legends_za_dlc",
                "pins": [
                    {"id": "za_hs_core", "label": "Dimensions-Riss: Anomalie-Kern", "desc": "Psycho · Geist · Drache · Legendäre Boss-Risse", "accent": "#a855f7", "x": 50, "y": 50, "types": ["Psycho", "Geist", "Drache", "Legendär"], "method": "Hyperspace-Riss", "cond": "🌀 Dimensions-Anomalie"},
                    {"id": "za_hs_west", "label": "Dimensions-Riss: Elementar-Sektor", "desc": "Feuer · Wasser · Pflanze · Elektro · Starter-Risse", "accent": "#38bdf8", "x": 28, "y": 48, "types": ["Feuer", "Wasser", "Pflanze", "Elektro"], "method": "Hyperspace-Riss", "cond": "✨ Wechselnde Taschen-Dimension"},
                    {"id": "za_hs_east", "label": "Dimensions-Riss: Mega- & Spezial-Sektor", "desc": "Stahl · Fee · Kampf · Unlicht · Eis", "accent": "#10b981", "x": 72, "y": 52, "types": ["Stahl", "Fee", "Kampf", "Unlicht", "Eis"], "method": "Hyperspace-Riss", "cond": "⚡ Erhöhte Mega- & Alpha-Aktivität"},
                ],
            },
        ],
    },
]

HOME_MAP_GAME_BY_ID: dict[str, dict[str, Any]] = {g["id"]: g for g in HOME_MAP_GAMES}


def get_encounters_for_map_location(
    map_cfg: dict[str, Any],
    loc_id: str,
    catalog: list[dict[str, Any]],
) -> tuple[str, list[dict[str, Any]], list[tuple[str, str]]]:
    """
    Gibt `(ort_name, encounter_rows, alle_verfuegbaren_orte_dieser_map)` zurück.
    Jede Zeile: {dex_num, item, method_de, conditions, level_txt, chance_pct}
    """
    base_by_dex = {int(c["dex_num"]): c for c in catalog if c.get("form_category") == "Basis"}
    source = map_cfg.get("source", "pokeapi")

    if source == "pokeapi":
        bucket = map_cfg.get("bucket", "")
        b_map = _load_loc_encounters().get(bucket, {})
        all_locs = sorted(
            [(slug, info["name"]) for slug, info in b_map.items()],
            key=lambda x: x[1].lower(),
        )
        loc_info = b_map.get(loc_id)
        if not loc_info and b_map:
            first_slug = next(iter(b_map))
            loc_info = b_map[first_slug]
        if not loc_info:
            return loc_id, [], all_locs

        rows: list[dict[str, Any]] = []
        for r in loc_info.get("rows", []):
            it = base_by_dex.get(int(r["p"]))
            if not it:
                continue
            mn, mx = r.get("lv", [1, 1])
            lv_txt = f"Lv. {mn}" if mn == mx else f"Lv. {mn}–{mx}"
            m_de = METHOD_NAMES_DE.get(r["m"], r["m"].replace("-", " ").title())
            conds = format_conditions_de(r.get("c", ""))
            if r["m"] in ("only-one", "static") and "🔒 Einmalig" not in conds:
                conds.append("🔒 Einmalig")
            rows.append({
                "dex_num": int(r["p"]),
                "item": it,
                "method_de": m_de,
                "conditions": conds,
                "level_txt": lv_txt,
                "chance_pct": int(r.get("r", 0)),
            })
        rows.sort(key=lambda x: (-x["chance_pct"], x["dex_num"]))
        return loc_info["name"], rows, all_locs

    # Verified PokéWiki encounters for Karmesin / Purpur (Paldea, Kitakami, Tera-Kuppel)
    map_id = map_cfg.get("id", "")
    if map_id in ("sv_paldea", "sv_kitakami", "sv_blueberry"):
        pins = map_cfg.get("pins", [])
        all_locs = [(p["id"], p["label"]) for p in pins]
        pin = next((p for p in pins if p["id"] == loc_id), pins[0] if pins else None)
        if not pin:
            return loc_id, [], all_locs
        pin_id = pin["id"]
        target_codes = {"KA", "PU"} if map_id == "sv_paldea" else {"KAEX", "PUEX"}
        rows = []
        for dnum, it in sorted(base_by_dex.items()):
            main_raw, main_low, extra_low = _sv_pokewiki_locs_for_dex(dnum, target_codes)
            if not _sv_row_matches_pin(pin_id, main_low, extra_low):
                continue
            conds = [c.strip() for c in str(pin.get("cond", "")).split("·") if c.strip()]
            is_l = bool(it.get("is_legendary") or it.get("is_mythical"))
            if is_l and "🔒 Statisch / Einmalig" not in conds:
                conds.insert(0, "🔒 Statisch / Einmalig")
            rows.append({
                "dex_num": dnum,
                "item": it,
                "method_de": pin.get("method", "Oberwelt"),
                "conditions": conds,
                "level_txt": "Oberwelt" if not is_l else "Lv. 70",
                "chance_pct": 100 if is_l else 0,
            })
        rows.sort(key=lambda x: x["dex_num"])
        return pin["label"], rows, all_locs

    # Biome-based official Regional-Dex mapping (PLA, Z-A, BDSP Underground)
    pins = map_cfg.get("pins", [])
    all_locs = [(p["id"], p["label"]) for p in pins]
    pin = next((p for p in pins if p["id"] == loc_id), pins[0] if pins else None)
    if not pin:
        return loc_id, [], all_locs

    hd_key = map_cfg.get("home_dex_key", "")
    hd_map = _load_home_dex()
    pin_types = set(pin.get("types", []))
    want_paradox = "Paradox" in pin_types
    want_legendary = "Legendär" in pin_types

    rows = []
    for dnum, it in sorted(base_by_dex.items()):
        if hd_key == "bdsp_all":
            if dnum > 493:
                continue
        else:
            if hd_key not in hd_map.get(str(dnum), []):
                continue

        it_types = set(it.get("types_de", []))
        is_p = bool(it.get("is_paradox"))
        is_l = bool(it.get("is_legendary") or it.get("is_mythical"))

        if want_paradox:
            if not is_p:
                continue
        elif want_legendary and len(pin_types) == 1:
            if not is_l:
                continue
        else:
            if is_p:
                continue
            if is_l and not want_legendary:
                continue
            if not (it_types & pin_types):
                continue

        # Realistic biome encounter rate & condition hints
        if is_l:
            ch = 100
            conds = ["🔒 Statisch / Einmalig"]
            lv_txt = "Lv. 70"
        elif is_p:
            ch = 15
            conds = ["🌀 Zone Null · Oberwelt"]
            lv_txt = "Lv. 55–60"
        else:
            conds = [c.strip() for c in str(pin.get("cond", "")).split("·") if c.strip()]
            if "Geist" in it_types or "Unlicht" in it_types:
                if not any("nachts" in c.lower() for c in conds):
                    conds.append("🌙 Häufiger nachts")
            if "Wasser" in it_types:
                if not any("regen" in c.lower() or "wasser" in c.lower() for c in conds):
                    conds.append("🌧️ Bei Regen häufiger")
            ch = 25 if len(it_types & pin_types) >= 2 else 15
            lv_txt = "Oberwelt"

        rows.append({
            "dex_num": dnum,
            "item": it,
            "method_de": pin.get("method", "Oberwelt"),
            "conditions": conds,
            "level_txt": lv_txt,
            "chance_pct": ch,
        })

    rows.sort(key=lambda x: (-x["chance_pct"], x["dex_num"]))
    return pin["label"], rows, all_locs


def get_sv_locations_for_home_key(home_dex_key: str, item: dict[str, Any]) -> list[dict[str, Any]]:
    """
    Liefert für Karmesin/Purpur (+ DLCs) die verifizierten PokéWiki-Orte
    für ein bestimmtes Pokémon.
    """
    dex_num = int(item.get("dex_num", 0))
    if dex_num <= 0:
        return []
    target_codes = {"KA", "PU"} if home_dex_key == "scarlet_violet" else {"KAEX", "PUEX"}
    main_raw, main_low, extra_low = _sv_pokewiki_locs_for_dex(dex_num, target_codes)
    if not main_raw:
        return []

    sv_game = HOME_MAP_GAME_BY_ID.get("sv")
    if not sv_game:
        return []
    map_cfg = next((m for m in sv_game.get("maps", []) if m.get("home_dex_key") == home_dex_key), None)
    if not map_cfg:
        return []

    matches: list[dict[str, Any]] = []
    for pin in map_cfg.get("pins", []):
        if _sv_row_matches_pin(pin["id"], main_low, extra_low):
            matches.append({
                "area": pin["label"],
                "method": pin.get("method", "Oberwelt"),
                "level": "Oberwelt",
                "chance": 0,
                "cond": str(pin.get("cond", "")).strip(),
            })
    return matches
