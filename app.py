"""
Shiny Living Dex
================
Interaktiver Shiny Living Dex Tracker (Gen 1–9 inkl. Regional- & Alternativformen)
mit Filtern, Spiel-/Methoden-Tracking, CSV-Import/-Export und Plotly-Auswertungen.
"""

from __future__ import annotations

import base64
import hmac
import html
import json
import math
import os
import random
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from dex.analytics import (
    build_game_chart,
    build_method_chart,
    build_method_game_heatmap,
    build_region_chart,
    build_special_categories_chart,
    build_type_chart,
    compute_summary_stats,
)
from dex.catch_calc import (
    CATCH_EDITIONS,
    STATUS_OPTIONS,
    calculate_pokeball_catch_rate,
    format_gender_info,
    load_species_meta,
)
from dex.details import (
    compute_type_matchups,
    fetch_encounters_by_game,
    get_external_wiki_urls,
    get_home_compatible_games,
    get_verified_encounters_for_pokemon,
    is_home_compatible_edition,
    load_details_catalog,
)
from dex.cloud_sync import (
    clear_local_sync_config,
    is_cloud_sync_configured,
    load_sync_config,
    save_local_sync_config,
    sync_with_cloud,
    test_connection as test_supabase_connection,
)
from dex.edition_planner import (
    EDITION_BY_ID,
    EDITION_PROFILES,
    SHINY_LOCKED_INFO,
    get_edition_targets,
    load_encounters_cache,
)
from dex.grid_component import render_fast_dex_view
from dex.hunts_component import render_active_hunts_grid
from dex.icons import (
    TYPE_ICON_BG,
    TYPE_ICONS_INNER,
    category_icon_badge,
    shiny_icon_svg,
    type_icon_badge,
)
from dex.encyclopedia import (
    ITEM_GROUP_ACCENTS,
    ITEM_GROUPS_ORDER,
    load_abilities_catalog,
    load_items_catalog,
)
from dex.location_dex import (
    HOME_MAP_GAME_BY_ID,
    HOME_MAP_GAMES,
    get_encounters_for_map_location,
)
from dex.map_component import render_interactive_region_map
from dex.moves import (
    VERSION_GROUP_LABELS_DE,
    fetch_pokemon_learnset,
    get_moves_by_identifier,
    load_moves_catalog,
)
from dex.rotom_eyes_tracker import mount_rotom_eye_tracker
from dex.rotom_skins import (
    IDLE_FREQ_OPTIONS,
    ROTOM_LOOKS,
    ROTOM_SKINS,
    TAB_LOOK_POOLS,
    TYPE_DE_TO_LOOK_ID,
    build_skin_css,
    load_idle_freq,
    load_pinned_look,
    load_skin_id,
    load_sound_fx,
    load_wishlist,
    save_idle_freq,
    save_pinned_look,
    save_skin_id,
    save_sound_fx,
    skin_change_message,
    toggle_wishlist_entry,
)
from dex.hunts import (
    add_phase,
    adjust_encounters,
    complete_hunt,
    create_hunt,
    cumulative_shiny_prob,
    delete_hunt,
    get_default_odds,
    load_hunts,
)
from dex.rotom_speech import (
    IDLE_CHATS_DE,
    arceus_message,
    catch_celebration_message,
    ditto_easter_egg_message,
    ditto_entry_message,
    ditto_poke_message,
    edition_planner_message,
    missingno_message,
    platscher_message,
    rotom_self_message,
    eye_poke_message,
    farewell_message,
    filter_change_message,
    filter_open_message,
    greeting_message,
    hunt_recommendation_message,
    hunts_tab_message,
    options_change_message,
    pokemon_entry_message,
    rotom_notes_toggle_message,
    search_message,
    settings_open_message,
    sprite_mode_message,
    status_change_message,
    studio_action_message,
    tab_switch_message,
    view_mode_message,
)
from dex.storage import (
    ALL_TYPES_DE,
    DATA_DIR,
    DEFAULT_SOURCE_CSV,
    REGIONS_ORDER,
    REGION_LABELS_EN,
    TYPE_COLORS,
    TYPE_DE_TO_EN,
    ensure_initial_import,
    export_progress_csv,
    get_all_games,
    get_all_methods,
    import_csv_text,
    load_catalog,
    load_progress,
    save_progress,
    update_entry,
)

STYLES_PATH = Path(__file__).resolve().parent / "styles.css"
APPLE_ICON_PATH = Path(__file__).resolve().parent / "assets" / "apple_touch_icon.png"
EVO_CHAINS_PATH = DATA_DIR / "evolution_chains.json"
DYNA_RIESENNEST_PATH = DATA_DIR / "dyna_riesennest.json"

SVG_FILTER = (
    '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
    '<polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"/></svg>'
)

_LOOK_ID_TO_TYPE_DE: dict[str, str] = {v: k for k, v in TYPE_DE_TO_LOOK_ID.items()}


def _rotom_eyes_svg(mood: str = "normal", *, shocked: bool = False, happy_flash: bool = False) -> str:
    """Erzeugt Rotoms zentrale Augen-SVG mit Stimmungs-Mimik & Accessoires:
    normal, happy, focused, sparkle, glasses, cool, visor, sleepy, love, crown.
    Mit shocked=True oder happy_flash=True bleibt der aktive Look (Brille, Visor, Krone, etc.)
    erhalten und Rotom öffnet die Augen nach ~2,5s automatisch wieder in genau diesen Look.
    """
    if mood == "shock":
        mood = "normal"
        shocked = True

    lid_l = ""
    lid_r = ""
    if mood in ("focused", "fire", "type_fighting", "type_dark"):
        lid_col = "#181213" if mood == "type_dark" else "#c92d23"
        lid_l = f'<path d="M18 10L50 18L50 4L18 4Z" fill="{lid_col}"/>'
        lid_r = f'<path d="M100 10L68 18L68 4L100 4Z" fill="{lid_col}"/>'
    elif mood == "sleepy":
        lid_l = '<g class="rotom-sleepy-lid"><path d="M18 22L50 22L50 3L18 3Z" fill="#c92d23"/><line x1="20" y1="22" x2="48" y2="22" stroke="#181213" stroke-width="2"/></g>'
        lid_r = '<g class="rotom-sleepy-lid"><path d="M68 22L100 22L100 3L68 3Z" fill="#c92d23"/><line x1="70" y1="22" x2="98" y2="22" stroke="#181213" stroke-width="2"/></g>'

    if mood == "missingno":
        return (
            '<svg class="rotom-eyes-svg rotom-missingno-eyes" width="236" height="96" viewBox="0 0 118 48" '
            'fill="none" xmlns="http://www.w3.org/2000/svg" shape-rendering="crispEdges">'
            '<rect x="26" y="10" width="20" height="28" fill="#111827"/>'
            '<rect x="30" y="14" width="6" height="8" fill="#e5e7eb"/>'
            '<rect x="36" y="24" width="8" height="10" fill="#22c55e"/>'
            '<rect x="72" y="10" width="20" height="28" fill="#111827"/>'
            '<rect x="74" y="16" width="10" height="6" fill="#ef4444"/>'
            '<rect x="80" y="26" width="8" height="8" fill="#e5e7eb"/>'
            '</svg>'
        )

    if mood == "ditto":
        # Authentic Ditto face: ONLY two solid black dot-eyes (or cute dashes when poked) + wide gentle smile line
        # Same exact 236x96 dimensions as Rotom's real eyes so the red header bar never shrinks!
        if shocked:
            d_eyes = (
                '<line x1="35" y1="19" x2="45" y2="19" stroke="#181213" stroke-width="2.6" stroke-linecap="round"/>'
                '<line x1="73" y1="19" x2="83" y2="19" stroke="#181213" stroke-width="2.6" stroke-linecap="round"/>'
            )
            cls_extra = " is-poked"
        else:
            d_eyes = (
                '<circle cx="40" cy="19" r="3.0" fill="#181213"/>'
                '<circle cx="78" cy="19" r="3.0" fill="#181213"/>'
            )
            cls_extra = ""
        return (
            f'<svg class="rotom-eyes-svg rotom-ditto-eyes{cls_extra}" width="236" height="96" viewBox="0 0 118 48" '
            'fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Rotom?">'
            '<g class="rotom-iris-alive"><g class="rotom-iris-core">'
            f'{d_eyes}'
            '</g></g>'
            '<path class="rotom-ditto-smile" d="M35 27.5 Q59 33.5 83 27.5" stroke="#181213" stroke-width="2.2" '
            'stroke-linecap="round" fill="none"/>'
            '</svg>'
        )

    # Inner pupil ornament: solid fills (NO shared SVG gradient IDs so Safari never drops fill!)
    if mood == "sparkle":
        pupil_l = '<ellipse cx="34" cy="25" rx="8.8" ry="13.5" fill="#0ea5e9"/><ellipse cx="34" cy="22.5" rx="6.8" ry="9.5" fill="#38bdf8" fill-opacity="0.65"/><path class="rotom-eye-star" d="M34 17.5L35.6 22.8L40.8 24.4L35.6 26L34 31.3L32.4 26L27.2 24.4L32.4 22.8Z" fill="#fef08a"/>'
        pupil_r = '<ellipse cx="84" cy="25" rx="8.8" ry="13.5" fill="#0ea5e9"/><ellipse cx="84" cy="22.5" rx="6.8" ry="9.5" fill="#38bdf8" fill-opacity="0.65"/><path class="rotom-eye-star" d="M84 17.5L85.6 22.8L90.8 24.4L85.6 26L84 31.3L82.4 26L77.2 24.4L82.4 22.8Z" fill="#fef08a"/>'
    elif mood == "love":
        pupil_l = '<path d="M34 33C34 33 25 27.5 25 21.8C25 18.8 27.3 16.8 29.8 16.8C31.7 16.8 33.2 17.9 34 19.4C34.8 17.9 36.3 16.8 38.2 16.8C40.7 16.8 43 18.8 43 21.8C43 27.5 34 33 34 33Z" fill="#fb7185" stroke="#be123c" stroke-width="1.2"/><circle cx="30" cy="20.5" r="1.6" fill="#fff1f2" fill-opacity="0.85"/>'
        pupil_r = '<path d="M84 33C84 33 75 27.5 75 21.8C75 18.8 77.3 16.8 79.8 16.8C81.7 16.8 83.2 17.9 84 19.4C84.8 17.9 86.3 16.8 88.2 16.8C90.7 16.8 93 18.8 93 21.8C93 27.5 84 33 84 33Z" fill="#fb7185" stroke="#be123c" stroke-width="1.2"/><circle cx="80" cy="20.5" r="1.6" fill="#fff1f2" fill-opacity="0.85"/>'
    elif mood == "greatball":
        pupil_l = (
            '<circle cx="34" cy="25" r="9.4" fill="#ffffff" stroke="#181213" stroke-width="1.5"/>'
            '<path d="M24.6 25A9.4 9.4 0 0 1 43.4 25Z" fill="#2563eb"/>'
            '<path d="M26.8 19.6L31.4 22.8L29.6 24.4L25.4 21.8Z" fill="#ef4444"/>'
            '<path d="M41.2 19.6L36.6 22.8L38.4 24.4L42.6 21.8Z" fill="#ef4444"/>'
            '<line x1="24.6" y1="25" x2="43.4" y2="25" stroke="#181213" stroke-width="2.1"/>'
            '<circle cx="34" cy="25" r="3.1" fill="#ffffff" stroke="#181213" stroke-width="1.5"/>'
            '<circle cx="34" cy="25" r="1.2" fill="#38bdf8"/>'
        )
        pupil_r = (
            '<circle cx="84" cy="25" r="9.4" fill="#ffffff" stroke="#181213" stroke-width="1.5"/>'
            '<path d="M74.6 25A9.4 9.4 0 0 1 93.4 25Z" fill="#2563eb"/>'
            '<path d="M76.8 19.6L81.4 22.8L79.6 24.4L75.4 21.8Z" fill="#ef4444"/>'
            '<path d="M91.2 19.6L86.6 22.8L88.4 24.4L92.6 21.8Z" fill="#ef4444"/>'
            '<line x1="74.6" y1="25" x2="93.4" y2="25" stroke="#181213" stroke-width="2.1"/>'
            '<circle cx="84" cy="25" r="3.1" fill="#ffffff" stroke="#181213" stroke-width="1.5"/>'
            '<circle cx="84" cy="25" r="1.2" fill="#38bdf8"/>'
        )
    elif mood == "ultraball":
        pupil_l = (
            '<circle cx="34" cy="25" r="9.4" fill="#ffffff" stroke="#181213" stroke-width="1.5"/>'
            '<path d="M24.6 25A9.4 9.4 0 0 1 43.4 25Z" fill="#18181b"/>'
            '<path d="M28.2 18.2L30.8 17.1V24.6H28.2Z" fill="#facc15"/>'
            '<path d="M39.8 18.2L37.2 17.1V24.6H39.8Z" fill="#facc15"/>'
            '<path d="M28.4 18.3Q34 14.8 39.6 18.3L38.2 20.1Q34 17.6 29.8 20.1Z" fill="#facc15"/>'
            '<line x1="24.6" y1="25" x2="43.4" y2="25" stroke="#181213" stroke-width="2.1"/>'
            '<circle cx="34" cy="25" r="3.1" fill="#ffffff" stroke="#181213" stroke-width="1.5"/>'
            '<circle cx="34" cy="25" r="1.2" fill="#fde047"/>'
        )
        pupil_r = (
            '<circle cx="84" cy="25" r="9.4" fill="#ffffff" stroke="#181213" stroke-width="1.5"/>'
            '<path d="M74.6 25A9.4 9.4 0 0 1 93.4 25Z" fill="#18181b"/>'
            '<path d="M78.2 18.2L80.8 17.1V24.6H78.2Z" fill="#facc15"/>'
            '<path d="M89.8 18.2L87.2 17.1V24.6H89.8Z" fill="#facc15"/>'
            '<path d="M78.4 18.3Q84 14.8 89.6 18.3L88.2 20.1Q84 17.6 79.8 20.1Z" fill="#facc15"/>'
            '<line x1="74.6" y1="25" x2="93.4" y2="25" stroke="#181213" stroke-width="2.1"/>'
            '<circle cx="84" cy="25" r="3.1" fill="#ffffff" stroke="#181213" stroke-width="1.5"/>'
            '<circle cx="84" cy="25" r="1.2" fill="#fde047"/>'
        )
    elif mood == "masterball":
        pupil_l = (
            '<circle cx="34" cy="25" r="9.4" fill="#ffffff" stroke="#181213" stroke-width="1.5"/>'
            '<path d="M24.6 25A9.4 9.4 0 0 1 43.4 25Z" fill="#7c3aed"/>'
            '<circle cx="28.3" cy="20.1" r="2.6" fill="#ec4899"/>'
            '<circle cx="39.7" cy="20.1" r="2.6" fill="#ec4899"/>'
            '<path d="M31.1 22.8V17.8L34 20.8L36.9 17.8V22.8" stroke="#ffffff" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
            '<line x1="24.6" y1="25" x2="43.4" y2="25" stroke="#181213" stroke-width="2.1"/>'
            '<circle cx="34" cy="25" r="3.1" fill="#ffffff" stroke="#181213" stroke-width="1.5"/>'
            '<circle cx="34" cy="25" r="1.2" fill="#f0abfc"/>'
        )
        pupil_r = (
            '<circle cx="84" cy="25" r="9.4" fill="#ffffff" stroke="#181213" stroke-width="1.5"/>'
            '<path d="M74.6 25A9.4 9.4 0 0 1 93.4 25Z" fill="#7c3aed"/>'
            '<circle cx="78.3" cy="20.1" r="2.6" fill="#ec4899"/>'
            '<circle cx="89.7" cy="20.1" r="2.6" fill="#ec4899"/>'
            '<path d="M81.1 22.8V17.8L84 20.8L86.9 17.8V22.8" stroke="#ffffff" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
            '<line x1="74.6" y1="25" x2="93.4" y2="25" stroke="#181213" stroke-width="2.1"/>'
            '<circle cx="84" cy="25" r="3.1" fill="#ffffff" stroke="#181213" stroke-width="1.5"/>'
            '<circle cx="84" cy="25" r="1.2" fill="#f0abfc"/>'
        )
    elif mood == "mega_evo":
        mega_ico = (
            '<path d="M12.2 0.8C9.8 4.4 2.2 5.4 1.8 11.2C1.4 17.2 10.6 18.8 11.4 23.2C14.0 19.6 22.0 18.2 22.2 12.2C22.4 6.2 13.8 5.2 12.2 0.8Z" fill="#86efac" stroke="#22c55e" stroke-width="1.05" stroke-linejoin="round"/>'
            '<path d="M12.2 0.8C9.8 4.4 2.2 5.4 1.8 11.2Q7.0 9.6 14.8 7.8C13.6 5.0 12.7 2.8 12.2 0.8Z" fill="#fde047"/>'
            '<path d="M12.2 0.8C11.4 2.0 10.0 3.0 8.5 3.8Q10.8 4.4 13.0 4.0C12.7 2.9 12.4 1.8 12.2 0.8Z" fill="#fdba74"/>'
            '<path d="M1.8 11.2C1.6 15.2 7.2 17.0 10.4 19.6Q15.8 17.4 21.8 14.6Q14.0 13.0 1.8 11.2Z" fill="#7dd3fc"/>'
            '<path d="M10.4 19.6C11.0 21.0 11.2 22.2 11.4 23.2C13.8 19.8 19.8 18.4 21.6 14.4Q16.2 16.8 10.4 19.6Z" fill="#f9a8d4"/>'
            '<path d="M12.2 0.8C9.8 4.4 2.2 5.4 1.8 11.2C1.4 17.2 10.6 18.8 11.4 23.2C14.0 19.6 22.0 18.2 22.2 12.2C22.4 6.2 13.8 5.2 12.2 0.8Z" fill="none" stroke="#a7f3d0" stroke-width="0.9" stroke-linejoin="round"/>'
            '<polygon points="6.4,7.6 11.4,5.4 12.0,7.2 6.8,8.6" fill="#0f172a" stroke="#4ade80" stroke-width="0.7" stroke-linejoin="round"/>'
            '<polygon points="5.0,10.6 16.6,8.8 17.4,10.4 4.8,12.2" fill="#0f172a" stroke="#4ade80" stroke-width="0.7" stroke-linejoin="round"/>'
            '<polygon points="5.6,13.6 18.6,11.8 18.4,13.4 6.4,15.0" fill="#0f172a" stroke="#38bdf8" stroke-width="0.7" stroke-linejoin="round"/>'
            '<polygon points="11.4,16.4 17.6,15.2 12.8,18.8" fill="#0f172a" stroke="#818cf8" stroke-width="0.7" stroke-linejoin="round"/>'
        )
        pupil_l = (
            '<ellipse cx="34" cy="25" rx="9.4" ry="13.6" fill="#0f172a"/>'
            f'<g transform="translate(34 25) scale(0.76) translate(-12 -12)">{mega_ico}</g>'
        )
        pupil_r = (
            '<ellipse cx="84" cy="25" rx="9.4" ry="13.6" fill="#0f172a"/>'
            f'<g transform="translate(84 25) scale(0.76) translate(-12 -12)">{mega_ico}</g>'
        )
    elif mood == "z_crystal":
        z_ico = (
            '<path d="M12 2.2L23.2 10.6Q12 7.2 0.8 10.6Z" fill="#fefce8" stroke="#856404" stroke-width="1.2" stroke-linejoin="round"/>'
            '<polygon points="12,10.6 20.0,15.6 12,20.6 4.0,15.6" fill="#5c564b" stroke="#856404" stroke-width="1.0" stroke-linejoin="round"/>'
            '<path d="M4.8 10.8H19.2L12.6 15.8L19.2 20.6H4.8L11.4 15.0Z" fill="#fef08a" stroke="#856404" stroke-width="1.15" stroke-linejoin="round"/>'
            '<line x1="4.8" y1="10.8" x2="12" y2="20.6" stroke="#856404" stroke-width="0.75" stroke-opacity="0.75"/>'
            '<line x1="19.2" y1="10.8" x2="12" y2="20.6" stroke="#856404" stroke-width="0.75" stroke-opacity="0.75"/>'
        )
        pupil_l = (
            '<ellipse cx="34" cy="25" rx="9.4" ry="13.6" fill="#1e1708"/>'
            f'<g transform="translate(34 25) scale(0.74) translate(-12 -11.4)">{z_ico}</g>'
        )
        pupil_r = (
            '<ellipse cx="84" cy="25" rx="9.4" ry="13.6" fill="#1e1708"/>'
            f'<g transform="translate(84 25) scale(0.74) translate(-12 -11.4)">{z_ico}</g>'
        )
    elif mood == "dynamax":
        dmax_ico = (
            '<path d="M12 2.2L13.6 7.8L22.2 3.2L12 13.6L1.8 3.2L10.4 7.8Z" fill="#fce7f3" stroke="#ec4899" stroke-width="1.05" stroke-linejoin="round"/>'
            '<path d="M10.4 12.2L11.7 13.8L8.4 19.6Q5.0 19.8 1.8 21.8Q5.4 16.0 10.4 12.2Z" fill="#db2777" stroke="#f472b6" stroke-width="0.9" stroke-linejoin="round"/>'
            '<path d="M13.6 12.2L15.2 13.8L13.0 16.0L11.8 14.4Z" fill="#f9a8d4" stroke="#ec4899" stroke-width="0.7" stroke-linejoin="round"/>'
            '<path d="M16.0 14.6L17.6 16.4L14.6 18.8L13.4 17.0Z" fill="#f472b6" stroke="#ec4899" stroke-width="0.7" stroke-linejoin="round"/>'
            '<path d="M18.2 17.0Q20.4 19.4 22.2 21.8Q19.0 19.8 15.6 19.6L15.0 19.2Z" fill="#db2777" stroke="#f472b6" stroke-width="0.8" stroke-linejoin="round"/>'
        )
        pupil_l = (
            '<ellipse cx="34" cy="25" rx="9.4" ry="13.6" fill="#1c0814"/>'
            f'<g transform="translate(34 25) scale(0.76) translate(-12 -12)">{dmax_ico}</g>'
        )
        pupil_r = (
            '<ellipse cx="84" cy="25" rx="9.4" ry="13.6" fill="#1c0814"/>'
            f'<g transform="translate(84 25) scale(0.76) translate(-12 -12)">{dmax_ico}</g>'
        )
    elif mood == "move_physical":
        pupil_l = (
            '<ellipse cx="34" cy="25" rx="9.4" ry="13.6" fill="#ea430a"/>'
            '<g transform="translate(34 25) scale(0.82) translate(-14 -10)">'
            '<path d="M5 10L9.5 7.8L8.5 3.8L13 6.2L16.8 2.8L17.5 6.8L22.5 5.2L19.5 9.2L23.5 11.8L18.5 13L19.8 17.2L15 14.5L11.5 17.5L11.2 13.4L6.2 14.8L9 11.2Z" '
            'fill="#facc15" stroke="#fef08a" stroke-width="1.2" stroke-linejoin="round"/>'
            '<circle cx="14.2" cy="10.2" r="2.2" fill="#ea430a"/>'
            '</g>'
        )
        pupil_r = (
            '<ellipse cx="84" cy="25" rx="9.4" ry="13.6" fill="#ea430a"/>'
            '<g transform="translate(84 25) scale(0.82) translate(-14 -10)">'
            '<path d="M5 10L9.5 7.8L8.5 3.8L13 6.2L16.8 2.8L17.5 6.8L22.5 5.2L19.5 9.2L23.5 11.8L18.5 13L19.8 17.2L15 14.5L11.5 17.5L11.2 13.4L6.2 14.8L9 11.2Z" '
            'fill="#facc15" stroke="#fef08a" stroke-width="1.2" stroke-linejoin="round"/>'
            '<circle cx="14.2" cy="10.2" r="2.2" fill="#ea430a"/>'
            '</g>'
        )
    elif mood == "move_special":
        pupil_l = (
            '<ellipse cx="34" cy="25" rx="9.4" ry="13.6" fill="#1f62c4"/>'
            '<g transform="translate(34 25) scale(0.84) translate(-14 -10) rotate(-14 14 10)">'
            '<ellipse cx="14" cy="10" rx="8.8" ry="5.8" fill="none" stroke="#dbeafe" stroke-width="1.75"/>'
            '<ellipse cx="14" cy="10" rx="5.5" ry="3.5" fill="none" stroke="#ffffff" stroke-width="1.65"/>'
            '<ellipse cx="14" cy="10" rx="2.2" ry="1.35" fill="none" stroke="#ffffff" stroke-width="1.55"/>'
            '</g>'
        )
        pupil_r = (
            '<ellipse cx="84" cy="25" rx="9.4" ry="13.6" fill="#1f62c4"/>'
            '<g transform="translate(84 25) scale(0.84) translate(-14 -10) rotate(-14 14 10)">'
            '<ellipse cx="14" cy="10" rx="8.8" ry="5.8" fill="none" stroke="#dbeafe" stroke-width="1.75"/>'
            '<ellipse cx="14" cy="10" rx="5.5" ry="3.5" fill="none" stroke="#ffffff" stroke-width="1.65"/>'
            '<ellipse cx="14" cy="10" rx="2.2" ry="1.35" fill="none" stroke="#ffffff" stroke-width="1.55"/>'
            '</g>'
        )
    elif mood == "move_status":
        pupil_l = (
            '<ellipse cx="34" cy="25" rx="9.4" ry="13.6" fill="#7c7e82"/>'
            '<g transform="translate(34 25) scale(0.86) translate(-14 -10) rotate(-16 14 10)">'
            '<ellipse cx="14" cy="10" rx="7.6" ry="5.8" fill="none" stroke="#ffffff" stroke-width="1.65"/>'
            '<path d="M14 4.2A7.6 5.8 0 0 1 14 15.8C11.4 14.2 16.6 11.6 14 10C11.4 8.4 16.6 5.8 14 4.2Z" fill="#ffffff"/>'
            '</g>'
        )
        pupil_r = (
            '<ellipse cx="84" cy="25" rx="9.4" ry="13.6" fill="#7c7e82"/>'
            '<g transform="translate(84 25) scale(0.86) translate(-14 -10) rotate(-16 14 10)">'
            '<ellipse cx="14" cy="10" rx="7.6" ry="5.8" fill="none" stroke="#ffffff" stroke-width="1.65"/>'
            '<path d="M14 4.2A7.6 5.8 0 0 1 14 15.8C11.4 14.2 16.6 11.6 14 10C11.4 8.4 16.6 5.8 14 4.2Z" fill="#ffffff"/>'
            '</g>'
        )
    elif mood == "shiny_radar":
        pupil_l = (
            '<ellipse cx="34" cy="25" rx="9.4" ry="13.6" fill="#052e23"/>'
            '<circle cx="34" cy="25" r="7.6" fill="none" stroke="#34d399" stroke-width="1.15" stroke-opacity="0.88"/>'
            '<circle cx="34" cy="25" r="4.2" fill="none" stroke="#34d399" stroke-width="0.95" stroke-opacity="0.68"/>'
            '<line x1="26.4" y1="25" x2="41.6" y2="25" stroke="#10b981" stroke-width="0.6" stroke-opacity="0.45"/>'
            '<line x1="34" y1="17.4" x2="34" y2="32.6" stroke="#10b981" stroke-width="0.6" stroke-opacity="0.45"/>'
            '<g class="rotom-radar-sweep-l">'
            '<path d="M34 25L34 17.4A7.6 7.6 0 0 1 40.4 20.8Z" fill="#34d399" fill-opacity="0.38"/>'
            '<line x1="34" y1="25" x2="40.4" y2="20.8" stroke="#6ee7b7" stroke-width="1.5" stroke-linecap="round"/>'
            '</g>'
            '<circle class="rotom-radar-blip" cx="37.8" cy="21.2" r="1.75" fill="#fbbf24"/>'
            '<circle cx="34" cy="25" r="1.1" fill="#ecfdf5"/>'
        )
        pupil_r = (
            '<ellipse cx="84" cy="25" rx="9.4" ry="13.6" fill="#052e23"/>'
            '<circle cx="84" cy="25" r="7.6" fill="none" stroke="#34d399" stroke-width="1.15" stroke-opacity="0.88"/>'
            '<circle cx="84" cy="25" r="4.2" fill="none" stroke="#34d399" stroke-width="0.95" stroke-opacity="0.68"/>'
            '<line x1="76.4" y1="25" x2="91.6" y2="25" stroke="#10b981" stroke-width="0.6" stroke-opacity="0.45"/>'
            '<line x1="84" y1="17.4" x2="84" y2="32.6" stroke="#10b981" stroke-width="0.6" stroke-opacity="0.45"/>'
            '<g class="rotom-radar-sweep-r">'
            '<path d="M84 25L84 17.4A7.6 7.6 0 0 1 90.4 20.8Z" fill="#34d399" fill-opacity="0.38"/>'
            '<line x1="84" y1="25" x2="90.4" y2="20.8" stroke="#6ee7b7" stroke-width="1.5" stroke-linecap="round"/>'
            '</g>'
            '<circle class="rotom-radar-blip" cx="87.8" cy="21.2" r="1.75" fill="#fbbf24"/>'
            '<circle cx="84" cy="25" r="1.1" fill="#ecfdf5"/>'
        )
    elif mood == "shiny_charm":
        shiny_paths = (
            '<path d="M9.2 4.5 Q10.4 12.6 17.8 14.2 Q10.4 15.8 9.2 23.2 Q8.0 15.8 0.8 14.2 Q8.0 12.6 9.2 4.5 Z" fill="#ffffff"/>'
            '<path d="M17.6 1.0 Q18.4 5.4 23.0 6.4 Q18.4 7.4 17.6 11.8 Q16.8 7.4 12.2 6.4 Q16.8 5.4 17.6 1.0 Z" fill="#ffffff"/>'
        )
        pupil_l = (
            '<ellipse cx="34" cy="25" rx="9.0" ry="13.5" fill="#090b10"/>'
            f'<g transform="translate(34 25) scale(0.56) translate(-12 -12)">{shiny_paths}</g>'
        )
        pupil_r = (
            '<ellipse cx="84" cy="25" rx="9.0" ry="13.5" fill="#090b10"/>'
            f'<g transform="translate(84 25) scale(0.56) translate(-12 -12)">{shiny_paths}</g>'
        )
    elif mood == "compass":
        pupil_l = (
            '<ellipse cx="34" cy="25" rx="9.2" ry="13.6" fill="#1e3a5f"/>'
            '<circle cx="34" cy="25" r="7.4" fill="none" stroke="#93c5fd" stroke-width="1.2"/>'
            '<polygon points="34,17.2 37.2,25 30.8,25" fill="#ef4444"/>'
            '<polygon points="34,32.8 37.2,25 30.8,25" fill="#e2e8f0"/>'
            '<circle cx="34" cy="25" r="1.7" fill="#fbbf24" stroke="#181213" stroke-width="0.6"/>'
        )
        pupil_r = (
            '<ellipse cx="84" cy="25" rx="9.2" ry="13.6" fill="#1e3a5f"/>'
            '<circle cx="84" cy="25" r="7.4" fill="none" stroke="#93c5fd" stroke-width="1.2"/>'
            '<polygon points="84,17.2 87.2,25 80.8,25" fill="#ef4444"/>'
            '<polygon points="84,32.8 87.2,25 80.8,25" fill="#e2e8f0"/>'
            '<circle cx="84" cy="25" r="1.7" fill="#fbbf24" stroke="#181213" stroke-width="0.6"/>'
        )
    elif mood == "binoculars":
        pupil_l = (
            '<ellipse cx="34" cy="25" rx="8.8" ry="13.5" fill="#0e7490"/>'
            '<circle cx="34" cy="25" r="5.6" fill="#38bdf8" fill-opacity="0.72"/>'
            '<circle cx="31.8" cy="21.5" r="2.0" fill="#e0f2fe"/>'
        )
        pupil_r = (
            '<ellipse cx="84" cy="25" rx="8.8" ry="13.5" fill="#0e7490"/>'
            '<circle cx="84" cy="25" r="5.6" fill="#38bdf8" fill-opacity="0.72"/>'
            '<circle cx="81.8" cy="21.5" r="2.0" fill="#e0f2fe"/>'
        )
    elif mood == "ability_capsule":
        cap_ico = (
            '<g transform="rotate(38 12 12.5)">'
            '<rect x="9.6" y="1.4" width="4.8" height="2.8" rx="1.1" fill="#bae6fd" stroke="#18181b" stroke-width="1.1"/>'
            '<rect x="6.4" y="3.8" width="11.2" height="18.2" rx="5.6" fill="#e0e7ff"/>'
            '<path d="M6.4 9.0H17.6V16.4A5.6 5.6 0 0 1 6.4 16.4Z" fill="#60a5fa"/>'
            '<rect x="6.4" y="7.5" width="11.2" height="2.2" fill="#64748b"/>'
            '<path d="M6.4 14.0Q9.4 11.8 12.4 14.0T17.6 13.8V16.4A5.6 5.6 0 0 1 6.4 16.4Z" fill="#a855f7"/>'
            '<path d="M6.4 15.0Q9.6 12.4 12.6 15.0Q15.2 16.8 17.6 14.4V16.4A5.6 5.6 0 0 1 6.4 16.4Z" fill="#e879f9"/>'
            '<rect x="6.4" y="3.8" width="11.2" height="18.2" rx="5.6" fill="none" stroke="#18181b" stroke-width="1.25"/>'
            '<rect x="8.1" y="6.8" width="1.6" height="7.4" rx="0.8" fill="#ffffff" fill-opacity="0.72"/>'
            '<circle cx="9.2" cy="16.2" r="1.1" fill="#fae8ff" fill-opacity="0.88"/>'
            '</g>'
        )
        pupil_l = (
            '<ellipse cx="34" cy="25" rx="9.4" ry="13.6" fill="#0f172a"/>'
            f'<g transform="translate(34 25) scale(0.86) translate(-12 -12)">{cap_ico}</g>'
        )
        pupil_r = (
            '<ellipse cx="84" cy="25" rx="9.4" ry="13.6" fill="#0f172a"/>'
            f'<g transform="translate(84 25) scale(0.86) translate(-12 -12)">{cap_ico}</g>'
        )
    elif mood == "ability_patch":
        patch_ico = (
            '<g transform="rotate(-22 12 12)">'
            '<ellipse cx="12" cy="12" rx="9.6" ry="7.4" fill="#cffafe" stroke="#18181b" stroke-width="1.2"/>'
            '<ellipse cx="12" cy="12" rx="6.6" ry="5.0" fill="#67e8f9"/>'
            '<path d="M7.6 9.5Q12 7.2 16.2 9.4" stroke="#ffffff" stroke-width="1.1" stroke-linecap="round" fill="none" fill-opacity="0.75"/>'
            '<path d="M12 8.2Q13.3 10.6 15.8 11.4Q13.5 12.6 13.8 15.0Q12 13.6 10.2 15.0Q10.5 12.6 8.2 11.4Q10.7 10.6 12 8.2Z" fill="#fde047"/>'
            '<path d="M3.2 12.2C2.8 16.6 5.6 19.6 9.8 19.2C7.4 17.6 6.8 14.8 6.4 12.4C5.4 11.4 4.0 11.2 3.2 12.2Z" fill="#ffffff" stroke="#18181b" stroke-width="1.1" stroke-linejoin="round"/>'
            '<path d="M6.4 12.4C6.8 14.8 7.4 17.6 9.8 19.2C8.0 18.8 6.4 17.8 5.4 16.0Z" fill="#cbd5e1"/>'
            '</g>'
        )
        pupil_l = (
            '<ellipse cx="34" cy="25" rx="9.4" ry="13.6" fill="#0a1524"/>'
            f'<g transform="translate(34 25) scale(0.90) translate(-12 -12)">{patch_ico}</g>'
        )
        pupil_r = (
            '<ellipse cx="84" cy="25" rx="9.4" ry="13.6" fill="#0a1524"/>'
            f'<g transform="translate(84 25) scale(0.90) translate(-12 -12)">{patch_ico}</g>'
        )
    elif mood == "trophy_cup":
        cup_ico = (
            '<path d="M6.4 6.4H3.8Q3.2 11.4 7.4 12.2" fill="none" stroke="#fbbf24" stroke-width="1.5" stroke-linecap="round"/>'
            '<path d="M17.6 6.4H20.2Q20.8 11.4 16.6 12.2" fill="none" stroke="#fbbf24" stroke-width="1.5" stroke-linecap="round"/>'
            '<path d="M6.4 4.8H17.6V10.6Q17.6 15.4 12 15.8Q6.4 15.4 6.4 10.6Z" fill="#facc15" stroke="#b45309" stroke-width="1.0" stroke-linejoin="round"/>'
            '<path d="M8.6 6.2H10.6V12.2Q9.0 11.4 8.6 9.8Z" fill="#fef08a" fill-opacity="0.72"/>'
            '<rect x="10.4" y="15.4" width="3.2" height="3.2" fill="#f59e0b" stroke="#b45309" stroke-width="0.8"/>'
            '<rect x="7.4" y="18.2" width="9.2" height="2.6" rx="1.0" fill="#fbbf24" stroke="#b45309" stroke-width="0.9"/>'
            '<path d="M12 7.4L12.7 9.3L14.6 9.9L12.7 10.5L12 12.4L11.3 10.5L9.4 9.9L11.3 9.3Z" fill="#ffffff"/>'
        )
        pupil_l = (
            '<ellipse cx="34" cy="25" rx="9.4" ry="13.6" fill="#0c1224"/>'
            f'<g transform="translate(34 25) scale(0.86) translate(-12 -12)">{cup_ico}</g>'
        )
        pupil_r = (
            '<ellipse cx="84" cy="25" rx="9.4" ry="13.6" fill="#0c1224"/>'
            f'<g transform="translate(84 25) scale(0.86) translate(-12 -12)">{cup_ico}</g>'
        )
    elif mood == "league_medal":
        medal_ico = (
            '<polygon points="12,2.2 19.8,7.0 19.8,16.6 12,21.8 4.2,16.6 4.2,7.0" fill="#1e293b" stroke="#fbbf24" stroke-width="1.35" stroke-linejoin="round"/>'
            '<polygon points="12,4.4 17.6,8.0 17.6,15.6 12,19.4 6.4,15.6 6.4,8.0" fill="#334155" stroke="#e2e8f0" stroke-width="0.85" stroke-linejoin="round"/>'
            '<polygon points="12,6.4 16.0,12.0 12,17.6 8.0,12.0" fill="#38bdf8" stroke="#e0f2fe" stroke-width="0.8" stroke-linejoin="round"/>'
            '<polygon points="12,6.4 16.0,12.0 12,12.0" fill="#4ade80" fill-opacity="0.82"/>'
            '<polygon points="12,9.2 13.8,12.0 12,14.8 10.2,12.0" fill="#fef08a"/>'
            '<circle cx="10.8" cy="9.6" r="0.9" fill="#ffffff"/>'
        )
        pupil_l = (
            '<ellipse cx="34" cy="25" rx="9.4" ry="13.6" fill="#0a101d"/>'
            f'<g transform="translate(34 25) scale(0.84) translate(-12 -12)">{medal_ico}</g>'
        )
        pupil_r = (
            '<ellipse cx="84" cy="25" rx="9.4" ry="13.6" fill="#0a101d"/>'
            f'<g transform="translate(84 25) scale(0.84) translate(-12 -12)">{medal_ico}</g>'
        )
    elif mood == "trend_line":
        pupil_l = (
            '<ellipse cx="34" cy="25" rx="9.2" ry="13.6" fill="#0f172a"/>'
            '<line x1="26.5" y1="31.5" x2="41.5" y2="31.5" stroke="#334155" stroke-width="1"/>'
            '<polyline points="26.8,29.5 30.8,25 34.4,27 40.6,18" stroke="#4ade80" stroke-width="2.1" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            '<circle cx="40.6" cy="18" r="2.0" fill="#fef08a"/>'
        )
        pupil_r = (
            '<ellipse cx="84" cy="25" rx="9.2" ry="13.6" fill="#0f172a"/>'
            '<line x1="76.5" y1="31.5" x2="91.5" y2="31.5" stroke="#334155" stroke-width="1"/>'
            '<polyline points="76.8,29.5 80.8,25 84.4,27 90.6,18" stroke="#4ade80" stroke-width="2.1" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            '<circle cx="90.6" cy="18" r="2.0" fill="#fef08a"/>'
        )
    elif mood == "palette":
        pupil_l = (
            '<ellipse cx="34" cy="25" rx="9.2" ry="13.6" fill="#0f172a"/>'
            '<circle cx="34" cy="18.2" r="2.1" fill="#ef4444"/>'
            '<circle cx="39.8" cy="21.6" r="2.1" fill="#f59e0b"/>'
            '<circle cx="39.8" cy="28.4" r="2.1" fill="#facc15"/>'
            '<circle cx="34" cy="31.8" r="2.1" fill="#4ade80"/>'
            '<circle cx="28.2" cy="28.4" r="2.1" fill="#38bdf8"/>'
            '<circle cx="28.2" cy="21.6" r="2.1" fill="#a855f7"/>'
            '<circle cx="34" cy="25" r="1.8" fill="#f8fafc"/>'
        )
        pupil_r = (
            '<ellipse cx="84" cy="25" rx="9.2" ry="13.6" fill="#0f172a"/>'
            '<circle cx="84" cy="18.2" r="2.1" fill="#ef4444"/>'
            '<circle cx="89.8" cy="21.6" r="2.1" fill="#f59e0b"/>'
            '<circle cx="89.8" cy="28.4" r="2.1" fill="#facc15"/>'
            '<circle cx="84" cy="31.8" r="2.1" fill="#4ade80"/>'
            '<circle cx="78.2" cy="28.4" r="2.1" fill="#38bdf8"/>'
            '<circle cx="78.2" cy="21.6" r="2.1" fill="#a855f7"/>'
            '<circle cx="84" cy="25" r="1.8" fill="#f8fafc"/>'
        )
    elif mood == "clapper":
        pupil_l = (
            '<ellipse cx="34" cy="25" rx="9.2" ry="13.6" fill="#0f172a"/>'
            '<circle cx="34" cy="25" r="6.8" fill="none" stroke="#38bdf8" stroke-width="1.4"/>'
            '<circle cx="34" cy="25" r="3.4" fill="#0ea5e9"/>'
            '<circle cx="32.2" cy="22.8" r="1.4" fill="#e0f2fe"/>'
        )
        pupil_r = (
            '<ellipse cx="84" cy="25" rx="9.2" ry="13.6" fill="#0f172a"/>'
            '<circle cx="84" cy="25" r="6.8" fill="none" stroke="#38bdf8" stroke-width="1.4"/>'
            '<circle cx="84" cy="25" r="3.4" fill="#0ea5e9"/>'
            '<circle cx="82.2" cy="22.8" r="1.4" fill="#e0f2fe"/>'
        )
    elif mood == "studio_gear":
        gear_ico = (
            '<circle cx="12" cy="12" r="7.8" fill="none" stroke="#38bdf8" stroke-width="2.8" stroke-dasharray="3.0 3.12"/>'
            '<circle cx="12" cy="12" r="5.6" fill="#0ea5e9" stroke="#bae6fd" stroke-width="1.0"/>'
            '<circle cx="12" cy="12" r="2.8" fill="#fbbf24" stroke="#fef08a" stroke-width="0.9"/>'
            '<circle cx="12" cy="12" r="1.2" fill="#0c1322"/>'
        )
        pupil_l = (
            '<ellipse cx="34" cy="25" rx="9.4" ry="13.6" fill="#0c1322"/>'
            f'<g class="rotom-gear-spin-l"><g transform="translate(34 25) scale(0.84) translate(-12 -12)">{gear_ico}</g></g>'
        )
        pupil_r = (
            '<ellipse cx="84" cy="25" rx="9.4" ry="13.6" fill="#0c1322"/>'
            f'<g class="rotom-gear-spin-r"><g transform="translate(84 25) scale(0.84) translate(-12 -12)">{gear_ico}</g></g>'
        )
    elif mood == "pokeball":
        pupil_l = (
            '<circle cx="34" cy="25" r="9.4" fill="#ffffff" stroke="#181213" stroke-width="1.5"/>'
            '<path d="M24.6 25A9.4 9.4 0 0 1 43.4 25Z" fill="#ef4444"/>'
            '<line x1="24.6" y1="25" x2="43.4" y2="25" stroke="#181213" stroke-width="2.1"/>'
            '<circle cx="34" cy="25" r="3.1" fill="#ffffff" stroke="#181213" stroke-width="1.5"/>'
            '<circle cx="34" cy="25" r="1.2" fill="#38bdf8"/>'
        )
        pupil_r = (
            '<circle cx="84" cy="25" r="9.4" fill="#ffffff" stroke="#181213" stroke-width="1.5"/>'
            '<path d="M74.6 25A9.4 9.4 0 0 1 93.4 25Z" fill="#ef4444"/>'
            '<line x1="74.6" y1="25" x2="93.4" y2="25" stroke="#181213" stroke-width="2.1"/>'
            '<circle cx="84" cy="25" r="3.1" fill="#ffffff" stroke="#181213" stroke-width="1.5"/>'
            '<circle cx="84" cy="25" r="1.2" fill="#38bdf8"/>'
        )
    elif mood == "prism":
        tera_ico = (
            '<polygon points="12,0.8 14.4,7.6 21.8,6.2 16.8,10.6 16.8,13.4 21.8,17.8 14.4,16.4 12,23.2 9.6,16.4 2.2,17.8 7.2,13.4 7.2,10.6 2.2,6.2 9.6,7.6" '
            'fill="#99f6e4" stroke="#14b8a6" stroke-width="1.35" stroke-linejoin="miter"/>'
            '<polygon points="12,8.2 14.4,10.0 14.4,14.0 12,15.8 9.6,14.0 9.6,10.0" '
            'fill="#ffffff" stroke="#14b8a6" stroke-width="1.25" stroke-linejoin="miter"/>'
        )
        pupil_l = (
            '<ellipse cx="34" cy="25" rx="9.4" ry="13.6" fill="#06282a"/>'
            f'<g transform="translate(34 25) scale(0.84) translate(-12 -12)">{tera_ico}</g>'
        )
        pupil_r = (
            '<ellipse cx="84" cy="25" rx="9.4" ry="13.6" fill="#06282a"/>'
            f'<g transform="translate(84 25) scale(0.84) translate(-12 -12)">{tera_ico}</g>'
        )
    elif mood == "arceus":
        arc_ico = (
            '<circle cx="12" cy="12" r="7.2" fill="none" stroke="#facc15" stroke-width="1.8"/>'
            '<rect x="10.7" y="1.4" width="2.6" height="5.2" rx="1.1" fill="#fde047"/>'
            '<rect x="10.7" y="17.4" width="2.6" height="5.2" rx="1.1" fill="#fde047"/>'
            '<rect x="1.4" y="10.7" width="5.2" height="2.6" rx="1.1" fill="#fde047"/>'
            '<rect x="17.4" y="10.7" width="5.2" height="2.6" rx="1.1" fill="#fde047"/>'
            '<circle cx="12" cy="4.4" r="1.5" fill="#10b981"/>'
            '<circle cx="12" cy="19.6" r="1.5" fill="#10b981"/>'
            '<circle cx="4.4" cy="12" r="1.5" fill="#10b981"/>'
            '<circle cx="19.6" cy="12" r="1.5" fill="#10b981"/>'
            '<circle cx="12" cy="12" r="3.4" fill="#fde047" stroke="#f59e0b" stroke-width="0.9"/>'
            '<circle cx="10.9" cy="10.8" r="1.1" fill="#ffffff"/>'
        )
        pupil_l = (
            '<ellipse cx="34" cy="25" rx="9.4" ry="13.6" fill="#047857" stroke="#facc15" stroke-width="1.1"/>'
            f'<g transform="translate(34 25) scale(0.84) translate(-12 -12)">{arc_ico}</g>'
        )
        pupil_r = (
            '<ellipse cx="84" cy="25" rx="9.4" ry="13.6" fill="#047857" stroke="#facc15" stroke-width="1.1"/>'
            f'<g transform="translate(84 25) scale(0.84) translate(-12 -12)">{arc_ico}</g>'
        )
    elif mood in _LOOK_ID_TO_TYPE_DE:
        t_de = _LOOK_ID_TO_TYPE_DE[mood]
        t_bg = TYPE_ICON_BG.get(t_de, "#0ea5e9")
        t_inner = TYPE_ICONS_INNER.get(t_de, "")
        pupil_l = (
            f'<ellipse cx="34" cy="25" rx="9.4" ry="13.6" fill="{t_bg}"/>'
            f'<g transform="translate(34 25) scale(0.84) translate(-12 -12)">{t_inner}</g>'
        )
        pupil_r = (
            f'<ellipse cx="84" cy="25" rx="9.4" ry="13.6" fill="{t_bg}"/>'
            f'<g transform="translate(84 25) scale(0.84) translate(-12 -12)">{t_inner}</g>'
        )
    else:
        pupil_l = '<ellipse cx="34" cy="25" rx="8.8" ry="13.5" fill="#0ea5e9"/><ellipse cx="34" cy="22.5" rx="6.8" ry="9.5" fill="#38bdf8" fill-opacity="0.65"/><ellipse cx="31.5" cy="19.5" rx="2.6" ry="4.2" fill="#e0f2fe" fill-opacity="0.82"/>'
        pupil_r = '<ellipse cx="84" cy="25" rx="8.8" ry="13.5" fill="#0ea5e9"/><ellipse cx="84" cy="22.5" rx="6.8" ry="9.5" fill="#38bdf8" fill-opacity="0.65"/><ellipse cx="81.5" cy="19.5" rx="2.6" ry="4.2" fill="#e0f2fe" fill-opacity="0.82"/>'

    # Optional accessories layered cleanly over Rotom's face (preserved during shock & recovery!)
    accessory_svg = ""
    if mood == "glasses":
        accessory_svg = (
            '<g class="rotom-glasses" pointer-events="none">'
            '<rect x="14" y="9" width="38" height="30" rx="8" fill="#38bdf8" fill-opacity="0.10" stroke="#181213" stroke-width="2.6"/>'
            '<rect x="66" y="9" width="38" height="30" rx="8" fill="#38bdf8" fill-opacity="0.10" stroke="#181213" stroke-width="2.6"/>'
            '<path d="M52 21C55 18.5 63 18.5 66 21" stroke="#181213" stroke-width="2.6" stroke-linecap="round"/>'
            '<line x1="10" y1="20" x2="14" y2="20" stroke="#181213" stroke-width="2.6" stroke-linecap="round"/>'
            '<line x1="104" y1="20" x2="108" y2="20" stroke="#181213" stroke-width="2.6" stroke-linecap="round"/>'
            '<line x1="19" y1="14" x2="26" y2="11" stroke="#ffffff" stroke-width="1.8" stroke-linecap="round" stroke-opacity="0.72"/>'
            '<line x1="71" y1="14" x2="78" y2="11" stroke="#ffffff" stroke-width="1.8" stroke-linecap="round" stroke-opacity="0.72"/>'
            '</g>'
        )
    elif mood == "detective":
        accessory_svg = (
            '<g class="rotom-detective" pointer-events="none">'
            '<path d="M21 9C27 4.5 39 4.5 46 8.5" stroke="#181213" stroke-width="2.4" stroke-linecap="round"/>'
            '<circle cx="84" cy="24.5" r="18.5" fill="#fef08a" fill-opacity="0.10" stroke="#f59e0b" stroke-width="2.6"/>'
            '<circle cx="84" cy="24.5" r="16.2" stroke="#fde68a" stroke-width="0.9" stroke-opacity="0.75"/>'
            '<line x1="74" y1="14" x2="80" y2="10" stroke="#ffffff" stroke-width="1.8" stroke-linecap="round" stroke-opacity="0.75"/>'
            '<path d="M102.5 28C107 34 108 41 106 47" stroke="#f59e0b" stroke-width="1.8" stroke-dasharray="2.4 2" stroke-linecap="round"/>'
            '<circle cx="102.5" cy="27.5" r="2.1" fill="#fbbf24" stroke="#92400e" stroke-width="0.8"/>'
            '</g>'
        )
    elif mood == "cool":
        accessory_svg = (
            '<g class="rotom-shades" pointer-events="none">'
            '<path d="M13 13H53L49 36C48 39 45 41 41 41H22C18 41 15 39 14 35L13 13Z" fill="#090b10" fill-opacity="0.93" stroke="#181213" stroke-width="2.2"/>'
            '<path d="M65 13H105L104 35C103 39 100 41 96 41H77C73 41 70 39 69 36L65 13Z" fill="#090b10" fill-opacity="0.93" stroke="#181213" stroke-width="2.2"/>'
            '<path d="M52 16H66" stroke="#181213" stroke-width="3.2" stroke-linecap="round"/>'
            '<line x1="18" y1="18" x2="29" y2="35" stroke="#38bdf8" stroke-width="2.6" stroke-linecap="round" stroke-opacity="0.55"/>'
            '<line x1="25" y1="17" x2="32" y2="28" stroke="#ffffff" stroke-width="1.6" stroke-linecap="round" stroke-opacity="0.65"/>'
            '<line x1="70" y1="18" x2="81" y2="35" stroke="#38bdf8" stroke-width="2.6" stroke-linecap="round" stroke-opacity="0.55"/>'
            '<line x1="77" y1="17" x2="84" y2="28" stroke="#ffffff" stroke-width="1.6" stroke-linecap="round" stroke-opacity="0.65"/>'
            '</g>'
        )
    elif mood == "visor":
        accessory_svg = (
            '<g class="rotom-visor" pointer-events="none">'
            '<rect x="64" y="7" width="42" height="35" rx="9" fill="#38bdf8" fill-opacity="0.20" stroke="#38bdf8" stroke-width="2"/>'
            '<circle cx="85" cy="24.5" r="10" stroke="#fbbf24" stroke-width="1.3" stroke-dasharray="3 2.5"/>'
            '<line x1="85" y1="10" x2="85" y2="17" stroke="#fbbf24" stroke-width="1.3"/>'
            '<line x1="85" y1="32" x2="85" y2="39" stroke="#fbbf24" stroke-width="1.3"/>'
            '<line x1="70" y1="24.5" x2="77" y2="24.5" stroke="#fbbf24" stroke-width="1.3"/>'
            '<line x1="93" y1="24.5" x2="100" y2="24.5" stroke="#fbbf24" stroke-width="1.3"/>'
            '<line x1="106" y1="22" x2="114" y2="22" stroke="#38bdf8" stroke-width="2.4" stroke-linecap="round"/>'
            '</g>'
        )
    elif mood == "sleepy":
        accessory_svg = (
            '<g class="rotom-zzz" pointer-events="none">'
            '<text x="103" y="15" fill="#bae6fd" font-family="monospace" font-size="9" font-weight="700">z</text>'
            '<text x="109" y="9" fill="#e0f2fe" font-family="monospace" font-size="11" font-weight="800">Z</text>'
            '</g>'
        )
    elif mood == "crown":
        accessory_svg = (
            '<g class="rotom-crown" pointer-events="none">'
            '<path d="M44 13L47 3L54 9L59 1.5L64 9L71 3L74 13Z" fill="#fbbf24" stroke="#92400e" stroke-width="1.4" stroke-linejoin="round"/>'
            '<circle cx="59" cy="9.5" r="1.8" fill="#ef4444"/>'
            '<circle cx="50.5" cy="10.2" r="1.3" fill="#38bdf8"/>'
            '<circle cx="67.5" cy="10.2" r="1.3" fill="#38bdf8"/>'
            '</g>'
        )
    elif mood == "party":
        accessory_svg = (
            '<g class="rotom-party" pointer-events="none">'
            '<path d="M47 13.5L59 1.2L71 13.5Z" fill="#ec4899" stroke="#181213" stroke-width="1.3" stroke-linejoin="round"/>'
            '<line x1="51.5" y1="9" x2="66.5" y2="9" stroke="#38bdf8" stroke-width="2"/>'
            '<line x1="55" y1="5.5" x2="63" y2="5.5" stroke="#fde047" stroke-width="1.8"/>'
            '<circle cx="59" cy="1.5" r="2.6" fill="#fef08a" stroke="#ca8a04" stroke-width="0.9"/>'
            '<circle cx="43" cy="6" r="1.5" fill="#38bdf8"/>'
            '<circle cx="75" cy="6" r="1.5" fill="#fde047"/>'
            '</g>'
        )
    elif mood == "ghost":
        accessory_svg = (
            '<g class="rotom-ghost-wisp" pointer-events="none">'
            '<circle cx="12" cy="12" r="2.2" fill="#c084fc" fill-opacity="0.82"/>'
            '<circle cx="106" cy="11" r="2.5" fill="#e879f9" fill-opacity="0.82"/>'
            '<circle cx="103" cy="36" r="1.6" fill="#a855f7" fill-opacity="0.72"/>'
            '</g>'
        )
    elif mood == "type_grass":
        accessory_svg = (
            '<g pointer-events="none">'
            '<path d="M59 12C54 5 57 1 65 2C66 8 63 11 59 12Z" fill="#22c55e" stroke="#14532d" stroke-width="1.2"/>'
            '<path d="M59 12C63 7 69 6 72 9C68 12 63 13 59 12Z" fill="#4ade80" stroke="#14532d" stroke-width="1"/>'
            '</g>'
        )
    elif mood == "type_water":
        accessory_svg = (
            '<g pointer-events="none">'
            '<circle cx="12" cy="13" r="2.6" fill="#7dd3fc" fill-opacity="0.45" stroke="#e0f2fe" stroke-width="1"/>'
            '<circle cx="106" cy="10" r="3" fill="#7dd3fc" fill-opacity="0.45" stroke="#e0f2fe" stroke-width="1"/>'
            '<circle cx="102" cy="17" r="1.5" fill="#bae6fd" fill-opacity="0.7"/>'
            '</g>'
        )
    elif mood == "type_poison":
        accessory_svg = (
            '<g pointer-events="none">'
            '<circle cx="13" cy="14" r="2.6" fill="#a855f7" fill-opacity="0.75" stroke="#f3e8ff" stroke-width="0.9"/>'
            '<circle cx="105" cy="11" r="2.8" fill="#9333ea" fill-opacity="0.8" stroke="#f3e8ff" stroke-width="0.9"/>'
            '<circle cx="108" cy="19" r="1.6" fill="#c084fc"/>'
            '</g>'
        )
    elif mood == "type_bug":
        accessory_svg = (
            '<g pointer-events="none">'
            '<path d="M53 11C49 5 45 4 42 6" stroke="#181213" stroke-width="1.8" stroke-linecap="round"/>'
            '<circle cx="42" cy="6" r="2" fill="#84cc16" stroke="#181213" stroke-width="0.9"/>'
            '<path d="M65 11C69 5 73 4 76 6" stroke="#181213" stroke-width="1.8" stroke-linecap="round"/>'
            '<circle cx="76" cy="6" r="2" fill="#84cc16" stroke="#181213" stroke-width="0.9"/>'
            '</g>'
        )
    elif mood == "type_flying":
        accessory_svg = (
            '<g pointer-events="none">'
            '<path d="M16 14C9 10 5 12 4 17C8 17 11 18 14 21Z" fill="#e0e7ff" stroke="#4f46e5" stroke-width="1.1"/>'
            '<path d="M102 14C109 10 113 12 114 17C110 17 107 18 104 21Z" fill="#e0e7ff" stroke="#4f46e5" stroke-width="1.1"/>'
            '</g>'
        )
    elif mood == "type_fighting":
        accessory_svg = (
            '<g pointer-events="none">'
            '<path d="M40 11Q59 6 78 11" stroke="#f97316" stroke-width="3.2" stroke-linecap="round"/>'
            '<path d="M77 11L85 6M77 11L84 13" stroke="#f97316" stroke-width="2" stroke-linecap="round"/>'
            '</g>'
        )
    elif mood == "type_fairy":
        accessory_svg = (
            '<g pointer-events="none">'
            '<path d="M59 8L51 3L53 11Z" fill="#f472b6" stroke="#9d174d" stroke-width="1"/>'
            '<path d="M59 8L67 3L65 11Z" fill="#f472b6" stroke="#9d174d" stroke-width="1"/>'
            '<circle cx="59" cy="8" r="2.2" fill="#fef08a" stroke="#9d174d" stroke-width="0.9"/>'
            '</g>'
        )
    elif mood == "fire":
        accessory_svg = (
            '<g pointer-events="none">'
            '<path d="M59 1.2C61.8 4.2 64.2 6.4 64.2 9.4C64.2 11.8 61.9 13.2 59 13.2C56.1 13.2 53.8 11.8 53.8 9.4C53.8 6.8 55.8 5.2 57.1 3.6C57.5 5.2 58.2 5.6 59 1.2Z" fill="#f97316" stroke="#9a3412" stroke-width="1" stroke-linejoin="round"/>'
            '<path d="M59 5.2C60.6 7.0 61.6 8.3 61.6 10.0C61.6 11.4 60.5 12.2 59 12.2C57.5 12.2 56.4 11.4 56.4 10.0C56.4 8.5 57.6 7.1 59 5.2Z" fill="#fde047"/>'
            '<circle cx="13" cy="12" r="1.8" fill="#fb923c"/>'
            '<circle cx="105" cy="11" r="2.0" fill="#facc15"/>'
            '<circle cx="102" cy="18" r="1.2" fill="#f97316"/>'
            '</g>'
        )
    elif mood == "type_normal":
        accessory_svg = (
            '<g pointer-events="none">'
            '<path d="M51 11.5C49.5 8.5 52 5.5 55 6.5C56 3.5 62 3.5 63 6.5C66 5.5 68.5 8.5 67 11.5Z" fill="#f5f5dc" stroke="#78716c" stroke-width="1.1" stroke-linejoin="round"/>'
            '<circle cx="57" cy="8.2" r="1.4" fill="#ffffff"/>'
            '<path d="M12.5 10L13.3 12.2L15.5 13L13.3 13.8L12.5 16L11.7 13.8L9.5 13L11.7 12.2Z" fill="#fef3c7" stroke="#a8a29e" stroke-width="0.6"/>'
            '<path d="M105.5 9L106.3 11.2L108.5 12L106.3 12.8L105.5 15L104.7 12.8L102.5 12L104.7 11.2Z" fill="#fef3c7" stroke="#a8a29e" stroke-width="0.6"/>'
            '</g>'
        )
    elif mood == "type_electric":
        accessory_svg = (
            '<g pointer-events="none">'
            '<path d="M14.5 7.5L8.5 15H12.5L10 22L17 13.5H13L14.5 7.5Z" fill="#facc15" stroke="#a16207" stroke-width="0.9" stroke-linejoin="round"/>'
            '<path d="M103.5 7.5L109.5 15H105.5L108 22L101 13.5H105L103.5 7.5Z" fill="#facc15" stroke="#a16207" stroke-width="0.9" stroke-linejoin="round"/>'
            '<path d="M59 2.5L60.2 5.8L63.5 7L60.2 8.2L59 11.5L57.8 8.2L54.5 7L57.8 5.8Z" fill="#fef08a"/>'
            '</g>'
        )
    elif mood == "type_ice":
        accessory_svg = (
            '<g pointer-events="none">'
            '<polygon points="59,1.2 62,6.5 66.5,4.5 64.5,11.5 53.5,11.5 51.5,4.5 56,6.5" fill="#a5f3fc" stroke="#0891b2" stroke-width="1.05" stroke-linejoin="round"/>'
            '<polygon points="59,4.2 60.8,8.5 59,10.5 57.2,8.5" fill="#ffffff"/>'
            '<path d="M12 10V16M9.4 11.5L14.6 14.5M14.6 11.5L9.4 14.5" stroke="#e0f2fe" stroke-width="1.2" stroke-linecap="round"/>'
            '<path d="M106 9V15M103.4 10.5L108.6 13.5M108.6 10.5L103.4 13.5" stroke="#e0f2fe" stroke-width="1.2" stroke-linecap="round"/>'
            '</g>'
        )
    elif mood == "type_ground":
        accessory_svg = (
            '<g pointer-events="none">'
            '<polygon points="48,12 52.5,5.5 56,12" fill="#d97706" stroke="#78350f" stroke-width="1" stroke-linejoin="round"/>'
            '<polygon points="54.5,12 59,3.0 63.5,12" fill="#f59e0b" stroke="#78350f" stroke-width="1" stroke-linejoin="round"/>'
            '<polygon points="62,12 65.5,5.5 70,12" fill="#d97706" stroke="#78350f" stroke-width="1" stroke-linejoin="round"/>'
            '<circle cx="12" cy="14" r="2.0" fill="#d97706" stroke="#78350f" stroke-width="0.7"/>'
            '<circle cx="105" cy="12" r="2.2" fill="#f59e0b" stroke="#78350f" stroke-width="0.7"/>'
            '<circle cx="108" cy="18" r="1.3" fill="#fbbf24"/>'
            '</g>'
        )
    elif mood == "type_psychic":
        accessory_svg = (
            '<g pointer-events="none">'
            '<circle cx="59" cy="8.2" r="4.0" fill="#ec4899" stroke="#831843" stroke-width="1.1"/>'
            '<circle cx="59" cy="8.2" r="2.1" fill="#fbcfe8"/>'
            '<circle cx="57.8" cy="7.0" r="0.9" fill="#ffffff"/>'
            '<path d="M13 10C9.5 13 9.5 17 13 20" stroke="#f472b6" stroke-width="1.5" stroke-linecap="round" fill="none"/>'
            '<path d="M9.5 12C7.2 14 7.2 16 9.5 18" stroke="#fbcfe8" stroke-width="1.2" stroke-linecap="round" fill="none"/>'
            '<path d="M105 10C108.5 13 108.5 17 105 20" stroke="#f472b6" stroke-width="1.5" stroke-linecap="round" fill="none"/>'
            '<path d="M108.5 12C110.8 14 110.8 16 108.5 18" stroke="#fbcfe8" stroke-width="1.2" stroke-linecap="round" fill="none"/>'
            '</g>'
        )
    elif mood == "type_rock":
        accessory_svg = (
            '<g pointer-events="none">'
            '<polygon points="48,12 50,5.5 55.5,4.2 58,12" fill="#a8a29e" stroke="#44403c" stroke-width="1.05" stroke-linejoin="round"/>'
            '<polygon points="56.5,12 59.5,2.5 65,4.8 64,12" fill="#d4c059" stroke="#44403c" stroke-width="1.05" stroke-linejoin="round"/>'
            '<polygon points="62.5,12 66.5,6.2 70.5,8.5 69,12" fill="#78716c" stroke="#44403c" stroke-width="1.05" stroke-linejoin="round"/>'
            '<polygon points="10,13 13.5,11 15,14.5 11.5,16" fill="#a8a29e" stroke="#44403c" stroke-width="0.9"/>'
            '<polygon points="103,11 107,9.5 108.5,13 104.5,14.5" fill="#d4c059" stroke="#44403c" stroke-width="0.9"/>'
            '</g>'
        )
    elif mood == "type_dragon":
        accessory_svg = (
            '<g pointer-events="none">'
            '<path d="M51 12C46 9 43 5.5 41.5 1.8C45.5 3.2 49.5 5.8 53.5 10.5Z" fill="#6366f1" stroke="#1e1b4b" stroke-width="1.15" stroke-linejoin="round"/>'
            '<path d="M44 4.2C46.5 5.6 49 7.6 51.2 10.2" stroke="#fde047" stroke-width="1.0" stroke-linecap="round"/>'
            '<path d="M67 12C72 9 75 5.5 76.5 1.8C72.5 3.2 68.5 5.8 64.5 10.5Z" fill="#6366f1" stroke="#1e1b4b" stroke-width="1.15" stroke-linejoin="round"/>'
            '<path d="M74 4.2C71.5 5.6 69 7.6 66.8 10.2" stroke="#fde047" stroke-width="1.0" stroke-linecap="round"/>'
            '</g>'
        )
    elif mood == "type_dark":
        accessory_svg = (
            '<g pointer-events="none">'
            '<path d="M61.8 2.2A5.2 5.2 0 1 0 61.8 12.2A3.8 3.8 0 1 1 61.8 2.2Z" fill="#facc15" stroke="#181213" stroke-width="1.05" stroke-linejoin="round"/>'
            '<circle cx="12.5" cy="13" r="2.2" fill="#27272a" stroke="#ef4444" stroke-width="1.0"/>'
            '<circle cx="105.5" cy="12" r="2.4" fill="#27272a" stroke="#ef4444" stroke-width="1.0"/>'
            '</g>'
        )
    elif mood == "type_steel":
        accessory_svg = (
            '<g pointer-events="none">'
            '<polygon points="59,2.2 64.2,5.1 64.2,10.9 59,13.8 53.8,10.9 53.8,5.1" fill="#cbd5e1" stroke="#334155" stroke-width="1.15" stroke-linejoin="round"/>'
            '<circle cx="59" cy="8.0" r="2.3" fill="#475569" stroke="#f8fafc" stroke-width="0.9"/>'
            '<circle cx="12.5" cy="13" r="2.2" fill="#cbd5e1" stroke="#334155" stroke-width="1.0"/>'
            '<line x1="11.2" y1="13" x2="13.8" y2="13" stroke="#475569" stroke-width="0.9"/>'
            '<circle cx="105.5" cy="13" r="2.2" fill="#cbd5e1" stroke="#334155" stroke-width="1.0"/>'
            '<line x1="104.2" y1="13" x2="106.8" y2="13" stroke="#475569" stroke-width="0.9"/>'
            '</g>'
        )
    elif mood == "dynamax":
        accessory_svg = (
            '<g pointer-events="none">'
            '<ellipse cx="44" cy="6.2" rx="6.5" ry="2.6" fill="#ef4444" stroke="#fca5a5" stroke-width="0.8"/>'
            '<ellipse cx="59" cy="4.2" rx="7.2" ry="2.8" fill="#dc2626" stroke="#fecdd3" stroke-width="0.8"/>'
            '<ellipse cx="74" cy="6.2" rx="6.5" ry="2.6" fill="#ef4444" stroke="#fca5a5" stroke-width="0.8"/>'
            '</g>'
        )
    elif mood == "z_crystal":
        accessory_svg = (
            '<g pointer-events="none">'
            '<polygon points="59,1.2 61.8,5.6 59,10 56.2,5.6" fill="#fde047" stroke="#92400e" stroke-width="0.9"/>'
            '<circle cx="15" cy="11" r="1.6" fill="#fef08a"/>'
            '<circle cx="103" cy="11" r="1.6" fill="#fef08a"/>'
            '</g>'
        )
    elif mood == "binoculars":
        accessory_svg = (
            '<g pointer-events="none">'
            '<circle cx="34" cy="25" r="18" fill="none" stroke="#181213" stroke-width="2.6"/>'
            '<circle cx="84" cy="25" r="18" fill="none" stroke="#181213" stroke-width="2.6"/>'
            '<rect x="51" y="21.5" width="16" height="6" rx="2.5" fill="#181213"/>'
            '<circle cx="34" cy="25" r="15.4" fill="none" stroke="#fbbf24" stroke-width="0.9" stroke-dasharray="3 4"/>'
            '<circle cx="84" cy="25" r="15.4" fill="none" stroke="#fbbf24" stroke-width="0.9" stroke-dasharray="3 4"/>'
            '</g>'
        )
    elif mood == "arceus":
        accessory_svg = (
            '<g pointer-events="none">'
            '<circle cx="59" cy="7.5" r="4.1" fill="none" stroke="#facc15" stroke-width="1.4"/>'
            '<rect x="58.2" y="1.4" width="1.6" height="3.2" rx="0.6" fill="#fde047"/>'
            '<rect x="58.2" y="10.4" width="1.6" height="3.2" rx="0.6" fill="#fde047"/>'
            '<rect x="52.9" y="6.7" width="3.2" height="1.6" rx="0.6" fill="#fde047"/>'
            '<rect x="61.9" y="6.7" width="3.2" height="1.6" rx="0.6" fill="#fde047"/>'
            '<circle cx="59" cy="7.5" r="1.8" fill="#10b981" stroke="#fde047" stroke-width="0.6"/>'
            '<path d="M13 9.2L13.8 11.4L16 12.2L13.8 13L13 15.2L12.2 13L10 12.2L12.2 11.4Z" fill="#fde047"/>'
            '<path d="M105 9.2L105.8 11.4L108 12.2L105.8 13L105 15.2L104.2 13L102 12.2L104.2 11.4Z" fill="#fde047"/>'
            '</g>'
        )
    elif mood == "clapper":
        accessory_svg = (
            '<g pointer-events="none">'
            '<path d="M9 11V6H14M104 6H109V11M9 39V44H14M104 44H109V39" stroke="#f8fafc" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
            '<circle cx="102" cy="11.5" r="2.6" fill="#ef4444"/>'
            '<circle cx="102" cy="11.5" r="1.0" fill="#fecaca"/>'
            '</g>'
        )

    if mood == "happy":
        base_eyes_inner = (
            '<g class="rotom-happy-arcs">'
            '<g transform="rotate(-12 34 25)">'
            '<ellipse cx="34" cy="25" rx="14.5" ry="20.5" fill="#ffffff" stroke="#181213" stroke-width="2.2"/>'
            '<path d="M24 28C27 17 41 17 44 28" stroke="#0284c7" stroke-width="4.2" stroke-linecap="round"/>'
            '<circle cx="43" cy="14" r="2.2" fill="#fbbf24"/>'
            '</g>'
            '<g transform="rotate(12 84 25)">'
            '<ellipse cx="84" cy="25" rx="14.5" ry="20.5" fill="#ffffff" stroke="#181213" stroke-width="2.2"/>'
            '<path d="M74 28C77 17 91 17 94 28" stroke="#0284c7" stroke-width="4.2" stroke-linecap="round"/>'
            '<circle cx="75" cy="14" r="2.2" fill="#fbbf24"/>'
            '</g>'
            '</g>'
        )
    elif mood == "pixel":
        base_eyes_inner = (
            '<g class="rotom-eye-blink-group">'
            '<g class="rotom-eye-left">'
            '<rect x="19" y="8" width="29" height="34" fill="#ffffff" stroke="#181213" stroke-width="2.4" shape-rendering="crispEdges"/>'
            '<g class="rotom-iris-alive"><g class="rotom-iris-core">'
            '<rect x="26" y="14" width="15" height="22" fill="#0ea5e9" shape-rendering="crispEdges"/>'
            '<rect x="29" y="17" width="9" height="14" fill="#38bdf8" shape-rendering="crispEdges"/>'
            '<rect x="28" y="16" width="4" height="5" fill="#e0f2fe" shape-rendering="crispEdges"/>'
            '</g></g></g>'
            '<g class="rotom-eye-right">'
            '<rect x="70" y="8" width="29" height="34" fill="#ffffff" stroke="#181213" stroke-width="2.4" shape-rendering="crispEdges"/>'
            '<g class="rotom-iris-alive"><g class="rotom-iris-core">'
            '<rect x="77" y="14" width="15" height="22" fill="#0ea5e9" shape-rendering="crispEdges"/>'
            '<rect x="80" y="17" width="9" height="14" fill="#38bdf8" shape-rendering="crispEdges"/>'
            '<rect x="79" y="16" width="4" height="5" fill="#e0f2fe" shape-rendering="crispEdges"/>'
            '</g></g></g>'
            '</g>'
        )
    else:
        side_stroke = "#eab308" if mood == "arceus" else "#0284c7"
        base_eyes_inner = (
            '<g class="rotom-eye-blink-group">'
            '<g class="rotom-eye-left" transform="rotate(-14 34 25)">'
            '<ellipse cx="34" cy="25" rx="14.5" ry="20.5" fill="#ffffff" stroke="#181213" stroke-width="2.2"/>'
            f'<line x1="19.5" y1="25" x2="25.5" y2="25" stroke="{side_stroke}" stroke-width="2.2"/>'
            f'<line x1="42.5" y1="25" x2="48.5" y2="25" stroke="{side_stroke}" stroke-width="2.2"/>'
            '<g class="rotom-iris-alive">'
            '<g class="rotom-iris-core">'
            f'{pupil_l}'
            '</g>'
            '</g>'
            f'{lid_l}'
            '</g>'
            '<g class="rotom-eye-right" transform="rotate(14 84 25)">'
            '<ellipse cx="84" cy="25" rx="14.5" ry="20.5" fill="#ffffff" stroke="#181213" stroke-width="2.2"/>'
            f'<line x1="69.5" y1="25" x2="75.5" y2="25" stroke="{side_stroke}" stroke-width="2.2"/>'
            f'<line x1="92.5" y1="25" x2="98.5" y2="25" stroke="{side_stroke}" stroke-width="2.2"/>'
            '<g class="rotom-iris-alive">'
            '<g class="rotom-iris-core">'
            f'{pupil_r}'
            '</g>'
            '</g>'
            f'{lid_r}'
            '</g>'
            '</g>'
        )

    if shocked:
        # Look-matched > < squint stroke & micro-accents while keeping glasses/visor/crown/monocle/party/zzz intact!
        squint_color = "#0284c7"
        squint_ornament_l = ""
        squint_ornament_r = ""
        if mood == "love":
            squint_color = "#fb7185"
            squint_ornament_l = '<path d="M42 15.5C42 15.5 39.2 13.7 39.2 11.9C39.2 10.9 40 10.2 40.8 10.2C41.4 10.2 41.8 10.6 42 11.1C42.2 10.6 42.6 10.2 43.2 10.2C44 10.2 44.8 10.9 44.8 11.9C44.8 13.7 42 15.5 42 15.5Z" fill="#fb7185"/>'
            squint_ornament_r = '<path d="M76 15.5C76 15.5 73.2 13.7 73.2 11.9C73.2 10.9 74 10.2 74.8 10.2C75.4 10.2 75.8 10.6 76 11.1C76.2 10.6 76.6 10.2 77.2 10.2C78 10.2 78.8 10.9 78.8 11.9C78.8 13.7 76 15.5 76 15.5Z" fill="#fb7185"/>'
        elif mood in ("sparkle", "prism"):
            squint_color = "#14b8a6" if mood == "prism" else "#0284c7"
            squint_ornament_l = '<path d="M41.5 11.5L42.3 14.1L44.9 14.9L42.3 15.7L41.5 18.3L40.7 15.7L38.1 14.9L40.7 14.1Z" fill="#fef08a"/>'
            squint_ornament_r = '<path d="M76.5 11.5L77.3 14.1L79.9 14.9L77.3 15.7L76.5 18.3L75.7 15.7L73.1 14.9L75.7 14.1Z" fill="#fef08a"/>'
        elif mood == "crown":
            squint_color = "#d97706"
        elif mood == "arceus":
            squint_color = "#eab308"
        elif mood == "visor":
            squint_color = "#0ea5e9"
        elif mood == "pokeball":
            squint_color = "#ef4444"
        elif mood == "greatball":
            squint_color = "#2563eb"
        elif mood == "ultraball":
            squint_color = "#facc15"
        elif mood == "masterball":
            squint_color = "#7c3aed"
        elif mood == "mega_evo":
            squint_color = "#f472b6"
        elif mood == "z_crystal":
            squint_color = "#facc15"
        elif mood == "dynamax":
            squint_color = "#ec4899"
        elif mood in ("move_physical", "move_special", "move_status"):
            squint_color = {"move_physical": "#ea430a", "move_special": "#1f62c4", "move_status": "#9ca3af"}[mood]
        elif mood == "shiny_charm":
            squint_color = "#f8fafc"
        elif mood == "ability_capsule":
            squint_color = "#c084fc"
        elif mood == "ability_patch":
            squint_color = "#38bdf8"
        elif mood == "shiny_radar":
            squint_color = "#34d399"
        elif mood == "trophy_cup":
            squint_color = "#facc15"
        elif mood == "league_medal":
            squint_color = "#4ade80"
        elif mood in ("compass", "binoculars", "trend_line", "palette", "clapper", "studio_gear"):
            squint_color = "#38bdf8"
        elif mood in _LOOK_ID_TO_TYPE_DE:
            squint_color = TYPE_ICON_BG.get(_LOOK_ID_TO_TYPE_DE[mood], "#0284c7")
        elif mood == "party":
            squint_color = "#ec4899"

        shock_overlay = (
            '<g class="rotom-shock-overlay">'
            '<g transform="rotate(-12 34 25)">'
            '<ellipse cx="34" cy="25" rx="14.5" ry="20.5" fill="#ffffff" stroke="#181213" stroke-width="2.2"/>'
            f'<path d="M25 18L40 25L25 32" stroke="{squint_color}" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/>'
            f'{squint_ornament_l}'
            '</g>'
            '<g transform="rotate(12 84 25)">'
            '<ellipse cx="84" cy="25" rx="14.5" ry="20.5" fill="#ffffff" stroke="#181213" stroke-width="2.2"/>'
            f'<path d="M93 18L78 25L93 32" stroke="{squint_color}" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/>'
            f'{squint_ornament_r}'
            '</g>'
            '</g>'
        )
        return (
            '<svg class="rotom-eyes-svg" width="236" height="96" viewBox="0 0 118 48" fill="none" xmlns="http://www.w3.org/2000/svg">'
            '<path d="M36 44C36 22 46 8 59 8C72 8 82 22 82 44Z" fill="#181213"/>'
            f'{shock_overlay}'
            f'<g class="rotom-shock-recover">{base_eyes_inner}</g>'
            f'{accessory_svg}'
            '</svg>'
        )

    if happy_flash and mood != "happy":
        happy_overlay = (
            '<g class="rotom-shock-overlay">'
            '<g class="rotom-happy-arcs">'
            '<g transform="rotate(-12 34 25)">'
            '<ellipse cx="34" cy="25" rx="14.5" ry="20.5" fill="#ffffff" stroke="#181213" stroke-width="2.2"/>'
            '<path d="M24 28C27 17 41 17 44 28" stroke="#0284c7" stroke-width="4.2" stroke-linecap="round"/>'
            '<circle cx="43" cy="14" r="2.2" fill="#fbbf24"/>'
            '</g>'
            '<g transform="rotate(12 84 25)">'
            '<ellipse cx="84" cy="25" rx="14.5" ry="20.5" fill="#ffffff" stroke="#181213" stroke-width="2.2"/>'
            '<path d="M74 28C77 17 91 17 94 28" stroke="#0284c7" stroke-width="4.2" stroke-linecap="round"/>'
            '<circle cx="75" cy="14" r="2.2" fill="#fbbf24"/>'
            '</g>'
            '</g>'
            '</g>'
        )
        return (
            '<svg class="rotom-eyes-svg" width="236" height="96" viewBox="0 0 118 48" fill="none" xmlns="http://www.w3.org/2000/svg">'
            '<path d="M36 44C36 22 46 8 59 8C72 8 82 22 82 44Z" fill="#181213"/>'
            f'{happy_overlay}'
            f'<g class="rotom-shock-recover">{base_eyes_inner}</g>'
            f'{accessory_svg}'
            '</svg>'
        )

    return (
        '<svg class="rotom-eyes-svg" width="236" height="96" viewBox="0 0 118 48" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M36 44C36 22 46 8 59 8C72 8 82 22 82 44Z" fill="#181213"/>'
        f'{base_eyes_inner}'
        f'{accessory_svg}'
        '</svg>'
    )


SVG_ROTOM_MOUTH = (
    '<svg width="74" height="26" viewBox="0 0 58 20" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<path d="M4 3C11 18 47 18 54 3C41 6.5 17 6.5 4 3Z" fill="#e0f2fe" stroke="#38bdf8" stroke-width="2" stroke-linejoin="round"/>'
    '<line x1="20" y1="6" x2="20" y2="15" stroke="#0284c7" stroke-width="1.6"/>'
    '<line x1="29" y1="6.5" x2="29" y2="16" stroke="#0284c7" stroke-width="1.6"/>'
    '<line x1="38" y1="6" x2="38" y2="15" stroke="#0284c7" stroke-width="1.6"/>'
    '</svg>'
)


SVG_ROTOM_SPARK_ARC = (
    '<svg width="460" height="18" viewBox="0 0 460 18" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<path d="M6 10L54 6L76 13L124 4L156 12L214 3L248 13L304 5L348 12L404 5L454 10" '
    'stroke="#38bdf8" stroke-opacity="0.28" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
    '<path d="M6 10L54 6L76 13L124 4L156 12L214 3L248 13L304 5L348 12L404 5L454 10" '
    'stroke="#38bdf8" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
    '<path d="M62 11L118 5L150 12L212 4L254 12L316 6L386 11" '
    'stroke="#fef08a" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" stroke-opacity="0.92"/>'
    '</svg>'
)

st.set_page_config(
    page_title="Rotom Dex",
    page_icon=str(APPLE_ICON_PATH) if APPLE_ICON_PATH.exists() else ":material/auto_awesome:",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def _is_cloud_runtime() -> bool:
    return os.environ.get("ROTOM_DEX_CLOUD") == "1" or sys.platform != "darwin"


@st.cache_data(show_spinner=False)
def _apple_touch_icon_uri() -> str:
    if not APPLE_ICON_PATH.exists():
        return ""
    b64 = base64.b64encode(APPLE_ICON_PATH.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _configured_pin() -> str:
    try:
        pin = str(st.secrets.get("ROTOM_DEX_PIN", "")).strip()
        if pin:
            return pin
    except Exception:
        pass
    return os.environ.get("ROTOM_DEX_PIN", "").strip()


def _require_pin_if_configured() -> None:
    expected = _configured_pin()
    if not expected or st.session_state.get("_rdx_pin_ok"):
        return
    st.markdown(
        '<style>'
        'html,body,.stApp,[data-testid="stAppViewContainer"]{background:#000000 !important;color:#f2f3f5 !important;}'
        'header[data-testid="stHeader"],footer,[data-testid="stToolbar"]{display:none !important;}'
        '</style>'
        '<div style="max-width:360px;margin:12vh auto 0;padding:24px 22px 18px;border-radius:20px;'
        'background:#0a0b10;border:2px solid #d6362c;text-align:center;'
        'box-shadow:0 24px 60px rgba(0,0,0,0.88);">'
        '<div style="display:flex;justify-content:center;margin-bottom:8px;">'
        '<svg width="110" height="44" viewBox="0 0 118 48" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<g transform="rotate(-14 34 25)">'
        '<ellipse cx="34" cy="25" rx="13.8" ry="19.6" fill="#ffffff" stroke="#181213" stroke-width="2.4"/>'
        '<ellipse cx="34" cy="25" rx="7.6" ry="11.2" fill="#0ea5e9"/>'
        '<circle cx="31.5" cy="20" r="2.2" fill="#e0f2fe"/>'
        '</g>'
        '<g transform="rotate(14 84 25)">'
        '<ellipse cx="84" cy="25" rx="13.8" ry="19.6" fill="#ffffff" stroke="#181213" stroke-width="2.4"/>'
        '<ellipse cx="84" cy="25" rx="7.6" ry="11.2" fill="#0ea5e9"/>'
        '<circle cx="81.5" cy="20" r="2.2" fill="#e0f2fe"/>'
        '</g>'
        '</svg>'
        '</div>'
        '<div style="font-size:21px;font-weight:800;color:#ffffff;margin-bottom:4px;letter-spacing:-0.01em;">Rotom Dex</div>'
        '<div style="font-size:12.5px;color:#9ca3af;">Bitte PIN eingeben, um fortzufahren.</div>'
        '</div>',
        unsafe_allow_html=True,
    )
    _, mid, _ = st.columns([1, 1.35, 1])
    with mid:
        with st.form("_rdx_pin_form", clear_on_submit=False):
            entered = st.text_input(
                "PIN",
                type="password",
                key="_rdx_pin_input",
                label_visibility="collapsed",
                placeholder="PIN…",
            )
            submitted = st.form_submit_button("Entsperren", type="primary", width="stretch")
        if submitted:
            if hmac.compare_digest(entered.strip(), expected):
                st.session_state["_rdx_pin_ok"] = True
                st.rerun()
            else:
                st.error("Falsche PIN.")
    st.stop()


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


def _rotom_drawer_loader_html(label: str) -> str:
    return (
        '<div class="rotom-drawer-loader" aria-hidden="true">'
        '<svg width="44" height="44" viewBox="0 0 128 128" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<g class="rotom-core-ring-cw">'
        '<circle cx="64" cy="64" r="54" stroke="#38bdf8" stroke-width="5" stroke-dasharray="30 16" stroke-linecap="round"/>'
        '</g>'
        '<g class="rotom-core-ring-ccw">'
        '<circle cx="64" cy="64" r="40" stroke="#ef4444" stroke-width="5" stroke-dasharray="40 20" stroke-linecap="round"/>'
        '</g>'
        '<circle cx="64" cy="64" r="16" fill="#0f1115" stroke="#38bdf8" stroke-width="4"/>'
        '<path d="M66 54L59 65H64L62 74L69 63H64L66 54Z" fill="#fbbf24"/>'
        '</svg>'
        f'<div class="rotom-drawer-loader-lbl">{_esc(label)}</div>'
        '<div class="rotom-drawer-loader-track"><div class="rotom-drawer-loader-fill"></div></div>'
        '</div>'
    )


def _rotom_loader_hud_html(label: str) -> str:
    return (
        '<div class="rotom-switch-hud">'
        '<div class="rotom-core-stage">'
        '<span class="rotom-shockwave-ring"></span>'
        '<span class="rotom-shockwave-ring r2"></span>'
        '<svg width="196" height="196" viewBox="0 0 128 128" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<g class="rotom-core-ring-cw">'
        '<circle cx="64" cy="64" r="56" stroke="#38bdf8" stroke-width="2.6" stroke-dasharray="28 14 10 14" stroke-linecap="round"/>'
        '</g>'
        '<g class="rotom-core-ring-ccw">'
        '<circle cx="64" cy="64" r="44" stroke="#ef4444" stroke-width="2.6" stroke-dasharray="42 18 12 18" stroke-linecap="round"/>'
        '</g>'
        '<g class="rotom-spark-orbit-1">'
        '<circle cx="64" cy="8" r="4.2" fill="#38bdf8"/>'
        '<circle cx="64" cy="120" r="3.4" fill="#fbbf24"/>'
        '</g>'
        '<g class="rotom-spark-orbit-2">'
        '<circle cx="20" cy="64" r="3.6" fill="#ef4444"/>'
        '<circle cx="108" cy="64" r="3" fill="#e0f2fe"/>'
        '</g>'
        '<g class="rotom-core-body">'
        '<path d="M35 64A29 29 0 0 1 93 64Z" fill="#d6362c"/>'
        '<path d="M35 64A29 29 0 0 0 93 64Z" fill="#0f1115"/>'
        '<circle cx="64" cy="64" r="29" stroke="#2c303a" stroke-width="2"/>'
        '<line x1="35" y1="64" x2="51" y2="64" stroke="#181a1f" stroke-width="4.5"/>'
        '<line x1="77" y1="64" x2="93" y2="64" stroke="#181a1f" stroke-width="4.5"/>'
        '<circle cx="64" cy="64" r="13" fill="#0a0b0d" stroke="#38bdf8" stroke-width="2.5"/>'
        '<g class="rotom-core-bolt">'
        '<path d="M65.8 55.2L59.4 64.8H64L61.8 72.8L68.8 63.2H64.2L65.8 55.2Z" fill="#fbbf24"/>'
        '</g>'
        '</g>'
        '</svg>'
        '</div>'
        f'<div class="rotom-switch-label">{_esc(label)}</div>'
        '<div class="rotom-switch-bar-track"><div class="rotom-switch-bar-fill"></div></div>'
        '</div>'
    )


def _render_html(markup: str) -> None:
    compact = "".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(compact, unsafe_allow_html=True)


@st.cache_data(max_entries=1, show_spinner=False)
def _load_css_cached(mtime_ns: int) -> str:
    _ = mtime_ns
    try:
        return STYLES_PATH.read_text(encoding="utf-8")
    except OSError:
        return ""


def _inject_styles(skin_id: str = "rotom_red") -> None:
    mtime_ns = STYLES_PATH.stat().st_mtime_ns if STYLES_PATH.exists() else 0
    css = _load_css_cached(mtime_ns)
    if css:
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
    skin_css = build_skin_css(skin_id)
    if skin_css:
        st.markdown(f"<style>{skin_css}</style>", unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def _get_catalog() -> list[dict[str, Any]]:
    return load_catalog()


@st.cache_data(show_spinner=False)
def _get_evolution_chains() -> dict[str, Any]:
    if not EVO_CHAINS_PATH.exists():
        return {"species_to_chain": {}, "chains": {}}
    try:
        return json.loads(EVO_CHAINS_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"species_to_chain": {}, "chains": {}}


def _extract_evo_paths(nodes: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """Wandelt den Entwicklungsbaum in klare lineare Pfade (Root -> ... -> Leaf) um."""
    paths: list[list[dict[str, Any]]] = []

    def dfs(node: dict[str, Any], prefix: list[dict[str, Any]]) -> None:
        cur = prefix + [node]
        children = node.get("evolves_to") or []
        if not children:
            paths.append(cur)
        else:
            for ch in children:
                dfs(ch, cur)

    for root in nodes:
        dfs(root, [])
    return paths


def _render_evolution_chain(
    item: dict[str, Any],
    entries: dict[str, dict[str, Any]],
    lang: str,
) -> None:
    evo_data = _get_evolution_chains()
    cid = evo_data.get("species_to_chain", {}).get(str(item["dex_num"]))
    roots = evo_data.get("chains", {}).get(cid, []) if cid else []
    if not roots:
        return

    paths = _extract_evo_paths(roots)
    if not paths:
        return

    catalog = _get_catalog()
    base_by_dex = {c["dex_num"]: c for c in catalog if c["form_category"] == "Basis"}

    # Collect unique dex numbers in this family for progress summary
    family_nums = sorted({n["dex_num"] for path in paths for n in path})
    fam_caught = sum(1 for num in family_nums if entries.get(f"{num:04d}", {}).get("caught"))
    fam_total = len(family_nums)
    fam_missing = fam_total - fam_caught

    if fam_total == 1:
        summary_txt = "Keine Entwicklung" if lang == "de" else "Does not evolve"
    else:
        summary_txt = (
            f"{fam_caught} / {fam_total} gefangen · noch {fam_missing} offen"
            if lang == "de"
            else f"{fam_caught} / {fam_total} caught · {fam_missing} left"
        )

    rows_html: list[str] = []
    for path in paths:
        step_parts: list[str] = []
        for idx, node in enumerate(path):
            dnum = node["dex_num"]
            sp = base_by_dex.get(dnum)
            if sp is None:
                continue
            if idx > 0:
                cond = node["cond_de"] if lang == "de" else node["cond_en"]
                cond_html = f'<span class="qe-evo-cond">{_esc(cond)}</span>' if cond else ""
                step_parts.append(f'<div class="qe-evo-step">{cond_html}<span>→</span></div>')

            is_cur = dnum == item["dex_num"]
            is_c = bool(entries.get(sp["id"], {}).get("caught"))
            cls = "qe-evo-node"
            if is_cur:
                cls += " is-current"
            cls += " is-caught" if is_c else " is-missing"
            dot = "amber" if is_c else "muted"
            sp_name = _display_name(sp, lang)
            step_parts.append(
                f'<div class="{cls}">'
                f'<img class="qe-evo-sprite" src="{_esc(sp["sprite_shiny"])}" '
                f'onerror="this.onerror=null;this.src=\'{_esc(sp["sprite_shiny_fallback"])}\';" alt="{_esc(sp_name)}" />'
                f'<div class="qe-evo-meta">'
                f'<span class="qe-evo-name"><span class="status-dot {dot}"></span>{_esc(sp_name)}</span>'
                f'<span class="qe-evo-num">#{dnum:04d}</span>'
                f'</div></div>'
            )
        rows_html.append(f'<div class="qe-evo-row">{"".join(step_parts)}</div>')

    title_lbl = "Entwicklungsreihe" if lang == "de" else "Evolution Line"
    evo_html = f"""
    <div class="qe-evo-section">
        <div class="qe-evo-header">
            <span>{title_lbl}</span>
            <span class="qe-evo-summary">{_esc(summary_txt)}</span>
        </div>
        <div class="qe-evo-paths">{"".join(rows_html)}</div>
    </div>
    """
    _render_html(evo_html)


def _display_name(item: dict[str, Any], lang: str) -> str:
    return item["name_de"] if lang == "de" else item["name_en"]


def _display_form(item: dict[str, Any], lang: str) -> str:
    return item["form_name_de"] if lang == "de" else item["form_name_en"]


def _display_region(item: dict[str, Any], lang: str) -> str:
    return item["region"] if lang == "de" else item.get("region_en", item["region"])


def _display_types(item: dict[str, Any], lang: str) -> list[str]:
    return item["types_de"] if lang == "de" else item["types_en"]


def _type_pill_html(type_de: str, label: str) -> str:
    c = TYPE_COLORS.get(type_de, "#94A3B8")
    return (
        f'<span class="type-pill" style="background:{c}20; border-color:{c}59; color:{c};">'
        f'{_esc(label)}</span>'
    )


def _reset_all_filters() -> None:
    for k in (
        "flt_search", "flt_status", "flt_forms", "flt_regions",
        "flt_types", "flt_type1", "flt_type2", "flt_type_all", "flt_special", "flt_game",
        "flt_method", "flt_sort", "grid_page", "_persisted_filters",
    ):
        st.session_state.pop(k, None)


def _render_editorial_header(
    catalog: list[dict[str, Any]],
    entries: dict[str, dict[str, Any]],
    lang: str,
    *,
    show_rotom_notes: bool = True,
    blink_cls: str = "",
    eye_mood: str = "normal",
    eye_shocked: bool = False,
    eye_happy_flash: bool = False,
    spark_cls: str = "",
) -> None:
    base_items = [c for c in catalog if c["form_category"] == "Basis"]
    base_caught = sum(1 for c in base_items if entries.get(c["id"], {}).get("caught"))
    base_total = len(base_items)
    base_pct = (base_caught / base_total * 100.0) if base_total else 0.0
    remaining = max(0, base_total - base_caught)

    all_caught = sum(1 for c in catalog if entries.get(c["id"], {}).get("caught"))
    all_total = len(catalog)
    all_pct = (all_caught / all_total * 100.0) if all_total else 0.0

    sub_text = (
        f"Gen 1–9 · Basis {base_caught}/{base_total} · Inkl. Formen {all_caught}/{all_total} ({all_pct:.1f}%)"
        if lang == "de"
        else f"Gen 1–9 · Base {base_caught}/{base_total} · Incl. Forms {all_caught}/{all_total} ({all_pct:.1f}%)"
    )

    rotom_line_html = ""
    if show_rotom_notes:
        if remaining == 0:
            r_msg = "Unglaublich — 100 % National Shiny Living Dex komplett!" if lang == "de" else "Incredible — 100% National Shiny Living Dex complete!"
        else:
            next_ms = ((base_caught // 10) + 1) * 10
            to_ms = next_ms - base_caught
            r_msg = (
                f"Noch {remaining} Shinys bis 100 % · {to_ms} bis zum {next_ms}er-Meilenstein"
                if lang == "de"
                else f"{remaining} Shinies to 100% · {to_ms} to {next_ms} milestone"
            )
        rotom_line_html = (
            f'<div class="rotom-bzzzt">'
            f'<span class="rotom-pulse-dot"></span>'
            f'<span class="rotom-bzzzt-tag">BZZZT!</span>'
            f'<span>{_esc(r_msg)}</span>'
            f'</div>'
        )

    is_cloud = _is_cloud_runtime()
    header_sig = f"{eye_mood}|{blink_cls}|{spark_cls}|{int(eye_shocked)}|{int(eye_happy_flash)}|{base_caught}|{base_total}|{sub_text}|pwr{int(not is_cloud)}"
    pwr_title = "Rotom-Pokédex ausschalten" if lang == "de" else "Power off Rotom Pokédex"
    power_btn_html = (
        ""
        if is_cloud
        else (
            f'<button type="button" class="rotom-power-hw-btn" title="{_esc(pwr_title)}" aria-label="{_esc(pwr_title)}">'
            '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            '<path d="M12 2.5v9.5"/>'
            '<path d="M18.36 6.64a9 9 0 1 1-12.73 0"/>'
            '</svg>'
            '</button>'
        )
    )
    header_html = f"""
    <div class="rotom-chassis-top" data-portal-sig="{_esc(header_sig)}">
        <div class="rotom-chassis-left">
            <div class="rotom-speakers" aria-hidden="true">
                <span class="rotom-spk-dot"></span>
                <span class="rotom-spk-dot"></span>
            </div>
            <div class="rotom-pdx-cluster" aria-hidden="true">
                <span class="rotom-pdx-lens"></span>
                <div class="rotom-pdx-leds">
                    <span class="rotom-pdx-led is-r"></span>
                    <span class="rotom-pdx-led is-y"></span>
                    <span class="rotom-pdx-led is-g"></span>
                </div>
            </div>
        </div>
        <div class="rotom-eyes-center" aria-hidden="true">
            <div class="rotom-eyes-switch {blink_cls}">
                <div class="rotom-eyes-idle">{_rotom_eyes_svg(eye_mood, shocked=eye_shocked, happy_flash=eye_happy_flash)}</div>
            </div>
            <div class="rotom-mouth">{SVG_ROTOM_MOUTH}</div>
        </div>
        <div class="rotom-chassis-right">
            <div class="rotom-header-progress">
                <div class="rotom-header-count">{base_caught} <span>/ {base_total} · {base_pct:.1f}%</span></div>
                <div class="rotom-header-bar">
                    <div class="rotom-header-bar-fill" style="width:{min(100.0, base_pct):.2f}%;"></div>
                </div>
            </div>
            <span class="rotom-cam-lens" aria-hidden="true"></span>
            {power_btn_html}
            <div class="rotom-speakers" aria-hidden="true">
                <span class="rotom-spk-dot"></span>
                <span class="rotom-spk-dot"></span>
            </div>
        </div>
        {f'<div class="rotom-chassis-spark-wrap" aria-hidden="true"><div class="rotom-chassis-spark {spark_cls}">{SVG_ROTOM_SPARK_ARC}</div></div>' if spark_cls else ''}
    </div>
    """
    _render_html(header_html)


def _get_sprite_urls(item: dict[str, Any]) -> dict[str, str]:
    shiny_home = item["sprite_shiny"]
    shiny_fb = item["sprite_shiny_fallback"]
    normal_home = shiny_home.replace("/shiny/", "/")
    normal_fb = shiny_fb.replace("/shiny/", "/")
    pid = item.get("pokeapi_id", item["dex_num"])
    return {
        "normal_home": normal_home,
        "normal_fb": normal_fb,
        "shiny_home": shiny_home,
        "shiny_fb": shiny_fb,
        "normal_anim": f"https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/showdown/{pid}.gif",
        "shiny_anim": f"https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/showdown/shiny/{pid}.gif",
    }


@st.cache_data(show_spinner=False)
def _get_details_catalog() -> dict[str, Any]:
    return load_details_catalog()


@st.cache_data(show_spinner=False)
def _get_species_meta() -> dict[str, dict[str, Any]]:
    return load_species_meta()


def _render_species_meta_and_catch_calc(
    active_item: dict[str, Any],
    sp_meta: dict[str, Any],
    lang: str,
) -> None:
    cap_rate = int(sp_meta.get("capture_rate", 45))
    gender_rate = int(sp_meta.get("gender_rate", -1))
    has_gdiff = bool(sp_meta.get("has_gender_differences", False))
    ginfo = format_gender_info(gender_rate, lang=lang)

    # Visual gender bar (blue for male, pink for female, neutral for genderless)
    if ginfo["genderless"]:
        gbar_html = '<div style="height:6px;border-radius:999px;background:#262932;width:100%;margin-top:6px;"></div>'
    else:
        mp = ginfo["male_pct"]
        fp = ginfo["female_pct"]
        gbar_html = (
            '<div style="height:6px;border-radius:999px;overflow:hidden;display:flex;width:100%;margin-top:6px;background:#181a1f;">'
            f'<div style="width:{mp:.1f}%;background:#38bdf8;"></div>'
            f'<div style="width:{fp:.1f}%;background:#fb7185;"></div>'
            '</div>'
        )

    cap_pct_bar = min(100.0, cap_rate / 255.0 * 100.0)
    cap_color = "#4ade80" if cap_rate >= 150 else ("#fbbf24" if cap_rate >= 45 else "#f87171")
    gdiff_badge = (
        '<span class="pill pill-blue">Optischer Unterschied</span>'
        if has_gdiff
        else ""
    )

    _render_html(
        f'<div class="qe-wiki-card" style="margin-bottom:0.65rem;">'
        f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:1.15rem;align-items:center;">'
        f'<div>'
        f'<div style="display:flex;align-items:center;justify-content:space-between;gap:0.5rem;">'
        f'<span style="font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:0.06em;color:#8a8f98;">{"Fangrate" if lang == "de" else "Capture Rate"}</span>'
        f'<span style="font-family:var(--font-mono);font-size:13.5px;font-weight:700;color:#f2f3f5;">{cap_rate} <span style="color:#565b65;font-weight:400;">/ 255</span></span>'
        f'</div>'
        f'<div style="height:6px;border-radius:999px;overflow:hidden;background:#181a1f;margin-top:6px;">'
        f'<div style="width:{cap_pct_bar:.1f}%;height:100%;background:{cap_color};border-radius:999px;"></div>'
        f'</div>'
        f'</div>'
        f'<div>'
        f'<div style="display:flex;align-items:center;justify-content:space-between;gap:0.5rem;flex-wrap:wrap;">'
        f'<span style="font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:0.06em;color:#8a8f98;">{"Geschlecht" if lang == "de" else "Gender"} {gdiff_badge}</span>'
        f'<span style="font-family:var(--font-mono);font-size:12.5px;font-weight:600;color:#f2f3f5;">{_esc(ginfo["label"])}</span>'
        f'</div>'
        f'{gbar_html}'
        f'</div>'
        f'</div>'
        f'</div>'
    )

    # Interactive Pokéball / Premierball Catch-Rate Calculator (Gen 1–9)
    _render_html(
        '<div class="qe-section-label" style="margin-top:0.2rem;">'
        '<span>Pokéball / Premierball Catch-Rate-Rechner</span>'
        '<span class="qe-section-meta">Ball-Faktor 1,0× · Gen 1–9</span>'
        '</div>'
    )
    ed_ids = [e["id"] for e in CATCH_EDITIONS]
    ed_lbls = {e["id"]: e["label"] for e in CATCH_EDITIONS}
    cc1, cc2 = st.columns([1.45, 1.35], vertical_alignment="center")
    with cc1:
        sel_ed = st.selectbox(
            "Edition / Generation",
            options=ed_ids,
            format_func=lambda k: ed_lbls.get(k, k),
            label_visibility="collapsed",
            key=f"dlg_catch_ed_{active_item['id']}",
        )
    with cc2:
        st_ids = [s[0] for s in STATUS_OPTIONS]
        st_lbls = dict(STATUS_OPTIONS)
        sel_status = st.segmented_control(
            "Status",
            options=st_ids,
            default="none",
            format_func=lambda k: st_lbls.get(k, k),
            label_visibility="collapsed",
            key=f"dlg_catch_st_{active_item['id']}",
        ) or "none"

    hp_c1, hp_c2 = st.columns([2.4, 0.95], vertical_alignment="center")
    with hp_c2:
        one_hp = st.toggle(
            "1 KP (Trugschlag)",
            value=False,
            key=f"dlg_catch_1hp_{active_item['id']}",
        )
    with hp_c1:
        hp_pct = st.slider(
            "Verbleibende KP (%)",
            min_value=1,
            max_value=100,
            value=1 if one_hp else 100,
            step=1,
            format="%d %% KP",
            disabled=one_hp,
            label_visibility="collapsed",
            key=f"dlg_catch_hp_{active_item['id']}",
        )

    res = calculate_pokeball_catch_rate(
        cap_rate,
        edition_id=sel_ed,
        hp_pct=float(hp_pct),
        one_hp=one_hp,
        status=sel_status,
    )
    pct_val = res["pct"]
    pct_color = "#4ade80" if pct_val >= 35 else ("#fbbf24" if pct_val >= 12 else "#f87171")
    avg_txt = f"{res['avg_balls']:.1f}" if res["avg_balls"] < 999 else "999+"
    hp_tag = "1 KP" if one_hp else f"{hp_pct} % KP"

    _render_html(
        f'<div class="qe-wiki-card" style="margin-top:0.25rem;margin-bottom:0.65rem;">'
        f'<div style="display:grid;grid-template-columns:repeat(5,1fr);gap:0.65rem;text-align:center;">'
        f'<div><div style="font-size:10px;text-transform:uppercase;letter-spacing:0.05em;color:#8a8f98;">Pro Ball ({_esc(hp_tag)})</div>'
        f'<div style="font-family:var(--font-mono);font-size:20px;font-weight:700;color:{pct_color};margin-top:2px;">{pct_val:.1f} %</div></div>'
        f'<div><div style="font-size:10px;text-transform:uppercase;letter-spacing:0.05em;color:#8a8f98;">Ø Bälle</div>'
        f'<div style="font-family:var(--font-mono);font-size:18px;font-weight:700;color:#f2f3f5;margin-top:3px;">{avg_txt}</div></div>'
        f'<div><div style="font-size:10px;text-transform:uppercase;letter-spacing:0.05em;color:#8a8f98;">Nach 5 Bällen</div>'
        f'<div style="font-family:var(--font-mono);font-size:16px;font-weight:600;color:#cbd5e1;margin-top:4px;">{res["p5_pct"]:.1f} %</div></div>'
        f'<div><div style="font-size:10px;text-transform:uppercase;letter-spacing:0.05em;color:#8a8f98;">Nach 10 Bällen</div>'
        f'<div style="font-family:var(--font-mono);font-size:16px;font-weight:600;color:#cbd5e1;margin-top:4px;">{res["p10_pct"]:.1f} %</div></div>'
        f'<div><div style="font-size:10px;text-transform:uppercase;letter-spacing:0.05em;color:#8a8f98;">Nach 20 Bällen</div>'
        f'<div style="font-family:var(--font-mono);font-size:16px;font-weight:600;color:#cbd5e1;margin-top:4px;">{res["p20_pct"]:.1f} %</div></div>'
        f'</div>'
        f'<div style="font-size:11px;color:#8a8f98;margin-top:0.55rem;padding-top:0.45rem;border-top:1px solid #181a1f;">'
        f'{_esc(res["formula_note_de"])}'
        f'</div>'
        f'</div>'
    )


@st.cache_data(show_spinner=False)
def _get_encounters_cached(pokeapi_id: int) -> list[dict[str, Any]]:
    return fetch_encounters_by_game(pokeapi_id)


def _stat_bar_color(val: int) -> str:
    if val < 50:
        return "#ef4444"
    if val < 80:
        return "#f97316"
    if val < 105:
        return "#eab308"
    if val < 130:
        return "#22c55e"
    return "#38bdf8"


def _render_stats_card(
    active_item: dict[str, Any],
    base_item: dict[str, Any] | None,
    details_map: dict[str, Any],
    lang: str,
) -> None:
    cur_det = details_map.get(str(active_item["pokeapi_id"]), {})
    stats = cur_det.get("stats", {})
    base_stats = (
        details_map.get(str(base_item["pokeapi_id"]), {}).get("stats", {})
        if (base_item is not None and base_item["id"] != active_item["id"])
        else None
    )

    labels = (
        [("hp", "KP"), ("atk", "Angriff"), ("def", "Verteidigung"), ("spa", "Sp.-Angr."), ("spd", "Sp.-Vert."), ("spe", "Initiative")]
        if lang == "de"
        else [("hp", "HP"), ("atk", "Attack"), ("def", "Defense"), ("spa", "Sp. Atk"), ("spd", "Sp. Def"), ("spe", "Speed")]
    )

    rows_html: list[str] = []
    total = 0
    base_total = 0
    any_diff = False

    for key, lbl in labels:
        val = int(stats.get(key, 0))
        total += val
        pct = min(100.0, val / 200.0 * 100.0)
        color = _stat_bar_color(val)
        delta_html = '<span class="qe-stat-delta"></span>'
        if base_stats is not None:
            bval = int(base_stats.get(key, 0))
            base_total += bval
            diff = val - bval
            if diff != 0:
                any_diff = True
                cls = "pos" if diff > 0 else "neg"
                sign = "+" if diff > 0 else ""
                delta_html = f'<span class="qe-stat-delta {cls}">{sign}{diff}</span>'
        rows_html.append(
            f'<div class="qe-stat-row">'
            f'<span class="qe-stat-name">{lbl}</span>'
            f'<span class="qe-stat-val">{val}</span>'
            f'<div class="qe-stat-track"><div class="qe-stat-fill" style="width:{pct:.1f}%; background:{color};"></div></div>'
            f'{delta_html}'
            f'</div>'
        )

    diff_badge = (
        '<span class="pill pill-red">Abweichende Werte</span>'
        if any_diff
        else ""
    )
    tot_diff_html = ""
    if base_stats is not None and total != base_total:
        td = total - base_total
        cls = "pos" if td > 0 else "neg"
        sign = "+" if td > 0 else ""
        tot_diff_html = f' <span class="qe-stat-delta {cls}">({sign}{td})</span>'

    card_html = f"""
    <div class="qe-wiki-card">
        <div class="qe-wiki-title">
            <span>{"Basis-Statuswerte" if lang == "de" else "Base Stats"}</span>
            {diff_badge}
        </div>
        <div class="qe-stat-grid">{"".join(rows_html)}</div>
        <div class="qe-stat-total">
            <span>{"Gesamt (BST)" if lang == "de" else "Base Stat Total"}</span>
            <strong>{total}{tot_diff_html}</strong>
        </div>
    </div>
    """
    _render_html(card_html)


def _render_abilities_card(
    active_item: dict[str, Any],
    details_map: dict[str, Any],
    lang: str,
) -> None:
    cur_det = details_map.get(str(active_item["pokeapi_id"]), {})
    abilities = cur_det.get("abilities", [])
    items_html: list[str] = []
    for ab in abilities:
        nm = ab["name_de"] if lang == "de" else ab["name_en"]
        desc = ab["desc_de"] if lang == "de" else ab["desc_en"]
        badge = (
            '<span class="pill pill-amber">Versteckte Fähigkeit</span>'
            if ab.get("is_hidden")
            else '<span class="pill pill-neutral">Regulär</span>'
        )
        items_html.append(
            f'<div class="qe-ab-item">'
            f'<div class="qe-ab-head"><span class="qe-ab-name">{_esc(nm)}</span>{badge}</div>'
            f'{f"<div class=qe-ab-desc>{_esc(desc)}</div>" if desc else ""}'
            f'</div>'
        )

    card_html = f"""
    <div class="qe-wiki-card">
        <div class="qe-wiki-title">
            <span>{"Fähigkeiten" if lang == "de" else "Abilities"}</span>
            <span class="qe-section-meta">{len(abilities)}</span>
        </div>
        <div class="qe-ab-list">{"".join(items_html) if items_html else '<span style="font-size:12px; color:#565b65;">—</span>'}</div>
    </div>
    """
    _render_html(card_html)


def _render_matchups_card(
    active_item: dict[str, Any],
    lang: str,
) -> None:
    types_de = active_item.get("types_de", [])
    m = compute_type_matchups(types_de)

    def _pill_mult(t_de: str, mult: str = "") -> str:
        c = TYPE_COLORS.get(t_de, "#94A3B8")
        lbl = t_de if lang == "de" else TYPE_DE_TO_EN.get(t_de, t_de)
        tag = f'<span class="qe-mult-tag">{mult}</span>' if mult else ""
        return (
            f'<span class="type-pill" style="background:{c}20; border-color:{c}59; color:{c};">'
            f'{_esc(lbl)}{tag}</span>'
        )

    weak_pills = [_pill_mult(t, "4×") for t in m["weak_4x"]] + [_pill_mult(t, "2×") for t in m["weak_2x"]]
    resist_pills = [_pill_mult(t, "¼×") for t in m["resist_quarter"]] + [_pill_mult(t, "½×") for t in m["resist_half"]]
    immune_pills = [_pill_mult(t, "0×") for t in m["immune_0x"]]
    strong_pills = [_pill_mult(t, "2×") for t in m["strong_against"]]

    rows = [
        ("Schwächen" if lang == "de" else "Weaknesses", weak_pills),
        ("Resistenzen" if lang == "de" else "Resistances", resist_pills),
    ]
    if immune_pills:
        rows.append(("Immunitäten" if lang == "de" else "Immunities", immune_pills))
    rows.append(("Sehr effektiv gegen" if lang == "de" else "Strong against (STAB)", strong_pills))

    rows_html = []
    for lbl, pills in rows:
        content = "".join(pills) if pills else '<span style="font-size:11px; color:#565b65;">—</span>'
        rows_html.append(
            f'<div class="qe-matchup-row">'
            f'<span class="qe-matchup-lbl">{_esc(lbl)}</span>'
            f'<div class="qe-matchup-pills">{content}</div>'
            f'</div>'
        )

    card_html = f"""
    <div class="qe-wiki-card">
        <div class="qe-wiki-title">
            <span>{"Typ-Schwächen & Stärken" if lang == "de" else "Type Matchups"}</span>
        </div>
        <div class="qe-matchup-grid">{"".join(rows_html)}</div>
    </div>
    """
    _render_html(card_html)


@st.dialog(" ", width="large")
def _open_edit_dialog(item: dict[str, Any], lang: str) -> None:
    is_fresh_open = bool(st.session_state.pop("_dlg_just_opened", False))
    if is_fresh_open and int(item.get("dex_num", 0)) == 479:
        st.session_state["_dlg_just_opened_rotom"] = True
    progress = load_progress()
    catalog = _get_catalog()
    details_map = _get_details_catalog()

    if is_fresh_open or "_dlg_nav_id" not in st.session_state:
        st.session_state["_dlg_nav_id"] = item["id"]

    cat_by_id = {c["id"]: c for c in catalog}
    cur_item = cat_by_id.get(st.session_state.get("_dlg_nav_id", item["id"]), item)

    # Compute previous / next National Dex base entry for ← / → navigation
    base_list = [c for c in catalog if c["form_category"] == "Basis"]
    base_list.sort(key=lambda x: x["dex_num"])
    cur_dex = cur_item["dex_num"]
    cur_idx = next((i for i, c in enumerate(base_list) if c["dex_num"] == cur_dex), 0)
    prev_entry = base_list[cur_idx - 1] if cur_idx > 0 else base_list[-1]
    next_entry = base_list[cur_idx + 1] if cur_idx < len(base_list) - 1 else base_list[0]

    # Find all forms for this species (Base + Regional + Alternate + Mega / Gmax)
    species_forms = [c for c in catalog if c["dex_num"] == cur_item["dex_num"]]
    cat_ord = {"Basis": 0, "Regionalform": 1, "Alternativform": 2, "Mega / Gmax": 3}
    species_forms.sort(key=lambda x: (cat_ord.get(x["form_category"], 9), x["id"]))
    base_item = next((f for f in species_forms if f["form_category"] == "Basis"), species_forms[0])

    form_options = [f["id"] for f in species_forms]
    form_by_id = {f["id"]: f for f in species_forms}
    form_key = f"dlg_form_sel_{cur_item['id']}"
    sel_fid_pre = st.session_state.get(form_key, cur_item["id"])
    active_item = form_by_id.get(sel_fid_pre, cur_item)

    rec = progress.get("entries", {}).get(active_item["id"], {})
    games = get_all_games(progress)
    methods = get_all_methods(progress)
    sprites = _get_sprite_urls(active_item)
    pokewiki_url, serebii_url = get_external_wiki_urls(active_item)

    name = _display_name(active_item, lang)
    other_name = active_item["name_en"] if lang == "de" else active_item["name_de"]
    form_lbl = _display_form(active_item, lang)
    types_lbl = _display_types(active_item, lang)

    flags = []
    if active_item.get("is_legendary"):
        flags.append('<span class="pill pill-amber">Legendär</span>' if lang == "de" else '<span class="pill pill-amber">Legendary</span>')
    if active_item.get("is_mythical"):
        flags.append('<span class="pill pill-violet">Mysteriös</span>' if lang == "de" else '<span class="pill pill-violet">Mythical</span>')
    if active_item.get("is_ultra_beast"):
        flags.append('<span class="pill pill-blue">Ultrabestie</span>' if lang == "de" else '<span class="pill pill-blue">Ultra Beast</span>')
    if active_item.get("is_paradox"):
        flags.append('<span class="pill pill-green">Paradox</span>')
    if active_item.get("form_category") != "Basis":
        flags.append(f'<span class="pill pill-red">{_esc(active_item["form_category"])}</span>')
    if int(active_item["dex_num"]) in SHINY_LOCKED_INFO:
        lk_st = SHINY_LOCKED_INFO[int(active_item["dex_num"])]["status"]
        flags.append(f'<span class="pill pill-red">🔒 {_esc(lk_st)}</span>')

    type_icons_html = "".join(
        type_icon_badge(td, tl, size=22)
        for td, tl in zip(active_item.get("types_de", []), types_lbl)
    )
    karp_btn_html = (
        '<button type="button" class="rotom-karp-splash-btn" style="cursor:pointer;background:#0ea5e9;color:#ffffff;border:1.5px solid #0369a1;border-radius:999px;padding:2px 10px;font-size:11px;font-weight:700;">Platscher</button>'
        if active_item["dex_num"] == 129
        else ""
    )
    flags_html = "".join(flags)
    intro_cls = " with-intro" if is_fresh_open else ""
    curtain_html = ""
    if is_fresh_open and active_item["dex_num"] == 493:
        curtain_html = (
            '<div class="rotom-arceus-fx" aria-hidden="true">'
            '<div class="rotom-arceus-ring"></div>'
            '<div class="rotom-arceus-ring r2"></div>'
            '<svg class="rotom-arceus-wheel" viewBox="0 0 200 200" fill="none">'
            '<circle cx="100" cy="100" r="68" stroke="#fde047" stroke-width="9"/>'
            '<circle cx="100" cy="100" r="54" stroke="#f59e0b" stroke-width="3" opacity="0.8"/>'
            '<rect x="94" y="8" width="12" height="32" rx="5" fill="#fde047"/>'
            '<rect x="94" y="160" width="12" height="32" rx="5" fill="#fde047"/>'
            '<rect x="8" y="94" width="32" height="12" rx="5" fill="#fde047"/>'
            '<rect x="160" y="94" width="32" height="12" rx="5" fill="#fde047"/>'
            '<circle cx="100" cy="28" r="7" fill="#10b981"/>'
            '<circle cx="100" cy="172" r="7" fill="#10b981"/>'
            '<circle cx="28" cy="100" r="7" fill="#10b981"/>'
            '<circle cx="172" cy="100" r="7" fill="#10b981"/>'
            '</svg>'
            '</div>'
        )
    elif is_fresh_open:
        dex_lbl = f"POKÉDEX · #{active_item['dex_num']:04d} {name}"
        curtain_html = f'<div class="rotom-modal-curtain" aria-hidden="true">{_rotom_loader_hud_html(dex_lbl)}</div>'

    _mdl_extra_cls = (
        " rotom-arceus-aura"
        if active_item["dex_num"] == 493
        else (" rotom-self-hype" if active_item["dex_num"] == 479 else "")
    )
    _mdl_mood = (
        "ditto" if active_item["dex_num"] == 132
        else ("arceus" if active_item["dex_num"] == 493
              else ("sparkle" if (active_item["dex_num"] == 479 or rec.get("caught")) else "normal"))
    )
    modal_topbar_html = f"""
    {curtain_html}
    <div class="rotom-modal-topbar{intro_cls}{_mdl_extra_cls}">
        <div class="rotom-chassis-left">
            <div class="rotom-speakers" aria-hidden="true">
                <span class="rotom-spk-dot"></span>
                <span class="rotom-spk-dot"></span>
            </div>
            <div>
                <div class="rotom-brand-title">#{active_item['dex_num']:04d} {_esc(name)} <span style="font-size:0.85rem; font-weight:400; color:rgba(255,255,255,0.78);">({_esc(other_name)})</span></div>
                <div class="rotom-brand-sub">{_esc(_display_region(active_item, lang))}{f' · {_esc(form_lbl)}' if form_lbl else ''}</div>
            </div>
        </div>
        <div class="rotom-eyes-center" aria-hidden="true">
            <div class="rotom-eyes-idle">{_rotom_eyes_svg(_mdl_mood)}</div>
            <div class="rotom-mouth">{SVG_ROTOM_MOUTH}</div>
        </div>
        <div class="rotom-chassis-right">
            <div class="qe-wiki-links">
                <a href="{_esc(pokewiki_url)}" target="_blank" rel="noopener">PokéWiki ↗</a>
                <a href="{_esc(serebii_url)}" target="_blank" rel="noopener">Serebii ↗</a>
            </div>
            <span class="rotom-cam-lens" aria-hidden="true"></span>
            <div class="rotom-speakers" aria-hidden="true">
                <span class="rotom-spk-dot"></span>
                <span class="rotom-spk-dot"></span>
            </div>
        </div>
    </div>
    """
    _render_html(modal_topbar_html)

    _egg_delay = "modal-delay" if is_fresh_open else "modal-instant"
    _is_special_dex_entry = active_item["dex_num"] in (132, 479, 493)
    if active_item["dex_num"] == 132:
        if bool(st.session_state.get("_persisted_rotom_notes", True)) and (is_fresh_open or st.session_state.get("_ditto_modal_spoken") != active_item["id"]):
            st.session_state["_ditto_modal_spoken"] = active_item["id"]
            d_msg = ditto_entry_message(lang=lang, last_msg=st.session_state.get("_rotom_last_msg", ""))
            if d_msg:
                _render_rotom_speech_bubble(d_msg, delay_cls=_egg_delay)
    elif active_item["dex_num"] == 479:
        if bool(st.session_state.get("_persisted_rotom_notes", True)) and (is_fresh_open or st.session_state.get("_rotom_self_spoken") != active_item["id"]):
            st.session_state["_rotom_self_spoken"] = active_item["id"]
            rs_msg = rotom_self_message(entry_id=active_item["id"], last_msg=st.session_state.get("_rotom_last_msg", ""))
            if rs_msg:
                _render_rotom_speech_bubble(rs_msg, delay_cls=_egg_delay)
    elif active_item["dex_num"] == 493:
        if bool(st.session_state.get("_persisted_rotom_notes", True)) and (is_fresh_open or st.session_state.get("_arceus_modal_spoken") != active_item["id"]):
            st.session_state["_arceus_modal_spoken"] = active_item["id"]
            ar_msg = arceus_message(last_msg=st.session_state.get("_rotom_last_msg", ""))
            if ar_msg:
                _render_rotom_speech_bubble(ar_msg, delay_cls=_egg_delay)
    else:
        st.session_state.pop("_ditto_modal_spoken", None)
        st.session_state.pop("_rotom_self_spoken", None)
        st.session_state.pop("_arceus_modal_spoken", None)

    celeb_in_dlg = st.session_state.pop("_rotom_celeb_payload", None)
    if celeb_in_dlg:
        _render_shiny_celebration_overlay(celeb_in_dlg, cat_by_id, lang)
        if bool(st.session_state.get("_persisted_rotom_notes", True)) and celeb_in_dlg.get("entry_id") in cat_by_id:
            c_msg = catch_celebration_message(
                cat_by_id[celeb_in_dlg["entry_id"]],
                encounters=celeb_in_dlg.get("encounters"),
                odds_denom=celeb_in_dlg.get("odds_denom"),
                method=celeb_in_dlg.get("method", ""),
                from_hunt=False,
                lang=lang,
                last_msg=st.session_state.get("_rotom_last_msg", ""),
            )
            if c_msg:
                _render_rotom_speech_bubble(c_msg)

    # Contextual Rotom Speech Bubble for the opened Pokédex Entry (on fresh open or form switch)
    show_rotom_notes_dlg = bool(st.session_state.get("_persisted_rotom_notes", True))
    prev_dlg_aid = st.session_state.get("_dlg_prev_active_id")
    did_form_change = (not is_fresh_open) and (prev_dlg_aid is not None) and (prev_dlg_aid != active_item["id"])
    st.session_state["_dlg_prev_active_id"] = active_item["id"]

    if show_rotom_notes_dlg and (not _is_special_dex_entry) and (is_fresh_open or did_form_change):
        cur_det_stats = details_map.get(str(active_item["pokeapi_id"]), {}).get("stats", {})
        enc_hint_rows: list[dict[str, Any]] | None = None
        if not rec.get("caught"):
            try:
                enc_hint_rows = _get_encounters_cached(int(active_item["pokeapi_id"]))
            except Exception:
                enc_hint_rows = None
        entry_msg = pokemon_entry_message(
            active_item,
            rec,
            stats=cur_det_stats,
            encounters=enc_hint_rows,
            lang=lang,
            last_msg=st.session_state.get("_rotom_last_entry_msg", ""),
        )
        if entry_msg:
            st.session_state["_rotom_last_entry_msg"] = entry_msg
            _render_rotom_speech_bubble(
                entry_msg,
                delay_cls="modal-delay" if is_fresh_open else "modal-instant",
            )

    # Controls: ← Previous Entry | Zoom | ☆/★ Wishlist | Next Entry → (HOME 3D-Render only)
    wl_cur = load_wishlist()
    in_wl = active_item["id"] in wl_cur
    prev_lbl = f"← #{prev_entry['dex_num']:04d} {_display_name(prev_entry, lang)}"
    next_lbl = f"#{next_entry['dex_num']:04d} {_display_name(next_entry, lang)} →"

    c_prev, c_zoom, c_wl, c_next = st.columns([1.25, 1.35, 0.95, 1.25], vertical_alignment="center")
    with c_prev:
        if st.button(prev_lbl, key="dlg_nav_prev", type="secondary", width="stretch", help="Vorheriger Eintrag (Taste ←)"):
            st.session_state["_dlg_nav_id"] = prev_entry["id"]
            st.rerun(scope="fragment")
    with c_zoom:
        zoom_factor = st.slider(
            "Zoom",
            min_value=1.0,
            max_value=2.5,
            value=1.0,
            step=0.1,
            format="%.1f×",
            label_visibility="collapsed",
            key=f"dlg_zoom_{cur_item['id']}",
        )
    with c_wl:
        wl_lbl = (
            ("★ Wunschliste" if in_wl else "☆ Wunschliste")
            if lang == "de"
            else ("★ Wishlisted" if in_wl else "☆ Wishlist")
        )
        if st.button(
            wl_lbl,
            key=f"dlg_wl_{active_item['id']}",
            type="primary" if in_wl else "secondary",
            width="stretch",
        ):
            toggle_wishlist_entry(active_item["id"])
            st.rerun(scope="fragment")
    with c_next:
        if st.button(next_lbl, key="dlg_nav_next", type="secondary", width="stretch", help="Nächster Eintrag (Taste →)"):
            st.session_state["_dlg_nav_id"] = next_entry["id"]
            st.rerun(scope="fragment")

    # Form Switcher placed BELOW the fixed ←/→ navigation bar so navigation buttons never jump!
    if len(species_forms) > 1:
        def _fmt_form_tab(fid: str) -> str:
            f = form_by_id[fid]
            if f["form_category"] == "Basis":
                return "Basis" if lang == "de" else "Base"
            lbl = _display_form(f, lang) or f["form_category"]
            if fid.endswith("-mega-x") and not lbl.endswith("X"):
                lbl = f"{lbl} X"
            elif fid.endswith("-mega-y") and not lbl.endswith("Y"):
                lbl = f"{lbl} Y"
            return lbl

        cats_present = [c for c in ("Regionalform", "Alternativform", "Mega / Gmax") if any(f["form_category"] == c for f in species_forms)]
        kind_lbl = " · ".join(cats_present) if cats_present else "Weitere Formen"
        _render_html(
            f'<div class="qe-form-banner">'
            f'<span><strong>{len(species_forms)} Formen</strong> · {kind_lbl}</span>'
            f'<span style="font-size:11px; color:#8a8f98;">Wechselt 3D-Modell, Typen, Fähigkeiten &amp; Statuswerte</span>'
            f'</div>'
        )
        st.segmented_control(
            "Form",
            options=form_options,
            default=cur_item["id"],
            format_func=_fmt_form_tab,
            label_visibility="collapsed",
            key=form_key,
        )

    left_src = sprites["normal_home"]
    left_fb = sprites["normal_fb"]
    right_src = sprites["shiny_home"]
    right_fb = sprites["shiny_fb"]

    species_meta_map = _get_species_meta()
    sp_meta = species_meta_map.get(str(active_item["dex_num"]), {})
    can_toggle_gender_model = bool(sp_meta.get("has_gender_differences")) and active_item.get("form_category") == "Basis"
    sel_gender_model = "male"
    if can_toggle_gender_model:
        g_l, g_r = st.columns([2.2, 1.4], vertical_alignment="center")
        with g_l:
            _render_html(
                '<div style="font-size:11.5px;color:#8a8f98;">'
                '<strong style="color:#f2f3f5;">Optischer Geschlechtsunterschied</strong> · Wechsle das 3D-Modell (Normal &amp; Shiny)'
                '</div>'
            )
        with g_r:
            sel_gender_model = st.segmented_control(
                "3D-Geschlecht",
                options=["male", "female"],
                default="male",
                format_func=lambda k: "♂ Männlich" if k == "male" else "♀ Weiblich",
                label_visibility="collapsed",
                key=f"dlg_gender_model_{active_item['id']}",
            ) or "male"
        if sel_gender_model == "female":
            pid = int(active_item.get("pokeapi_id", active_item["dex_num"]))
            left_src = f"https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/home/female/{pid}.png"
            left_fb = sprites["normal_home"]
            right_src = f"https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/home/shiny/female/{pid}.png"
            right_fb = sprites["shiny_home"]

    gender_lbl_tag = (" · ♀" if sel_gender_model == "female" else " · ♂") if can_toggle_gender_model else ""

    # Alternate scan-a / scan-b so CSS reliably replays the 360° radar scan on every ←/→ or form switch
    if is_fresh_open or did_form_change:
        st.session_state["_dlg_scan_seq"] = st.session_state.get("_dlg_scan_seq", 0) + 1
    scan_parity = "scan-a" if (st.session_state.get("_dlg_scan_seq", 1) % 2 == 1) else "scan-b"
    scan_timing = "scan-delayed" if is_fresh_open else "scan-instant"
    stage_cls = f"qe-compare-stage focus-mode{intro_cls} {scan_parity} {scan_timing}"
    img_cls = "qe-compare-img"
    zoom_style = f"transform:scale({zoom_factor:.2f});" if zoom_factor != 1.0 else ""
    is_evolved_origin = rec.get("origin") == "evolved"
    caught_tag = (
        (
            '<span style="display:inline-flex;align-items:center;gap:0.35rem;">'
            '<span class="pill pill-amber"><span class="status-dot amber"></span>Gefangen</span>'
            + ('<span class="pill pill-violet">Entwickelt</span>' if is_evolved_origin else '')
            + '</span>'
        )
        if rec.get("caught")
        else '<span class="pill pill-neutral"><span class="status-dot muted"></span>Offen</span>'
    )

    compare_html = f"""
    <div class="{stage_cls}">
        <div class="qe-compare-pane">
            <div class="qe-compare-label">
                <span style="display:inline-flex; align-items:center; gap:0.42rem; flex-wrap:wrap;">
                    <span>Normal{gender_lbl_tag}</span>
                    <span style="display:inline-flex; align-items:center; gap:4px;">{type_icons_html}</span>
                    {karp_btn_html}
                </span>
                <span style="display:inline-flex; align-items:center; gap:0.4rem; flex-wrap:wrap;">
                    {flags_html}
                    <span style="font-family:var(--font-mono); font-weight:400; color:#565b65;">#{active_item['dex_num']:04d} · {zoom_factor:.1f}×</span>
                </span>
            </div>
            <div class="qe-compare-img-wrap">
                <div class="qe-radar-scan"></div>
                <img class="{img_cls}"
                     style="{zoom_style}"
                     src="{_esc(left_src)}"
                     onerror="this.onerror=null;this.src='{_esc(left_fb)}';"
                     alt="Normal {_esc(name)}" />
            </div>
        </div>
        <div class="qe-compare-pane shiny-pane">
            <div class="qe-compare-label shiny">
                <span style="display:inline-flex; align-items:center; gap:0.35rem;"><span class="status-dot amber"></span>Shiny{gender_lbl_tag}</span>
                {caught_tag}
            </div>
            <div class="qe-compare-img-wrap">
                <div class="qe-radar-scan"></div>
                <img class="{img_cls}"
                     style="{zoom_style}"
                     src="{_esc(right_src)}"
                     onerror="this.onerror=null;this.src='{_esc(right_fb)}';"
                     alt="Shiny {_esc(name)}" />
            </div>
        </div>
    </div>
    """
    _render_html(compare_html)

    # Compact live Hunt strip if this Pokémon has an active hunt (visible across all entry sub-tabs + Spacebar +1!)
    hunts_data = load_hunts()
    active_hunts_list = hunts_data.get("active", [])
    modal_hunt = next((h for h in active_hunts_list if h.get("entry_id") == active_item["id"]), None)
    if modal_hunt is None and active_item["id"] != base_item["id"]:
        modal_hunt = next((h for h in active_hunts_list if h.get("entry_id") == base_item["id"]), None)
    if modal_hunt is not None:
        m_enc = int(modal_hunt.get("encounters", 0))
        m_odds = max(1, int(modal_hunt.get("odds_denom", 4096)))
        m_prob = cumulative_shiny_prob(m_enc, m_odds)
        m_pct = min(100.0, (m_enc / m_odds) * 100.0)
        m_over = m_enc >= m_odds
        m_game = str(modal_hunt.get("game", ""))
        m_meth = str(modal_hunt.get("method", ""))
        m_enc_fmt = f"{m_enc:,}".replace(",", ".")
        m_odds_fmt = f"{m_odds:,}".replace(",", ".")
        m_meta_parts = [p for p in (m_game, m_meth, f"1:{m_odds_fmt}") if p]
        m_over_pill = '<span class="pill pill-amber">Over Odds</span>' if m_over else ""
        dh_info, dh_inc, dh_dec = st.columns([3.7, 0.85, 0.45], gap="small", vertical_alignment="center")
        with dh_info:
            _render_html(
                f'<div class="dlg-hunt-strip{" is-over" if m_over else ""}">'
                f'<div class="dlg-hunt-top">'
                f'<div class="dlg-hunt-left">'
                f'<span class="dlg-hunt-dot"></span>'
                f'<span class="dlg-hunt-lbl">{"AKTIVER HUNT" if lang == "de" else "ACTIVE HUNT"}</span>'
                f'<span class="dlg-hunt-meta">{_esc(" · ".join(m_meta_parts))}</span>'
                f'{m_over_pill}'
                f'<span class="dlg-hunt-space-pill">␣ Leertaste (+1)</span>'
                f'</div>'
                f'<div class="dlg-hunt-right">'
                f'<span class="dlg-hunt-prob">{m_prob:.1f}%</span>'
                f'<span class="dlg-hunt-count" data-val="{m_enc}">{m_enc_fmt}</span>'
                f'</div>'
                f'</div>'
                f'<div class="dlg-hunt-bar"><div class="dlg-hunt-bar-fill{" is-over" if m_over else ""}" style="width:{m_pct:.2f}%;"></div></div>'
                f'</div>'
            )
        with dh_inc:
            if st.button("+1", key="dlg_hunt_inc", type="primary", width="stretch", help="Encounter +1 (Leertaste)"):
                adjust_encounters(modal_hunt["id"], delta=1)
                st.rerun(scope="fragment")
        with dh_dec:
            if st.button("−1", key="dlg_hunt_dec", type="secondary", disabled=m_enc <= 0, width="stretch", help="Encounter −1"):
                adjust_encounters(modal_hunt["id"], delta=-1)
                st.rerun(scope="fragment")

    # Sub-Navigation inside Modal: Pokédex-Infos, Attacken (pro Edition), Fundorte, Shiny-Tracking
    dlg_tab = st.segmented_control(
        "Detail-Bereich",
        options=["Pokédex-Infos", "Attacken", "Fundorte", "Shiny-Tracking"],
        default="Pokédex-Infos",
        label_visibility="collapsed",
        key=f"dlg_subtab_{item['id']}",
    ) or "Pokédex-Infos"

    if dlg_tab == "Pokédex-Infos":
        # Row 0: Capture Rate, Gender Ratio & Interactive Gen 1–9 Pokéball/Premierball Catch Calculator
        _render_species_meta_and_catch_calc(active_item, sp_meta, lang)

        # Row 1: Base Stats (left) + Abilities (right)
        inf_l, inf_r = st.columns([1.05, 1.0], gap="medium")
        with inf_l:
            _render_stats_card(active_item, base_item, details_map, lang)
        with inf_r:
            _render_abilities_card(active_item, details_map, lang)

        # Row 2: Type Matchups (Weaknesses, Resistances, Immunities, STAB Strengths)
        _render_matchups_card(active_item, lang)

        # Row 3: Evolution Chain
        _render_evolution_chain(active_item, progress.get("entries", {}), lang)
        return

    if dlg_tab == "Attacken":
        _render_pokemon_learnset_tab(active_item, lang)
        return

    if dlg_tab == "Fundorte":
        verified_rows = get_verified_encounters_for_pokemon(int(active_item["dex_num"]))
        if verified_rows:
            avail_gens = sorted({int(r.get("gen", 0)) for r in verified_rows if r.get("gen")}, reverse=True)
            f_c1, f_c2, f_c3 = st.columns([1.15, 1.35, 1.1], vertical_alignment="center")
            with f_c1:
                sel_gen = st.selectbox(
                    "Generation",
                    options=[0] + avail_gens,
                    format_func=lambda g: "Alle Generationen" if g == 0 else f"Generation {g}",
                    label_visibility="collapsed",
                    key=f"dlg_enc_gen_{active_item['id']}",
                )
            with f_c2:
                only_home = st.toggle(
                    "Nur Switch / HOME (+ FR/BG)",
                    value=True,
                    key=f"dlg_enc_home_only_{active_item['id']}",
                )
            with f_c3:
                only_catch = st.toggle(
                    "Nur fangbar",
                    value=True,
                    key=f"dlg_enc_catch_only_{active_item['id']}",
                )

            vis_v = [
                r for r in verified_rows
                if (sel_gen == 0 or int(r.get("gen", 0)) == sel_gen)
                and (not only_home or bool(r.get("is_home")))
                and (not only_catch or bool(r.get("is_catchable")))
            ]

            if not vis_v:
                st.info(
                    "Keine Treffer für diese Filter — deaktiviere „Nur fangbar“ oder „Nur Switch / HOME“, um auch Tausch-, Zucht- und ältere Editionen zu sehen."
                )
            else:
                parts: list[str] = []
                last_gen: int | None = None
                for r in vis_v:
                    g = int(r.get("gen", 0))
                    if g != last_gen:
                        last_gen = g
                        parts.append(f'<div class="enc-gen-hdr">Generation {g}</div>')

                    ed_pills = "".join(
                        f'<span class="enc-ed-pill" style="color:{_esc(ed["color"])};border-color:{_esc(ed["color"])}55;background:{_esc(ed["color"])}18;">{_esc(ed["label"])}</span>'
                        for ed in (r.get("editions") or [])
                    )
                    passive_tag = "" if r.get("is_catchable") else '<span class="pill pill-neutral" style="margin-left:auto;">Kein Wild-Fang</span>'
                    main_locs = r.get("main_locs") or []
                    chips_html = "".join(
                        f'<span class="enc-loc-chip">{_esc(loc)}</span>' for loc in main_locs
                    )
                    extras_html = "".join(
                        f'<div class="enc-extra-line">{_esc(ex)}</div>' for ex in (r.get("extra_lines") or [])
                    )
                    parts.append(
                        f'<div class="enc-ed-card{" is-passive" if not r.get("is_catchable") else ""}">'
                        f'<div class="enc-ed-head">{ed_pills}{passive_tag}</div>'
                        f'{f"<div class=enc-loc-chips>{chips_html}</div>" if chips_html else ""}'
                        f'{extras_html}'
                        f'</div>'
                    )
                _render_html(
                    f'<div class="enc-meta-note">Quelle: PokéWiki · {len(vis_v)} von {len(verified_rows)} Einträgen angezeigt</div>'
                    + "".join(parts)
                )
            return

        # Fallback (nur falls ein Pokémon nicht im PokéWiki-Cache liegt)
        enc_rows = fetch_encounters_by_game(
            int(active_item["pokeapi_id"]),
            dex_num=int(active_item["dex_num"]),
            item=active_item,
        )
        if not enc_rows:
            st.info(
                "Keine direkten Wild-Fundorte bekannt (z. B. Event, Entwicklung oder Pokémon GO). Nutze oben die direkten Links zu PokéWiki / Serebii."
                if lang == "de"
                else "No direct wild encounters found (e.g. event, evolution or Pokémon GO). Use the PokéWiki / Serebii links above."
            )
        else:
            row_cards: list[str] = []
            for r in enc_rows[:40]:
                ed_nm = str(r.get("Edition", ""))
                area_nm = str(r.get("Fundort", ""))
                meth_nm = str(r.get("Methode", ""))
                lv_nm = str(r.get("Level", "—"))
                is_h = is_home_compatible_edition(ed_nm)
                ed_cls = "pill pill-blue" if is_h else "pill pill-neutral"
                row_cards.append(
                    f'<div class="enc-ed-card"><div class="enc-ed-head">'
                    f'<span class="{ed_cls}">{_esc(ed_nm)}</span>'
                    f'<span class="enc-loc-chip">{_esc(area_nm)}</span>'
                    f'<span class="pill pill-neutral">{_esc(meth_nm)}</span>'
                    f'<span style="margin-left:auto;font-family:var(--font-mono);font-size:11px;color:#8a8f98;">{_esc(lv_nm)}</span>'
                    f'</div></div>'
                )
            _render_html("".join(row_cards))
        return

    # Tab 3: Shiny-Tracking Edit Form (for active_item)
    cur_origin = rec.get("origin") if rec.get("origin") in ("caught", "evolved") else "caught"
    t_c1, t_c2 = st.columns([1.0, 1.5], vertical_alignment="center")
    with t_c1:
        caught = st.toggle(
            "Als Shiny gefangen" if lang == "de" else "Caught as Shiny",
            value=bool(rec.get("caught", False)),
            key=f"dlg_caught_{active_item['id']}",
        )
    with t_c2:
        sel_origin = st.segmented_control(
            "Herkunft" if lang == "de" else "Origin",
            options=["caught", "evolved"],
            default=cur_origin,
            format_func=lambda k: (
                ("Direkt gefangen" if k == "caught" else "Aus Vorentwicklung entwickelt")
                if lang == "de"
                else ("Caught directly" if k == "caught" else "Evolved from pre-evo")
            ),
            label_visibility="collapsed",
            key=f"dlg_origin_{active_item['id']}",
        ) or cur_origin

    col1, col2 = st.columns(2)
    cur_game = rec.get("game", "")
    game_options = ["— Keine Angabe —"] + games + ["+ Eigene Edition..."]
    game_idx = game_options.index(cur_game) if cur_game in game_options else 0
    with col1:
        sel_game = st.selectbox(
            "Spiel / Edition" if lang == "de" else "Game / Edition",
            options=game_options,
            index=game_idx,
            key=f"dlg_game_{active_item['id']}",
        )
        custom_game = ""
        if sel_game == "+ Eigene Edition...":
            custom_game = st.text_input("Eigene Edition", key=f"dlg_cgame_{active_item['id']}")

    cur_method = rec.get("method", "")
    method_options = ["— Keine Angabe —"] + methods + ["+ Eigene Methode..."]
    method_idx = method_options.index(cur_method) if cur_method in method_options else 0
    with col2:
        sel_method = st.selectbox(
            "Hunting-Methode" if lang == "de" else "Hunting Method",
            options=method_options,
            index=method_idx,
            key=f"dlg_method_{active_item['id']}",
        )
        custom_method = ""
        if sel_method == "+ Eigene Methode...":
            custom_method = st.text_input("Eigene Methode", key=f"dlg_cmethod_{active_item['id']}")

    col3, col4 = st.columns(2)
    with col3:
        raw_date = str(rec.get("caught_date", "") or "").strip()
        # Convert legacy YYYY-MM-DD or DD-MM-YYYY to DD.MM.YYYY for display
        if len(raw_date) == 10 and raw_date[4] == "-" and raw_date[7] == "-":
            raw_date = f"{raw_date[8:10]}.{raw_date[5:7]}.{raw_date[0:4]}"
        elif len(raw_date) == 10 and raw_date[2] == "-" and raw_date[5] == "-":
            raw_date = f"{raw_date[0:2]}.{raw_date[3:5]}.{raw_date[6:10]}"
        caught_date = st.text_input(
            "Fangdatum (DD.MM.YYYY)" if lang == "de" else "Catch Date (DD.MM.YYYY)",
            value=raw_date,
            placeholder="DD.MM.YYYY",
            key=f"dlg_date_{active_item['id']}",
        )
    with col4:
        encounters = st.number_input(
            "Versuche / Encounters" if lang == "de" else "Encounters / Resets",
            min_value=0,
            step=1,
            value=int(rec.get("encounters") or 0),
            key=f"dlg_enc_{active_item['id']}",
        )

    notes = st.text_area(
        "Notizen" if lang == "de" else "Notes",
        value=rec.get("notes", ""),
        height=64,
        key=f"dlg_notes_{active_item['id']}",
    )

    final_game = (
        (custom_game.strip() or cur_game)
        if sel_game == "+ Eigene Edition..."
        else ("" if sel_game == "— Keine Angabe —" else sel_game)
    )
    final_method = (
        (custom_method.strip() or cur_method)
        if sel_method == "+ Eigene Methode..."
        else ("" if sel_method == "— Keine Angabe —" else sel_method)
    )

    # Auto-save any change immediately (zero Save/Close buttons needed!)
    was_caught = bool(rec.get("caught", False))
    prev_enc = int(rec.get("encounters") or 0)
    cur_enc = int(encounters or 0)
    cur_date_clean = (caught_date or "").strip()
    cur_notes_clean = (notes or "").strip()
    prev_notes_clean = str(rec.get("notes", "") or "").strip()

    did_change = (
        bool(caught) != was_caught
        or sel_origin != cur_origin
        or final_game != cur_game
        or final_method != cur_method
        or cur_date_clean != raw_date
        or cur_enc != prev_enc
        or cur_notes_clean != prev_notes_clean
    )
    if did_change:
        update_entry(
            progress,
            active_item["id"],
            caught=bool(caught),
            game=final_game,
            method=final_method,
            caught_date=cur_date_clean,
            encounters=cur_enc if cur_enc > 0 else None,
            notes=cur_notes_clean,
            origin=sel_origin,
        )
        if caught and not was_caught:
            _queue_shiny_celebration(
                active_item["id"],
                encounters=cur_enc if cur_enc > 0 else None,
                method=final_method,
                from_hunt=False,
            )
            st.rerun(scope="fragment")
        elif bool(caught) != was_caught or sel_origin != cur_origin:
            st.rerun(scope="fragment")

    save_hint = "✓ Änderungen werden automatisch gespeichert" if lang == "de" else "✓ Changes are saved automatically"
    _render_html(
        f'<div style="font-size:11px;color:#565b65;margin-top:0.25rem;text-align:right;font-family:var(--font-mono);">'
        f'{save_hint}'
        f'</div>'
    )


def _apply_filters(
    catalog: list[dict[str, Any]],
    entries: dict[str, dict[str, Any]],
    *,
    search: str,
    status_filter: str,
    form_categories: list[str],
    regions: list[str],
    types_de: list[str],
    type_match_all: bool,
    special_filter: str,
    game_filter: str,
    method_filter: str,
    sort_by: str,
    lang: str,
    wishlist_ids: set[str] | None = None,
) -> list[dict[str, Any]]:
    q = search.strip().lower()
    q_num = q.lstrip("#").lstrip("0") if q.lstrip("#").isdigit() else None

    result: list[dict[str, Any]] = []
    for item in catalog:
        if form_categories and item["form_category"] not in form_categories:
            continue

        rec = entries.get(item["id"], {})
        is_caught = bool(rec.get("caught", False))

        if status_filter == "Gefangen" and not is_caught:
            continue
        if status_filter in ("Offen", "Nicht gefangen") and is_caught:
            continue
        if status_filter == "Wunschliste" and (not wishlist_ids or item["id"] not in wishlist_ids):
            continue

        if regions and item["region"] not in regions:
            continue

        if types_de:
            item_types = set(item.get("types_de", []))
            if type_match_all:
                if not set(types_de).issubset(item_types):
                    continue
            else:
                if not item_types.intersection(types_de):
                    continue

        if special_filter == "Sagenumwobene Pokémon" and not (
            item.get("is_legendary") or item.get("is_mythical") or item.get("is_ultra_beast") or item.get("is_paradox")
        ):
            continue
        elif special_filter == "Nur Legendäre" and not item.get("is_legendary"):
            continue
        elif special_filter == "Nur Mysteriöse" and not item.get("is_mythical"):
            continue
        elif special_filter == "Legendäre & Mysteriöse" and not (item.get("is_legendary") or item.get("is_mythical")):
            continue
        elif special_filter == "Ultrabestien" and not item.get("is_ultra_beast"):
            continue
        elif special_filter == "Paradox-Pokémon" and not item.get("is_paradox"):
            continue
        elif special_filter == "Baby-Pokémon" and not item.get("is_baby"):
            continue

        game_val = (rec.get("game") or "").strip()
        if game_filter == "Mit Edition" and not game_val:
            continue
        elif game_filter == "Ohne Edition (gefangene)" and not (is_caught and not game_val):
            continue
        elif game_filter not in ("Alle", "Mit Edition", "Ohne Edition (gefangene)") and game_val != game_filter:
            continue

        method_val = (rec.get("method") or "").strip()
        if method_filter == "Mit Methode" and not method_val:
            continue
        elif method_filter == "Ohne Methode (gefangene)" and not (is_caught and not method_val):
            continue
        elif method_filter not in ("Alle", "Mit Methode", "Ohne Methode (gefangene)") and method_val != method_filter:
            continue

        if q:
            haystack = " ".join([
                str(item["dex_num"]),
                f"{item['dex_num']:04d}",
                item["name_de"].lower(),
                item["name_en"].lower(),
                item["form_name_de"].lower(),
                item["form_name_en"].lower(),
                game_val.lower(),
                method_val.lower(),
            ])
            if q not in haystack and (q_num is None or str(item["dex_num"]) != q_num):
                continue

        result.append(item)

    if sort_by == "Dex-Nr. (absteigend)":
        result.sort(key=lambda x: (-x["dex_num"], x["id"]))
    elif sort_by == "Name (A–Z)":
        result.sort(key=lambda x: _display_name(x, lang).lower())
    elif sort_by == "Gefangen zuerst":
        result.sort(key=lambda x: (0 if entries.get(x["id"], {}).get("caught") else 1, x["dex_num"], x["id"]))
    elif sort_by == "Offen zuerst":
        result.sort(key=lambda x: (0 if not entries.get(x["id"], {}).get("caught") else 1, x["dex_num"], x["id"]))
    else:
        cat_ord = {"Basis": 0, "Regionalform": 1, "Alternativform": 2}
        result.sort(key=lambda x: (x["dex_num"], cat_ord.get(x["form_category"], 9), x["id"]))

    return result


def _paginate_items(
    filtered: list[dict[str, Any]],
    entries: dict[str, dict[str, Any]],
    lang: str,
    *,
    per_page: int | str = 50,
    key_prefix: str = "grid",
) -> tuple[list[dict[str, Any]], int, int]:
    total_filtered = len(filtered)
    show_all = not isinstance(per_page, int)

    if show_all:
        total_pages = 1
        cur_page = 1
        st.session_state["grid_page"] = 1
        page_items = filtered
    else:
        total_pages = max(1, math.ceil(total_filtered / per_page))
        cur_page = st.session_state.get("grid_page", 1)
        if cur_page > total_pages:
            cur_page = 1
            st.session_state["grid_page"] = 1
        start = (cur_page - 1) * per_page
        page_items = filtered[start : start + per_page]

    if not show_all:
        _top_c1, top_c2 = st.columns([3.8, 1.2], vertical_alignment="center")
        with top_c2:
            p1, p2, p3 = st.columns([1, 1.4, 1], vertical_alignment="center")
            with p1:
                if st.button("←", disabled=cur_page <= 1, width="stretch", key=f"{key_prefix}_pg_prev_top"):
                    st.session_state["grid_page"] = cur_page - 1
                    st.rerun()
            with p2:
                _render_html(
                    f'<div style="text-align:center; font-size:11.5px; '
                    f'font-family:var(--font-mono); color:#66585d;">{cur_page} / {total_pages}</div>'
                )
            with p3:
                if st.button("→", disabled=cur_page >= total_pages, width="stretch", key=f"{key_prefix}_pg_next_top"):
                    st.session_state["grid_page"] = cur_page + 1
                    st.rerun()

    return page_items, cur_page, total_pages


def _render_bottom_pagination(cur_page: int, total_pages: int, lang: str, key_prefix: str) -> None:
    if total_pages <= 1:
        return
    bp1, bp2, bp3 = st.columns([1.1, 2.8, 1.1], vertical_alignment="center")
    with bp1:
        if st.button("← Zurück" if lang == "de" else "← Previous", disabled=cur_page <= 1, width="stretch", key=f"{key_prefix}_pg_prev_bot"):
            st.session_state["grid_page"] = cur_page - 1
            st.rerun()
    with bp2:
        _render_html(
            f'<div style="text-align:center; font-size:11.5px; '
            f'font-family:var(--font-mono); color:#565b65;">{cur_page} / {total_pages}</div>'
        )
    with bp3:
        if st.button("Weiter →" if lang == "de" else "Next →", disabled=cur_page >= total_pages, width="stretch", key=f"{key_prefix}_pg_next_bot"):
            st.session_state["grid_page"] = cur_page + 1
            st.rerun()


def _queue_shiny_celebration(
    entry_id: str,
    *,
    encounters: int | None = None,
    odds_denom: int | None = None,
    method: str = "",
    from_hunt: bool = False,
    is_personal_best: bool = False,
) -> None:
    st.session_state["_rotom_just_caught"] = True
    st.session_state["_rotom_celeb_seq"] = st.session_state.get("_rotom_celeb_seq", 0) + 1
    st.session_state["_rotom_celeb_payload"] = {
        "entry_id": entry_id,
        "encounters": encounters,
        "odds_denom": odds_denom,
        "method": method,
        "from_hunt": from_hunt,
        "is_personal_best": is_personal_best,
        "seq": st.session_state["_rotom_celeb_seq"],
    }


def _render_shiny_celebration_overlay(
    payload: dict[str, Any],
    cat_by_id: dict[str, dict[str, Any]],
    lang: str,
) -> None:
    item = cat_by_id.get(payload.get("entry_id", ""))
    if not item:
        return
    nm = _display_name(item, lang)
    reg = _display_region(item, lang)
    enc = payload.get("encounters")
    odds = payload.get("odds_denom")
    method = payload.get("method") or ""
    is_pb = bool(payload.get("is_personal_best"))
    anim_cls = "anim-a" if (int(payload.get("seq", 1)) % 2 == 1) else "anim-b"

    badge_parts: list[str] = []
    if is_pb and enc:
        badge_parts.append(f"★ Neuer Rekord · {enc:,} Versuche")
    elif enc and odds and odds > 1:
        tag = "Unter Odds!" if enc < odds else f"{enc / odds:.1f}× Odds"
        badge_parts.append(f"★ {enc:,} Versuche · {tag}")
    elif enc:
        badge_parts.append(f"★ {enc:,} Versuche")
    if method:
        badge_parts.append(method)
    if not badge_parts:
        badge_parts.append("★ Neu im Shiny Living Dex!" if lang == "de" else "★ Added to Shiny Living Dex!")

    star_svg = (
        '<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M12 1L14.8 9.2L23 12L14.8 14.8L12 23L9.2 14.8L1 12L9.2 9.2L12 1Z" fill="#fde047"/>'
        '</svg>'
    )
    burst_coords = [
        (-92, -62, "0.08s"), (94, -56, "0.14s"), (-108, 12, "0.20s"), (106, 18, "0.12s"),
        (-68, 76, "0.24s"), (72, 72, "0.18s"), (0, -96, "0.10s"), (0, 92, "0.22s"),
    ]
    stars_html = "".join(
        f'<div class="rotom-shiny-star" style="--sx:{x}px;--sy:{y}px;--sd:{d};">{star_svg}</div>'
        for x, y, d in burst_coords
    )

    _render_html(
        f'<div class="rotom-shiny-celeb {anim_cls}" aria-hidden="true">'
        f'<div class="rotom-shiny-celeb-card">'
        f'<div class="rotom-shiny-celeb-kicker">{shiny_icon_svg(14, "#ffffff", "")} SHINY GEFANGEN · #{item["dex_num"]:04d} {shiny_icon_svg(14, "#ffffff", "")}</div>'
        f'<div class="rotom-shiny-celeb-stage">'
        f'<span class="rotom-shiny-celeb-ring"></span>'
        f'<span class="rotom-shiny-celeb-ring r2"></span>'
        f'{stars_html}'
        f'<img src="{_esc(item["sprite_shiny"])}" width="168" height="168" style="position:relative;z-index:2;object-fit:contain;filter:drop-shadow(0 12px 24px rgba(251,191,36,0.32));" />'
        f'</div>'
        f'<div class="rotom-shiny-celeb-name">{_esc(nm)}</div>'
        f'<div class="rotom-shiny-celeb-sub">{_esc(reg)}</div>'
        f'<div class="rotom-shiny-celeb-badge">{_esc(" · ".join(badge_parts))}</div>'
        f'</div>'
        f'</div>'
    )


def _toggle_quick_catch(
    progress: dict[str, Any],
    item: dict[str, Any],
    rec: dict[str, Any],
    quick_game: str,
    quick_method: str,
) -> None:
    is_caught = bool(rec.get("caught", False))
    new_caught = not is_caught
    game_val = (rec.get("game") or "").strip()
    method_val = (rec.get("method") or "").strip()
    update_entry(
        progress,
        item["id"],
        caught=new_caught,
        game=game_val or (quick_game if new_caught else ""),
        method=method_val or (quick_method if new_caught else ""),
        caught_date=rec.get("caught_date", ""),
        encounters=rec.get("encounters"),
        notes=rec.get("notes", ""),
    )
    if new_caught:
        _queue_shiny_celebration(
            item["id"],
            encounters=rec.get("encounters"),
            method=method_val or quick_method,
            from_hunt=False,
        )
    st.rerun()


def _group_by_region_if_sorted(
    page_items: list[dict[str, Any]],
    all_filtered: list[dict[str, Any]],
    entries: dict[str, dict[str, Any]],
    *,
    sort_by: str,
    lang: str,
) -> list[tuple[str | None, str, list[dict[str, Any]]]]:
    """Gruppiert Einträge nach Region mit Fortschrittsanzeige, wenn nach Dex-Nr. sortiert ist."""
    if sort_by != "Dex-Nr. (aufsteigend)":
        return [(None, "", page_items)]

    # Region stats across all filtered items
    reg_totals: dict[str, list[int]] = {}
    for x in all_filtered:
        r = x["region"]
        pair = reg_totals.setdefault(r, [0, 0])
        pair[1] += 1
        if entries.get(x["id"], {}).get("caught"):
            pair[0] += 1

    groups: list[tuple[str | None, str, list[dict[str, Any]]]] = []
    cur_reg: str | None = None
    cur_bucket: list[dict[str, Any]] = []
    for item in page_items:
        r = item["region"]
        if r != cur_reg:
            if cur_bucket and cur_reg is not None:
                c, t = reg_totals.get(cur_reg, [0, len(cur_bucket)])
                lbl = cur_reg if lang == "de" else REGION_LABELS_EN.get(cur_reg, cur_reg)
                groups.append((lbl, f"<strong>{c}</strong> / {t} · {(c / t * 100):.0f}%", cur_bucket))
            cur_reg = r
            cur_bucket = [item]
        else:
            cur_bucket.append(item)
    if cur_bucket and cur_reg is not None:
        c, t = reg_totals.get(cur_reg, [0, len(cur_bucket)])
        lbl = cur_reg if lang == "de" else REGION_LABELS_EN.get(cur_reg, cur_reg)
        groups.append((lbl, f"<strong>{c}</strong> / {t} · {(c / t * 100):.0f}%", cur_bucket))

    return groups


def _render_fast_dex_section(
    filtered: list[dict[str, Any]],
    progress: dict[str, Any],
    lang: str,
    quick_game: str,
    quick_method: str,
    *,
    mode: str,
    sort_by: str,
    per_page: int | str = "Alle",
    show_rotom_notes: bool = True,
    wishlist_ids: set[str] | None = None,
    sprite_mode: str = "shiny",
) -> None:
    entries = progress.get("entries", {})
    if not filtered:
        st.info("Keine Treffer für die aktuellen Filter." if lang == "de" else "No matches for current filters.")
        return

    key_prefix = mode.lower()
    page_items, cur_page, total_pages = _paginate_items(
        filtered, entries, lang, per_page=per_page, key_prefix=key_prefix
    )
    groups = _group_by_region_if_sorted(page_items, filtered, entries, sort_by=sort_by, lang=lang)

    evo_s2c = _get_evolution_chains().get("species_to_chain", {}) if mode == "Familien" else None
    action = render_fast_dex_view(
        groups,
        entries,
        mode=mode,
        lang=lang,
        show_rotom_notes=show_rotom_notes,
        wishlist_ids=wishlist_ids,
        sprite_mode=sprite_mode,
        species_to_chain=evo_s2c,
    )
    _render_bottom_pagination(cur_page, total_pages, lang, key_prefix)

    if action and action.get("t") != st.session_state.get("last_dex_action_t"):
        st.session_state["last_dex_action_t"] = action.get("t")
        item_map = {x["id"]: x for x in filtered}
        target_item = item_map.get(action.get("id"))
        if target_item is not None:
            if action.get("act") == "toggle":
                rec = entries.get(target_item["id"], {})
                _toggle_quick_catch(progress, target_item, rec, quick_game, quick_method)
            elif action.get("act") == "details":
                st.session_state["_dlg_just_opened"] = True
                _open_edit_dialog(target_item, lang)


def _render_quick_table(
    filtered: list[dict[str, Any]],
    progress: dict[str, Any],
    lang: str,
) -> None:
    entries = progress.get("entries", {})
    if not filtered:
        st.info("Keine Treffer für die aktuellen Filter." if lang == "de" else "No matches for current filters.")
        return

    games = [""] + get_all_games(progress)
    methods = [""] + get_all_methods(progress)

    rows = []
    for item in filtered:
        rec = entries.get(item["id"], {})
        rows.append({
            "id": item["id"],
            "#": item["dex_num"],
            "Pokémon": _display_name(item, lang),
            "Form": _display_form(item, lang) or "Basis",
            "Region": _display_region(item, lang),
            "Typen": " / ".join(_display_types(item, lang)),
            "Gefangen": bool(rec.get("caught", False)),
            "Methode": rec.get("method", ""),
            "Edition": rec.get("game", ""),
            "Versuche": int(rec.get("encounters") or 0),
            "Datum": rec.get("caught_date", ""),
            "Notizen": rec.get("notes", ""),
        })

    df = pd.DataFrame(rows)
    edited = st.data_editor(
        df,
        hide_index=True,
        width="stretch",
        height=600,
        disabled=["id", "#", "Pokémon", "Form", "Region", "Typen"],
        column_config={
            "id": None,
            "#": st.column_config.NumberColumn("#", format="%04d", width="small"),
            "Pokémon": st.column_config.TextColumn("Pokémon", width="medium"),
            "Form": st.column_config.TextColumn("Form", width="small"),
            "Region": st.column_config.TextColumn("Region", width="small"),
            "Typen": st.column_config.TextColumn("Typen" if lang == "de" else "Types", width="medium"),
            "Gefangen": st.column_config.CheckboxColumn("Gefangen" if lang == "de" else "Caught", width="small"),
            "Methode": st.column_config.SelectboxColumn("Methode" if lang == "de" else "Method", options=methods, width="medium"),
            "Edition": st.column_config.SelectboxColumn("Edition" if lang == "de" else "Game", options=games, width="medium"),
            "Versuche": st.column_config.NumberColumn("Versuche" if lang == "de" else "Encounters", min_value=0, step=1, width="small"),
            "Datum": st.column_config.TextColumn("Datum" if lang == "de" else "Date", width="small"),
            "Notizen": st.column_config.TextColumn("Notizen" if lang == "de" else "Notes", width="medium"),
        },
        key="quick_edit_table",
    )

    if st.button("Änderungen speichern" if lang == "de" else "Save changes", type="primary"):
        changed = 0
        for orig, new in zip(df.to_dict("records"), edited.to_dict("records")):
            if (
                orig["Gefangen"] != new["Gefangen"]
                or (orig["Methode"] or "") != (new["Methode"] or "")
                or (orig["Edition"] or "") != (new["Edition"] or "")
                or int(orig["Versuche"] or 0) != int(new["Versuche"] or 0)
                or (orig["Datum"] or "") != (new["Datum"] or "")
                or (orig["Notizen"] or "") != (new["Notizen"] or "")
            ):
                eid = new["id"]
                enc = int(new["Versuche"] or 0)
                entries_map = progress.setdefault("entries", {})
                if not new["Gefangen"] and not new["Edition"] and not new["Methode"] and not new["Notizen"] and enc == 0:
                    entries_map.pop(eid, None)
                else:
                    entries_map[eid] = {
                        "caught": bool(new["Gefangen"]),
                        "game": (new["Edition"] or "").strip(),
                        "method": (new["Methode"] or "").strip(),
                        "caught_date": (new["Datum"] or "").strip(),
                        "encounters": enc if enc > 0 else None,
                        "notes": (new["Notizen"] or "").strip(),
                    }
                changed += 1
        if changed > 0:
            save_progress(progress)
            st.success(f"{changed} Einträge gespeichert." if lang == "de" else f"Saved {changed} entries.")
            st.rerun()
        else:
            st.info("Keine Änderungen." if lang == "de" else "No changes.")


def _render_hunts_tab(
    catalog: list[dict[str, Any]],
    progress: dict[str, Any],
    lang: str,
    *,
    show_rotom_notes: bool = True,
) -> None:
    hunts_data = load_hunts()
    active_hunts = hunts_data.get("active", [])
    completed_hunts = hunts_data.get("completed", [])
    cat_by_id = {c["id"]: c for c in catalog}
    entries = progress.get("entries", {})
    games = get_all_games(progress)
    methods = get_all_methods(progress)
    active_skin_id = st.session_state.get("_persisted_skin", "rotom_red")
    skin_accent = ROTOM_SKINS.get(active_skin_id, ROTOM_SKINS["rotom_red"]).get("frame", "#e04237")

    # 1. Active Hunts Grid at the Top
    if not active_hunts:
        st.session_state["_space_hunt_id"] = ""
        st.session_state.pop("_pending_space_hunt_id", None)
        _render_html(
            f'<div class="hunt-empty-card">'
            f'<div class="hunt-empty-icon">{shiny_icon_svg(26, "#ffffff", "")}</div>'
            f'<div class="hunt-empty-title">{"Keine aktiven Hunts" if lang == "de" else "No active hunts"}</div>'
            f'<div class="hunt-empty-sub">'
            f'{"Starte unten deinen nächsten Shiny-Hunt oder lass dir vom Ziel-Radar ein offenes Pokémon vorschlagen." if lang == "de" else "Start your next Shiny Hunt below or let the Target Radar pick an open Pokémon."}'
            f'</div>'
            f'</div>'
        )
    else:
        hunt_opts = [h["id"] for h in active_hunts]
        pending_sp = st.session_state.pop("_pending_space_hunt_id", None)
        if pending_sp and pending_sp in hunt_opts:
            sel_sp = pending_sp
        elif st.session_state.get("_space_hunt_id") in hunt_opts:
            sel_sp = st.session_state["_space_hunt_id"]
        else:
            sel_sp = hunt_opts[0]
        st.session_state["_space_hunt_id"] = sel_sp

        total_enc = sum(int(h.get("encounters", 0)) for h in active_hunts)
        over_odds_cnt = sum(
            1
            for h in active_hunts
            if int(h.get("odds_denom", 4096)) > 0
            and int(h.get("encounters", 0)) >= int(h.get("odds_denom", 4096))
        )
        over_pill_html = (
            f'<span class="hunt-stat-pill amber">{over_odds_cnt} Over Odds</span>'
            if over_odds_cnt > 0
            else ""
        )

        _render_html(
            f'<div class="hunt-header-row">'
            f'<span class="hunt-header-title">{"Laufende Hunts" if lang == "de" else "Active Hunts"}</span>'
            f'<span class="hunt-stat-pill">{len(active_hunts)} {"Aktiv" if lang == "de" else "Active"}</span>'
            f'<span class="hunt-stat-pill">{total_enc:,} {"Versuche" if lang == "de" else "Encounters"}</span>'
            f'{over_pill_html}'
            f'</div>'
        )

        h_action = render_active_hunts_grid(
            active_hunts,
            cat_by_id,
            lang=lang,
            show_rotom_notes=show_rotom_notes,
            space_hunt_id=sel_sp,
            accent_color=skin_accent,
        )
        if h_action and h_action.get("t") != st.session_state.get("last_hunt_action_t"):
            st.session_state["last_hunt_action_t"] = h_action.get("t")
            act = h_action.get("act")
            hid = h_action.get("hid")
            eid = h_action.get("eid")
            if act == "inc" and hid:
                adjust_encounters(hid, delta=int(h_action.get("delta", 0)))
                st.rerun()
            elif act == "focus_space" and hid:
                st.session_state["_pending_space_hunt_id"] = hid
                st.session_state["_space_hunt_id"] = hid
                st.rerun()
            elif act == "done" and hid:
                prev_completed_encs = [
                    int(ch.get("encounters") or 0)
                    for ch in completed_hunts
                    if int(ch.get("encounters") or 0) > 0
                ]
                finished = complete_hunt(hid)
                if finished:
                    existing = entries.get(finished["entry_id"], {})
                    fin_enc = int(finished.get("encounters") or 0)
                    is_pb = bool(fin_enc > 0 and prev_completed_encs and fin_enc < min(prev_completed_encs))
                    update_entry(
                        progress,
                        finished["entry_id"],
                        caught=True,
                        game=finished.get("game") or existing.get("game", ""),
                        method=finished.get("method") or existing.get("method", ""),
                        caught_date=finished.get("caught_date", ""),
                        encounters=fin_enc or existing.get("encounters"),
                        notes=finished.get("notes") or existing.get("notes", ""),
                    )
                    _queue_shiny_celebration(
                        finished["entry_id"],
                        encounters=fin_enc if fin_enc > 0 else None,
                        odds_denom=int(finished.get("odds_denom") or 0) or None,
                        method=str(finished.get("method") or ""),
                        from_hunt=True,
                        is_personal_best=is_pb,
                    )
                st.rerun()
            elif act == "delete" and hid:
                delete_hunt(hid)
                st.rerun()
            elif act == "details" and eid and eid in cat_by_id:
                st.session_state["_dlg_just_opened"] = True
                _open_edit_dialog(cat_by_id[eid], lang)

    st.markdown("<div style='height:0.85rem;'></div>", unsafe_allow_html=True)

    # 2. Rotom-OS Hardware Segmented Control for Hunt Tools
    lbl_radar = "Ziel-Radar" if lang == "de" else "Target Radar"
    lbl_new = "Neuer Hunt" if lang == "de" else "New Hunt"
    lbl_adjust = "Stand anpassen" if lang == "de" else "Adjust Count"
    lbl_hist = (
        f"Verlauf ({len(completed_hunts)})"
        if lang == "de"
        else f"History ({len(completed_hunts)})"
    )
    tool_opts: list[str] = [lbl_radar, lbl_new]
    if active_hunts:
        tool_opts.append(lbl_adjust)
    if completed_hunts:
        tool_opts.append(lbl_hist)
    default_tool = lbl_new if not active_hunts else lbl_radar
    _cmdk_ht = st.session_state.pop("_cmdk_hunts_tool", None)
    if _cmdk_ht:
        _ht_map = {
            "radar": lbl_radar,
            "new": lbl_new,
            "adjust": lbl_adjust if active_hunts else lbl_radar,
            "history": lbl_hist if completed_hunts else lbl_radar,
        }
        _mapped_ht = _ht_map.get(_cmdk_ht)
        if _mapped_ht in tool_opts:
            st.session_state["hunts_tool_tab"] = _mapped_ht
    if st.session_state.get("hunts_tool_tab") not in tool_opts:
        st.session_state["hunts_tool_tab"] = default_tool

    sel_tool = st.segmented_control(
        "Hunt-Werkzeuge",
        options=tool_opts,
        label_visibility="collapsed",
        key="hunts_tool_tab",
    ) or default_tool

    st.markdown("<div style='height:0.45rem;'></div>", unsafe_allow_html=True)

    if sel_tool == lbl_radar:
        rc1, rc2, rc3 = st.columns([1.3, 1.15, 0.95], vertical_alignment="center")
        with rc1:
            rec_pool_kind = st.selectbox(
                "Quelle" if lang == "de" else "Pool",
                options=["Alle offenen Basisformen", "Nur Wunschliste", "Nur offene Legendäre", "Inkl. Sonderformen"],
                label_visibility="collapsed",
                key="rotom_rec_pool",
            )
        with rc2:
            rec_reg = st.selectbox(
                "Region" if lang == "de" else "Region",
                options=["Alle Regionen"] + REGIONS_ORDER,
                label_visibility="collapsed",
                key="rotom_rec_reg",
            )

        def _cb_rotom_roll() -> None:
            st.session_state["_rotom_search_mode"] = True
            st.session_state["_rotom_do_roll"] = True

        with rc3:
            st.button(
                "Ziel vorschlagen" if lang == "de" else "Suggest target",
                type="primary",
                width="stretch",
                key="btn_rotom_roll",
                on_click=_cb_rotom_roll,
            )

        wl_set_rec = set(load_wishlist())
        active_eids = {h["entry_id"] for h in active_hunts}
        candidates_rec: list[dict[str, Any]] = []
        for c in catalog:
            if entries.get(c["id"], {}).get("caught") or c["id"] in active_eids:
                continue
            if int(c["dex_num"]) in SHINY_LOCKED_INFO:
                continue
            if rec_reg != "Alle Regionen" and c["region"] != rec_reg:
                continue
            if rec_pool_kind == "Alle offenen Basisformen" and c["form_category"] != "Basis":
                continue
            elif rec_pool_kind == "Nur Wunschliste" and c["id"] not in wl_set_rec:
                continue
            elif rec_pool_kind == "Nur offene Legendäre" and not (c.get("is_legendary") or c.get("is_mythical")):
                continue
            candidates_rec.append(c)

        did_fresh_roll = False
        if st.session_state.pop("_rotom_do_roll", False):
            if candidates_rec:
                picked = random.choice(candidates_rec)
                st.session_state["_rotom_suggested_id"] = picked["id"]
                st.session_state["_rotom_roulette_seq"] = st.session_state.get("_rotom_roulette_seq", 0) + 1
                did_fresh_roll = True
            else:
                st.session_state["_rotom_suggested_id"] = ""
                st.info("Keine passenden offenen Pokémon in dieser Auswahl gefunden.")

        sug_id = st.session_state.get("_rotom_suggested_id", "")
        if sug_id in cat_by_id and int(cat_by_id[sug_id]["dex_num"]) in SHINY_LOCKED_INFO:
            st.session_state["_rotom_suggested_id"] = ""
            sug_id = ""
        if sug_id and sug_id in cat_by_id:
            sug = cat_by_id[sug_id]
            s_nm = _display_name(sug, lang)
            s_reg = _display_region(sug, lang)
            s_types_de = sug.get("types_de") or []
            s_types_lbl = _display_types(sug, lang)
            s_type_badges = "".join(
                type_icon_badge(td, tl, size=20) for td, tl in zip(s_types_de, s_types_lbl)
            )
            r_parity = "anim-a" if (st.session_state.get("_rotom_roulette_seq", 0) % 2 == 1) else "anim-b"

            if did_fresh_roll and show_rotom_notes:
                rec_msg = hunt_recommendation_message(
                    sug,
                    from_wishlist=(sug["id"] in wl_set_rec),
                    lang=lang,
                    last_msg=st.session_state.get("_rotom_last_msg", ""),
                )
                if rec_msg:
                    _render_rotom_speech_bubble(rec_msg, delay_cls="roulette-delay")

            veil_html = ""
            if did_fresh_roll:
                veil_html = (
                    f'<div class="rotom-rec-veil {r_parity}" aria-hidden="true">'
                    '<div class="rotom-rec-radar">'
                    '<span class="rotom-rec-ping"></span>'
                    '<span class="rotom-rec-radar-dot"></span>'
                    '</div>'
                    '<div class="rotom-rec-scan-meta">'
                    '<div class="rotom-drawer-loader-lbl">ROTOM RADAR · SCANNE OFFENE ZIELE…</div>'
                    '<div class="rotom-rec-scan-track"><div class="rotom-rec-scan-fill"></div></div>'
                    '</div>'
                    '</div>'
                )

            reveal_cls = f"rotom-rec-reveal {r_parity}" if did_fresh_roll else ""
            roll_seq_attr = f' data-roll-seq="{st.session_state.get("_rotom_roulette_seq", 0)}"' if did_fresh_roll else ""
            sc_l, sc_r = st.columns([3.0, 1.0], vertical_alignment="center")
            with sc_l:
                _render_html(
                    f'<div class="rotom-rec-wrap"{roll_seq_attr}>'
                    f'{veil_html}'
                    f'<div class="{reveal_cls}" style="display:flex;align-items:center;gap:1.5rem;">'
                    f'<div style="width:176px;height:176px;display:flex;align-items:center;justify-content:center;border-radius:14px;'
                    f'background:radial-gradient(circle at 50% 50%, rgba(255,255,255,0.08) 0%, transparent 68%);flex-shrink:0;">'
                    f'<img loading="eager" src="{_esc(sug["sprite_shiny"])}" width="160" height="160" style="object-fit:contain;" />'
                    f'</div>'
                    f'<div>'
                    f'<div style="display:inline-flex;align-items:center;gap:6px;font-family:var(--font-mono);font-size:11.5px;color:#94a3b8;font-weight:600;">'
                    f'#{sug["dex_num"]:04d} · {_esc(s_reg)} {shiny_icon_svg(12, "#ffffff", "")}</div>'
                    f'<div style="font-size:23px;font-weight:700;color:#f8fafc;letter-spacing:-0.02em;margin-top:4px;">{_esc(s_nm)}</div>'
                    f'<div style="display:flex;align-items:center;gap:5px;margin-top:8px;">{s_type_badges}</div>'
                    f'<div style="font-size:12px;color:#38bdf8;margin-top:11px;font-weight:500;">Ziel erfasst — bereit für den Hunt-Radar!</div>'
                    f'</div></div></div>'
                )
            with sc_r:
                if st.button("Als Hunt starten", type="primary", width="stretch", key="btn_start_suggested_hunt"):
                    create_hunt(
                        sug["id"],
                        game=games[0] if games else "",
                        method="Masuda-Methode",
                        shiny_charm=True,
                        odds_denom=get_default_odds("Masuda-Methode", shiny_charm=True),
                    )
                    st.session_state["_rotom_suggested_id"] = ""
                    st.rerun()
                if st.button("Details ansehen", width="stretch", key="btn_detail_suggested_hunt"):
                    st.session_state["_dlg_just_opened"] = True
                    _open_edit_dialog(sug, lang)

    elif sel_tool == lbl_new:
        sorted_choices = sorted(
            catalog,
            key=lambda c: (
                1 if entries.get(c["id"], {}).get("caught") else 0,
                0 if c["form_category"] == "Basis" else 1,
                c["dex_num"],
                c["id"],
            ),
        )
        choice_ids = [c["id"] for c in sorted_choices]

        def _fmt_choice(eid: str) -> str:
            it = cat_by_id[eid]
            nm = _display_name(it, lang)
            frm = _display_form(it, lang)
            suffix = f" ({frm})" if frm else ""
            status = " · Gefangen" if entries.get(eid, {}).get("caught") else ""
            return f"#{it['dex_num']:04d} {nm}{suffix}{status}"

        nc1, nc2, nc3 = st.columns([2.2, 1.4, 1.4])
        with nc1:
            sel_eid = st.selectbox(
                "Ziel-Pokémon" if lang == "de" else "Target Pokémon",
                options=choice_ids,
                format_func=_fmt_choice,
                key="new_hunt_pokemon",
            )
        with nc2:
            sel_game = st.selectbox(
                "Edition" if lang == "de" else "Game",
                options=games,
                key="new_hunt_game",
            )
        with nc3:
            sel_method = st.selectbox(
                "Methode" if lang == "de" else "Method",
                options=methods,
                key="new_hunt_method",
            )

        nc4, nc5, nc6 = st.columns([1.1, 1.2, 2.7], vertical_alignment="bottom")
        with nc4:
            charm = st.toggle("Schillerpin" if lang == "de" else "Shiny Charm", value=True, key="new_hunt_charm")
        suggested_odds = get_default_odds(sel_method, charm)
        with nc5:
            odds_denom = st.number_input(
                "Odds (1 : N)",
                min_value=1,
                max_value=65536,
                value=int(suggested_odds),
                step=1,
                key=f"new_hunt_odds_{sel_method}_{charm}",
            )
        with nc6:
            hunt_notes = st.text_input(
                "Notiz (optional)" if lang == "de" else "Note (optional)",
                placeholder="z. B. Mass Outbreak Ost-Provinz...",
                key="new_hunt_notes",
            )

        if st.button("Hunt starten" if lang == "de" else "Start Hunt", type="primary", key="btn_start_hunt"):
            create_hunt(
                sel_eid,
                game=sel_game,
                method=sel_method,
                shiny_charm=charm,
                odds_denom=int(odds_denom),
                notes=hunt_notes,
            )
            st.rerun()

    elif sel_tool == lbl_adjust and active_hunts:
        hunt_labels = {
            h["id"]: f"#{cat_by_id[h['entry_id']]['dex_num']:04d} {_display_name(cat_by_id[h['entry_id']], lang)} ({h.get('encounters', 0)})"
            for h in active_hunts
            if h["entry_id"] in cat_by_id
        }
        if hunt_labels:
            mc1, mc2, mc3 = st.columns([2.2, 1.2, 0.9], vertical_alignment="bottom")
            with mc1:
                sel_hid = st.selectbox(
                    "Hunt",
                    options=list(hunt_labels.keys()),
                    format_func=lambda k: hunt_labels[k],
                    key="manual_hunt_select",
                )
            cur_enc = next((int(h.get("encounters", 0)) for h in active_hunts if h["id"] == sel_hid), 0)
            with mc2:
                manual_val = st.number_input("Encounters", min_value=0, step=1, value=cur_enc, key="manual_hunt_val")
            with mc3:
                if st.button("Setzen" if lang == "de" else "Set", width="stretch", key="manual_hunt_btn"):
                    adjust_encounters(sel_hid, absolute=int(manual_val))
                    st.rerun()

    elif sel_tool == lbl_hist and completed_hunts:
        hist_cards: list[str] = ['<div class="hunt-history-grid">']
        for h in completed_hunts:
            it = cat_by_id.get(h["entry_id"])
            h_name = _display_name(it, lang) if it else h["entry_id"]
            h_num = f"#{it['dex_num']:04d}" if it else "#----"
            h_sp = _esc(it["sprite_shiny"]) if it else ""
            h_fb = _esc(it["sprite_shiny_fallback"]) if it else ""
            h_enc = int(h.get("encounters", 0))
            h_odds = max(1, int(h.get("odds_denom", 4096)))
            h_ratio = h_enc / h_odds if h_odds > 0 else 0.0
            h_badge_cls = "hunt-hist-badge over" if h_ratio >= 1.0 else "hunt-hist-badge under"
            h_date = _esc(h.get("caught_date", ""))
            h_chips = []
            if h.get("method"):
                h_chips.append(f'<span class="hunt-hist-chip"><span class="hunt-dot red"></span>{_esc(h["method"])}</span>')
            if h.get("game"):
                h_chips.append(f'<span class="hunt-hist-chip"><span class="hunt-dot cyan"></span>{_esc(h["game"])}</span>')
            img_html = (
                f'<img class="hunt-hist-sprite" src="{h_sp}" onerror="this.onerror=null;this.src=\'{h_fb}\';" alt="{_esc(h_name)}" />'
                if h_sp
                else '<div class="hunt-hist-sprite"></div>'
            )
            hist_cards.append(
                f'<div class="hunt-history-card">'
                f'{img_html}'
                f'<div class="hunt-hist-meta">'
                f'<div class="hunt-hist-top">'
                f'<span class="hunt-hist-num">{h_num}</span>'
                f'{shiny_icon_svg(11, "#ffffff", "")}'
                f'<span class="hunt-hist-date">{h_date}</span>'
                f'</div>'
                f'<div class="hunt-hist-name">{_esc(h_name)}</div>'
                f'<div class="hunt-hist-chips">{"".join(h_chips)}</div>'
                f'</div>'
                f'<div class="hunt-hist-right">'
                f'<div class="hunt-hist-enc">{h_enc:,}</div>'
                f'<div class="hunt-hist-odds">1 : {h_odds:,}</div>'
                f'<span class="{h_badge_cls}">{h_ratio:.2f}×</span>'
                f'</div>'
                f'</div>'
            )
        hist_cards.append("</div>")
        _render_html("".join(hist_cards))


def _render_analytics_tab(
    catalog: list[dict[str, Any]],
    progress: dict[str, Any],
    lang: str,
) -> None:
    entries = progress.get("entries", {})

    # Top Control Bar: Analytics Section + Scope Selector
    nav_c1, nav_c2 = st.columns([2.4, 1.5], vertical_alignment="center")
    with nav_c1:
        stats_section = st.segmented_control(
            "Bereich",
            options=["Übersicht", "Typen", "Methoden", "Chronik"],
            default="Übersicht",
            label_visibility="collapsed",
            key="analytics_section",
        ) or "Übersicht"
    with nav_c2:
        scope = st.segmented_control(
            "Umfang",
            options=["Basis-Dex (1.025)", f"Inkl. Formen ({len(catalog)})"],
            default="Basis-Dex (1.025)",
            label_visibility="collapsed",
            key="analytics_scope",
        ) or "Basis-Dex (1.025)"

    scope_items = (
        [c for c in catalog if c["form_category"] == "Basis"]
        if scope.startswith("Basis")
        else catalog
    )
    stats = compute_summary_stats(scope_items, entries)

    # Compact 5-KPI Row
    k1, k2, k3, k4, k5 = st.columns(5, gap="small")
    k1.metric("Gefangen" if lang == "de" else "Caught", f"{stats['caught']}", f"{stats['pct']:.1f}%")
    k2.metric("Offen" if lang == "de" else "Remaining", f"{stats['missing']}")
    k3.metric("Legendäre" if lang == "de" else "Legendary", f"{stats['leg_caught']} / {stats['leg_total']}")
    k4.metric("Mysteriöse" if lang == "de" else "Mythical", f"{stats['myth_caught']} / {stats['myth_total']}")
    k5.metric("Methode erfasst" if lang == "de" else "Method logged", f"{stats['with_method']} / {stats['caught']}")

    st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)

    if stats_section == "Übersicht":
        # 1. Master Progress Hero Card
        scope_tag = "Basis-Dex" if scope.startswith("Basis") else "Inkl. Formen"
        hero_title = "Shiny Living Dex Fortschritt" if lang == "de" else "Shiny Living Dex Progress"
        open_lbl = "offen" if lang == "de" else "remaining"
        _render_html(
            f'<div class="overview-hero">'
            f'<div class="overview-hero-top">'
            f'<div class="overview-hero-title">'
            f'{shiny_icon_svg(15, "#ffffff", "")}'
            f'<span>{hero_title}</span>'
            f'<span class="hunt-stat-pill">{stats["caught"]:,} / {stats["total"]:,}</span>'
            f'<span class="hunt-stat-pill">{stats["missing"]:,} {open_lbl}</span>'
            f'<span class="hunt-stat-pill">{scope_tag}</span>'
            f'</div>'
            f'<div class="overview-hero-pct">{stats["pct"]:.1f}%</div>'
            f'</div>'
            f'<div class="overview-bar-track">'
            f'<div class="overview-bar-fill" style="width:{min(100.0, stats["pct"]):.2f}%;"></div>'
            f'</div>'
            f'<div class="overview-ticks"><span>0%</span><span>25%</span><span>50%</span><span>75%</span><span>100%</span></div>'
            f'</div>'
        )

        # 2. 3-Column OLED Region Mastery Grid
        gen_tags = {
            "Kanto": "GEN 1",
            "Johto": "GEN 2",
            "Hoenn": "GEN 3",
            "Sinnoh": "GEN 4",
            "Einall": "GEN 5",
            "Kalos": "GEN 6",
            "Alola": "GEN 7",
            "Galar": "GEN 8",
            "Hisui": "HISUI",
            "Paldea": "GEN 9",
        }
        reg_cards_data: list[dict[str, Any]] = []
        for reg in REGIONS_ORDER:
            r_items = [it for it in scope_items if it["region"] == reg]
            if not r_items:
                continue
            r_tot = len(r_items)
            r_c = sum(1 for it in r_items if entries.get(it["id"], {}).get("caught"))
            r_p = (r_c / r_tot * 100.0) if r_tot else 0.0
            reg_cards_data.append({
                "region": reg,
                "label": _display_region(r_items[0], lang),
                "gen": gen_tags.get(reg, "REG"),
                "caught": r_c,
                "total": r_tot,
                "missing": r_tot - r_c,
                "pct": r_p,
            })

        _render_html(
            f'<div class="qe-section-label"><span>Regionen-Fortschritt</span>'
            f'<span class="qe-section-meta">{len(reg_cards_data)} Regionen</span></div>'
        )
        r_html: list[str] = ['<div class="type-mastery-grid" style="margin-bottom:0.95rem;">']
        for rd in reg_cards_data:
            is_done = rd["caught"] >= rd["total"] and rd["total"] > 0
            bar_c = "#4ade80" if is_done else ("#38bdf8" if rd["pct"] >= 60 else "#fbbf24")
            card_cls = "type-mastery-card is-complete" if is_done else "type-mastery-card"
            foot_right = (
                '<span style="color:#4ade80;font-weight:700;">✓ Komplett</span>'
                if is_done
                else f'{rd["missing"]} {open_lbl}'
            )
            r_html.append(
                f'<div class="{card_cls}" style="--t-col:{bar_c};">'
                f'<div class="type-mastery-top">'
                f'<span class="region-gen-pill">{_esc(rd["gen"])}</span>'
                f'<span class="type-mastery-name">{_esc(rd["label"])}</span>'
                f'<span class="type-mastery-pct" style="color:{bar_c};">{rd["pct"]:.1f}%</span>'
                f'</div>'
                f'<div class="stats-bar-track" style="margin-top:10px;">'
                f'<div class="stats-bar-fill" style="width:{min(100.0, rd["pct"]):.1f}%;background:{bar_c};"></div>'
                f'</div>'
                f'<div class="type-mastery-foot">'
                f'<span>{rd["caught"]} / {rd["total"]} gefangen</span>'
                f'{foot_right}'
                f'</div>'
                f'</div>'
            )
        r_html.append("</div>")
        _render_html("".join(r_html))

        # 3. 2-Column OLED Special Categories & Forms Grid
        spec_groups = [
            ("Basis-Dex (#0001–#1025)" if lang == "de" else "Base Dex (#0001–#1025)",
             [x for x in catalog if x["form_category"] == "Basis"], "#fbbf24"),
            ("Regionalformen" if lang == "de" else "Regional Forms",
             [x for x in catalog if x["form_category"] == "Regionalform"], "#38bdf8"),
            ("Alternativformen" if lang == "de" else "Alternate Forms",
             [x for x in catalog if x["form_category"] == "Alternativform"], "#94a3b8"),
            ("Legendäre" if lang == "de" else "Legendary",
             [x for x in catalog if x["form_category"] == "Basis" and x.get("is_legendary")], "#f97316"),
            ("Mysteriöse" if lang == "de" else "Mythical",
             [x for x in catalog if x["form_category"] == "Basis" and x.get("is_mythical")], "#a78bfa"),
            ("Ultrabestien" if lang == "de" else "Ultra Beasts",
             [x for x in catalog if x["form_category"] == "Basis" and x.get("is_ultra_beast")], "#ec4899"),
            ("Paradox-Pokémon" if lang == "de" else "Paradox Pokémon",
             [x for x in catalog if x["form_category"] == "Basis" and x.get("is_paradox")], "#4ade80"),
        ]
        _render_html(
            f'<div class="qe-section-label"><span>Spezial-Kategorien &amp; Formen</span>'
            f'<span class="qe-section-meta">{len(spec_groups)} Kategorien</span></div>'
        )
        s_html: list[str] = ['<div class="spec-cat-grid">']
        for lbl, grp, col in spec_groups:
            tot = len(grp)
            c = sum(1 for x in grp if entries.get(x["id"], {}).get("caught"))
            pct = (c / tot * 100.0) if tot else 0.0
            s_html.append(
                f'<div class="spec-cat-card">'
                f'<div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:7px;">'
                f'<span style="display:inline-flex;align-items:center;gap:7px;font-size:12.5px;font-weight:700;color:#f8fafc;">'
                f'<span style="width:7px;height:7px;border-radius:50%;background:{col};flex-shrink:0;"></span>'
                f'{_esc(lbl)}</span>'
                f'<span style="font-family:var(--font-mono);font-size:11px;color:#94a3b8;font-variant-numeric:tabular-nums;">'
                f'{c}/{tot} · <strong style="color:{col};">{pct:.1f}%</strong></span>'
                f'</div>'
                f'<div class="stats-bar-track">'
                f'<div class="stats-bar-fill" style="width:{min(100.0, pct):.1f}%;background:{col};"></div>'
                f'</div>'
                f'</div>'
            )
        s_html.append("</div>")
        _render_html("".join(s_html))

    elif stats_section == "Typen":
        type_rows: list[dict[str, Any]] = []
        for t_de in ALL_TYPES_DE:
            t_items = [it for it in scope_items if t_de in it.get("types_de", [])]
            tot = len(t_items)
            if tot == 0:
                continue
            c = sum(1 for it in t_items if entries.get(it["id"], {}).get("caught"))
            pct = (c / tot * 100.0) if tot else 0.0
            type_rows.append({
                "type_de": t_de,
                "label": t_de if lang == "de" else TYPE_DE_TO_EN.get(t_de, t_de),
                "caught": c,
                "total": tot,
                "missing": tot - c,
                "pct": pct,
                "color": TYPE_COLORS.get(t_de, "#38bdf8"),
            })
        type_rows.sort(key=lambda r: (-r["pct"], -r["caught"], r["type_de"]))

        if type_rows:
            best_t = type_rows[0]
            most_open_t = max(type_rows, key=lambda r: (r["missing"], -r["pct"]))
            done_cnt = sum(1 for r in type_rows if r["caught"] >= r["total"] and r["total"] > 0)
            tk1, tk2, tk3 = st.columns(3, gap="small")
            tk1.metric("Stärkster Typ" if lang == "de" else "Top type", best_t["label"], f"{best_t['pct']:.1f}% ({best_t['caught']}/{best_t['total']})")
            tk2.metric("Meiste offene" if lang == "de" else "Most remaining", most_open_t["label"], f"{most_open_t['missing']} offen ({most_open_t['pct']:.1f}%)")
            tk3.metric("Typen auf 100 %" if lang == "de" else "Types at 100%", f"{done_cnt} / {len(type_rows)}")
            st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)

        _render_html(
            f'<div class="qe-section-label"><span>Typen-Übersicht</span>'
            f'<span class="qe-section-meta">{len(type_rows)} Typen</span></div>'
        )
        t_cards_html: list[str] = ['<div class="type-mastery-grid">']
        for r in type_rows:
            is_done = r["caught"] >= r["total"] and r["total"] > 0
            c_cls = "type-mastery-card is-complete" if is_done else "type-mastery-card"
            bar_col = "#4ade80" if is_done else r["color"]
            foot_right = (
                '<span style="color:#4ade80;font-weight:700;">✓ Komplett</span>'
                if is_done
                else f'{r["missing"]} offen'
            )
            t_ico = type_icon_badge(r["type_de"], r["label"], size=24)
            t_cards_html.append(
                f'<div class="{c_cls}" style="--t-col:{_esc(r["color"])};">'
                f'<div class="type-mastery-top">'
                f'{t_ico}'
                f'<span class="type-mastery-name">{_esc(r["label"])}</span>'
                f'<span class="type-mastery-pct" style="color:{bar_col};">{r["pct"]:.0f}%</span>'
                f'</div>'
                f'<div class="stats-bar-track" style="margin-top:10px;">'
                f'<div class="stats-bar-fill" style="width:{min(100.0, r["pct"]):.1f}%;background:{bar_col};"></div>'
                f'</div>'
                f'<div class="type-mastery-foot">'
                f'<span>{r["caught"]} / {r["total"]} gefangen</span>'
                f'{foot_right}'
                f'</div>'
                f'</div>'
            )
        t_cards_html.append("</div>")
        _render_html("".join(t_cards_html))

    elif stats_section == "Methoden":
        from collections import Counter

        unspec = "Nicht angegeben" if lang == "de" else "Unspecified"
        include_unspec = st.toggle(
            "„Nicht angegeben“ einblenden" if lang == "de" else "Include unspecified",
            value=False,
            key="analytics_unspec",
        )

        method_counts: Counter[str] = Counter()
        game_counts: Counter[str] = Counter()
        matrix_counts: dict[tuple[str, str], int] = {}
        for it in scope_items:
            rec = entries.get(it["id"], {})
            if not rec.get("caught"):
                continue
            m = (rec.get("method") or "").strip()
            g = (rec.get("game") or "").strip()
            if m:
                method_counts[m] += 1
            elif include_unspec:
                method_counts[unspec] += 1
            if g:
                game_counts[g] += 1
            elif include_unspec:
                game_counts[unspec] += 1
            if m and g:
                matrix_counts[(m, g)] = matrix_counts.get((m, g), 0) + 1

        total_logged_m = sum(method_counts.values())
        total_logged_g = sum(game_counts.values())
        _render_html(
            f'<div class="hunt-header-row" style="margin:0.15rem 0 0.65rem;">'
            f'<span class="hunt-stat-pill">{max(total_logged_m, total_logged_g)} Fänge erfasst</span>'
            f'<span class="hunt-stat-pill">{len(method_counts)} Methoden</span>'
            f'<span class="hunt-stat-pill">{len(game_counts)} Editionen</span>'
            f'</div>'
        )

        def _render_rank_panel(counter: Counter[str], grad_css: str, empty_txt: str) -> str:
            if not counter:
                return f'<div class="oled-empty-card">{_esc(empty_txt)}</div>'
            items_sorted = counter.most_common()
            max_v = items_sorted[0][1] or 1
            tot_v = sum(v for _, v in items_sorted) or 1
            rows_html: list[str] = ['<div class="stats-panel">']
            for idx, (lbl, cnt) in enumerate(items_sorted, start=1):
                is_unspec = lbl == unspec
                bar_w = cnt / max_v * 100.0
                share = cnt / tot_v * 100.0
                r_cls = "rank-num top" if (idx <= 3 and not is_unspec) else "rank-num"
                bar_bg = "#475569" if is_unspec else grad_css
                rows_html.append(
                    f'<div class="rank-row">'
                    f'<div class="rank-top">'
                    f'<span class="{r_cls}">#{idx}</span>'
                    f'<span class="rank-label">{_esc(lbl)}</span>'
                    f'<span class="rank-val">{cnt} <span>· {share:.0f}%</span></span>'
                    f'</div>'
                    f'<div class="stats-bar-track">'
                    f'<div class="stats-bar-fill" style="width:{min(100.0, bar_w):.1f}%;background:{bar_bg};"></div>'
                    f'</div>'
                    f'</div>'
                )
            rows_html.append("</div>")
            return "".join(rows_html)

        m_c1, m_c2 = st.columns(2, gap="medium")
        with m_c1:
            _render_html(
                f'<div class="qe-section-label"><span>Gefangene Shinys je Methode</span>'
                f'<span class="qe-section-meta">{len(method_counts)} aktiv</span></div>'
            )
            _render_html(
                _render_rank_panel(
                    method_counts,
                    "linear-gradient(90deg, #38bdf8 0%, #6366f1 100%)",
                    "Noch keine Hunting-Methoden eingetragen.",
                )
            )
        with m_c2:
            _render_html(
                f'<div class="qe-section-label"><span>Gefangene Shinys je Edition</span>'
                f'<span class="qe-section-meta">{len(game_counts)} aktiv</span></div>'
            )
            _render_html(
                _render_rank_panel(
                    game_counts,
                    "linear-gradient(90deg, #34d399 0%, #fbbf24 100%)",
                    "Noch keine Editionen eingetragen.",
                )
            )

        st.markdown("<div style='height:0.55rem;'></div>", unsafe_allow_html=True)
        _render_html('<div class="qe-section-label"><span>Methode × Edition Matrix</span></div>')
        if not matrix_counts:
            _render_html('<div class="oled-empty-card">Keine Einträge mit Methode und Edition vorhanden.</div>')
        else:
            m_totals: Counter[str] = Counter()
            g_totals: Counter[str] = Counter()
            for (mk, gk), val in matrix_counts.items():
                m_totals[mk] += val
                g_totals[gk] += val
            row_methods = [k for k, _ in m_totals.most_common()]
            col_games = [k for k, _ in g_totals.most_common()]
            max_cell = max(matrix_counts.values()) or 1

            tbl: list[str] = ['<div class="stats-panel oled-matrix-wrap"><table class="oled-matrix"><thead><tr><th>Methode</th>']
            for gk in col_games:
                tbl.append(f'<th>{_esc(gk)}</th>')
            tbl.append('<th style="padding-right:14px;">Σ</th></tr></thead><tbody>')
            for mk in row_methods:
                tbl.append(f'<tr><td>{_esc(mk)}</td>')
                for gk in col_games:
                    val = matrix_counts.get((mk, gk), 0)
                    if val <= 0:
                        tbl.append('<td><span class="matrix-cell zero">·</span></td>')
                    else:
                        alpha = 0.16 + 0.56 * (val / max_cell)
                        b_alpha = min(0.85, alpha + 0.20)
                        tbl.append(
                            f'<td><span class="matrix-cell" style="background:rgba(56,189,248,{alpha:.2f});'
                            f'border:1px solid rgba(125,211,252,{b_alpha:.2f});">{val}</span></td>'
                        )
                tbl.append(f'<td class="matrix-total">{m_totals[mk]}</td></tr>')
            tbl.append('</tbody></table></div>')
            _render_html("".join(tbl))

    else:
        # 4. Catch Timeline, Hunt Records & Milestone Badges
        cat_by_id = {c["id"]: c for c in catalog}
        base_only = [c for c in catalog if c["form_category"] == "Basis"]
        base_caught_ids = {c["dex_num"] for c in base_only if entries.get(c["id"], {}).get("caught")}
        completed_hunts = load_hunts().get("completed", [])

        # Compute live Milestone Badges
        starter_nums = {
            1, 4, 7, 152, 155, 158, 252, 255, 258, 387, 390, 393,
            495, 498, 501, 650, 653, 656, 722, 725, 728, 810, 813, 816, 906, 909, 912,
        }
        eevee_nums = {133, 134, 135, 136, 196, 197, 470, 471, 700}

        def _reg_prog(rname: str) -> tuple[int, int]:
            ritems = [c for c in base_only if c["region"] == rname]
            return sum(1 for c in ritems if c["dex_num"] in base_caught_ids), len(ritems)

        kanto_c, kanto_t = _reg_prog("Kanto")
        johto_c, johto_t = _reg_prog("Johto")
        hoenn_c, hoenn_t = _reg_prog("Hoenn")
        sinnoh_c, sinnoh_t = _reg_prog("Sinnoh")
        leg_c = sum(1 for c in base_only if c.get("is_legendary") and c["dex_num"] in base_caught_ids)

        milestones = [
            ("Erste 100 Shinys", min(len(base_caught_ids), 100), 100),
            ("Halbzeit-Meister (500+)", min(len(base_caught_ids), 500), 500),
            ("Kanto 100 %", kanto_c, kanto_t),
            ("Johto 100 %", johto_c, johto_t),
            ("Hoenn 100 %", hoenn_c, hoenn_t),
            ("Sinnoh 100 %", sinnoh_c, sinnoh_t),
            ("Alle 27 Basis-Starter", len(starter_nums & base_caught_ids), len(starter_nums)),
            ("Evoli-Familie komplett", len(eevee_nums & base_caught_ids), len(eevee_nums)),
            ("Legenden-Jäger (15+)", min(leg_c, 15), 15),
            ("Hunt-Veteran (5+ Hunts)", min(len(completed_hunts), 5), 5),
        ]

        _render_html('<div class="qe-section-label"><span>Meilenstein-Badges</span><span class="qe-section-meta">Live-Fortschritt</span></div>')
        badge_cards: list[str] = []
        for title, cur_v, tgt_v in milestones:
            done = cur_v >= tgt_v and tgt_v > 0
            pct_v = (cur_v / tgt_v * 100.0) if tgt_v else 0.0
            dot_col = "#4ade80" if done else "#38bdf8"
            m_cls = "milestone-card is-done" if done else "milestone-card"
            tag = "FREIGESCHALTET" if done else f"{cur_v} / {tgt_v}"
            badge_cls = "pill pill-green" if done else "pill pill-neutral"
            badge_cards.append(
                f'<div class="{m_cls}">'
                f'<div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">'
                f'<span style="font-size:12.5px;font-weight:700;color:#f8fafc;">{_esc(title)}</span>'
                f'<span class="{badge_cls}" style="font-family:var(--font-mono);font-size:9.5px;padding:1px 6px;">{tag}</span>'
                f'</div>'
                f'<div class="stats-bar-track" style="margin-top:9px;">'
                f'<div class="stats-bar-fill" style="width:{min(100.0, pct_v):.1f}%;background:{dot_col};"></div>'
                f'</div>'
                f'</div>'
            )
        _render_html(f'<div class="milestone-grid">{"".join(badge_cards)}</div>')

        # Glücks- & Ausdauer-Rekorde (from logged encounters / completed hunts)
        enc_records: list[tuple[str, int, str]] = []
        for item in catalog:
            r = entries.get(item["id"], {})
            if r.get("caught") and (r.get("encounters") or 0) > 0:
                enc_records.append((_display_name(item, lang), int(r["encounters"]), r.get("method", "")))
        for ch in completed_hunts:
            if int(ch.get("encounters", 0)) > 0:
                nm = _display_name(cat_by_id[ch["entry_id"]], lang) if ch["entry_id"] in cat_by_id else ch["entry_id"]
                enc_records.append((nm, int(ch["encounters"]), ch.get("method", "")))

        _render_html('<div class="qe-section-label"><span>Glücks- &amp; Ausdauer-Rekorde</span></div>')
        rc1, rc2, rc3 = st.columns(3, gap="small")
        if enc_records:
            fastest = min(enc_records, key=lambda x: x[1])
            longest = max(enc_records, key=lambda x: x[1])
            avg_enc = sum(x[1] for x in enc_records) / len(enc_records)
            rc1.metric("Schnellster Fang", f"{fastest[1]:,}", fastest[0])
            rc2.metric("Längster Hunt", f"{longest[1]:,}", longest[0])
            rc3.metric("Ø Versuche", f"{avg_enc:,.0f}", f"{len(enc_records)} Einträge")
        else:
            rc1.metric("Schnellster Fang", "—", "Noch keine Versuche erfasst")
            rc2.metric("Längster Hunt", "—", "Trage Versuche im Detail-Tab ein")
            rc3.metric("Abgeschlossene Hunts", f"{len(completed_hunts)}")

        # Catch Timeline List (clean visual hairline list instead of table)
        def _parse_caught_date(raw: str) -> tuple[int, int, int]:
            s = (raw or "").strip()
            if not s:
                return (0, 0, 0)
            for sep in (".", "-", "/"):
                if sep in s:
                    parts = s.split(sep)
                    if len(parts) == 3 and all(p.strip().isdigit() for p in parts):
                        a, b, c = int(parts[0]), int(parts[1]), int(parts[2])
                        if len(parts[0].strip()) == 4:
                            return (a, b, c)
                        if len(parts[2].strip()) == 4:
                            return (c, b, a)
            return (0, 0, 0)

        _render_html('<div class="qe-section-label"><span>Fang-Chronik (nach Datum)</span></div>')
        chron_rows: list[dict[str, Any]] = []
        for item in catalog:
            r = entries.get(item["id"], {})
            if r.get("caught") and (r.get("caught_date") or "").strip():
                chron_rows.append({
                    "Datum": r["caught_date"].strip(),
                    "dex_num": item["dex_num"],
                    "name": _display_name(item, lang),
                    "sprite": item["sprite_shiny"],
                    "game": r.get("game", ""),
                    "method": r.get("method", ""),
                    "enc": int(r.get("encounters") or 0),
                })
        if chron_rows:
            chron_rows.sort(key=lambda x: (_parse_caught_date(x["Datum"]), x["dex_num"]), reverse=True)
            c_html: list[str] = []
            for cr in chron_rows[:50]:
                meta_chips: list[str] = []
                if cr["game"]:
                    meta_chips.append(f'<span class="pill pill-neutral">{_esc(cr["game"])}</span>')
                if cr["method"]:
                    meta_chips.append(f'<span class="pill pill-neutral">{_esc(cr["method"])}</span>')
                if cr["enc"]:
                    meta_chips.append(f'<span class="pill pill-amber">{cr["enc"]:,} Versuche</span>')
                if not meta_chips:
                    meta_chips.append('<span class="pill pill-green">Gefangen</span>')
                c_html.append(
                    f'<div class="chron-row">'
                    f'<div class="oled-sprite-stage" style="width:40px;height:40px;">'
                    f'<img src="{_esc(cr["sprite"])}" width="36" height="36" style="object-fit:contain;" />'
                    f'</div>'
                    f'<span style="font-family:var(--font-mono);font-size:11px;color:#64748b;">#{cr["dex_num"]:04d}</span>'
                    f'{shiny_icon_svg(11, "#ffffff", "")}'
                    f'<span style="font-size:13px;font-weight:700;color:#f8fafc;">{_esc(cr["name"])}</span>'
                    f'<div style="display:flex;align-items:center;gap:5px;flex-wrap:wrap;margin-left:auto;">{"".join(meta_chips)}</div>'
                    f'<span class="chron-date-pill">{_esc(cr["Datum"])}</span>'
                    f'</div>'
                )
            _render_html(f'<div class="stats-panel">{"".join(c_html)}</div>')
        else:
            _render_html(
                '<div class="oled-empty-card">'
                'Sobald du bei gefangenen Shinys ein Fangdatum (TT.MM.JJJJ oder YYYY-MM-DD) einträgst oder einen Hunt abschließt, erscheint hier automatisch deine Fang-Chronik.'
                '</div>'
            )


def _render_import_export_tab(
    catalog: list[dict[str, Any]],
    progress: dict[str, Any],
    lang: str,
) -> None:
    c1, c2 = st.columns(2, gap="large")
    with c1:
        _render_html('<div class="qe-section-label"><span>CSV Import</span></div>')
        merge_mode = st.radio(
            "Modus" if lang == "de" else "Mode",
            options=["Zusammenführen", "Überschreiben"],
            horizontal=True,
            key="csv_merge_mode",
        )
        do_merge = merge_mode == "Zusammenführen"

        uploaded = st.file_uploader("CSV-Datei", type=["csv"], key="csv_uploader", label_visibility="collapsed")
        if uploaded is not None:
            if st.button("CSV importieren", type="primary"):
                text = uploaded.getvalue().decode("utf-8-sig", errors="replace")
                res = import_csv_text(text, catalog, progress, merge=do_merge)
                st.success(f"{res['imported']} Zeilen verarbeitet, {res['caught']} gefangene Shinys.")
                st.rerun()

        if DEFAULT_SOURCE_CSV.exists():
            st.divider()
            if st.button(f"Lokale {DEFAULT_SOURCE_CSV.name} neu einlesen"):
                text = DEFAULT_SOURCE_CSV.read_text(encoding="utf-8-sig")
                res = import_csv_text(text, catalog, progress, merge=do_merge)
                st.success(f"{res['imported']} Zeilen, {res['caught']} gefangene Shinys.")
                st.rerun()

    with c2:
        _render_html('<div class="qe-section-label"><span>CSV Backup Export</span></div>')
        csv_data = export_progress_csv(catalog, progress)
        st.download_button(
            label="CSV herunterladen" if lang == "de" else "Download CSV",
            data=csv_data.encode("utf-8-sig"),
            file_name="shiny_living_dex_backup.csv",
            mime="text/csv",
            type="primary",
        )
        _render_html(
            f'<div style="margin-top:0.55rem; font-size:11.5px; color:#565b65; font-family:var(--font-mono);">'
            f'Stand: {_esc(progress.get("last_updated", "—"))}</div>'
        )


def _render_rotom_speech_bubble(
    message: str,
    *,
    delay_cls: str = "",
) -> None:
    if not message:
        return
    seq = st.session_state.get("_rotom_speech_seq", 0) + 1
    st.session_state["_rotom_speech_seq"] = seq
    st.session_state["_rotom_last_msg"] = message
    # Render ONLY a read-only trigger marker so React's DOM is never mutated by the JS typewriter!
    _render_html(
        f'<span class="rotom-speech-trigger" data-seq="{seq}" '
        f'data-delay="{_esc(delay_cls)}" data-msg="{_esc(message)}" '
        f'style="display:none;"></span>'
    )


def _render_rotom_boot_sequence() -> bool:
    """Spielt beim ersten Laden der Session einmalig die Vollbild-Rotom-Startanimation ab."""
    if st.session_state.get("_rotom_boot_done"):
        return False
    st.session_state["_rotom_boot_done"] = True

    cur_hr = datetime.now().hour
    is_night_boot = cur_hr >= 23 or cur_hr < 5
    sleepy_lid_l = (
        '<path d="M18 22L50 22L50 3L18 3Z" fill="#c92d23"/><line x1="20" y1="22" x2="48" y2="22" stroke="#181213" stroke-width="2"/>'
        if is_night_boot else ""
    )
    sleepy_lid_r = (
        '<path d="M68 22L100 22L100 3L68 3Z" fill="#c92d23"/><line x1="70" y1="22" x2="98" y2="22" stroke="#181213" stroke-width="2"/>'
        if is_night_boot else ""
    )
    sleepy_zzz = (
        '<g class="rotom-zzz" pointer-events="none">'
        '<text x="103" y="15" fill="#bae6fd" font-family="monospace" font-size="9" font-weight="700">z</text>'
        '<text x="109" y="9" fill="#e0f2fe" font-family="monospace" font-size="11" font-weight="800">Z</text>'
        '</g>'
        if is_night_boot else ""
    )

    boot_svg = (
        '<svg width="340" height="138" viewBox="0 0 118 48" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M36 44C36 22 46 8 59 8C72 8 82 22 82 44Z" fill="#181213"/>'
        '<g transform="rotate(-14 34 25)">'
        '<ellipse cx="34" cy="25" rx="14.5" ry="20.5" fill="#ffffff" stroke="#181213" stroke-width="2.2"/>'
        '<line x1="19.5" y1="25" x2="25.5" y2="25" stroke="#0284c7" stroke-width="2.2"/>'
        '<line x1="42.5" y1="25" x2="48.5" y2="25" stroke="#0284c7" stroke-width="2.2"/>'
        '<g class="rotom-boot-iris">'
        '<ellipse cx="34" cy="25" rx="8.8" ry="13.5" fill="url(#rotomBootIris)"/>'
        '<ellipse cx="31.5" cy="19.5" rx="2.6" ry="4.2" fill="#e0f2fe" fill-opacity="0.78"/>'
        '</g>'
        f'{sleepy_lid_l}'
        '</g>'
        '<g transform="rotate(14 84 25)">'
        '<ellipse cx="84" cy="25" rx="14.5" ry="20.5" fill="#ffffff" stroke="#181213" stroke-width="2.2"/>'
        '<line x1="69.5" y1="25" x2="75.5" y2="25" stroke="#0284c7" stroke-width="2.2"/>'
        '<line x1="92.5" y1="25" x2="98.5" y2="25" stroke="#0284c7" stroke-width="2.2"/>'
        '<g class="rotom-boot-iris">'
        '<ellipse cx="84" cy="25" rx="8.8" ry="13.5" fill="url(#rotomBootIris)"/>'
        '<ellipse cx="81.5" cy="19.5" rx="2.6" ry="4.2" fill="#e0f2fe" fill-opacity="0.78"/>'
        '</g>'
        f'{sleepy_lid_r}'
        '</g>'
        f'{sleepy_zzz}'
        '<defs>'
        '<linearGradient id="rotomBootIris" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#38bdf8"/>'
        '<stop offset="100%" stop-color="#0284c7"/>'
        '</linearGradient>'
        '</defs>'
        '</svg>'
    )

    boot_html = f"""
    <div class="rotom-boot-screen" aria-hidden="true">
        <div class="rotom-boot-corners">
            <div class="rotom-speakers">
                <span class="rotom-spk-dot"></span>
                <span class="rotom-spk-dot"></span>
            </div>
            <div style="display:flex; align-items:center; gap:0.85rem;">
                <span class="rotom-cam-lens"></span>
                <div class="rotom-speakers">
                    <span class="rotom-spk-dot"></span>
                    <span class="rotom-spk-dot"></span>
                </div>
            </div>
        </div>
        <div class="rotom-boot-eyes-wrap">
            <div class="rotom-boot-eyes-blink">{boot_svg}</div>
        </div>
        <div class="rotom-boot-caption">ROTOM POKÉDEX · SHINY LIVING DEX</div>
    </div>
    """
    _render_html(boot_html)
    return True


def _trigger_rotom_shutdown(caught: int, total: int, lang: str) -> None:
    """Zeigt die Rotom-Abschalt-Animation mit Abschiedsspruch und beendet danach Tab & App."""
    bye_msg = farewell_message(caught=caught, total=total, lang=lang)
    sleep_svg = (
        '<svg width="320" height="130" viewBox="0 0 118 48" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M36 44C36 22 46 8 59 8C72 8 82 22 82 44Z" fill="#181213"/>'
        '<g transform="rotate(-14 34 25)">'
        '<ellipse cx="34" cy="25" rx="14.5" ry="20.5" fill="#ffffff" stroke="#181213" stroke-width="2.2"/>'
        '<ellipse cx="34" cy="25" rx="8.8" ry="13.5" fill="#38bdf8"/>'
        '<ellipse cx="31.5" cy="19.5" rx="2.6" ry="4.2" fill="#e0f2fe" fill-opacity="0.78"/>'
        '</g>'
        '<g transform="rotate(14 84 25)">'
        '<ellipse cx="84" cy="25" rx="14.5" ry="20.5" fill="#ffffff" stroke="#181213" stroke-width="2.2"/>'
        '<ellipse cx="84" cy="25" rx="8.8" ry="13.5" fill="#38bdf8"/>'
        '<ellipse cx="81.5" cy="19.5" rx="2.6" ry="4.2" fill="#e0f2fe" fill-opacity="0.78"/>'
        '</g>'
        '</svg>'
    )
    shutdown_html = f"""
    <div class="rotom-shutdown-overlay">
        <div class="rotom-shutdown-chassis">
            <div class="rotom-shutdown-eyes">{sleep_svg}</div>
            <div class="rotom-shutdown-msg">{_esc(bye_msg)}</div>
            <div class="rotom-shutdown-sub">ROTOM OS · SHUTDOWN</div>
        </div>
    </div>
    """
    _render_html(shutdown_html)

    def _delayed_close_and_exit() -> None:
        time.sleep(4.25)
        close_script = """
        tell application "Safari"
            set winList to every window
            repeat with w in winList
                try
                    set allTabs to every tab of w
                    set matchTabs to (every tab of w whose URL contains "localhost:8509")
                    if (count of matchTabs) > 0 then
                        if (count of allTabs) <= (count of matchTabs) then
                            close w
                        else
                            repeat with t in matchTabs
                                close t
                            end repeat
                        end if
                    end if
                end try
            end repeat
        end tell
        """
        try:
            subprocess.run(
                ["/usr/bin/osascript", "-e", close_script],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
            )
        except Exception:
            pass
        time.sleep(0.2)
        try:
            os.kill(os.getpid(), signal.SIGTERM)
        except Exception:
            os._exit(0)

    threading.Thread(target=_delayed_close_and_exit, daemon=True).start()


def _cat_pill_html(cat_de: str) -> str:
    return category_icon_badge(cat_de)


def _render_pokemon_learnset_tab(active_item: dict[str, Any], lang: str) -> None:
    learnset = fetch_pokemon_learnset(int(active_item["pokeapi_id"]))
    if not learnset:
        st.info(
            "Keine Attacken-Daten für diese Form in PokéAPI verfügbar."
            if lang == "de"
            else "No learnset data available in PokéAPI for this form."
        )
        return

    moves_by_id = get_moves_by_identifier()
    vg_keys = list(learnset.keys())
    g_c1, g_c2 = st.columns([1.8, 2.2], vertical_alignment="center")
    with g_c1:
        sel_vg = st.selectbox(
            "Edition für Attacken",
            options=vg_keys,
            format_func=lambda k: VERSION_GROUP_LABELS_DE.get(k, k.replace("-", " ").title()),
            label_visibility="collapsed",
            key=f"dlg_moves_vg_{active_item['id']}",
        )
    vg_data = learnset.get(sel_vg, {})
    lv_list = vg_data.get("level_up", [])
    tm_list = vg_data.get("machine", [])
    egg_list = vg_data.get("egg", [])
    tut_list = vg_data.get("tutor", [])
    total_m = len(lv_list) + len(tm_list) + len(egg_list) + len(tut_list)
    with g_c2:
        _render_html(
            f'<div style="text-align:right;font-family:var(--font-mono);font-size:11.5px;color:#8a8f98;">'
            f'{len(lv_list)} Level · {len(tm_list)} TM/TP · {len(egg_list)} Zucht · {len(tut_list)} Sonstige ({total_m} gesamt)'
            f'</div>'
        )

    def _render_bucket(title: str, accent: str, rows: list[dict[str, Any]], *, show_level: bool = False) -> None:
        if not rows:
            return
        _render_html(
            f'<div class="learnset-section-head" style="border-left-color:{accent};">'
            f'<span>{_esc(title)}</span>'
            f'<span style="font-family:var(--font-mono);font-size:11px;color:#8a8f98;font-weight:500;">{len(rows)} Attacken</span>'
            f'</div>'
        )
        # Sort non-level buckets alphabetically by German move name
        ordered = rows
        if not show_level:
            ordered = sorted(
                rows,
                key=lambda r: (moves_by_id.get(r["move"], {}).get("name_de" if lang == "de" else "name_en", r["move"])).lower(),
            )
        html_rows: list[str] = []
        for r in ordered:
            m = moves_by_id.get(r["move"], {})
            m_nm = m.get("name_de" if lang == "de" else "name_en") or r["move"].replace("-", " ").title()
            t_de = m.get("type_de", "Normal")
            t_lbl = t_de if lang == "de" else TYPE_DE_TO_EN.get(t_de, t_de)
            c_de = m.get("category_de", "Status")
            pwr = str(m["power"]) if m.get("power") is not None else "—"
            acc = f"{m['accuracy']}%" if m.get("accuracy") is not None else "—"
            pp = str(m["pp"]) if m.get("pp") is not None else "—"
            desc = m.get("desc_de" if lang == "de" else "desc_en", "")

            if show_level:
                lv = int(r.get("level", 0))
                lv_lbl = "Entw." if lv == 0 else f"Lv. {lv}"
                lead_badge = f'<span style="font-family:var(--font-mono);font-size:11px;font-weight:700;color:#38bdf8;min-width:48px;display:inline-block;">{lv_lbl}</span>'
            else:
                lead_badge = ""

            html_rows.append(
                f'<div class="learnset-row">'
                f'<div style="flex:1;min-width:220px;">'
                f'<div style="display:flex;align-items:center;gap:0.45rem;flex-wrap:wrap;">'
                f'{lead_badge}'
                f'<span style="font-size:13px;font-weight:600;color:#f2f3f5;">{_esc(m_nm)}</span>'
                f'{type_icon_badge(t_de, t_lbl)}'
                f'{_cat_pill_html(c_de)}'
                f'</div>'
                f'{f"<div style=font-size:11px;color:#8a8f98;margin-top:3px;line-height:1.35;>{_esc(desc)}</div>" if desc else ""}'
                f'</div>'
                f'<div style="display:flex;align-items:center;gap:0.85rem;font-family:var(--font-mono);font-size:11.5px;color:#cbd5e1;flex-shrink:0;">'
                f'<span><span style="color:#565b65;">Stärke</span> <strong>{pwr}</strong></span>'
                f'<span><span style="color:#565b65;">Gen.</span> {acc}</span>'
                f'<span><span style="color:#565b65;">AP</span> {pp}</span>'
                f'</div>'
                f'</div>'
            )
        _render_html("".join(html_rows))

    _render_bucket("Level-Aufstieg", "#38bdf8", lv_list, show_level=True)
    _render_bucket("TM / TP", "#fbbf24", tm_list, show_level=False)
    _render_bucket("Ei-Attacken (Zucht)", "#f472b6", egg_list, show_level=False)
    _render_bucket("Attacken-Lehrer & Sonstige", "#a78bfa", tut_list, show_level=False)


def _render_moves_dex_tab(lang: str) -> None:
    moves = load_moves_catalog()
    if not moves:
        st.info("Attacken-Katalog nicht gefunden.")
        return

    type_labels = [t if lang == "de" else TYPE_DE_TO_EN[t] for t in ALL_TYPES_DE]
    type_rev = {lbl: t for lbl, t in zip(type_labels, ALL_TYPES_DE)}
    sort_opts = ["num_asc", "num_desc", "alpha_asc", "power_desc", "power_asc"]
    sort_lbls = {
        "num_asc": "↑ Nr.",
        "num_desc": "↓ Nr.",
        "alpha_asc": "↑ A–Z",
        "power_desc": "↓ Stärke",
        "power_asc": "↑ Stärke",
    }
    cat_opts = ["Alle", "Physisch", "Spezial", "Status"]
    gen_opts = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]

    def _reset_moves_flt() -> None:
        for k in ("mv_search", "mv_sort", "mv_types", "mv_cat", "mv_gen", "_moves_limit"):
            st.session_state.pop(k, None)

    with st.container(key="datadex_moves_bar"):
        m1, m2, m3, m4, m5, m6 = st.columns([1.65, 0.9, 1.35, 0.95, 0.9, 0.38], gap="small", vertical_alignment="center")
        with m1:
            mv_q = st.text_input(
                "Attacke suchen",
                placeholder="Attacke suchen…",
                label_visibility="collapsed",
                key="mv_search",
                live="220ms",
            )
        with m2:
            mv_sort = st.selectbox(
                "Sortierung",
                options=sort_opts,
                format_func=lambda k: sort_lbls.get(k, k),
                label_visibility="collapsed",
                key="mv_sort",
            )
        with m3:
            mv_types_lbl = st.multiselect(
                "Typ",
                options=type_labels,
                placeholder="Typen" if lang == "de" else "Types",
                label_visibility="collapsed",
                key="mv_types",
            )
        with m4:
            mv_cat = st.selectbox(
                "Kategorie",
                options=cat_opts,
                format_func=lambda c: "Kategorie" if c == "Alle" else c,
                label_visibility="collapsed",
                key="mv_cat",
            )
        with m5:
            mv_gen = st.selectbox(
                "Generation",
                options=gen_opts,
                format_func=lambda g: "Generation" if g == 0 else f"Gen {g}",
                label_visibility="collapsed",
                key="mv_gen",
            )
        with m6:
            has_mv_flt = bool((mv_q or "").strip() or mv_types_lbl or mv_cat != "Alle" or mv_gen != 0 or mv_sort != "num_asc")
            st.button(
                ":material/restart_alt:",
                key="reset_moves_flt",
                type="primary" if has_mv_flt else "secondary",
                disabled=not has_mv_flt,
                width="stretch",
                help="Filter zurücksetzen",
                on_click=_reset_moves_flt,
            )

    sel_types_de = {type_rev[lbl] for lbl in mv_types_lbl if lbl in type_rev}
    q_clean = (mv_q or "").strip().lower()

    filtered_mv: list[dict[str, Any]] = []
    for m in moves:
        if sel_types_de and m["type_de"] not in sel_types_de:
            continue
        if mv_cat != "Alle" and m["category_de"] != mv_cat:
            continue
        if mv_gen != 0 and int(m.get("generation", 0)) != mv_gen:
            continue
        if q_clean:
            hay = f"{m['id']} {m['id']:04d} {m['name_de'].lower()} {m['name_en'].lower()} {m.get('desc_de','').lower()}"
            if q_clean not in hay:
                continue
        filtered_mv.append(m)

    if mv_sort == "num_desc":
        filtered_mv.sort(key=lambda x: -x["id"])
    elif mv_sort == "alpha_asc":
        filtered_mv.sort(key=lambda x: (x["name_de"] if lang == "de" else x["name_en"]).lower())
    elif mv_sort == "power_desc":
        filtered_mv.sort(key=lambda x: (0 if x.get("power") is not None else 1, -(x.get("power") or 0), x["id"]))
    elif mv_sort == "power_asc":
        filtered_mv.sort(key=lambda x: (0 if x.get("power") is not None else 1, (x.get("power") or 0), x["id"]))
    else:
        filtered_mv.sort(key=lambda x: x["id"])

    _render_html(
        f'<div class="qe-section-label">'
        f'<span>Attacken-Dex</span>'
        f'<span class="qe-section-meta">{len(filtered_mv)} von {len(moves)} Attacken</span>'
        f'</div>'
    )

    if not filtered_mv:
        _render_html('<div class="oled-empty-card">Keine passenden Attacken gefunden.</div>')
        return

    max_mv = int(st.session_state.get("_moves_limit", 80))
    vis_mv = filtered_mv[:max_mv]
    cols = st.columns(2, gap="small")
    for idx, m in enumerate(vis_mv):
        nm = m["name_de"] if lang == "de" else m["name_en"]
        alt_nm = m["name_en"] if lang == "de" else m["name_de"]
        t_de = m["type_de"]
        t_lbl = t_de if lang == "de" else TYPE_DE_TO_EN.get(t_de, t_de)
        pwr = str(m["power"]) if m.get("power") is not None else "—"
        acc = f"{m['accuracy']} %" if m.get("accuracy") is not None else "—"
        pp = str(m["pp"]) if m.get("pp") is not None else "—"
        prio = int(m.get("priority") or 0)
        prio_pill = f'<span class="pill pill-amber">Prio {"+" if prio > 0 else ""}{prio}</span>' if prio != 0 else ""
        desc = m.get("desc_de" if lang == "de" else "desc_en", "")

        with cols[idx % 2]:
            _render_html(
                f'<div class="move-card">'
                f'<div class="move-card-head">'
                f'<div style="display:flex;align-items:baseline;gap:0.4rem;min-width:0;overflow:hidden;">'
                f'<span style="font-family:var(--font-mono);font-size:11px;color:#565b65;flex-shrink:0;">#{m["id"]:03d}</span>'
                f'<span style="font-size:14px;font-weight:700;color:#f2f3f5;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{_esc(nm)}</span>'
                f'<span style="font-size:11px;color:#565b65;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">({_esc(alt_nm)})</span>'
                f'</div>'
                f'<div style="display:flex;align-items:center;gap:0.35rem;flex-shrink:0;">'
                f'{type_icon_badge(t_de, t_lbl)}'
                f'{_cat_pill_html(m["category_de"])}'
                f'{prio_pill}'
                f'<span class="pill pill-neutral">Gen {m["generation"]}</span>'
                f'</div>'
                f'</div>'
                f'<div class="move-card-metrics">'
                f'<span class="move-metric-chip"><span>Stärke</span> <strong>{pwr}</strong></span>'
                f'<span class="move-metric-chip"><span>Genauigk.</span> {acc}</span>'
                f'<span class="move-metric-chip"><span>AP</span> {pp}</span>'
                f'</div>'
                f'{f"<div class=move-card-tooltip>{_esc(desc)}</div>" if desc else ""}'
                f'</div>'
            )

    if len(filtered_mv) > max_mv:
        if st.button(f"Weitere Attacken laden ({len(filtered_mv) - max_mv} übrig)", width="stretch", key="mv_load_more"):
            st.session_state["_moves_limit"] = max_mv + 80
            st.rerun()


def _render_abilities_dex_tab(
    catalog: list[dict[str, Any]],
    progress: dict[str, Any],
    lang: str,
) -> None:
    abilities = load_abilities_catalog()
    if not abilities:
        st.warning("Fähigkeiten-Katalog nicht gefunden.")
        return

    entries = progress.get("entries", {})
    base_by_dex = {int(c["dex_num"]): c for c in catalog if c.get("form_category") == "Basis"}

    f1, f2, f3 = st.columns([2.2, 1.0, 1.15], vertical_alignment="center")
    with f1:
        ab_q = st.text_input(
            "Fähigkeit suchen",
            placeholder="Fähigkeit, Effekt oder Pokémon suchen (z. B. Flammkörper, Bedroher)…",
            label_visibility="collapsed",
            key="ab_search_q",
            live="220ms",
        )
    with f2:
        ab_gen = st.selectbox(
            "Generation",
            options=[0, 3, 4, 5, 6, 7, 8, 9],
            format_func=lambda g: "Alle Gens" if g == 0 else f"Gen {g}",
            label_visibility="collapsed",
            key="ab_gen_sel",
        )
    with f3:
        ab_sort = st.selectbox(
            "Sortierung",
            options=["num_asc", "alpha_asc", "poke_desc"],
            format_func=lambda s: {
                "num_asc": "↑ Nr. (#001)",
                "alpha_asc": "↑ Name (A–Z)",
                "poke_desc": "↓ Meiste Pokémon",
            }.get(s, s),
            label_visibility="collapsed",
            key="ab_sort_sel",
        )

    # Selected ability detail drawer (shows all Pokémon with this ability)
    sel_ab_id = st.session_state.get("_ab_selected_id")
    if sel_ab_id is not None:
        sel_ab = next((a for a in abilities if a["id"] == sel_ab_id), None)
        if sel_ab:
            s_nm = sel_ab["name_de"] if lang == "de" else sel_ab["name_en"]
            s_alt = sel_ab["name_en"] if lang == "de" else sel_ab["name_de"]
            s_desc = sel_ab.get("desc_de" if lang == "de" else "desc_en", "")
            ab_scroll_seq = int(st.session_state.get("_ab_scroll_seq", 0))
            hdr_l, hdr_r = st.columns([4.5, 0.9], vertical_alignment="center")
            with hdr_l:
                _render_html(
                    f'<div class="planner-hero" data-scroll-top-seq="{ab_scroll_seq}" style="border-left:3px solid #38bdf8;margin-bottom:0.45rem;">'
                    f'<div>'
                    f'<div style="display:flex;align-items:center;gap:0.5rem;flex-wrap:wrap;">'
                    f'<span style="font-family:var(--font-mono);font-size:11px;color:#64748b;">#{sel_ab["id"]:03d}</span>'
                    f'<span style="font-size:16px;font-weight:700;color:#f8fafc;">{_esc(s_nm)}</span>'
                    f'<span style="font-size:12px;color:#64748b;">({_esc(s_alt)})</span>'
                    f'<span class="pill pill-neutral">Gen {sel_ab["generation"]}</span>'
                    f'<span class="pill pill-blue">{len(sel_ab["pokemon"])} Pokémon</span>'
                    f'</div>'
                    f'<div style="font-size:12.5px;color:#cbd5e1;margin-top:5px;line-height:1.45;">{_esc(s_desc)}</div>'
                    f'</div>'
                    f'</div>'
                )
            with hdr_r:
                if st.button("✕ Schließen", key="ab_close_sel", width="stretch"):
                    st.session_state.pop("_ab_selected_id", None)
                    st.rerun()

            p_list = sel_ab.get("pokemon", [])
            if p_list:
                p_cols = st.columns(3, gap="small")
                for pidx, p_entry in enumerate(p_list):
                    it = base_by_dex.get(int(p_entry["p"]))
                    if not it:
                        continue
                    is_h = bool(p_entry.get("h"))
                    is_c = bool(entries.get(it["id"], {}).get("caught"))
                    pnm = _display_name(it, lang)
                    t_icons = "".join(
                        type_icon_badge(td, td if lang == "de" else TYPE_DE_TO_EN.get(td, td), size=18)
                        for td in it.get("types_de", [])
                    )
                    vf_pill = '<span class="pill pill-amber">VF</span>' if is_h else '<span class="pill pill-neutral">Normal</span>'
                    sh_pill = '<span class="pill pill-green">✓</span>' if is_c else ""
                    with p_cols[pidx % 3]:
                        cc1, cc2 = st.columns([3.8, 0.85], vertical_alignment="center")
                        with cc1:
                            _render_html(
                                f'<div class="planner-target-card" style="padding:0.42rem 0.6rem;gap:0.5rem;">'
                                f'<img src="{_esc(it["sprite_shiny"])}" width="40" height="40" style="object-fit:contain;flex-shrink:0;" />'
                                f'<div style="min-width:0;flex:1;">'
                                f'<div style="display:flex;align-items:center;gap:0.32rem;">'
                                f'<span style="font-family:var(--font-mono);font-size:10px;color:#565b65;">#{it["dex_num"]:04d}</span>'
                                f'<span style="font-size:12.5px;font-weight:600;color:#f2f3f5;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{_esc(pnm)}</span>'
                                f'</div>'
                                f'<div style="display:flex;align-items:center;gap:0.28rem;margin-top:3px;">{t_icons}{vf_pill}{sh_pill}</div>'
                                f'</div>'
                                f'</div>'
                            )
                        with cc2:
                            if st.button(":material/visibility:", key=f"ab_poke_{sel_ab['id']}_{it['id']}", width="stretch"):
                                st.session_state["_dlg_just_opened"] = True
                                _open_edit_dialog(it, lang)
            st.markdown("---")

    q_clean = (ab_q or "").strip().lower()
    filtered_ab: list[dict[str, Any]] = []
    for a in abilities:
        if ab_gen != 0 and int(a.get("generation", 0)) != ab_gen:
            continue
        if q_clean:
            hay = f"{a['id']} {a['id']:03d} {a['name_de'].lower()} {a['name_en'].lower()} {a.get('desc_de','').lower()}"
            if q_clean not in hay:
                # Also match Pokémon names having this ability
                poke_hit = any(
                    q_clean in base_by_dex[int(pe["p"])]["name_de"].lower()
                    or q_clean in base_by_dex[int(pe["p"])]["name_en"].lower()
                    for pe in a.get("pokemon", [])
                    if int(pe["p"]) in base_by_dex
                )
                if not poke_hit:
                    continue
        filtered_ab.append(a)

    if ab_sort == "alpha_asc":
        filtered_ab.sort(key=lambda x: (x["name_de"] if lang == "de" else x["name_en"]).lower())
    elif ab_sort == "poke_desc":
        filtered_ab.sort(key=lambda x: (-len(x.get("pokemon", [])), x["id"]))
    else:
        filtered_ab.sort(key=lambda x: x["id"])

    _render_html(
        f'<div class="qe-section-label">'
        f'<span>Fähigkeiten-Dex</span>'
        f'<span class="qe-section-meta">{len(filtered_ab)} von {len(abilities)} Fähigkeiten</span>'
        f'</div>'
    )

    if not filtered_ab:
        _render_html('<div class="oled-empty-card">Keine passenden Fähigkeiten gefunden.</div>')
        return

    max_ab = int(st.session_state.get("_ab_limit", 60))
    vis_ab = filtered_ab[:max_ab]
    cols = st.columns(2, gap="small")
    for idx, a in enumerate(vis_ab):
        nm = a["name_de"] if lang == "de" else a["name_en"]
        alt_nm = a["name_en"] if lang == "de" else a["name_de"]
        desc = a.get("desc_de" if lang == "de" else "desc_en", "")
        p_all = a.get("pokemon", [])
        n_total = len(p_all)
        n_vf = sum(1 for x in p_all if x.get("h"))
        vf_txt = f" · {n_vf} VF" if n_vf > 0 else ""

        with cols[idx % 2]:
            c_card, c_btn = st.columns([4.1, 0.72], vertical_alignment="center")
            with c_card:
                _render_html(
                    f'<div class="move-card">'
                    f'<div class="move-card-head">'
                    f'<div style="display:flex;align-items:baseline;gap:0.4rem;min-width:0;overflow:hidden;">'
                    f'<span style="font-family:var(--font-mono);font-size:11px;color:#565b65;flex-shrink:0;">#{a["id"]:03d}</span>'
                    f'<span style="font-size:14px;font-weight:700;color:#f2f3f5;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{_esc(nm)}</span>'
                    f'<span style="font-size:11px;color:#565b65;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">({_esc(alt_nm)})</span>'
                    f'</div>'
                    f'<span class="pill pill-neutral" style="flex-shrink:0;">Gen {a["generation"]}</span>'
                    f'</div>'
                    f'<div style="display:flex;align-items:center;justify-content:space-between;gap:0.45rem;margin-top:6px;">'
                    f'<span style="font-size:11.5px;color:#94a3b8;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{_esc(desc)}</span>'
                    f'<span class="pill pill-blue" style="flex-shrink:0;">{n_total} Pokémon{vf_txt}</span>'
                    f'</div>'
                    f'<div class="move-card-tooltip">{_esc(desc)}</div>'
                    f'</div>'
                )
            with c_btn:
                is_open = sel_ab_id == a["id"]
                if st.button(
                    ":material/group:",
                    key=f"ab_open_{a['id']}",
                    type="primary" if is_open else "secondary",
                    width="stretch",
                    help="Alle Pokémon mit dieser Fähigkeit anzeigen",
                ):
                    if is_open:
                        st.session_state["_ab_selected_id"] = None
                    else:
                        st.session_state["_ab_selected_id"] = a["id"]
                        st.session_state["_ab_scroll_seq"] = int(st.session_state.get("_ab_scroll_seq", 0)) + 1
                    st.rerun()

    if len(filtered_ab) > max_ab:
        if st.button(f"Mehr Fähigkeiten laden ({len(filtered_ab) - max_ab} weitere)", key="ab_load_more", width="stretch"):
            st.session_state["_ab_limit"] = max_ab + 80
            st.rerun()


def _render_items_dex_tab(lang: str) -> None:
    items = load_items_catalog()
    if not items:
        st.warning("Item-Katalog nicht gefunden.")
        return

    f1, f2, f3 = st.columns([2.1, 1.35, 1.05], vertical_alignment="center")
    with f1:
        it_q = st.text_input(
            "Item suchen",
            placeholder="Item-Name oder Effekt suchen (z. B. Schillerpin, Premierball, Überreste)…",
            label_visibility="collapsed",
            key="it_search_q",
            live="220ms",
        )
    with f2:
        it_grp = st.selectbox(
            "Kategorie",
            options=ITEM_GROUPS_ORDER,
            format_func=lambda g: "Alle Kategorien" if g == "Alle" else g,
            label_visibility="collapsed",
            key="it_group_sel",
        )
    with f3:
        it_sort = st.selectbox(
            "Sortierung",
            options=["num_asc", "alpha_asc", "cost_desc", "cost_asc"],
            format_func=lambda s: {
                "num_asc": "↑ Nr. (#001)",
                "alpha_asc": "↑ Name (A–Z)",
                "cost_desc": "↓ Preis (hoch)",
                "cost_asc": "↑ Preis (niedrig)",
            }.get(s, s),
            label_visibility="collapsed",
            key="it_sort_sel",
        )

    q_clean = (it_q or "").strip().lower()
    filtered_it: list[dict[str, Any]] = []
    for it in items:
        if it_grp != "Alle" and it.get("group_de") != it_grp:
            continue
        if q_clean:
            hay = f"{it['id']} {it['id']:04d} {it['name_de'].lower()} {it['name_en'].lower()} {it.get('desc_de','').lower()} {it.get('group_de','').lower()}"
            if q_clean not in hay:
                continue
        filtered_it.append(it)

    if it_sort == "alpha_asc":
        filtered_it.sort(key=lambda x: (x["name_de"] if lang == "de" else x["name_en"]).lower())
    elif it_sort == "cost_desc":
        filtered_it.sort(key=lambda x: (-int(x.get("cost", 0)), x["id"]))
    elif it_sort == "cost_asc":
        filtered_it.sort(key=lambda x: (0 if int(x.get("cost", 0)) > 0 else 1, int(x.get("cost", 0)), x["id"]))
    else:
        filtered_it.sort(key=lambda x: x["id"])

    _render_html(
        f'<div class="qe-section-label">'
        f'<span>Item-Dex</span>'
        f'<span class="qe-section-meta">{len(filtered_it)} von {len(items)} Items · Maus über Karte für Details</span>'
        f'</div>'
    )

    if not filtered_it:
        _render_html('<div class="oled-empty-card">Keine passenden Items gefunden.</div>')
        return

    max_it = int(st.session_state.get("_it_limit", 80))
    vis_it = filtered_it[:max_it]
    cols = st.columns(2, gap="small")
    for idx, it in enumerate(vis_it):
        nm = it["name_de"] if lang == "de" else it["name_en"]
        alt_nm = it["name_en"] if lang == "de" else it["name_de"]
        grp = it.get("group_de", "Sonstiges")
        acc = ITEM_GROUP_ACCENTS.get(grp, "#94a3b8")
        cost = int(it.get("cost", 0))
        cost_txt = f"{cost:,} ₽".replace(",", ".") if cost > 0 else "Spezial"
        desc = it.get("desc_de" if lang == "de" else "desc_en", "")
        sp = it.get("sprite", "")

        with cols[idx % 2]:
            _render_html(
                f'<div class="item-card">'
                f'<img class="item-card-sprite" src="{_esc(sp)}" loading="lazy" '
                f'onerror="this.style.visibility=\'hidden\';" alt="{_esc(nm)}" />'
                f'<div class="item-card-body">'
                f'<div class="move-card-head">'
                f'<div style="display:flex;align-items:baseline;gap:0.4rem;min-width:0;overflow:hidden;">'
                f'<span style="font-family:var(--font-mono);font-size:11px;color:#565b65;flex-shrink:0;">#{it["id"]:04d}</span>'
                f'<span style="font-size:14px;font-weight:700;color:#f2f3f5;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{_esc(nm)}</span>'
                f'<span style="font-size:11px;color:#565b65;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">({_esc(alt_nm)})</span>'
                f'</div>'
                f'<span class="move-metric-chip" style="flex-shrink:0;">{_esc(cost_txt)}</span>'
                f'</div>'
                f'<div style="display:flex;align-items:center;gap:0.45rem;min-width:0;">'
                f'<span class="pill" style="background:{acc}1f;border-color:{acc}66;color:{acc};flex-shrink:0;">{_esc(grp)}</span>'
                f'<span style="font-size:11.5px;color:#8a8f98;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{_esc(desc)}</span>'
                f'</div>'
                f'</div>'
                f'<div class="move-card-tooltip">{_esc(desc)}</div>'
                f'</div>'
            )

    if len(filtered_it) > max_it:
        if st.button(f"Mehr Items laden ({len(filtered_it) - max_it} weitere)", key="it_load_more", width="stretch"):
            st.session_state["_it_limit"] = max_it + 100
            st.rerun()


_SW_SPRITE_BASE = "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/items"

_SW_BASE_INGREDIENTS: list[tuple[str, str]] = [
    ("Tomate", "tomato"),
    ("Zwiebel", "onion"),
    ("Grüne Paprika", "green-bell-pepper"),
    ("Frikadelle", "hamburger"),
]

_SW_TYPE_LEFT: list[tuple[str, str, str]] = [
    ("Normal", "Tofu", "tofu"),
    ("Feuer", "Rote Paprika", "red-bell-pepper"),
    ("Wasser", "Gurke", "cucumber"),
    ("Elektro", "Gelbe Paprika", "yellow-bell-pepper"),
    ("Pflanze", "Salat", "lettuce"),
    ("Eis", "Klibbe-Stick", "klawf-stick"),
    ("Kampf", "Gewürzgurke", "pickle"),
    ("Gift", "Grüne Paprika", "green-bell-pepper"),
    ("Boden", "Kochschinken", "ham"),
]

_SW_TYPE_RIGHT: list[tuple[str, str, str]] = [
    ("Flug", "Roher Schinken", "prosciutto"),
    ("Psycho", "Zwiebel", "onion"),
    ("Käfer", "Mini-Tomate", "cherry-tomatoes"),
    ("Gestein", "Gebratener Speck", "bacon"),
    ("Geist", "Rote Zwiebel", "red-onion"),
    ("Drache", "Avocado", "avocado"),
    ("Unlicht", "Räucherfilet", "smoked-fillet"),
    ("Stahl", "Frikadelle", "hamburger"),
    ("Fee", "Tomate", "tomato"),
]

_SW_HERBA_MYSTICAS: list[tuple[str, str, str, str]] = [
    ("Bitteres Geheimgewürz", "Bitter", "bitter-herba-mystica", "#4ade80"),
    ("Scharfes Geheimgewürz", "Scharf", "spicy-herba-mystica", "#f97316"),
    ("Salziges Geheimgewürz", "Salzig", "salty-herba-mystica", "#cbd5e1"),
    ("Saures Geheimgewürz", "Sauer", "sour-herba-mystica", "#facc15"),
    ("Süßes Geheimgewürz", "Süß", "sweet-herba-mystica", "#f472b6"),
]


def _render_sandwiches_dex_tab(lang: str) -> None:
    _render_html(
        f'<div class="planner-hero" style="border-left:3px solid #f97316;margin-bottom:0.85rem;">'
        f'<div style="max-width:74%;">'
        f'<div style="display:flex;align-items:center;gap:0.5rem;flex-wrap:wrap;">'
        f'<span style="font-size:16px;font-weight:700;color:#f2f3f5;">Shiny-Sandwich-Rezepte (Karmesin &amp; Purpur)</span>'
        f'<span class="pill pill-neutral">Paldea / Kitakami / Blaubeer-Akademie</span>'
        f'</div>'
        f'<div style="display:flex;align-items:center;gap:0.38rem;flex-wrap:wrap;margin-top:7px;">'
        f'<span class="pill pill-amber">{shiny_icon_svg(12, "#ffffff", "")} Schillerkraft Lv. 3</span>'
        f'<span class="pill pill-blue">Titelkraft Lv. 3</span>'
        f'<span class="pill pill-green">Begegnungskraft Lv. 3</span>'
        f'</div>'
        f'</div>'
        f'<div style="text-align:right;">'
        f'<div style="font-family:var(--font-mono);font-size:23px;font-weight:700;color:#f2f3f5;line-height:1;">18</div>'
        f'<div style="font-size:11px;color:#8a8f98;margin-top:3px;">Typen-Rezepte</div>'
        f'</div>'
        f'</div>'
    )

    # Step 1: Base ingredients (1 serving each)
    base_parts: list[str] = []
    for idx, (de_name, slug) in enumerate(_SW_BASE_INGREDIENTS):
        if idx > 0:
            base_parts.append('<span class="sw-plus">+</span>')
        base_parts.append(
            f'<div class="sw-ing-chip">'
            f'<img src="{_SW_SPRITE_BASE}/{slug}.png" loading="lazy" alt="{_esc(de_name)}" />'
            f'<span class="sw-ing-name">{_esc(de_name)}</span>'
            f'<span class="sw-qty-badge">1×</span>'
            f'</div>'
        )
    _render_html(
        '<div class="sw-step-card">'
        '<div class="sw-step-head">'
        '<span class="sw-step-num">1</span>'
        '<span class="sw-step-title">Je eine Portion der folgenden Basis-Zutaten</span>'
        '<span class="sw-step-meta">Immer identisch · 4 Slots</span>'
        '</div>'
        f'<div class="sw-base-row">{"".join(base_parts)}</div>'
        '</div>'
    )

    # Step 2: Type-specific ingredients (2 servings each, exact 2-column chart order)
    all_type_rows = _SW_TYPE_LEFT + _SW_TYPE_RIGHT
    type_lookup: dict[str, tuple[str, str]] = {t_de: (ing_de, slug) for t_de, ing_de, slug in all_type_rows}
    grid_items: list[str] = []
    for i in range(9):
        for t_de, ing_de, slug in (_SW_TYPE_LEFT[i], _SW_TYPE_RIGHT[i]):
            t_col = TYPE_ICON_BG.get(t_de, "#38bdf8")
            t_lbl = t_de if lang == "de" else TYPE_DE_TO_EN.get(t_de, t_de)
            ico = type_icon_badge(t_de, t_lbl, size=24)
            sp_url = f"{_SW_SPRITE_BASE}/{slug}.png"
            grid_items.append(
                f'<div class="sw-type-row" style="--sw-tcol:{_esc(t_col)};">'
                f'<div class="sw-type-left">'
                f'{ico}'
                f'<span class="sw-type-name">{_esc(t_lbl)}</span>'
                f'</div>'
                f'<div class="sw-type-right">'
                f'<span class="sw-double-sprite">'
                f'<img src="{sp_url}" loading="lazy" alt="{_esc(ing_de)}" />'
                f'<img src="{sp_url}" loading="lazy" alt="" aria-hidden="true" />'
                f'</span>'
                f'<span class="sw-ing-label">{_esc(ing_de)}</span>'
                f'<span class="sw-qty-badge">2×</span>'
                f'</div>'
                f'</div>'
            )
    _render_html(
        '<div class="sw-step-card">'
        '<div class="sw-step-head">'
        '<span class="sw-step-num">2</span>'
        '<span class="sw-step-title">Zwei Portionen der Zutat für deinen gewünschten Typ</span>'
        '<span class="sw-step-meta">2× gleiche Zutat · 2 Slots</span>'
        '</div>'
        f'<div class="sw-type-grid">{"".join(grid_items)}</div>'
        '</div>'
    )

    # Step 3: Any 2 Herba Mysticas
    herba_cards: list[str] = []
    for de_name, short_lbl, slug, h_col in _SW_HERBA_MYSTICAS:
        herba_cards.append(
            f'<div class="sw-herba-card" style="--sw-hcol:{_esc(h_col)};">'
            f'<img src="{_SW_SPRITE_BASE}/{slug}.png" loading="lazy" alt="{_esc(de_name)}" />'
            f'<span class="sw-herba-name">{_esc(de_name)}</span>'
            f'<span class="sw-herba-sub">{_esc(short_lbl)}</span>'
            f'</div>'
        )
    _render_html(
        '<div class="sw-step-card">'
        '<div class="sw-step-head">'
        '<span class="sw-step-num">3</span>'
        '<span class="sw-step-title">Zwei beliebige Geheimgewürze hinzufügen</span>'
        '<span class="sw-step-meta">Frei kombinierbar · auch doppelt möglich</span>'
        '</div>'
        f'<div class="sw-herba-grid">{"".join(herba_cards)}</div>'
        '</div>'
    )

    # Step 4: Interactive Sandwich Preview (default: Drache)
    type_options = [t_de for t_de, _, _ in all_type_rows]
    hdr_l, hdr_r = st.columns([3.0, 1.3], vertical_alignment="center")
    with hdr_l:
        _render_html(
            '<div class="sw-step-head" style="margin-bottom:0.35rem;">'
            '<span class="sw-step-num">4</span>'
            '<span class="sw-step-title">Sandwich zusammenbauen — Live-Vorschau</span>'
            '</div>'
        )
    with hdr_r:
        prev_type = st.selectbox(
            "Vorschau-Typ",
            options=type_options,
            index=type_options.index("Drache"),
            format_func=lambda t: t if lang == "de" else TYPE_DE_TO_EN.get(t, t),
            label_visibility="collapsed",
            key="sw_preview_type",
        ) or "Drache"

    prev_ing_de, prev_slug = type_lookup[prev_type]
    prev_col = TYPE_ICON_BG.get(prev_type, "#38bdf8")
    prev_lbl = prev_type if lang == "de" else TYPE_DE_TO_EN.get(prev_type, prev_type)
    prev_ico = type_icon_badge(prev_type, prev_lbl, size=18)

    slots_html: list[str] = []
    for de_name, slug in _SW_BASE_INGREDIENTS:
        slots_html.append(
            f'<div class="sw-slot" title="1× {_esc(de_name)}">'
            f'<img src="{_SW_SPRITE_BASE}/{slug}.png" loading="lazy" alt="{_esc(de_name)}" />'
            f'</div>'
        )
    for _ in range(2):
        slots_html.append(
            f'<div class="sw-slot is-type" style="--sw-tcol:{_esc(prev_col)};" title="2× {_esc(prev_ing_de)}">'
            f'<img src="{_SW_SPRITE_BASE}/{prev_slug}.png" loading="lazy" alt="{_esc(prev_ing_de)}" />'
            f'</div>'
        )
    for h_name, _, h_slug, _ in (_SW_HERBA_MYSTICAS[1], _SW_HERBA_MYSTICAS[0]):
        slots_html.append(
            f'<div class="sw-slot is-herba" title="Beispiel: {_esc(h_name)} (2 beliebige)">'
            f'<img src="{_SW_SPRITE_BASE}/{h_slug}.png" loading="lazy" alt="{_esc(h_name)}" />'
            f'</div>'
        )

    _render_html(
        '<div class="sw-step-card">'
        '<div class="sw-preview-wrap">'
        '<div>'
        f'<div class="sw-preview-bar">{"".join(slots_html)}</div>'
        f'<div style="font-size:11px;color:#8a8f98;margin-top:0.42rem;">'
        f'Basis (4×) + <strong style="color:#e2e8f0;">2× {_esc(prev_ing_de)}</strong> + 2 beliebige Geheimgewürze (Beispiel: Scharf &amp; Bitter)'
        f'</div>'
        '</div>'
        '<div class="sw-power-list">'
        f'<div class="sw-power-row"><span class="sw-power-name">{prev_ico} Schillerkraft: {_esc(prev_lbl)}</span><span class="sw-power-lvl">Lv. 3</span></div>'
        f'<div class="sw-power-row"><span class="sw-power-name">{prev_ico} Titelkraft: {_esc(prev_lbl)}</span><span class="sw-power-lvl">Lv. 3</span></div>'
        f'<div class="sw-power-row"><span class="sw-power-name">{prev_ico} Begegnungskraft: {_esc(prev_lbl)}</span><span class="sw-power-lvl">Lv. 3</span></div>'
        '</div>'
        '</div>'
        '</div>'
    )


@st.cache_data(show_spinner=False)
def _load_dyna_riesennest() -> dict[str, list[dict[str, Any]]]:
    if not DYNA_RIESENNEST_PATH.exists():
        return {"enemies": [], "bosses": []}
    try:
        return json.loads(DYNA_RIESENNEST_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"enemies": [], "bosses": []}


def _resolve_dyna_catalog_item(
    row: dict[str, Any],
    cat_by_id: dict[str, dict[str, Any]],
    base_by_dex: dict[int, dict[str, Any]],
) -> dict[str, Any] | None:
    dex = int(row.get("dex_num", 0))
    if row.get("is_gmax"):
        hit = cat_by_id.get(f"{dex:04d}-gmax")
        if hit:
            return hit
    fl = row.get("form_label", "")
    suffix_map = {
        "Alola": "-alola",
        "Galar": "-galar",
        "Blaulinig": "-blue-striped",
        "Nachtform": "-midnight",
        "Kohldampf": "-hangry",
    }
    if fl in suffix_map:
        hit = cat_by_id.get(f"{dex:04d}{suffix_map[fl]}")
        if hit:
            return hit
    return base_by_dex.get(dex)


def _render_dyna_riesennest_tab(
    catalog: list[dict[str, Any]],
    progress: dict[str, Any],
    lang: str,
) -> None:
    dyna = _load_dyna_riesennest()
    enemies = dyna.get("enemies", [])
    bosses = dyna.get("bosses", [])
    if not enemies and not bosses:
        _render_html('<div class="oled-empty-card">Dyna-Riesennest-Daten (<code>data/dyna_riesennest.json</code>) nicht gefunden.</div>')
        return

    entries = progress.get("entries", {})
    cat_by_id = {c["id"]: c for c in catalog}
    base_by_dex = {int(c["dex_num"]): c for c in catalog if c.get("form_category") == "Basis"}

    boss_caught = 0
    for b in bosses:
        it = _resolve_dyna_catalog_item(b, cat_by_id, base_by_dex)
        if it and entries.get(it["id"], {}).get("caught"):
            boss_caught += 1
    enemy_caught = 0
    for e in enemies:
        it = _resolve_dyna_catalog_item(e, cat_by_id, base_by_dex)
        if it and entries.get(it["id"], {}).get("caught"):
            enemy_caught += 1

    _render_html(
        f'<div class="planner-hero" style="border-left:3px solid #ec4899;margin-bottom:0.75rem;">'
        f'<div style="max-width:72%;">'
        f'<div style="display:flex;align-items:center;gap:0.5rem;flex-wrap:wrap;">'
        f'<span style="font-size:16px;font-weight:700;color:#f2f3f5;">Dyna-Riesennest (Schwert &amp; Schild)</span>'
        f'<span class="pill pill-neutral">Schneelande der Krone</span>'
        f'</div>'
        f'<div style="display:flex;align-items:center;gap:0.38rem;flex-wrap:wrap;margin-top:7px;">'
        f'<span class="pill pill-amber">{shiny_icon_svg(12, "#ffffff", "")} 1:100 mit Schillerpin</span>'
        f'<span class="pill pill-blue">{len(bosses)} Endgegner (Lv. 70)</span>'
        f'<span class="pill pill-neutral">{len(enemies)} Dyna-Raid-Gegner (Lv. 65)</span>'
        f'</div>'
        f'</div>'
        f'<div style="text-align:right;">'
        f'<div style="font-family:var(--font-mono);font-size:22px;font-weight:700;color:#f2f3f5;line-height:1;">{boss_caught} / {len(bosses)}</div>'
        f'<div style="font-size:11px;color:#8a8f98;margin-top:3px;">Endgegner als Shiny</div>'
        f'<div style="font-family:var(--font-mono);font-size:11px;color:#64748b;margin-top:2px;">{enemy_caught} / {len(enemies)} Gegner gefangen</div>'
        f'</div>'
        f'</div>'
    )

    mode = st.segmented_control(
        "Dyna-Tabelle",
        options=["bosses", "enemies"],
        default="bosses",
        format_func=lambda k: f"Dyna-Raid-Endgegner ({len(bosses)})" if k == "bosses" else f"Dyna-Raid-Gegner ({len(enemies)})",
        label_visibility="collapsed",
        key="dyna_table_mode",
    ) or "bosses"
    is_boss = mode == "bosses"
    source_rows = bosses if is_boss else enemies

    type_opts = ["Alle"] + list(TYPE_ICON_BG.keys())
    if is_boss:
        c_q, c_t, c_ed, c_m = st.columns([2.2, 1.05, 1.15, 1.15], gap="small", vertical_alignment="center")
        with c_q:
            dyna_q = st.text_input(
                "Dyna-Riesennest durchsuchen",
                placeholder="Pokémon, Dex-Nr., Attacke oder Fähigkeit suchen…",
                label_visibility="collapsed",
                key="dyna_search_q",
                live="220ms",
            )
        with c_t:
            dyna_type = st.selectbox(
                "Typ",
                options=type_opts,
                format_func=lambda t: "Alle Typen" if t == "Alle" else (t if lang == "de" else TYPE_DE_TO_EN.get(t, t)),
                label_visibility="collapsed",
                key="dyna_type_flt",
            )
        with c_ed:
            dyna_ed = st.selectbox(
                "Edition",
                options=["all", "both", "sword", "shield"],
                format_func=lambda k: {
                    "all": "Alle Editionen",
                    "both": "Beide Editionen",
                    "sword": "Nur Schwert",
                    "shield": "Nur Schild",
                }.get(k, k),
                label_visibility="collapsed",
                key="dyna_ed_flt",
            )
        with c_m:
            only_missing = st.toggle("Nur fehlende Shinys", value=False, key="dyna_only_missing")
        only_gmax = False
    else:
        c_q, c_t, c_g, c_m = st.columns([2.2, 1.05, 1.1, 1.15], gap="small", vertical_alignment="center")
        with c_q:
            dyna_q = st.text_input(
                "Dyna-Riesennest durchsuchen",
                placeholder="Pokémon, Dex-Nr., Attacke oder Fähigkeit suchen…",
                label_visibility="collapsed",
                key="dyna_search_q",
                live="220ms",
            )
        with c_t:
            dyna_type = st.selectbox(
                "Typ",
                options=type_opts,
                format_func=lambda t: "Alle Typen" if t == "Alle" else (t if lang == "de" else TYPE_DE_TO_EN.get(t, t)),
                label_visibility="collapsed",
                key="dyna_type_flt",
            )
        with c_g:
            only_gmax = st.toggle("Nur Gigadynamax", value=False, key="dyna_only_gmax")
        with c_m:
            only_missing = st.toggle("Nur fehlende Shinys", value=False, key="dyna_only_missing")
        dyna_ed = "all"

    q_clean = (dyna_q or "").strip().lower()
    vis_rows: list[tuple[dict[str, Any], dict[str, Any] | None, bool]] = []
    for r in source_rows:
        it = _resolve_dyna_catalog_item(r, cat_by_id, base_by_dex)
        is_caught = bool(it and entries.get(it["id"], {}).get("caught"))
        if only_missing and is_caught:
            continue
        if only_gmax and not r.get("is_gmax"):
            continue
        if is_boss and dyna_ed != "all" and r.get("exclusivity", "both") != dyna_ed:
            continue
        if dyna_type != "Alle":
            types_de = (it.get("types_de") or []) if it else []
            if dyna_type not in types_de:
                continue
        if q_clean:
            nm_de = it["name_de"].lower() if it else ""
            nm_en = it["name_en"].lower() if it else ""
            hay = " ".join([
                f"{int(r['dex_num']):04d}",
                str(r["dex_num"]),
                nm_de,
                nm_en,
                (r.get("form_label") or "").lower(),
                " ".join(r.get("moves") or []).lower(),
                (r.get("extra_move") or "").lower(),
                (r.get("ability") or "").lower(),
            ])
            if q_clean not in hay:
                continue
        vis_rows.append((r, it, is_caught))

    _render_html(
        f'<div class="qe-section-label">'
        f'<span>{"Dyna-Raid-Endgegner" if is_boss else "Dyna-Raid-Gegner"}</span>'
        f'<span class="qe-section-meta">{len(vis_rows)} von {len(source_rows)} Einträgen · Quelle: PokéWiki (offline gecacht)</span>'
        f'</div>'
    )

    if not vis_rows:
        _render_html('<div class="oled-empty-card">Keine passenden Pokémon für die gewählten Filter gefunden.</div>')
        return

    extra_th = "<th>Raid-Exklusiv</th>" if is_boss else ""
    body_parts: list[str] = []
    for r, it, is_caught in vis_rows:
        dex = int(r["dex_num"])
        nm = _display_name(it, lang) if it else f"#{dex:04d}"
        sp = it["sprite_shiny"] if it else ""
        t_icons = "".join(
            type_icon_badge(td, td if lang == "de" else TYPE_DE_TO_EN.get(td, td), size=17)
            for td in ((it.get("types_de") or []) if it else [])
        )
        tags: list[str] = []
        fl = r.get("form_label") or ""
        if fl:
            cls = "pill pill-amber" if r.get("is_gmax") else "pill pill-neutral"
            tags.append(f'<span class="{cls}">{_esc(fl)}</span>')
        excl = r.get("exclusivity", "both")
        if excl == "sword":
            tags.append('<span class="pill pill-blue" title="Ohne Multiplayer nur in Schwert">Nur Schwert</span>')
        elif excl == "shield":
            tags.append('<span class="pill pill-red" title="Ohne Multiplayer nur in Schild">Nur Schild</span>')
        if is_caught:
            tags.append(f'<span class="pill pill-green">{shiny_icon_svg(10, "#ffffff", "")} Shiny</span>')

        tags_html = f'<div class="dyna-poke-tags">{"".join(tags)}</div>' if tags else ""
        sp_html = f'<img class="dyna-poke-sprite" src="{_esc(sp)}" loading="lazy" alt="{_esc(nm)}" />' if sp else ""
        moves_html = "".join(f'<span class="dyna-move-chip">{_esc(m)}</span>' for m in (r.get("moves") or []))
        if is_boss:
            ex = r.get("extra_move") or ""
            extra_td = (
                f'<td><span class="dyna-extra-chip">{_esc(ex)}</span></td>'
                if ex
                else '<td><span class="dyna-extra-empty">—</span></td>'
            )
        else:
            extra_td = ""
        ab = r.get("ability") or "—"
        body_parts.append(
            f'<tr>'
            f'<td><div class="dyna-poke-cell">{sp_html}<div class="dyna-poke-meta">'
            f'<div class="dyna-poke-top"><span class="dyna-dex-num">#{dex:04d}</span>'
            f'<span class="dyna-poke-name">{_esc(nm)}</span>{t_icons}</div>'
            f'{tags_html}'
            f'</div></div></td>'
            f'<td><span class="dyna-lvl-chip">Lv. {int(r.get("level", 65))}</span></td>'
            f'<td><div class="dyna-move-grid">{moves_html}</div></td>'
            f'{extra_td}'
            f'<td><span class="dyna-ab-chip">{_esc(ab)}</span></td>'
            f'</tr>'
        )

    _render_html(
        f'<div class="dyna-table-wrap">'
        f'<table class="dyna-table">'
        f'<thead><tr><th>Mögliches Pokémon</th><th>Level</th><th>Attacken</th>{extra_th}<th>Fähigkeit</th></tr></thead>'
        f'<tbody>{"".join(body_parts)}</tbody>'
        f'</table></div>'
    )


def _render_location_dex_tab(
    catalog: list[dict[str, Any]],
    progress: dict[str, Any],
    lang: str,
) -> None:
    entries = progress.get("entries", {})
    game_ids = [g["id"] for g in HOME_MAP_GAMES]

    # Top bar: Game selector + Map/DLC selector
    g_col, m_col = st.columns([1.45, 2.55], vertical_alignment="center")
    with g_col:
        sel_game_id = st.selectbox(
            "HOME-Spiel" if lang == "de" else "HOME Game",
            options=game_ids,
            format_func=lambda gid: HOME_MAP_GAME_BY_ID[gid]["label"],
            label_visibility="collapsed",
            key="locdex_game_sel",
        )
    game_cfg = HOME_MAP_GAME_BY_ID[sel_game_id]
    maps_list = game_cfg["maps"]
    map_by_id = {m["id"]: m for m in maps_list}

    with m_col:
        if len(maps_list) > 1:
            sel_map_id = st.segmented_control(
                "Karte / DLC" if lang == "de" else "Map / DLC",
                options=[m["id"] for m in maps_list],
                default=maps_list[0]["id"],
                format_func=lambda mid: map_by_id[mid]["label"],
                label_visibility="collapsed",
                key=f"locdex_map_{sel_game_id}",
            ) or maps_list[0]["id"]
        else:
            sel_map_id = maps_list[0]["id"]
            _render_html(
                f'<div style="display:flex;align-items:center;gap:0.5rem;padding:0.35rem 0.2rem;">'
                f'<span class="pill pill-neutral">{_esc(maps_list[0]["label"])}</span>'
                f'<span style="font-size:11.5px;color:#8a8f98;">HOME-kompatible Region · Klicke einen Pin auf der Karte</span>'
                f'</div>'
            )

    map_cfg = map_by_id[sel_map_id]
    pins = map_cfg.get("pins", [])
    sel_loc_key = f"_locdex_sel_{sel_map_id}"
    if sel_loc_key not in st.session_state or not st.session_state[sel_loc_key]:
        st.session_state[sel_loc_key] = pins[0]["id"] if pins else ""

    cur_loc_id = st.session_state[sel_loc_key]
    loc_name, enc_rows, all_locs = get_encounters_for_map_location(map_cfg, cur_loc_id, catalog)

    if map_cfg.get("is_hyperspace"):
        # Hyperspaces have no fixed geography — render Rotom Dimensional Rift Scanner instead of a fake map
        _render_html(
            '<div class="planner-hero" style="border-left:3px solid #a855f7;margin-bottom:0.6rem;">'
            '<div>'
            '<div style="display:flex;align-items:center;gap:0.5rem;flex-wrap:wrap;">'
            '<span style="font-size:15.5px;font-weight:700;color:#f8fafc;">Rotom Hyperspace Dimensions-Scanner</span>'
            '<span class="pill pill-violet">Instabile Taschen-Dimensionen</span>'
            '</div>'
            '<div style="font-size:12px;color:#94a3b8;margin-top:4px;line-height:1.4;">'
            'Hyperspace-Gebiete in Pokémon-Legenden: Z-A besitzen keine feste In-Game-Karte, da sich Risse dynamisch verschieben. '
            'Wähle unten den gewünschten Dimensions-Riss-Sektor, um alle dort auftauchenden Pokémon zu scannen.'
            '</div>'
            '</div>'
            '</div>'
        )
        hs_cols = st.columns(len(pins), gap="small")
        for idx, p in enumerate(pins):
            is_act = p["id"] == cur_loc_id
            p_acc = p.get("accent", "#a855f7")
            border_css = f"1px solid {p_acc}" if is_act else "1px solid #1b1f2b"
            top_css = f"border-top:2px solid {p_acc};" if is_act else ""
            glow_css = f"inset 0 1px 0 rgba(255,255,255,0.06), 0 0 18px {p_acc}2e" if is_act else "inset 0 1px 0 rgba(255,255,255,0.04)"
            with hs_cols[idx]:
                _render_html(
                    f'<div style="background:radial-gradient(circle at 20% 0%, {p_acc}1c 0%, transparent 62%), linear-gradient(180deg, #0e1118 0%, #080a0f 100%);'
                    f'border:{border_css};{top_css}box-shadow:{glow_css};border-radius:13px;padding:0.85rem 0.9rem;margin-bottom:0.35rem;min-height:92px;">'
                    f'<div style="font-size:13.5px;font-weight:700;color:#f8fafc;">{_esc(p["label"])}</div>'
                    f'<div style="font-size:11.5px;color:#94a3b8;margin-top:4px;line-height:1.35;">{_esc(p.get("desc", p.get("cond", "")))}</div>'
                    f'</div>'
                )
                if st.button(
                    "Aktiv" if is_act else "Riss scannen",
                    key=f"hs_pick_{p['id']}",
                    type="primary" if is_act else "secondary",
                    width="stretch",
                ):
                    st.session_state[sel_loc_key] = p["id"]
                    st.rerun()
    else:
        # Build clean location list (all routes/areas on this map) beside the unobstructed official in-game map
        loc_items: list[tuple[str, str, str]] = []
        if map_cfg.get("source") == "pokeapi":
            from dex.location_dex import _load_loc_encounters
            b_map = _load_loc_encounters().get(map_cfg.get("bucket", ""), {})
            for slug, lbl in all_locs:
                cnt = len(b_map.get(slug, {}).get("rows", []))
                loc_items.append((slug, lbl, f"{cnt} Spawns" if cnt else ""))
        else:
            for p in pins:
                loc_items.append((p["id"], p["label"], p.get("method", "")))

        map_ev = render_interactive_region_map(
            map_id=sel_map_id,
            map_title=f"{game_cfg['label']} · {map_cfg['label']}",
            accent=game_cfg.get("accent", "#38bdf8"),
            locations=loc_items,
            selected_id=cur_loc_id,
        )
        if isinstance(map_ev, dict) and map_ev.get("id") and map_ev.get("t") != st.session_state.get("_locdex_last_t"):
            st.session_state["_locdex_last_t"] = map_ev["t"]
            st.session_state[sel_loc_key] = str(map_ev["id"])
            st.rerun()

    # Compact filter bar below split-view: search Pokémon/condition + missing-only toggle
    c_q, c_miss = st.columns([2.6, 1.0], vertical_alignment="center")
    with c_q:
        loc_q = st.text_input(
            "Fundorte filtern",
            placeholder="Pokémon, Methode oder Bedingung filtern (z. B. nachts, Regen)…",
            label_visibility="collapsed",
            key="locdex_filter_q",
            live="220ms",
        )
    with c_miss:
        only_missing = st.toggle(
            "Nur fehlende Shinys" if lang == "de" else "Missing Shinies",
            value=False,
            key="locdex_only_missing",
        )

    # Filter encounters
    q_clean = (loc_q or "").strip().lower()
    vis_rows: list[dict[str, Any]] = []
    caught_here = 0
    for r in enc_rows:
        it = r["item"]
        is_caught = bool(entries.get(it["id"], {}).get("caught"))
        if is_caught:
            caught_here += 1
        if only_missing and is_caught:
            continue
        if q_clean:
            nm_all = f"{it['name_de'].lower()} {it['name_en'].lower()} #{it['dex_num']:04d}"
            meta_all = f"{r['method_de'].lower()} {' '.join(r['conditions']).lower()} {r['level_txt'].lower()}"
            if q_clean not in nm_all and q_clean not in meta_all:
                continue
        vis_rows.append(r)

    accent = game_cfg.get("accent", "#38bdf8")
    source_note = (
        "Exakte Spiel-Encounter-Quoten & Bedingungen"
        if map_cfg.get("source") == "pokeapi"
        else "Offizieller Regional-Dex · Biom- & Bedingungs-Zuordnung"
    )
    _render_html(
        f'<div class="planner-hero" style="border-left:3px solid {_esc(accent)};margin-top:0.85rem;margin-bottom:0.5rem;">'
        f'<div style="max-width:74%;">'
        f'<div style="display:flex;align-items:center;gap:0.5rem;flex-wrap:wrap;">'
        f'<span style="font-size:16px;font-weight:700;color:#f2f3f5;">{_esc(loc_name)}</span>'
        f'<span class="pill pill-neutral">{_esc(map_cfg["label"])}</span>'
        f'<span class="pill pill-green">{caught_here} / {len(enc_rows)} Shinys</span>'
        f'</div>'
        f'<div style="font-size:11.5px;color:#8a8f98;margin-top:4px;">{_esc(source_note)}</div>'
        f'</div>'
        f'<div style="text-align:right;">'
        f'<div style="font-family:var(--font-mono);font-size:23px;font-weight:700;color:#f2f3f5;line-height:1;">{len(vis_rows)}</div>'
        f'<div style="font-size:11px;color:#8a8f98;margin-top:3px;">Pokémon</div>'
        f'</div>'
        f'</div>'
    )

    if not vis_rows:
        _render_html('<div class="oled-empty-card">Keine passenden Pokémon für diesen Filter an diesem Ort gefunden.</div>')
        return

    grid_cols = st.columns(2, gap="medium")
    for idx, r in enumerate(vis_rows):
        it = r["item"]
        nm = _display_name(it, lang)
        is_caught = bool(entries.get(it["id"], {}).get("caught"))
        ch = max(0, min(100, int(r.get("chance_pct", 0))))
        ch_lbl = f"{ch} %" if ch > 0 else "—"
        ch_color = "#22c55e" if ch >= 30 else ("#f59e0b" if ch >= 10 else "#ef4444")

        type_icons = "".join(
            type_icon_badge(t_de, t_de if lang == "de" else TYPE_DE_TO_EN.get(t_de, t_de), size=19)
            for t_de in it.get("types_de", [])
        )
        caught_badge = f'<span class="pill pill-amber">{shiny_icon_svg(12, "#ffffff", "")} Shiny</span>' if is_caught else ""
        cond_pills = "".join(
            f'<span class="pill pill-blue">{_esc(c)}</span>' for c in r.get("conditions", [])
        )
        if not cond_pills:
            cond_pills = '<span class="pill pill-neutral">Jederzeit</span>'

        with grid_cols[idx % 2]:
            c_card, c_btn = st.columns([4.15, 0.65], vertical_alignment="center")
            with c_card:
                _render_html(
                    f'<div class="planner-target-card" style="padding:0.55rem 0.72rem;gap:0.65rem;">'
                    f'<div class="oled-sprite-stage" style="width:50px;height:50px;">'
                    f'<img src="{_esc(it["sprite_shiny"])}" width="46" height="46" style="object-fit:contain;" />'
                    f'</div>'
                    f'<div style="min-width:0;flex:1;">'
                    f'<div style="display:flex;align-items:center;justify-content:space-between;gap:0.4rem;">'
                    f'<div style="display:flex;align-items:center;gap:0.35rem;min-width:0;">'
                    f'<span style="font-family:var(--font-mono);font-size:10.5px;color:#64748b;">#{it["dex_num"]:04d}</span>'
                    f'<span style="font-size:13.5px;font-weight:700;color:#f8fafc;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{_esc(nm)}</span>'
                    f'{type_icons}{caught_badge}'
                    f'</div>'
                    f'<div style="display:flex;align-items:center;gap:0.35rem;flex-shrink:0;">'
                    f'<span style="font-family:var(--font-mono);font-size:12px;font-weight:700;color:{ch_color};">{ch_lbl}</span>'
                    f'</div>'
                    f'</div>'
                    f'<div style="display:flex;flex-wrap:wrap;gap:0.26rem;margin-top:5px;">'
                    f'<span class="pill pill-neutral">{_esc(r["method_de"])}</span>'
                    f'<span class="pill pill-neutral">{_esc(r["level_txt"])}</span>'
                    f'{cond_pills}'
                    f'</div>'
                    f'<div class="stats-bar-track" style="height:4px;margin-top:6px;">'
                    f'<div class="stats-bar-fill" style="width:{max(4, ch)}%;background:{ch_color};"></div>'
                    f'</div>'
                    f'</div>'
                    f'</div>'
                )
            with c_btn:
                if st.button(
                    ":material/visibility:",
                    key=f"loc_open_{sel_map_id}_{cur_loc_id}_{idx}_{it['id']}",
                    width="stretch",
                    help="Pokédex-Eintrag öffnen" if lang == "de" else "Open Pokédex entry",
                ):
                    st.session_state["_dlg_just_opened"] = True
                    _open_edit_dialog(it, lang)


def _render_edition_planner_tab(
    catalog: list[dict[str, Any]],
    progress: dict[str, Any],
    lang: str,
    *,
    show_rotom_notes: bool = True,
) -> None:
    entries = progress.get("entries", {})
    wishlist_ids = set(load_wishlist())
    active_hunts = load_hunts().get("active", [])
    active_eids = {h["entry_id"] for h in active_hunts}
    enc_cache = load_encounters_cache()

    ed_ids = [e["id"] for e in EDITION_PROFILES]
    ed_labels = {e["id"]: e["label"] for e in EDITION_PROFILES}

    p_c1, p_c2, p_c3 = st.columns([1.8, 2.0, 0.9], vertical_alignment="center")
    with p_c1:
        sel_ed = st.selectbox(
            "Edition" if lang == "de" else "Edition",
            options=ed_ids,
            format_func=lambda k: ed_labels.get(k, k),
            label_visibility="collapsed",
            key="planner_edition_sel",
        )
    with p_c2:
        p_mode = st.segmented_control(
            "Modus",
            options=["all", "wishlist", "legendary", "locked"],
            default="all",
            format_func=lambda k: {
                "all": "Alle offenen" if lang == "de" else "All open",
                "wishlist": "★ Wunschliste" if lang == "de" else "★ Wishlist",
                "legendary": "Legendäre" if lang == "de" else "Legendary",
                "locked": "Shiny-Locked",
            }.get(k, k),
            label_visibility="collapsed",
            key="planner_mode_sel",
        ) or "all"
    with p_c3:
        hide_locked = st.toggle(
            "Locks aus" if lang == "de" else "Hide locks",
            value=True,
            key="planner_hide_locked",
            disabled=(p_mode == "locked"),
        )

    prof = EDITION_BY_ID.get(sel_ed, EDITION_PROFILES[0])

    # Trigger contextual Rotom speech when switching Edition or Shiny-Lock view
    cur_planner_sig = (sel_ed, p_mode)
    prev_planner_sig = st.session_state.get("_prev_planner_sig")
    st.session_state["_prev_planner_sig"] = cur_planner_sig

    if p_mode == "locked":
        if show_rotom_notes and prev_planner_sig is not None and prev_planner_sig != cur_planner_sig:
            l_msg = edition_planner_message(
                prof["label"], 0, is_lock_view=True, lang=lang, last_msg=st.session_state.get("_rotom_last_msg", "")
            )
            if l_msg:
                _render_rotom_speech_bubble(l_msg)

        _render_html(
            '<div class="planner-hero" style="border-left:3px solid #ef4444;">'
            '<div>'
            '<div style="font-size:15px;font-weight:700;color:#f2f3f5;">Shiny-Lock-Scanner</div>'
            '<div style="font-size:12.5px;color:#8a8f98;margin-top:3px;">'
            'Diese Pokémon sind in den regulären Hauptspielen Shiny-Locked — hier lohnen sich keine Soft-Resets!'
            '</div>'
            '</div>'
            f'<div style="font-family:var(--font-mono);font-size:13px;font-weight:700;color:#fca5a5;">{len(SHINY_LOCKED_INFO)} gesperrte Einträge</div>'
            '</div>'
        )
        base_by_dex = {int(c["dex_num"]): c for c in catalog if c.get("form_category") == "Basis"}
        l_cols = st.columns(2, gap="small")
        for idx, (dnum, info) in enumerate(sorted(SHINY_LOCKED_INFO.items())):
            it = base_by_dex.get(dnum)
            if not it:
                continue
            nm = _display_name(it, lang)
            is_caught = bool(entries.get(it["id"], {}).get("caught"))
            caught_pill = f'<span class="pill pill-amber">{shiny_icon_svg(11, "#ffffff", "")} GEFANGEN</span>' if is_caught else ""
            with l_cols[idx % 2]:
                _render_html(
                    f'<div class="planner-lock-card">'
                    f'<div class="oled-sprite-stage" style="width:54px;height:54px;">'
                    f'<img src="{_esc(it["sprite_shiny"])}" width="50" height="50" style="object-fit:contain;" />'
                    f'</div>'
                    f'<div style="min-width:0;flex:1;">'
                    f'<div style="display:flex;align-items:center;gap:0.45rem;flex-wrap:wrap;">'
                    f'<span style="font-family:var(--font-mono);font-size:11px;color:#64748b;">#{dnum:04d}</span>'
                    f'<span style="font-size:13.5px;font-weight:700;color:#f8fafc;">{_esc(nm)}</span>'
                    f'<span class="pill pill-red">{_esc(info["status"])}</span>'
                    f'{caught_pill}'
                    f'</div>'
                    f'<div style="font-size:11.5px;color:#94a3b8;margin-top:3px;line-height:1.35;">{_esc(info["note_de"])}</div>'
                    f'</div>'
                    f'</div>'
                )
        return

    targets = get_edition_targets(
        catalog,
        entries,
        sel_ed,
        wishlist_ids=wishlist_ids,
        active_hunt_eids=active_eids,
        encounters_cache=enc_cache,
        filter_mode=p_mode,
        hide_locked=hide_locked,
    )

    if show_rotom_notes and prev_planner_sig is not None and prev_planner_sig != cur_planner_sig:
        e_msg = edition_planner_message(
            prof["label"], len(targets), is_lock_view=False, lang=lang, last_msg=st.session_state.get("_rotom_last_msg", "")
        )
        if e_msg:
            _render_rotom_speech_bubble(e_msg)

    _render_html(
        f'<div class="planner-hero" style="border-left:3px solid {_esc(prof["accent"])};">'
        f'<div style="max-width:74%;">'
        f'<div style="display:flex;align-items:center;gap:0.55rem;flex-wrap:wrap;">'
        f'<span style="font-size:16px;font-weight:700;color:#f2f3f5;">{_esc(prof["label"])}</span>'
        f'<span class="pill pill-neutral">{_esc(prof["platform"])}</span>'
        f'<span class="pill pill-amber">{_esc(prof["best_odds"])}</span>'
        f'</div>'
        f'<div style="font-size:12px;color:#cbd5e1;margin-top:5px;">'
        f'<strong>Top-Methode:</strong> {_esc(prof["best_method"])}'
        f'</div>'
        f'<div style="font-size:11.5px;color:#8a8f98;margin-top:3px;line-height:1.4;">{_esc(prof["tip_de"])}</div>'
        f'</div>'
        f'<div style="text-align:right;">'
        f'<div style="font-family:var(--font-mono);font-size:24px;font-weight:700;color:#f2f3f5;line-height:1;">{len(targets)}</div>'
        f'<div style="font-size:11px;color:#8a8f98;margin-top:3px;">offene Ziele</div>'
        f'</div>'
        f'</div>'
    )

    st.markdown("<div style='height:0.3rem;'></div>", unsafe_allow_html=True)
    # Status overview strip (compact KPIs)
    wl_here = sum(1 for t in targets if t["in_wishlist"])
    hunt_here = sum(1 for t in targets if t["in_active_hunt"])
    locked_here = len(SHINY_LOCKED_INFO)
    pl_k1, pl_k2, pl_k3, pl_k4 = st.columns(4, gap="small")
    pl_k1.metric("Offene Ziele", f"{len(targets)}")
    pl_k2.metric("Auf Wunschliste", f"{wl_here}")
    pl_k3.metric("Aktive Hunts", f"{hunt_here}")
    pl_k4.metric("Shiny-Locked", f"{locked_here}")
    if sel_ed == "scarlet_violet":
        ps_l, ps_r = st.columns([3.3, 1.35], gap="small", vertical_alignment="center")
        with ps_l:
            p_search = st.text_input(
                "Ziele filtern",
                placeholder="Nach Pokémon-Name oder Dex-Nr. filtern…",
                label_visibility="collapsed",
                key="planner_search_q",
                live="220ms",
            )
        with ps_r:
            def _jump_to_sandwiches() -> None:
                st.session_state["main_nav_tab"] = "lexikon"
                st.session_state["lexikon_sub_tab"] = "sandwiches"
            st.button(
                ":material/lunch_dining: Shiny-Sandwiches",
                key="pl_open_sandwiches",
                width="stretch",
                on_click=_jump_to_sandwiches,
                help="Öffnet die Shiny-Sandwich-Rezepte für Karmesin & Purpur im Lexikon",
            )
    elif sel_ed == "sword_shield":
        ps_l, ps_r = st.columns([3.3, 1.35], gap="small", vertical_alignment="center")
        with ps_l:
            p_search = st.text_input(
                "Ziele filtern",
                placeholder="Nach Pokémon-Name oder Dex-Nr. filtern…",
                label_visibility="collapsed",
                key="planner_search_q",
                live="220ms",
            )
        with ps_r:
            def _jump_to_dyna() -> None:
                st.session_state["main_nav_tab"] = "lexikon"
                st.session_state["lexikon_sub_tab"] = "dyna"
            st.button(
                ":material/cyclone: Dyna-Riesennest",
                key="pl_open_dyna",
                width="stretch",
                on_click=_jump_to_dyna,
                help="Öffnet die Dyna-Riesennest-Tabellen (Schwert & Schild) im Lexikon",
            )
    else:
        p_search = st.text_input(
            "Ziele filtern",
            placeholder="Nach Pokémon-Name oder Dex-Nr. filtern…",
            label_visibility="collapsed",
            key="planner_search_q",
            live="220ms",
        )
    st.markdown("<div style='height:0.25rem;'></div>", unsafe_allow_html=True)
    pq = (p_search or "").strip().lower()
    if pq:
        targets = [
            t for t in targets
            if pq in _display_name(t["item"], lang).lower() or pq in f"{t['item']['dex_num']:04d}"
        ]

    if not targets:
        _render_html('<div class="oled-empty-card">Alle passenden Shinys in dieser Auswahl sind bereits gefangen oder auf dem Hunt-Radar!</div>')
        return

    grid_cols = st.columns(2, gap="small")

    for idx, row in enumerate(targets):
        it = row["item"]
        nm = _display_name(it, lang)
        reg = _display_region(it, lang)
        badges: list[str] = []
        if row["in_wishlist"]:
            badges.append('<span class="pill pill-amber">★ Wunschliste</span>')
        if row["in_active_hunt"]:
            badges.append('<span class="pill pill-green">Aktiv im Hunt</span>')
        if row["lock_info"]:
            badges.append(f'<span class="pill pill-red">{_esc(row["lock_info"]["status"])}</span>')
        if row["exact_loc"]:
            badges.append(f'<span class="pill pill-blue">{_esc(row["exact_loc"])}</span>')
        else:
            badges.append(f'<span class="pill pill-neutral">{_esc(reg)}</span>')

        pl_types_de = it.get("types_de") or []
        pl_types_lbl = _display_types(it, lang)
        pl_type_icons = "".join(
            type_icon_badge(td, tl, size=17) for td, tl in zip(pl_types_de, pl_types_lbl)
        )
        with grid_cols[idx % 2]:
            c_info, c_act = st.columns([3.65, 1.15], gap="small", vertical_alignment="center")
            with c_info:
                pl_view_key = f"pl_view_{sel_ed}_{it['id']}"
                _render_html(
                    f'<div class="planner-target-card is-clickable" data-pl-view-key="{_esc(pl_view_key)}" title="{_esc(f"Pokédex-Eintrag für {nm} öffnen")}">'
                    f'<div class="oled-sprite-stage" style="width:52px;height:52px;">'
                    f'<img src="{_esc(it["sprite_shiny"])}" width="48" height="48" loading="lazy" style="object-fit:contain;" />'
                    f'</div>'
                    f'<div style="min-width:0;flex:1;">'
                    f'<div style="display:flex;align-items:center;gap:0.4rem;">'
                    f'<span style="font-family:var(--font-mono);font-size:11px;color:#64748b;">#{it["dex_num"]:04d}</span>'
                    f'<span style="font-size:13.5px;font-weight:700;color:#f8fafc;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{_esc(nm)}</span>'
                    f'<span style="display:inline-flex;align-items:center;gap:3px;margin-left:auto;flex-shrink:0;">{pl_type_icons}</span>'
                    f'</div>'
                    f'<div style="display:flex;flex-wrap:wrap;gap:0.25rem;margin-top:4px;">{"".join(badges)}</div>'
                    f'</div>'
                    f'</div>'
                )
                if st.button(f"{nm}", key=pl_view_key):
                    st.session_state["_dlg_just_opened"] = True
                    _open_edit_dialog(it, lang)
            with c_act:
                hunt_lbl = (
                    ":material/check: Aktiv"
                    if row["in_active_hunt"]
                    else (":material/lock: Locked" if row["lock_info"] else ":material/radar: Hunt")
                )
                if st.button(
                    hunt_lbl,
                    key=f"pl_hunt_{sel_ed}_{it['id']}",
                    type="secondary" if (row["in_active_hunt"] or row["lock_info"]) else "primary",
                    disabled=row["in_active_hunt"] or bool(row["lock_info"]),
                    width="stretch",
                    help="Als Shiny-Hunt starten",
                ):
                    def_m = prof.get("default_hunt_method", "Masuda-Methode")
                    create_hunt(
                        entry_id=it["id"],
                        game=prof["label"],
                        method=def_m,
                        shiny_charm=True,
                        odds_denom=get_default_odds(def_m, shiny_charm=True),
                    )
                    st.toast(f"Hunt für {nm} ({prof['short']}) gestartet!")
                    st.rerun()


def _render_rotom_studio_tab(
    catalog: list[dict[str, Any]],
    progress: dict[str, Any],
    lang: str,
    active_skin_id: str,
    pinned_look: str,
    idle_freq: str,
    *,
    show_rotom_notes: bool = True,
) -> None:
    # Studio Sub-Navigation (4 clean sections instead of 6 stacked walls)
    studio_tab = st.segmented_control(
        "Studio-Bereich",
        options=["skins", "looks", "anims", "system"],
        default="skins",
        format_func=lambda k: {
            "skins": "Designs",
            "looks": "Augen-Looks",
            "anims": "Animationen",
            "system": "System",
        }.get(k, k),
        label_visibility="collapsed",
        key="studio_sub_tab",
    ) or "skins"
    st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)

    # 1. Rotom Skins Gallery
    if studio_tab == "skins":
        _render_html(
            '<div class="qe-section-label">'
            '<span>Rotom-Gehäuse & Spezial-Skins</span>'
            f'<span class="qe-section-meta">{len(ROTOM_SKINS)} Designs · Live-Vorschau</span>'
            '</div>'
        )
        skin_cols = st.columns(3, gap="small")
        for idx, (sid, sdata) in enumerate(ROTOM_SKINS.items()):
            is_act = sid == active_skin_id
            tag_html = '<span class="studio-skin-tag">AKTIV</span>' if is_act else ""
            with skin_cols[idx % 3]:
                _render_html(
                    f'<div class="studio-skin-card {"is-active" if is_act else ""}">'
                    f'<div class="studio-skin-swatch" style="background:{sdata["bar_bg"]};">'
                    f'<span class="studio-mini-leds">'
                    f'<span class="studio-mini-lens"></span>'
                    f'<span class="studio-mini-dot r"></span>'
                    f'<span class="studio-mini-dot y"></span>'
                    f'<span class="studio-mini-dot g"></span>'
                    f'</span>'
                    f'{tag_html}'
                    f'</div>'
                    f'<div class="studio-skin-body">'
                    f'<div class="studio-skin-title">{_esc(sdata["label"])}</div>'
                    f'<span class="studio-skin-hex">{_esc(sdata["frame"])}</span>'
                    f'</div>'
                    f'</div>'
                )
                if st.button(
                    "Aktiv" if is_act else "Anlegen",
                    key=f"studio_skin_{sid}",
                    type="primary" if is_act else "secondary",
                    disabled=is_act,
                    width="stretch",
                ):
                    st.session_state["_persisted_skin"] = sid
                    save_skin_id(sid)
                    st.rerun()
        return

    # 2. Pin Favorite Rotom Look (Special Looks + All 18 Type Looks)
    if studio_tab == "looks":
        if pinned_look != "auto":
            _pin_lbl = ROTOM_LOOKS.get(pinned_look, {}).get("label", pinned_look)
            pb_l, pb_r = st.columns([3.2, 1.2], vertical_alignment="center")
            with pb_l:
                _render_html(
                    f'<div class="planner-hero" style="border-left:3px solid #f59e0b;margin:0.15rem 0 0.5rem;padding:0.72rem 1rem;">'
                    f'<div>'
                    f'<div style="font-size:13.5px;font-weight:700;color:#f8fafc;">Fixierter Look aktiv: {_esc(_pin_lbl)}</div>'
                    f'<div style="font-size:11.5px;color:#94a3b8;margin-top:2px;">Der automatische Tab-Wechsel ist pausiert, solange ein Look angepinnt ist.</div>'
                    f'</div>'
                    f'</div>'
                )
            with pb_r:
                if st.button("Auf Automatisch zurücksetzen", key="studio_reset_auto_look", type="primary", width="stretch"):
                    st.session_state["_persisted_pinned_look"] = "auto"
                    save_pinned_look("auto")
                    st.session_state["_pending_studio_evt"] = ("look", ROTOM_LOOKS["auto"]["label"])
                    st.rerun()
        _render_html(
            '<div class="qe-section-label">'
            '<span>Rotom-Look pinnen</span>'
            '<span class="qe-section-meta">Dynamisch oder dauerhafter Lieblings-Look</span>'
            '</div>'
        )
        special_looks = [(lid, info) for lid, info in ROTOM_LOOKS.items() if info.get("group") == "special"]
        tab_looks = [(lid, info) for lid, info in ROTOM_LOOKS.items() if info.get("group") == "tab"]
        type_looks = [(lid, info) for lid, info in ROTOM_LOOKS.items() if info.get("group") == "type"]

        look_cols = st.columns(5, gap="small")
        for idx, (lid, linfo) in enumerate(special_looks):
            is_act = lid == pinned_look
            preview_mood = "normal" if lid == "auto" else lid
            with look_cols[idx % 5]:
                _render_html(
                    f'<div class="studio-look-card {"is-active" if is_act else ""}">'
                    f'<div class="studio-look-preview">{_rotom_eyes_svg(preview_mood)}</div>'
                    f'<div class="studio-look-name">{_esc(linfo["label"])}</div>'
                    f'<div class="studio-look-desc">{_esc(linfo["desc"])}</div>'
                    f'</div>'
                )
                if st.button(
                    "Aktiv" if is_act else ("Aktivieren" if lid == "auto" else "Anpinnen"),
                    key=f"studio_look_{lid}",
                    type="primary" if is_act else "secondary",
                    disabled=is_act,
                    width="stretch",
                ):
                    st.session_state["_persisted_pinned_look"] = lid
                    save_pinned_look(lid)
                    st.session_state["_pending_studio_evt"] = ("look", linfo["label"])
                    st.rerun()

        st.markdown("<div style='height:0.55rem;'></div>", unsafe_allow_html=True)
        _render_html(
            '<div class="qe-section-label">'
            '<span>Tab-, Ball- & Gimmick-Looks</span>'
            '<span class="qe-section-meta">Gruppiert nach Tab &amp; Untertab · Zufällige Auswahl beim Öffnen</span>'
            '</div>'
        )
        tab_group_meta = {
            "hunts": ("Hunts", "#38bdf8"),
            "lexikon:locations": ("Lexikon · Fundorte", "#22c55e"),
            "lexikon:moves": ("Lexikon · Attacken", "#f97316"),
            "lexikon:abilities": ("Lexikon · Fähigkeiten", "#a855f7"),
            "lexikon:items": ("Lexikon · Items", "#ef4444"),
            "planner": ("Planer", "#facc15"),
            "stats": ("Statistik", "#10b981"),
            "studio": ("Studio", "#ec4899"),
        }
        for ctx_key, pool in TAB_LOOK_POOLS.items():
            g_lbl, g_col = tab_group_meta.get(ctx_key, (ctx_key, "#94a3b8"))
            _render_html(
                f'<div class="studio-tab-group-hdr">'
                f'<span class="studio-tab-dot" style="background:{g_col};"></span>'
                f'<span class="studio-tab-group-title">{_esc(g_lbl)}</span>'
                f'<span class="studio-tab-group-meta">{len(pool)} Looks · zufällig beim Öffnen</span>'
                f'</div>'
            )
            g_cols = st.columns(4, gap="small")
            for idx, lid in enumerate(pool):
                linfo = ROTOM_LOOKS.get(lid)
                if not linfo:
                    continue
                is_act = lid == pinned_look
                with g_cols[idx % 4]:
                    _render_html(
                        f'<div class="studio-look-card {"is-active" if is_act else ""}">'
                        f'<div class="studio-look-tab-pill"><span class="studio-tab-dot" style="width:5px;height:5px;background:{g_col};"></span>{_esc(g_lbl)}</div>'
                        f'<div class="studio-look-preview">{_rotom_eyes_svg(lid)}</div>'
                        f'<div class="studio-look-name">{_esc(linfo["label"])}</div>'
                        f'<div class="studio-look-desc">{_esc(linfo["desc"])}</div>'
                        f'</div>'
                    )
                    if st.button(
                        "Aktiv" if is_act else "Anpinnen",
                        key=f"studio_look_{lid}",
                        type="primary" if is_act else "secondary",
                        disabled=is_act,
                        width="stretch",
                    ):
                        st.session_state["_persisted_pinned_look"] = lid
                        save_pinned_look(lid)
                        st.session_state["_pending_studio_evt"] = ("look", linfo["label"])
                        st.rerun()

        st.markdown("<div style='height:0.55rem;'></div>", unsafe_allow_html=True)
        _render_html(
            '<div class="qe-section-label">'
            '<span>Typ-Looks (Alle 18 Pokémon-Typen)</span>'
            '<span class="qe-section-meta">Auch automatisch aktiv beim Typ-Filter im Living Dex</span>'
            '</div>'
        )
        tlook_cols = st.columns(6, gap="small")
        for idx, (lid, linfo) in enumerate(type_looks):
            is_act = lid == pinned_look
            t_de = linfo["label"].removeprefix("Typ ").strip()
            t_ico = type_icon_badge(t_de, t_de, size=16)
            with tlook_cols[idx % 6]:
                _render_html(
                    f'<div class="studio-look-card {"is-active" if is_act else ""}">'
                    f'<div class="studio-look-preview">{_rotom_eyes_svg(lid)}</div>'
                    f'<div class="studio-look-name">{t_ico}<span>{_esc(linfo["label"])}</span></div>'
                    f'<div class="studio-look-desc">{_esc(linfo["desc"])}</div>'
                    f'</div>'
                )
                if st.button(
                    "Aktiv" if is_act else ("Aktivieren" if lid == "auto" else "Anpinnen"),
                    key=f"studio_look_{lid}",
                    type="primary" if is_act else "secondary",
                    disabled=is_act,
                    width="stretch",
                ):
                    st.session_state["_persisted_pinned_look"] = lid
                    save_pinned_look(lid)
                    st.session_state["_pending_studio_evt"] = ("look", linfo["label"])
                    st.rerun()
        return

    # 3. Animations-Bühne (grouped cleanly inside Animationen sub-tab)
    if studio_tab == "anims":
        _render_html(
            '<div class="qe-section-label">'
            '<span>Rotom Animations-Bühne</span>'
            '<span class="qe-section-meta">Alle 21 Animationen live abspielen</span>'
            '</div>'
        )
        stage_items = [
            ("overload", "Überladung", "RGB-Glitch & Blitze (auch bei 3× Augen-Pieks)", "", False),
            ("ghost", "Geist-Phasing", "Spektrales Schweben & Irrlicht-Funken", "", False),
            ("sleep", "Nickerchen", "Geschlossene Augen, Zzz & Aufschrecken", "", True),
            ("comet", "Kometen-Schauer", "Freuden-Hüpfer & goldene Kometen", "", False),
            ("laser", "Laser-Scan", "Cyan Hologramm-Sweep über die Augen", "", False),
        ]
        st_cols = st.columns(5, gap="small")
        for idx, (akind, albl, adesc, amsg, ademo) in enumerate(stage_items):
            with st_cols[idx]:
                _render_html(
                    f'<div class="studio-anim-card">'
                    f'<div>'
                    f'<span class="studio-anim-kicker"><span class="studio-anim-dot stage"></span>STAGE</span>'
                    f'<div class="studio-anim-title">{_esc(albl)}</div>'
                    f'</div>'
                    f'<div class="studio-anim-desc">{_esc(adesc)}</div>'
                    f'</div>'
                )
                if st.button("Abspielen", key=f"studio_anim_{akind}", width="stretch"):
                    seq = int(st.session_state.get("_rotom_sp_anim_seq", 0)) + 1
                    st.session_state["_rotom_sp_anim_seq"] = seq
                    st.session_state["_rotom_sp_anim"] = {
                        "kind": akind,
                        "seq": seq,
                        "msg": amsg,
                        "demoWake": ademo,
                    }
                    st.rerun()

        st.markdown("<div style='height:0.55rem;'></div>", unsafe_allow_html=True)
        _render_html(
            '<div class="qe-section-label">'
            '<span>Ausbruch-Animationen (Rotom verlässt die Leiste)</span>'
            '<span class="qe-section-meta">8 längere Freiflug-Animationen mit Lesepause & mitfliegender Sprechblase</span>'
            '</div>'
        )
        breakout_items = [
            ("fly_loop", "Plasma-Rundflug", "Fliegt in einer großen Acht über das Display", ""),
            ("edge_peek", "Rand-Spanner", "Lugt seitlich vom Bildschirmrand hervor", ""),
            ("cursor_chase", "Cursor-Jagd", "Umkreist deinen Mauszeiger live in Echtzeit", ""),
            ("card_inspect", "Pokémon-Begleiter", "Fliegt zu einem Pokémon & gibt tab-bezogenen Tipp", ""),
            ("edge_race", "Turbo-Rahmen", "Rast blitzschnell sichtbar um alle 4 Bildschirmränder", ""),
            ("spiral_dive", "Spiral-Sturzflug", "Schraubt sich in einer Spirale in die Mitte", ""),
            ("bounce_dvd", "Display-Bouncer", "Prallt spielerisch von den Bildschirmrändern ab", ""),
            ("peek_bottom", "Unten-Gucker", "Taucht überraschend von unten im Display auf", ""),
        ]
        br_cols = st.columns(4, gap="small")
        for idx, (akind, albl, adesc, amsg) in enumerate(breakout_items):
            with br_cols[idx % 4]:
                _render_html(
                    f'<div class="studio-anim-card">'
                    f'<div>'
                    f'<span class="studio-anim-kicker"><span class="studio-anim-dot flight"></span>FREIFLUG</span>'
                    f'<div class="studio-anim-title">{_esc(albl)}</div>'
                    f'</div>'
                    f'<div class="studio-anim-desc">{_esc(adesc)}</div>'
                    f'</div>'
                )
                if st.button("Starten", key=f"studio_breakout_{akind}", width="stretch"):
                    seq = int(st.session_state.get("_rotom_sp_anim_seq", 0)) + 1
                    st.session_state["_rotom_sp_anim_seq"] = seq
                    st.session_state["_rotom_sp_anim"] = {
                        "kind": akind,
                        "seq": seq,
                        "msg": amsg,
                        "demoWake": False,
                    }
                    st.rerun()

        st.markdown("<div style='height:0.55rem;'></div>", unsafe_allow_html=True)
        _render_html(
            '<div class="qe-section-label">'
            '<span>Reaktionen & Spezial-Vorschau</span>'
            '<span class="qe-section-meta">8 Augen-Reaktionen mit Kommentaren & Shiny-Rotom-Flug</span>'
            '</div>'
        )
        extra_items = [
            ("poke_squint", "Augen-Zwick", "Die > < Schreck-Reaktion beim Pieksen", ""),
            ("happy_flash", "Freuden-Blinzeln", "Fröhliche ^ ^ Augen wie beim Skin-Wechsel", ""),
            ("night_wake_demo", "Nacht-Aufwachen", "Müder Nacht-Start mit sanftem Aufwachen", ""),
            ("shiny_fly", "Shiny-Rotom Flug", "Garantierter Flug des seltenen Shiny-Rotoms", ""),
            ("dizzy_spin", "Schwindelig", "Wirbelnde Spiral-Augen mit Drehwurm-Spruch", ""),
            ("curious_tilt", "Neugierig", "Schiefer Blick & Fragezeichen in der Leiste", ""),
            ("shy_blush", "Verlegen", "Schüchterner Seitenblick mit roten Bäckchen", ""),
            ("hype_stars", "Sternen-Hype", "Funkelnde Gold-Sterne & Kometen-Effekt", ""),
        ]
        ex_cols = st.columns(4, gap="small")
        for idx, (akind, albl, adesc, amsg) in enumerate(extra_items):
            with ex_cols[idx % 4]:
                _render_html(
                    f'<div class="studio-anim-card">'
                    f'<div>'
                    f'<span class="studio-anim-kicker"><span class="studio-anim-dot react"></span>REAKTION</span>'
                    f'<div class="studio-anim-title">{_esc(albl)}</div>'
                    f'</div>'
                    f'<div class="studio-anim-desc">{_esc(adesc)}</div>'
                    f'</div>'
                )
                if st.button("Abspielen", key=f"studio_extra_{akind}", width="stretch"):
                    seq = int(st.session_state.get("_rotom_sp_anim_seq", 0)) + 1
                    st.session_state["_rotom_sp_anim_seq"] = seq
                    st.session_state["_rotom_sp_anim"] = {
                        "kind": akind,
                        "seq": seq,
                        "msg": amsg,
                        "demoWake": False,
                    }
                    st.rerun()
        return

    # 4. Persönlichkeit, Sprache & CSV-Backup (System sub-tab)
    cur_skin_lbl = ROTOM_SKINS.get(active_skin_id, ROTOM_SKINS["rotom_red"]).get("label", active_skin_id)
    cur_look_lbl = ROTOM_LOOKS.get(pinned_look, ROTOM_LOOKS.get("auto", {})).get("label", pinned_look)
    cur_freq_lbl = IDLE_FREQ_OPTIONS.get(idle_freq, IDLE_FREQ_OPTIONS["normal"]).get("label", idle_freq)
    cur_lang_lbl = "Deutsch" if lang == "de" else "English"
    _render_html(
        f'<div class="hunt-header-row" style="margin:0.1rem 0 0.75rem;">'
        f'<span class="hunt-stat-pill">Design: {_esc(cur_skin_lbl)}</span>'
        f'<span class="hunt-stat-pill">Look: {_esc(cur_look_lbl)}</span>'
        f'<span class="hunt-stat-pill">Plauderlaune: {_esc(cur_freq_lbl)}</span>'
        f'<span class="hunt-stat-pill">{_esc(cur_lang_lbl)}</span>'
        f'</div>'
    )
    _render_html(
        '<div class="qe-section-label">'
        '<span>Rotom-Persönlichkeit & Plauderlaune</span>'
        '<span class="qe-section-meta">Wie oft Rotom im Leerlauf spricht</span>'
        '</div>'
    )
    f_keys = list(IDLE_FREQ_OPTIONS.keys())
    new_freq = st.segmented_control(
        "Plauderlaune",
        options=f_keys,
        default=idle_freq if idle_freq in f_keys else "normal",
        format_func=lambda k: IDLE_FREQ_OPTIONS[k]["label"],
        label_visibility="collapsed",
        key="studio_idle_freq_sel",
    ) or idle_freq
    if new_freq != idle_freq:
        st.session_state["_persisted_idle_freq"] = new_freq
        save_idle_freq(new_freq)
        st.session_state["_pending_studio_evt"] = ("freq", IDLE_FREQ_OPTIONS[new_freq]["label"])
        st.rerun()

    st.markdown("<div style='height:0.85rem;'></div>", unsafe_allow_html=True)

    _render_html(
        '<div class="qe-section-label">'
        '<span>System, Sprache & CSV-Backup</span>'
        '<span class="qe-section-meta">Rotom-OS Einstellungen</span>'
        '</div>'
    )
    sys_l, sys_r = st.columns([1.05, 1.35], gap="large")
    with sys_l:
        st.caption("Sprache & Rotom-Hinweise" if lang == "de" else "Language & Rotom Hints")
        st.segmented_control(
            "Sprache",
            options=["Deutsch", "English"],
            default=st.session_state["_persisted_lang"],
            label_visibility="collapsed",
            key="lang_toggle",
        )
        st.toggle(
            "Rotom-Hinweise aktivieren" if lang == "de" else "Enable Rotom hints",
            value=st.session_state["_persisted_rotom_notes"],
            key="rotom_notes_toggle",
        )
    with sys_r:
        st.caption("CSV Import & Backup")
        merge_mode = st.radio(
            "Import-Modus" if lang == "de" else "Import Mode",
            options=["Zusammenführen", "Überschreiben"],
            horizontal=True,
            key="csv_merge_mode",
        )
        do_merge = merge_mode == "Zusammenführen"
        uploaded = st.file_uploader("CSV-Datei", type=["csv"], key="csv_uploader", label_visibility="collapsed")
        if uploaded is not None:
            if st.button("CSV importieren", type="primary", width="stretch"):
                text = uploaded.getvalue().decode("utf-8-sig", errors="replace")
                res = import_csv_text(text, catalog, progress, merge=do_merge)
                st.success(f"{res['imported']} Zeilen, {res['caught']} Shinys.")
                st.rerun()
        btn_c1, btn_c2 = st.columns(2, gap="small")
        with btn_c1:
            if DEFAULT_SOURCE_CSV.exists():
                if st.button("Lokale CSV neu einlesen", width="stretch"):
                    text = DEFAULT_SOURCE_CSV.read_text(encoding="utf-8-sig")
                    res = import_csv_text(text, catalog, progress, merge=do_merge)
                    st.success(f"{res['imported']} Zeilen, {res['caught']} Shinys.")
                    st.rerun()
        with btn_c2:
            csv_data = export_progress_csv(catalog, progress)
            st.download_button(
                label="Backup als CSV laden" if lang == "de" else "Download CSV backup",
                data=csv_data.encode("utf-8-sig"),
                file_name="shiny_living_dex_backup.csv",
                mime="text/csv",
                type="primary",
                width="stretch",
            )

    st.markdown("<div style='height:0.85rem;'></div>", unsafe_allow_html=True)
    _render_html(
        '<div class="qe-section-label">'
        '<span>Cloud-Sync (Supabase)</span>'
        '<span class="qe-section-meta">2-Wege-Sync zwischen Mac, iPhone &amp; Tablet</span>'
        '</div>'
    )
    sync_cfg = load_sync_config()
    sync_src = sync_cfg.get("source", "none")
    src_lbl = (
        f"Verbunden über {'Streamlit Secrets' if sync_src == 'secrets' else ('Umgebungsvariable' if sync_src == 'env' else 'lokale data/cloud_sync.json')} (app_key: {sync_cfg['app_key']})"
        if sync_src != "none"
        else "Noch nicht konfiguriert — Daten werden nur lokal gespeichert."
    )
    _render_html(
        f'<div class="hunt-header-row" style="margin:0.1rem 0 0.65rem;">'
        f'<span class="hunt-stat-pill">{"Status: " + _esc(src_lbl)}</span>'
        f'</div>'
    )
    if sync_src in ("none", "local_file"):
        sy1, sy2 = st.columns(2, gap="small")
        with sy1:
            sb_url = st.text_input(
                "Supabase Projekt-URL",
                value=sync_cfg.get("url", ""),
                placeholder="https://xyz.supabase.co",
                key="studio_sb_url",
            )
        with sy2:
            sb_key = st.text_input(
                "Supabase API-Key (sb_secret_… / service_role)",
                value=sync_cfg.get("key", ""),
                type="password",
                placeholder="sb_secret_…",
                key="studio_sb_key",
            )
        sa1, sa2, sa3 = st.columns(3, gap="small")
        with sa1:
            if st.button("Zugangsdaten speichern", key="btn_sb_save", icon=":material/save:", width="stretch"):
                if sb_url.strip() and sb_key.strip():
                    save_local_sync_config(sb_url, sb_key, sync_cfg.get("app_key", "rotom_dex"))
                    st.success("Lokal in data/cloud_sync.json gespeichert.")
                    time.sleep(0.3)
                    st.rerun()
                else:
                    st.warning("Bitte URL und API-Key ausfüllen.")
        with sa2:
            if st.button("Verbindung testen", key="btn_sb_test", icon=":material/wifi_tethering:", width="stretch"):
                ok, msg = test_supabase_connection()
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)
        with sa3:
            if st.button("Trennen (lokal löschen)", key="btn_sb_clear", icon=":material/link_off:", width="stretch"):
                clear_local_sync_config()
                st.info("Lokale Supabase-Konfiguration entfernt.")
                time.sleep(0.3)
                st.rerun()
    if is_cloud_sync_configured():
        if st.button(
            "Jetzt mit Supabase synchronisieren",
            key="btn_sb_sync_now",
            type="primary",
            icon=":material/cloud_sync:",
            width="content",
        ):
            ok, msg, _ = sync_with_cloud()
            if ok:
                st.session_state["_persisted_skin"] = load_skin_id()
                st.session_state["_persisted_pinned_look"] = load_pinned_look()
                st.session_state["_persisted_idle_freq"] = load_idle_freq()
                st.success(msg)
                time.sleep(0.3)
                st.rerun()
            else:
                st.error(msg)


@st.cache_data(show_spinner=False)
def _get_cmdk_search_bundle() -> dict[str, Any]:
    """Kompakter Komplett-Index für die globale Cmd+K-Schnellsuche."""
    cat_q = _get_catalog()
    poke_list = [
        {
            "n": int(c["dex_num"]),
            "de": c.get("name_de", ""),
            "en": c.get("name_en", ""),
            "s": c.get("sprite_shiny", ""),
        }
        for c in cat_q
        if c.get("form_category") == "Basis"
    ]
    moves_list = [
        {
            "de": m.get("name_de", ""),
            "en": m.get("name_en", ""),
            "t": m.get("type_de", ""),
            "c": m.get("category_de", ""),
        }
        for m in load_moves_catalog()
    ]
    abilities_list = [
        {
            "id": int(a["id"]),
            "de": a.get("name_de", ""),
            "en": a.get("name_en", ""),
        }
        for a in load_abilities_catalog()
    ]
    items_list = [
        {
            "de": it.get("name_de", ""),
            "en": it.get("name_en", ""),
            "g": it.get("group_de", ""),
            "s": it.get("sprite", ""),
        }
        for it in load_items_catalog()
    ]
    tabs_list: list[dict[str, Any]] = [
        {"kind": "tab", "nav": "dex", "label": "Living Dex", "hint": "Haupttab", "kw": "home pokemon pokedex"},
        {"kind": "tab", "nav": "hunts", "label": "Hunts", "hint": "Haupttab", "kw": "shiny hunt counter leertaste"},
        {"kind": "tab", "nav": "lexikon", "label": "Lexikon", "hint": "Haupttab", "kw": "wiki encyclopedia"},
        {"kind": "tab", "nav": "planner", "label": "Planer", "hint": "Haupttab", "kw": "edition ziele roadmap"},
        {"kind": "tab", "nav": "stats", "label": "Statistik", "hint": "Haupttab", "kw": "analytics fortschritt"},
        {"kind": "tab", "nav": "studio", "label": "Studio", "hint": "Haupttab", "kw": "rotom settings einstellungen"},
        # Lexikon Untertabs
        {"kind": "subtab", "nav": "lexikon", "sub": "locations", "label": "Fundorte", "hint": "Lexikon · Untertab", "kw": "karte map orte region"},
        {"kind": "subtab", "nav": "lexikon", "sub": "moves", "label": "Attacken", "hint": "Lexikon · Untertab", "kw": "moves tm"},
        {"kind": "subtab", "nav": "lexikon", "sub": "abilities", "label": "Fähigkeiten", "hint": "Lexikon · Untertab", "kw": "abilities vf"},
        {"kind": "subtab", "nav": "lexikon", "sub": "items", "label": "Items", "hint": "Lexikon · Untertab", "kw": "bälle gegenstände"},
        {"kind": "subtab", "nav": "lexikon", "sub": "sandwiches", "label": "Sandwiches", "hint": "Lexikon · Untertab", "kw": "karmesin purpur kapu rezepte schillerkraft geheimgewürz"},
        {"kind": "subtab", "nav": "lexikon", "sub": "dyna", "label": "Dyna-Riesennest", "hint": "Lexikon · Untertab", "kw": "schwert schild dynamax raid endgegner"},
        # Hunts Untertabs
        {"kind": "subtab", "nav": "hunts", "sub": "radar", "label": "Ziel-Radar", "hint": "Hunts · Untertab", "kw": "zufall random empfehlung"},
        {"kind": "subtab", "nav": "hunts", "sub": "new", "label": "Neuer Hunt", "hint": "Hunts · Untertab", "kw": "starten erstellen"},
        {"kind": "subtab", "nav": "hunts", "sub": "adjust", "label": "Stand anpassen", "hint": "Hunts · Untertab", "kw": "counter ändern korrektur"},
        {"kind": "subtab", "nav": "hunts", "sub": "history", "label": "Hunt-Verlauf", "hint": "Hunts · Untertab", "kw": "history abgeschlossen fertig"},
        # Statistik Untertabs
        {"kind": "subtab", "nav": "stats", "sub": "Übersicht", "label": "Statistik: Übersicht", "hint": "Statistik · Untertab", "kw": "regionen fortschritt"},
        {"kind": "subtab", "nav": "stats", "sub": "Typen", "label": "Statistik: Typen", "hint": "Statistik · Untertab", "kw": "typen übersicht"},
        {"kind": "subtab", "nav": "stats", "sub": "Methoden", "label": "Statistik: Methoden", "hint": "Statistik · Untertab", "kw": "methoden edition matrix"},
        {"kind": "subtab", "nav": "stats", "sub": "Chronik", "label": "Statistik: Fang-Chronik", "hint": "Statistik · Untertab", "kw": "datum verlauf"},
        # Studio Untertabs
        {"kind": "subtab", "nav": "studio", "sub": "skins", "label": "Studio: Designs", "hint": "Studio · Untertab", "kw": "skins farben theme"},
        {"kind": "subtab", "nav": "studio", "sub": "looks", "label": "Studio: Augen-Looks", "hint": "Studio · Untertab", "kw": "augen aussehen"},
        {"kind": "subtab", "nav": "studio", "sub": "anims", "label": "Studio: Animationen", "hint": "Studio · Untertab", "kw": "animation effekte"},
        {"kind": "subtab", "nav": "studio", "sub": "system", "label": "Studio: System", "hint": "Studio · Untertab", "kw": "sprache backup export import sound"},
        # Planer Editionen & Modi
        {"kind": "subtab", "nav": "planner", "sub": "mode:locked", "label": "Planer: Shiny-Locked", "hint": "Planer · Untertab", "kw": "sperre nicht fangbar"},
    ]
    for ed in EDITION_PROFILES:
        tabs_list.append({
            "kind": "subtab",
            "nav": "planner",
            "sub": f"ed:{ed['id']}",
            "label": f"Planer: {ed['label']}",
            "hint": "Planer · Edition",
            "kw": f"{ed.get('short', '')} {ed.get('platform', '')}".lower(),
        })

    filters_list: list[dict[str, Any]] = [
        {"op": "reset", "val": "", "label": "Filter zurücksetzen", "hint": "Living Dex · Aktion", "kw": "reset alle löschen"},
        # Status
        {"op": "status", "val": "Alle", "label": "Status: Alle", "hint": "Living Dex · Filter", "kw": "status"},
        {"op": "status", "val": "Gefangen", "label": "Status: Gefangen", "hint": "Living Dex · Filter", "kw": "shiny gefangen caught"},
        {"op": "status", "val": "Offen", "label": "Status: Offen", "hint": "Living Dex · Filter", "kw": "fehlend offen missing"},
        {"op": "status", "val": "Wunschliste", "label": "Status: Wunschliste", "hint": "Living Dex · Filter", "kw": "favorit wishlist stern"},
        # 3D-Modus
        {"op": "sprite", "val": "shiny", "label": "Ansicht: Shiny-Sprites", "hint": "Living Dex · 3D-Modus", "kw": "schillernd"},
        {"op": "sprite", "val": "normal", "label": "Ansicht: Normale Sprites", "hint": "Living Dex · 3D-Modus", "kw": "standard"},
        # Ansichtsmodi
        *[
            {"op": "view", "val": v, "label": f"Ansicht: {v}", "hint": "Living Dex · Ansicht", "kw": "layout modus"}
            for v in ("Karten", "Kompakt", "Boxen", "Familien", "Vitrine", "Liste", "Tabelle")
        ],
        # Sortierung
        *[
            {"op": "sort", "val": s, "label": f"Sortieren: {s}", "hint": "Living Dex · Sortierung", "kw": "sort"}
            for s in (
                "Dex-Nr. (aufsteigend)",
                "Dex-Nr. (absteigend)",
                "Name (A–Z)",
                "Gefangen zuerst",
                "Offen zuerst",
            )
        ],
        # Kategorien
        *[
            {"op": "special", "val": sp, "label": f"Kategorie: {sp}", "hint": "Living Dex · Kategorie", "kw": "filter special"}
            for sp in (
                "Sagenumwobene Pokémon",
                "Nur Legendäre",
                "Nur Mysteriöse",
                "Ultrabestien",
                "Paradox-Pokémon",
                "Baby-Pokémon",
            )
        ],
        # Formen
        *[
            {"op": "form", "val": fm, "label": f"Form: {fm}", "hint": "Living Dex · Form", "kw": "formen"}
            for fm in ("Basis", "Regionalform", "Alternativform", "Mega / Gmax")
        ],
        # Regionen
        *[
            {"op": "region", "val": reg, "label": f"Region: {reg}", "hint": "Living Dex · Region", "kw": "generation"}
            for reg in REGIONS_ORDER
        ],
        # 18 Typen
        *[
            {"op": "type", "val": t, "label": f"Typ: {t}", "hint": "Living Dex · Typ", "kw": TYPE_DE_TO_EN.get(t, "").lower()}
            for t in ALL_TYPES_DE
        ],
    ]

    return {
        "p": poke_list,
        "m": moves_list,
        "a": abilities_list,
        "i": items_list,
        "tabs": tabs_list,
        "filters": filters_list,
    }


def _apply_cmdk_nav(cmdk_ev: dict[str, Any]) -> None:
    kind = str(cmdk_ev.get("kind", ""))
    if kind == "tab":
        nav = str(cmdk_ev.get("nav", "dex"))
        st.session_state["main_nav_tab"] = nav
    elif kind == "subtab":
        nav = str(cmdk_ev.get("nav", "dex"))
        sub = str(cmdk_ev.get("sub", ""))
        st.session_state["main_nav_tab"] = nav
        if nav == "lexikon" and sub:
            st.session_state["lexikon_sub_tab"] = sub
        elif nav == "hunts" and sub:
            st.session_state["_cmdk_hunts_tool"] = sub
        elif nav == "stats" and sub:
            st.session_state["analytics_section"] = sub
        elif nav == "studio" and sub:
            st.session_state["studio_sub_tab"] = sub
        elif nav == "planner" and sub:
            if sub == "mode:locked":
                st.session_state["planner_mode_sel"] = "locked"
            elif sub.startswith("ed:"):
                st.session_state["planner_edition_sel"] = sub[3:]
                st.session_state["planner_mode_sel"] = "all"
    elif kind == "move":
        st.session_state["main_nav_tab"] = "lexikon"
        st.session_state["lexikon_sub_tab"] = "moves"
        st.session_state["mv_search"] = str(cmdk_ev.get("q", ""))
        st.session_state["mv_types"] = []
        st.session_state["mv_cat"] = "Alle"
        st.session_state["mv_gen"] = 0
    elif kind == "ability":
        st.session_state["main_nav_tab"] = "lexikon"
        st.session_state["lexikon_sub_tab"] = "abilities"
        st.session_state["ab_search_q"] = str(cmdk_ev.get("q", ""))
        st.session_state["ab_gen_sel"] = 0
        if cmdk_ev.get("id") is not None:
            st.session_state["_ab_selected_id"] = int(cmdk_ev["id"])
            st.session_state["_ab_scroll_seq"] = int(st.session_state.get("_ab_scroll_seq", 0)) + 1
    elif kind == "item":
        st.session_state["main_nav_tab"] = "lexikon"
        st.session_state["lexikon_sub_tab"] = "items"
        st.session_state["it_search_q"] = str(cmdk_ev.get("q", ""))
        st.session_state["it_group_sel"] = "Alle"
    elif kind == "filter":
        st.session_state["main_nav_tab"] = "dex"
        op = str(cmdk_ev.get("op", ""))
        val = str(cmdk_ev.get("val", ""))
        if op == "reset":
            _reset_all_filters()
            return
        pf_cur = dict(st.session_state.get("_persisted_filters") or {
            "forms": ["Basis"], "regions": [], "types": [], "type_all": False,
            "special": "Alle", "game": "Alle", "method": "Alle", "sort": "Dex-Nr. (aufsteigend)",
        })
        if op == "status":
            st.session_state["flt_status"] = val
        elif op == "sprite":
            st.session_state["dex_sprite_mode"] = val
        elif op == "view":
            st.session_state["dex_view_mode"] = val
        elif op == "sort":
            pf_cur["sort"] = val
            st.session_state["flt_sort"] = val
            st.session_state["_dex_filters_open"] = True
        elif op == "special":
            pf_cur["special"] = val
            st.session_state["flt_special"] = val
            st.session_state["_dex_filters_open"] = True
        elif op == "form":
            pf_cur["forms"] = [val]
            st.session_state["flt_forms"] = [val]
            st.session_state["_dex_filters_open"] = True
        elif op == "region":
            pf_cur["regions"] = [val]
            st.session_state["flt_regions"] = [val]
            st.session_state["_dex_filters_open"] = True
        elif op == "type":
            pf_cur["types"] = [val]
            st.session_state["flt_type1"] = val
            st.session_state["flt_type2"] = "Alle"
            st.session_state["_dex_filters_open"] = True
        st.session_state["_persisted_filters"] = pf_cur


def main() -> None:
    _require_pin_if_configured()

    if not st.session_state.get("_rdx_cloud_synced_boot") and is_cloud_sync_configured():
        st.session_state["_rdx_cloud_synced_boot"] = True
        sync_with_cloud()

    if "_persisted_skin" not in st.session_state:
        st.session_state["_persisted_skin"] = load_skin_id()
    if "_persisted_pinned_look" not in st.session_state:
        st.session_state["_persisted_pinned_look"] = load_pinned_look()
    if "_persisted_idle_freq" not in st.session_state:
        st.session_state["_persisted_idle_freq"] = load_idle_freq()

    active_skin_id = st.session_state["_persisted_skin"]
    pinned_look = st.session_state["_persisted_pinned_look"]
    idle_freq = st.session_state["_persisted_idle_freq"]
    freq_cfg = IDLE_FREQ_OPTIONS.get(idle_freq, IDLE_FREQ_OPTIONS["normal"])
    _inject_styles(active_skin_id)

    # Spacebar hunt target (only active on Hunts tab)
    cur_nav_pre = st.session_state.get("main_nav_tab") or "dex"
    if cur_nav_pre in ("locations", "moves", "abilities", "items"):
        st.session_state["lexikon_sub_tab"] = cur_nav_pre
        cur_nav_pre = "lexikon"
        st.session_state["main_nav_tab"] = "lexikon"
    if cur_nav_pre not in ("dex", "hunts", "lexikon", "planner", "stats", "studio"):
        cur_nav_pre = "hunts" if "Hunt" in str(cur_nav_pre) else ("stats" if str(cur_nav_pre) in ("Auswertungen", "Analytics", "Statistik") else "dex")
        st.session_state["main_nav_tab"] = cur_nav_pre
    space_hid = st.session_state.get("_space_hunt_id", "") if cur_nav_pre == "hunts" else ""

    # Track rapid tab switching for automatic dizzy_spin reaction
    _prev_nav_for_anim = st.session_state.get("_prev_nav_for_anim")
    if _prev_nav_for_anim is not None and _prev_nav_for_anim != cur_nav_pre:
        _now_ts = time.time()
        _sw_hist = [t for t in st.session_state.get("_tab_switch_hist", []) if _now_ts - t < 3.5]
        _sw_hist.append(_now_ts)
        st.session_state["_tab_switch_hist"] = _sw_hist
    st.session_state["_prev_nav_for_anim"] = cur_nav_pre

    _did_skin_pick = (
        st.session_state.get("_prev_skin") is not None
        and active_skin_id != st.session_state.get("_prev_skin")
    )
    _did_first_stats = (
        cur_nav_pre == "stats"
        and not st.session_state.get("_stats_hype_played")
    )
    _cur_ab_seq = int(st.session_state.get("_ab_scroll_seq", 0))
    _did_ab_inspect = _cur_ab_seq != int(st.session_state.get("_prev_ab_scroll_seq", 0))
    st.session_state["_prev_ab_scroll_seq"] = _cur_ab_seq

    _cur_loc_t = st.session_state.get("_locdex_last_t")
    _did_loc_pick = _cur_loc_t not in (None, st.session_state.get("_prev_locdex_t"))
    st.session_state["_prev_locdex_t"] = _cur_loc_t

    _cur_an_sec = st.session_state.get("analytics_section")
    _did_stats_sub_explore = (
        cur_nav_pre == "stats"
        and _cur_an_sec in ("Typen", "Methoden")
        and _cur_an_sec != st.session_state.get("_prev_analytics_sec")
    )
    st.session_state["_prev_analytics_sec"] = _cur_an_sec

    # Queue automatic special & reaction animations cleanly (disabled while Ditto has taken over!)
    _ditto_pre_active = (
        (cur_nav_pre == "dex" and "ditto" in (st.session_state.get("flt_search") or "").strip().lower())
        or (time.time() < float(st.session_state.get("_ditto_random_until", 0.0) or 0.0))
    )
    def _queue_sp_anim(kind: str, *, silent: bool = False) -> None:
        if _ditto_pre_active:
            return
        _s = int(st.session_state.get("_rotom_sp_anim_seq", 0)) + 1
        st.session_state["_rotom_sp_anim_seq"] = _s
        st.session_state["_rotom_sp_anim"] = {
            "kind": kind,
            "seq": _s,
            "msg": "",
            "demoWake": False,
            "silent": bool(silent),
        }

    if st.session_state.get("_rotom_celeb_payload") or st.session_state.get("_rotom_just_caught"):
        _queue_sp_anim("comet")
    elif st.session_state.pop("_dlg_just_opened_rotom", False):
        _queue_sp_anim("shy_blush", silent=True)
    elif len(st.session_state.get("_tab_switch_hist", [])) >= 4:
        st.session_state["_tab_switch_hist"] = []
        _queue_sp_anim("dizzy_spin")
    elif _did_ab_inspect:
        _queue_sp_anim("curious_tilt")
    elif _did_loc_pick and random.random() < 0.45:
        _queue_sp_anim("curious_tilt")
    elif _did_stats_sub_explore and random.random() < 0.40:
        _queue_sp_anim("curious_tilt")
    elif _did_first_stats:
        st.session_state["_stats_hype_played"] = True
        _queue_sp_anim("hype_stars")
    elif _did_skin_pick and active_skin_id == "shiny_gold":
        _queue_sp_anim("hype_stars")
    elif _did_skin_pick and active_skin_id == "distortion_world":
        _queue_sp_anim("ghost")
    elif st.session_state.get("flt_type1") == "Geist" and st.session_state.get("_prev_flt_t1") != "Geist":
        _queue_sp_anim("ghost")
    elif not st.session_state.get("_rotom_boot_done") and (datetime.now().hour >= 23 or datetime.now().hour < 5) and pinned_look == "auto":
        _queue_sp_anim("night_boot_wake")
    st.session_state["_prev_flt_t1"] = st.session_state.get("flt_type1")

    _ditto_rand_until = float(st.session_state.get("_ditto_random_until", 0.0) or 0.0)
    _ditto_rem_ms = max(0, int((_ditto_rand_until - time.time()) * 1000)) if _ditto_rand_until > 0 else 0
    if _ditto_rand_until > 0 and time.time() >= _ditto_rand_until:
        st.session_state.pop("_ditto_random_until", None)
        _ditto_rem_ms = 0

    if "_quick_search_idx" not in st.session_state:
        _cat_q = _get_catalog()
        st.session_state["_quick_search_idx"] = [
            {
                "n": int(c["dex_num"]),
                "de": c.get("name_de", ""),
                "en": c.get("name_en", ""),
                "s": c.get("sprite_shiny", ""),
            }
            for c in _cat_q
            if c.get("form_category") == "Basis"
        ]

    tracker_ev = mount_rotom_eye_tracker(
        space_hunt_id=space_hid,
        show_notes=bool(st.session_state.get("_persisted_rotom_notes", True)),
        active_tab=cur_nav_pre,
        idle_chats=IDLE_CHATS_DE,
        idle_min_ms=int(freq_cfg["min_ms"]),
        idle_max_ms=int(freq_cfg["max_ms"]),
        scroll_top_seq=int(st.session_state.get("_ab_scroll_seq", 0)),
        special_anim=st.session_state.get("_rotom_sp_anim"),
        ditto_revert_ms=_ditto_rem_ms,
        quick_search_index=st.session_state["_quick_search_idx"],
        quick_search_bundle=_get_cmdk_search_bundle(),
        apple_touch_icon=_apple_touch_icon_uri(),
    )
    cmdk_ev = tracker_ev.get("cmdk_nav")
    if isinstance(cmdk_ev, dict) and cmdk_ev.get("t") != st.session_state.get("_last_cmdk_t"):
        st.session_state["_last_cmdk_t"] = cmdk_ev.get("t")
        _apply_cmdk_nav(cmdk_ev)
        st.rerun()
    ditto_end_ts = tracker_ev.get("ditto_end")
    if ditto_end_ts is not None and ditto_end_ts != st.session_state.get("_last_ditto_end_ts"):
        st.session_state["_last_ditto_end_ts"] = ditto_end_ts
        st.session_state.pop("_ditto_random_until", None)
        st.rerun()
    poke_ts = tracker_ev.get("poke")
    space_ev = tracker_ev.get("space_inc")
    if isinstance(space_ev, dict) and space_ev.get("hid") and space_ev.get("t") != st.session_state.get("_last_space_t"):
        st.session_state["_last_space_t"] = space_ev.get("t")
        adjust_encounters(space_ev["hid"], delta=1)
        st.rerun()
    did_eye_poke = False
    if poke_ts is not None and poke_ts != st.session_state.get("_last_eye_poke_ts"):
        st.session_state["_last_eye_poke_ts"] = poke_ts
        st.session_state["_eye_poke_count"] = st.session_state.get("_eye_poke_count", 0) + 1
        did_eye_poke = True
    is_first_boot = _render_rotom_boot_sequence()
    catalog = _get_catalog()
    progress = ensure_initial_import(catalog)
    entries = progress.get("entries", {})
    all_games = get_all_games(progress)
    all_methods = get_all_methods(progress)

    # Persisted settings & filters (preserved even when inline drawers are collapsed)
    if "_persisted_lang" not in st.session_state:
        st.session_state["_persisted_lang"] = "Deutsch"
    if "_persisted_rotom_notes" not in st.session_state:
        st.session_state["_persisted_rotom_notes"] = True
    if "_persisted_filters" not in st.session_state:
        st.session_state["_persisted_filters"] = {
            "forms": ["Basis"],
            "regions": [],
            "types": [],
            "type_all": False,
            "special": "Alle",
            "game": "Alle",
            "method": "Alle",
            "sort": "Dex-Nr. (aufsteigend)",
        }

    # Sync widget state if widgets were just interacted with
    if "lang_toggle" in st.session_state and st.session_state["lang_toggle"]:
        st.session_state["_persisted_lang"] = st.session_state["lang_toggle"]
    if "rotom_notes_toggle" in st.session_state:
        st.session_state["_persisted_rotom_notes"] = bool(st.session_state["rotom_notes_toggle"])

    pf = st.session_state["_persisted_filters"]
    if "flt_forms" in st.session_state:
        pf["forms"] = list(st.session_state["flt_forms"])
    if "flt_regions" in st.session_state:
        pf["regions"] = list(st.session_state["flt_regions"])
    if "flt_type1" in st.session_state:
        t1_s = st.session_state.get("flt_type1") or "Alle"
        t2_s = st.session_state.get("flt_type2") or "Alle"
        new_t: list[str] = []
        if t1_s != "Alle":
            new_t.append(t1_s)
            if t2_s != "Alle" and t2_s != t1_s:
                new_t.append(t2_s)
        pf["types"] = new_t
        pf["type_all"] = len(new_t) > 1
    elif "flt_types" in st.session_state:
        pf["types"] = list(st.session_state["flt_types"])
        if "flt_type_all" in st.session_state:
            pf["type_all"] = bool(st.session_state["flt_type_all"])
    if "flt_special" in st.session_state:
        pf["special"] = st.session_state["flt_special"]
    if "flt_game" in st.session_state:
        pf["game"] = st.session_state["flt_game"]
    if "flt_method" in st.session_state:
        pf["method"] = st.session_state["flt_method"]
    if "flt_sort" in st.session_state:
        pf["sort"] = st.session_state["flt_sort"]

    lang = "en" if st.session_state["_persisted_lang"] == "English" else "de"
    show_rotom_notes = bool(st.session_state["_persisted_rotom_notes"])

    # Base stats for Rotom context comments
    base_items = [c for c in catalog if c["form_category"] == "Basis"]
    base_caught = sum(1 for c in base_items if entries.get(c["id"], {}).get("caught"))
    base_total = len(base_items)
    base_pct = (base_caught / base_total * 100.0) if base_total else 0.0
    cat_by_id = {c["id"]: c for c in catalog}

    # -----------------------------------------------------------------------
    # Main Content (No Sidebar — 100% Closed Rotom Chassis)
    # -----------------------------------------------------------------------
    active_hunts_list = load_hunts().get("active", [])
    active_count = len(active_hunts_list)
    hunts_tab_lbl = (
        f"Hunts ({active_count})" if active_count > 0 else "Hunts"
    )
    stats_tab_lbl = "Statistik" if lang == "de" else "Stats"
    lexikon_tab_lbl = "Lexikon" if lang == "de" else "Encyclopedia"
    planner_tab_lbl = "Planer" if lang == "de" else "Planner"
    studio_tab_lbl = "Studio"

    # Detect tab switch & UI context changes BEFORE rendering header (stable internal keys)
    nav_labels = {
        "dex": "Living Dex",
        "hunts": hunts_tab_lbl,
        "lexikon": lexikon_tab_lbl,
        "planner": planner_tab_lbl,
        "stats": stats_tab_lbl,
        "studio": studio_tab_lbl,
    }
    cur_nav_state = st.session_state.get("main_nav_tab") or "dex"
    if cur_nav_state not in nav_labels:
        cur_nav_state = "dex"
    prev_nav = st.session_state.get("_prev_main_nav")
    did_switch = prev_nav is not None and prev_nav != cur_nav_state
    if did_switch:
        st.session_state["_nav_switch_seq"] = st.session_state.get("_nav_switch_seq", 0) + 1
    st.session_state["_prev_main_nav"] = cur_nav_state
    sw_seq = st.session_state.get("_nav_switch_seq", 0)
    anim_parity = "anim-a" if (sw_seq % 2 == 1) else "anim-b"
    blink_cls = ("blink-a" if (sw_seq % 2 == 1) else "blink-b") if sw_seq > 0 else ""

    # Determine contextual Rotom speech bubble message
    rotom_msg = ""
    rotom_delay = ""
    last_msg = st.session_state.get("_rotom_last_msg", "")

    cur_status = st.session_state.get("flt_status") or "Alle"
    prev_status = st.session_state.get("_prev_status")
    cur_view = st.session_state.get("dex_view_mode") or "Karten"
    prev_view = st.session_state.get("_prev_view")
    cur_lang_val = st.session_state["_persisted_lang"]
    prev_lang_val = st.session_state.get("_prev_lang")
    prev_skin_val = st.session_state.get("_prev_skin")
    prev_notes_val = st.session_state.get("_prev_notes_enabled")
    did_notes_toggle = prev_notes_val is not None and bool(prev_notes_val) != show_rotom_notes
    did_skin_change = prev_skin_val is not None and prev_skin_val != active_skin_id
    cur_filter_sig = (
        tuple(pf["forms"]),
        tuple(pf["regions"]),
        tuple(pf["types"]),
        pf["special"],
        pf["game"],
        pf["method"],
        pf["sort"],
    )
    prev_filter_sig = st.session_state.get("_prev_filter_sig")
    pending_evt = st.session_state.pop("_rotom_event", None)

    celeb_payload = st.session_state.pop("_rotom_celeb_payload", None)
    pending_studio_evt = st.session_state.pop("_pending_studio_evt", None)

    if did_notes_toggle:
        rotom_msg = rotom_notes_toggle_message(show_rotom_notes, lang=lang, last_msg=last_msg)
    elif show_rotom_notes:
        if celeb_payload and celeb_payload.get("entry_id") in cat_by_id:
            rotom_msg = catch_celebration_message(
                cat_by_id[celeb_payload["entry_id"]],
                encounters=celeb_payload.get("encounters"),
                odds_denom=celeb_payload.get("odds_denom"),
                method=celeb_payload.get("method", ""),
                is_personal_best=bool(celeb_payload.get("is_personal_best")),
                from_hunt=bool(celeb_payload.get("from_hunt")),
                lang=lang,
                last_msg=last_msg,
            )
        elif pending_studio_evt is not None:
            s_kind, s_val = pending_studio_evt
            rotom_msg = studio_action_message(s_kind, s_val, lang=lang, last_msg=last_msg)
        elif did_eye_poke:
            _is_d_now = (cur_nav_state == "dex" and "ditto" in (st.session_state.get("flt_search") or "").lower()) or (time.time() < float(st.session_state.get("_ditto_random_until", 0.0) or 0.0))
            if _is_d_now:
                rotom_msg = ditto_poke_message(lang=lang, last_msg=last_msg)
            else:
                rotom_msg = eye_poke_message(
                    st.session_state.get("_eye_poke_count", 1),
                    caught=base_caught,
                    total=base_total,
                    lang=lang,
                    last_msg=last_msg,
                )
        elif is_first_boot:
            rotom_msg = greeting_message(caught=base_caught, total=base_total, pct=base_pct, lang=lang, last_msg=last_msg)
            rotom_delay = "boot-delay"
        elif did_switch:
            if cur_nav_state == "hunts":
                rotom_msg = hunts_tab_message(active_hunts_list, cat_by_id, lang=lang, last_msg=last_msg)
            else:
                rotom_msg = tab_switch_message(nav_labels[cur_nav_state], caught=base_caught, total=base_total, pct=base_pct, lang=lang, last_msg=last_msg)
            rotom_delay = "tab-delay"
        elif pending_evt is not None:
            evt_kind, evt_val = pending_evt
            if evt_kind == "filter_open":
                rotom_msg = filter_open_message(active_count=int(evt_val or 0), lang=lang, last_msg=last_msg)
            elif evt_kind == "settings_open":
                rotom_msg = settings_open_message(lang=lang, last_msg=last_msg)
        elif did_skin_change:
            rotom_msg = skin_change_message(active_skin_id, lang=lang, last_msg=last_msg)
        elif prev_lang_val is not None and prev_lang_val != cur_lang_val:
            rotom_msg = options_change_message(lang=lang, last_msg=last_msg)
        elif prev_status is not None and prev_status != cur_status:
            rotom_msg = status_change_message(
                cur_status,
                caught=base_caught,
                missing=base_total - base_caught,
                wishlist_count=len(load_wishlist()),
                lang=lang,
                last_msg=last_msg,
            )
            if cur_nav_state == "dex":
                rotom_delay = "elec-delay"
        elif prev_view is not None and prev_view != cur_view:
            rotom_msg = view_mode_message(cur_view, lang=lang, last_msg=last_msg)
            if cur_nav_state == "dex":
                rotom_delay = "elec-delay"
        elif prev_filter_sig is not None and prev_filter_sig != cur_filter_sig:
            # Map selected region labels back to canonical DE region names for region-specific lore quips
            reg_rev_all = {REGION_LABELS_EN[r]: r for r in REGIONS_ORDER}
            canon_regs = [reg_rev_all.get(r, r) for r in pf["regions"]]
            rotom_msg = filter_change_message(
                pf["special"],
                canon_regs,
                list(pf["types"]),
                forms=list(pf["forms"]),
                lang=lang,
                last_msg=last_msg,
            )
            if cur_nav_state == "dex":
                rotom_delay = "elec-delay"

    did_dex_elec = (
        not did_switch
        and cur_nav_state == "dex"
        and (
            (prev_status is not None and prev_status != cur_status)
            or (prev_view is not None and prev_view != cur_view)
            or (prev_filter_sig is not None and prev_filter_sig != cur_filter_sig)
        )
    )
    if did_dex_elec:
        st.session_state["_dex_elec_seq"] = st.session_state.get("_dex_elec_seq", 0) + 1
    elec_parity = "anim-a" if (st.session_state.get("_dex_elec_seq", 0) % 2 == 1) else "anim-b"

    st.session_state["_prev_status"] = cur_status
    st.session_state["_prev_view"] = cur_view
    st.session_state["_prev_lang"] = cur_lang_val
    st.session_state["_prev_skin"] = active_skin_id
    st.session_state["_prev_notes_enabled"] = show_rotom_notes
    st.session_state["_prev_filter_sig"] = cur_filter_sig

    # Determine Rotom's eye mood, targeted glance direction & electric plasma spark
    just_caught = bool(st.session_state.pop("_rotom_just_caught", False))
    is_radar_searching = bool(st.session_state.pop("_rotom_search_mode", False))
    has_over_odds = any(
        int(h.get("odds_denom", 4096)) > 1 and int(h.get("encounters", 0)) >= int(h.get("odds_denom", 4096))
        for h in active_hunts_list
    )
    cur_hour = datetime.now().hour
    is_late_night = cur_hour >= 23 or cur_hour < 5
    cur_analytics_sub = st.session_state.get("analytics_section") or "Übersicht"

    # Ditto Easter Egg triggers:
    # 1) Search "ditto" -> active ONLY while "ditto" is in the search box (on Living Dex tab)
    # 2) Ditto's modal entry -> handled inside _open_edit_dialog (only while modal is open)
    # 3) Rare random on tab switch -> active for 60s or until next tab switch
    _cur_q_low = (st.session_state.get("flt_search") or "").strip().lower()
    _prev_q_low = (st.session_state.get("_prev_ditto_q") or "").strip().lower()
    _search_is_ditto = (cur_nav_state == "dex") and ("ditto" in _cur_q_low)
    _prev_search_was_ditto = "ditto" in _prev_q_low
    _ditto_just_triggered = False
    if _search_is_ditto:
        if not _prev_search_was_ditto:
            _ditto_just_triggered = True
        st.session_state.pop("_ditto_random_until", None)
    elif did_switch:
        # Clear any active random Ditto on tab switch, then roll rare 2.5% chance for the new tab
        st.session_state.pop("_ditto_random_until", None)
        if not is_first_boot and random.random() < 0.025:
            st.session_state["_ditto_random_until"] = time.time() + 60.0
            _ditto_just_triggered = True
    st.session_state["_prev_ditto_q"] = _cur_q_low if cur_nav_state == "dex" else ""
    _search_is_mno = (cur_nav_state == "dex") and ("missingno" in _cur_q_low or _cur_q_low == "0000")
    _search_is_arceus = (cur_nav_state == "dex") and ("arceus" in _cur_q_low)
    _is_ditto_active = _search_is_ditto or (time.time() < float(st.session_state.get("_ditto_random_until", 0.0) or 0.0))

    if _ditto_just_triggered and show_rotom_notes:
        rotom_msg = ditto_easter_egg_message(lang=lang, last_msg=last_msg)
    elif _search_is_mno and show_rotom_notes and not ("missingno" in _prev_q_low or _prev_q_low == "0000"):
        rotom_msg = missingno_message(last_msg=last_msg)
    elif _search_is_arceus and show_rotom_notes and "arceus" not in _prev_q_low:
        rotom_msg = arceus_message(last_msg=last_msg)

    # Track active tab / sub-tab context and pick a fresh random look from its exclusive pool on every entry
    _lex_sub_ctx = st.session_state.get("lexikon_sub_tab") or "locations"
    tab_look_ctx = f"lexikon:{_lex_sub_ctx}" if cur_nav_state == "lexikon" else cur_nav_state
    _tab_active_map = st.session_state.setdefault("_tab_active_look", {})
    _tab_last_map = st.session_state.setdefault("_tab_last_look", {})
    if tab_look_ctx != st.session_state.get("_prev_look_ctx"):
        st.session_state["_prev_look_ctx"] = tab_look_ctx
        if tab_look_ctx in TAB_LOOK_POOLS:
            pool = TAB_LOOK_POOLS[tab_look_ctx]
            prev_l = _tab_last_map.get(tab_look_ctx)
            choices = [x for x in pool if x != prev_l] if len(pool) > 1 else pool
            chosen_l = random.choice(choices)
            _tab_active_map[tab_look_ctx] = chosen_l
            _tab_last_map[tab_look_ctx] = chosen_l
    elif tab_look_ctx in TAB_LOOK_POOLS and tab_look_ctx not in _tab_active_map:
        chosen_l = random.choice(TAB_LOOK_POOLS[tab_look_ctx])
        _tab_active_map[tab_look_ctx] = chosen_l
        _tab_last_map[tab_look_ctx] = chosen_l

    if _search_is_mno:
        eye_mood = "missingno"
    elif _search_is_arceus:
        eye_mood = "arceus"
    elif _is_ditto_active:
        eye_mood = "ditto"
    elif is_radar_searching:
        eye_mood = "visor"
    elif pinned_look != "auto":
        eye_mood = pinned_look
    elif just_caught:
        eye_mood = "party"
    elif cur_nav_state == "hunts" and has_over_odds:
        eye_mood = "fire"
    elif tab_look_ctx == "lexikon:moves" and (st.session_state.get("mv_types") or []):
        mv_t = st.session_state.get("mv_types") or []
        type_en_to_de = {v: k for k, v in TYPE_DE_TO_EN.items()}
        first_mvt = type_en_to_de.get(mv_t[0], mv_t[0])
        eye_mood = TYPE_DE_TO_LOOK_ID.get(first_mvt, _tab_active_map.get("lexikon:moves", "move_physical"))
    elif tab_look_ctx == "lexikon:sandwiches":
        sw_t = st.session_state.get("sw_preview_type") or "Drache"
        eye_mood = TYPE_DE_TO_LOOK_ID.get(sw_t, "sparkle")
    elif tab_look_ctx == "lexikon:dyna":
        eye_mood = "dynamax"
    elif tab_look_ctx in TAB_LOOK_POOLS:
        eye_mood = _tab_active_map[tab_look_ctx]
    elif active_skin_id == "retro_gameboy":
        eye_mood = "pixel"
    elif active_skin_id == "distortion_world":
        eye_mood = "ghost"
    elif active_skin_id in ("terastallize", "ultra_holo"):
        eye_mood = "prism"
    elif cur_nav_state == "dex" and bool((st.session_state.get("flt_search") or "").strip()):
        eye_mood = "focused"
    elif cur_nav_state == "dex" and pf["types"]:
        type_en_to_de = {v: k for k, v in TYPE_DE_TO_EN.items()}
        first_type_de = type_en_to_de.get(pf["types"][0], pf["types"][0])
        eye_mood = TYPE_DE_TO_LOOK_ID.get(first_type_de, "normal")
    elif cur_nav_state == "dex" and cur_status == "Wunschliste":
        eye_mood = "love"
    elif pf["special"] in ("Sagenumwobene Pokémon", "Nur Legendäre", "Nur Mysteriöse", "Legendäre & Mysteriöse"):
        eye_mood = "crown"
    elif cur_nav_state == "dex" and cur_view == "Tabelle":
        eye_mood = "sparkle"
    elif cur_status == "Gefangen" or active_skin_id in ("shiny_gold", "obsidian_carbon", "rayquaza_mega"):
        eye_mood = "sparkle"
    elif is_first_boot and is_late_night and pinned_look == "auto":
        eye_mood = "sleepy"
    elif cur_status == "Offen":
        eye_mood = "focused"
    else:
        eye_mood = "normal"

    # Targeted UI glance / speech reaction / 3s Radar Search Mode
    react_seq = st.session_state.get("_rotom_react_seq", 0)
    eye_action_cls = blink_cls
    spark_cls = ""
    if is_radar_searching or pending_evt is not None or just_caught or did_eye_poke or did_switch or rotom_msg:
        react_seq += 1
        st.session_state["_rotom_react_seq"] = react_seq
        p_ab = "a" if (react_seq % 2 == 1) else "b"
        spark_cls = f"spark-{p_ab}"
        if is_radar_searching:
            eye_action_cls = f"search-{p_ab}"
        elif did_eye_poke:
            eye_action_cls = f"shock-{p_ab}"
        elif just_caught or did_skin_change:
            eye_action_cls = f"happy-{p_ab}"
        elif pending_evt is not None:
            evt_kind, _ = pending_evt
            if evt_kind == "filter_open":
                eye_action_cls = f"look-left-{p_ab}"
            elif evt_kind == "settings_open":
                eye_action_cls = f"look-right-{p_ab}"
        elif rotom_msg and not did_switch:
            eye_action_cls = f"talk-{p_ab} look-down-{p_ab}"

    _render_editorial_header(
        catalog,
        entries,
        lang,
        show_rotom_notes=show_rotom_notes,
        blink_cls=eye_action_cls,
        eye_mood=eye_mood,
        eye_shocked=did_eye_poke,
        eye_happy_flash=(just_caught or did_skin_change),
        spark_cls=spark_cls,
    )
    if rotom_msg:
        _render_rotom_speech_bubble(rotom_msg, delay_cls=rotom_delay)
    if celeb_payload:
        _render_shiny_celebration_overlay(celeb_payload, cat_by_id, lang)

    # Top Navigation Row (6 concise tabs, full width — power switch lives in the top Rotom bar)
    active_nav = st.segmented_control(
        "Navigation",
        options=["dex", "hunts", "lexikon", "planner", "stats", "studio"],
        default="dex",
        format_func=lambda k: nav_labels.get(k, k),
        label_visibility="collapsed",
        key="main_nav_tab",
    ) or "dex"
    if not _is_cloud_runtime():
        if st.button("Power", key="btn_power_off"):
            _trigger_rotom_shutdown(base_caught, base_total, lang)
            st.stop()

    per_page_setting: int | str = "Alle"
    quick_game = ""
    quick_method = ""

    if did_switch:
        if active_nav == "dex":
            _render_html(
                f'<div class="rotom-tab-curtain is-dex {anim_parity}" data-sw-seq="{sw_seq}">'
                '<div class="anim-dex-stage">'
                '<div class="anim-dex-core"></div>'
                '<div class="anim-dex-ring"></div>'
                '<svg class="anim-dex-top" viewBox="0 0 150 150" fill="none">'
                '<defs>'
                '<radialGradient id="pkbRedGrad" cx="38%" cy="32%" r="68%">'
                '<stop offset="0%" stop-color="#ff5c5c"/>'
                '<stop offset="52%" stop-color="#dc2626"/>'
                '<stop offset="100%" stop-color="#7f1d1d"/>'
                '</radialGradient>'
                '</defs>'
                '<path d="M12 75 A63 63 0 0 1 138 75 Z" fill="url(#pkbRedGrad)" stroke="#0f172a" stroke-width="5.5"/>'
                '<ellipse cx="52" cy="42" rx="18" ry="9" transform="rotate(-24 52 42)" fill="rgba(255,255,255,0.42)"/>'
                '<ellipse cx="38" cy="54" rx="5" ry="3.5" transform="rotate(-24 38 54)" fill="rgba(255,255,255,0.36)"/>'
                '<path d="M12 69 H138 V76 H12 Z" fill="#0f172a"/>'
                '<circle cx="75" cy="75" r="22" fill="#0f172a"/>'
                '<circle cx="75" cy="75" r="15" fill="#f8fafc" stroke="#cbd5e1" stroke-width="2"/>'
                '<circle cx="75" cy="75" r="9.5" fill="none" stroke="#94a3b8" stroke-width="1.6"/>'
                '</svg>'
                '<svg class="anim-dex-bot" viewBox="0 0 150 150" fill="none">'
                '<defs>'
                '<radialGradient id="pkbWhiteGrad" cx="42%" cy="38%" r="70%">'
                '<stop offset="0%" stop-color="#ffffff"/>'
                '<stop offset="68%" stop-color="#e2e8f0"/>'
                '<stop offset="100%" stop-color="#94a3b8"/>'
                '</radialGradient>'
                '</defs>'
                '<path d="M12 75 A63 63 0 0 0 138 75 Z" fill="url(#pkbWhiteGrad)" stroke="#0f172a" stroke-width="5.5"/>'
                '<path d="M12 74 H138 V81 H12 Z" fill="#0f172a"/>'
                '<path d="M53 75 A22 22 0 0 0 97 75 Z" fill="#0f172a"/>'
                '<path d="M60 75 A15 15 0 0 0 90 75 Z" fill="#f1f5f9"/>'
                '<circle cx="75" cy="75" r="7.5" fill="#e2e8f0" stroke="#94a3b8" stroke-width="1.2"/>'
                '</svg>'
                '</div>'
                '<div class="rotom-tab-curtain-lbl" style="color:#fca5a5;">LIVING DEX</div>'
                '</div>'
            )
        elif active_nav == "hunts":
            bands = "".join(
                f'<div class="hunt-band {"odd" if i % 2 == 0 else "even"}" style="animation-delay:{i * 0.03}s;"></div>'
                for i in range(6)
            )
            _render_html(
                f'<div class="rotom-tab-curtain is-hunts {anim_parity}" data-sw-seq="{sw_seq}">'
                f'<div class="hunt-bands">{bands}</div>'
                '<div class="anim-dex-stage">'
                '<div class="anim-dex-ring" style="border-color:rgba(253,224,71,0.92);box-shadow:0 0 28px rgba(251,191,36,0.75);"></div>'
                '<div class="anim-dex-ring" style="border-color:rgba(251,191,36,0.65);animation-delay:0.26s;"></div>'
                f'<div class="anim-hunt-stars">{shiny_icon_svg(82, "#ffffff", "")}</div>'
                '</div>'
                '<div class="rotom-tab-curtain-lbl" style="color:#fde68a;">AKTIVE HUNTS</div>'
                '</div>'
            )
        elif active_nav == "lexikon":
            keys_svg = "".join(
                f'<rect class="pdx-key" x="{18 + c * 22}" y="{98 + r * 18}" width="20" height="16" rx="1.5" '
                f'fill="#29b6f6" stroke="#0c4a6e" stroke-width="1.4" style="animation-delay:{(r * 5 + c) * 0.055:.2f}s"/>'
                for r in range(2) for c in range(5)
            )
            _render_html(
                f'<div class="rotom-tab-curtain is-lexikon {anim_parity}" data-sw-seq="{sw_seq}">'
                '<div class="anim-kanto-pdx">'
                # Left Classic Kanto Pokédex Body + Hinge
                '<svg class="anim-kanto-pdx-left" viewBox="0 0 170 220" fill="none">'
                '<defs>'
                '<linearGradient id="pdxBodyG" x1="0" y1="0" x2="0" y2="1">'
                '<stop offset="0%" stop-color="#e5264c"/><stop offset="100%" stop-color="#be123c"/>'
                '</linearGradient>'
                '<radialGradient id="pdxLensG" cx="35%" cy="30%" r="70%">'
                '<stop offset="0%" stop-color="#e0f2fe"/><stop offset="40%" stop-color="#22d3ee"/><stop offset="100%" stop-color="#0284c7"/>'
                '</radialGradient>'
                '<linearGradient id="pdxScrG" x1="0" y1="0" x2="0" y2="1">'
                '<stop offset="0%" stop-color="#38bdf8"/><stop offset="56%" stop-color="#0ea5e9"/><stop offset="56%" stop-color="#4ade80"/><stop offset="100%" stop-color="#16a34a"/>'
                '</linearGradient>'
                '<clipPath id="pdxScrClip"><rect x="26" y="72" width="102" height="60" rx="5"/></clipPath>'
                '</defs>'
                # Outer Red Shell
                '<path d="M12 10 H156 Q160 10 160 16 V206 Q160 212 152 212 H14 Q6 212 6 204 V18 Q6 10 12 10 Z" fill="url(#pdxBodyG)" stroke="#4c0519" stroke-width="3.2"/>'
                # Curved top ridge
                '<path d="M10 56 H42 C66 56 76 18 110 18 H158" stroke="#4c0519" stroke-width="2.8" fill="none"/>'
                # Glowing Blue Main Lens
                '<circle class="pdx-lens-svg" cx="34" cy="30" r="18" fill="#f8fafc" stroke="#4c0519" stroke-width="2.5"/>'
                '<circle class="pdx-lens-svg" cx="34" cy="30" r="13.5" fill="url(#pdxLensG)" stroke="#0e7490" stroke-width="1.5"/>'
                '<ellipse cx="29" cy="24" rx="4.5" ry="2.8" fill="rgba(255,255,255,0.75)" transform="rotate(-25 29 24)"/>'
                # 3 Indicator LEDs (Red / Yellow / Green)
                '<circle class="pdx-led-r" cx="62" cy="18" r="4.2" fill="#ef4444" stroke="#4c0519" stroke-width="1.5"/>'
                '<circle class="pdx-led-y" cx="76" cy="18" r="4.2" fill="#facc15" stroke="#4c0519" stroke-width="1.5"/>'
                '<circle class="pdx-led-g" cx="90" cy="18" r="4.2" fill="#4ade80" stroke="#4c0519" stroke-width="1.5"/>'
                # Angled off-white Screen Bezel
                '<path d="M18 60 H136 V148 Q136 153 131 153 H34 L18 137 Z" fill="#e5e7eb" stroke="#4c0519" stroke-width="2.4"/>'
                '<circle cx="68" cy="66" r="2.2" fill="#e11d48"/>'
                '<circle cx="80" cy="66" r="2.2" fill="#e11d48"/>'
                # Animated Screen with Scan Beam
                '<g clip-path="url(#pdxScrClip)">'
                '<rect x="26" y="72" width="102" height="60" rx="5" fill="url(#pdxScrG)"/>'
                '<rect class="pdx-scan-bar" x="26" y="96" width="102" height="8" fill="rgba(255,255,255,0.55)"/>'
                '</g>'
                '<rect x="26" y="72" width="102" height="60" rx="5" fill="none" stroke="#1f2937" stroke-width="2"/>'
                # Red mini button & speaker grill
                '<circle cx="38" cy="142" r="5" fill="#e11d48" stroke="#4c0519" stroke-width="1.6"/>'
                '<line x1="94" y1="138" x2="124" y2="138" stroke="#1f2937" stroke-width="2.2" stroke-linecap="round"/>'
                '<line x1="94" y1="143" x2="124" y2="143" stroke="#1f2937" stroke-width="2.2" stroke-linecap="round"/>'
                '<line x1="94" y1="148" x2="124" y2="148" stroke="#1f2937" stroke-width="2.2" stroke-linecap="round"/>'
                # Bottom Controls: Circle btn, red/blue pills, Green LCD, D-Pad
                '<circle cx="28" cy="168" r="9.5" fill="#1e293b" stroke="#0f172a" stroke-width="2"/>'
                '<rect x="46" y="162" width="20" height="5" rx="2.5" fill="#e11d48" stroke="#4c0519" stroke-width="1.3"/>'
                '<rect x="74" y="162" width="20" height="5" rx="2.5" fill="#0284c7" stroke="#0c4a6e" stroke-width="1.3"/>'
                '<rect x="42" y="177" width="48" height="23" rx="3" fill="#4ade80" stroke="#14532d" stroke-width="2"/>'
                # Black D-Pad
                '<path d="M114 159 H126 V171 H138 V183 H126 V195 H114 V183 H102 V171 H114 Z" fill="#1e293b" stroke="#0f172a" stroke-width="2"/>'
                # Cylindrical Center Hinge
                '<rect x="148" y="16" width="16" height="190" rx="5" fill="#b91c1c" stroke="#4c0519" stroke-width="2.4"/>'
                '<line x1="148" y1="36" x2="164" y2="36" stroke="#4c0519" stroke-width="2"/>'
                '<line x1="148" y1="184" x2="164" y2="184" stroke="#4c0519" stroke-width="2"/>'
                '</svg>'
                # Right Unfolding Cover Panel
                '<svg class="anim-kanto-pdx-right" viewBox="0 0 146 220" fill="none">'
                '<path d="M2 24 H34 C64 24 76 54 108 54 H134 Q142 54 142 62 V202 Q142 212 132 212 H2 Z" fill="url(#pdxBodyG)" stroke="#4c0519" stroke-width="3.2"/>'
                # Top Dark Green Info Screen
                '<rect x="18" y="64" width="110" height="26" rx="3" fill="#0f3d33" stroke="#022c22" stroke-width="2"/>'
                '<rect x="26" y="72" width="54" height="3.5" rx="1.5" fill="#34d399" opacity="0.8"/>'
                '<rect x="26" y="80" width="84" height="3.5" rx="1.5" fill="#34d399" opacity="0.5"/>'
                # 2x5 Cyan Keypad Grid (Wave Animated!)
                f'{keys_svg}'
                # Mini pills & 2 white buttons & glowing yellow indicator
                '<rect x="82" y="140" width="20" height="4" rx="2" fill="#1e293b"/>'
                '<rect x="106" y="140" width="20" height="4" rx="2" fill="#1e293b"/>'
                '<rect x="18" y="149" width="22" height="17" rx="2" fill="#f1f5f9" stroke="#4c0519" stroke-width="1.6"/>'
                '<rect x="42" y="149" width="22" height="17" rx="2" fill="#f1f5f9" stroke="#4c0519" stroke-width="1.6"/>'
                '<circle class="pdx-led-y" cx="116" cy="158" r="7" fill="#facc15" stroke="#713f12" stroke-width="1.8"/>'
                # 2 Bottom Dark Green Mini Screens
                '<rect x="18" y="180" width="46" height="18" rx="2.5" fill="#0f3d33" stroke="#022c22" stroke-width="1.8"/>'
                '<rect x="78" y="180" width="48" height="18" rx="2.5" fill="#0f3d33" stroke="#022c22" stroke-width="1.8"/>'
                '</svg>'
                '</div>'
                '<div class="rotom-tab-curtain-lbl" style="color:#fda4af;">POKÉDEX ARCHIV · LEXIKON</div>'
                '</div>'
            )
        elif active_nav == "planner":
            _render_html(
                f'<div class="rotom-tab-curtain is-planner {anim_parity}" data-sw-seq="{sw_seq}">'
                '<div class="anim-kanto-pdx">'
                # Classic PokéNav / Town Map Left Casing
                '<svg class="anim-kanto-pdx-left" viewBox="0 0 170 220" fill="none">'
                '<defs><linearGradient id="plnShell" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#10b981"/><stop offset="100%" stop-color="#047857"/></linearGradient></defs>'
                '<path d="M12 14 H158 V206 Q158 212 150 212 H14 Q6 212 6 204 V22 Q6 14 12 14 Z" fill="url(#plnShell)" stroke="#022c22" stroke-width="3.2"/>'
                '<circle class="dev-led-1" cx="30" cy="34" r="6" fill="#38bdf8" stroke="#022c22" stroke-width="2"/>'
                '<circle class="dev-led-2" cx="48" cy="34" r="4.2" fill="#fde047" stroke="#022c22" stroke-width="1.4"/>'
                '<circle class="dev-led-3" cx="62" cy="34" r="4.2" fill="#4ade80" stroke="#022c22" stroke-width="1.4"/>'
                '<rect x="18" y="54" width="122" height="106" rx="10" fill="#064e3b" stroke="#022c22" stroke-width="2.6"/>'
                # Stylized Island Map + Animated Route Line
                '<path d="M30 132 Q46 92 78 96 Q104 68 128 86 L124 142 Q82 154 36 144 Z" fill="#16a34a" stroke="#052e16" stroke-width="1.8"/>'
                '<path class="dev-route-line" d="M46 130 Q72 114 82 102 T116 90" stroke="#fde047" stroke-width="3.2" stroke-linecap="round" fill="none"/>'
                '<circle cx="46" cy="130" r="5" fill="#f8fafc" stroke="#022c22" stroke-width="1.6"/>'
                '<circle cx="82" cy="102" r="5" fill="#38bdf8" stroke="#022c22" stroke-width="1.6"/>'
                '<circle class="dev-led-2" cx="116" cy="90" r="6" fill="#ef4444" stroke="#ffffff" stroke-width="1.8"/>'
                '<rect x="28" y="172" width="102" height="22" rx="6" fill="#022c22"/>'
                '<rect x="38" y="180" width="46" height="5" rx="2.5" fill="#34d399"/>'
                '<rect x="148" y="20" width="16" height="184" rx="5" fill="#047857" stroke="#022c22" stroke-width="2.2"/>'
                '</svg>'
                # Unfolding Right Route Panel
                '<svg class="anim-kanto-pdx-right" viewBox="0 0 146 220" fill="none">'
                '<path d="M2 26 H134 Q142 26 142 34 V202 Q142 212 132 212 H2 Z" fill="url(#plnShell)" stroke="#022c22" stroke-width="3.2"/>'
                '<rect x="18" y="48" width="108" height="32" rx="5" fill="#064e3b" stroke="#022c22" stroke-width="2"/>'
                '<rect x="26" y="57" width="64" height="4" rx="2" fill="#6ee7b7"/>'
                '<rect x="26" y="66" width="84" height="4" rx="2" fill="#34d399" opacity="0.6"/>'
                '<rect class="dev-slot-1" x="18" y="96" width="108" height="18" rx="4" fill="#0f766e" stroke="#022c22" stroke-width="1.6"/>'
                '<rect class="dev-slot-2" x="18" y="122" width="108" height="18" rx="4" fill="#0f766e" stroke="#022c22" stroke-width="1.6"/>'
                '<rect class="dev-slot-3" x="18" y="148" width="108" height="18" rx="4" fill="#0f766e" stroke="#022c22" stroke-width="1.6"/>'
                '<circle cx="110" cy="186" r="10" fill="#fde047" stroke="#022c22" stroke-width="2"/>'
                '</svg>'
                '</div>'
                '<div class="rotom-tab-curtain-lbl" style="color:#6ee7b7;">POKÉNAV · EDITIONS-PLANER</div>'
                '</div>'
            )
        elif active_nav == "stats":
            _render_html(
                f'<div class="rotom-tab-curtain is-stats {anim_parity}" data-sw-seq="{sw_seq}">'
                '<div class="anim-dev-shell">'
                '<svg viewBox="0 0 260 150" width="280" height="162" fill="none">'
                # Sleek Pokémon Center Healing Wave Tray (6 Pokéballs lighting sequentially!)
                '<rect x="16" y="76" width="228" height="58" rx="18" fill="#0f172a" stroke="#38bdf8" stroke-width="2.6"/>'
                '<g class="dev-slot-1"><circle cx="52" cy="105" r="14" fill="#f8fafc" stroke="#0f172a" stroke-width="2"/><path d="M38 105 A14 14 0 0 1 66 105 Z" fill="#ef4444"/><line x1="38" y1="105" x2="66" y2="105" stroke="#0f172a" stroke-width="2.6"/><circle cx="52" cy="105" r="4.5" fill="#fef08a" stroke="#0f172a" stroke-width="1.8"/></g>'
                '<g class="dev-slot-2"><circle cx="84" cy="105" r="14" fill="#f8fafc" stroke="#0f172a" stroke-width="2"/><path d="M70 105 A14 14 0 0 1 98 105 Z" fill="#ef4444"/><line x1="70" y1="105" x2="98" y2="105" stroke="#0f172a" stroke-width="2.6"/><circle cx="84" cy="105" r="4.5" fill="#fef08a" stroke="#0f172a" stroke-width="1.8"/></g>'
                '<g class="dev-slot-3"><circle cx="116" cy="105" r="14" fill="#f8fafc" stroke="#0f172a" stroke-width="2"/><path d="M102 105 A14 14 0 0 1 130 105 Z" fill="#ef4444"/><line x1="102" y1="105" x2="130" y2="105" stroke="#0f172a" stroke-width="2.6"/><circle cx="116" cy="105" r="4.5" fill="#fef08a" stroke="#0f172a" stroke-width="1.8"/></g>'
                '<g class="dev-slot-4"><circle cx="148" cy="105" r="14" fill="#f8fafc" stroke="#0f172a" stroke-width="2"/><path d="M134 105 A14 14 0 0 1 162 105 Z" fill="#ef4444"/><line x1="134" y1="105" x2="162" y2="105" stroke="#0f172a" stroke-width="2.6"/><circle cx="148" cy="105" r="4.5" fill="#fef08a" stroke="#0f172a" stroke-width="1.8"/></g>'
                '<g class="dev-slot-5"><circle cx="180" cy="105" r="14" fill="#f8fafc" stroke="#0f172a" stroke-width="2"/><path d="M166 105 A14 14 0 0 1 194 105 Z" fill="#ef4444"/><line x1="166" y1="105" x2="194" y2="105" stroke="#0f172a" stroke-width="2.6"/><circle cx="180" cy="105" r="4.5" fill="#fef08a" stroke="#0f172a" stroke-width="1.8"/></g>'
                '<g class="dev-slot-6"><circle cx="212" cy="105" r="14" fill="#f8fafc" stroke="#0f172a" stroke-width="2"/><path d="M198 105 A14 14 0 0 1 226 105 Z" fill="#ef4444"/><line x1="198" y1="105" x2="226" y2="105" stroke="#0f172a" stroke-width="2.6"/><circle cx="212" cy="105" r="4.5" fill="#fef08a" stroke="#0f172a" stroke-width="1.8"/></g>'
                # Rising glow bars above tray
                '<rect class="dev-slot-1" x="45" y="42" width="14" height="24" rx="4" fill="#f87171"/>'
                '<rect class="dev-slot-2" x="77" y="30" width="14" height="36" rx="4" fill="#fb923c"/>'
                '<rect class="dev-slot-3" x="109" y="38" width="14" height="28" rx="4" fill="#facc15"/>'
                '<rect class="dev-slot-4" x="141" y="20" width="14" height="46" rx="4" fill="#38bdf8"/>'
                '<rect class="dev-slot-5" x="173" y="26" width="14" height="40" rx="4" fill="#818cf8"/>'
                '<rect class="dev-slot-6" x="205" y="14" width="14" height="52" rx="4" fill="#4ade80"/>'
                '</svg>'
                '</div>'
                '<div class="rotom-tab-curtain-lbl" style="color:#7dd3fc;">POKÉ-CENTER · STATISTIK</div>'
                '</div>'
            )
        else:
            _render_html(
                f'<div class="rotom-tab-curtain is-studio {anim_parity}" data-sw-seq="{sw_seq}">'
                '<div class="anim-stu-stage">'
                '<svg viewBox="0 0 260 176" width="286" height="194" fill="none">'
                # Authentic Rotom-Dex Red Chassis with Sliding Doors + Lightning Ears
                '<path d="M18 52 L4 34 L34 38 Z" fill="#d6362c" stroke="#450a0a" stroke-width="2.5"/>'
                '<path d="M242 52 L256 34 L226 38 Z" fill="#d6362c" stroke="#450a0a" stroke-width="2.5"/>'
                '<rect x="24" y="20" width="212" height="140" rx="28" fill="#d6362c" stroke="#450a0a" stroke-width="3.5"/>'
                '<rect x="44" y="42" width="172" height="96" rx="16" fill="#090b12" stroke="#450a0a" stroke-width="2.6"/>'
                # Authentic Rotom Eyes (white sclera, dark outline, bright blue oval iris + white specular + horizontal line)
                '<ellipse cx="102" cy="90" rx="20" ry="27" fill="#ffffff" stroke="#181213" stroke-width="3.2"/>'
                '<ellipse cx="102" cy="90" rx="11.5" ry="18" fill="#0ea5e9"/>'
                '<ellipse cx="102" cy="90" rx="8.5" ry="13.5" fill="#38bdf8"/>'
                '<line x1="90" y1="90" x2="114" y2="90" stroke="#0369a1" stroke-width="2.4"/>'
                '<ellipse cx="97.5" cy="80" rx="3.4" ry="5" fill="#ffffff" opacity="0.92"/>'
                '<ellipse cx="158" cy="90" rx="20" ry="27" fill="#ffffff" stroke="#181213" stroke-width="3.2"/>'
                '<ellipse cx="158" cy="90" rx="11.5" ry="18" fill="#0ea5e9"/>'
                '<ellipse cx="158" cy="90" rx="8.5" ry="13.5" fill="#38bdf8"/>'
                '<line x1="146" y1="90" x2="170" y2="90" stroke="#0369a1" stroke-width="2.4"/>'
                '<ellipse cx="153.5" cy="80" rx="3.4" ry="5" fill="#ffffff" opacity="0.92"/>'
                '<rect class="stu-door-l" x="44" y="42" width="86" height="96" rx="10" fill="#b91c1c" stroke="#450a0a" stroke-width="2.4"/>'
                '<rect class="stu-door-r" x="130" y="42" width="86" height="96" rx="10" fill="#b91c1c" stroke="#450a0a" stroke-width="2.4"/>'
                '<circle class="dev-led-1" cx="98" cy="149" r="4" fill="#fde047"/>'
                '<circle class="dev-led-2" cx="130" cy="149" r="4" fill="#38bdf8"/>'
                '<circle class="dev-led-3" cx="162" cy="149" r="4" fill="#4ade80"/>'
                '</svg>'
                '</div>'
                '<div class="rotom-tab-curtain-lbl" style="color:#fda4af;">ROTOM-STUDIO</div>'
                '</div>'
            )
    _render_html(f'<div class="rotom-tab-beam {anim_parity}"></div>')

    if active_nav == "dex":
        wishlist_ids = set(load_wishlist())
        flt_count = sum([
            1 if pf["forms"] != ["Basis"] else 0,
            1 if pf["regions"] else 0,
            1 if pf["types"] else 0,
            1 if pf["special"] != "Alle" else 0,
            1 if pf["game"] != "Alle" else 0,
            1 if pf["method"] != "Alle" else 0,
            1 if pf["sort"] != "Dex-Nr. (aufsteigend)" else 0,
        ])
        flt_btn_lbl = f":material/tune: {flt_count}" if flt_count > 0 else ":material/tune:"

        region_labels = [r if lang == "de" else REGION_LABELS_EN[r] for r in REGIONS_ORDER]
        region_rev = {lbl: reg for lbl, reg in zip(region_labels, REGIONS_ORDER)}
        type_labels = [t if lang == "de" else TYPE_DE_TO_EN[t] for t in ALL_TYPES_DE]
        type_rev = {lbl: t for lbl, t in zip(type_labels, ALL_TYPES_DE)}

        special_opts = [
            "Alle",
            "Sagenumwobene Pokémon",
            "Nur Legendäre",
            "Nur Mysteriöse",
            "Ultrabestien",
            "Paradox-Pokémon",
            "Baby-Pokémon",
        ]
        game_opts = ["Alle", "Mit Edition", "Ohne Edition (gefangene)"] + all_games
        method_opts = ["Alle", "Mit Methode", "Ohne Methode (gefangene)"] + all_methods
        sort_opts = [
            "Dex-Nr. (aufsteigend)",
            "Dex-Nr. (absteigend)",
            "Name (A–Z)",
            "Gefangen zuerst",
            "Offen zuerst",
        ]

        # Row 1: Live Search + Status + Shiny/Normal 3D Toggle + View Icons + Filter Toggle
        bar_c1, bar_c2, bar_c_sp, bar_c3, bar_c_flt = st.columns([1.28, 1.85, 0.96, 1.72, 0.68], gap="small", vertical_alignment="center")
        with bar_c1:
            search = st.text_input(
                "Suche",
                placeholder="",
                label_visibility="collapsed",
                key="flt_search",
            )
        with bar_c2:
            status_filter = st.segmented_control(
                "Status",
                options=["Alle", "Gefangen", "Offen", "Wunschliste"],
                default="Alle",
                label_visibility="collapsed",
                key="flt_status",
            ) or "Alle"
        with bar_c_sp:
            sprite_mode = st.segmented_control(
                "3D-Modus",
                options=["shiny", "normal"],
                default="shiny",
                format_func=lambda m: "Shiny" if m == "shiny" else "Normal",
                label_visibility="collapsed",
                key="dex_sprite_mode",
            ) or "shiny"
            prev_sp_mode = st.session_state.get("_prev_sprite_mode")
            if show_rotom_notes and prev_sp_mode is not None and prev_sp_mode != sprite_mode:
                sm_msg = sprite_mode_message(sprite_mode, lang=lang, last_msg=st.session_state.get("_rotom_last_msg", ""))
                if sm_msg:
                    _render_rotom_speech_bubble(sm_msg, delay_cls="elec-delay")
            st.session_state["_prev_sprite_mode"] = sprite_mode
        with bar_c3:
            view_icons = {
                "Karten": ":material/grid_view:",
                "Kompakt": ":material/apps:",
                "Boxen": ":material/inventory_2:",
                "Familien": ":material/account_tree:",
                "Vitrine": ":material/auto_awesome:",
                "Liste": ":material/view_list:",
                "Tabelle": ":material/table_chart:",
            }
            view_mode = st.segmented_control(
                "Ansicht",
                options=["Karten", "Kompakt", "Boxen", "Familien", "Vitrine", "Liste", "Tabelle"],
                default="Karten",
                format_func=lambda v: view_icons.get(v, v),
                label_visibility="collapsed",
                key="dex_view_mode",
            ) or "Karten"
        with bar_c_flt:
            _flt_lbl = f"Filter ({flt_count})" if flt_count > 0 else "Filter"
            show_filters = st.toggle(
                _flt_lbl,
                value=bool(st.session_state.get("_dex_filters_open", False)),
                key="_dex_filters_open",
            )

        # Row 2: Collapsible Horizontal Pill Filter Bar (keeps Living Dex calm by default!)
        sort_short_labels = {
            "Dex-Nr. (aufsteigend)": "↑ Nr.",
            "Dex-Nr. (absteigend)": "↓ Nr.",
            "Name (A–Z)": "↑ A–Z",
            "Gefangen zuerst": "★ Gefangen",
            "Offen zuerst": "○ Offen",
        }
        sort_by = pf["sort"] if pf["sort"] in sort_opts else "Dex-Nr. (aufsteigend)"
        sel_t1 = pf["types"][0] if pf["types"] and pf["types"][0] in type_labels else "Alle"
        sel_region_lbls = [r for r in pf["regions"] if r in region_labels]
        special_filter = pf["special"] if pf["special"] in special_opts else "Alle"
        form_categories = [f for f in pf["forms"] if f in ("Basis", "Regionalform", "Alternativform", "Mega / Gmax")]
        game_filter = pf["game"] if pf["game"] in game_opts else "Alle"
        method_filter = pf["method"] if pf["method"] in method_opts else "Alle"
        sel_type_lbls: list[str] = list(pf["types"])
        type_match_all = bool(pf.get("type_all", False))

        if show_filters:
            with st.container(key="datadex_filter_bar"):
                fc_sort, fc_type, fc_reg, fc_cat, fc_form, fc_game, fc_meth, fc_rst = st.columns(
                    [0.82, 1.15, 1.15, 1.05, 1.15, 1.05, 1.05, 0.38],
                    gap="small",
                    vertical_alignment="center",
                )
                with fc_sort:
                    sort_by = st.selectbox(
                        "Sortierung",
                        options=sort_opts,
                        index=sort_opts.index(sort_by),
                        format_func=lambda s: sort_short_labels.get(s, s),
                        label_visibility="collapsed",
                        key="flt_sort",
                    )
                with fc_type:
                    type1_opts = ["Alle"] + type_labels
                    sel_t1 = st.selectbox(
                        "Typ",
                        options=type1_opts,
                        index=type1_opts.index(sel_t1),
                        format_func=lambda x: ("Typ" if lang == "de" else "Type") if x == "Alle" else x,
                        label_visibility="collapsed",
                        key="flt_type1",
                    )
                with fc_reg:
                    sel_region_lbls = st.multiselect(
                        "Regionen",
                        options=region_labels,
                        default=sel_region_lbls,
                        placeholder="Regionen" if lang == "de" else "Regions",
                        label_visibility="collapsed",
                        key="flt_regions",
                    )
                with fc_cat:
                    special_filter = st.selectbox(
                        "Kategorie",
                        options=special_opts,
                        index=special_opts.index(special_filter),
                        format_func=lambda x: ("Kategorie" if lang == "de" else "Category") if x == "Alle" else x,
                        label_visibility="collapsed",
                        key="flt_special",
                    )
                with fc_form:
                    form_categories = st.multiselect(
                        "Formen",
                        options=["Basis", "Regionalform", "Alternativform", "Mega / Gmax"],
                        default=form_categories,
                        placeholder="Formen" if lang == "de" else "Forms",
                        label_visibility="collapsed",
                        key="flt_forms",
                    )
                with fc_game:
                    game_filter = st.selectbox(
                        "Edition",
                        options=game_opts,
                        index=game_opts.index(game_filter),
                        format_func=lambda x: ("Edition" if lang == "de" else "Game") if x == "Alle" else x,
                        label_visibility="collapsed",
                        key="flt_game",
                    )
                with fc_meth:
                    method_filter = st.selectbox(
                        "Methode",
                        options=method_opts,
                        index=method_opts.index(method_filter),
                        format_func=lambda x: ("Methode" if lang == "de" else "Method") if x == "Alle" else x,
                        label_visibility="collapsed",
                        key="flt_method",
                    )
                with fc_rst:
                    has_any_flt = bool(
                        form_categories != ["Basis"]
                        or sel_region_lbls
                        or sel_t1 != "Alle"
                        or special_filter != "Alle"
                        or game_filter != "Alle"
                        or method_filter != "Alle"
                        or sort_by != "Dex-Nr. (aufsteigend)"
                    )
                    st.button(
                        ":material/restart_alt:",
                        key="reset_datadex_flt",
                        type="primary" if has_any_flt else "secondary",
                        disabled=not has_any_flt,
                        width="stretch",
                        help="Alle Filter zurücksetzen" if lang == "de" else "Reset all filters",
                        on_click=_reset_all_filters,
                    )

            sel_type_lbls = []
            type_match_all = False
            if sel_t1 != "Alle":
                sel_type_lbls.append(sel_t1)
                dt_col, _dt_sp = st.columns([1.35, 4.65], vertical_alignment="center")
                with dt_col:
                    type2_opts = ["Alle"] + [t for t in type_labels if t != sel_t1]
                    cur_t2 = pf["types"][1] if len(pf["types"]) > 1 and pf["types"][1] in type2_opts else "Alle"
                    if "flt_type2" in st.session_state and st.session_state["flt_type2"] not in type2_opts:
                        st.session_state["flt_type2"] = "Alle"
                    sel_t2 = st.selectbox(
                        "2. Typ (Doppeltyp)",
                        options=type2_opts,
                        index=type2_opts.index(cur_t2),
                        format_func=lambda x: ("+ 2. Typ (Doppeltyp)" if lang == "de" else "+ 2nd Type (Dual)") if x == "Alle" else f"+ {x}",
                        label_visibility="collapsed",
                        key="flt_type2",
                    )
                if sel_t2 != "Alle":
                    sel_type_lbls.append(sel_t2)
                    type_match_all = True
            else:
                st.session_state.pop("flt_type2", None)

        pf["forms"] = list(form_categories)
        pf["regions"] = list(sel_region_lbls)
        pf["types"] = list(sel_type_lbls)
        pf["type_all"] = bool(type_match_all)
        pf["special"] = special_filter
        pf["game"] = game_filter
        pf["method"] = method_filter
        pf["sort"] = sort_by

        selected_regions = [region_rev[lbl] for lbl in sel_region_lbls if lbl in region_rev]
        selected_types_de = [type_rev[lbl] for lbl in sel_type_lbls if lbl in type_rev]

        filtered = _apply_filters(
            catalog,
            entries,
            search=search,
            status_filter=status_filter,
            form_categories=form_categories,
            regions=selected_regions,
            types_de=selected_types_de,
            type_match_all=type_match_all,
            special_filter=special_filter,
            game_filter=game_filter,
            method_filter=method_filter,
            sort_by=sort_by,
            lang=lang,
            wishlist_ids=wishlist_ids,
        )

        # Rotom comment when user enters a new search query (suppressed when Ditto takes over!)
        cur_search_clean = (search or "").strip()
        prev_search_clean = st.session_state.get("_prev_search_q", "")
        if show_rotom_notes and not rotom_msg and cur_search_clean and cur_search_clean != prev_search_clean and not any(k in cur_search_clean.lower() for k in ("ditto", "missingno", "platscher", "splash", "arceus")) and cur_search_clean != "0000":
            first_nm = _display_name(filtered[0], lang) if len(filtered) == 1 else ""
            s_msg = search_message(
                cur_search_clean,
                len(filtered),
                first_name=first_nm,
                lang=lang,
                last_msg=st.session_state.get("_rotom_last_msg", ""),
            )
            if s_msg:
                _render_rotom_speech_bubble(s_msg)
        st.session_state["_prev_search_q"] = cur_search_clean

        if view_mode == "Tabelle":
            _render_quick_table(filtered, progress, lang)
        else:
            # Always keep all non-search-filtered Pokémon in the DOM so 0ms live search
            # continues working cleanly even AFTER the user presses Enter!
            grid_items = _apply_filters(
                catalog,
                entries,
                search="",
                status_filter=status_filter,
                form_categories=form_categories,
                regions=selected_regions,
                types_de=selected_types_de,
                type_match_all=type_match_all,
                special_filter=special_filter,
                game_filter=game_filter,
                method_filter=method_filter,
                sort_by=sort_by,
                lang=lang,
                wishlist_ids=wishlist_ids,
            ) if cur_search_clean else filtered
            _render_fast_dex_section(
                grid_items,
                progress,
                lang,
                quick_game,
                quick_method,
                mode=view_mode,
                sort_by=sort_by,
                per_page=per_page_setting,
                show_rotom_notes=show_rotom_notes,
                wishlist_ids=wishlist_ids,
                sprite_mode=sprite_mode,
            )

    elif active_nav == "hunts":
        _render_hunts_tab(catalog, progress, lang, show_rotom_notes=show_rotom_notes)

    elif active_nav == "lexikon":
        lex_sub = st.segmented_control(
            "Lexikon-Bereich",
            options=["locations", "moves", "abilities", "items", "sandwiches", "dyna"],
            default="locations",
            format_func=lambda k: {
                "locations": "Fundorte",
                "moves": "Attacken",
                "abilities": "Fähigkeiten",
                "items": "Items",
                "sandwiches": "Sandwiches",
                "dyna": "Dyna-Riesennest",
            }.get(k, k),
            label_visibility="collapsed",
            key="lexikon_sub_tab",
        ) or "locations"
        st.markdown("<div style='height:0.25rem;'></div>", unsafe_allow_html=True)
        if lex_sub == "locations":
            _render_location_dex_tab(catalog, progress, lang)
        elif lex_sub == "moves":
            _render_moves_dex_tab(lang)
        elif lex_sub == "abilities":
            _render_abilities_dex_tab(catalog, progress, lang)
        elif lex_sub == "sandwiches":
            _render_sandwiches_dex_tab(lang)
        elif lex_sub == "dyna":
            _render_dyna_riesennest_tab(catalog, progress, lang)
        else:
            _render_items_dex_tab(lang)

    elif active_nav == "planner":
        _render_edition_planner_tab(catalog, progress, lang, show_rotom_notes=show_rotom_notes)

    elif active_nav == "studio":
        _render_rotom_studio_tab(catalog, progress, lang, active_skin_id, pinned_look, idle_freq, show_rotom_notes=show_rotom_notes)

    else:
        _render_analytics_tab(catalog, progress, lang)


if __name__ == "__main__":
    main()
