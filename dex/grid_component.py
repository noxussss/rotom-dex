"""
Hochperformante native HTML/CSS-Grid & Listen-Komponente via `st.components.v2`
für ruckelfreies 60/120fps Scrollen über alle 1.025+ Pokémon auf einer Seite.
"""

from __future__ import annotations

import hashlib
import html
from typing import Any

import streamlit as st

from dex.icons import shiny_icon_svg, type_icon_badge
from dex.rotom_speech import REGION_QUIPS_DE
from dex.storage import TYPE_COLORS

COMPONENT_CSS = """
:host {
    display: block;
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Inter", sans-serif;
    -webkit-font-smoothing: antialiased;
    color: #f5f2f3;
}
* {
    box-sizing: border-box;
    margin: 0;
    padding: 0;
}

/* Region Quick-Jump Bar */
.jump-bar {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
    padding: 10px 0 10px;
}
.jump-bar a {
    font-family: "SF Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 10.5px;
    font-weight: 600;
    color: #94a3b8;
    text-decoration: none;
    padding: 3px 9px;
    border-radius: 7px;
    background: linear-gradient(180deg, #161922 0%, #10131b 100%);
    border: 1px solid #222736;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.05);
    cursor: pointer;
    transition: color 0.14s ease, border-color 0.14s ease, background 0.14s ease;
}
.jump-bar a:hover {
    color: #f8fafc;
    border-color: #353c52;
    background: linear-gradient(180deg, #1f2433 0%, #151924 100%);
}

/* Region Section Divider */
.region-divider {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 12px 0 7px 11px;
    margin: 12px 0 10px;
    border-bottom: 1px solid #1a1e2a;
    border-left: 2px solid #e04237;
}
.region-divider:first-of-type {
    margin-top: 2px;
}
.region-name {
    font-size: 11.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #f8fafc;
}
.region-stat {
    font-size: 10.5px;
    font-family: "SF Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    font-variant-numeric: tabular-nums;
    color: #94a3b8;
    background: #12151e;
    border: 1px solid #222736;
    border-radius: 6px;
    padding: 2px 8px;
}
.region-stat strong {
    color: #fbbf24;
    font-weight: 700;
}

/* Responsive CSS Grids */
.dex-grid {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 11px;
}
.dex-grid.compact {
    grid-template-columns: repeat(8, minmax(0, 1fr));
    gap: 7px;
}
@media (max-width: 1100px) {
    .dex-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); }
    .dex-grid.compact { grid-template-columns: repeat(6, minmax(0, 1fr)); }
}
@media (max-width: 780px) {
    .dex-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .dex-grid.compact { grid-template-columns: repeat(4, minmax(0, 1fr)); }
}

/* OLED Hardware Gallery Cards */
.card {
    background: linear-gradient(180deg, #0e1118 0%, #080a0f 100%);
    border: 1px solid #1b1f2b;
    border-radius: 13px;
    padding: 9px 9px 9px;
    display: flex;
    flex-direction: column;
    content-visibility: auto;
    contain: layout style paint;
    contain-intrinsic-size: 190px 268px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.04);
    transition: border-color 0.14s ease, transform 0.14s ease, box-shadow 0.14s ease;
}
.card:hover {
    border-color: #2b3246;
    transform: translateY(-1px);
    box-shadow:
        inset 0 1px 0 rgba(255, 255, 255, 0.07),
        0 8px 20px rgba(0, 0, 0, 0.48);
}
.card.caught {
    background:
        radial-gradient(circle at 50% 34%, rgba(255, 255, 255, 0.09) 0%, transparent 66%),
        linear-gradient(180deg, #10141d 0%, #080a0f 100%);
    border-color: rgba(255, 255, 255, 0.16);
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.10);
}
.card.caught:hover {
    border-color: rgba(255, 255, 255, 0.26);
    box-shadow:
        inset 0 1px 0 rgba(255, 255, 255, 0.12),
        0 10px 24px rgba(0, 0, 0, 0.54);
}

.card-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 2px;
}
.dex-num {
    font-family: "SF Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    font-variant-numeric: tabular-nums;
    font-size: 10.5px;
    color: #64748b;
    font-weight: 600;
}
.status-lbl {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-size: 10.5px;
    font-weight: 600;
    color: #64748b;
}
.status-lbl.caught { color: #fbbf24; }
.dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    display: inline-block;
    flex-shrink: 0;
}
.dot.amber { background: #fbbf24; }
.dot.muted { background: #334155; }

.sprite-hit {
    display: flex;
    justify-content: center;
    align-items: center;
    height: 126px;
    margin: 2px 0 4px;
    border-radius: 10px;
    background: radial-gradient(circle at 50% 52%, rgba(255, 255, 255, 0.045) 0%, transparent 72%);
    cursor: pointer;
}
.sprite {
    width: 120px;
    height: 120px;
    object-fit: contain;
    transition: opacity 0.14s ease, filter 0.14s ease, transform 0.14s ease;
}
.card.missing .sprite {
    filter: grayscale(92%) brightness(0.58);
    opacity: 0.45;
}
.card:hover .sprite {
    filter: none;
    opacity: 1;
    transform: scale(1.05);
}

.name {
    font-size: 14px;
    font-weight: 700;
    color: #f8fafc;
    text-align: center;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    line-height: 1.25;
    cursor: pointer;
}
.sub {
    font-size: 10.5px;
    color: #64748b;
    text-align: center;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    min-height: 13px;
    margin-top: 1px;
}
.types {
    display: flex;
    justify-content: center;
    gap: 4px;
    flex-wrap: wrap;
    margin-top: 5px;
}
.type-pill {
    font-size: 10.5px;
    font-weight: 600;
    padding: 1px 7px;
    border-radius: 6px;
    background: linear-gradient(180deg, #161922 0%, #10131b 100%);
    border: 1px solid #232735;
    color: #94a3b8;
}
.meta {
    display: flex;
    justify-content: center;
    gap: 4px;
    flex-wrap: wrap;
    margin-top: 5px;
    min-height: 18px;
}
.chip {
    font-size: 10px;
    font-weight: 600;
    padding: 1px 6px;
    border-radius: 6px;
    background: linear-gradient(180deg, #161922 0%, #10131b 100%);
    border: 1px solid #232735;
    color: #cbd5e1;
    max-width: 100%;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}
.chip.method {
    background: linear-gradient(180deg, rgba(220, 38, 38, 0.16) 0%, rgba(16, 19, 27, 0.92) 100%);
    border-color: rgba(239, 68, 68, 0.38);
    color: #fca5a5;
}
.chip.game {
    background: linear-gradient(180deg, rgba(22, 163, 74, 0.15) 0%, rgba(16, 19, 27, 0.92) 100%);
    border-color: rgba(34, 197, 94, 0.34);
    color: #4ade80;
}
.chip.leg {
    background: linear-gradient(180deg, rgba(245, 158, 11, 0.14) 0%, rgba(16, 19, 27, 0.92) 100%);
    border-color: rgba(251, 191, 36, 0.36);
    color: #fbbf24;
}
.chip.myth {
    background: linear-gradient(180deg, rgba(139, 92, 246, 0.16) 0%, rgba(16, 19, 27, 0.92) 100%);
    border-color: rgba(167, 139, 250, 0.36);
    color: #c4b5fd;
}

.actions {
    display: grid;
    grid-template-columns: 1fr;
    gap: 5px;
    margin-top: 7px;
}
.act-btn {
    appearance: none;
    position: relative;
    overflow: hidden;
    background: linear-gradient(180deg, #1a1e29 0%, #11141c 100%);
    border: 1px solid #262b3a;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.06);
    color: #cbd5e1;
    border-radius: 8px;
    font-family: inherit;
    font-size: 11.5px;
    font-weight: 600;
    height: 28px;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    transition: background 0.12s ease, color 0.12s ease, border-color 0.12s ease;
}
.act-btn:hover {
    background: linear-gradient(180deg, #232837 0%, #171b26 100%);
    border-color: #363d52;
    color: #ffffff;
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
    background: #e04237;
}
.act-btn.primary:hover {
    background: linear-gradient(180deg, #262c3c 0%, #181c28 100%);
    border-color: rgba(255, 255, 255, 0.22);
}

/* Compact Mode (8 Columns) */
.card.compact {
    padding: 5px 5px 6px;
    border-radius: 10px;
    contain-intrinsic-size: 120px 170px;
}
.card.compact .card-top { padding: 0 2px; }
.card.compact .dex-num { font-size: 10px; }
.card.compact .sprite-hit { height: 82px; margin: 1px 0 2px; border-radius: 8px; }
.card.compact .sprite { width: 78px; height: 78px; }
.card.compact .name { font-size: 11.5px; }
.card.compact .sub { font-size: 9.5px; min-height: 11px; }
.card.compact .actions { margin-top: 5px; gap: 4px; }
.card.compact .act-btn { height: 24px; font-size: 11px; border-radius: 7px; }

/* OLED Hardware List Mode */
.list-header {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 6px 12px 7px;
    border-bottom: 1px solid #1a1e2a;
    font-family: "SF Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 10px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    color: #64748b;
}
.list-wrap {
    display: flex;
    flex-direction: column;
    gap: 5px;
    margin-top: 4px;
}
.list-row {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 6px 12px;
    background: linear-gradient(180deg, #0e1118 0%, #080a0f 100%);
    border: 1px solid #191d28;
    border-radius: 10px;
    content-visibility: auto;
    contain: layout style paint;
    contain-intrinsic-size: 900px 58px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.03);
    transition: border-color 0.13s ease, background 0.13s ease;
}
.list-row:hover {
    border-color: #282f42;
    background: linear-gradient(180deg, #131722 0%, #0b0d14 100%);
}
.list-row.caught {
    background:
        linear-gradient(90deg, rgba(255, 255, 255, 0.055) 0%, transparent 32%),
        linear-gradient(180deg, #10141d 0%, #080a0f 100%);
    border-color: rgba(255, 255, 255, 0.14);
}
.list-row.caught:hover {
    border-color: rgba(255, 255, 255, 0.24);
}
.list-sprite {
    width: 44px;
    height: 44px;
    object-fit: contain;
    flex-shrink: 0;
    cursor: pointer;
    border-radius: 8px;
    background: radial-gradient(circle at 50% 50%, rgba(255, 255, 255, 0.055) 0%, transparent 72%);
}
.list-row.missing .list-sprite {
    filter: grayscale(92%) brightness(0.58);
    opacity: 0.45;
}
.list-row:hover .list-sprite { filter: none; opacity: 1; }
.list-num {
    font-family: "SF Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    font-variant-numeric: tabular-nums;
    font-size: 11px;
    font-weight: 600;
    color: #64748b;
    width: 44px;
    flex-shrink: 0;
}
.list-title {
    min-width: 155px;
    max-width: 240px;
    flex-shrink: 0;
    cursor: pointer;
}
.list-name {
    font-size: 13.5px;
    font-weight: 700;
    color: #f8fafc;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.list-sub {
    font-size: 10.5px;
    color: #64748b;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.list-region {
    font-size: 11.5px;
    color: #94a3b8;
    width: 72px;
    flex-shrink: 0;
}
.list-types {
    display: flex;
    align-items: center;
    gap: 4px;
    min-width: 115px;
    flex-shrink: 0;
}
.list-meta {
    display: flex;
    align-items: center;
    gap: 5px;
    flex-wrap: wrap;
    justify-content: flex-end;
    margin-left: auto;
}
.list-actions {
    display: flex;
    align-items: center;
    gap: 5px;
    flex-shrink: 0;
    margin-left: 6px;
}
.list-actions .act-btn {
    width: 34px;
    height: 26px;
}

/* ==========================================================================
   1. Pokémon HOME Box-Ansicht (Kompakte 6x5 = 30er Boxen, 2 nebeneinander)
   ========================================================================== */
.boxes-wrap {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 12px;
}
@media (max-width: 980px) {
    .boxes-wrap { grid-template-columns: 1fr; }
}
.home-box {
    position: relative;
    background: linear-gradient(180deg, #0e1118 0%, #080a0f 100%);
    border: 1px solid #1b1f2b;
    border-radius: 14px;
    overflow: hidden;
    content-visibility: auto;
    contain: layout style paint;
    contain-intrinsic-size: 520px 360px;
    box-shadow:
        inset 0 1px 0 rgba(255, 255, 255, 0.05),
        0 6px 18px rgba(0, 0, 0, 0.40);
}
.home-box.is-complete {
    border-color: rgba(251, 191, 36, 0.38);
    box-shadow:
        inset 0 1px 0 rgba(255, 255, 255, 0.06),
        0 6px 20px rgba(251, 191, 36, 0.08);
}
.home-box.is-complete::before {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 2px;
    background: #fbbf24;
    z-index: 2;
}
.home-box-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 8px 12px;
    background: linear-gradient(90deg, rgba(56, 189, 248, 0.08) 0%, #0c0f16 62%);
    border-bottom: 1px solid #181c27;
}
.home-box.is-complete .home-box-head {
    background: linear-gradient(90deg, rgba(251, 191, 36, 0.13) 0%, #0c0f16 62%);
}
.home-box-title {
    display: flex;
    align-items: baseline;
    gap: 7px;
}
.home-box-num {
    font-family: "SF Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 0.08em;
    color: #f8fafc;
}
.home-box-range {
    font-family: "SF Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 10px;
    color: #64748b;
}
.home-box-stat {
    display: flex;
    align-items: center;
    gap: 7px;
    font-family: "SF Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 10.5px;
    color: #cbd5e1;
}
.home-box-bar {
    width: 60px;
    height: 5px;
    background: #131620;
    border-radius: 999px;
    box-shadow: inset 0 1px 2px rgba(0, 0, 0, 0.65);
    overflow: hidden;
}
.home-box-bar-fill {
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, #38bdf8, #4ade80);
}
.home-box.is-complete .home-box-bar-fill {
    background: linear-gradient(90deg, #f59e0b, #fde047);
}
.home-box-grid {
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr));
    gap: 4px;
    padding: 7px;
}
@media (max-width: 640px) {
    .home-box-grid { grid-template-columns: repeat(5, minmax(0, 1fr)); }
}
.box-slot {
    position: relative;
    background: #0c0f16;
    border: 1px solid #181c27;
    border-radius: 8px;
    padding: 3px 3px 4px;
    display: flex;
    flex-direction: column;
    align-items: center;
    transition: border-color 0.12s ease, background 0.12s ease;
}
.box-slot:hover {
    border-color: #2b3246;
    background: #121621;
}
.box-slot.caught {
    background: radial-gradient(circle at 50% 35%, rgba(255, 255, 255, 0.065) 0%, #0c0f16 74%);
    border-color: rgba(255, 255, 255, 0.14);
}
.box-slot-top {
    width: 100%;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-family: "SF Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 8.5px;
    color: #64748b;
    padding: 0 1px;
}
.box-slot-img {
    width: 48px;
    height: 48px;
    object-fit: contain;
    cursor: pointer;
    margin: 1px 0;
}
.box-slot.missing .box-slot-img {
    filter: grayscale(92%) brightness(0.55);
    opacity: 0.42;
}
.box-slot:hover .box-slot-img {
    filter: none;
    opacity: 1;
}
.box-slot-name {
    font-size: 9.5px;
    font-weight: 600;
    color: #e2e8f0;
    max-width: 100%;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    cursor: pointer;
}
.box-slot-tog {
    position: absolute;
    right: 2px;
    bottom: 2px;
    width: 18px;
    height: 18px;
    border-radius: 5px;
    border: 1px solid #262b3a;
    background: linear-gradient(180deg, #1a1e29 0%, #11141c 100%);
    color: #cbd5e1;
    font-size: 10px;
    font-weight: 700;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    opacity: 0;
    transition: opacity 0.12s ease, border-color 0.12s ease;
}
.box-slot:hover .box-slot-tog { opacity: 1; }
.box-slot-tog.primary {
    border-color: rgba(239, 68, 68, 0.5);
    color: #fca5a5;
}

/* ==========================================================================
   2. Entwicklungsreihen-Ansicht (Familien-Zeilen)
   ========================================================================== */
.fam-wrap {
    display: flex;
    flex-direction: column;
    gap: 11px;
}
.fam-card {
    position: relative;
    overflow: hidden;
    background: linear-gradient(180deg, #0e1118 0%, #080a0f 100%);
    border: 1px solid #1b1f2b;
    border-radius: 14px;
    padding: 11px 14px 12px;
    content-visibility: auto;
    contain: layout style paint;
    contain-intrinsic-size: 960px 155px;
    box-shadow:
        inset 0 1px 0 rgba(255, 255, 255, 0.05),
        0 4px 16px rgba(0, 0, 0, 0.38);
}
.fam-card.is-complete {
    border-color: rgba(251, 191, 36, 0.36);
}
.fam-card.is-complete::before {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 2px;
    background: #fbbf24;
}
.fam-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-bottom: 10px;
}
.fam-title {
    font-size: 13px;
    font-weight: 700;
    color: #f8fafc;
    letter-spacing: 0.01em;
}
.fam-stat {
    font-family: "SF Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 10.5px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 6px;
    background: #12151e;
    border: 1px solid #222736;
    color: #94a3b8;
}
.fam-card.is-complete .fam-stat {
    background: rgba(251, 191, 36, 0.12);
    border-color: rgba(251, 191, 36, 0.38);
    color: #fde68a;
}
.fam-row {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
}
.fam-arrow {
    color: #475569;
    font-size: 16px;
    font-weight: 700;
    padding: 0 2px;
}
.fam-member {
    display: flex;
    align-items: center;
    gap: 9px;
    background: linear-gradient(180deg, #131722 0%, #0c0e15 100%);
    border: 1px solid #202534;
    border-radius: 11px;
    padding: 7px 10px 7px 8px;
    min-width: 178px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.04);
    transition: border-color 0.13s ease, transform 0.13s ease;
}
.fam-member:hover {
    border-color: #30384e;
    transform: translateY(-1px);
}
.fam-member.caught {
    background:
        linear-gradient(135deg, rgba(255, 255, 255, 0.06) 0%, transparent 66%),
        linear-gradient(180deg, #141925 0%, #0c0e15 100%);
    border-color: rgba(255, 255, 255, 0.18);
}
.fam-sprite {
    width: 66px;
    height: 66px;
    object-fit: contain;
    cursor: pointer;
    flex-shrink: 0;
    border-radius: 10px;
    background: radial-gradient(circle at 50% 50%, rgba(255, 255, 255, 0.05) 0%, transparent 72%);
}
.fam-member.missing .fam-sprite {
    filter: grayscale(92%) brightness(0.55);
    opacity: 0.44;
}
.fam-member:hover .fam-sprite { filter: none; opacity: 1; }
.fam-info {
    min-width: 0;
    flex: 1;
}
.fam-name-row {
    display: flex;
    align-items: center;
    gap: 5px;
}
.fam-name {
    font-size: 13px;
    font-weight: 700;
    color: #f8fafc;
    cursor: pointer;
    white-space: nowrap;
}
.fam-num {
    font-family: "SF Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 10px;
    color: #64748b;
}
.fam-types {
    display: flex;
    align-items: center;
    gap: 4px;
    margin-top: 5px;
}

/* ==========================================================================
   3. Vitrine / Trophäen-Schaukasten (3 pro Zeile)
   ========================================================================== */
.vitrine-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 14px;
}
@media (max-width: 980px) {
    .vitrine-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 640px) {
    .vitrine-grid { grid-template-columns: 1fr; }
}
.vitrine-card {
    position: relative;
    overflow: hidden;
    background:
        radial-gradient(circle at 50% 24%, rgba(255, 255, 255, 0.065) 0%, transparent 64%),
        linear-gradient(180deg, #0f131c 0%, #080a0f 100%);
    border: 1px solid #1c2130;
    border-radius: 16px;
    padding: 14px 16px 13px;
    display: flex;
    flex-direction: column;
    align-items: center;
    content-visibility: auto;
    contain: layout style paint;
    contain-intrinsic-size: 360px 320px;
    box-shadow:
        inset 0 1px 0 rgba(255, 255, 255, 0.06),
        0 8px 24px rgba(0, 0, 0, 0.48);
    transition: border-color 0.14s ease, transform 0.14s ease;
}
.vitrine-card:hover {
    border-color: rgba(255, 255, 255, 0.24);
    transform: translateY(-2px);
}
.vitrine-card.caught {
    background:
        radial-gradient(circle at 50% 24%, rgba(251, 191, 36, 0.12) 0%, transparent 66%),
        linear-gradient(180deg, #11151f 0%, #080a0f 100%);
    border-color: rgba(251, 191, 36, 0.34);
}
.vitrine-card.caught::before {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 2px;
    background: #fbbf24;
    z-index: 2;
}
.vitrine-top {
    width: 100%;
    display: flex;
    justify-content: space-between;
    align-items: center;
}
.vitrine-sprite-wrap {
    height: 158px;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    margin: 4px 0 6px;
}
.vitrine-sprite {
    width: 150px;
    height: 150px;
    object-fit: contain;
    transition: transform 0.16s ease;
}
.vitrine-card:hover .vitrine-sprite {
    transform: scale(1.06);
}
.vitrine-card.missing .vitrine-sprite {
    filter: grayscale(92%) brightness(0.54);
    opacity: 0.42;
}
.vitrine-card:hover .vitrine-sprite { filter: none; opacity: 1; }
.vitrine-name {
    font-size: 16px;
    font-weight: 700;
    color: #f8fafc;
    cursor: pointer;
    text-align: center;
}
.vitrine-sub {
    font-size: 11.5px;
    color: #64748b;
    min-height: 15px;
    margin-top: 1px;
}
.vitrine-plaque {
    width: 100%;
    margin-top: 10px;
    padding: 8px 10px;
    background: #090b10;
    border: 1px solid #1b1f2b;
    border-radius: 10px;
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 5px;
    min-height: 36px;
    align-items: center;
}
.vitrine-actions {
    width: 100%;
    margin-top: 9px;
}
.vitrine-actions .act-btn {
    width: 100%;
    height: 28px;
}

/* Hologramm-Schimmer auf gefangenen Shiny-Kacheln beim Hover */
@keyframes shiny-foil-sweep {
    0% { transform: translateX(-140%) skewX(-22deg); opacity: 0; }
    20% { opacity: 0.55; }
    80% { opacity: 0.45; }
    100% { transform: translateX(260%) skewX(-22deg); opacity: 0; }
}
.card.caught,
.vitrine-card.caught {
    position: relative;
    overflow: hidden;
}
.card.caught::after,
.vitrine-card.caught::after {
    content: "";
    position: absolute;
    inset: -10% -20%;
    width: 55%;
    pointer-events: none;
    background: linear-gradient(
        90deg,
        transparent 0%,
        rgba(255, 255, 255, 0.08) 28%,
        rgba(253, 224, 71, 0.22) 50%,
        rgba(56, 189, 248, 0.16) 72%,
        transparent 100%
    );
    transform: translateX(-140%) skewX(-22deg);
    opacity: 0;
}
.card.caught:hover::after,
.vitrine-card.caught:hover::after {
    animation: shiny-foil-sweep 0.72s cubic-bezier(0.22, 1, 0.36, 1) 1;
}
"""

COMPONENT_JS = """
export default function(component) {
    const { data, parentElement, setTriggerValue } = component;
    const root = parentElement.querySelector('#dex-root');
    if (!root) return;

    if (data) {
        root.__regionQuips = data.regionQuips || {};
        root.__showNotes = data.showNotes !== false;
    }

    function applyLiveFilter(rawQ, targetRoot) {
        const host = targetRoot || window.__rotomActiveGridRoot || root;
        if (!host) return;
        const q = (rawQ || '').trim().toLowerCase();
        const qNum = /^#?\d+$/.test(q) ? String(parseInt(q.replace('#', ''), 10)) : '';
        const items = host.querySelectorAll('.card[data-q], .list-row[data-q], .box-slot[data-q], .fam-card[data-q], .vitrine-card[data-q]');
        items.forEach((el) => {
            if (!q) {
                el.style.display = '';
                return;
            }
            const hay = el.getAttribute('data-q') || '';
            const num = el.getAttribute('data-num') || '';
            const match = hay.includes(q) || (qNum && num === qNum);
            el.style.display = match ? '' : 'none';
        });
        // Hide region dividers & containers that have 0 visible matches
        const groups = host.querySelectorAll('.dex-grid, .compact-grid, .list-wrap, .vitrine-grid, .fam-grid, .home-box');
        groups.forEach((grp) => {
            const visibleAny = !!grp.querySelector('.card:not([style*="display: none"]), .list-row:not([style*="display: none"]), .box-slot[data-q]:not([style*="display: none"]), .fam-card:not([style*="display: none"]), .vitrine-card:not([style*="display: none"])');
            grp.style.display = (!q || visibleAny) ? '' : 'none';
            const prev = grp.previousElementSibling;
            if (prev && prev.classList.contains('region-divider')) {
                prev.style.display = (!q || visibleAny) ? '' : 'none';
            }
        });
    }

    const didUpdateGrid = Boolean(data && typeof data.html === 'string' && root.dataset.hash !== data.hash);
    if (didUpdateGrid) {
        root.innerHTML = data.html;
        root.dataset.hash = data.hash;
    }
    window.__rotomActiveGridRoot = root;
    window.__rotomApplyLiveFilter = applyLiveFilter;

    const liveInp = document.querySelector('input[aria-label="Suche"], input[aria-label="Search"]');
    if (liveInp) {
        window.__rotomLiveSearch = liveInp.value || '';
    }
    applyLiveFilter(window.__rotomLiveSearch || '', root);
    if (didUpdateGrid) {
        requestAnimationFrame(() => {
            window.dispatchEvent(new CustomEvent('rotom-dex-grid-updated', { detail: { hash: data.hash } }));
        });
    }

    if (!window.__rotomGridLiveBound) {
        window.__rotomGridLiveBound = true;
        window.addEventListener('rotom-live-search', (ev) => {
            applyLiveFilter(ev.detail || '', window.__rotomActiveGridRoot);
        });
        const handleAnySearchEv = (ev) => {
            const t = ev.target;
            if (!t || t.tagName !== 'INPUT') return;
            const lbl = t.getAttribute('aria-label') || '';
            if (lbl === 'Suche' || lbl === 'Search') {
                const v = t.value || '';
                window.__rotomLiveSearch = v;
                applyLiveFilter(v, window.__rotomActiveGridRoot);
            }
        };
        ['input', 'keyup', 'change', 'search'].forEach((evtName) => {
            document.addEventListener(evtName, handleAnySearchEv, true);
        });
    }

    function showRotomRegionBubble(regionKey) {
        if (!root.__showNotes) return;
        const quips = (root.__regionQuips || {})[regionKey];
        if (!quips || !quips.length) return;
        const prev = window.__rotomJsLastMsg || '';
        const pool = quips.filter((m) => m !== prev);
        const msg = (pool.length ? pool : quips)[Math.floor(Math.random() * (pool.length ? pool.length : quips.length))];
        window.__rotomJsLastMsg = msg;
        if (typeof window.__rotomShowBubble === 'function') {
            window.__rotomShowBubble(msg, '');
        }
        // Give Rotom's eyes a quick lively bounce
        const eyeWrap = document.querySelector('.rotom-chassis-top .rotom-eyes-switch');
        if (eyeWrap) {
            window.__rotomJsSeq = (window.__rotomJsSeq || 0) + 1;
            eyeWrap.classList.remove('talk-a', 'talk-b', 'look-down-a', 'look-down-b');
            void eyeWrap.offsetWidth;
            const p = (window.__rotomJsSeq % 2 === 1) ? 'a' : 'b';
            eyeWrap.classList.add('talk-' + p, 'look-down-' + p);
        }
    }

    if (!root.dataset.bound) {
        root.dataset.bound = '1';
        root.addEventListener('click', (e) => {
            const jump = e.target.closest('a[data-jump]');
            if (jump) {
                e.preventDefault();
                const target = root.querySelector('#' + jump.dataset.jump);
                if (target) target.scrollIntoView({ behavior: 'smooth', block: 'start' });
                const regKey = jump.dataset.region || '';
                if (regKey) showRotomRegionBubble(regKey);
                return;
            }
            const btn = e.target.closest('[data-act]');
            if (!btn) return;
            e.preventDefault();
            setTriggerValue('action', {
                act: btn.dataset.act,
                id: btn.dataset.id,
                t: Date.now(),
            });
        });
    }
}
"""

_DEX_COMPONENT = st.components.v2.component(
    "shiny_living_dex_view",
    html='<div id="dex-root"></div>',
    css=COMPONENT_CSS,
    js=COMPONENT_JS,
    isolate_styles=True,
)


SVG_SPARKLE_GOLD = shiny_icon_svg(size=14, color="#ffffff", cls="st-ico")
SVG_POKEBALL_MUTED = (
    '<svg class="st-ico" width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="#464b57" stroke-width="2">'
    '<circle cx="12" cy="12" r="9"/><line x1="3" y1="12" x2="9" y2="12"/><line x1="15" y1="12" x2="21" y2="12"/>'
    '<circle cx="12" cy="12" r="2.6"/></svg>'
)


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


REGION_ACCENTS = {
    "kanto": "#ef4444",
    "johto": "#f59e0b",
    "hoenn": "#22c55e",
    "sinnoh": "#6366f1",
    "einall": "#38bdf8",
    "unova": "#38bdf8",
    "kalos": "#ec4899",
    "alola": "#14b8a6",
    "galar": "#a855f7",
    "hisui": "#d97706",
    "paldea": "#f97316",
}


def _type_pill_html(type_de: str, label: str, size: int = 22) -> str:
    return type_icon_badge(type_de, label, size=size)


def render_fast_dex_view(
    groups: list[tuple[str | None, str, list[dict[str, Any]]]],
    entries: dict[str, dict[str, Any]],
    *,
    mode: str,
    lang: str,
    show_rotom_notes: bool = True,
    wishlist_ids: set[str] | None = None,
    sprite_mode: str = "shiny",
    species_to_chain: dict[str, str] | None = None,
) -> dict[str, Any] | None:
    """
    Rendert Karten, Kompakt, Boxen, Familien, Vitrine oder Liste als eine einzige
    native Shadow-DOM-Komponente. Gibt bei Klick `{"act": "toggle"|"details", "id": ..., "t": ...}` zurück.
    """
    is_normal_mode = sprite_mode == "normal"
    parts: list[str] = []

    if mode == "Boxen":
        def _gen_of(it: dict[str, Any]) -> int:
            g = it.get("generation")
            if isinstance(g, int) and 1 <= g <= 9:
                return g
            d = int(it.get("dex_num", 0))
            if d <= 151: return 1
            if d <= 251: return 2
            if d <= 386: return 3
            if d <= 493: return 4
            if d <= 649: return 5
            if d <= 721: return 6
            if d <= 809: return 7
            if d <= 905: return 8
            return 9

        GEN_LABELS = {
            1: "Gen 1 · Kanto",
            2: "Gen 2 · Johto",
            3: "Gen 3 · Hoenn",
            4: "Gen 4 · Sinnoh",
            5: "Gen 5 · Einall",
            6: "Gen 6 · Kalos",
            7: "Gen 7 · Alola",
            8: "Gen 8 · Galar & Hisui",
            9: "Gen 9 · Paldea",
        }

        flat_items = [it for _, _, g_items in groups for it in g_items]
        # Start a new box chunk whenever the Generation changes (1:1 like Pokémon HOME!)
        box_chunks: list[tuple[int, list[dict[str, Any]]]] = []
        for it in flat_items:
            g_num = _gen_of(it)
            if not box_chunks or box_chunks[-1][0] != g_num or len(box_chunks[-1][1]) >= 30:
                box_chunks.append((g_num, [it]))
            else:
                box_chunks[-1][1].append(it)

        box_parts: list[str] = ['<div class="boxes-wrap">']
        for box_no, (g_num, chunk) in enumerate(box_chunks, start=1):
            b_caught = sum(1 for it in chunk if entries.get(it["id"], {}).get("caught"))
            b_total = len(chunk)
            b_pct = (b_caught / b_total * 100.0) if b_total else 0.0
            is_comp = b_total > 0 and b_caught == b_total
            first_n = chunk[0]["dex_num"]
            last_n = chunk[-1]["dex_num"]
            comp_badge = "★ KOMPLETT" if is_comp else f"{b_caught} / {b_total}"
            g_lbl = GEN_LABELS.get(g_num, f"Gen {g_num}")
            slot_html: list[str] = []
            for item in chunk:
                rec = entries.get(item["id"], {})
                is_caught = bool(rec.get("caught", False))
                eid = item["id"]
                name = item["name_de"] if lang == "de" else item["name_en"]
                cls = "caught" if (is_caught or is_normal_mode) else "missing"
                ico = "" if is_normal_mode else (shiny_icon_svg(12, "#ffffff", "st-ico") if is_caught else SVG_POKEBALL_MUTED)
                sp_url = item["sprite_shiny"].replace("/shiny/", "/") if is_normal_mode else item["sprite_shiny"]
                fb_raw = item["sprite_shiny_fallback"].replace("/shiny/", "/") if is_normal_mode else item["sprite_shiny_fallback"]
                tog_cls = "box-slot-tog" if is_caught else "box-slot-tog primary"
                tog_lbl = "✓" if is_caught else "+"
                search_hay = _esc(f"{item['dex_num']} {item['dex_num']:04d} {item['name_de'].lower()} {item['name_en'].lower()} gen {g_num}")
                slot_html.append(
                    f'<div class="box-slot {cls}" data-q="{search_hay}" data-num="{item["dex_num"]}">'
                    f'<div class="box-slot-top"><span>#{item["dex_num"]:04d}</span>{ico}</div>'
                    f'<img class="box-slot-img" loading="lazy" decoding="async" data-act="details" data-id="{_esc(eid)}" '
                    f'src="{_esc(sp_url)}" onerror="this.onerror=null;this.src=\'{_esc(fb_raw)}\';" alt="{_esc(name)}" />'
                    f'<div class="box-slot-name" data-act="details" data-id="{_esc(eid)}" title="{_esc(name)}">{_esc(name)}</div>'
                    f'<button type="button" class="{tog_cls}" data-act="toggle" data-id="{_esc(eid)}">{tog_lbl}</button>'
                    f'</div>'
                )
            # Subtle empty placeholder slots to preserve the clean 6×5 HOME box shape at generation ends
            for _ in range(max(0, 30 - len(chunk))):
                slot_html.append('<div class="box-slot" style="opacity:0.16;border-style:dashed;min-height:66px;pointer-events:none;"></div>')
            box_parts.append(
                f'<div class="home-box {"is-complete" if is_comp else ""}">'
                f'<div class="home-box-head">'
                f'<div class="home-box-title"><span class="home-box-num">BOX {box_no:02d} · {_esc(g_lbl)}</span>'
                f'<span class="home-box-range">#{first_n:04d} – #{last_n:04d}</span></div>'
                f'<div class="home-box-stat"><span>{comp_badge}</span>'
                f'<div class="home-box-bar"><div class="home-box-bar-fill" style="width:{b_pct:.1f}%;"></div></div>'
                f'</div></div>'
                f'<div class="home-box-grid">{"".join(slot_html)}</div>'
                f'</div>'
            )
        box_parts.append("</div>")
        parts.append("".join(box_parts))

    elif mode == "Familien":
        flat_items = [it for _, _, g_items in groups for it in g_items]
        s2c = species_to_chain or {}
        fam_order: list[str] = []
        fam_map: dict[str, list[dict[str, Any]]] = {}
        for it in flat_items:
            cid = str(s2c.get(str(it["dex_num"])) or f"solo_{it['dex_num']}")
            if cid not in fam_map:
                fam_map[cid] = []
                fam_order.append(cid)
            fam_map[cid].append(it)

        fam_parts: list[str] = ['<div class="fam-wrap">']
        for cid in fam_order:
            members = fam_map[cid]
            f_caught = sum(1 for it in members if entries.get(it["id"], {}).get("caught"))
            f_total = len(members)
            is_comp = f_total > 0 and f_caught == f_total
            lead_nm = members[0]["name_de"] if lang == "de" else members[0]["name_en"]
            fam_lbl = f"{lead_nm}-Familie" if f_total > 1 else lead_nm
            stat_lbl = f"★ {f_caught} / {f_total} Komplett" if is_comp else f"{f_caught} / {f_total} gefangen"
            fam_hay = _esc(" ".join(
                f"{m['dex_num']} {m['dex_num']:04d} {m['name_de'].lower()} {m['name_en'].lower()}"
                for m in members
            ))
            m_parts: list[str] = []
            for idx, item in enumerate(members):
                if idx > 0:
                    m_parts.append('<span class="fam-arrow">→</span>')
                rec = entries.get(item["id"], {})
                is_caught = bool(rec.get("caught", False))
                eid = item["id"]
                name = item["name_de"] if lang == "de" else item["name_en"]
                types_lbl = item["types_de"] if lang == "de" else item["types_en"]
                type_html = "".join(_type_pill_html(td, tl, size=20) for td, tl in zip(item["types_de"], types_lbl))
                cls = "caught" if (is_caught or is_normal_mode) else "missing"
                ico = "" if is_normal_mode else (shiny_icon_svg(13, "#ffffff", "st-ico") if is_caught else SVG_POKEBALL_MUTED)
                sp_url = item["sprite_shiny"].replace("/shiny/", "/") if is_normal_mode else item["sprite_shiny"]
                fb_raw = item["sprite_shiny_fallback"].replace("/shiny/", "/") if is_normal_mode else item["sprite_shiny_fallback"]
                tog_cls = "act-btn" if is_caught else "act-btn primary"
                tog_lbl = "✓" if is_caught else "+"
                m_parts.append(
                    f'<div class="fam-member {cls}">'
                    f'<img class="fam-sprite" loading="lazy" decoding="async" data-act="details" data-id="{_esc(eid)}" '
                    f'src="{_esc(sp_url)}" onerror="this.onerror=null;this.src=\'{_esc(fb_raw)}\';" alt="{_esc(name)}" />'
                    f'<div class="fam-info">'
                    f'<div class="fam-name-row"><span class="fam-name" data-act="details" data-id="{_esc(eid)}">{_esc(name)}</span>{ico}</div>'
                    f'<div class="fam-num">#{item["dex_num"]:04d}</div>'
                    f'<div class="fam-types">{type_html}</div>'
                    f'</div>'
                    f'<button type="button" class="{tog_cls}" style="width:28px;height:26px;flex-shrink:0;" data-act="toggle" data-id="{_esc(eid)}">{tog_lbl}</button>'
                    f'</div>'
                )
            fam_parts.append(
                f'<div class="fam-card {"is-complete" if is_comp else ""}" data-q="{fam_hay}" data-num="{members[0]["dex_num"]}">'
                f'<div class="fam-head"><span class="fam-title">{_esc(fam_lbl)}</span><span class="fam-stat">{stat_lbl}</span></div>'
                f'<div class="fam-row">{"".join(m_parts)}</div>'
                f'</div>'
            )
        fam_parts.append("</div>")
        parts.append("".join(fam_parts))

    elif mode == "Vitrine":
        for reg_label, reg_stat, group_items in groups:
            if reg_label:
                reg_col = REGION_ACCENTS.get(reg_label.lower(), "#dc2626")
                parts.append(
                    f'<div id="reg-{_esc(reg_label.lower())}" class="region-divider" style="border-left-color:{reg_col};">'
                    f'<span class="region-name" style="color:{reg_col};">{_esc(reg_label)}</span>'
                    f'<span class="region-stat">{reg_stat}</span>'
                    f'</div>'
                )
            v_parts: list[str] = ['<div class="vitrine-grid">']
            for item in group_items:
                rec = entries.get(item["id"], {})
                is_caught = bool(rec.get("caught", False))
                eid = item["id"]
                name = item["name_de"] if lang == "de" else item["name_en"]
                form_lbl = item["form_name_de"] if lang == "de" else item["form_name_en"]
                reg_disp = item["region"] if lang == "de" else item.get("region_en", item["region"])
                types_lbl = item["types_de"] if lang == "de" else item["types_en"]
                type_html = "".join(_type_pill_html(td, tl, size=28) for td, tl in zip(item["types_de"], types_lbl))
                game_val = (rec.get("game") or "").strip()
                method_val = (rec.get("method") or "").strip()
                date_val = (rec.get("date") or "").strip()
                origin_val = (rec.get("origin") or "").strip()

                cls = "caught" if (is_caught or is_normal_mode) else "missing"
                ico = "" if is_normal_mode else (shiny_icon_svg(18, "#ffffff", "st-ico") if is_caught else SVG_POKEBALL_MUTED)
                sp_url = item["sprite_shiny"].replace("/shiny/", "/") if is_normal_mode else item["sprite_shiny"]
                fb_raw = item["sprite_shiny_fallback"].replace("/shiny/", "/") if is_normal_mode else item["sprite_shiny_fallback"]
                tog_cls = "act-btn" if is_caught else "act-btn primary"
                tog_lbl = "✓ Gefangen" if is_caught else "+ Als gefangen markieren"
                plaque_chips = []
                if game_val:
                    plaque_chips.append(f'<span class="chip game">{_esc(game_val)}</span>')
                if method_val:
                    plaque_chips.append(f'<span class="chip method">{_esc(method_val)}</span>')
                if date_val:
                    plaque_chips.append(f'<span class="chip">{_esc(date_val)}</span>')
                if origin_val:
                    plaque_chips.append(f'<span class="chip">{_esc(origin_val)}</span>')
                if not plaque_chips:
                    plaque_chips.append(f'<span class="chip">{_esc(reg_disp)}</span>')
                search_hay = _esc(f"{item['dex_num']} {item['dex_num']:04d} {item['name_de'].lower()} {item['name_en'].lower()} {game_val.lower()} {method_val.lower()}")
                v_parts.append(
                    f'<div class="vitrine-card {cls}" data-q="{search_hay}" data-num="{item["dex_num"]}">'
                    f'<div class="vitrine-top"><span class="dex-num">#{item["dex_num"]:04d}</span>{ico}</div>'
                    f'<div class="vitrine-sprite-wrap" data-act="details" data-id="{_esc(eid)}">'
                    f'<img class="vitrine-sprite" loading="lazy" decoding="async" src="{_esc(sp_url)}" '
                    f'onerror="this.onerror=null;this.src=\'{_esc(fb_raw)}\';" alt="{_esc(name)}" />'
                    f'</div>'
                    f'<div class="vitrine-name" data-act="details" data-id="{_esc(eid)}">{_esc(name)}</div>'
                    f'<div class="vitrine-sub">{_esc(form_lbl or reg_disp)}</div>'
                    f'<div class="types" style="margin-top:7px;">{type_html}</div>'
                    f'<div class="vitrine-plaque">{"".join(plaque_chips)}</div>'
                    f'<div class="vitrine-actions"><button type="button" class="{tog_cls}" data-act="toggle" data-id="{_esc(eid)}">{tog_lbl}</button></div>'
                    f'</div>'
                )
            v_parts.append("</div>")
            parts.append("".join(v_parts))

    if mode == "Liste":
        parts.append(
            '<div class="list-header">'
            '<span style="width:62px;"></span>'
            '<span style="width:42px;">#</span>'
            '<span style="min-width:155px;">Pokémon</span>'
            '<span style="width:68px;">Region</span>'
            '<span style="min-width:115px;">Typen</span>'
            '<span style="margin-left:auto; padding-right:44px;">Methode / Edition</span>'
            '</div>'
        )

    for reg_label, reg_stat, group_items in ([] if mode in ("Boxen", "Familien", "Vitrine") else groups):
        if reg_label:
            reg_col = REGION_ACCENTS.get(reg_label.lower(), "#dc2626")
            parts.append(
                f'<div id="reg-{_esc(reg_label.lower())}" class="region-divider" style="border-left-color:{reg_col};">'
                f'<span class="region-name" style="color:{reg_col};">{_esc(reg_label)}</span>'
                f'<span class="region-stat">{reg_stat}</span>'
                f'</div>'
            )

        if mode == "Liste":
            row_parts: list[str] = ['<div class="list-wrap">']
            for item in group_items:
                rec = entries.get(item["id"], {})
                is_caught = bool(rec.get("caught", False))
                eid = item["id"]
                name = item["name_de"] if lang == "de" else item["name_en"]
                form_lbl = item["form_name_de"] if lang == "de" else item["form_name_en"]
                reg_disp = item["region"] if lang == "de" else item.get("region_en", item["region"])
                types_lbl = item["types_de"] if lang == "de" else item["types_en"]
                game_val = (rec.get("game") or "").strip()
                method_val = (rec.get("method") or "").strip()

                cls = "caught" if (is_caught or is_normal_mode) else "missing"
                ico = SVG_SPARKLE_GOLD if is_caught else SVG_POKEBALL_MUTED
                types_de = item["types_de"]
                type_html = "".join(_type_pill_html(td, tl) for td, tl in zip(types_de, types_lbl))
                chips = []
                if method_val:
                    chips.append(f'<span class="chip method">{_esc(method_val)}</span>')
                if game_val:
                    chips.append(f'<span class="chip game">{_esc(game_val)}</span>')
                if item.get("is_mythical"):
                    chips.append('<span class="chip myth">Mysteriös</span>')
                elif item.get("is_legendary"):
                    chips.append('<span class="chip leg">Legendär</span>')

                tog_cls = "act-btn" if is_caught else "act-btn primary"
                tog_lbl = "✓" if is_caught else "+"
                sub_html = f'<div class="list-sub">{_esc(form_lbl)}</div>' if form_lbl else ""
                sp_url = item["sprite_shiny"].replace("/shiny/", "/") if is_normal_mode else item["sprite_shiny"]
                fb_raw = item["sprite_shiny_fallback"].replace("/shiny/", "/") if is_normal_mode else item["sprite_shiny_fallback"]
                fb_url = _esc(fb_raw)
                search_hay = _esc(" ".join([
                    str(item["dex_num"]),
                    f"{item['dex_num']:04d}",
                    item["name_de"].lower(),
                    item["name_en"].lower(),
                    item["form_name_de"].lower(),
                    item["form_name_en"].lower(),
                    game_val.lower(),
                    method_val.lower(),
                ]))
                row_parts.append(
                    f'<div class="list-row {cls}" data-q="{search_hay}" data-num="{item["dex_num"]}">'
                    f'{ico}'
                    f'<img class="list-sprite" loading="lazy" decoding="async" data-act="details" data-id="{_esc(eid)}" '
                    f'src="{_esc(sp_url)}" onerror="this.onerror=null;this.src=\'{fb_url}\';" alt="{_esc(name)}" />'
                    f'<span class="list-num">#{item["dex_num"]:04d}</span>'
                    f'<div class="list-title" data-act="details" data-id="{_esc(eid)}">'
                    f'<div class="list-name" title="{_esc(name)}">{_esc(name)}</div>'
                    f'{sub_html}'
                    f'</div>'
                    f'<span class="list-region">{_esc(reg_disp)}</span>'
                    f'<div class="list-types">{type_html}</div>'
                    f'<div class="list-meta">{"".join(chips)}</div>'
                    f'<div class="list-actions">'
                    f'<button type="button" class="{tog_cls}" data-act="toggle" data-id="{_esc(eid)}">{tog_lbl}</button>'
                    f'</div>'
                    f'</div>'
                )
            row_parts.append("</div>")
            parts.append("".join(row_parts))
        else:
            is_compact = mode == "Kompakt"
            grid_cls = "dex-grid compact" if is_compact else "dex-grid"
            card_parts: list[str] = [f'<div class="{grid_cls}">']
            for item in group_items:
                rec = entries.get(item["id"], {})
                is_caught = bool(rec.get("caught", False))
                eid = item["id"]
                name = item["name_de"] if lang == "de" else item["name_en"]
                form_lbl = item["form_name_de"] if lang == "de" else item["form_name_en"]
                reg_disp = item["region"] if lang == "de" else item.get("region_en", item["region"])
                types_lbl = item["types_de"] if lang == "de" else item["types_en"]
                game_val = (rec.get("game") or "").strip()
                method_val = (rec.get("method") or "").strip()

                cls = ("caught" if (is_caught or is_normal_mode) else "missing") + (" compact" if is_compact else "")
                ico = "" if is_normal_mode else (SVG_SPARKLE_GOLD if is_caught else SVG_POKEBALL_MUTED)
                sub_txt = form_lbl if form_lbl else ("" if reg_label else reg_disp)
                tog_cls = "act-btn" if is_caught else "act-btn primary"
                tog_lbl = "✓" if is_caught else "+"
                sp_url = item["sprite_shiny"].replace("/shiny/", "/") if is_normal_mode else item["sprite_shiny"]
                fb_raw = item["sprite_shiny_fallback"].replace("/shiny/", "/") if is_normal_mode else item["sprite_shiny_fallback"]

                is_wl = bool(wishlist_ids and eid in wishlist_ids)
                wl_star = '<span style="color:#38bdf8; margin-left:4px; font-size:11px;" title="Wunschliste">★</span>' if is_wl else ""
                search_hay = _esc(" ".join([
                    str(item["dex_num"]),
                    f"{item['dex_num']:04d}",
                    item["name_de"].lower(),
                    item["name_en"].lower(),
                    item["form_name_de"].lower(),
                    item["form_name_en"].lower(),
                    game_val.lower(),
                    method_val.lower(),
                ]))
                if is_compact:
                    card_parts.append(
                        f'<div class="card {cls}" data-q="{search_hay}" data-num="{item["dex_num"]}">'
                        f'<div class="card-top"><span class="dex-num">#{item["dex_num"]:04d}{wl_star}</span>{ico}</div>'
                        f'<div class="sprite-hit" data-act="details" data-id="{_esc(eid)}">'
                        f'<img class="sprite" loading="lazy" decoding="async" src="{_esc(sp_url)}" '
                        f'onerror="this.onerror=null;this.src=\'{_esc(fb_raw)}\';" alt="{_esc(name)}" />'
                        f'</div>'
                        f'<div class="name" data-act="details" data-id="{_esc(eid)}" title="{_esc(name)}">{_esc(name)}</div>'
                        f'<div class="sub" title="{_esc(sub_txt)}">{_esc(sub_txt)}</div>'
                        f'<div class="actions">'
                        f'<button type="button" class="{tog_cls}" data-act="toggle" data-id="{_esc(eid)}">{tog_lbl}</button>'
                        f'</div>'
                        f'</div>'
                    )
                else:
                    if is_normal_mode:
                        status_html = ""
                    elif is_caught:
                        status_html = f'<span class="status-lbl caught" title="Shiny">{shiny_icon_svg(size=16, color="#ffffff", cls="st-ico")}</span>'
                    else:
                        status_html = f'<span class="status-lbl" title="{"Offen" if lang == "de" else "Missing"}">{SVG_POKEBALL_MUTED}</span>'
                    types_de = item["types_de"]
                    type_html = "".join(_type_pill_html(td, tl, size=28) for td, tl in zip(types_de, types_lbl))
                    chips = []
                    if item.get("is_mythical"):
                        chips.append('<span class="chip myth">Mysteriös</span>')
                    elif item.get("is_legendary"):
                        chips.append('<span class="chip leg">Legendär</span>')

                    card_parts.append(
                        f'<div class="card {cls}" data-q="{search_hay}" data-num="{item["dex_num"]}">'
                        f'<div class="card-top"><span class="dex-num">#{item["dex_num"]:04d}{wl_star}</span>{status_html}</div>'
                        f'<div class="sprite-hit" data-act="details" data-id="{_esc(eid)}">'
                        f'<img class="sprite" loading="lazy" decoding="async" src="{_esc(sp_url)}" '
                        f'onerror="this.onerror=null;this.src=\'{_esc(fb_raw)}\';" alt="{_esc(name)}" />'
                        f'</div>'
                        f'<div class="name" data-act="details" data-id="{_esc(eid)}" title="{_esc(name)}">{_esc(name)}</div>'
                        f'<div class="sub" title="{_esc(sub_txt)}">{_esc(sub_txt)}</div>'
                        f'<div class="types">{type_html}</div>'
                        f'<div class="meta">{"".join(chips)}</div>'
                        f'<div class="actions">'
                        f'<button type="button" class="{tog_cls}" data-act="toggle" data-id="{_esc(eid)}">{tog_lbl}</button>'
                        f'</div>'
                        f'</div>'
                    )
            card_parts.append("</div>")
            parts.append("".join(card_parts))

    full_html = "".join(parts)
    digest = hashlib.md5(full_html.encode("utf-8")).hexdigest()[:12]

    quips_by_key = {k.lower(): v for k, v in REGION_QUIPS_DE.items()}
    if "einall" in quips_by_key:
        quips_by_key["unova"] = quips_by_key["einall"]

    result = _DEX_COMPONENT(
        key="shiny_dex_fast_view",
        data={
            "html": full_html,
            "hash": digest,
            "regionQuips": quips_by_key,
            "showNotes": show_rotom_notes,
        },
        on_action_change=lambda: None,
    )
    action = getattr(result, "action", None)
    if isinstance(action, dict) and action.get("id"):
        return action
    return None
