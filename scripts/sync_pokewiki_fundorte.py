#!/usr/bin/env python3
"""
Lädt die offiziellen deutschen Fundorte aller 1025 Pokémon über alle 9 Generationen
aus der PokéWiki-MediaWiki-API ({{Fangorte/Zeile/Pokémon|...}}) und speichert sie
kompakt & offline in data/pokewiki_fundorte.json.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
CATALOG_PATH = DATA_DIR / "pokedex_catalog.json"
OUT_PATH = DATA_DIR / "pokewiki_fundorte.json"

GAME_CODE_META: dict[str, tuple[str, int, bool, str]] = {
    # code: (de_label, default_gen, is_home_switch, color_hex)
    "R": ("Rot", 1, False, "#ef4444"),
    "B": ("Blau", 1, False, "#3b82f6"),
    "Ge": ("Gelb", 1, False, "#facc15"),
    "G": ("Gelb", 1, False, "#facc15"),
    "Go": ("Gold", 2, False, "#eab308"),
    "Si": ("Silber", 2, False, "#94a3b8"),
    "K": ("Kristall", 2, False, "#38bdf8"),
    "RU": ("Rubin", 3, False, "#dc2626"),
    "SA": ("Saphir", 3, False, "#2563eb"),
    "SM": ("Smaragd", 3, False, "#10b981"),
    "FR": ("Feuerrot", 3, True, "#f97316"),
    "BG": ("Blattgrün", 3, True, "#22c55e"),
    "D": ("Diamant", 4, False, "#60a5fa"),
    "P": ("Perl", 4, False, "#f472b6"),
    "PT": ("Platin", 4, False, "#94a3b8"),
    "HG": ("HeartGold", 4, False, "#f59e0b"),
    "SS": ("SoulSilver", 4, False, "#cbd5e1"),
    "S": ("Schwarz", 5, False, "#64748b"),
    "Schwarz": ("Schwarz", 5, False, "#64748b"),
    "W": ("Weiß", 5, False, "#e2e8f0"),
    "Weiß": ("Weiß", 5, False, "#e2e8f0"),
    "S2": ("Schwarz 2", 5, False, "#475569"),
    "W2": ("Weiß 2", 5, False, "#cbd5e1"),
    "X": ("X", 6, False, "#3b82f6"),
    "Y": ("Y", 6, False, "#ef4444"),
    "OR": ("Omega Rubin", 6, False, "#dc2626"),
    "AS": ("Alpha Saphir", 6, False, "#2563eb"),
    "So": ("Sonne", 7, False, "#f59e0b"),
    "M": ("Mond", 7, False, "#6366f1"),
    "US": ("Ultrasonne", 7, False, "#ea580c"),
    "UM": ("Ultramond", 7, False, "#4f46e5"),
    "LGP": ("Let's Go, Pikachu!", 7, True, "#facc15"),
    "LGE": ("Let's Go, Evoli!", 7, True, "#d97706"),
    "SW": ("Schwert", 8, True, "#06b6d4"),
    "SH": ("Schild", 8, True, "#ec4899"),
    "SWEX": ("Schwert DLC", 8, True, "#0891b2"),
    "SHEX": ("Schild DLC", 8, True, "#db2777"),
    "HOME": ("Pokémon HOME", 8, True, "#38bdf8"),
    "SD": ("Strahlender Diamant", 8, True, "#60a5fa"),
    "LP": ("Leuchtende Perle", 8, True, "#c084fc"),
    "PLA": ("Legenden: Arceus", 8, True, "#38bdf8"),
    "KA": ("Karmesin", 9, True, "#ef4444"),
    "PU": ("Purpur", 9, True, "#8b5cf6"),
    "KAEX": ("Karmesin DLC", 9, True, "#f97316"),
    "PUEX": ("Purpur DLC", 9, True, "#a855f7"),
    "PLZA": ("Legenden: Z-A", 9, True, "#10b981"),
    "PLZAEX": ("Legenden: Z-A DLC", 9, True, "#14b8a6"),
}

PASSIVE_RE = re.compile(
    r"^(?:tausch|zucht|entwicklung|entwickeln|poképorter|pokémover|pokémon\s*bank|pokémon\s*home|"
    r"nicht\s*fangbar|nicht\s*erhältlich|nur\s*durch|übertragen|transfer|—|-|–|k\.?\s*a\.?|"
    r"geheimgeschehen.*|event[- ]?verteilung.*|traumwelt|dream\s*world|pokéwalker.*|"
    r"versteckte[rn]?\s+lichtung.*)$",
    re.I,
)


def _fetch_batch(titles: list[str]) -> dict[str, str]:
    """Holt Wikitexte via curl (zuverlässige System-TLS-Zertifikate auf macOS)."""
    joined = "|".join(titles)
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "prop": "revisions",
            "rvprop": "content",
            "rvslots": "main",
            "redirects": "1",
            "format": "json",
            "titles": joined,
        }
    )
    url = f"https://www.pokewiki.de/api.php?{params}"
    last_err = ""
    for attempt in range(3):
        proc = subprocess.run(
            ["curl", "-sS", "-m", "25", "-A", "RotomDex/1.0", url],
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0 and proc.stdout.strip().startswith("{"):
            data = json.loads(proc.stdout)
            q = data.get("query", {})
            norm_map = {n["from"]: n["to"] for n in q.get("normalized", [])}
            redir_map = {r["from"]: r["to"] for r in q.get("redirects", [])}
            pages_by_title: dict[str, str] = {}
            for p in q.get("pages", {}).values():
                if "missing" in p:
                    continue
                revs = p.get("revisions") or []
                if not revs:
                    continue
                content = revs[0].get("slots", {}).get("main", {}).get("*", "")
                pages_by_title[p.get("title", "")] = content

            out: dict[str, str] = {}
            for t in titles:
                cur = t
                seen = set()
                while cur in norm_map and cur not in seen:
                    seen.add(cur)
                    cur = norm_map[cur]
                while cur in redir_map and cur not in seen:
                    seen.add(cur)
                    cur = redir_map[cur]
                if cur in pages_by_title:
                    out[t] = pages_by_title[cur]
            return out
        last_err = proc.stderr.strip() or proc.stdout[:200]
        time.sleep(0.8 * (attempt + 1))
    print(f"WARN batch failed ({titles[:2]}...): {last_err}", file=sys.stderr)
    return {}


def _extract_templates(text: str, prefix: str) -> list[str]:
    """Extrahiert alle {{prefix|...}} Vorlagen sauber unter Beachtung von Verschachtelung."""
    results: list[str] = []
    marker = "{{" + prefix
    pos = 0
    n = len(text)
    while True:
        idx = text.find(marker, pos)
        if idx == -1:
            break
        # Ensure exact template boundary (next char is | or } or whitespace)
        after = text[idx + len(marker) : idx + len(marker) + 1]
        if after not in ("|", "}", " ", "\n", "\t"):
            pos = idx + len(marker)
            continue
        depth = 0
        i = idx
        while i < n - 1:
            ch2 = text[i : i + 2]
            if ch2 == "{{":
                depth += 1
                i += 2
                continue
            if ch2 == "}}":
                depth -= 1
                i += 2
                if depth == 0:
                    results.append(text[idx + 2 : i - 2])
                    pos = i
                    break
                continue
            i += 1
        else:
            break
    return results


def _split_top_level(s: str, sep: str) -> list[str]:
    """Teilt s am Separator sep, nur außerhalb von {{...}}, [[...]] und (...)."""
    parts: list[str] = []
    buf: list[str] = []
    b_curly = 0
    b_square = 0
    b_paren = 0
    i = 0
    n = len(s)
    slen = len(sep)
    while i < n:
        ch2 = s[i : i + 2]
        if ch2 == "{{":
            b_curly += 1
            buf.append(ch2)
            i += 2
            continue
        if ch2 == "}}" and b_curly > 0:
            b_curly -= 1
            buf.append(ch2)
            i += 2
            continue
        if ch2 == "[[":
            b_square += 1
            buf.append(ch2)
            i += 2
            continue
        if ch2 == "]]" and b_square > 0:
            b_square -= 1
            buf.append(ch2)
            i += 2
            continue
        if s[i] == "(":
            b_paren += 1
            buf.append(s[i])
            i += 1
            continue
        if s[i] == ")" and b_paren > 0:
            b_paren -= 1
            buf.append(s[i])
            i += 1
            continue
        if b_curly == 0 and b_square == 0 and b_paren == 0 and s[i : i + slen] == sep:
            parts.append("".join(buf).strip())
            buf = []
            i += slen
            continue
        buf.append(s[i])
        i += 1
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def _replace_templates_clean(text: str) -> str:
    """Löst {{tt|A|B}}, {{Anmerkung|...}}, {{sk|...}} etc. sauber auf."""
    out = text
    for _ in range(5):
        changed = False
        # Iteriere über innere {{...}} ohne weitere {{ darin
        def _repl(m: re.Match[str]) -> str:
            nonlocal changed
            changed = True
            inner = m.group(1)
            parts = _split_top_level(inner, "|")
            if not parts:
                return ""
            name = parts[0].strip().lower()
            args = [p.strip() for p in parts[1:]]
            if name == "tt" and len(args) >= 2:
                return f"{args[0]} ({args[1]})"
            if name == "tt" and args:
                return args[0]
            if name == "anmerkung" and args:
                return f" ({args[0]})"
            if name in ("sk", "icon", "itemicon", "typen", "typ-icon"):
                return args[0] if (name == "sk" and args) else ""
            if name in ("#", "ref", "nur"):
                return args[0] if args else ""
            if name == "lang":
                return args[-1] if args else ""
            if name == "e":
                return ""
            if args:
                # Filter out key=val metadata args
                pos_args = [a for a in args if "=" not in a]
                return pos_args[0] if pos_args else ""
            return ""

        out = re.sub(r"\{\{([^{}]+)\}\}", _repl, out)
        if not changed:
            break
    return out


def _clean_fragment(raw: str) -> str:
    s = raw.strip()
    # Remove file/image embeds completely (handling nested brackets rarely)
    s = re.sub(r"\[\[(?:Datei|File|Bild):[^\]]*\]\]", "", s, flags=re.I)
    # Remove ref tags and HTML comments
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r"<ref[^>]*>.*?</ref>", "", s, flags=re.S | re.I)
    s = re.sub(r"<ref[^/>]*/\s*>", "", s, flags=re.I)
    s = _replace_templates_clean(s)
    # Replace wiki links [[target|display]] -> display, [[target]] -> target
    s = re.sub(r"\[\[[^|\]]*\|([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)
    # Strip remaining HTML tags (small, sup, b, i, span)
    s = re.sub(r"</?(?:small|sup|sub|b|i|span|div|strong|em|u)[^>]*>", " ", s, flags=re.I)
    # Clean wiki bold/italic quotes
    s = s.replace("'''", "").replace("''", "")
    # Normalize whitespace & empty parens
    s = re.sub(r"\(\s*\)", "", s)
    s = re.sub(r"\s+([,.;:!?])", r"\1", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _parse_ort_field(ort_raw: str) -> tuple[list[str], list[str]]:
    # Split on <br>, <br/>, <br />
    raw_lines = [ln.strip() for ln in re.split(r"<br\s*/?>", ort_raw, flags=re.I) if ln.strip()]
    if not raw_lines:
        return [], []

    main_locs: list[str] = []
    extra_lines: list[str] = []

    for idx, ln in enumerate(raw_lines):
        if idx == 0:
            # Split top-level comma-separated locations (respecting parens, links, templates)
            raw_parts = _split_top_level(ln, ",")
            for rp in raw_parts:
                cl = _clean_fragment(rp)
                if cl and cl not in main_locs:
                    main_locs.append(cl)
        else:
            cl = _clean_fragment(ln)
            if cl:
                extra_lines.append(cl)

    # Move overly verbose raid/note entries out of main_locs into extra_lines if needed
    cleaned_main: list[str] = []
    for loc in main_locs:
        if loc.lower().startswith(("dyna-raid", "tera-raid", "giga-dyna", "event-verteilung")):
            extra_lines.append(loc)
        else:
            cleaned_main.append(loc)

    if not cleaned_main and extra_lines:
        return [], extra_lines
    return cleaned_main, extra_lines


def _is_row_catchable(main_locs: list[str], extra_lines: list[str]) -> bool:
    if not main_locs:
        return any("raid" in x.lower() for x in extra_lines)
    for loc in main_locs:
        base = re.sub(r"\s*\([^)]*\)\s*", " ", loc).strip()
        # Check if location itself is passive
        if not PASSIVE_RE.match(base) and not PASSIVE_RE.match(loc):
            return True
    # Even if main_loc is e.g. "Zucht", Dyna-Raid / Tera-Raid in extra_lines makes it catchable!
    if any("raid" in x.lower() for x in extra_lines):
        return True
    return False


def _parse_fundorte_section(wikitext: str) -> list[dict[str, Any]]:
    if not wikitext:
        return []
    m = re.search(r"={2,4}\s*Fundorte\s*={2,4}(.*?)(?:\n={2,3}[^=]|\Z)", wikitext, re.S)
    if not m:
        return []
    sec = m.group(1)
    templates = _extract_templates(sec, "Fangorte/Zeile/Pokémon")
    rows: list[dict[str, Any]] = []
    cur_gen: int | None = None

    for tpl in templates:
        params_raw = _split_top_level(tpl, "|")[1:]
        kv: dict[str, str] = {}
        for pr in params_raw:
            if "=" in pr:
                k, v = pr.split("=", 1)
                kv[k.strip()] = v.strip()

        if "Gen" in kv:
            gm = re.search(r"\d+", kv["Gen"])
            if gm:
                cur_gen = int(gm.group(0))

        codes: list[str] = []
        for sp_k in ("sp1", "sp2", "sp3", "sp4", "sp5", "sp6"):
            c = kv.get(sp_k, "").strip()
            if c:
                codes.append(c)
        if not codes:
            continue

        editions: list[dict[str, Any]] = []
        is_home = False
        row_gen = cur_gen
        for c in codes:
            meta = GAME_CODE_META.get(c)
            if meta:
                lbl, def_gen, home_flag, col = meta
                editions.append({"code": c, "label": lbl, "color": col})
                if home_flag:
                    is_home = True
                if row_gen is None:
                    row_gen = def_gen
            else:
                editions.append({"code": c, "label": c, "color": "#64748b"})
        if row_gen is None:
            row_gen = 9

        # Handle occasional row with `ort1` or `ort2` or just `ort`
        ort_raw = kv.get("ort", "") or kv.get("ort1", "")
        main_locs, extra_lines = _parse_ort_field(ort_raw)
        if not main_locs and not extra_lines:
            continue

        catchable = _is_row_catchable(main_locs, extra_lines)
        rows.append(
            {
                "gen": row_gen,
                "codes": codes,
                "editions": editions,
                "is_home": is_home,
                "is_catchable": catchable,
                "main_locs": main_locs,
                "extra_lines": extra_lines,
            }
        )

    return rows


def main() -> None:
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    base_items = sorted(
        [c for c in catalog if c.get("form_category") == "Basis"],
        key=lambda x: int(x["dex_num"]),
    )
    print(f"Syncing PokéWiki Fundorte for {len(base_items)} basis Pokémon...")

    result: dict[str, list[dict[str, Any]]] = {}
    missing: list[tuple[int, str]] = []

    batch_size = 45
    total_batches = (len(base_items) + batch_size - 1) // batch_size
    for b_idx in range(0, len(base_items), batch_size):
        batch = base_items[b_idx : b_idx + batch_size]
        titles = [it["name_de"] for it in batch]
        fetched = _fetch_batch(titles)
        for it in batch:
            dex = int(it["dex_num"])
            nm = it["name_de"]
            wt = fetched.get(nm, "")
            if not wt:
                missing.append((dex, nm))
                continue
            rows = _parse_fundorte_section(wt)
            result[str(dex)] = rows
        b_num = (b_idx // batch_size) + 1
        print(f"  Batch {b_num}/{total_batches} done (ok={len(result)}, missing={len(missing)})", flush=True)
        time.sleep(0.15)

    # Retry missing with minor PokéWiki normalization (e.g. Nidoran♀/♂, Typ:Null)
    if missing:
        print(f"Retrying {len(missing)} missing entries: {missing[:15]}")
        retry_map: dict[str, tuple[int, str]] = {}
        for dex, nm in missing:
            alt = nm.replace("Typ:Null", "Typ: Null").replace("Mr. ", "Mr._")
            if alt != nm:
                retry_map[alt] = (dex, nm)
        if retry_map:
            fetched_r = _fetch_batch(list(retry_map.keys()))
            for alt, wt in fetched_r.items():
                dex, nm = retry_map[alt]
                result[str(dex)] = _parse_fundorte_section(wt)
                missing = [(d, n) for (d, n) in missing if d != dex]

    OUT_PATH.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    size_mb = OUT_PATH.stat().st_size / (1024 * 1024)
    print(f"Done! Saved {len(result)}/{len(base_items)} Pokémon -> {OUT_PATH} ({size_mb:.2f} MB)")
    if missing:
        print(f"Still missing ({len(missing)}): {missing}")

    # Quick sanity check printout
    for check_dex in (859, 25, 4, 1005):
        rows = result.get(str(check_dex), [])
        sv = [r for r in rows if any(c in ("KA", "PU", "KAEX", "PUEX") for c in r["codes"])]
        print(f"\nCheck #{check_dex:04d} (total={len(rows)} rows, SV={len(sv)} rows):")
        for r in sv:
            print(f"  {r['codes']} catchable={r['is_catchable']} main={r['main_locs']} extra={r['extra_lines']}")


if __name__ == "__main__":
    main()
