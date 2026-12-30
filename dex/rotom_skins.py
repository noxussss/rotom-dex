"""
Rotom-Pokédex Skins (Farb-Themes & experimentelle Spezial-Gehäuse)
inkl. Persistenz in `data/ui_prefs.json` und passenden Rotom-Kommentaren.
"""

from __future__ import annotations

import json
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dex.storage import DATA_DIR

PREFS_PATH = DATA_DIR / "ui_prefs.json"

ROTOM_SKINS: dict[str, dict[str, Any]] = {
    "rotom_red": {
        "label": "Rotom-Rot (Klassik)",
        "frame": "#d6362c",
        "bar_bg": "linear-gradient(180deg, #e04237 0%, #c92d23 100%)",
        "lid_color": "#c92d23",
        "accent_fill": "rgba(220, 38, 38, 0.24)",
        "accent_hover": "rgba(220, 38, 38, 0.32)",
        "accent_border": "rgba(239, 68, 68, 0.50)",
        "accent_text": "#fca5a5",
        "quips_de": [
            "Zurück zum Original-Rotom-Rot! Manche Klassiker sind einfach unschlagbar!",
            "Klassik-Gehäuse aktiv — genau so kennt man mich aus Alola! Bzzzt!",
        ],
    },
    "masterball_violet": {
        "label": "Meisterball-Violett",
        "frame": "#7c3aed",
        "bar_bg": "linear-gradient(180deg, #8b5cf6 0%, #6d28d9 100%)",
        "lid_color": "#6d28d9",
        "accent_fill": "rgba(139, 92, 246, 0.24)",
        "accent_hover": "rgba(139, 92, 246, 0.34)",
        "accent_border": "rgba(167, 139, 250, 0.55)",
        "accent_text": "#c4b5fd",
        "quips_de": [
            "Meisterball-Violett! Damit entkommt uns garantiert kein einziges Shiny mehr!",
            "Edles Violett angelegt — 100 % Stil-Quote auf jedem Radar!",
        ],
    },
    "emerald_green": {
        "label": "Smaragd-Grün",
        "frame": "#059669",
        "bar_bg": "linear-gradient(180deg, #10b981 0%, #047857 100%)",
        "lid_color": "#047857",
        "accent_fill": "rgba(16, 185, 129, 0.22)",
        "accent_hover": "rgba(16, 185, 129, 0.32)",
        "accent_border": "rgba(52, 211, 153, 0.50)",
        "accent_text": "#6ee7b7",
        "quips_de": [
            "Smaragd-Grün geladen — echte Hoenn- & Rayquaza-Vibes! Bzzzt!",
            "Frisches Smaragd-Gehäuse! Meine Sensoren strahlen wie ein echtes Shiny-Bisasam!",
        ],
    },
    "sapphire_blue": {
        "label": "Saphir-Blau",
        "frame": "#2563eb",
        "bar_bg": "linear-gradient(180deg, #3b82f6 0%, #1d4ed8 100%)",
        "lid_color": "#1d4ed8",
        "accent_fill": "rgba(37, 99, 235, 0.24)",
        "accent_hover": "rgba(37, 99, 235, 0.34)",
        "accent_border": "rgba(96, 165, 250, 0.52)",
        "accent_text": "#93c5fd",
        "quips_de": [
            "Saphir-Blau aktiviert — cool, präzise und eiskalt auf Shiny-Kurs!",
            "Tiefes Blau steht meinen Cyan-Augen einfach phänomenal! Bzzzt!",
        ],
    },
    "shiny_gold": {
        "label": "Shiny-Gold",
        "frame": "#d97706",
        "bar_bg": "linear-gradient(180deg, #f59e0b 0%, #b45309 100%)",
        "lid_color": "#b45309",
        "accent_fill": "rgba(245, 158, 11, 0.22)",
        "accent_hover": "rgba(245, 158, 11, 0.32)",
        "accent_border": "rgba(251, 191, 36, 0.52)",
        "accent_text": "#fde68a",
        "quips_de": [
            "Shiny-Gold!! Jetzt glitzere sogar ICH im 1:4096-Luxus-Look!",
            "Goldenes Chassis angelegt — pure Schillerpin-Energie auf voller Breite!",
        ],
    },
    "ultra_holo": {
        "label": "✦ Ultrapforte (Holo-Neon)",
        "frame": "#0891b2",
        "bar_bg": "linear-gradient(115deg, #06b6d4 0%, #6366f1 36%, #ec4899 70%, #06b6d4 100%)",
        "lid_color": "#6366f1",
        "accent_fill": "rgba(6, 182, 212, 0.22)",
        "accent_hover": "rgba(236, 72, 153, 0.28)",
        "accent_border": "rgba(56, 189, 248, 0.58)",
        "accent_text": "#67e8f9",
        "extra_css": """
@keyframes rotom-holo-shift {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}
.rotom-chassis-top,
.rotom-modal-topbar,
.rotom-boot-screen,
.rotom-shutdown-chassis {
    background-size: 260% 260% !important;
    animation-name: rotom-holo-shift;
    animation-duration: 9s;
    animation-timing-function: ease-in-out;
    animation-iteration-count: infinite;
}
.rotom-modal-topbar.with-intro {
    animation: rotom-modal-bar-in 0.68s cubic-bezier(0.16, 1, 0.3, 1) 1.12s both, rotom-holo-shift 9s ease-in-out infinite !important;
}
.stApp::before {
    border-image: linear-gradient(135deg, #06b6d4 0%, #8b5cf6 50%, #ec4899 100%) 1 !important;
    box-shadow: inset 0 0 28px rgba(56, 189, 248, 0.30) !important;
}
div[data-testid="stDialog"] [role="dialog"] {
    border-image: linear-gradient(135deg, #06b6d4 0%, #8b5cf6 50%, #ec4899 100%) 1 !important;
}
""",
        "quips_de": [
            "WHOA! Ultrapforte-Holo aktiviert — ich schillere gerade durch alle Dimensionen! Bzzzt!",
            "Experimentelles Prismen-Gehäuse online! Hier knistert reine Ultradimensions-Energie!",
        ],
    },
    "obsidian_carbon": {
        "label": "✦ Obsidian Carbon (Stealth)",
        "frame": "#1a1e26",
        "bar_bg": "repeating-linear-gradient(135deg, rgba(255,255,255,0.035) 0px, rgba(255,255,255,0.035) 3px, transparent 3px, transparent 8px), linear-gradient(180deg, #1b1f27 0%, #0d1015 100%)",
        "lid_color": "#141820",
        "accent_fill": "rgba(56, 189, 248, 0.16)",
        "accent_hover": "rgba(56, 189, 248, 0.26)",
        "accent_border": "rgba(56, 189, 248, 0.48)",
        "accent_text": "#7dd3fc",
        "extra_css": """
.stApp::before {
    border-color: #181c24 !important;
    box-shadow: inset 0 0 0 1.5px rgba(56, 189, 248, 0.55), inset 0 0 26px rgba(56, 189, 248, 0.14) !important;
}
div[data-testid="stDialog"] [role="dialog"] {
    border-color: #181c24 !important;
    box-shadow: inset 0 0 0 1.5px rgba(56, 189, 248, 0.55) !important;
}
.rotom-chassis-top,
.rotom-modal-topbar {
    border-bottom: 1.5px solid rgba(56, 189, 248, 0.52) !important;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08), 0 10px 28px rgba(0, 0, 0, 0.85), 0 0 22px rgba(56, 189, 248, 0.14) !important;
}
""",
        "quips_de": [
            "Obsidian Carbon aktiviert! Stealth-Modus wie ein Shiny-Quajutsu — extrem edel!",
            "Schwarzes Carbon mit Cyan-Neon-Kante — maximaler Pro-Hunter-Look! Bzzzt!",
        ],
    },
    "rayquaza_mega": {
        "label": "✦ Mega-Rayquaza (Schwarz & Smaragd-Gold)",
        "frame": "#0c1412",
        "bar_bg": "repeating-linear-gradient(125deg, transparent 0px, transparent 22px, rgba(16, 185, 129, 0.14) 22px, rgba(16, 185, 129, 0.14) 25px, transparent 25px, transparent 48px, rgba(251, 191, 36, 0.14) 48px, rgba(251, 191, 36, 0.14) 50px), linear-gradient(180deg, #101916 0%, #070b0a 100%)",
        "lid_color": "#0c1412",
        "accent_fill": "rgba(16, 185, 129, 0.20)",
        "accent_hover": "rgba(251, 191, 36, 0.24)",
        "accent_border": "rgba(52, 211, 153, 0.55)",
        "accent_text": "#6ee7b7",
        "extra_css": """
.stApp::before {
    border-color: #0d1512 !important;
    box-shadow: inset 0 0 0 2px rgba(16, 185, 129, 0.65), inset 0 0 28px rgba(251, 191, 36, 0.18) !important;
}
div[data-testid="stDialog"] [role="dialog"] {
    border-color: #0d1512 !important;
    box-shadow: inset 0 0 0 2px rgba(16, 185, 129, 0.65) !important;
}
.rotom-chassis-top,
.rotom-modal-topbar {
    border-bottom: 2px solid rgba(251, 191, 36, 0.65) !important;
    box-shadow: inset 0 1px 0 rgba(52, 211, 153, 0.35), 0 10px 30px rgba(0, 0, 0, 0.88), 0 0 26px rgba(16, 185, 129, 0.20) !important;
}
""",
        "quips_de": [
            "Shiny Mega-Rayquaza-Edition! Tiefschwarz mit Smaragd-Gold-Bändern — pure Ozonschicht-Dominanz!",
            "Delta-Energie auf Maximum! Das wohl prestigeträchtigste Schwarz-Gold-Design im gesamten Dex!",
        ],
    },
    "terastallize": {
        "label": "✦ Terakristall (Diamant-Prisma)",
        "frame": "#38bdf8",
        "bar_bg": "repeating-linear-gradient(60deg, rgba(255,255,255,0.10) 0px, rgba(255,255,255,0.10) 14px, transparent 14px, transparent 28px), repeating-linear-gradient(-60deg, rgba(255,255,255,0.08) 0px, rgba(255,255,255,0.08) 14px, transparent 14px, transparent 28px), linear-gradient(120deg, #0284c7 0%, #38bdf8 35%, #a78bfa 68%, #f472b6 100%)",
        "lid_color": "#0284c7",
        "accent_fill": "rgba(56, 189, 248, 0.22)",
        "accent_hover": "rgba(167, 139, 250, 0.28)",
        "accent_border": "rgba(125, 211, 252, 0.62)",
        "accent_text": "#bae6fd",
        "extra_css": """
@keyframes rotom-tera-shimmer {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}
.rotom-chassis-top,
.rotom-modal-topbar,
.rotom-boot-screen,
.rotom-shutdown-chassis {
    background-size: 220% 220% !important;
    animation: rotom-tera-shimmer 11s ease-in-out infinite;
}
.rotom-modal-topbar.with-intro {
    animation: rotom-modal-bar-in 0.68s cubic-bezier(0.16, 1, 0.3, 1) 1.12s both, rotom-tera-shimmer 11s ease-in-out infinite !important;
}
.stApp::before {
    border-image: linear-gradient(135deg, #e0f2fe 0%, #38bdf8 35%, #a78bfa 70%, #f472b6 100%) 1 !important;
    box-shadow: inset 0 0 26px rgba(186, 230, 253, 0.28) !important;
}
div[data-testid="stDialog"] [role="dialog"] {
    border-image: linear-gradient(135deg, #e0f2fe 0%, #38bdf8 35%, #a78bfa 70%, #f472b6 100%) 1 !important;
}
""",
        "quips_de": [
            "Terakristall-Gehäuse aktiv! Mein Bildschirm funkelt wie ein Kristall tief aus Zone Null!",
            "Diamant-Prisma-Schliff aktiviert — jetzt breche ich das Licht wie Terapagos höchstpersönlich!",
        ],
    },
    "distortion_world": {
        "label": "✦ Zerrwelt (Giratina-Spektral)",
        "frame": "#581c1c",
        "bar_bg": "radial-gradient(circle at 20% 50%, rgba(251, 191, 36, 0.22) 0%, transparent 45%), radial-gradient(circle at 80% 50%, rgba(56, 189, 248, 0.18) 0%, transparent 45%), linear-gradient(180deg, #450a0a 0%, #16091a 100%)",
        "lid_color": "#2e0814",
        "accent_fill": "rgba(185, 28, 28, 0.26)",
        "accent_hover": "rgba(251, 191, 36, 0.24)",
        "accent_border": "rgba(251, 191, 36, 0.50)",
        "accent_text": "#fcd34d",
        "extra_css": """
.stApp::before {
    border-color: #2b0b12 !important;
    box-shadow: inset 0 0 0 1.5px rgba(251, 191, 36, 0.58), inset 0 0 30px rgba(185, 28, 28, 0.34) !important;
}
div[data-testid="stDialog"] [role="dialog"] {
    border-color: #2b0b12 !important;
    box-shadow: inset 0 0 0 1.5px rgba(251, 191, 36, 0.58) !important;
}
.rotom-chassis-top,
.rotom-modal-topbar {
    border-bottom: 1.5px solid rgba(251, 191, 36, 0.55) !important;
}
""",
        "quips_de": [
            "Zerrwelt-Modus aktiviert… hier steht sogar die Schwerkraft Kopf! Giratina wäre stolz!",
            "Dunkelkarmesin & Spektral-Gold — meine Sensoren messen pure Antimaterie-Energie! Bzzzt!",
        ],
    },
    "retro_gameboy": {
        "label": "✦ Retro-GameBoy (1996 Classic)",
        "frame": "#306230",
        "bar_bg": "repeating-linear-gradient(0deg, rgba(15, 56, 15, 0.22) 0px, rgba(15, 56, 15, 0.22) 2px, transparent 2px, transparent 4px), linear-gradient(180deg, #306230 0%, #0f380f 100%)",
        "lid_color": "#0f380f",
        "accent_fill": "rgba(139, 172, 15, 0.22)",
        "accent_hover": "rgba(155, 188, 15, 0.32)",
        "accent_border": "rgba(155, 188, 15, 0.58)",
        "accent_text": "#9bbc0f",
        "extra_css": """
.stApp::before {
    border-color: #306230 !important;
    box-shadow: inset 0 0 0 2px rgba(155, 188, 15, 0.60), inset 0 0 24px rgba(15, 56, 15, 0.55) !important;
}
div[data-testid="stDialog"] [role="dialog"] {
    border-color: #306230 !important;
    box-shadow: inset 0 0 0 2px rgba(155, 188, 15, 0.60) !important;
}
.rotom-chassis-top,
.rotom-modal-topbar {
    border-bottom: 2px solid #8bac0f !important;
}
""",
        "quips_de": [
            "8-Bit-Nostalgie-Modus! Plötzlich fühle ich mich wie 1996 in Alabastia — piep-piep-bzzzt!",
            "Original Dot-Matrix-Grün aktiviert! Damals gab's noch gar keine Shinys, aber der Look ist legendär!",
        ],
    },
}


_PREFS_CACHE: tuple[float, dict[str, Any]] | None = None


def _read_prefs() -> dict[str, Any]:
    global _PREFS_CACHE
    if PREFS_PATH.exists():
        try:
            mtime = PREFS_PATH.stat().st_mtime
            if _PREFS_CACHE is not None and _PREFS_CACHE[0] == mtime:
                return dict(_PREFS_CACHE[1])
            data = json.loads(PREFS_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                _PREFS_CACHE = (mtime, data)
                return dict(data)
        except (OSError, json.JSONDecodeError):
            pass
    return {}


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _write_prefs(data: dict[str, Any], *, sync_remote: bool = True) -> None:
    global _PREFS_CACHE
    try:
        PREFS_PATH.parent.mkdir(parents=True, exist_ok=True)
        if sync_remote or not data.get("updated_at"):
            data["updated_at"] = _utc_now_iso()
        tmp = PREFS_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(PREFS_PATH)
        _PREFS_CACHE = (PREFS_PATH.stat().st_mtime, dict(data))
        if sync_remote:
            from dex.cloud_sync import push_current_bundle_async

            push_current_bundle_async()
    except OSError:
        pass


def load_all_prefs() -> dict[str, Any]:
    return _read_prefs()


def save_all_prefs(data: dict[str, Any], *, sync_remote: bool = False) -> None:
    _write_prefs(dict(data), sync_remote=sync_remote)


def load_skin_id() -> str:
    sid = str(_read_prefs().get("rotom_skin", "rotom_red"))
    return sid if sid in ROTOM_SKINS else "rotom_red"


def save_skin_id(skin_id: str) -> None:
    if skin_id not in ROTOM_SKINS:
        return
    data = _read_prefs()
    data["rotom_skin"] = skin_id
    _write_prefs(data)


def load_sound_fx() -> bool:
    return bool(_read_prefs().get("sound_fx", True))


def save_sound_fx(enabled: bool) -> None:
    data = _read_prefs()
    data["sound_fx"] = bool(enabled)
    _write_prefs(data)


ROTOM_LOOKS: dict[str, dict[str, str]] = {
    "auto": {"label": "Automatisch (Dynamisch)", "desc": "Wechselt passend zu Tab, Skin, Filter & Tageszeit", "group": "special"},
    "normal": {"label": "Klassisch", "desc": "Rotoms klassischer elektrischer Blick", "group": "special"},
    "sparkle": {"label": "Shiny-Sterne", "desc": "Funkelnde goldene Stern-Pupillen", "group": "special"},
    "love": {"label": "Herz-Augen", "desc": "Verliebter Wunschlisten-Look", "group": "special"},
    "focused": {"label": "Fokussiert", "desc": "Entschlossener Blick auf die Jagd", "group": "special"},
    "sleepy": {"label": "Nachtmodus", "desc": "Entspannter Late-Night-Look mit zZ", "group": "special"},
    "happy": {"label": "Fröhlich", "desc": "Strahlende Glücks-Augen", "group": "special"},
    "crown": {"label": "Krone", "desc": "Königlicher Prestige-Look für Legendäre", "group": "special"},
    "pixel": {"label": "8-Bit Retro-Pixel", "desc": "Eckige Arcade- & GameBoy-Pixelaugen", "group": "special"},
    "party": {"label": "Party-Hut", "desc": "Festliche Mütze für Fänge & Meilensteine", "group": "special"},
    # Tab-, Ball- & Gimmick-Looks (exklusive Random-Pools je Tab / Untertab)
    "visor": {"label": "Taktik-Visor", "desc": "HUD-Scanner für aktive Hunts", "group": "tab"},
    "shiny_radar": {"label": "Shiny-Radar", "desc": "Dauerhaft rotierendes Smaragd-Sonar mit Shiny-Zielpunkt", "group": "tab"},
    "shiny_charm": {"label": "Schillerpin-Glanz", "desc": "Schwarze Pupillen mit dem weißen Shiny-Doppelstern", "group": "tab"},
    "detective": {"label": "Detektiv-Monokel", "desc": "Goldenes Monokel mit Kettchen für Spürnasen", "group": "tab"},
    "compass": {"label": "Kompass-Nadel", "desc": "Navigations-Kompass für die Regionensuche", "group": "tab"},
    "binoculars": {"label": "Feldstecher", "desc": "Entdecker-Optik mit Entfernungsmesser", "group": "tab"},
    "move_physical": {"label": "Physisch-Impakt", "desc": "Orange-gelbe Treffer-Sternenexplosion", "group": "tab"},
    "move_special": {"label": "Spezial-Welle", "desc": "Indigo-Energieringe für Spezial-Attacken", "group": "tab"},
    "move_status": {"label": "Status-Aura", "desc": "Taktischer Dual-Look für Status-Attacken", "group": "tab"},
    "glasses": {"label": "Analysten-Brille", "desc": "Scharfer Durchblick für Fähigkeiten & Daten", "group": "tab"},
    "ability_capsule": {"label": "Fähigkeiten-Kapsel", "desc": "Die echte blau-violette Fähigkeiten-Kapsel", "group": "tab"},
    "ability_patch": {"label": "Fähigkeiten-Pflaster", "desc": "Das hellblaue Fähigkeiten-Pflaster mit gelbem Stern", "group": "tab"},
    "pokeball": {"label": "Pokéball-Pupillen", "desc": "Klassische Pokébälle direkt in den Augen", "group": "tab"},
    "greatball": {"label": "Superball-Pupillen", "desc": "Blaue Superbälle mit roten Streifen", "group": "tab"},
    "ultraball": {"label": "Hyperball-Pupillen", "desc": "Schwarze Hyperbälle mit gelbem H-Bogen", "group": "tab"},
    "masterball": {"label": "Meisterball-Pupillen", "desc": "Violette Meisterbälle mit weißem M", "group": "tab"},
    "prism": {"label": "Terakristall-Prisma", "desc": "Funkelnde Kristall-Facetten in Cyan & Gold", "group": "tab"},
    "mega_evo": {"label": "Mega-Entwicklung", "desc": "Leuchtendes Regenbogen-Mega-Symbol", "group": "tab"},
    "z_crystal": {"label": "Z-Kraft-Kristall", "desc": "Goldener Z-Kristall mit Energie-Blitz", "group": "tab"},
    "dynamax": {"label": "Dynamax-Welle", "desc": "Magenta-Strudel mit schwebenden Dynamax-Wolken", "group": "tab"},
    "trophy_cup": {"label": "Meister-Pokal", "desc": "Goldener Champion-Pokal für Rekorde & Meilensteine", "group": "tab"},
    "league_medal": {"label": "Liga-Orden", "desc": "Facetten-Orden für Dex-Fortschritt & Sammler-Ränge", "group": "tab"},
    "trend_line": {"label": "Trend-Kurve", "desc": "Leuchtende Fortschrittskurve mit Gipfelpunkt", "group": "tab"},
    "palette": {"label": "Farb-Palette", "desc": "Studio-Farbkreis mit sechs Leuchtpunkten", "group": "tab"},
    "clapper": {"label": "Studio-Regie", "desc": "Kamera-Sucher mit aktivem REC-Punkt", "group": "tab"},
    "studio_gear": {"label": "Studio-Zahnrad", "desc": "Rotierendes Rotom-OS Präzisions-Zahnrad", "group": "tab"},
    # Alle 18 Pokémon-Typ-Looks (automatisch beim Typ-Filter & im Studio pinnbar)
    "type_normal": {"label": "Typ Normal", "desc": "Warmer klassischer Normal-Typ-Look", "group": "type"},
    "fire": {"label": "Typ Feuer", "desc": "Glühende Hyper-Flammen-Pupillen", "group": "type"},
    "type_water": {"label": "Typ Wasser", "desc": "Ozeanblaue Augen mit Wasserblasen", "group": "type"},
    "type_grass": {"label": "Typ Pflanze", "desc": "Smaragd-Augen mit kleinem Blatt", "group": "type"},
    "type_electric": {"label": "Typ Elektro", "desc": "Hochspannungs-Blitz-Pupillen", "group": "type"},
    "type_ice": {"label": "Typ Eis", "desc": "Eisblaue Schneeflocken-Pupillen", "group": "type"},
    "type_fighting": {"label": "Typ Kampf", "desc": "Kämpferischer Fokus-Blick mit Stirnband", "group": "type"},
    "type_poison": {"label": "Typ Gift", "desc": "Toxisch-violette Augen mit Giftblasen", "group": "type"},
    "type_ground": {"label": "Typ Boden", "desc": "Bernstein- & Sand-Kristall-Augen", "group": "type"},
    "type_flying": {"label": "Typ Flug", "desc": "Himmelblaue Augen mit kleinen Flügeln", "group": "type"},
    "type_psychic": {"label": "Typ Psycho", "desc": "Hypnotische Magenta-Psycho-Ringe", "group": "type"},
    "type_bug": {"label": "Typ Käfer", "desc": "Facetten-Augen mit kleinen Fühlern", "group": "type"},
    "type_rock": {"label": "Typ Gestein", "desc": "Kantige Mineral-Sechseck-Pupillen", "group": "type"},
    "ghost": {"label": "Typ Geist", "desc": "Violett-purpurne Alte-Villa-Geisteraugen", "group": "type"},
    "type_dragon": {"label": "Typ Drache", "desc": "Majestätische Drachen-Schlitzpupillen", "group": "type"},
    "type_dark": {"label": "Typ Unlicht", "desc": "Mysteriöse Schatten- & Mond-Augen", "group": "type"},
    "type_steel": {"label": "Typ Stahl", "desc": "Metallische Chrom-Zahnrad-Pupillen", "group": "type"},
    "type_fairy": {"label": "Typ Fee", "desc": "Schimmernde Pastell-Feen-Augen", "group": "type"},
}

TAB_LOOK_POOLS: dict[str, list[str]] = {
    "hunts": ["visor", "shiny_radar", "shiny_charm"],
    "lexikon:locations": ["detective", "compass", "binoculars"],
    "lexikon:moves": ["move_physical", "move_special", "move_status"],
    "lexikon:abilities": ["glasses", "ability_capsule", "ability_patch"],
    "lexikon:items": ["pokeball", "greatball", "ultraball", "masterball"],
    "planner": ["prism", "mega_evo", "z_crystal", "dynamax"],
    "stats": ["trophy_cup", "league_medal", "trend_line"],
    "studio": ["palette", "clapper", "studio_gear"],
}

TYPE_DE_TO_LOOK_ID: dict[str, str] = {
    "Normal": "type_normal",
    "Feuer": "fire",
    "Wasser": "type_water",
    "Pflanze": "type_grass",
    "Elektro": "type_electric",
    "Eis": "type_ice",
    "Kampf": "type_fighting",
    "Gift": "type_poison",
    "Boden": "type_ground",
    "Flug": "type_flying",
    "Psycho": "type_psychic",
    "Käfer": "type_bug",
    "Gestein": "type_rock",
    "Geist": "ghost",
    "Drache": "type_dragon",
    "Unlicht": "type_dark",
    "Stahl": "type_steel",
    "Fee": "type_fairy",
}

IDLE_FREQ_OPTIONS: dict[str, dict[str, Any]] = {
    "chatty": {"label": "Gesprächig (1–2 Min.)", "min_ms": 60000, "max_ms": 110000},
    "normal": {"label": "Normal (2,5–4 Min.)", "min_ms": 150000, "max_ms": 240000},
    "calm": {"label": "Ruhig (5–7 Min.)", "min_ms": 300000, "max_ms": 420000},
    "off": {"label": "Aus (nur bei Aktionen)", "min_ms": 0, "max_ms": 0},
}


def load_pinned_look() -> str:
    lk = str(_read_prefs().get("rotom_pinned_look", "auto"))
    return lk if lk in ROTOM_LOOKS else "auto"


def save_pinned_look(look_id: str) -> None:
    if look_id not in ROTOM_LOOKS:
        return
    data = _read_prefs()
    data["rotom_pinned_look"] = look_id
    _write_prefs(data)


def load_idle_freq() -> str:
    fq = str(_read_prefs().get("rotom_idle_freq", "normal"))
    return fq if fq in IDLE_FREQ_OPTIONS else "normal"


def save_idle_freq(freq_id: str) -> None:
    if freq_id not in IDLE_FREQ_OPTIONS:
        return
    data = _read_prefs()
    data["rotom_idle_freq"] = freq_id
    _write_prefs(data)


def load_wishlist() -> list[str]:
    wl = _read_prefs().get("wishlist", [])
    return [str(x) for x in wl] if isinstance(wl, list) else []


def toggle_wishlist_entry(entry_id: str) -> tuple[bool, list[str]]:
    data = _read_prefs()
    wl = [str(x) for x in data.get("wishlist", [])] if isinstance(data.get("wishlist"), list) else []
    wl_ts = data.get("wishlist_ts") if isinstance(data.get("wishlist_ts"), dict) else {}
    if entry_id in wl:
        wl.remove(entry_id)
        added = False
    else:
        wl.append(entry_id)
        added = True
    wl_ts[entry_id] = _utc_now_iso()
    data["wishlist"] = wl
    data["wishlist_ts"] = wl_ts
    _write_prefs(data)
    return added, wl


def skin_change_message(skin_id: str, *, lang: str = "de", last_msg: str = "") -> str:
    skin = ROTOM_SKINS.get(skin_id, ROTOM_SKINS["rotom_red"])
    if lang == "en":
        return f"Switched to {skin['label']} — looking sharp! Bzzzt!"
    quips = skin.get("quips_de", ["Neues Rotom-Design aktiviert!"])
    pool = [q for q in quips if q != last_msg] or quips
    return random.choice(pool)


def build_skin_css(skin_id: str) -> str:
    if skin_id == "rotom_red" or skin_id not in ROTOM_SKINS:
        return ""
    s = ROTOM_SKINS[skin_id]
    return f"""
:root {{
    --dex-red: {s['frame']};
    --dex-red-bright: {s['accent_text']};
    --dex-red-fill: {s['accent_fill']};
    --dex-red-hover: {s['accent_hover']};
    --dex-red-border: {s['accent_border']};
    --rotom-pill-bg: {s['bar_bg']};
    --rotom-pill-indicator: {s['accent_text']};
}}
.stApp::before {{
    border-color: {s['frame']} !important;
    box-shadow: 0 0 0 32px #000000, inset 0 0 0 1px rgba(0, 0, 0, 0.55), inset 0 0 22px {s['accent_fill']} !important;
}}
div[data-testid="stDialog"] [role="dialog"] {{
    border-color: {s['frame']} !important;
}}
.rotom-chassis-top,
.rotom-modal-topbar,
.rotom-boot-screen,
.rotom-shutdown-chassis {{
    background: {s['bar_bg']} !important;
}}
button[data-testid="stBaseButton-primary"] {{
    background: {s['accent_fill']} !important;
    box-shadow: inset 0 0 0 1px {s['accent_border']} !important;
    color: {s['accent_text']} !important;
}}
button[data-testid="stBaseButton-primary"]:hover {{
    background: {s['accent_hover']} !important;
}}
{s.get('extra_css', '')}
"""
