"""
Native `st.components.v2`-Komponente für die 3-Spalten-Kacheln im Tab "Hunts"
im Rotom-OS OLED-Hardware-Design passend zu den neuen Navigations-Pills.
"""

from __future__ import annotations

import hashlib
import html
from typing import Any

import streamlit as st

from dex.hunts import cumulative_shiny_prob
from dex.icons import shiny_icon_svg, type_icon_badge

HUNTS_CSS = """
:host {
    display: block;
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Inter", sans-serif;
    -webkit-font-smoothing: antialiased;
    color: #f2f3f5;
}
* {
    box-sizing: border-box;
    margin: 0;
    padding: 0;
}

.hunts-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 14px;
}
@media (max-width: 980px) {
    .hunts-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 640px) {
    .hunts-grid { grid-template-columns: 1fr; }
}

.hunt-card {
    position: relative;
    overflow: hidden;
    background: linear-gradient(180deg, #0e1118 0%, #080a0f 100%);
    border: 1px solid #1b1f2b;
    border-radius: 14px;
    padding: 13px 14px 12px;
    display: flex;
    flex-direction: column;
    box-shadow:
        inset 0 1px 0 rgba(255, 255, 255, 0.05),
        0 6px 20px rgba(0, 0, 0, 0.45);
    transition: border-color 0.16s ease, transform 0.16s ease, box-shadow 0.16s ease;
}
.hunt-card:hover {
    border-color: #2a3040;
    transform: translateY(-1px);
    box-shadow:
        inset 0 1px 0 rgba(255, 255, 255, 0.07),
        0 10px 26px rgba(0, 0, 0, 0.56);
}
.hunt-card.is-over-odds {
    background:
        radial-gradient(circle at 88% 12%, rgba(251, 191, 36, 0.10) 0%, transparent 55%),
        linear-gradient(180deg, #0e1118 0%, #080a0f 100%);
    border-color: rgba(251, 191, 36, 0.24);
}
.hunt-card.is-space-target {
    border-color: rgba(255, 255, 255, 0.16);
    background:
        radial-gradient(circle at 50% 0%, rgba(255, 255, 255, 0.045) 0%, transparent 52%),
        linear-gradient(180deg, #10131c 0%, #080a0f 100%);
}
.hunt-card.is-space-target.is-over-odds {
    background:
        radial-gradient(circle at 88% 12%, rgba(251, 191, 36, 0.11) 0%, transparent 55%),
        radial-gradient(circle at 50% 0%, rgba(255, 255, 255, 0.045) 0%, transparent 52%),
        linear-gradient(180deg, #10131c 0%, #080a0f 100%);
}
.hunt-card.is-space-target::before {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 2px;
    background: var(--hunt-accent, #e04237);
    opacity: 0.95;
    pointer-events: none;
}

/* Top Telemetry Header */
.hunt-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 8px;
}
.hunt-id-group {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-family: "SF Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 11px;
    font-weight: 600;
    color: #94a3b8;
    letter-spacing: 0.03em;
}
@keyframes status-pulse {
    0%, 100% { opacity: 1; transform: scale(1); }
    50% { opacity: 0.45; transform: scale(0.88); }
}
.status-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #34d399;
    box-shadow: 0 0 8px rgba(52, 211, 153, 0.55);
    display: inline-block;
    animation: status-pulse 2.2s infinite ease-in-out;
}
.status-dot.amber {
    background: #fbbf24;
    box-shadow: 0 0 8px rgba(251, 191, 36, 0.65);
}

.space-pill {
    appearance: none;
    position: relative;
    overflow: hidden;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 4px;
    height: 22px;
    padding: 0 7px;
    border-radius: 6px;
    font-family: "SF Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    cursor: pointer;
    background: #0c0e14;
    border: 1px solid #1c202c;
    color: #64748b;
    transition: background-color 0.14s ease, border-color 0.14s ease, color 0.14s ease;
}
.space-pill:hover {
    border-color: #2f3649;
    color: #e2e8f0;
    background: #141822;
}
.space-pill.active {
    background: linear-gradient(180deg, #1d212b 0%, #12151c 100%);
    border-color: rgba(255, 255, 255, 0.14);
    color: #f8fafc;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08), 0 2px 6px rgba(0, 0, 0, 0.45);
    padding: 0 8px 1px;
}
.space-pill.active::after {
    content: "";
    position: absolute;
    left: 6px;
    right: 6px;
    bottom: 0;
    height: 2px;
    border-radius: 2px 2px 0 0;
    background: var(--hunt-accent, #e04237);
}

/* Clickable Main Body */
.hunt-body-hit {
    cursor: pointer;
}

/* Hero Split */
.hunt-hero {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
}
.hunt-sprite-stage {
    width: 96px;
    height: 96px;
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: radial-gradient(circle at 50% 52%, rgba(255, 255, 255, 0.065) 0%, transparent 70%);
    flex-shrink: 0;
}
.hunt-sprite {
    width: 90px;
    height: 90px;
    object-fit: contain;
    transition: transform 0.16s ease;
}
.hunt-card:hover .hunt-sprite {
    transform: scale(1.06);
}
.hunt-telemetry {
    text-align: right;
    min-width: 0;
}
.hunt-counter {
    font-family: "SF Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    font-variant-numeric: tabular-nums;
    font-size: 30px;
    font-weight: 700;
    letter-spacing: -0.03em;
    color: #f8fafc;
    line-height: 1.02;
}
.hunt-counter-lbl {
    font-family: "SF Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 9.5px;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #64748b;
    margin-top: 3px;
}
.hunt-odds-pill {
    display: inline-flex;
    align-items: center;
    margin-top: 6px;
    padding: 2px 7px;
    border-radius: 6px;
    background: #12151e;
    border: 1px solid #222736;
    font-family: "SF Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 10.5px;
    font-weight: 600;
    color: #cbd5e1;
}

/* Identity Row */
.hunt-identity {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-top: 8px;
}
.hunt-name-wrap {
    min-width: 0;
    flex: 1;
}
.hunt-title {
    font-size: 15px;
    font-weight: 700;
    color: #f8fafc;
    line-height: 1.2;
    letter-spacing: -0.01em;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.hunt-form {
    font-size: 11px;
    color: #64748b;
    line-height: 1.2;
    margin-top: 1px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.hunt-types {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    flex-shrink: 0;
}

/* Hardware Meta Pills */
.hunt-chips {
    display: flex;
    align-items: center;
    gap: 5px;
    flex-wrap: wrap;
    margin-top: 8px;
}
.chip {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 2px 7px;
    border-radius: 6px;
    background: linear-gradient(180deg, #161922 0%, #10131b 100%);
    border: 1px solid #232735;
    font-size: 10.5px;
    font-weight: 500;
    color: #cbd5e1;
    white-space: nowrap;
    line-height: 1.35;
}
.chip-dot {
    width: 5px;
    height: 5px;
    border-radius: 50%;
    flex-shrink: 0;
}
.chip-dot.red { background: #ef4444; }
.chip-dot.cyan { background: #38bdf8; }
.chip-dot.gold { background: #fbbf24; }
.chip-dot.slate { background: #475569; }
.chip.over-odds {
    color: #fbbf24;
    border-color: rgba(251, 191, 36, 0.35);
    background: rgba(251, 191, 36, 0.09);
    font-family: "SF Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 0.05em;
}

/* Progress & Probability */
.hunt-progress {
    margin-top: 10px;
}
.prob-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 11px;
    font-variant-numeric: tabular-nums;
    margin-bottom: 5px;
}
.prob-ratio {
    font-family: "SF Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    font-weight: 600;
    color: #cbd5e1;
}
.prob-ratio.amber {
    color: #fbbf24;
}
.prob-chance {
    font-family: "SF Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 10.5px;
    color: #94a3b8;
}
.bar-track {
    width: 100%;
    height: 5px;
    background: #131620;
    border-radius: 999px;
    box-shadow: inset 0 1px 2px rgba(0, 0, 0, 0.65);
    overflow: hidden;
}
.bar-fill {
    height: 100%;
    background: linear-gradient(90deg, var(--hunt-accent, #e04237) 0%, #f59e0b 70%, #fbbf24 100%);
    border-radius: 999px;
    transition: width 0.22s ease;
}
.rotom-note {
    font-size: 10.5px;
    color: #fbbf24;
    margin-top: 6px;
    line-height: 1.3;
}

/* Tactile OLED Keycap Action Dock */
.btn-row-4 {
    display: grid;
    grid-template-columns: 1.35fr 1fr 1fr 0.85fr;
    gap: 6px;
    margin-top: 11px;
}
.btn-row-footer {
    display: flex;
    align-items: center;
    gap: 6px;
    margin-top: 6px;
}
.act-btn {
    appearance: none;
    position: relative;
    overflow: hidden;
    background: linear-gradient(180deg, #1a1e29 0%, #11141c 100%);
    border: 1px solid #262b3a;
    box-shadow:
        inset 0 1px 0 rgba(255, 255, 255, 0.07),
        0 1px 3px rgba(0, 0, 0, 0.40);
    color: #cbd5e1;
    border-radius: 8px;
    font-family: inherit;
    font-size: 12px;
    font-weight: 600;
    height: 31px;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 5px;
    transition: background 0.12s ease, border-color 0.12s ease, color 0.12s ease, transform 0.08s ease;
}
.act-btn:hover:not(:disabled) {
    background: linear-gradient(180deg, #232837 0%, #171b26 100%);
    border-color: #363d52;
    color: #ffffff;
}
.act-btn:active:not(:disabled) {
    transform: translateY(1px);
}
.act-btn:disabled {
    opacity: 0.35;
    cursor: default;
}
.act-btn.primary {
    color: #ffffff;
    border-color: rgba(255, 255, 255, 0.14);
}
.act-btn.primary::after {
    content: "";
    position: absolute;
    left: 10px;
    right: 10px;
    bottom: 0;
    height: 2px;
    border-radius: 2px 2px 0 0;
    background: var(--hunt-accent, #e04237);
}
.act-btn.muted {
    color: #94a3b8;
}
.act-btn.done {
    flex: 1;
    background: linear-gradient(180deg, #13221b 0%, #0d1712 100%);
    border-color: rgba(34, 197, 94, 0.34);
    color: #4ade80;
    font-size: 11.5px;
}
.act-btn.done:hover:not(:disabled) {
    background: linear-gradient(180deg, #193025 0%, #112019 100%);
    border-color: rgba(74, 222, 128, 0.52);
    color: #86efac;
}
.act-btn.cancel {
    width: 36px;
    flex-shrink: 0;
    background: #11131a;
    border-color: #202431;
    color: #64748b;
    font-size: 14px;
    font-weight: 500;
}
.act-btn.cancel:hover:not(:disabled) {
    background: rgba(220, 38, 38, 0.14);
    border-color: rgba(239, 68, 68, 0.42);
    color: #f87171;
}
"""

HUNTS_JS = """
export default function(component) {
    const { data, parentElement, setTriggerValue } = component;
    const root = parentElement.querySelector('#hunts-root');
    if (!root) return;

    if (data && typeof data.html === 'string' && root.dataset.hash !== data.hash) {
        root.innerHTML = data.html;
        root.dataset.hash = data.hash;
    }

    if (!root.dataset.bound) {
        root.dataset.bound = '1';
        root.addEventListener('click', (e) => {
            const btn = e.target.closest('[data-act]');
            if (!btn || btn.disabled) return;
            e.preventDefault();
            setTriggerValue('action', {
                act: btn.dataset.act,
                hid: btn.dataset.hid,
                eid: btn.dataset.eid || '',
                delta: btn.dataset.delta ? parseInt(btn.dataset.delta, 10) : 0,
                t: Date.now(),
            });
        });
    }
}
"""

_HUNTS_COMPONENT = st.components.v2.component(
    "shiny_active_hunts_grid",
    html='<div id="hunts-root"></div>',
    css=HUNTS_CSS,
    js=HUNTS_JS,
    isolate_styles=True,
)


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


def render_active_hunts_grid(
    active_hunts: list[dict[str, Any]],
    cat_by_id: dict[str, dict[str, Any]],
    *,
    lang: str,
    show_rotom_notes: bool = True,
    space_hunt_id: str = "",
    accent_color: str = "#e04237",
) -> dict[str, Any] | None:
    safe_accent = _esc(accent_color or "#e04237")
    cards: list[str] = [f'<div class="hunts-grid" style="--hunt-accent:{safe_accent};">']
    for hunt in active_hunts:
        hid = hunt["id"]
        eid = hunt["entry_id"]
        item = cat_by_id.get(eid)
        if item is None:
            continue
        name = item["name_de"] if lang == "de" else item["name_en"]
        form_lbl = item["form_name_de"] if lang == "de" else item["form_name_en"]
        enc = int(hunt.get("encounters", 0))
        odds = max(1, int(hunt.get("odds_denom", 4096)))
        prob = cumulative_shiny_prob(enc, odds)
        odds_ratio = enc / odds if odds > 0 else 0.0
        bar_pct = min(100.0, odds_ratio * 100.0)
        is_over = odds_ratio >= 1.0
        is_space = bool(space_hunt_id and hid == space_hunt_id)
        has_charm = bool(hunt.get("shiny_charm"))
        charm_lbl = ("Schillerpin" if lang == "de" else "Shiny Charm") if has_charm else ("Ohne Pin" if lang == "de" else "No Charm")

        card_cls = "hunt-card"
        if is_space:
            card_cls += " is-space-target"
        if is_over:
            card_cls += " is-over-odds"

        dot_cls = "status-dot amber" if is_over else "status-dot"
        ratio_cls = "prob-ratio amber" if is_over else "prob-ratio"
        space_title = (
            ("Aktiv für Leertaste (+1)" if lang == "de" else "Active Spacebar target (+1)")
            if is_space
            else ("Leertaste (+1) hierauf legen" if lang == "de" else "Assign Spacebar (+1) here")
        )
        space_pill_html = (
            f'<button type="button" class="space-pill active" data-act="focus_space" data-hid="{_esc(hid)}" title="{_esc(space_title)}">'
            f'␣ {"LEERTASTE" if lang == "de" else "SPACE"}</button>'
            if is_space
            else f'<button type="button" class="space-pill" data-act="focus_space" data-hid="{_esc(hid)}" title="{_esc(space_title)}">␣</button>'
        )

        types_de = item.get("types_de") or []
        types_lbl = types_de if lang == "de" else (item.get("types_en") or types_de)
        type_icons_html = "".join(
            type_icon_badge(td, tl, size=18) for td, tl in zip(types_de, types_lbl)
        )

        chips = []
        if hunt.get("method"):
            chips.append(f'<span class="chip"><span class="chip-dot red"></span>{_esc(hunt["method"])}</span>')
        if hunt.get("game"):
            chips.append(f'<span class="chip"><span class="chip-dot cyan"></span>{_esc(hunt["game"])}</span>')
        chips.append(
            f'<span class="chip"><span class="chip-dot {"gold" if has_charm else "slate"}"></span>{_esc(charm_lbl)}</span>'
        )
        if is_over:
            chips.append('<span class="chip over-odds">OVER ODDS</span>')

        fb_url = _esc(item["sprite_shiny_fallback"])
        dis_minus = " disabled" if enc <= 0 else ""

        t_done = "Gefangen & in Living Dex übernehmen" if lang == "de" else "Caught & add to Dex"
        t_det = "Normal vs. Shiny Ansicht & Details" if lang == "de" else "Normal vs. Shiny view & details"
        t_del = "Hunt abbrechen" if lang == "de" else "Cancel hunt"
        done_lbl = "✓ Shiny gefangen" if lang == "de" else "✓ Caught Shiny"
        cnt_lbl = "VERSUCHE" if lang == "de" else "ENCOUNTERS"
        form_html = f'<div class="hunt-form" title="{_esc(form_lbl)}">{_esc(form_lbl)}</div>' if form_lbl else ""

        over_odds_note = ""
        if show_rotom_notes and is_over:
            msg = "Bzzzt! Over Odds — gleich glitzert es!" if lang == "de" else "Bzzzt! Over odds — sparkle incoming!"
            over_odds_note = f'<div class="rotom-note">{msg}</div>'

        cards.append(
            f'<div class="{card_cls}">'
            f'<div class="hunt-header">'
            f'<span class="hunt-id-group"><span class="{dot_cls}"></span>#{item["dex_num"]:04d}{shiny_icon_svg(12, "#ffffff", "")}</span>'
            f'{space_pill_html}'
            f'</div>'
            f'<div class="hunt-body-hit" data-act="details" data-hid="{_esc(hid)}" data-eid="{_esc(eid)}" title="{_esc(t_det)}">'
            f'<div class="hunt-hero">'
            f'<div class="hunt-sprite-stage">'
            f'<img class="hunt-sprite" '
            f'src="{_esc(item["sprite_shiny"])}" onerror="this.onerror=null;this.src=\'{fb_url}\';" alt="{_esc(name)}" />'
            f'</div>'
            f'<div class="hunt-telemetry">'
            f'<div class="hunt-counter">{enc:,}</div>'
            f'<div class="hunt-counter-lbl">{cnt_lbl}</div>'
            f'<div class="hunt-odds-pill">1 : {odds:,}</div>'
            f'</div>'
            f'</div>'
            f'<div class="hunt-identity">'
            f'<div class="hunt-name-wrap">'
            f'<div class="hunt-title" title="{_esc(name)}">{_esc(name)}</div>'
            f'{form_html}'
            f'</div>'
            f'<div class="hunt-types">{type_icons_html}</div>'
            f'</div>'
            f'<div class="hunt-chips">{"".join(chips)}</div>'
            f'<div class="hunt-progress">'
            f'<div class="prob-row">'
            f'<span class="{ratio_cls}">{odds_ratio:.2f}× Odds</span>'
            f'<span class="prob-chance">{prob:.1f}% Chance</span>'
            f'</div>'
            f'<div class="bar-track"><div class="bar-fill" style="width:{bar_pct:.1f}%;"></div></div>'
            f'</div>'
            f'{over_odds_note}'
            f'</div>'
            f'<div class="btn-row-4">'
            f'<button type="button" class="act-btn primary" data-act="inc" data-hid="{_esc(hid)}" data-delta="1">+1</button>'
            f'<button type="button" class="act-btn" data-act="inc" data-hid="{_esc(hid)}" data-delta="5">+5</button>'
            f'<button type="button" class="act-btn" data-act="inc" data-hid="{_esc(hid)}" data-delta="10">+10</button>'
            f'<button type="button" class="act-btn muted" data-act="inc" data-hid="{_esc(hid)}" data-delta="-1"{dis_minus}>-1</button>'
            f'</div>'
            f'<div class="btn-row-footer">'
            f'<button type="button" class="act-btn done" data-act="done" data-hid="{_esc(hid)}" data-eid="{_esc(eid)}" title="{_esc(t_done)}">{done_lbl}</button>'
            f'<button type="button" class="act-btn cancel" data-act="delete" data-hid="{_esc(hid)}" title="{_esc(t_del)}">×</button>'
            f'</div>'
            f'</div>'
        )
    cards.append("</div>")

    full_html = "".join(cards)
    digest = hashlib.md5(full_html.encode("utf-8")).hexdigest()[:12]

    result = _HUNTS_COMPONENT(
        key="shiny_active_hunts_v2",
        data={"html": full_html, "hash": digest},
        on_action_change=lambda: None,
    )
    action = getattr(result, "action", None)
    if isinstance(action, dict) and action.get("hid"):
        return action
    return None
