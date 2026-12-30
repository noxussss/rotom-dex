"""
Saubere Fundort-Dex Split-Ansicht (`st.components.v2`):
Links die unverstellte offizielle In-Game-Map (ohne überlappende Pins, inkl. Zoom-Ansicht per Klick),
rechts eine schnelle, durchsuchbare Orts-Auswahl mit Live-Suche und Pokémon-Anzahl pro Ort.
"""

from __future__ import annotations

import base64
import functools
import hashlib
import html
from pathlib import Path
from typing import Any

import streamlit as st

from dex.storage import DATA_DIR

MAPS_DIR = DATA_DIR / "maps"

MAP_IMAGE_FILES: dict[str, str] = {
    "sv_paldea": "sv_paldea.jpg",
    "sv_kitakami": "sv_kitakami.jpg",
    "sv_blueberry": "sv_terarium.jpg",
    "pla_obsidian": "pla_obsidian.jpg",
    "pla_crimson": "pla_crimson.jpg",
    "pla_cobalt": "pla_cobalt.jpg",
    "pla_coronet": "pla_coronet.jpg",
    "pla_alabaster": "pla_alabaster.jpg",
    "swsh_galar": "swsh_galar.jpg",
    "swsh_ioa": "swsh_ioa.jpg",
    "swsh_ct": "swsh_ct.jpg",
    "bdsp_sinnoh": "bdsp_sinnoh.jpg",
    "bdsp_underground": "bdsp_underground.jpg",
    "lgpe_kanto": "lgpe_kanto.jpg",
    "frlg_kanto": "frlg_kanto.png",
    "frlg_sevii": "frlg_sevii.jpg",
    "za_lumiose": "za_lumiose.jpg",
    "za_hyperspace": "za_hyperspace.jpg",
}

TALL_SCROLL_MAPS = {"swsh_galar"}
PIXEL_ART_MAPS = {"frlg_kanto"}


@functools.lru_cache(maxsize=32)
def _load_map_data_uri(map_id: str) -> str:
    fname = MAP_IMAGE_FILES.get(map_id)
    if not fname:
        return ""
    path: Path = MAPS_DIR / fname
    if not path.exists():
        return ""
    raw = path.read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64,{b64}"


SPLIT_CSS = """
:host {
    display: block;
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Inter", sans-serif;
    -webkit-font-smoothing: antialiased;
}
* { box-sizing: border-box; margin: 0; padding: 0; }

.split-shell {
    display: grid;
    grid-template-columns: minmax(0, 1.38fr) minmax(260px, 1fr);
    gap: 12px;
    align-items: stretch;
}
@media (max-width: 820px) {
    .split-shell {
        grid-template-columns: 1fr;
    }
}

.map-panel {
    background: #06070a;
    border: 1px solid #1b1e26;
    border-radius: 16px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.5);
}
.map-viewport {
    flex: 1;
    display: flex;
    justify-content: center;
    align-items: center;
    background: radial-gradient(circle at 50% 50%, #0e1118 0%, #050608 100%);
    padding: 8px;
    min-height: 360px;
}
.map-viewport.is-tall {
    align-items: flex-start;
    max-height: 460px;
    overflow-y: auto;
    scrollbar-width: thin;
    scrollbar-color: rgba(255,255,255,0.22) transparent;
}
.map-img {
    display: block;
    width: auto;
    height: auto;
    max-width: 100%;
    max-height: 440px;
    border-radius: 10px;
    box-shadow: 0 0 0 1px rgba(255, 255, 255, 0.08);
    user-select: none;
    -webkit-user-drag: none;
}
.map-viewport.is-tall .map-img {
    max-height: none;
    width: min(100%, 420px);
}
.map-img.is-pixel {
    image-rendering: pixelated;
    image-rendering: crisp-edges;
}

.map-hud {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 7px 14px;
    background: #08090d;
    border-top: 1px solid #161922;
    font-family: "SF Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 10px;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #94a3b8;
}
.map-hud-dot {
    display: inline-block;
    width: 7px;
    height: 7px;
    border-radius: 50%;
    margin-right: 7px;
    vertical-align: middle;
}

.loc-panel {
    background: #08090d;
    border: 1px solid #1b1e26;
    border-radius: 16px;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    max-height: 492px;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.45);
}
.loc-panel-head {
    padding: 10px 12px 9px;
    border-bottom: 1px solid #161922;
    background: #0a0b10;
}
.loc-panel-title-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
}
.loc-panel-title {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.07em;
    text-transform: uppercase;
    color: #94a3b8;
}
.loc-panel-count {
    font-family: "SF Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 10.5px;
    color: #64748b;
}
.loc-search {
    width: 100%;
    background: #050609;
    border: 1px solid #222632;
    border-radius: 9px;
    padding: 6px 10px;
    color: #f1f5f9;
    font-family: inherit;
    font-size: 12.5px;
    outline: none;
    transition: border-color 0.14s ease;
}
.loc-search::placeholder {
    color: #565b68;
}
.loc-search:focus {
    border-color: var(--panel-accent, #38bdf8);
}

.loc-list {
    flex: 1;
    overflow-y: auto;
    padding: 8px;
    display: flex;
    flex-direction: column;
    gap: 5px;
    scrollbar-width: thin;
    scrollbar-color: rgba(255,255,255,0.18) transparent;
}
.loc-item {
    appearance: none;
    width: 100%;
    text-align: left;
    background: #0c0e14;
    border: 1px solid #181c26;
    border-radius: 10px;
    padding: 8px 11px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    cursor: pointer;
    color: #e2e8f0;
    font-family: inherit;
    transition: background 0.12s ease, border-color 0.12s ease, transform 0.12s ease;
}
.loc-item:hover {
    background: #121621;
    border-color: rgba(255, 255, 255, 0.22);
    transform: translateX(2px);
}
.loc-item.is-active {
    background: linear-gradient(90deg, rgba(251, 191, 36, 0.14) 0%, #0e1018 85%);
    border-color: rgba(251, 191, 36, 0.65);
    color: #fde68a;
}
.loc-item-name {
    font-size: 12.5px;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.loc-item-meta {
    font-family: "SF Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 10.5px;
    color: #64748b;
    flex-shrink: 0;
}
.loc-item.is-active .loc-item-meta {
    color: #fbbf24;
    font-weight: 600;
}
.loc-item.is-hidden {
    display: none;
}
"""

SPLIT_JS = """
export default function(component) {
    const { data, parentElement, setTriggerValue } = component;
    const root = parentElement.querySelector('#map-root');
    if (!root) return;

    if (data && typeof data.html === 'string' && root.dataset.hash !== data.hash) {
        const prevSearch = root.querySelector('#loc-search-inp')?.value || '';
        root.innerHTML = data.html;
        root.dataset.hash = data.hash;
        const inp = root.querySelector('#loc-search-inp');
        if (inp && prevSearch) {
            inp.value = prevSearch;
            filterList(root, prevSearch);
        }
    }

    function filterList(container, q) {
        const clean = (q || '').trim().toLowerCase();
        const items = container.querySelectorAll('.loc-item');
        items.forEach((el) => {
            const hay = el.getAttribute('data-hay') || '';
            if (!clean || hay.includes(clean)) {
                el.classList.remove('is-hidden');
            } else {
                el.classList.add('is-hidden');
            }
        });
    }

    if (!root.dataset.bound) {
        root.dataset.bound = '1';
        root.addEventListener('click', (e) => {
            const btn = e.target.closest('[data-loc-id]');
            if (!btn) return;
            e.preventDefault();
            setTriggerValue('selected', {
                id: btn.getAttribute('data-loc-id'),
                t: Date.now(),
            });
        });
        root.addEventListener('input', (e) => {
            if (e.target && e.target.id === 'loc-search-inp') {
                filterList(root, e.target.value);
            }
        });
    }
}
"""

_MAP_COMPONENT = st.components.v2.component(
    "rotom_interactive_map",
    html='<div id="map-root"></div>',
    css=SPLIT_CSS,
    js=SPLIT_JS,
    isolate_styles=True,
)


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


def render_interactive_region_map(
    *,
    map_id: str,
    map_title: str,
    accent: str,
    locations: list[tuple[str, str, str]],
    selected_id: str,
) -> dict[str, Any] | None:
    """
    Rendert eine saubere Split-Ansicht:
    - Links: echte offizielle In-Game-Map ohne störende/ungenaue Pins.
    - Rechts: durchsuchbare Liste aller Orte dieser Karte (`locations`: [(id, label, meta_txt)]).
    """
    img_uri = _load_map_data_uri(map_id)
    is_tall = map_id in TALL_SCROLL_MAPS
    is_pixel = map_id in PIXEL_ART_MAPS
    vp_cls = "map-viewport is-tall" if is_tall else "map-viewport"
    img_cls = "map-img is-pixel" if is_pixel else "map-img"
    hud_hint = "SCROLLBAR" if is_tall else "IN-GAME KARTE"

    item_parts: list[str] = []
    for lid, lbl, meta in locations:
        is_act = lid == selected_id
        cls = "loc-item is-active" if is_act else "loc-item"
        hay = _esc(f"{lbl.lower()} {lid.lower()}")
        meta_html = f'<span class="loc-item-meta">{_esc(meta)}</span>' if meta else ""
        item_parts.append(
            f'<button type="button" class="{cls}" data-loc-id="{_esc(lid)}" data-hay="{hay}">'
            f'<span class="loc-item-name">{_esc(lbl)}</span>'
            f'{meta_html}'
            f'</button>'
        )

    split_html = (
        f'<div class="split-shell" style="--panel-accent:{_esc(accent)};">'
        '<div class="map-panel">'
        f'<div class="{vp_cls}">'
        f'<img class="{img_cls}" src="{img_uri}" alt="{_esc(map_title)}" />'
        '</div>'
        '<div class="map-hud">'
        f'<span><span class="map-hud-dot" style="background:{_esc(accent)};"></span>{_esc(map_title)}</span>'
        f'<span>{hud_hint}</span>'
        '</div>'
        '</div>'
        '<div class="loc-panel">'
        '<div class="loc-panel-head">'
        '<div class="loc-panel-title-row">'
        '<span class="loc-panel-title">Orte dieser Karte</span>'
        f'<span class="loc-panel-count">{len(locations)} Gebiete</span>'
        '</div>'
        '<input id="loc-search-inp" class="loc-search" type="text" placeholder="Ort filtern (z. B. Ewigwald, Route 209)…" autocomplete="off" />'
        '</div>'
        f'<div class="loc-list">{"".join(item_parts)}</div>'
        '</div>'
        '</div>'
    )
    digest = hashlib.md5(split_html.encode("utf-8")).hexdigest()[:12]
    res = _MAP_COMPONENT(
        key="rotom_location_map_widget",
        data={"html": split_html, "hash": digest},
        on_selected_change=lambda: None,
    )
    sel = getattr(res, "selected", None)
    if isinstance(sel, dict) and sel.get("id"):
        return sel
    return None
