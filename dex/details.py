"""
Pokédex-Detaildaten: Basis-Statuswerte, Fähigkeiten, 18×18 Typ-Effektivität
(Schwächen, Resistenzen, Immunitäten & STAB-Stärken) sowie gecachte Fundorte nach Spiel.
"""

from __future__ import annotations

import json
import ssl
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

import certifi

from dex.storage import ALL_TYPES_DE, DATA_DIR

DETAILS_PATH = DATA_DIR / "pokedex_details.json"
LOCATIONS_DE_PATH = DATA_DIR / "locations_de.json"
ENCOUNTERS_CACHE_PATH = DATA_DIR / "encounters_cache.json"
HOME_GAMES_DEX_PATH = DATA_DIR / "home_games_dex.json"
POKEWIKI_FUNDORTE_PATH = DATA_DIR / "pokewiki_fundorte.json"
SSL_CTX = ssl.create_default_context(cafile=certifi.where())

_LOCATIONS_DE_CACHE: dict[str, Any] | None = None
_HOME_GAMES_CACHE: dict[str, list[str]] | None = None
_POKEWIKI_FUNDORTE_CACHE: dict[str, list[dict[str, Any]]] | None = None

# Offizielle Pokémon HOME-kompatible Switch-Editionen (+ Feuerrot/Blattgrün Neuauflage)
HOME_GAME_META: list[dict[str, str]] = [
    {
        "key": "legends_za",
        "edition": "Pokémon-Legenden: Z-A",
        "area": "Illumina City (Wildzonen)",
        "method": "Oberwelt / Mega-Zonen",
        "accent": "#10b981",
    },
    {
        "key": "legends_za_dlc",
        "edition": "Pokémon-Legenden: Z-A (DLC)",
        "area": "Illumina City · Hyperspace",
        "method": "Oberwelt / Spezial-Spawns",
        "accent": "#34d399",
    },
    {
        "key": "scarlet_violet",
        "edition": "Karmesin / Purpur",
        "area": "Paldea (Regional-Dex)",
        "method": "Oberwelt / Massenauflauf & Sandwich",
        "accent": "#ef4444",
    },
    {
        "key": "sv_teal_mask",
        "edition": "Karmesin / Purpur: Die Türkisgrüne Maske",
        "area": "Kitakami-Provinz",
        "method": "Oberwelt / Massenauflauf & Sandwich",
        "accent": "#f97316",
    },
    {
        "key": "sv_indigo_disk",
        "edition": "Karmesin / Purpur: Die Indigoblaue Scheibe",
        "area": "Blaubeer-Akademie (Tera-Kuppel)",
        "method": "Oberwelt / Massenauflauf & Sandwich",
        "accent": "#3b82f6",
    },
    {
        "key": "legends_arceus",
        "edition": "Pokémon-Legenden: Arceus",
        "area": "Hisui-Region",
        "method": "Oberwelt / Massive Aufläufe (Shiny-Klingeln)",
        "accent": "#38bdf8",
    },
    {
        "key": "bdsp",
        "edition": "Strahlender Diamant / Leuchtende Perle",
        "area": "Sinnoh / Untergrundhöhlen",
        "method": "PokéRadar / Untergrund / Soft-Reset",
        "accent": "#a855f7",
    },
    {
        "key": "sword_shield",
        "edition": "Schwert / Schild",
        "area": "Galar / Naturzone",
        "method": "Oberwelt / Masuda / Dyna-Raids",
        "accent": "#06b6d4",
    },
    {
        "key": "swsh_isle_armor",
        "edition": "Schwert / Schild: Die Insel der Rüstung",
        "area": "Rüstungsinsel",
        "method": "Oberwelt / Dyna-Raids",
        "accent": "#22d3ee",
    },
    {
        "key": "swsh_crown_tundra",
        "edition": "Schwert / Schild: Die Schneelande der Krone",
        "area": "Kronen-Schneelande / Dyna-Riesennest",
        "method": "Oberwelt / Dynamax-Abenteuer (1:100)",
        "accent": "#67e8f9",
    },
    {
        "key": "lets_go",
        "edition": "Let's Go, Pikachu! / Evoli!",
        "area": "Kanto (Oberwelt)",
        "method": "Fangserie (31+) & Lockduft",
        "accent": "#facc15",
    },
    {
        "key": "frlg",
        "edition": "Feuerrot / Blattgrün (Switch-Neuauflage)",
        "area": "Kanto / Sevii-Inseln",
        "method": "Klassisch / Soft-Reset (1:8192)",
        "accent": "#f43f5e",
    },
]

HOME_COMPATIBLE_VERSION_TOKENS: tuple[str, ...] = (
    "Legenden: Z-A",
    "Karmesin",
    "Purpur",
    "Legenden: Arceus",
    "Strahlender Diamant",
    "Leuchtende Perle",
    "Schwert",
    "Schild",
    "Let's Go",
    "Feuerrot",
    "Blattgrün",
)


def is_home_compatible_edition(edition_name: str) -> bool:
    return any(tok in (edition_name or "") for tok in HOME_COMPATIBLE_VERSION_TOKENS)


def _load_home_games_dex() -> dict[str, list[str]]:
    global _HOME_GAMES_CACHE
    if _HOME_GAMES_CACHE is None:
        if HOME_GAMES_DEX_PATH.exists():
            try:
                raw = json.loads(HOME_GAMES_DEX_PATH.read_text(encoding="utf-8"))
                _HOME_GAMES_CACHE = raw if isinstance(raw, dict) else {}
            except (OSError, json.JSONDecodeError):
                _HOME_GAMES_CACHE = {}
        else:
            _HOME_GAMES_CACHE = {}
    return _HOME_GAMES_CACHE


def get_home_compatible_games(dex_num: int) -> list[dict[str, str]]:
    """Liefert alle offiziellen Pokémon-HOME-kompatiblen Switch-Editionen (+ FR/BG) für eine Dex-Nr."""
    keys = set(_load_home_games_dex().get(str(int(dex_num)), []))
    if 1 <= int(dex_num) <= 493:
        keys.add("bdsp")
    return [g for g in HOME_GAME_META if g["key"] in keys]

# Attacking type -> {Defending type: multiplier} (Gen 6–9 chart)
TYPE_CHART: dict[str, dict[str, float]] = {
    "Normal": {"Gestein": 0.5, "Geist": 0.0, "Stahl": 0.5},
    "Feuer": {"Feuer": 0.5, "Wasser": 0.5, "Pflanze": 2.0, "Eis": 2.0, "Käfer": 2.0, "Gestein": 0.5, "Drache": 0.5, "Stahl": 2.0},
    "Wasser": {"Feuer": 2.0, "Wasser": 0.5, "Pflanze": 0.5, "Boden": 2.0, "Gestein": 2.0, "Drache": 0.5},
    "Pflanze": {"Feuer": 0.5, "Wasser": 2.0, "Pflanze": 0.5, "Gift": 0.5, "Boden": 2.0, "Flug": 0.5, "Käfer": 0.5, "Gestein": 2.0, "Drache": 0.5, "Stahl": 0.5},
    "Elektro": {"Wasser": 2.0, "Pflanze": 0.5, "Elektro": 0.5, "Boden": 0.0, "Flug": 2.0, "Drache": 0.5},
    "Eis": {"Feuer": 0.5, "Wasser": 0.5, "Pflanze": 2.0, "Eis": 0.5, "Boden": 2.0, "Flug": 2.0, "Drache": 2.0, "Stahl": 0.5},
    "Kampf": {"Normal": 2.0, "Eis": 2.0, "Gift": 0.5, "Flug": 0.5, "Psycho": 0.5, "Käfer": 0.5, "Gestein": 2.0, "Geist": 0.0, "Unlicht": 2.0, "Stahl": 2.0, "Fee": 0.5},
    "Gift": {"Pflanze": 2.0, "Gift": 0.5, "Boden": 0.5, "Gestein": 0.5, "Geist": 0.5, "Stahl": 0.0, "Fee": 2.0},
    "Boden": {"Feuer": 2.0, "Pflanze": 0.5, "Elektro": 2.0, "Gift": 2.0, "Flug": 0.0, "Käfer": 0.5, "Gestein": 2.0, "Stahl": 2.0},
    "Flug": {"Pflanze": 2.0, "Elektro": 0.5, "Kampf": 2.0, "Käfer": 2.0, "Gestein": 0.5, "Stahl": 0.5},
    "Psycho": {"Kampf": 2.0, "Gift": 2.0, "Psycho": 0.5, "Unlicht": 0.0, "Stahl": 0.5},
    "Käfer": {"Feuer": 0.5, "Pflanze": 2.0, "Kampf": 0.5, "Gift": 0.5, "Flug": 0.5, "Psycho": 2.0, "Geist": 0.5, "Unlicht": 2.0, "Stahl": 0.5, "Fee": 0.5},
    "Gestein": {"Feuer": 2.0, "Eis": 2.0, "Kampf": 0.5, "Boden": 0.5, "Flug": 2.0, "Käfer": 2.0, "Stahl": 0.5},
    "Geist": {"Normal": 0.0, "Psycho": 2.0, "Geist": 2.0, "Unlicht": 0.5},
    "Drache": {"Drache": 2.0, "Stahl": 0.5, "Fee": 0.0},
    "Unlicht": {"Kampf": 0.5, "Psycho": 2.0, "Geist": 2.0, "Unlicht": 0.5, "Fee": 0.5},
    "Stahl": {"Feuer": 0.5, "Wasser": 0.5, "Elektro": 0.5, "Eis": 2.0, "Gestein": 2.0, "Stahl": 0.5, "Fee": 2.0},
    "Fee": {"Feuer": 0.5, "Kampf": 2.0, "Gift": 0.5, "Drache": 2.0, "Unlicht": 2.0, "Stahl": 0.5},
}

VERSION_NAMES_DE = {
    "red": "Rot",
    "blue": "Blau",
    "yellow": "Gelb",
    "red-japan": "Rot (JP)",
    "green-japan": "Grün (JP)",
    "blue-japan": "Blau (JP)",
    "gold": "Gold",
    "silver": "Silber",
    "crystal": "Kristall",
    "ruby": "Rubin",
    "sapphire": "Saphir",
    "emerald": "Smaragd",
    "firered": "Feuerrot",
    "leafgreen": "Blattgrün",
    "colosseum": "Pokémon Colosseum",
    "xd": "Pokémon XD",
    "diamond": "Diamant",
    "pearl": "Perl",
    "platinum": "Platin",
    "heartgold": "HeartGold",
    "soulsilver": "SoulSilver",
    "black": "Schwarz",
    "white": "Weiß",
    "black-2": "Schwarz 2",
    "white-2": "Weiß 2",
    "x": "X",
    "y": "Y",
    "omega-ruby": "Omega Rubin",
    "alpha-sapphire": "Alpha Saphir",
    "sun": "Sonne",
    "moon": "Mond",
    "ultra-sun": "Ultrasonne",
    "ultra-moon": "Ultramond",
    "lets-go-pikachu": "Let's Go, Pikachu!",
    "lets-go-eevee": "Let's Go, Evoli!",
    "sword": "Schwert",
    "shield": "Schild",
    "the-isle-of-armor-sword": "Schwert: Die Insel der Rüstung",
    "the-isle-of-armor-shield": "Schild: Die Insel der Rüstung",
    "the-crown-tundra-sword": "Schwert: Die Schneelande der Krone",
    "the-crown-tundra-shield": "Schild: Die Schneelande der Krone",
    "brilliant-diamond": "Strahlender Diamant",
    "shining-pearl": "Leuchtende Perle",
    "legends-arceus": "Pokémon-Legenden: Arceus",
    "scarlet": "Karmesin",
    "violet": "Purpur",
    "the-teal-mask-scarlet": "Karmesin: Die Türkisgrüne Maske",
    "the-teal-mask-violet": "Purpur: Die Türkisgrüne Maske",
    "the-indigo-disk-scarlet": "Karmesin: Die Indigoblaue Scheibe",
    "the-indigo-disk-violet": "Purpur: Die Indigoblaue Scheibe",
    "legends-za": "Pokémon-Legenden: Z-A",
}

METHOD_NAMES_DE = {
    "walk": "Hohes Gras / Laufen",
    "old-rod": "Alte Angel",
    "good-rod": "Profiangel",
    "super-rod": "Superangel",
    "surf": "Surfen",
    "rock-smash": "Zertrümmerer",
    "headbutt": "Kopfnuss",
    "headbutt-low": "Kopfnuss",
    "headbutt-normal": "Kopfnuss",
    "headbutt-high": "Kopfnuss",
    "dark-grass": "Dunkles Gras",
    "grass-spots": "Raschelndes Gras",
    "cave-spots": "Staubwolke (Höhle)",
    "bridge-spots": "Schatten (Brücke)",
    "super-rod-spots": "Angelstelle (Superangel)",
    "surf-spots": "Wasserstrudel (Surfen)",
    "yellow-flowers": "Gelbe Blumen",
    "purple-flowers": "Lila Blumen",
    "red-flowers": "Rote Blumen",
    "rough-terrain": "Raues Gelände",
    "gift": "Geschenk",
    "gift-egg": "Ei-Geschenk",
    "only-one": "Statisch / Einmalig",
    "static": "Statisch / Einmalig",
    "pokeflute": "Pokéflöte",
    "squirt-bottle": "Schiggykanne",
    "wailmer-pail": "Wailmerkanne",
    "seaweed": "Taucher (Seegras)",
    "roaming-grass": "Umherstreifend (Gras)",
    "roaming-water": "Umherstreifend (Wasser)",
    "devon-scope": "Devon-Scope",
    "feebas-tile-fishing": "Angeln (Barschwa-Feld)",
    "island-scan": "Insel-Scanner",
    "sos": "Quereinsteiger-Kampf",
    "sos-encounter": "Quereinsteiger-Kampf",
    "sos-from-bubbling-spot": "Quereinsteiger (Blubberstelle)",
    "bubbling-spots": "Blubberstelle",
    "berry-piles": "Beerenhaufen",
    "berry-trees": "Beerenbaum",
    "npc-trade": "Ingame-Tausch",
    "overworld": "Oberwelt",
    "overworld-water": "Oberwelt (Wasser)",
    "overworld-flying": "Oberwelt (Fliegend)",
    "overworld-special": "Oberwelt (Spezial)",
    "overworld-flying-special": "Oberwelt (Fliegend · Spezial)",
    "overworld-water-special": "Oberwelt (Wasser · Spezial)",
    "overworld-dirt": "Oberwelt (Staubwolke)",
    "overworld-symbol": "Oberwelt",
    "horde": "Massenbegegnung",
    "hidden-grotto": "Versteckte Lichtung",
    "honey-tree": "Honigbaum",
    "wanderer": "Umherstreifend",
    "wanderer-water": "Umherstreifend (Wasser)",
    "chase-water": "Verfolgung (Wasser)",
    "dynamax-adventure": "Dynamax-Abenteuer",
    "max-raid": "Dyna-Raid",
    "trash-can-ambush": "Mülleimer-Hinterhalt",
    "rustling-bush": "Raschelnder Busch",
    "rustling-bush-ambush": "Raschelnder Busch",
    "ceiling-ambush": "Decken-Hinterhalt",
    "ground-ambush": "Boden-Hinterhalt",
    "sky-ambush": "Himmels-Hinterhalt",
    "ambush": "Hinterhalt",
    "flying": "Fliegend",
    "sand": "Sand",
    "fishing": "Angeln",
    "snag": "Krall-Fang",
    "snag-rematch": "Krall-Fang (Rückkampf)",
    "pokespot": "Poképlatz",
    "pokewalker": "Pokéwalker",
    "revive": "Fossil beleben",
    "pokemon-channel-pal": "Pokémon Channel",
    "pokemon-ranger": "Pokémon Ranger",
    "pokemon-battle-revolution": "Pokémon Battle Revolution",
    "colosseum-bonus-disc-us": "Colosseum Bonus-Disc",
    "colosseum-bonus-disc-usa": "Colosseum Bonus-Disc",
    "colosseum-bonus-disc-jpn": "Colosseum Bonus-Disc",
    "new-york-pokecenter-wish-eggs": "Event-Ei",
}

SUB_TEXT_DE_REPLACEMENTS = [
    ("Max Den", "Nest"),
    ("Gym", "Arena"),
    ("Meetup Spot", "Treffpunkt"),
    ("Ultra Space Wilds Rocky", "Felswelt"),
    ("Ultra Space Wilds Cave", "Höhlenwelt"),
    ("Ultra Space Wilds Water", "Wasserwelt"),
    ("Ultra Space Wilds Cliff", "Klippenwelt"),
    ("Crag", "Felswelt"),
    ("Farthest Hollow", "Tiefste Höhle"),
    ("Crater", "Krater"),
    ("Apex", "Spitze"),
    ("Zygardes Chamber", "Zygardes Kammer"),
    ("Chamber", "Kammer"),
]


def load_details_catalog() -> dict[str, Any]:
    if not DETAILS_PATH.exists():
        return {}
    try:
        return json.loads(DETAILS_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def compute_type_matchups(types_de: list[str]) -> dict[str, list[str]]:
    """
    Berechnet defensive Schwächen (4×, 2×), Resistenzen (½×, ¼×), Immunitäten (0×)
    sowie offensive STAB-Stärken (Typen, gegen die dieses Pokémon sehr effektiv ist).
    """
    weak_4x: list[str] = []
    weak_2x: list[str] = []
    resist_half: list[str] = []
    resist_quarter: list[str] = []
    immune_0x: list[str] = []

    for atk in ALL_TYPES_DE:
        mult = 1.0
        for def_t in types_de:
            mult *= TYPE_CHART.get(atk, {}).get(def_t, 1.0)
        if mult == 0.0:
            immune_0x.append(atk)
        elif mult >= 4.0:
            weak_4x.append(atk)
        elif mult >= 2.0:
            weak_2x.append(atk)
        elif mult <= 0.25:
            resist_quarter.append(atk)
        elif mult < 1.0:
            resist_half.append(atk)

    strong_against: list[str] = []
    for def_t in ALL_TYPES_DE:
        if any(TYPE_CHART.get(my_t, {}).get(def_t, 1.0) >= 2.0 for my_t in types_de):
            strong_against.append(def_t)

    return {
        "weak_4x": weak_4x,
        "weak_2x": weak_2x,
        "resist_half": resist_half,
        "resist_quarter": resist_quarter,
        "immune_0x": immune_0x,
        "strong_against": strong_against,
    }


def _get_locations_de() -> dict[str, Any]:
    global _LOCATIONS_DE_CACHE
    if _LOCATIONS_DE_CACHE is None:
        if LOCATIONS_DE_PATH.exists():
            try:
                _LOCATIONS_DE_CACHE = json.loads(LOCATIONS_DE_PATH.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                _LOCATIONS_DE_CACHE = {"areas": {}, "locations": {}}
        else:
            _LOCATIONS_DE_CACHE = {"areas": {}, "locations": {}}
    return _LOCATIONS_DE_CACHE


def _polish_de_location(name: str) -> str:
    for en_tok, de_tok in SUB_TEXT_DE_REPLACEMENTS:
        name = name.replace(en_tok, de_tok)
    return name


def _translate_area_de(slug: str) -> str:
    loc_data = _get_locations_de()
    areas = loc_data.get("areas", {})
    if slug in areas:
        return _polish_de_location(areas[slug])
    # Try without trailing -area
    stripped = slug[:-5] if slug.endswith("-area") else slug
    if stripped in areas:
        return _polish_de_location(areas[stripped])
    # Try longest matching location prefix
    locations = loc_data.get("locations", {})
    parts = stripped.split("-")
    for i in range(len(parts), 0, -1):
        prefix = "-".join(parts[:i])
        if prefix in locations:
            rest = " ".join(parts[i:]).strip()
            res = f"{locations[prefix]} ({rest.title()})" if rest else locations[prefix]
            return _polish_de_location(res)
    return _polish_de_location(stripped.replace("-", " ").title())


def _load_encounters_cache() -> dict[str, list[dict[str, Any]]]:
    if not ENCOUNTERS_CACHE_PATH.exists():
        return {}
    try:
        return json.loads(ENCOUNTERS_CACHE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _save_encounters_cache(cache: dict[str, list[dict[str, Any]]]) -> None:
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        ENCOUNTERS_CACHE_PATH.write_text(
            json.dumps(cache, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
    except OSError:
        pass


def fetch_encounters_by_game(
    pokeapi_id: int,
    *,
    dex_num: int | None = None,
    item: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """
    Lädt Fundorte nach Spiel (Edition, Fundort, Methode, Level, Chance %) on-demand von PokéAPI,
    speichert sie im lokalen Cache und ergänzt fehlende Pokémon-HOME-kompatible Switch-Editionen
    (Legenden: Z-A, Karmesin/Purpur + DLCs, Legenden: Arceus, SD/LP, Schwert/Schild, Let's Go, FR/BG).
    """
    pid_key = str(pokeapi_id)
    cache = _load_encounters_cache()
    if pid_key in cache:
        base_rows = list(cache[pid_key])
    else:
        url = f"https://pokeapi.co/api/v2/pokemon/{pokeapi_id}/encounters"
        req = urllib.request.Request(url, headers={"User-Agent": "ShinyLivingDexApp/1.0"})
        base_rows = []
        try:
            with urllib.request.urlopen(req, timeout=6, context=SSL_CTX) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
        except Exception:
            raw = []

        # Aggregate cleanly per (game, area, method)
        grouped: dict[tuple[str, str, str], dict[str, Any]] = {}
        for loc in raw:
            area = _translate_area_de(loc.get("location_area", {}).get("name", ""))
            for vd in loc.get("version_details", []):
                ver_slug = vd.get("version", {}).get("name", "")
                game_de = VERSION_NAMES_DE.get(ver_slug, ver_slug.replace("-", " ").title())
                max_chance = min(100, int(vd.get("max_chance", 0)))
                for ed in vd.get("encounter_details", []):
                    m_slug = ed.get("method", {}).get("name", "")
                    method_de = METHOD_NAMES_DE.get(m_slug, m_slug.replace("-", " ").title())
                    min_l = int(ed.get("min_level", 0))
                    max_l = int(ed.get("max_level", 0))
                    key = (game_de, area, method_de)
                    cur = grouped.get(key)
                    if cur is None:
                        grouped[key] = {
                            "Edition": game_de,
                            "Fundort": area,
                            "Methode": method_de,
                            "min_lv": min_l,
                            "max_lv": max_l,
                            "Chance %": max_chance,
                        }
                    else:
                        if min_l > 0 and (cur["min_lv"] == 0 or min_l < cur["min_lv"]):
                            cur["min_lv"] = min_l
                        if max_l > cur["max_lv"]:
                            cur["max_lv"] = max_l
                        if max_chance > cur["Chance %"]:
                            cur["Chance %"] = max_chance

        for rec in grouped.values():
            mn, mx = rec["min_lv"], rec["max_lv"]
            lv_str = f"Lv. {mn}" if mn == mx else f"Lv. {mn}–{mx}"
            base_rows.append({
                "Edition": rec["Edition"],
                "Fundort": rec["Fundort"],
                "Methode": rec["Methode"],
                "Level": lv_str if mx > 0 else "—",
                "Chance %": rec["Chance %"],
            })

        ver_order = {v: i for i, v in enumerate(reversed(list(VERSION_NAMES_DE.values())))}
        base_rows.sort(key=lambda r: (ver_order.get(r["Edition"], 999), r["Fundort"], -r["Chance %"]))
        if base_rows:
            cache[pid_key] = base_rows
            _save_encounters_cache(cache)

    # Enrich with official Pokémon HOME-compatible Switch games (covering Gen 8/9 & Z-A missing from PokéAPI)
    eff_dex = int(dex_num) if dex_num is not None else (int(pokeapi_id) if int(pokeapi_id) <= 1025 else 0)
    if eff_dex > 0:
        existing_eds = {str(r.get("Edition", "")) for r in base_rows}
        home_additions: list[dict[str, Any]] = []
        for hg in get_home_compatible_games(eff_dex):
            k = hg["key"]
            # Skip synthetic entry if PokéAPI already returned exact detailed locations for that exact game family
            if k == "sword_shield" and any(e in existing_eds for e in ("Schwert", "Schild")):
                continue
            if k == "swsh_isle_armor" and any("Insel der Rüstung" in e for e in existing_eds):
                continue
            if k == "swsh_crown_tundra" and any("Schneelande der Krone" in e for e in existing_eds):
                continue
            if k == "lets_go" and any("Let's Go" in e for e in existing_eds):
                continue
            if k == "frlg" and any(e in existing_eds for e in ("Feuerrot", "Blattgrün")):
                continue
            if k == "scarlet_violet" and any(e in existing_eds for e in ("Karmesin", "Purpur")):
                continue
            if k == "legends_arceus" and "Pokémon-Legenden: Arceus" in existing_eds:
                continue
            if k == "bdsp" and any(e in existing_eds for e in ("Strahlender Diamant", "Leuchtende Perle")):
                continue
            if k in ("scarlet_violet", "sv_teal_mask", "sv_indigo_disk") and item is not None:
                from dex.location_dex import get_sv_locations_for_home_key

                sv_locs = get_sv_locations_for_home_key(k, item)
                if sv_locs:
                    for loc in sv_locs:
                        home_additions.append({
                            "Edition": hg["edition"],
                            "Fundort": loc["area"],
                            "Methode": loc["method"],
                            "Level": loc["level"],
                            "Chance %": loc["chance"],
                            "is_home_dex": True,
                        })
                    continue
            home_additions.append({
                "Edition": hg["edition"],
                "Fundort": hg["area"],
                "Methode": hg["method"],
                "Level": "Regional-Dex",
                "Chance %": 100,
                "is_home_dex": True,
            })
        return home_additions + base_rows

    return base_rows


def _load_pokewiki_fundorte() -> dict[str, list[dict[str, Any]]]:
    global _POKEWIKI_FUNDORTE_CACHE
    if _POKEWIKI_FUNDORTE_CACHE is None:
        if POKEWIKI_FUNDORTE_PATH.exists():
            try:
                _POKEWIKI_FUNDORTE_CACHE = json.loads(POKEWIKI_FUNDORTE_PATH.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                _POKEWIKI_FUNDORTE_CACHE = {}
        else:
            _POKEWIKI_FUNDORTE_CACHE = {}
    return _POKEWIKI_FUNDORTE_CACHE


def get_verified_encounters_for_pokemon(dex_num: int) -> list[dict[str, Any]]:
    """
    Liefert die offiziellen deutschen PokéWiki-Fundorte (offline gecacht in
    data/pokewiki_fundorte.json), sortiert nach Generation (neueste zuerst).
    Doppel-Editionen sind bereits sauber in einer Zeile zusammengefasst.
    """
    rows = list(_load_pokewiki_fundorte().get(str(int(dex_num)), []))
    rows.sort(key=lambda r: -int(r.get("gen", 0)))
    return rows


def get_external_wiki_urls(item: dict[str, Any]) -> tuple[str, str]:
    de_q = urllib.parse.quote(item["name_de"])
    en_slug = item["name_en"].lower().replace(" ", "").replace(".", "").replace("'", "").replace("♀", "f").replace("♂", "m")
    return (
        f"https://www.pokewiki.de/{de_q}",
        f"https://www.serebii.net/pokedex-sv/{en_slug}/",
    )
