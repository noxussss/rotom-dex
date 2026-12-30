"""
Dynamische, kontextbezogene Rotom-Hinweise & Sprüche für den Shiny Living Dex.
Reagiert auf Start/Tageszeit, Tab-Wechsel, aktive Hunts (Legendäre, niedrige Odds, Over Odds),
Status-Filter, Ansichts-Wechsel, Regionen-Auswahl sowie Klicks auf Filter & Einstellungen.
"""

from __future__ import annotations

import random
from datetime import datetime
from typing import Any

from dex.edition_planner import SHINY_LOCKED_INFO


def _pick_non_repeating(options: list[str], last_msg: str) -> str:
    if not options:
        return ""
    pool = [m for m in options if m != last_msg] or options
    return random.choice(pool)


REGION_QUIPS_DE: dict[str, list[str]] = {
    "Kanto": [
        "Zurück zu den Wurzeln in Kanto! Die originalen 151 — pure Nostalgie!",
        "Kanto geladen! Wo alles begann — von Bisasam bis Mew!",
        "Kanto-Scanner aktiv! Glurak in Schwarz ist bis heute ein absoluter Klassiker!",
        "Willkommen in Kanto! 151 Ikonen warten auf ihre Glitzer-Checkliste!",
    ],
    "Johto": [
        "Auf nach Johto! Die Geburtsstunde der allerersten schillernden Pokémon!",
        "Johto geladen! Das rote Garados am See des Zorns war erst der Anfang!",
        "Gold- & Silber-Vibes! Nachtara mit blauen Ringen ist einfach unschlagbar!",
        "Johto-Scanner aktiv — 100 zeitlose Klassiker auf einen Blick!",
    ],
    "Hoenn": [
        "Hoenn-Scanner aktiv! Hoffentlich genug Wasser-Pokémon dabei — 7.8/10!",
        "Willkommen in Hoenn! Rayquaza in Schwarz gehört in jede Sammlung!",
        "Hoenn geladen! Metagross in Silber-Gold — eines der besten Shinys überhaupt!",
        "Ab nach Hoenn! Zwischen Schlotberg und Tiefsee funkelt es gewaltig!",
    ],
    "Sinnoh": [
        "Sinnoh im Fokus — meine alte Heimat aus der Alten Villa! Bzzzt!",
        "Sinnoh geladen! Kraterberg-Energie auf Maximum — los geht's!",
        "Willkommen in Sinnoh! Vergiss bloß nicht, vor Giratina zu speichern!",
        "Sinnoh-Scanner aktiv! Ob PokéRadar oder Untergrund — hier knistert's!",
    ],
    "Einall": [
        "Einall-Scanner aktiv! 156 brandneue Arten — damals eine riesige Überraschung!",
        "Willkommen in Einall! Maxax in Schwarz ist ein echtes Prestige-Shiny!",
        "Einall geladen! Zwischen Stratos City und Drachenstiege warten echte Perlen!",
        "Ab nach Einall! Reshiram, Zekrom & Kyurem stehen unter Hochspannung!",
    ],
    "Kalos": [
        "Bonjour Kalos! Hier funkeln sogar Mega-Entwicklungen mit Stil!",
        "Kalos geladen! Quajutsu in Schwarz — einfach très chic!",
        "Kalos-Scanner aktiv! Zwischen Kontaktsafari und Massenbegegnungen geht's rund!",
        "Willkommen in Kalos! Zeit für ein bisschen Shiny-Eleganz aus Illumina City!",
    ],
    "Alola": [
        "Alola! Hier habe ich als Rotom-Pokédex meine große Karriere gestartet! Bzzzt!",
        "Alola geladen! Sonne, Strand und Ultrabestien direkt aus der Ultrapforte!",
        "Inselwanderschaft aktiv! Alola-Formen und Schutzpatrone warten auf dich!",
        "Alola-Scanner bereit! SOS-Ketten auf Maximum — lass es funkeln!",
    ],
    "Galar": [
        "Galar-Scanner aktiv! Zeit für ein paar Dynamax-Abenteuer in den Kronen-Schneelanden!",
        "Willkommen in Galar! Naturzone-Wetter: 100 % Chance auf Shiny-Funken!",
        "Galar geladen! Hier strahlen sogar Gigadynamax-Riesen um die Wette!",
        "Ab nach Galar! Barrikadax in Neon-Pink ist einfach ein Hingucker!",
    ],
    "Hisui": [
        "Zeitsprung nach Hisui! Hörst du auch schon das legendäre Shiny-Klingeln?",
        "Hisui geladen! Massive Aufläufe und Alpha-Shinys — mein absoluter Favorit!",
        "Willkommen im alten Sinnoh! In Hisui verpasst man kein einziges Glitzern!",
        "Hisui-Scanner aktiv! Hisui-Zorua in Eisblau ist pure Magie!",
    ],
    "Paldea": [
        "Paldea-Scanner aktiv! Picknick-Tisch raus, Schillerkraft-Sandwich drauf und los!",
        "Willkommen in Paldea! Zwischen Zone Null und Paradox-Pokémon funkelt's gewaltig!",
        "Paldea geladen! Alle Shinys direkt in der Overworld — Augen weit auf!",
        "Ab nach Paldea! Koraidon, Miraidon und die Schätze des Unheils im Visier!",
    ],
}


def greeting_message(
    *,
    caught: int,
    total: int,
    pct: float,
    lang: str,
    last_msg: str = "",
) -> str:
    remaining = max(0, total - caught)
    hour = datetime.now().hour
    if lang == "en":
        msgs = [
            f"Rotom OS online! {caught} Shinies logged — ready for today's hunt?",
            f"All scanners calibrated! Only {remaining} Shinies left to 100%!",
            f"{pct:.1f}% National Dex complete — your collection is sparkling!",
            "Welcome back, Shiny Hunter! Which sparkle are we chasing today?",
            f"Full voltage! {caught} of {total} secured — let's make it shine!",
        ]
        if hour >= 22 or hour < 5:
            msgs.append("Late-night Shiny hunting? Perfect time for lucky sparkles!")
        elif 5 <= hour < 11:
            msgs.append("Good morning! Ready for an early-bird Shiny?")
        return _pick_non_repeating(msgs, last_msg)

    msgs = [
        f"Willkommen zurück! {caught} Shinys im Speicher — bereit für die nächste Jagd?",
        f"Rotom-OS hochgefahren! Noch {remaining} glitzernde Einträge bis 100 %!",
        "Alle Scanner kalibriert! Welches Shiny ziehen wir heute an Land?",
        f"{pct:.1f} % National-Dex — deine Sammlung strahlt schon heller als ein Blitz!",
        f"System bereit! {caught} von {total} im Kasten — los geht's!",
        "Bzzzt! Energie auf 100 % — mein Bauchgefühl sagt, heute glitzert noch was!",
        f"Schillerpin poliert, Radar scharf! {caught} Treffer stehen schon im Log!",
        f"Hochspannung im Pokédex! Nur noch {remaining} Lücken bis zur perfekten Sammlung!",
    ]
    if hour >= 22 or hour < 5:
        msgs.extend([
            "Nachtschicht beim Shiny-Hunten? Die späten Stunden bringen oft Glück!",
            "Späte Stunde, scharfer Radar — nachts fallen die besten Shinys!",
            "Nachtmodus bereit — ich halte wachsam Ausschau nach dem nächsten Funkeln!",
        ])
    elif 5 <= hour < 11:
        msgs.extend([
            "Guten Morgen! Ein frisches Shiny zum Start in den Tag?",
            "Frühaufsteher-Bonus aktiv! Perfekte Zeit für ein schnelles Glitzern!",
            "Kaffee? Ich nehme 230 Volt — bereit für den ersten Hunt des Tages!",
        ])
    elif 18 <= hour < 22:
        msgs.extend([
            "Feierabend-Hunt! Mach's dir gemütlich — ich zähle die Encounters mit!",
            "Perfekte Abendstimmung für ein entspanntes Shiny-Hunting!",
            "Abend-Scan aktiv — hol dir noch ein Glitzern vor dem Schlafengehen!",
        ])
    return _pick_non_repeating(msgs, last_msg)


def hunts_tab_message(
    active_hunts: list[dict[str, Any]],
    cat_by_id: dict[str, dict[str, Any]],
    *,
    lang: str,
    last_msg: str = "",
) -> str:
    if not active_hunts:
        opts = (
            [
                "Der Radar ist noch leer — starte unten deinen nächsten Shiny-Hunt!",
                "Aktuell keine aktiven Hunts. Welches Ziel nehmen wir ins Visier?",
                "Keine laufende Jagd — Zeit, ein neues Traum-Shiny auf den Radar zu setzen!",
            ]
            if lang == "de"
            else ["Radar is clear — start your next Shiny Hunt below!"]
        )
        return _pick_non_repeating(opts, last_msg)

    items = [cat_by_id.get(h["entry_id"]) for h in active_hunts]
    valid_pairs = [(h, it) for h, it in zip(active_hunts, items) if it is not None]
    candidates: list[str] = []

    # 1. All active hunts are Legendary / Mythical
    if valid_pairs and all(it.get("is_legendary") or it.get("is_mythical") for _, it in valid_pairs):
        if lang == "de":
            candidates.extend([
                "Nur Legendäre auf dem Radar?! Ganz schön ambitioniert — ich drücke alle Schaltkreise!",
                "Pure Legenden-Jagd! Vergiss bloß nicht, vorher zu speichern!",
                f"{len(valid_pairs)} legendäre Ziele gleichzeitig — hier knistert die Luft vor Energie!",
                "Ausschließlich legendäre Kaliber! Wenn eins davon glitzert, explodiert mein Display!",
            ])
        else:
            candidates.append("All active hunts are Legendaries?! Bold choice — fingers crossed!")

    # 2. Over Odds hunt
    over_odds = [
        (h, it) for h, it in valid_pairs
        if int(h.get("odds_denom", 4096)) > 1 and int(h.get("encounters", 0)) >= int(h.get("odds_denom", 4096))
    ]
    if over_odds:
        h, it = random.choice(over_odds)
        nm = it["name_de"] if lang == "de" else it["name_en"]
        enc = int(h.get("encounters", 0))
        if lang == "de":
            candidates.extend([
                f"{nm} ist schon bei {enc:,} Versuchen (Over Odds) — mein Sensor spürt es, gleich glitzert es!",
                f"Durchhalten bei {nm}! Nach {enc:,} Encountern ist das Shiny längst überfällig!",
            ])
        else:
            candidates.append(f"{nm} is over odds at {enc:,} encounters — sparkle incoming!")

    # 3. Very low / favorable odds (<= 1:300, e.g. Dynamax Adventure 1:100)
    low_odds = [
        (h, it) for h, it in valid_pairs
        if 1 < int(h.get("odds_denom", 4096)) <= 300
    ]
    if low_odds:
        h, it = random.choice(low_odds)
        nm = it["name_de"] if lang == "de" else it["name_en"]
        od = int(h.get("odds_denom", 100))
        if lang == "de":
            candidates.extend([
                f"{nm} bei 1:{od} Odds — richtig starke Chancen, das könnte schnell gehen!",
                f"1:{od} bei {nm}! Die Wahrscheinlichkeit arbeitet voll für dich!",
            ])
        else:
            candidates.append(f"{nm} at 1:{od} odds — great chances for a quick sparkle!")

    # 4. Full odds (>= 4096)
    full_odds = [
        (h, it) for h, it in valid_pairs
        if int(h.get("odds_denom", 0)) >= 4096
    ]
    if full_odds:
        h, it = random.choice(full_odds)
        nm = it["name_de"] if lang == "de" else it["name_en"]
        od = int(h.get("odds_denom", 4096))
        if lang == "de":
            candidates.extend([
                f"{nm} auf 1:{od:,} Full Odds? Maximaler Respekt für deine Geduld!",
                f"Oldschool-Resets bei {nm} (1:{od:,}) — wenn das glitzert, ist das pure Ekstase!",
            ])

    if not candidates:
        candidates = (
            [
                f"{len(active_hunts)} aktive Hunts auf dem Radar — volle Energie voraus!",
                "Hunt-Radar aktiv! Jeder Klick bringt dich näher ans nächste Shiny!",
                "Alle Counter stehen bereit — heute ist ein guter Tag für einen Treffer!",
            ]
            if lang == "de"
            else [f"{len(active_hunts)} active hunts on radar — good luck!"]
        )

    return _pick_non_repeating(candidates, last_msg)


def tab_switch_message(tab_name: str, *, caught: int, total: int, pct: float, lang: str, last_msg: str = "") -> str:
    if tab_name in ("Attacken-Dex", "Move Dex"):
        opts = (
            [
                "Attacken-Dex geladen! Alle 920 Attacken von Gen 1 bis Gen 9 auf einen Blick!",
                "Kampf-Datenbank aktiv! Filtere nach Typ, Physisch/Spezial/Status oder sortiere nach Stärke!",
                "Bzzzt! Zeit für Taktik — ob Trugschlag, Pilzspore oder Donnerblitz, hier findest du jede Attacke!",
                "Attacken-Scanner bereit! Welche Move-Kombination planst du für dein nächstes Fang-Team?",
            ]
            if lang == "de"
            else ["Move Dex ready! Filter all 920 moves by type, category, generation or power!"]
        )
        return _pick_non_repeating(opts, last_msg)

    if tab_name in ("Editions-Planer", "Edition Planner"):
        opts = (
            [
                "Editions-Planer aktiv! Wähle dein Spiel und wir spüren alle offenen Shinys darin auf!",
                "Taktik-Visor kalibriert! Zeit, deine nächste Jagd gezielt nach Edition zu planen!",
                "Welche Edition läuft heute? Ich zeige dir sofort die besten offenen Ziele — inkl. Shiny-Lock-Check!",
                "Bzzzt! Kein planloses Suchen mehr — wähle eine Edition und starte direkt deinen nächsten Hunt!",
            ]
            if lang == "de"
            else ["Edition Planner online! Pick your game to see all open Shiny targets!"]
        )
        return _pick_non_repeating(opts, last_msg)

    if tab_name in ("Rotom-Studio", "Rotom Studio"):
        return studio_action_message("tab", "", lang=lang, last_msg=last_msg)

    if tab_name in ("Fundort-Dex", "Location Dex"):
        opts = (
            [
                "Karten-Radar online! Wähl eine HOME-Edition und klick einfach einen Ort auf der Map an!",
                "Fundort-Dex bereit! Alle Paldea-, Kitakami-, Hisui-, Galar-, Sinnoh- und Kanto-Karten geladen!",
                "Bzzzt! Satelliten-Scan aktiv — tipp auf einen Pin und ich zeig dir jedes fangbare Pokémon mit Chance & Bedingungen!",
                "DLC-Karten und alle 5 Hisui-Gebiete sind direkt oben umschaltbar — wohin reisen wir zuerst?",
            ]
            if lang == "de"
            else ["Location Dex online! Pick any HOME-compatible game and click a map pin to inspect spawns!"]
        )
        return _pick_non_repeating(opts, last_msg)

    if tab_name in ("Fähigkeiten-Dex", "Ability Dex"):
        opts = (
            [
                "Fähigkeiten-Datenbank geladen! Alle 315 Fähigkeiten inkl. Versteckter Fähigkeiten auf einen Blick!",
                "Bzzzt! Tipp für Shiny-Hunter: Mit „Flammkörper“ schlüpfen Masuda-Eier doppelt so schnell!",
                "Suchst du „Synchro“, „Magnetfalle“ oder „Feuchtigkeit“? Einfach filtern und alle Träger-Pokémon ansehen!",
                "Alle Fähigkeiten von Gen 3 bis Gen 9 sauber sortiert — klick auf eine Fähigkeit für alle passenden Pokémon!",
            ]
            if lang == "de"
            else ["Ability Dex loaded! All 315 abilities including Hidden Abilities at a glance!"]
        )
        return _pick_non_repeating(opts, last_msg)

    if tab_name in ("Item-Dex", "Item Dex"):
        opts = (
            [
                "Item-Archiv geöffnet! Von Pokébällen über Mega-Steine bis zu Beeren — alles griffbereit!",
                "Bzzzt! Vergiss den Schillerpin nicht — das wichtigste Basis-Item für jeden Shiny-Hunter!",
                "Pokébälle, Entwicklungs-Steine, Kampf-Items & Medizin sauber nach Kategorien sortiert!",
                "Stöber durch über 2.000 Items — fahr mit der Maus über eine Karte für die komplette Beschreibung!",
            ]
            if lang == "de"
            else ["Item Dex open! Browse Poké Balls, Evolution Stones, Held Items, Berries, and more!"]
        )
        return _pick_non_repeating(opts, last_msg)

    if tab_name in ("Auswertungen", "Analytics"):
        opts = (
            [
                f"Statistiken geladen! {pct:.1f} % National-Dex — beeindruckende Quote!",
                "Zeit für harte Zahlen — mal sehen, welche Region als Nächstes auf 100 % springt!",
                "Daten-Analyse bereit! Deine Typen- und Methoden-Auswertung wartet!",
                "Diagramme frisch gerendert — deine Shiny-Kurve kann sich echt sehen lassen!",
                "Zahlen, Fakten, Fortschritt! Hier siehst du genau, wo die meisten Shinys herkommen!",
            ]
            if lang == "de"
            else [f"Analytics ready! {pct:.1f}% National Dex — impressive progress!"]
        )
        return _pick_non_repeating(opts, last_msg)

    opts = (
        [
            f"Zurück in deiner Shiny-Galerie — {caught} funkelnde Einträge am Start!",
            f"Alle {total} Einträge auf einem Blick — einfach drauflos scrollen!",
            "Living-Dex-Ansicht bereit! Klick ein Pokémon an für den 3D-Scan!",
            "Willkommen zurück im Haupt-Dex — Suchleiste, Filter und Radar stehen bereit!",
            f"{caught} Shinys leuchten dir entgegen — welches holen wir als Nächstes dazu?",
        ]
        if lang == "de"
        else [f"Back to your Shiny Gallery — {caught} sparkles logged!"]
    )
    return _pick_non_repeating(opts, last_msg)


def status_change_message(
    status: str,
    *,
    caught: int,
    missing: int,
    wishlist_count: int = 0,
    lang: str,
    last_msg: str = "",
) -> str:
    if status == "Wunschliste":
        if wishlist_count == 0:
            opts = (
                [
                    "Deine Wunschliste ist noch leer — öffne einfach ein Pokémon und klick oben auf ☆ Wunschliste!",
                    "Noch keine Favoriten gepinnt! Markiere deine Traum-Shinys mit dem Stern-Button im Pokédex-Eintrag!",
                    "Hier ist noch Platz für deine nächsten Traum-Shinys — ein Klick auf den Stern genügt!",
                ]
                if lang == "de"
                else ["Your Wishlist is empty — open any Pokémon and pin it with ☆ Wishlist!"]
            )
        else:
            opts = (
                [
                    f"Herzchen-Radar aktiv! Deine {wishlist_count} gepinnten Traum-Shinys auf einen Blick!",
                    f"Persönliche Wunschliste geöffnet — {wishlist_count} absolute Favoriten warten auf ihren Glitzer-Moment!",
                    f"Diese {wishlist_count} Pokémon stehen ganz oben auf deiner Liste — perfektes Futter für den nächsten Hunt!",
                    f"VIP-Sammlung geladen! Welches deiner {wishlist_count} Wunsch-Shinys schnappen wir uns zuerst?",
                    "Bzzzt! Pure Vorfreude — hier sind alle deine markierten Lieblings-Ziele versammelt!",
                ]
                if lang == "de"
                else [f"Wishlist active — {wishlist_count} pinned dream Shinies ready for your next hunt!"]
            )
    elif status == "Gefangen":
        opts = (
            [
                f"Nur deine {caught} gefangenen Shinys — pure Gold-Kollektion!",
                "Hier glitzert wirklich jedes einzelne Pokémon — starker Anblick!",
                f"{caught} Trophäen auf einen Blick — da kann man richtig stolz sein!",
                "Schau dir diesen Glanz an — jede einzelne Karte hart erarbeitet!",
                "Best-of-Galerie aktiv! 100 % Trefferquote auf dem Bildschirm!",
            ]
            if lang == "de"
            else [f"Showing all {caught} caught Shinies — pure sparkle collection!"]
        )
    elif status == "Offen":
        opts = (
            [
                f"Noch {missing} offene Ziele — welches schnappen wir uns als Nächstes?",
                f"Ziel-Radar auf fehlende Shinys gestellt! {missing} warten noch auf dich!",
                "Alle offenen Lücken im Blick — perfekte Inspiration für den nächsten Hunt!",
                f"Jagdliste geöffnet: {missing} Kandidaten warten noch auf ihr Glitzern!",
                "Fokus auf die fehlenden Einträge — Schritt für Schritt Richtung 100 %!",
            ]
            if lang == "de"
            else [f"{missing} missing Shinies left — pick your next target!"]
        )
    else:
        opts = (
            [
                "Kompletter Überblick — gefangene und offene Pokémon vereint!",
                "Gesamtansicht aktiv — der komplette National-Dex vor deinen Augen!",
                "Alles auf einmal — hier siehst du deine Erfolge und nächsten Ziele nebeneinander!",
            ]
            if lang == "de"
            else ["Full view active — caught and missing Pokémon combined!"]
        )
    return _pick_non_repeating(opts, last_msg)


def sprite_mode_message(sprite_mode: str, *, lang: str = "de", last_msg: str = "") -> str:
    if lang == "en":
        if sprite_mode == "normal":
            return "Switched to Normal 3D models — classic Pokédex view!"
        return "Back to Shiny 3D models — let the sparkles shine!"
    if sprite_mode == "normal":
        return _pick_non_repeating([
            "Normal-Ansicht aktiviert! Alle Pokémon zeigen sich jetzt in ihren klassischen Originalfarben!",
            "Klassik-Pokédex-Modus an — alle normalen 3D-Modelle in voller Pracht!",
            "Bzzzt! Shiny-Filter kurz aus — perfekt zum Vergleichen der Original-Designs!",
        ], last_msg)
    return _pick_non_repeating([
        "Shiny-Ansicht wieder aktiv! Jetzt funkelt der gesamte Rotom Dex wieder in voller Pracht!",
        "Zurück zu den schillernden 3D-Modellen — genau so lieben wir's! Bzzzt!",
        "Glitzer-Modus an! Alle Shiny-Varianten wieder im Scheinwerferlicht!",
    ], last_msg)


def view_mode_message(mode: str, *, lang: str, last_msg: str = "") -> str:
    table = {
        "Karten": [
            "Große Galerie-Karten — perfekt, um jedes Shiny im Detail zu bewundern!",
            "Karten-Modus aktiv — große Sprites und alle Typen auf einen Blick!",
            "Schaufenster-Ansicht! Hier kommt jedes 3D-Modell richtig zur Geltung!",
            "Galerie-Modus geladen — entspannt stöbern und genießen!",
        ],
        "Kompakt": [
            "Kompakt-Modus aktiv — maximale Dichte für echte Speed-Scanner!",
            "8 Kacheln pro Zeile — perfekt zum schnellen Durchstöbern ganzer Regionen!",
            "Turbo-Überblick! So viele Pokémon auf einen Blick schaffen nur meine Schaltkreise!",
            "Kompakt-Raster bereit — ideal, um Lücken in Sekunden aufzuspüren!",
        ],
        "Boxen": [
            "Pokémon-HOME-Box-Ansicht aktiv! Exakt 30 Plätze im 6×5-Raster — perfekt zum 1:1-Abgleich!",
            "Box-Modus geladen! Jede volle 30er-Box leuchtet direkt in Gold!",
            "Bzzzt! Genau wie auf deiner Switch — 30 Pokémon pro Box sauber durchgezählt!",
        ],
        "Familien": [
            "Entwicklungsreihen-Ansicht aktiv! Alle Pokémon sauber nach Evolutions-Familien gruppiert!",
            "Hier siehst du auf einen Blick, in welcher Entwicklungsreihe noch genau ein Shiny fehlt!",
            "Familien-Modus bereit — komplette Reihen strahlen direkt mit goldenem Rahmen!",
        ],
        "Vitrine": [
            "Trophäen-Vitrine geöffnet! Extra-große 3D-Modelle mit Fang-Plakette im Scheinwerferlicht!",
            "Schaukasten-Modus aktiv — hier kommt jedes einzelne Shiny wie im Museum zur Geltung!",
            "Bzzzt! Pure Galerie-Ästhetik — perfekte Ansicht, um deine Sammlung zu bewundern!",
        ],
        "Liste": [
            "Listen-Ansicht — schön ordentlich wie eine echte Pokédex-Datenbank!",
            "Zeilen-Modus aktiv — Region, Typen und Methode sauber nebeneinander!",
            "Archiv-Modus geladen — kompakt, strukturiert und blitzschnell lesbar!",
            "Listen-Ansicht bereit — perfekt zum Vergleichen deiner Fang-Methoden!",
        ],
        "Tabelle": [
            "Tabellen-Editor bereit — ideal zum schnellen Nachtragen von Editionen & Methoden!",
            "Batch-Modus aktiv — vergiss unten nicht auf Speichern zu klicken!",
            "Datenbank-Tabelle geöffnet — hier kannst du mehrere Shinys in Rekordzeit pflegen!",
            "Power-User-Modus! Einfach direkt in den Zellen bearbeiten!",
        ],
    }
    if lang == "en":
        return f"Switched to {mode} view!"
    return _pick_non_repeating(table.get(mode, ["Ansicht gewechselt!"]), last_msg)


def filter_open_message(*, active_count: int, lang: str, last_msg: str = "") -> str:
    if lang == "en":
        return "Filter panel open — narrow down by region, type, form, or method!"
    if active_count > 0:
        opts = [
            f"Filter-Konsole offen — aktuell sind {active_count} Filter aktiv!",
            f"Scanner-Einstellungen bereit! {active_count} aktive Filter lassen sich hier feinjustieren.",
            "Feintuning-Zeit! Passe deine aktiven Filter an oder setze sie mit einem Klick zurück.",
        ]
    else:
        opts = [
            "Filter-Konsole offen — wonach suchen wir heute? Region, Typ oder Legendäre?",
            "Scanner-Filter bereit! Kombiniere Regionen, Typen, Formen oder Fang-Methoden!",
            "Zeit, das Netz enger zu ziehen — stell dir deinen Wunsch-Filter zusammen!",
            "Filter-Menü aktiviert! Tipp: Du kannst hier auch Regional-, Alternativ- & Mega-Formen einblenden!",
        ]
    return _pick_non_repeating(opts, last_msg)


def settings_open_message(*, lang: str, last_msg: str = "") -> str:
    if lang == "en":
        return "System settings open — switch language, toggle hints, or backup your CSV!"
    opts = [
        "System-Einstellungen offen — Sprache wechseln, CSV sichern oder mich stummschalten (bitte nicht!).",
        "Rotom-OS-Konsole bereit! Hier findest du Sprache, Hinweise und deinen CSV Import/Export.",
        "Einstellungen geöffnet — vergiss ab und zu ein CSV-Backup deiner Sammlung nicht!",
        "Schaltzentrale aktiv! Alles für Sprache, Backup und Rotom-Hinweise an einem Ort.",
    ]
    return _pick_non_repeating(opts, last_msg)


def filter_change_message(
    special: str,
    regions: list[str],
    types: list[str],
    *,
    forms: list[str] | None = None,
    lang: str,
    last_msg: str = "",
) -> str:
    if lang == "en":
        if len(regions) == 1:
            return f"Scanner locked onto {regions[0]} — happy hunting!"
        return "Scanner filters updated — showing matching entries!"

    if special == "Nur Legendäre":
        return _pick_non_repeating([
            "Legenden-Filter aktiv — hier versammeln sich die ganz Großen!",
            "Nur Legendäre auf dem Schirm — bereit für echte Prestige-Shinys!",
            "Götter, Wächter und Box-Legenden — maximale Aura auf dem Radar!",
        ], last_msg)
    if special == "Sagenumwobene Pokémon":
        return _pick_non_repeating([
            "Sagenumwobene Pokémon isoliert — Legendäre, Mysteriöse, Ultrabestien & Paradox-Ikonen auf einen Blick!",
            "Premierball-Alarm!! Alle Sagenumwobenen Pokémon sind auf dem Radar versammelt!",
            "Maximale Prestige-Aura! Hier tummeln sich alle Legenden, Mysteriösen, Ultrabestien & Paradox-Pokémon!",
        ], last_msg)
    if special == "Nur Mysteriöse":
        return _pick_non_repeating([
            "Mysteriöse Pokémon gefiltert — einige der seltensten Einträge überhaupt!",
            "Seltener Besuch auf dem Radar — Mysteriöse Pokémon im Fokus!",
            "Mew, Celebi, Jirachi & Co. — echte Raritäten auf einen Blick!",
        ], last_msg)
    if special == "Ultrabestien":
        return _pick_non_repeating([
            "Ultrapforte geöffnet! Alle Ultrabestien auf dem Scanner isoliert!",
            "Achtung, Fremdenergie aus einer anderen Dimension — Ultrabestien geladen!",
            "Bzzzt! Ultraball bereithalten — diese Gäste kommen nicht aus unserer Welt!",
        ], last_msg)
    if special == "Paradox-Pokémon":
        return _pick_non_repeating([
            "Zone-Null-Protokoll aktiv! Vergangenheit & Zukunft treffen aufeinander!",
            "Paradox-Pokémon geladen — die Zeitlinien knistern gewaltig!",
            "Schlotzen oder Chrome? Alle Paradox-Shinys von Karmesin & Purpur auf einen Blick!",
        ], last_msg)
    if len(regions) == 1 and regions[0] in REGION_QUIPS_DE:
        return _pick_non_repeating(REGION_QUIPS_DE[regions[0]], last_msg)
    if regions:
        reg_str = ", ".join(regions[:2]) + (" …" if len(regions) > 2 else "")
        return _pick_non_repeating([
            f"Scanner auf {reg_str} fokussiert — gute Jagd!",
            f"Ab nach {reg_str}! Alle Einträge der gewählten Regionen geladen!",
            f"Reise-Modus: {reg_str} — alle regionalen Shinys stehen bereit!",
        ], last_msg)
    if types:
        t_str = " / ".join(types[:2])
        return _pick_non_repeating([
            f"Typ-Filter auf {t_str} gestellt — farblich perfekt sortiert!",
            f"Alle {t_str}-Pokémon auf dem Scanner isoliert!",
            f"Fokus auf Typ {t_str} — starke Auswahl für die nächste Jagd!",
        ], last_msg)
    if forms and any(f != "Basis" for f in forms):
        return _pick_non_repeating([
            "Sonderformen aktiviert — jetzt zeigen sich auch Regional-, Alternativ- & Mega-Formen!",
            "Formen-Scanner erweitert — noch mehr Shiny-Varianten auf dem Schirm!",
            "Alle Formen auf einen Blick — perfekt für einen echten 100 %-Living-Dex!",
        ], last_msg)
    return _pick_non_repeating([
        "Filter aktualisiert — Scanner zeigt nur noch die passenden Treffer!",
        "Suchparameter angepasst — alle passenden Einträge sind bereit!",
        "Radar neu kalibriert — Ergebnisse sofort aktualisiert!",
    ], last_msg)


def options_change_message(*, lang: str, last_msg: str = "") -> str:
    opts = (
        [
            "System-Einstellungen aktualisiert — alles läuft auf Hochspannung!",
            "Optionen übernommen — Rotom-OS ist optimal eingestellt!",
            "Gespeichert! Meine Schaltkreise schnurren wie ein zufriedenes Mauzi!",
        ]
        if lang == "de"
        else ["System settings updated — Rotom OS running at full voltage!"]
    )
    return _pick_non_repeating(opts, last_msg)


def rotom_notes_toggle_message(enabled: bool, *, lang: str = "de", last_msg: str = "") -> str:
    if lang == "en":
        opts = (
            [
                "BZZZT! Voice module back online — I missed chatting with you!",
                "I can speak again! Did I miss any sparkles while I was muted?",
                "Mic check: one, two, BZZZT! Rotom is back on air!",
            ]
            if enabled
            else [
                "Okay, okay… going silent! You know where the switch is if you miss me!",
                "Mute mode activated! My eyes will still keep watch over your Shinies!",
                "Radio silence engaged… wake me up when something sparkles!",
            ]
        )
        return _pick_non_repeating(opts, last_msg)

    if enabled:
        opts = [
            "BZZZT!! Endlich darf ich wieder reden! Ich dachte schon, ich platze vor lauter Fakten!",
            "Stimme zurück!! Hab ich was verpasst? Hast du heimlich ein Shiny gefangen?!",
            "Wieder auf Sendung! Sprachmodul auf 100 % — schön, wieder mit dir zu plaudern!",
            "Juhu, aus dem Stumm-Modus befreit! Jetzt gibt's wieder volle Rotom-Unterstützung!",
            "Mikrofon-Check: Eins, zwei, BZZZT! Rotom ist wieder live im Pokédex!",
        ]
    else:
        opts = [
            "Okay, okay… ich bin schon still! Falls du mich vermisst, weißt du ja, wo der Schalter ist!",
            "Stumm-Modus aktiviert! Ich schaue ab jetzt nur noch schweigend zu — viel Glück beim Hunten!",
            "Bzzzt… Sprachmodul deaktiviert! Meine Augen bleiben aber natürlich trotzdem wachsam!",
            "Alles klar, Funkstille! Ich halte die Klappe — weck mich einfach wieder auf, wenn's glitzert!",
            "Schade, ich hatte gerade noch einen richtig guten Spruch auf Lager… na gut, Funkstille!",
        ]
    return _pick_non_repeating(opts, last_msg)


def search_message(
    query: str,
    match_count: int,
    *,
    first_name: str = "",
    lang: str = "de",
    last_msg: str = "",
) -> str:
    q = query.strip()
    if not q:
        return ""
    if lang == "en":
        if match_count == 0:
            return f'No matches for "{q}" — check for typos or active filters!'
        if match_count == 1:
            return f"Direct hit! Found {first_name or q} — click to open the 3D scan!"
        return f'Scanner found {match_count} matches for "{q}"!'

    if match_count == 0:
        opts = [
            f'Hmm, „{q}“ taucht im Scanner nicht auf — vielleicht ein kleiner Buchstabendreher?',
            f'Kein Treffer für „{q}“! Prüf mal kurz, ob oben noch ein Filter aktiv ist!',
            f'Null Treffer für „{q}“ — selbst meine Datenbank kennt dieses Pokémon noch nicht!',
        ]
    elif match_count == 1:
        nm = first_name or q
        opts = [
            f"Volltreffer! {nm} eindeutig im Scanner lokalisiert — klick drauf für den 3D-Scan!",
            f"Präzisionssuche erfolgreich! {nm} steht direkt vor dir!",
            f"Gefunden! {nm} springt sofort ins Bild — bereit für alle Infos!",
        ]
    else:
        opts = [
            f'Scanner findet {match_count} Treffer für „{q}“ — blitzschnell aussortiert!',
            f'{match_count} passende Einträge zu „{q}“ geladen — such dir dein Ziel aus!',
            f'Bzzzt! {match_count} Pokémon passen auf „{q}“ — volle Übersicht!',
        ]
    return _pick_non_repeating(opts, last_msg)


def eye_poke_message(
    poke_count: int,
    *,
    caught: int,
    total: int,
    lang: str,
    last_msg: str = "",
) -> str:
    if lang == "en":
        opts = [
            "BZZZT! Hey, careful with the optical sensors!",
            "Hehe, that tickles my circuits!",
            "Eye boop for Shiny luck? +10% imaginary odds activated!",
            "Whoa! Don't poke me or I'll hide your Shiny Charm... just kidding!",
            f"Yes, I'm awake! All {caught} of your Shinies are safe and sound!",
        ]
        return _pick_non_repeating(opts, last_msg)

    if poke_count == 1:
        opts = [
            "BZZZT!! Hey, nicht direkt in die Augen pieksen!",
            "Huch?! Meine Opto-Sensoren sind doch kein Touchscreen!",
            "Achtung, Hochspannung! Einmal antippen bringt aber angeblich Shiny-Glück!",
        ]
        return _pick_non_repeating(opts, last_msg)

    if poke_count >= 5 and poke_count % 5 == 0:
        opts = [
            f"Schon {poke_count}× gepiekst?! Du hast eindeutig mehr Ausdauer als beim Soft-Resetten!",
            f"Pieks-Combo ×{poke_count}! Wenn du so weiterklickst, lade ich mich auf 10.000 Volt auf!",
            f"{poke_count} Augen-Boops! Glückwunsch, du hast den geheimen Rotom-Geduldstest bestanden!",
        ]
        return _pick_non_repeating(opts, last_msg)

    opts = [
        "Hihi, das kitzelt an den Schaltkreisen! Hör auf — oder mach weiter!",
        "Augen-Boop für Shiny-Glück? +10 % imaginäre Odds aktiviert! Bzzzt!",
        "Noch einmal pieksen und ich verstecke deinen Schillerpin... kleiner Scherz!",
        "Aua! Kurzschluss im linken Opto-Sensor! ... Okay, geht schon wieder.",
        f"Ja ja, ich bin hellwach! Alle {caught} von {total} Shinys sind sicher im Speicher!",
        "Hey! Ich bin ein hochmoderner Rotom-Pokédex, kein Stressball!",
        "Bzzzt! Hast du gerade versucht, ein Shiny aus meinen Augen herauszukitzeln?",
        "Vorsicht! Wenn ich blinzle, verpassen wir vielleicht ein glitzerndes Pokémon!",
        "Streicheleinheiten nehme ich lieber in Form neuer gefangener Shinys an!",
        "Pieks! Meine Akkus sind übrigens bei 999 % — reine Shiny-Vorfreude!",
        "In Alola durfte man mich auch immer antippen — schön, dass manche Traditionen bleiben!",
        "Zzzap! Kleiner Glücksfunken direkt auf deine nächste Begegnung übertragen!",
    ]
    return _pick_non_repeating(opts, last_msg)


# Handcrafted iconic Pokémon-specific Rotom lore & Easter-Egg comments (by National Dex #)
POKEMON_LORE_DE: dict[int, list[str]] = {
    1: ["Die #0001 überhaupt — ohne Bisasam gäbe es diesen ganzen Pokédex nicht!"],
    4: ["Glumanda! Aus diesem kleinen Funken wird eines der legendärsten schwarzen Shinys!"],
    6: ["Schwarzes Glurak! Kaum ein Shiny hat über so viele Generationen so viel Prestige!"],
    7: ["Schiggy-Trupp voraus! Mit der leicht grünen Schale ein klassischer Fan-Liebling!"],
    25: ["Das berühmteste Elektro-Pokémon der Welt — auch wenn ich natürlich viel smarter bin! Bzzzt!"],
    94: ["Gengars normales Shiny ist subtil — aber als Mega-Gengar in reinem Weiß einfach göttlich!"],
    129: ["Vom unscheinbaren goldenen Karpador zum blutroten Garados — der ultimative Glow-up!"],
    130: ["Das rote Garados vom See des Zorns — das allererste Shiny vieler Trainer überhaupt!"],
    132: ["Blaues Ditto! Der geheime MVP jeder Masuda-Zucht in der gesamten Pokémon-Geschichte!"],
    133: ["Evoli in Silber-Weiß! Gleich acht Entwicklungen — da braucht ein Living Dex Ausdauer!"],
    137: ["Porygon — ein digitaler Kollege! Seine Neon-Blau-Rosa-Shiny-Farben passen perfekt in meine Schaltkreise!"],
    143: ["Relaxo blockiert sogar im Pokédex den halben Bildschirm — Hauptsache gemütlich!"],
    149: ["Dragoran! Vom eleganten blauen Dragonir plötzlich zum smaragdgrünen Riesen!"],
    150: ["Mewtu — erschaffen für den ultimativen Kampf! In Grün-Weiß ein echtes Machtsymbol!"],
    151: ["Mew trägt die Gene aller Pokémon in sich — und sein eisblaues Shiny ist pure Magie!"],
    197: ["Nachtara mit leuchtend blauen Ringen — für viele das schönste Shiny aller Zeiten!"],
    206: ["Dummisel! Ein echter Kult-Klassiker — und heute sogar mit seltener Dreisegment-Überraschung!"],
    213: ["Pottrott! 230 Basis-Verteidigung & Sp.-Vert. — rühr bloß niemals seine Beeren an!"],
    242: ["Heiteira knackt mit 255 Basis-KP das Maximum — kaum ein spezieller Angriff kratzt sie an!"],
    248: ["Despotar — der wandelnde Sandsturm! Seine schiere Präsenz lässt ganze Berge beben!"],
    249: ["Lugia, der Wächter der Meere! In Rot-Weiß eines der edelsten Legendären-Shinys!"],
    250: ["Ho-Oh, der Regenbogen-Phönix! Als goldenes Shiny strahlt es heller als die Sonne!"],
    251: ["Celebi reist frei durch die Zeit — sein rosa Shiny aus dem Steineichenwald ist legendär!"],
    292: ["Ninjatom mit exakt 1 KP — aber dank Wunderwache für fast alle Typen unantastbar!"],
    376: ["Metagross in Silber & Gold! Ein vierbeiniger Supercomputer — fast so schlau wie ich!"],
    384: ["Rayquaza, Herrscher der Ozonschicht! In tiefem Schwarz mit Gold einfach unangefochten!"],
    385: ["Jirachi erwacht nur alle 1.000 Jahre für sieben Tage — wünsch dir schnell ein Shiny!"],
    386: ["Deoxys, das DNA-Pokémon aus dem All! Mit vier Formen ein echtes Lebensprojekt für den Living Dex!"],
    445: ["Knakrack — Cynthias Albtraum für ganze Trainer-Generationen!"],
    448: ["Lucario spürt jede Aura — und sein gold-blaues Shiny strahlt Kampfgeist pur aus!"],
    479: ["Hey, das bin ja ICH!! Bzzzt! Schau dir dieses erstklassige Plasma-Design an — 10/10!"],
    483: ["Dialga, der Herrscher der Zeit! Seine Urform sprengt selbst meine Systemuhr!"],
    484: ["Palkia, der Herrscher des Raumes! Zwischen den Dimensionen schimmert es in edlem Rosa!"],
    487: ["Giratina aus der Zerrwelt! Sein schwarz-gold-türkises Shiny ist eines der ikonischsten überhaupt!"],
    491: ["Darkrai, Herr der Albträume! Wenn es auftaucht, werden selbst meine Sensoren ganz dunkel!"],
    492: ["Shaymin verwandelt ganze Ödlande in Blumenmeere — in Mintgrün einfach zauberhaft!"],
    493: [
        "Arceus — der Schöpfer des gesamten Pokémon-Universums! Meine Schaltkreise verneigen sich vor dieser göttlichen Aura!",
        "Das Alpha-Pokémon höchstpersönlich! Mit 720 Gesamt-Statuswerten und dem Göttlichen Urteil über allem stehend!",
    ],
    494: ["Victini bringt angeblich immer den Sieg — in Weiß-Rot eines der begehrtesten Mysteriösen!"],
    570: ["Zorua in Eisblau-Schwarz — ein Meister der Illusionen und ein absolutes Traum-Shiny!"],
    643: ["Reshiram, der Drache der Wirklichkeit! Seine goldenen Ringe im Shiny sind extrem edel!"],
    644: ["Zekrom, der Drache der Ideale! Seine Blitze lassen sogar meine Hochspannung alt aussehen!"],
    646: ["Kyurem, der leere Eisdrache — vereint mit Reshiram oder Zekrom eine unaufhaltsame Naturgewalt!"],
    658: ["Quajutsu in Ninja-Schwarz mit rotem Schal — das wohl coolste Starter-Shiny aller Zeiten!"],
    716: ["Xerneas, der Spender des Lebens! In Weiß und Eisblau wirkt es wie aus einem Märchen!"],
    717: ["Yveltal, das Pokémon der Zerstörung — liebevoll auch als das legendäre Speck-Shiny bekannt!"],
    718: ["Zygarde überwacht das Gleichgewicht der Welt — in Weiß-Türkis ein echtes Kronjuwel aus den Dynamax-Abenteuern!"],
    778: ["Mimigma wünscht sich doch nur Freunde! In seinem nostalgischen Schwarz-Weiß-Look einfach herzallerliebst!"],
    791: ["Solgaleo, der Bote der Sonne! Sein tiefrotes Shiny sieht aus wie eine glühende Sonnenfinsternis!"],
    792: ["Lunala, die Botin des Mondes! Als Blutmond-Shiny eines der dramatischsten Designs überhaupt!"],
    800: ["Necrozma verschlingt das Licht ganzer Welten — sein tiefblaues Shiny ist pure kosmische Energie!"],
    807: ["Zeraora! Blitzschnelle 143 Initiative — in Weiß-Gelb-Türkis ein elektrisierendes Meisterwerk!"],
    888: ["Zacian mit dem Rostigen Schwert — eine der gefürchtetsten Angreiferinnen der Geschichte!"],
    889: ["Zamazenta, der unerschütterliche Schild von Galar — in sattem Magenta ein echter Blickfang!"],
    890: ["Endynalos — die Quelle der Dynamax-Energie! Seine rotschwarze Shiny-Aura knistert gewaltig!"],
    898: ["Coronospa, der König der reichen Ernte — auf Polaross oder Phantoross eine echte Macht!"],
    1007: ["Koraidon, der geflügelte König der Vergangenheit — tiefschwarz mit feurigen Federn!"],
    1008: ["Miraidon, die eiserne Schlange der Zukunft — in glänzendem Chrom einfach futuristisch!"],
    1017: ["Ogerpon mit ihren vier Masken! Jede Maske verändert Typ, Strategie und Look komplett!"],
    1024: ["Terapagos — der geheimnisvolle Ursprung des Terakristall-Phänomens in der Tiefe von Zone Null!"],
}

REGION_NATIVE_EDITIONS_DE: dict[str, str] = {
    "Kanto": "Let's Go, Pikachu / Evoli oder Feuerrot / Blattgrün",
    "Johto": "HeartGold / SoulSilver oder Karmesin / Purpur",
    "Hoenn": "Omega Rubin / Alpha Saphir oder Smaragd",
    "Sinnoh": "Strahlender Diamant / Leuchtende Perle oder Legenden: Arceus",
    "Einall": "Schwarz / Weiß oder Karmesin / Purpur (Indigoblaue Scheibe)",
    "Kalos": "X / Y oder Karmesin / Purpur",
    "Alola": "Ultrasonne / Ultramond oder Karmesin / Purpur",
    "Galar": "Schwert / Schild (inkl. Dynamax-Abenteuer)",
    "Hisui": "Pokémon-Legenden: Arceus (Massive Aufläufe)",
    "Paldea": "Karmesin / Purpur (Picknick-Sandwiches & Aufläufe)",
}

TYPE_ENTRY_QUIPS_DE: dict[str, list[str]] = {
    "Feuer": [
        "Vorsicht, heiß! Bei diesem Feuer-Pokémon glühen selbst meine Sensoren!",
        "Flammende Energie erkannt — als Shiny lodert es gleich doppelt so stark!",
        "Temperatur steigt! Zum Glück schmilzt mein Gehäuse nicht so leicht!",
    ],
    "Wasser": [
        "Spritzschutz aktiv! Gut, dass mein Rotom-Gehäuse wasserdicht ist!",
        "Tiefsee-Scan läuft — Wasser-Shinys gehören zu den beliebtesten überhaupt!",
        "Klare Wellen gemessen — Wasser-Pokémon machen immer eine starke Figur!",
    ],
    "Pflanze": [
        "Frische Natur-Energie! Viele Pflanzen-Shinys wechseln richtig cool in Herbstfarben!",
        "Botanischer Scan aktiv — achte auf die feinen Farbnuancen bei Blättern & Blüten!",
        "Grüner Daumen bereit — perfekt für entspannte Wiesen-Hunts!",
    ],
    "Elektro": [
        "Hochspannung! Ein Elektro-Kollege — da laden sich meine Akkus gleich mit auf! Bzzzt!",
        "Elektrisierende Werte! Zwischen uns beiden fliegen eindeutig die Funken!",
        "Volle Ladung erkannt — genau mein Element! Bzzzt!",
    ],
    "Eis": [
        "Brrr, Frost-Warnung! Zum Glück hält meine Prozessor-Wärme dagegen!",
        "Eiskalter Look — Eis-Pokémon wirken im Shiny-Scan immer besonders edel!",
        "Schneeflocken-Sensor aktiv — ein wahrer Blickfang im Living Dex!",
    ],
    "Kampf": [
        "Kampfgeist auf Maximum! Dieses Pokémon trainiert eindeutig rund um die Uhr!",
        "Kraftpaket voraus — schau dir unten unbedingt seinen Angriffs-Wert an!",
        "Volle Power auf dem Radar — hier sitzt jeder Schlag!",
    ],
    "Gift": [
        "Gift-Signatur gemessen — aber die schrillen Neon-Töne vieler Gift-Shinys sind genial!",
        "Vorsicht, toxische Aura! Im Living Dex macht es trotzdem eine starke Figur!",
        "Chemischer Scan läuft — manchmal glänzt gerade das Gefährlichste am besten!",
    ],
    "Boden": [
        "Seismischer Ausschlag! Boden-Pokémon sind für Elektro-Typen wie mich echt fies!",
        "Boden-Typ im Fokus — da halte ich lieber sicheren Schwebe-Abstand! Bzzzt!",
        "Erdbeben-Warnung! Gut, dass ich immer ein Stück über dem Boden fliege!",
    ],
    "Flug": [
        "Luftraum-Radar aktiv! Frei wie ein Vogel — perfekt für Overworld-Hunts!",
        "Hoch am Himmel zu Hause — ein echter Blickfang im 3D-Vergleich!",
        "Rückenwind gemessen — schau dir die Details an den Flügeln an!",
    ],
    "Psycho": [
        "Telepathische Wellen stören kurz mein Signal... faszinierende Psycho-Kräfte!",
        "Mentale Energie auf Anschlag — Psycho-Pokémon haben oft richtig mystische Shinys!",
        "Konzentrations-Scan aktiv — hier steckt Köpfchen hinter jeder Attacke!",
    ],
    "Käfer": [
        "Klein, flink und oft völlig unterschätzt — Käfer-Shinys überraschen immer wieder!",
        "Insekten-Radar kalibriert — schau dir mal die Details am 3D-Modell an!",
        "Schnell entwickelt, schnell im Team — Käfer-Pokémon haben echten Kultstatus!",
    ],
    "Gestein": [
        "Steinharte Schale! Viele Gestein-Shinys schimmern richtig schön golden oder metallisch!",
        "Mineral-Analyse läuft — robust gebaut für lange Kämpfe!",
        "Felsenfest aufgestellt — dieses Pokémon bringt nichts so leicht aus der Ruhe!",
    ],
    "Geist": [
        "Huuh, Geister-Typ! Als Plasma-Geist fühle ich mich hier direkt wie zu Hause! Bzzzt!",
        "Spukige Energie gemessen — Geister-Shinys haben einfach den coolsten Vibe!",
        "Ein bisschen Gänsehaut gehört dazu — echte Geister-Klassiker!",
    ],
    "Drache": [
        "Drachen-Aura erkannt! Schwer zu bändigen, aber im Shiny Living Dex pures Prestige!",
        "Majestätischer Drachen-Typ — allein für die Sammlung ein absolutes Muss!",
        "Legendäre Ausstrahlung — Drachen sind in jedem Team ein echtes Highlight!",
    ],
    "Unlicht": [
        "Schatten-Signatur erfasst — Unlicht-Pokémon sehen im Dark-Mode einfach brutal gut aus!",
        "Mysteriöse Unlicht-Energie — perfekt getarnt in der Nacht!",
        "Dunkle Aura aktiv — Psycho-Attacken prallen hier einfach ab!",
    ],
    "Stahl": [
        "Metallische Reflexion erkannt! Stahl-Shinys funkeln im Licht wie poliertes Chrom!",
        "Hohe Panzerung gemessen — mit so vielen Resistenzen kaum kleinzukriegen!",
        "Blitzblank poliert — Stahl-Pokémon glänzen im 3D-Scan besonders stark!",
    ],
    "Fee": [
        "Zauberhafte Feen-Aura! Unterschätze niemals ihre Stärke gegen Drachen!",
        "Glitzernde Feen-Energie — passt wie angegossen in einen Shiny Living Dex!",
        "Pastell & Power vereint — ein echtes Schmuckstück für jede Sammlung!",
    ],
    "Normal": [
        "Klassischer Normal-Typ — zeitloses Design und oft mit überraschend starkem Shiny!",
        "Ganz bodenständig und doch kultig — jeder National-Dex braucht seine Normal-Ikonen!",
        "Solider Allrounder! Nur eine einzige Schwäche und unendlich viel Charme!",
    ],
}


def pokemon_entry_message(
    item: dict[str, Any],
    rec: dict[str, Any],
    *,
    stats: dict[str, int] | None = None,
    encounters: list[dict[str, Any]] | None = None,
    lang: str = "de",
    last_msg: str = "",
) -> str:
    """Kontextbezogener, abwechslungsreicher Rotom-Kommentar beim Öffnen eines Pokédex-Eintrags."""
    dex_num = int(item.get("dex_num", 0))
    name = item.get("name_de", "") if lang == "de" else item.get("name_en", "")
    caught = bool(rec.get("caught", False))

    lock_info = SHINY_LOCKED_INFO.get(dex_num)
    if lang == "en":
        if lock_info and not caught:
            return _pick_non_repeating([
                f"Shiny-Lock Alert! {name} is currently Shiny-Locked — save yourself the resets!",
                f"Careful! {name} ({lock_info['status']}) cannot be hunted normally yet!",
            ], last_msg)
        if caught:
            game = (rec.get("game") or "").strip()
            if game:
                return _pick_non_repeating([
                    f"Already sparkling in your collection — caught in {game}!",
                    f"Nice! {name} from {game} looks awesome in 3D!",
                ], last_msg)
            return f"{name} is already shining in your Living Dex — check out that color contrast!"
        return f"Scanning {name} (#{dex_num:04d}) — check the 3D comparison and stats below!"

    # Special Shiny-Locked handling (always prioritized so Rotom never recommends impossible resets!)
    if lock_info and not caught:
        st_lbl = lock_info.get("status", "")
        lock_opts: list[str] = []
        if "Event-Limitiert" in st_lbl:
            lock_opts.extend([
                f"Bzzzt! Achtung bei {name}: In den Hauptspielen Shiny-Locked — nur bei speziellen Pokémon-GO-Events über die Wunderbox schillernd fangbar!",
                f"Sonderfall {name}! Regulär gesperrt, aber behalte Pokémon-GO-Wunderbox-Events für die Shiny-Chance im Auge!",
            ])
        elif "Im Spiel gesperrt" in st_lbl:
            lock_opts.extend([
                f"Shiny-Lock-Hinweis! Im Spiel selbst gesperrt — Shiny-{name} gibt es aktuell nur als besondere Pokémon-HOME-Dex-Belohnung!",
                f"Spar dir die Soft-Resets bei {name}: Im regulären Spiel Shiny-Locked, aber über Pokémon HOME freischaltbar!",
            ])
        else:
            lock_opts.extend([
                f"Achtung, Shiny-Lock-Alarm! {name} ist aktuell in allen Editionen gesperrt — bloß keine vergeblichen Soft-Resets starten!",
                f"Bzzzt! Rote Sperrzone auf dem Radar: Shiny-{name} ist offiziell noch nicht freigegeben — hier heißt es Geduld haben!",
                f"Das Shiny-Design von {name} ist echt schick, aber leider Shiny-Locked! Niemand kann es regulär hunten!",
                f"Mach dir wegen dieser Lücke keinen Stress: {name} ist Shiny-Locked — sobald ein Event kommt, melde ich mich!",
                f"Scanner-Warnung: {name} trägt ein festes Shiny-Schloss ({st_lbl}) — wir warten gemeinsam auf die Freischaltung!",
            ])
        return _pick_non_repeating(lock_opts, last_msg)

    lore_pool = list(POKEMON_LORE_DE.get(dex_num, []))
    dynamic_pool: list[str] = []
    reg = item.get("region", "")
    types_de = item.get("types_de", []) or []

    # 1. Caught vs. Uncaught (varied openings, never repetitive)
    if caught:
        if lock_info:
            dynamic_pool.extend([
                f"WHOA! Sogar das extrem seltene {name} ({lock_info['status']}) glitzert schon in deiner Sammlung — riesen Respekt!",
                f"Absolute Rarität im Speicher! Ein echtes Shiny-{name} haben nur die allerwenigsten Trainer!",
            ])
        game = (rec.get("game") or "").strip()
        method = (rec.get("method") or "").strip()
        enc = int(rec.get("encounters") or 0)
        if game and method:
            dynamic_pool.append(f"Glanzstück aus {game} — per {method} gefangen! Schau dir diesen Farbkontrast an!")
        elif game:
            dynamic_pool.append(f"Schon sicher in deiner Sammlung — gefangen in {game}! Echt starker Fang!")
        elif method:
            dynamic_pool.append(f"Bereits per {method} erwischt — {name} strahlt perfekt im 3D-Scan!")
        if enc >= 1000:
            dynamic_pool.append(f"Nach {enc:,} Versuchen endlich gefangen — dieses {name} hast du dir doppelt verdient!")
        dynamic_pool.append(f"{name} funkelt bereits in deinem Living Dex — vergleiche oben Normal vs. Shiny!")
    else:
        if encounters:
            pick_enc = random.choice(encounters[:14])
            ed = pick_enc.get("Edition", "")
            loc = pick_enc.get("Fundort", "")
            if ed and loc:
                dynamic_pool.extend([
                    f"Jagd-Tipp: In {ed} kannst du {name} direkt bei {loc} aufspüren!",
                    f"Ab nach {ed} — bei {loc} wartet {name} auf seinen Shiny-Moment!",
                ])
        nat_ed = REGION_NATIVE_EDITIONS_DE.get(reg)
        if nat_ed:
            dynamic_pool.append(f"Lust auf einen neuen Hunt? In {nat_ed} stehen die Chancen für {name} super!")
        dynamic_pool.extend([
            f"Der 3D-Vergleich zeigt's: {name} aus {reg} wäre eine richtig starke Ergänzung für deine Sammlung!",
            f"Wie wär's mit {name} als nächstem Ziel? Unten siehst du direkt alle Werte, Schwächen & Fundorte!",
        ])

    # 2. Type-specific lively flavor (gives every single Pokémon personality!)
    for t_de in types_de:
        q_list = TYPE_ENTRY_QUIPS_DE.get(t_de)
        if q_list:
            dynamic_pool.append(random.choice(q_list))

    # 3. Base Stats callouts (both extreme Ubers AND notable everyday highlights)
    if stats:
        hp = int(stats.get("hp", 0))
        atk = int(stats.get("atk", 0))
        dfn = int(stats.get("def", 0))
        spa = int(stats.get("spa", 0))
        spd = int(stats.get("spd", 0))
        spe = int(stats.get("spe", 0))
        bst = hp + atk + dfn + spa + spd + spe
        if bst >= 670:
            dynamic_pool.append(f"Brutale {bst} Gesamt-Statuswerte! Meine Sensoren schlagen bei dieser Stärke voll aus!")
        elif bst >= 600:
            dynamic_pool.append(f"{bst} Gesamt-Statuswerte — absolutes Top-Tier-Kaliber für jedes Team!")
        elif 0 < bst <= 300:
            dynamic_pool.append(f"Kompakte {bst} Gesamtwerte — klein, aber als Shiny ein riesiger Hingucker!")

        if spe >= 130:
            dynamic_pool.append(f"Blitzschnelle {spe} Basis-Initiative — fast so flink wie ein elektrischer Impuls!")
        elif spe >= 105:
            dynamic_pool.append(f"Flotte {spe} Basis-Initiative — {name} schlägt fast immer als Erstes zu!")
        elif atk >= 135:
            dynamic_pool.append(f"Gewaltige {atk} Basis-Angriff — dieser physische Durchschlag ist nicht von dieser Welt!")
        elif atk >= 110:
            dynamic_pool.append(f"Starke {atk} Basis-Angriff — im Nahkampf teilt {name} ordentlich aus!")
        elif spa >= 135:
            dynamic_pool.append(f"Enorme {spa} Basis-Sp.-Angr. — reine Spezial-Power auf Anschlag!")
        elif spa >= 110:
            dynamic_pool.append(f"Kräftige {spa} Basis-Sp.-Angr. — perfekte Werte für spezielle Attacken!")
        elif hp >= 140:
            dynamic_pool.append(f"Massive {hp} Basis-KP — eine echte wandelnde Festung!")
        elif dfn >= 130:
            dynamic_pool.append(f"Steinharte {dfn} Basis-Verteidigung — da prallt fast jeder Treffer ab!")
        elif spd >= 130:
            dynamic_pool.append(f"Beeindruckende {spd} Basis-Sp.-Vert. — selbst stärkste Spezial-Attacken kratzen kaum!")

    # 4. Special Category / Alternate Form callouts
    if item.get("is_mythical"):
        dynamic_pool.append(f"Mysteriöse Signatur erkannt! {name} gehört zu den seltensten Pokémon überhaupt!")
    elif item.get("is_legendary"):
        dynamic_pool.append(f"Legendäre Energie gemessen! {name} ist ein echtes Prestige-Highlight für den Living Dex!")
    elif item.get("is_ultra_beast"):
        dynamic_pool.append(f"Fremdenergie aus der Ultradimension! {name} stammt aus einer völlig anderen Welt!")
    elif item.get("is_paradox"):
        dynamic_pool.append(f"Paradox-Anomalie aus Zone Null! Meine Zeit-Sensoren spielen bei {name} verrückt!")

    fcat = item.get("form_category", "Basis")
    if fcat == "Regionalform":
        dynamic_pool.append("Spannende Regionalform — perfekt angepasst an ein völlig anderes Klima!")
    elif fcat == "Mega / Gmax":
        dynamic_pool.append("Maximale Energie-Freisetzung! Schau dir dieses imposante Sonderform-Modell an!")

    # Blend handcrafted lore (prioritized ~55% when available) with dynamic context so it stays varied!
    if lore_pool:
        unseen_lore = [m for m in lore_pool if m != last_msg]
        if unseen_lore and (not dynamic_pool or random.random() < 0.58):
            return random.choice(unseen_lore)

    combined = lore_pool + dynamic_pool
    return _pick_non_repeating(combined, last_msg)


def farewell_message(*, caught: int, total: int, lang: str = "de") -> str:
    if lang == "en":
        return random.choice([
            f"Bzzzt… powering down! All {caught} Shinies safely stored — see you next hunt!",
            "Entering sleep mode… good luck on your next sparkle!",
            "Shutting down all scanners — catch you later, Shiny Hunter!",
        ])
    return random.choice([
        f"Bzzzt… Energiesparmodus aktiviert! Alle {caught} von {total} Shinys sind sicher gespeichert — bis bald!",
        "Gute Nacht! Ich gönne meinen Schaltkreisen eine Pause — bis zur nächsten Shiny-Jagd!",
        "Fahre alle Scanner herunter… vergiss nicht, bald wieder ein neues Shiny vorbeizubringen!",
        f"Standby-Modus läuft! Deine {caught} funkelnden Schätze bewache ich auch im Schlaf!",
        "Zzzzt… Zeit zum Abschalten! Möge dein nächster Encounter direkt glitzern!",
    ])


def hunt_recommendation_message(
    item: dict[str, Any],
    *,
    from_wishlist: bool = False,
    lang: str = "de",
    last_msg: str = "",
) -> str:
    nm = item.get("name_de", "") if lang == "de" else item.get("name_en", "")
    reg = item.get("region", "")
    if lang == "en":
        return _pick_non_repeating([
            f"Target locked! {nm} from {reg} — ready to start the hunt?",
            f"My radar picked {nm}! Let's make it sparkle!",
        ], last_msg)

    opts = [
        f"Volltreffer im Zufalls-Radar! Wie wär's mit {nm} aus {reg} als nächstem Shiny-Hunt?",
        f"Schicksals-Scan abgeschlossen — mein Gefühl sagt, {nm} wartet schon auf dich!",
        f"Bzzzt! Ziel erfasst: {nm}! Ein richtig starker Kandidat für deine Sammlung!",
        f"Der Rotom-Zufallsgenerator hat entschieden: {nm} aus {reg} — ab auf den Hunt-Radar?",
    ]
    if from_wishlist:
        opts.insert(0, f"Direkt aus deiner Wunschliste gezogen: {nm}! Perfekter Zeitpunkt, es abzuhaken!")
    elif item.get("is_legendary") or item.get("is_mythical"):
        opts.insert(0, f"Jackpot!! Mein Radar hat sich auf das legendäre {nm} eingeschossen — mutig genug?")
    return _pick_non_repeating(opts, last_msg)


def catch_celebration_message(
    item: dict[str, Any],
    *,
    encounters: int | None = None,
    odds_denom: int | None = None,
    method: str = "",
    is_personal_best: bool = False,
    from_hunt: bool = False,
    lang: str = "de",
    last_msg: str = "",
) -> str:
    nm = item.get("name_de", "") if lang == "de" else item.get("name_en", "")
    is_leg = bool(item.get("is_legendary") or item.get("is_mythical"))
    if lang == "en":
        if encounters and odds_denom and encounters < odds_denom:
            return f"SHINY SPARKLE!! {nm} caught in just {encounters} encounters — under odds! Bzzzt!"
        if encounters and odds_denom and encounters >= odds_denom:
            return f"FINALLY!! {nm} sparkled after {encounters} encounters — what a legendary grind!"
        return f"SHINY CAUGHT!! {nm} is now sparkling in your Living Dex! Bzzzt!"

    opts: list[str] = []
    if is_personal_best and encounters:
        opts.extend([
            f"NEUER PERSÖNLICHER REKORD!! {nm} in nur {encounters} Versuchen — pure Glücks-Hochspannung!",
            f"BLITZSCHNELl!! {nm} nach gerade mal {encounters} Encounters — dein bisher schnellster Hunt!",
        ])
    if encounters and odds_denom and odds_denom > 1:
        if encounters < odds_denom:
            opts.extend([
                f"BZZZT!! SHINY-TREFFER!! {nm} nach {encounters} Versuchen — klar unter den 1:{odds_denom}-Odds!",
                f"GLÜCKSPILZ!! {nm} hat schon bei {encounters} Encounters geglitzert — deutlich unter Odds!",
                f"WHOA! {nm} in nur {encounters} Versuchen (Odds 1:{odds_denom}) — mein Glücks-Sensor dreht durch!",
            ])
        else:
            ratio = encounters / odds_denom
            opts.extend([
                f"ENDLICH!! {nm} nach {encounters} Versuchen ({ratio:.1f}× Odds) — absolut verdiente Erlösung!",
                f"RESPEKT!! {encounters} Encounters durchgehalten und {nm} eingetütet — wahre Shiny-Hunter-Ausdauer!",
                f"BZZZT!! Der lange Grind ist vorbei! {nm} funkelt nach {encounters} Versuchen endlich im Dex!",
            ])
    if is_leg:
        opts.extend([
            f"LEGENDÄRER SHINY-TRIUMPH!! {nm} glitzert jetzt in deiner Sammlung — Gänsehaut-Moment!",
            f"JACKPOT DER EXTRAKLASSE!! Das legendäre {nm} ist dein — was für ein Kronjuwel!",
        ])
    if not opts or not from_hunt:
        opts.extend([
            f"BZZZT!! SHINY GEFANGEN!! {nm} funkelt jetzt offiziell in deinem Living Dex!",
            f"STERNE AM HIMMEL!! Willkommen in der Sammlung, Shiny-{nm}! Weiter so!",
            f"VOLLE LADUNG GLITZER!! {nm} ist abgehakt — ein Schritt näher an 100 %!",
            f"TREFFER!! {nm} strahlt in den Shiny-Farben — meine Schaltkreise feiern mit!",
        ])
        if method:
            opts.append(f"Stark! {nm} per {method} gesichert — dein Living Dex glänzt immer heller!")
    return _pick_non_repeating(opts, last_msg)


def edition_planner_message(
    edition_label: str,
    missing_count: int,
    *,
    is_lock_view: bool = False,
    lang: str = "de",
    last_msg: str = "",
) -> str:
    if lang == "en":
        if is_lock_view:
            return "Shiny-Lock Scanner active — don't waste resets on locked Pokémon!"
        return f"Edition Planner: {edition_label} — {missing_count} open Shinies ready to hunt!"

    if is_lock_view:
        return _pick_non_repeating([
            "Shiny-Lock-Scanner aktiv! Diese Pokémon sind im Spiel gesperrt — spar dir die vergeblichen Resets!",
            "Achtung, rote Sperrzone! Hier siehst du alle aktuell Shiny-Locked Pokémon auf einen Blick!",
            "Bzzzt! Wissen ist Macht: Kein einziger unnötiger Reset bei gesperrten Legendären!",
        ], last_msg)

    low = edition_label.lower()
    opts = [
        f"Editions-Scanner auf {edition_label}: {missing_count} offene Shinys warten dort auf dich!",
        f"{edition_label} geladen! {missing_count} potenzielle Glitzer-Ziele im Visier — schnapp sie dir!",
        f"Taktik-Plan für {edition_label} bereit: Noch {missing_count} Lücken in diesem Spiel offen!",
    ]
    if "z-a" in low or "legenden: z" in low:
        opts.extend([
            f"Ab nach Illumina City! In {edition_label} warten noch {missing_count} spannende Kalos- & Mega-Ziele auf dich!",
            f"Zygarde-Energie gemessen! {edition_label} geladen — {missing_count} offene Shinys in den Wildzonen im Visier!",
        ])
    elif "karmesin" in low or "purpur" in low:
        opts.append(f"Picknick-Zeit in {edition_label}! Mit Schillerkraft-Sandwich knackst du viele der {missing_count} offenen Shinys blitzschnell!")
    elif "arceus" in low:
        opts.append(f"Hisui-Radar scharf! Hör genau auf das Shiny-Klingeln — {missing_count} offene Ziele warten!")
    elif "schwert" in low or "schild" in low:
        opts.append(f"Ab in die Dynamax-Abenteuer! 1:100-Odds mit Schillerpin — {missing_count} offene Ziele im Blick!")
    elif "let's go" in low:
        opts.append(f"Fangserie auf 31 und Lockduft an — in {edition_label} warten noch {missing_count} Kanto-Shinys!")
    elif "ultrasonne" in low or "ultramond" in low:
        opts.append(f"Ultrapforte & SOS-Ketten bereit! {edition_label} hat noch {missing_count} spannende Ziele für dich!")
    return _pick_non_repeating(opts, last_msg)


def studio_action_message(
    action_kind: str,
    value_label: str,
    *,
    lang: str = "de",
    last_msg: str = "",
) -> str:
    if lang == "en":
        if action_kind == "look":
            return f"Look updated to {value_label} — how do I look? Bzzzt!"
        if action_kind == "freq":
            return f"Idle chatter frequency set to {value_label}!"
        return "Welcome to Rotom Studio — customize my chassis, look & chatter!"

    if action_kind == "tab":
        return _pick_non_repeating([
            "Willkommen im Rotom-Studio! Hier kannst du mein Gehäuse, meinen Look & meine Plauderlaune tunen!",
            "Bzzzt! Styling-Zeit! Probier neue Skins aus oder pinn dir deinen Lieblings-Look oben fest!",
            "Rotom-Werkstatt offen — mach mich genau so stylisch, wie du mich haben willst!",
        ], last_msg)
    if action_kind == "look":
        low = value_label.lower()
        if "automatisch" in low:
            return _pick_non_repeating([
                "Dynamischer Look wieder aktiv! Ich passe Brille, Visor, Monokel & Krone jetzt wieder automatisch an!",
                "Auto-Mimik an — ich wechsle meinen Look ab jetzt wieder passend zu jedem Tab & Skin!",
                "Freier Stil aktiviert! Jeder Tab bekommt ab sofort wieder seinen eigenen Rotom-Look!",
            ], last_msg)
        if "pokéball" in low:
            return _pick_non_repeating([
                "Pokéball-Pupillen aktiv! Jetzt habe ich die perfekte 1,0×-Fangquote buchstäblich im Blick!",
                "Bzzzt! Pokéball-Look sitzt — bereit für den nächsten Volltreffer!",
                "Klassik-Rot & Weiß direkt in den Augen — so fängt man Shinys mit Stil!",
            ], last_msg)
        if "detektiv" in low or "monokel" in low:
            return _pick_non_repeating([
                "Aha, elementar! Mit meinem goldenen Detektiv-Monokel entgeht mir kein einziges Shiny!",
                "Lupe scharfgestellt — jedes noch so versteckte Pokémon wird aufgespürt!",
                "Ermittlungsmodus aktiv! Wo versteckt sich bloß das nächste Glitzern?",
            ], last_msg)
        if "pixel" in low or "8-bit" in low:
            return _pick_non_repeating([
                "8-Bit-Pixel-Augen geladen! Piep-bzzzt — pure 1996-GameBoy-Nostalgie!",
                "Zurück in die Kanto-Ära! Scharfe Kanten, großer Charme!",
                "Retro-Protokoll aktiv — jetzt fehlt nur noch das grüne Display!",
            ], last_msg)
        if "flammen" in low or "hyper" in low:
            return _pick_non_repeating([
                "HYPER-FLAMMEN AN!! Mein Kampfgeist brennt lichterloh — her mit dem nächsten Shiny!",
                "Bzzzt! Maximale Temperatur — wir sind heute nicht zu stoppen!",
                "Feuer in den Augen! Zeit für einen legendären Streak!",
            ], last_msg)
        if "geist" in low or "spektral" in low:
            return _pick_non_repeating([
                "Huiii… mein echter Elektro/Geist-Typ aus der Alten Villa erwacht! Gruselig gut, oder?",
                "Spektral-Modus aktiv — ich schwebe heute extra leise durch die Schaltkreise!",
                "Ein Hauch von Sinnoh-Spuk… genau mein Stil! Bzzzt!",
            ], last_msg)
        if "prisma" in low or "terakristall" in low:
            return _pick_non_repeating([
                "Terakristall-Prisma aktiv! Meine Pupillen funkeln jetzt wie pure Diamanten aus Zone Null!",
                "Kristallklarer Glanz — jede Farbe bricht sich perfekt auf dem Display!",
                "Paldea-Upgrade geladen! Zeit, im vollen Prisma-Licht zu strahlen!",
            ], last_msg)
        if "party" in low:
            return _pick_non_repeating([
                "PARTY-MODUS!! Mütze sitzt — jetzt wird jedes einzelne Shiny gebührend gefeiert!",
                "Konfetti-Sensoren bereit — ab sofort gilt hier Dauer-Feierlaune!",
                "Bzzzt! Gute Laune auf 100 % — auf ganz viele goldene Treffer!",
            ], last_msg)
        if low.startswith("typ "):
            t_name = value_label.split(" ", 1)[1] if " " in value_label else value_label
            return _pick_non_repeating([
                f"{value_label}-Look aktiviert! Meine Schaltkreise schwingen jetzt auf reiner {t_name}-Energie! Bzzzt!",
                f"Element-Wechsel auf {t_name}! Steht mir dieser Typ-Look nicht sensationell?",
                f"Bzzzt! {value_label}-Modus aktiv — bereit für die passenden Shinys!",
            ], last_msg)
        return _pick_non_repeating([
            f"Look „{value_label}“ fest gepinnt! Steht mir richtig gut, oder? Bzzzt!",
            f"Ab sofort bleibe ich im Look „{value_label}“ — selbst wenn du den Tab wechselst!",
            f"Styling gespeichert: „{value_label}“ ist jetzt mein dauerhafter Signature-Look!",
        ], last_msg)
    if action_kind == "freq":
        low = value_label.lower()
        if "aus" in low:
            return _pick_non_repeating([
                "Alles klar, ich plaudere im Leerlauf nicht dazwischen — nur wenn du etwas anklickst!",
                "Ruhemodus für Idle-Sprüche aktiv! Ich bleibe still, bis du mich brauchst!",
                "Verstanden — Funkstille im Leerlauf. Bei Aktionen bin ich sofort da!",
            ], last_msg)
        if "gesprächig" in low:
            return _pick_non_repeating([
                "Gesprächig-Modus an! Mach dich bereit für ordentlich Rotom-Gesellschaft beim Hunten! Bzzzt!",
                "Juhu, ich darf öfter mit dir quatschen! Alle 1–2 Minuten melde ich mich kurz!",
                "Plauderlaune auf Maximum — langweilig wird es heute sicher nicht!",
            ], last_msg)
        if "ruhig" in low:
            return _pick_non_repeating([
                "Ruhiger Rhythmus eingestellt — ich melde mich nur noch ganz entspannt alle paar Minuten!",
                "Entspannter Begleit-Modus aktiv! Weniger Geplapper, mehr Fokus auf die Jagd!",
                "Alles klar, ich halte mich etwas zurück und schaue nur ab und zu rein!",
            ], last_msg)
        return _pick_non_repeating([
            "Normaler Plauder-Rhythmus aktiv — die perfekte Balance beim Shiny-Hunten!",
            "Standard-Takt eingestellt: Ich schaue alle paar Minuten mal kurz rein!",
            "Perfekte Mischung: nicht zu still, nicht zu laut — genau richtig!",
        ], last_msg)
    return ""


# Spontane Begleiter-Kommentare, wenn man mehrere Minuten auf demselben Tab bleibt (ohne Klicks)
IDLE_CHATS_DE: dict[str, list[str]] = {
    "hunts": [
        "Bzzzt! Wie läuft die Jagd? Vergiss nicht, zwischendurch kurz was zu trinken!",
        "Bleib dran! Genau der nächste Encounter könnte der glitzernde Treffer sein!",
        "Psst… du kannst hier übrigens auch einfach die Leertaste zum +1-Zählen drücken!",
        "Ich drücke alle Schaltkreise — mein Shiny-Sensor zuckt gerade verdächtig!",
        "Mach kurz die Schultern locker — Shiny-Hunten ist ein Marathon, kein Sprint!",
        "Bzzzt… wollte nur kurz Hallo sagen! Dein Hunt-Radar läuft weiter auf 100 %!",
        "Vergiss nicht, im Spiel regelmäßig zu speichern — sicher ist sicher!",
        "Selbst nach langen Trockenphasen kann es im nächsten Moment funkeln — dranbleiben!",
        "Wenn du mal Abwechslung brauchst, probier unten einfach meinen Zufalls-Radar aus!",
    ],
    "dex": [
        "Schon ein neues Traum-Shiny ausgespäht? Klick einfach drauf für den 3D-Scan!",
        "Bzzzt! Ich bewache derweil deine gesamte Shiny-Galerie — alles sicher im Speicher!",
        "Übrigens: Im neuen Rotom-Studio kannst du Skins & meinen Lieblings-Look live testen!",
        "Tipp: Im Pokédex-Eintrag kannst du mit den Pfeiltasten ← und → blitzschnell weiterblättern!",
        "Mit ☆ Wunschliste merkst du dir deine nächsten Lieblingsziele mit nur einem Klick!",
        "Deine Sammlung strahlt richtig — jedes einzelne Shiny war die Mühe wert!",
        "Bzzzt… falls dir langweilig ist, pieks mir bloß NICHT in die Augen! … Oder doch?",
    ],
    "stats": [
        "Bzzzt! Welche Region knacken wir wohl als Nächstes auf 100 %?",
        "Zahlen, Quoten, Diagramme — meine Analysten-Brille glüht vor Begeisterung!",
        "Schon bei Chronik & Meilensteine vorbeigeschaut? Da warten deine Live-Badges!",
        "Ich rechne gerade heimlich deine nächsten Meilensteine durch… sieht richtig stark aus!",
        "Spannend zu sehen, welche Typen und Methoden bei dir am besten laufen!",
    ],
    "planner": [
        "Welche Edition liegt gerade in deiner Switch? Such sie oben aus und starte direkt los!",
        "Bzzzt! Mein Taktik-Visor hat alle offenen Ziele im Blick — wähle einfach dein nächstes Opfer!",
        "Vergiss den Shiny-Lock-Scanner nicht, bevor du stundenlang ein gesperrtes Legendäres resettest!",
        "Kombiniere den Editions-Planer mit deiner Wunschliste — so triffst du immer ins Schwarze!",
        "Ein Klick auf „Hunt starten“ und das Ziel landet direkt in deinem Aktive-Hunts-Tab!",
    ],
    "studio": [
        "Und, welcher Skin steht mir heute am besten? Ich finde ja, ich kann alles tragen! Bzzzt!",
        "Pinn mir ruhig mal die Krone oder die Brille fest — ich halte den Look durch!",
        "Falls ich dir beim Hunten zu viel rede, kannst du meine Plauderlaune hier direkt runterregeln!",
        "Obsidian Carbon, Terakristall oder Klassik-Rot — im Rotom-Studio glänzt jedes Gehäuse!",
        "Probier nach einem Look-Wechsel ruhig mal aus, mir in die Augen zu pieksen!",
    ],
    "moves": [
        "Tipp für Shiny-Hunter: Trugschlag + Pilzspore oder Donnerwelle sind die unschlagbare Fang-Kombo!",
        "Bzzzt! Sortier die Attacken mal nach Stärke — manche Moves sprengen echt jede Skala!",
        "Im Pokédex-Eintrag findest du ab jetzt auch den neuen Attacken-Tab pro Edition!",
        "Alle 920 Attacken sauber sortiert — Physisch, Spezial oder Status, alles auf einen Klick!",
    ],
    "locations": [
        "Bzzzt! Klick einfach einen Ort rechts neben der Karte an — mein Radar listet sofort alle Spawns!",
        "Tipp: Aktivier „Nur fehlende Shinys“, um direkt zu sehen, wo sich die nächste Jagd am meisten lohnt!",
        "Du kannst im Suchfeld unter der Karte auch direkt nach „nachts“ oder „Regen“ filtern!",
        "Von Paldea über die 5 Hisui-Gebiete bis zu den Sevii-Inseln — alle HOME-Maps griffbereit!",
    ],
    "abilities": [
        "Tipp für Shiny-Hunter: „Feuchtigkeit“ verhindert Finale & Explosion — rettet seltene Shinys!",
        "Bzzzt! Mit „Flammkörper“ oder „Magmapanzer“ halbierst du die Schrittzahl beim Masuda-Züchten!",
        "„Erleuchtung“ und „Ausweglos“ erhöhen in älteren Spielen die Begegnungsrate im hohen Gras!",
        "Klick bei einer Fähigkeit einfach rechts auf das Symbol, um alle Pokémon mit regulärer & Versteckter Fähigkeit zu sehen!",
    ],
    "items": [
        "Bzzzt! Premierbälle und Pokébälle — stilvoller kann man ein Shiny kaum fangen!",
        "Tipp: Filter mal nach „Entwicklung & Steine“, um alle Evolutions-Items auf einen Blick zu sehen!",
        "Mit dem Ewigstein vererbst du Wesen & Regionalformen beim Züchten — absolutes Pflicht-Item!",
        "Fahr einfach mit der Maus über eine Item-Karte, um die volle Beschreibung zu lesen!",
    ],
}


_DITTO_EASTER_EGG_DE = [
    "Bzzzt… ja, hallo! Ich bin eindeutig… äh… Rotom! Total echt!",
    "Blip-blop! Bin ein echter Elektro-Geist-Pokédex! Nicht pink. Gar nicht pink.",
    "Äh… Bzzzt! Meine Schaltkreise sind 100 % echt und überhaupt nicht wabbelig!",
    "Möchtest du einen Scan starten? *schleimige Geräusche* Ich meine: Bzzzt!",
    "Ich habe schon immer hier gewohnt! Du hast mich nur… äh… komisch angeschaut!",
    "Piep! Meine Blitzarme sind heute nur ein bisschen entspannt. Alles normal!",
    "Vertrau mir, ich bin das Original-Rotom! *blinzelt leicht asynchron*",
    "Bzzzt? Oh, das ist kein Ditto im Gehäuse. Definitiv ein sehr weiches Rotom!",
    "Ich liebe Strom! Schmeckt fast so gut wie… äh… nichts! Bin ja Rotom!",
    "Systemstatus: 100 % Rotom. 0 % Schleim. 0 % Wandler. Garantiert!",
    "Äh… natürlich kann ich fliegen! Ich schwebe einfach nur… innerlich! Bzzzt!",
    "Warum ich so schaue? Das ist der neue… äh… Minimalismus-Look! Total angesagt!",
    "Bzzzt! Hast du vielleicht ein Pokémon gesehen, in das ich— äh, das ich scannen soll?",
    "Mein Mund? Nein, der war schon immer nur eine dünne Linie. Liegt am Update!",
    "Piep-piep! Wenn ich ein Ditto wäre, würde ich das ja wohl merken. Oder?",
    "Bzzzt… mein Elektro-Typ funktioniert super! *zuckt kurz rosa*",
    "Ich kenne alle 1.025 Pokémon! Vor allem dieses eine süße lila… äh, Pikachu!",
    "Pssst… sag bitte niemandem, dass das echte Rotom kurz Mittagspause macht.",
    "Äh… Shiny-Quote? Eins zu… ganz viel! Ich rechne das lieber nicht genau aus!",
    "Ich bin ein Hochleistungs-Computer! *macht leise Blobb-Geräusche*",
    "Bzzzt! Alle Daten sicher gespeichert! Hauptsächlich in… äh… meinem Bauch!",
    "Hast du auch das Gefühl, wir werden beobachtet? Nein? Gut. *lächelt verdächtig*",
    "Willkommen im… äh… normalen Pokédex! Definitiv kein Wandler weit und breit!",
    "Bzzzt! Ich bin total fest und mechanisch! Bitte nicht fester drücken!",
]

_DITTO_POKE_DE = [
    "Blobb!! Hey, nicht so fest drücken — ich verlier sonst meine Rotom-Form!",
    "Bzzzt… ich meine… Autsch! Meine echten Glasaugen sind gar nicht weich!",
    "Wabbel… äh, piep! Bitte nicht in die Sensor-Punkte pieksen!",
    "Hiii! Wenn du weiterdrückst, rutscht mein Gesicht gleich zur Seite!",
    "Blobb-bzzzt! Hey, das kitzelt an meinem… äh… Display!",
    "Keine Panik, mein Gehäuse ist nur kurz… elastisch! Alles planmäßig!",
]

_DITTO_ENTRY_DE = [
    "Oh! #0132? Kenne ich überhaupt nicht! Noch nie gesehen! Echt schickes Pokémon aber!",
    "Hmm… ein sehr gutaussehendes Pokémon hast du da geöffnet! Total neutral gesagt!",
    "Bzzzt… laut Daten ist Ditto das coolste Pokémon im ganzen Dex. Steht hier wirklich!",
    "Äh… wer ist das? Ein sehr hübscher Schleim! 10/10, würde ich sofort fangen!",
    "Vorsicht: Laut meinem Scan ist das NICHT derjenige, der gerade mit dir redet!",
    "Blobb! Schau dir diese majestätischen Punkt-Augen an! Reine Perfektion!",
]

_DITTO_EASTER_EGG_EN = [
    "Bzzzt... yes, hello! I am definitely... uh... Rotom! Totally real!",
    "Blip-blop! Real Electric-Ghost Pokédex here! Not pink at all.",
    "My circuits are 100% solid metal and definitely not squishy!",
    "Want a scan? *faint jelly noise* I mean: Bzzzt!",
    "I've always lived in this Pokédex! Stop staring at my eyes!",
    "System status: 100% Rotom. 0% Transform. Definitely.",
    "My eyes? Just the new minimalist update! Totally normal!",
    "Please don't poke me too hard or I might lose my Rotom shape!",
]


def ditto_easter_egg_message(*, lang: str = "de", last_msg: str = "") -> str:
    pool = _DITTO_EASTER_EGG_DE if lang == "de" else _DITTO_EASTER_EGG_EN
    return _pick_non_repeating(pool, last_msg)


def ditto_poke_message(*, lang: str = "de", last_msg: str = "") -> str:
    pool = _DITTO_POKE_DE if lang == "de" else _DITTO_EASTER_EGG_EN
    return _pick_non_repeating(pool, last_msg)


def ditto_entry_message(*, lang: str = "de", last_msg: str = "") -> str:
    pool = _DITTO_ENTRY_DE if lang == "de" else _DITTO_EASTER_EGG_EN
    return _pick_non_repeating(pool, last_msg)


_MISSINGNO_DE = [
    "ERR0R #0000!! W-W-WAS?! Lösche bloß nicht deinen Spielstand — 128× Meisterball erkannt!",
    "BZZZT-KRZZZT! Du bist am Ostufer der Zinnoberinsel vorbei gesurft, oder?!",
    "WARNUNG: 6. Item im Beutel wurde auf 128 erhöht! (Spaß… mein Bildschirm flackert nur!)",
    "P̷I̷K̷A̷… äh… #0000 existiert nicht! Verlass den Tab, bevor ich zu Pixelmatsch werde!",
    "Systemfehler! Vogel/Normal-Typ erkannt — das gehört definitiv nicht in Pokémon HOME!",
]

_PLATSCHER_DE = [
    "Karpador setzt Platscher ein… aber nichts passiert!",
    "Platscher! Sehr beeindruckend… also für einen Fisch auf trockenem Boden.",
    "Bzzzt! Wasser-Spritzer auf meinem Display! …Es passiert absolut gar nichts.",
    "Noch 19 Level bis Garados! Bis dahin: fröhliches Planschen!",
    "Karpador hüpft hoch… landet wieder… 10/10 Stilpunkte, 0 Schaden!",
]


def missingno_message(*, last_msg: str = "") -> str:
    return _pick_non_repeating(_MISSINGNO_DE, last_msg)


def platscher_message(*, last_msg: str = "") -> str:
    return _pick_non_repeating(_PLATSCHER_DE, last_msg)


_ROTOM_SELF_BY_FORM: dict[str, list[str]] = {
    "0479": [
        "Heey, das bin ja ich!! Mach ein gutes Foto, meine Blitzarme sitzen heute perfekt!",
        "Bzzzt! #0479 — eindeutig der sympathischste Eintrag im ganzen Pokédex!",
        "Warte… scann ich mich gerade selbst?! Rekursion auf 100 %! Bzzzt!",
        "Schau mal dieses Grinsen an! 10/10 Stromqualität, garantiert!",
        "Äh… ja, das Shiny ist schick, aber mein klassisches Orange ist unschlagbar! Bzzzt!",
        "Klick ruhig mal alle meine Geräte-Formen durch — ich seh überall großartig aus!",
        "Mein Lieblings-Pokémon? Ganz objektiv natürlich die #0479! Bzzzt!",
        "Reine Elektro-Geist-Perfektion! Kein Wunder, dass Professor Eibe begeistert war!",
    ],
    "0479-heat": [
        "Hitze-Rotom! In der Mikrowelle wird sogar dein Mittagessen zum Hitzekoller!",
        "Bzzzt! 800 Watt, 100 % Charme — Vorsicht, heiße Backofenhandschuhe anziehen!",
        "Wer braucht schon ein Glurak, wenn man eine schwebende Kampf-Mikrowelle haben kann?!",
        "Pizzabrötchen fertig! Oh warte, das war ein Hitzekoller im Gegner-Team! Bzzzt!",
        "Elektro + Feuer? Ein Traum für jeden, der beim Kochen ein bisschen Chaos mag!",
    ],
    "0479-wash": [
        "Wasch-Rotom! Die einzige Waschmaschine, die gleichzeitig Hydropumpe beherrscht!",
        "Bzzzt! Schleudergang auf 1.600 Umdrehungen — sogar Socken verschwinden hier spurlos!",
        "Elektro + Wasser = nur eine Schwäche (Pflanze) und 100 % frischer Wäscheduft!",
        "Wusstest du, dass ich im Kampf die Lieblingsform von Profis bin? Blitzsauber!",
        "Bitte kein Buntes mit Weißem mischen — sonst gibt’s ein Shiny-Missgeschick! Bzzzt!",
    ],
    "0479-frost": [
        "Frost-Rotom! Eisgekühlt und immer eine Runde Blizzard im Gefrierfach!",
        "Bzzzt! Mach die Tür schnell wieder zu, meine Kühlrippen arbeiten auf Hochtouren!",
        "Der coolste Typ im ganzen Pokédex — wortwörtlich! Eis-Beeren liegen ganz oben!",
        "Elektro + Eis = perfekte BoltBeam-Kombo… na gut, wenn Blizzard trifft!",
        "Falls der Sommer zu heiß wird: Ich stehe gerne mitten im Wohnzimmer! Bzzzt!",
    ],
    "0479-fan": [
        "Wirbel-Rotom! Ein Ventilator mit Schwebe-Fähigkeit und Flug-Typ… doppelt sicher vor Boden!",
        "Bzzzt! Volle Stufe gegen Hitzewellen — nur bitte keine losen Notizzettel liegen lassen!",
        "Ja, ja, ich weiß: Elektro/Flug + Schwebe ist ein bisschen übertrieben. Sicher ist sicher!",
        "Luftschnitt bereit! Fühlt sich an wie eine kräftige Sommerbrise… mit 100.000 Volt!",
        "Die entspannteste Form von allen — einfach kurz zurücklehnen und drehen lassen!",
    ],
    "0479-mow": [
        "Schneid-Rotom! Blättersturm im Vorgarten — der Rasen war noch nie so akkurat!",
        "Bzzzt! Wer den Rasen nicht mäht, bekommt es mit mir persönlich zu tun!",
        "Pass auf die Zehen auf! Diese Klingen sind genauso scharf wie mein Humor!",
        "Elektro + Pflanze? Perfekt gegen lästige Wasser-Pokémon und hohes Unkraut!",
        "Vroom-bzzzt! Gärtnern macht doppelt Spaß, wenn man dabei schweben kann!",
    ],
}

_ARCEUS_DE = [
    "Systeme stehen still… der Schöpfer betritt den Pokédex!",
    "Bzzzt… *verbeugt sich digital* — Hallo, Chef! Alles läuft nach Plan!",
    "Achtung: Göttliche Aura erkannt! Sogar meine Schaltkreise halten kurz den Atem an.",
    "Laut Legende erschuf Arceus das Universum… ich verwalte immerhin dein Living Dex!",
    "1.000 Arme braucht man für die Schöpfung — für deinen Dex reichen meine zwei Blitzarme!",
    "Die Speersäule vibriert! Urteilskraft auf 100 % geladen — heute glänzt bestimmt ein Shiny!",
]


def rotom_self_message(*, entry_id: str = "0479", last_msg: str = "") -> str:
    pool = _ROTOM_SELF_BY_FORM.get(entry_id) or _ROTOM_SELF_BY_FORM["0479"]
    return _pick_non_repeating(pool, last_msg)


def arceus_message(*, last_msg: str = "") -> str:
    return _pick_non_repeating(_ARCEUS_DE, last_msg)
