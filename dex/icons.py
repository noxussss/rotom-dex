"""
Klassische Pokémon-Kategorie-Symbole (Physisch, Spezial, Status) und
offizielle Gen-9-/Pokémon-HOME-Typ-Symbole für alle 18 Pokémon-Typen.
"""

from __future__ import annotations

import html

# Klassische Kategorie-Symbole (Physisch, Spezial, Status)
CATEGORY_ICONS_SVG: dict[str, tuple[str, str, str]] = {
    "Physisch": (
        "#ea430a",
        "#fca58b",
        '<path d="M5 10L9.5 7.8L8.5 3.8L13 6.2L16.8 2.8L17.5 6.8L22.5 5.2L19.5 9.2L23.5 11.8L18.5 13L19.8 17.2L15 14.5L11.5 17.5L11.2 13.4L6.2 14.8L9 11.2Z" '
        'fill="none" stroke="#ffffff" stroke-width="1.65" stroke-linejoin="round"/>',
    ),
    "Spezial": (
        "#1f62c4",
        "#93b6ec",
        '<g transform="rotate(-14 14 10)">'
        '<ellipse cx="14" cy="10" rx="8.8" ry="5.8" fill="none" stroke="#ffffff" stroke-width="1.5"/>'
        '<ellipse cx="14" cy="10" rx="5.5" ry="3.5" fill="none" stroke="#ffffff" stroke-width="1.4"/>'
        '<ellipse cx="14" cy="10" rx="2.2" ry="1.35" fill="none" stroke="#ffffff" stroke-width="1.3"/>'
        '</g>',
    ),
    "Status": (
        "#7c7e82",
        "#c2c4c8",
        '<g transform="rotate(-16 14 10)">'
        '<ellipse cx="14" cy="10" rx="7.6" ry="5.8" fill="none" stroke="#ffffff" stroke-width="1.55"/>'
        '<path d="M14 4.2A7.6 5.8 0 0 1 14 15.8C11.4 14.2 16.6 11.6 14 10C11.4 8.4 16.6 5.8 14 4.2Z" fill="#ffffff"/>'
        '</g>',
    ),
}

# Offizielle Gen-9-/HOME-Farben für die 18 runden Typ-Badges
TYPE_ICON_BG: dict[str, str] = {
    "Normal": "#9fa19f",
    "Kampf": "#a84435",
    "Flug": "#81b1e6",
    "Gift": "#8f42b5",
    "Boden": "#95652c",
    "Gestein": "#aba162",
    "Käfer": "#85ac23",
    "Geist": "#5e3e5e",
    "Stahl": "#9396a3",
    "Feuer": "#e53a1d",
    "Wasser": "#2980c5",
    "Pflanze": "#4b9c46",
    "Elektro": "#e8c200",
    "Psycho": "#eb5c74",
    "Eis": "#6cc1aa",
    "Drache": "#5061a9",
    "Unlicht": "#433c3c",
    "Fee": "#d975c7",
}

# Exakte Gen-9-/Pokémon-HOME-Typ-Symbole (24x24 viewBox)
TYPE_ICONS_INNER: dict[str, str] = {
    # Normal: dicker weißer Ring mit 2 runden Ohren oben
    "Normal": (
        '<circle cx="12" cy="12.6" r="6.4" fill="none" stroke="#ffffff" stroke-width="2.5"/>'
        '<circle cx="7.4" cy="7.4" r="2.1" fill="#ffffff"/>'
        '<circle cx="16.6" cy="7.4" r="2.1" fill="#ffffff"/>'
    ),
    # Kampf: kantige geballte Faust (4 Finger + Daumen + angeschrägte Basis)
    "Kampf": (
        '<rect x="6.5" y="6" width="2.2" height="6.8" rx="0.8" fill="#ffffff"/>'
        '<rect x="9.3" y="5.5" width="2.2" height="7.3" rx="0.8" fill="#ffffff"/>'
        '<rect x="12.1" y="5.5" width="2.2" height="7.3" rx="0.8" fill="#ffffff"/>'
        '<rect x="14.9" y="6.3" width="2.2" height="5.5" rx="0.8" fill="#ffffff"/>'
        '<rect x="11.2" y="11.2" width="6.2" height="2.4" rx="1" fill="#ffffff"/>'
        '<path d="M6.5 14H17.4V16.6L11.2 19L6.5 17.2Z" fill="#ffffff"/>'
    ),
    # Flug: geschwungener Flügel mit 3 getrennten Federn
    "Flug": (
        '<path d="M18.8 5.4C14.2 5.2 9.6 8 7.4 12.6L5.8 18.8L9.6 15.6C12.2 15.4 14.5 14.5 16.2 13.1H12.4C14.8 11.7 16.8 10.6 18 9.2H13.6C15.9 7.8 17.6 6.7 18.8 5.4Z" fill="#ffffff"/>'
    ),
    # Gift: flache Pfütze unten mit Beule + 2 schwebende Blasen darüber
    "Gift": (
        '<ellipse cx="12" cy="17.8" rx="7.2" ry="1.8" fill="#ffffff"/>'
        '<circle cx="12" cy="16.2" r="2.2" fill="#ffffff"/>'
        '<circle cx="9.6" cy="8.8" r="2.9" fill="#ffffff"/>'
        '<circle cx="15.2" cy="12.2" r="1.7" fill="#ffffff"/>'
    ),
    # Boden: schräge Rauten-Platte + Unterkante + 2 kleine quadratische Steinchen oben
    "Boden": (
        '<polygon points="12,9.8 18.8,13.6 12,17.4 5.2,13.6" fill="#ffffff"/>'
        '<path d="M5.4 15.6L12 19.3L18.6 15.6" fill="none" stroke="#ffffff" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
        '<rect x="7.4" y="5.6" width="2.4" height="2.4" fill="#ffffff"/>'
        '<rect x="12.4" y="6.8" width="1.6" height="1.6" fill="#ffffff"/>'
    ),
    # Gestein: facettierter Achteck-Fels
    "Gestein": (
        '<polygon points="9.2,5.4 14.8,5.4 18.6,9.2 18.6,14.8 14.8,18.6 9.2,18.6 5.4,14.8 5.4,9.2" fill="none" stroke="#ffffff" stroke-width="1.5"/>'
        '<polygon points="9.2,5.4 14.8,5.4 18.2,10.2 12,18.2 5.8,10.2" fill="#ffffff"/>'
    ),
    # Käfer: runder Käfer mit Halbkreis-Kopf, geteilten Flügeldecken & kleinem Mittelstück
    "Käfer": (
        '<path d="M8.4 8.2A4.4 3.6 0 0 1 15.6 8.2Z" fill="#ffffff"/>'
        '<path d="M7.6 9.4C5.8 11.4 5.8 16.4 9.8 18.4L10.8 11.2Z" fill="#ffffff"/>'
        '<path d="M16.4 9.4C18.2 11.4 18.2 16.4 14.2 18.4L13.2 11.2Z" fill="#ffffff"/>'
        '<rect x="11.1" y="13.2" width="1.8" height="1.4" rx="0.4" fill="#ffffff"/>'
        '<rect x="10.9" y="15.4" width="2.2" height="1.5" rx="0.4" fill="#ffffff"/>'
    ),
    # Geist: runder Geist mit 2 ovalen Augen & kleinen seitlichen Ärmchen
    "Geist": (
        '<path d="M12 5.4C8.4 5.4 6.8 8.4 6.8 12C6.8 12.6 5.6 13.1 4.6 13.8C5.4 14.9 6.6 14.7 7.6 14.7C8.4 16.8 10.2 18.6 12 18.6C13.8 18.6 15.6 16.8 16.4 14.7C17.4 14.7 18.6 14.9 19.4 13.8C18.4 13.1 17.2 12.6 17.2 12C17.2 8.4 15.6 5.4 12 5.4Z" fill="#ffffff"/>'
        '<ellipse cx="10.1" cy="10.6" rx="1.2" ry="2" fill="#5e3e5e"/>'
        '<ellipse cx="13.9" cy="10.6" rx="1.2" ry="2" fill="#5e3e5e"/>'
    ),
    # Stahl: 3 vernietete Metallplatten
    "Stahl": (
        '<polygon points="8.4,6 15.4,6 11.5,12.2 6.2,13.6" fill="#ffffff"/>'
        '<polygon points="16.2,7.2 18.6,13.6 13.6,17.8 12.4,11.6" fill="#ffffff"/>'
        '<polygon points="6.6,14.8 11.6,13.4 12.8,18.6" fill="#ffffff"/>'
        '<circle cx="10" cy="8.4" r="1" fill="#9396a3"/>'
        '<circle cx="15.4" cy="12.2" r="1" fill="#9396a3"/>'
    ),
    # Feuer: geschwungene Gen-9-Flamme mit innerem Bogen
    "Feuer": (
        '<path d="M12.4 4.6C15.2 7.8 17.6 10.4 17.6 14.1C17.6 17.4 15.1 19.6 12 19.6C8.9 19.6 6.4 17.4 6.4 14.1C6.4 11.4 8 9.2 9.8 7.5C9.9 9.2 10.7 10.2 11.4 10.4C11 8.2 11.6 6.2 12.4 4.6Z" fill="#ffffff"/>'
        '<path d="M11.6 18C9.8 17.6 8.8 16.2 9.1 14.4C9.4 13.1 10.4 12.2 11.4 11.4C11.2 13 12.2 14.2 13.2 15C13.9 15.7 13.6 17.8 11.6 18Z" fill="#e53a1d"/>'
    ),
    # Wasser: Tropfen mit hellem gebogenem Wellenausschnitt unten
    "Wasser": (
        '<path d="M12 4.6C12 4.6 6.8 10.6 6.8 14.4C6.8 17.4 9.1 19.6 12 19.6C14.9 19.6 17.2 17.4 17.2 14.4C17.2 10.6 12 4.6 12 4.6Z" fill="#ffffff"/>'
        '<path d="M9.1 14.6C9.5 16.6 10.8 17.6 12.2 17.6C13.6 17.6 14.7 16.8 15.1 15.4" fill="none" stroke="#2980c5" stroke-width="1.6" stroke-linecap="round"/>'
    ),
    # Pflanze: 3 spitze Grashalme
    "Pflanze": (
        '<polygon points="6.2,18.4 11.2,7.2 10.6,18.4" fill="#ffffff"/>'
        '<polygon points="10.4,18.4 15.6,5.6 14.2,18.4" fill="#ffffff"/>'
        '<polygon points="14.2,18.4 18.2,10.2 17.4,18.4" fill="#ffffff"/>'
    ),
    # Elektro: markanter Gen-9-Blitz
    "Elektro": (
        '<polygon points="11.2,4.8 16.8,4.8 13.4,10.8 16.8,10.8 10.2,19.4 11.8,12.8 8.2,12.8" fill="#ffffff"/>'
    ),
    # Psycho: dicker abgerundeter 6-zackiger Sternring (hohl)
    "Psycho": (
        '<path d="M12 5.4L14.2 7.8L17.4 8.2L16.4 11.4L17.4 14.6L14.2 15L12 17.4L9.8 15L6.6 14.6L7.6 11.4L6.6 8.2L9.8 7.8Z" '
        'fill="none" stroke="#ffffff" stroke-width="2.3" stroke-linejoin="round"/>'
    ),
    # Eis: weißes Sechseck mit 6 kleinen quadratischen Kristall-Spitzen
    "Eis": (
        '<polygon points="12,7.8 15.6,9.9 15.6,14.1 12,16.2 8.4,14.1 8.4,9.9" fill="#ffffff"/>'
        '<rect x="11" y="4.2" width="2" height="2.2" fill="#ffffff"/>'
        '<rect x="11" y="17.6" width="2" height="2.2" fill="#ffffff"/>'
        '<rect x="5.6" y="7.5" width="2" height="2.2" transform="rotate(-60 6.6 8.6)" fill="#ffffff"/>'
        '<rect x="16.4" y="14.3" width="2" height="2.2" transform="rotate(-60 17.4 15.4)" fill="#ffffff"/>'
        '<rect x="16.4" y="7.5" width="2" height="2.2" transform="rotate(60 17.4 8.6)" fill="#ffffff"/>'
        '<rect x="5.6" y="14.3" width="2" height="2.2" transform="rotate(60 6.6 15.4)" fill="#ffffff"/>'
    ),
    # Drache: symmetrischer gehörnter Drachenkopf mit seitlichen Schwingen
    "Drache": (
        '<path d="M12 19L9.6 15.2L9.2 10.6L10.4 5.4L12 8.8L13.6 5.4L14.8 10.6L14.4 15.2Z" fill="#ffffff"/>'
        '<path d="M8.6 14.8C6.6 14 5.8 11.8 6.8 9.8C7.1 11.6 7.8 12.6 8.8 13.2Z" fill="#ffffff"/>'
        '<path d="M15.4 14.8C17.4 14 18.2 11.8 17.2 9.8C16.9 11.6 16.2 12.6 15.2 13.2Z" fill="#ffffff"/>'
        '<circle cx="10.9" cy="12.2" r="0.85" fill="#5061a9"/>'
        '<circle cx="13.1" cy="12.2" r="0.85" fill="#5061a9"/>'
    ),
    # Unlicht: dicker weißer Halbmond/Auge mit vertikaler Pupille
    "Unlicht": (
        '<path d="M7.2 8.2A6.6 6.6 0 1 0 16.8 8.2C16.2 11.4 14.4 13.6 12 13.6C9.6 13.6 7.8 11.4 7.2 8.2Z" fill="#ffffff"/>'
        '<ellipse cx="12" cy="10.4" rx="1.15" ry="2.6" fill="#ffffff"/>'
    ),
    # Fee: Schmetterlings-/Schleifen-Symbol mit 2 Flügeln & 2 Bändern unten
    "Fee": (
        '<path d="M12 11.4C9.8 7 6.2 6.8 6.4 10.2C6.5 12.2 8.6 13.4 11.2 13.2Z" fill="#ffffff"/>'
        '<path d="M12 11.4C14.2 7 17.8 6.8 17.6 10.2C17.5 12.2 15.4 13.4 12.8 13.2Z" fill="#ffffff"/>'
        '<path d="M11.4 13.4L8.6 16.4L10.8 15.6L9.8 19L12 15.4L14.2 19L13.2 15.6L15.4 16.4L12.6 13.4Z" fill="#ffffff"/>'
    ),
}


def category_icon_badge(cat_de: str) -> str:
    """Klassisches Pokémon-Kategorie-Symbol (Physisch / Spezial / Status) als kompaktes Badge."""
    bg, bdr, inner = CATEGORY_ICONS_SVG.get(cat_de, CATEGORY_ICONS_SVG["Status"])
    lbl = html.escape(cat_de, quote=True)
    return (
        f'<span title="{lbl}" aria-label="{lbl}" '
        f'style="display:inline-flex;align-items:center;justify-content:center;'
        f'width:34px;height:21px;border-radius:6px;background:{bg};border:1.5px solid {bdr};'
        f'flex-shrink:0;box-shadow:0 1px 4px rgba(0,0,0,0.45);">'
        f'<svg width="26" height="18" viewBox="0 0 28 20" fill="none" xmlns="http://www.w3.org/2000/svg">{inner}</svg>'
        f'</span>'
    )


def shiny_icon_svg(size: int = 14, color: str = "#ffffff", cls: str = "st-ico") -> str:
    """Offizielles Pokémon-Shiny-Doppelstern-Symbol (großer Stern links unten, kleiner rechts oben)."""
    cls_attr = f' class="{cls}"' if cls else ""
    return (
        f'<svg{cls_attr} width="{size}" height="{size}" viewBox="0 0 24 24" fill="{color}" '
        f'style="display:inline-block;vertical-align:-0.12em;flex-shrink:0;" xmlns="http://www.w3.org/2000/svg">'
        f'<path d="M9.2 4.5 Q10.4 12.6 17.8 14.2 Q10.4 15.8 9.2 23.2 Q8.0 15.8 0.8 14.2 Q8.0 12.6 9.2 4.5 Z"/>'
        f'<path d="M17.6 1.0 Q18.4 5.4 23.0 6.4 Q18.4 7.4 17.6 11.8 Q16.8 7.4 12.2 6.4 Q16.8 5.4 17.6 1.0 Z"/>'
        f'</svg>'
    )


def type_icon_badge(type_de: str, label: str | None = None, *, size: int = 24) -> str:
    """Offizielles Gen-9-/Pokémon-HOME-Typ-Symbol im runden farbigen Badge."""
    col = TYPE_ICON_BG.get(type_de, "#9fa19f")
    inner = TYPE_ICONS_INNER.get(type_de, TYPE_ICONS_INNER["Normal"])
    lbl = html.escape(label or type_de, quote=True)
    ico_sz = max(12, int(round(size * 0.72)))
    return (
        f'<span title="{lbl}" aria-label="{lbl}" '
        f'style="display:inline-flex;align-items:center;justify-content:center;'
        f'width:{size}px;height:{size}px;border-radius:999px;background:{col};'
        f'flex-shrink:0;box-shadow:0 1px 4px rgba(0,0,0,0.45);">'
        f'<svg width="{ico_sz}" height="{ico_sz}" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">{inner}</svg>'
        f'</span>'
    )
