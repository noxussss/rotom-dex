"""
Auswertungen, Statistiken & Plotly-Diagramme im Quiet Editorial Dark Design
(Linear / Raycast / Apple Precision) für die Shiny Living Dex App.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

import pandas as pd
import plotly.graph_objects as go

from dex.storage import ALL_TYPES_DE, REGIONS_ORDER, REGION_LABELS_EN, TYPE_DE_TO_EN

# Editorial True Black Chart Tokens (exact match with Apps Hub)
PAPER_BG = "rgba(0,0,0,0)"
PLOT_BG = "#0a0b0d"
GRID_COLOR = "#181a1f"
TEXT_PRIMARY = "#f2f3f5"
TEXT_SECONDARY = "#8a8f98"
TEXT_MUTED = "#565b65"
HOVER_BG = "#0f1115"
HOVER_BORDER = "#20232a"

COLOR_CYAN = "#38bdf8"
COLOR_BLUE = "#60a5fa"
COLOR_GREEN = "#4ade80"
COLOR_ORANGE = "#f97316"
COLOR_AMBER = "#fbbf24"
COLOR_VIOLET = "#a78bfa"
COLOR_PINK = "#ec4899"
COLOR_NEUTRAL = "#94a3b8"
COLOR_MISSING = "#1d1519"

# Authentic Pokémon Type Colors (tuned for dark canvas)
CHART_TYPE_COLORS = {
    "Normal": "#A8A77A",
    "Feuer": "#EF4444",
    "Wasser": "#3B82F6",
    "Pflanze": "#22C55E",
    "Elektro": "#FACC15",
    "Eis": "#67E8F9",
    "Kampf": "#EA580C",
    "Gift": "#A855F7",
    "Boden": "#D97706",
    "Flug": "#818CF8",
    "Psycho": "#EC4899",
    "Käfer": "#84CC16",
    "Gestein": "#B6A136",
    "Geist": "#7C3AED",
    "Drache": "#6366F1",
    "Unlicht": "#705746",
    "Stahl": "#94A3B8",
    "Fee": "#F472B6",
}


def _base_layout(height: int = 340, margin: dict[str, int] | None = None) -> dict[str, Any]:
    return {
        "height": height,
        "paper_bgcolor": PAPER_BG,
        "plot_bgcolor": PLOT_BG,
        "font": {
            "family": '-apple-system, BlinkMacSystemFont, "SF Pro Text", "Inter", sans-serif',
            "color": TEXT_MUTED,
            "size": 11.5,
        },
        "margin": margin or {"l": 14, "r": 24, "t": 14, "b": 32},
        "hoverlabel": {
            "bgcolor": HOVER_BG,
            "bordercolor": HOVER_BORDER,
            "font": {"color": TEXT_PRIMARY, "size": 12},
        },
    }


def compute_summary_stats(
    items: list[dict[str, Any]],
    entries: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    total = len(items)
    caught_items = [it for it in items if entries.get(it["id"], {}).get("caught")]
    caught = len(caught_items)
    missing = total - caught
    pct = (caught / total * 100.0) if total else 0.0

    with_method = sum(1 for it in caught_items if (entries.get(it["id"], {}).get("method") or "").strip())
    with_game = sum(1 for it in caught_items if (entries.get(it["id"], {}).get("game") or "").strip())

    leg_items = [it for it in items if it.get("is_legendary")]
    leg_caught = sum(1 for it in leg_items if entries.get(it["id"], {}).get("caught"))

    myth_items = [it for it in items if it.get("is_mythical")]
    myth_caught = sum(1 for it in myth_items if entries.get(it["id"], {}).get("caught"))

    return {
        "total": total,
        "caught": caught,
        "missing": missing,
        "pct": pct,
        "with_method": with_method,
        "with_game": with_game,
        "leg_total": len(leg_items),
        "leg_caught": leg_caught,
        "myth_total": len(myth_items),
        "myth_caught": myth_caught,
    }


def build_region_chart(
    items: list[dict[str, Any]],
    entries: dict[str, dict[str, Any]],
    lang: str = "de",
) -> tuple[go.Figure, pd.DataFrame]:
    rows = []
    for reg in REGIONS_ORDER:
        reg_items = [it for it in items if it["region"] == reg]
        if not reg_items:
            continue
        tot = len(reg_items)
        c = sum(1 for it in reg_items if entries.get(it["id"], {}).get("caught"))
        m = tot - c
        pct = round(c / tot * 100.0, 1) if tot else 0.0
        label = reg if lang == "de" else REGION_LABELS_EN.get(reg, reg)
        rows.append({
            "Region": label,
            "Gefangen": c,
            "Offen": m,
            "Gesamt": tot,
            "Quote %": pct,
        })

    df = pd.DataFrame(rows)
    fig = go.Figure()
    if not df.empty:
        fig.add_trace(go.Bar(
            name="Gefangen" if lang == "de" else "Caught",
            x=df["Region"],
            y=df["Gefangen"],
            marker_color=COLOR_AMBER,
            marker_line_width=0,
            text=[f"{p:.0f}%" for p in df["Quote %"]],
            textposition="inside",
            insidetextfont={"color": "#08090b", "size": 10.5, "family": "SF Mono, ui-monospace, monospace"},
            hovertemplate="<b>%{x}</b><br>Gefangen: %{y}<extra></extra>",
        ))
        fig.add_trace(go.Bar(
            name="Offen" if lang == "de" else "Missing",
            x=df["Region"],
            y=df["Offen"],
            marker_color=COLOR_MISSING,
            marker_line_color="#20232a",
            marker_line_width=1,
            hovertemplate="<b>%{x}</b><br>Offen: %{y}<extra></extra>",
        ))

    layout = _base_layout(height=340, margin={"l": 16, "r": 16, "t": 24, "b": 34})
    layout.update({
        "barmode": "stack",
        "legend": {
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "right",
            "x": 1,
            "font": {"color": TEXT_SECONDARY, "size": 11},
        },
        "xaxis": {"gridcolor": "rgba(0,0,0,0)", "tickfont": {"color": TEXT_MUTED}},
        "yaxis": {"gridcolor": GRID_COLOR, "zeroline": False, "tickfont": {"color": TEXT_MUTED}},
    })
    fig.update_layout(**layout)
    return fig, df


def build_type_chart(
    items: list[dict[str, Any]],
    entries: dict[str, dict[str, Any]],
    lang: str = "de",
) -> tuple[go.Figure, pd.DataFrame]:
    rows = []
    for t_de in ALL_TYPES_DE:
        t_items = [it for it in items if t_de in it.get("types_de", [])]
        tot = len(t_items)
        if tot == 0:
            continue
        c = sum(1 for it in t_items if entries.get(it["id"], {}).get("caught"))
        pct = round(c / tot * 100.0, 1)
        rows.append({
            "Typ": t_de if lang == "de" else TYPE_DE_TO_EN.get(t_de, t_de),
            "Typ_DE": t_de,
            "Gefangen": c,
            "Offen": tot - c,
            "Gesamt": tot,
            "Quote %": pct,
            "Color": CHART_TYPE_COLORS.get(t_de, COLOR_BLUE),
        })

    df = pd.DataFrame(rows).sort_values("Quote %", ascending=True)
    fig = go.Figure()
    if not df.empty:
        fig.add_trace(go.Bar(
            orientation="h",
            y=df["Typ"],
            x=df["Quote %"],
            marker_color=df["Color"],
            text=[f"{c}/{t} · {p:.0f}%" for c, t, p in zip(df["Gefangen"], df["Gesamt"], df["Quote %"])],
            textposition="outside",
            textfont={"color": TEXT_SECONDARY, "size": 10.5, "family": "SF Mono, ui-monospace, monospace"},
            customdata=list(zip(df["Gefangen"], df["Gesamt"])),
            hovertemplate="<b>%{y}</b><br>Gefangen: %{customdata[0]} / %{customdata[1]} (%{x:.1f}%)<extra></extra>",
        ))

    layout = _base_layout(height=470, margin={"l": 72, "r": 92, "t": 12, "b": 26})
    layout.update({
        "showlegend": False,
        "xaxis": {
            "range": [0, 118],
            "gridcolor": GRID_COLOR,
            "zeroline": False,
            "ticksuffix": "%",
            "tickfont": {"color": TEXT_MUTED},
        },
        "yaxis": {"gridcolor": "rgba(0,0,0,0)", "tickfont": {"color": TEXT_SECONDARY}},
    })
    fig.update_layout(**layout)
    return fig, df.drop(columns=["Typ_DE", "Color"]).sort_values("Quote %", ascending=False)


def build_method_chart(
    items: list[dict[str, Any]],
    entries: dict[str, dict[str, Any]],
    *,
    include_unspecified: bool = False,
    lang: str = "de",
) -> tuple[go.Figure, pd.DataFrame]:
    unspec = "Nicht angegeben" if lang == "de" else "Unspecified"
    counter: Counter[str] = Counter()
    for it in items:
        rec = entries.get(it["id"], {})
        if not rec.get("caught"):
            continue
        m = (rec.get("method") or "").strip()
        if m:
            counter[m] += 1
        elif include_unspecified:
            counter[unspec] += 1

    rows = [{"Methode": k, "Anzahl": v} for k, v in counter.most_common()]
    df = pd.DataFrame(rows)

    fig = go.Figure()
    if not df.empty:
        df_plot = df.iloc[::-1]
        colors = [COLOR_NEUTRAL if m == unspec else COLOR_CYAN for m in df_plot["Methode"]]
        fig.add_trace(go.Bar(
            orientation="h",
            y=df_plot["Methode"],
            x=df_plot["Anzahl"],
            marker_color=colors,
            text=df_plot["Anzahl"],
            textposition="outside",
            textfont={"color": TEXT_PRIMARY, "size": 11, "family": "SF Mono, ui-monospace, monospace"},
            hovertemplate="<b>%{y}</b><br>Shinys: %{x}<extra></extra>",
        ))

    layout = _base_layout(height=360, margin={"l": 148, "r": 44, "t": 12, "b": 26})
    layout.update({
        "showlegend": False,
        "xaxis": {"gridcolor": GRID_COLOR, "zeroline": False, "tickfont": {"color": TEXT_MUTED}},
        "yaxis": {"gridcolor": "rgba(0,0,0,0)", "tickfont": {"color": TEXT_SECONDARY}},
    })
    fig.update_layout(**layout)
    return fig, df


def build_game_chart(
    items: list[dict[str, Any]],
    entries: dict[str, dict[str, Any]],
    *,
    include_unspecified: bool = False,
    lang: str = "de",
) -> tuple[go.Figure, pd.DataFrame]:
    unspec = "Nicht angegeben" if lang == "de" else "Unspecified"
    counter: Counter[str] = Counter()
    for it in items:
        rec = entries.get(it["id"], {})
        if not rec.get("caught"):
            continue
        g = (rec.get("game") or "").strip()
        if g:
            counter[g] += 1
        elif include_unspecified:
            counter[unspec] += 1

    rows = [{"Edition": k, "Anzahl": v} for k, v in counter.most_common()]
    df = pd.DataFrame(rows)

    fig = go.Figure()
    if not df.empty:
        df_plot = df.iloc[::-1]
        colors = [COLOR_NEUTRAL if g == unspec else COLOR_GREEN for g in df_plot["Edition"]]
        fig.add_trace(go.Bar(
            orientation="h",
            y=df_plot["Edition"],
            x=df_plot["Anzahl"],
            marker_color=colors,
            text=df_plot["Anzahl"],
            textposition="outside",
            textfont={"color": TEXT_PRIMARY, "size": 11, "family": "SF Mono, ui-monospace, monospace"},
            hovertemplate="<b>%{y}</b><br>Shinys: %{x}<extra></extra>",
        ))

    layout = _base_layout(height=360, margin={"l": 148, "r": 44, "t": 12, "b": 26})
    layout.update({
        "showlegend": False,
        "xaxis": {"gridcolor": GRID_COLOR, "zeroline": False, "tickfont": {"color": TEXT_MUTED}},
        "yaxis": {"gridcolor": "rgba(0,0,0,0)", "tickfont": {"color": TEXT_SECONDARY}},
    })
    fig.update_layout(**layout)
    return fig, df


def build_special_categories_chart(
    all_catalog: list[dict[str, Any]],
    entries: dict[str, dict[str, Any]],
    lang: str = "de",
) -> tuple[go.Figure, pd.DataFrame]:
    groups = [
        ("Basis-Dex (#0001–#1025)" if lang == "de" else "Base Dex (#0001–#1025)",
         [x for x in all_catalog if x["form_category"] == "Basis"], COLOR_AMBER),
        ("Regionalformen" if lang == "de" else "Regional Forms",
         [x for x in all_catalog if x["form_category"] == "Regionalform"], COLOR_CYAN),
        ("Alternativformen" if lang == "de" else "Alternate Forms",
         [x for x in all_catalog if x["form_category"] == "Alternativform"], COLOR_NEUTRAL),
        ("Legendäre" if lang == "de" else "Legendary",
         [x for x in all_catalog if x["form_category"] == "Basis" and x.get("is_legendary")], COLOR_ORANGE),
        ("Mysteriöse" if lang == "de" else "Mythical",
         [x for x in all_catalog if x["form_category"] == "Basis" and x.get("is_mythical")], COLOR_VIOLET),
        ("Ultrabestien" if lang == "de" else "Ultra Beasts",
         [x for x in all_catalog if x["form_category"] == "Basis" and x.get("is_ultra_beast")], COLOR_PINK),
        ("Paradox-Pokémon" if lang == "de" else "Paradox Pokémon",
         [x for x in all_catalog if x["form_category"] == "Basis" and x.get("is_paradox")], COLOR_GREEN),
    ]

    rows = []
    for label, grp, color in groups:
        tot = len(grp)
        c = sum(1 for x in grp if entries.get(x["id"], {}).get("caught"))
        pct = round(c / tot * 100.0, 1) if tot else 0.0
        rows.append({
            "Kategorie": label,
            "Gefangen": c,
            "Gesamt": tot,
            "Quote %": pct,
            "Color": color,
        })

    df = pd.DataFrame(rows)
    fig = go.Figure()
    df_plot = df.iloc[::-1]
    fig.add_trace(go.Bar(
        orientation="h",
        y=df_plot["Kategorie"],
        x=df_plot["Quote %"],
        marker_color=df_plot["Color"],
        text=[f"{c}/{t} · {p:.1f}%" for c, t, p in zip(df_plot["Gefangen"], df_plot["Gesamt"], df_plot["Quote %"])],
        textposition="outside",
        textfont={"color": TEXT_SECONDARY, "size": 10.5, "family": "SF Mono, ui-monospace, monospace"},
        hovertemplate="<b>%{y}</b><br>%{x:.1f}%<extra></extra>",
    ))

    layout = _base_layout(height=340, margin={"l": 162, "r": 102, "t": 12, "b": 26})
    layout.update({
        "showlegend": False,
        "xaxis": {"range": [0, 122], "gridcolor": GRID_COLOR, "zeroline": False, "ticksuffix": "%", "tickfont": {"color": TEXT_MUTED}},
        "yaxis": {"gridcolor": "rgba(0,0,0,0)", "tickfont": {"color": TEXT_SECONDARY}},
    })
    fig.update_layout(**layout)
    return fig, df.drop(columns=["Color"])


def build_method_game_heatmap(
    items: list[dict[str, Any]],
    entries: dict[str, dict[str, Any]],
) -> go.Figure | None:
    pairs = []
    for it in items:
        rec = entries.get(it["id"], {})
        if not rec.get("caught"):
            continue
        m = (rec.get("method") or "").strip()
        g = (rec.get("game") or "").strip()
        if m and g:
            pairs.append((m, g))
    if not pairs:
        return None

    df = pd.DataFrame(pairs, columns=["Methode", "Edition"])
    pivot = pd.crosstab(df["Methode"], df["Edition"])

    fig = go.Figure(data=go.Heatmap(
        z=pivot.values,
        x=list(pivot.columns),
        y=list(pivot.index),
        colorscale=[
            [0.0, "#0c090b"],
            [0.01, "#0c354c"],
            [0.5, "#0284c7"],
            [1.0, "#fbbf24"],
        ],
        text=pivot.values,
        texttemplate="%{text}",
        textfont={"size": 11, "color": TEXT_PRIMARY, "family": "SF Mono, ui-monospace, monospace"},
        hovertemplate="Methode: <b>%{y}</b><br>Edition: <b>%{x}</b><br>Shinys: %{z}<extra></extra>",
        showscale=False,
    ))
    height = max(230, min(440, 76 + len(pivot.index) * 38))
    layout = _base_layout(height=height, margin={"l": 148, "r": 20, "t": 12, "b": 52})
    layout.update({
        "xaxis": {"tickfont": {"color": TEXT_MUTED}},
        "yaxis": {"tickfont": {"color": TEXT_SECONDARY}},
    })
    fig.update_layout(**layout)
    return fig
