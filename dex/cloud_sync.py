"""
2-Wege-Cloud-Sync über Supabase (PostgREST) für Rotom Dex.
Nutzt dieselbe `public.rotom_app_state`-Tabelle wie Rotom TV (`app_key = 'rotom_dex'`).

Priorität der Zugangsdaten:
1. `st.secrets["supabase"]` (Streamlit Community Cloud / `.streamlit/secrets.toml`)
2. Umgebungsvariablen `SUPABASE_URL`, `SUPABASE_KEY` (optional `SUPABASE_APP_KEY`)
3. Lokale Datei `data/cloud_sync.json` (nicht im Git-Repo!)
"""

from __future__ import annotations

import copy
import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

APP_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = APP_DIR / "data"
SYNC_CONFIG_PATH = DATA_DIR / "cloud_sync.json"

DEFAULT_APP_KEY = "rotom_dex"
TABLE_NAME = "rotom_app_state"
TIMEOUT_S = 5.0


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _parse_iso(ts: Any) -> str:
    return str(ts or "").strip()


def _clean_secret(val: Any) -> str:
    s = str(val or "").strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ('"', "'"):
        s = s[1:-1].strip()
    return s


def _key_diag_hint(key: str) -> str:
    if not key:
        return "Key leer."
    if key.startswith("<"):
        return f"Hinweis: Key ist noch ein Platzhalter ({len(key)} Zeichen)."
    if key.startswith("sb_secret_"):
        return f"Hinweis: Typ sb_secret_… ({len(key)} Zeichen)."
    if key.startswith("sb_publishable_"):
        return (
            f"Hinweis: Typ sb_publishable_… ({len(key)} Zeichen) – "
            "bitte den geheimen sb_secret_- oder service_role-Key verwenden."
        )
    if key.startswith("eyJ"):
        return f"Hinweis: Typ JWT eyJ… ({len(key)} Zeichen)."
    return (
        f"Hinweis: Unbekanntes Key-Format ({len(key)} Zeichen) – "
        "erwartet wird sb_secret_… oder service_role JWT."
    )


def load_sync_config() -> dict[str, str]:
    """Liest Supabase-Konfiguration aus Secrets, ENV oder `data/cloud_sync.json`."""
    # 1. Streamlit secrets ([supabase] oder top-level SUPABASE_URL / SUPABASE_SERVICE_KEY)
    try:
        import streamlit as st

        if "supabase" in st.secrets:
            sec = st.secrets["supabase"]
            url = _clean_secret(sec.get("url", "")).rstrip("/")
            key = _clean_secret(sec.get("key") or sec.get("service_key") or "")
            app_key = _clean_secret(sec.get("app_key", DEFAULT_APP_KEY)) or DEFAULT_APP_KEY
            if url and key:
                return {"url": url, "key": key, "app_key": app_key, "source": "secrets"}

        top_url = _clean_secret(st.secrets.get("SUPABASE_URL", "")).rstrip("/")
        top_key = _clean_secret(
            st.secrets.get("SUPABASE_SERVICE_KEY")
            or st.secrets.get("SUPABASE_KEY")
            or ""
        )
        if top_url and top_key:
            top_app = _clean_secret(st.secrets.get("SUPABASE_APP_KEY", DEFAULT_APP_KEY)) or DEFAULT_APP_KEY
            return {"url": top_url, "key": top_key, "app_key": top_app, "source": "secrets"}
    except Exception:
        pass

    # 2. Environment variables
    env_url = _clean_secret(os.environ.get("SUPABASE_URL", "")).rstrip("/")
    env_key = _clean_secret(
        os.environ.get("SUPABASE_SERVICE_KEY")
        or os.environ.get("SUPABASE_KEY")
        or ""
    )
    if env_url and env_key:
        return {
            "url": env_url,
            "key": env_key,
            "app_key": _clean_secret(os.environ.get("SUPABASE_APP_KEY", DEFAULT_APP_KEY)) or DEFAULT_APP_KEY,
            "source": "env",
        }

    # 3. Local JSON config (never committed)
    if SYNC_CONFIG_PATH.exists():
        try:
            raw = json.loads(SYNC_CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                url = _clean_secret(raw.get("url", "")).rstrip("/")
                key = _clean_secret(raw.get("key", ""))
                app_key = _clean_secret(raw.get("app_key", DEFAULT_APP_KEY)) or DEFAULT_APP_KEY
                if url and key:
                    return {"url": url, "key": key, "app_key": app_key, "source": "local_file"}
        except (OSError, json.JSONDecodeError):
            pass

    return {"url": "", "key": "", "app_key": DEFAULT_APP_KEY, "source": "none"}


def is_cloud_sync_configured() -> bool:
    cfg = load_sync_config()
    return bool(cfg["url"] and cfg["key"])


def save_local_sync_config(url: str, key: str, app_key: str = DEFAULT_APP_KEY) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "url": _clean_secret(url).rstrip("/"),
        "key": _clean_secret(key),
        "app_key": _clean_secret(app_key) or DEFAULT_APP_KEY,
    }
    SYNC_CONFIG_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def clear_local_sync_config() -> None:
    if SYNC_CONFIG_PATH.exists():
        SYNC_CONFIG_PATH.unlink()


def _headers(api_key: str, *, prefer: str | None = None) -> dict[str, str]:
    h = {
        "apikey": api_key,
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    if prefer:
        h["Prefer"] = prefer
    return h


def _rest_url(base_url: str) -> str:
    return f"{base_url}/rest/v1/{TABLE_NAME}"


def _dedupe_strs(seq: Any) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    if not isinstance(seq, list):
        return out
    for x in seq:
        sx = str(x).strip()
        if sx and sx not in seen:
            seen.add(sx)
            out.append(sx)
    return out


def _merge_progress(
    local_p: dict[str, Any],
    remote_p: dict[str, Any],
    local_bundle_ts: str,
    remote_bundle_ts: str,
) -> tuple[dict[str, Any], bool]:
    loc_fallback_ts = _parse_iso(local_p.get("last_updated")) or local_bundle_ts
    rem_fallback_ts = _parse_iso(remote_p.get("last_updated")) or remote_bundle_ts

    loc_entries = local_p.get("entries") if isinstance(local_p.get("entries"), dict) else {}
    rem_entries = remote_p.get("entries") if isinstance(remote_p.get("entries"), dict) else {}
    loc_ets = local_p.get("entry_ts") if isinstance(local_p.get("entry_ts"), dict) else {}
    rem_ets = remote_p.get("entry_ts") if isinstance(remote_p.get("entry_ts"), dict) else {}

    all_eids = set(loc_entries.keys()) | set(rem_entries.keys()) | set(loc_ets.keys()) | set(rem_ets.keys())
    merged_entries: dict[str, Any] = {}
    merged_ets: dict[str, str] = {}

    for eid in all_eids:
        l_has_ts = eid in loc_ets
        r_has_ts = eid in rem_ets
        l_in = eid in loc_entries
        r_in = eid in rem_entries
        l_t = _parse_iso(loc_ets.get(eid)) or (loc_fallback_ts if l_in else "")
        r_t = _parse_iso(rem_ets.get(eid)) or (rem_fallback_ts if r_in else "")

        if l_has_ts or r_has_ts:
            # Mindestens eine Seite führt einen echten Zeitstempel für diese ID (inkl. Un-Catch-Tombstone)
            if l_has_ts and not r_has_ts:
                pick_local = l_t >= r_t
            elif r_has_ts and not l_has_ts:
                pick_local = l_t > r_t
            else:
                pick_local = l_t >= r_t
        elif l_in and r_in:
            pick_local = l_t >= r_t
        else:
            # Nur auf einer Seite vorhanden und nirgends ein Tombstone -> übernehmen
            pick_local = l_in

        if pick_local:
            if l_in:
                merged_entries[str(eid)] = copy.deepcopy(loc_entries[eid])
            if l_t:
                merged_ets[str(eid)] = l_t
        else:
            if r_in:
                merged_entries[str(eid)] = copy.deepcopy(rem_entries[eid])
            if r_t:
                merged_ets[str(eid)] = r_t

    merged_custom_games = _dedupe_strs(list(local_p.get("custom_games") or []) + list(remote_p.get("custom_games") or []))
    merged_custom_methods = _dedupe_strs(list(local_p.get("custom_methods") or []) + list(remote_p.get("custom_methods") or []))

    merged = {
        "entries": merged_entries,
        "entry_ts": merged_ets,
        "custom_games": merged_custom_games,
        "custom_methods": merged_custom_methods,
        "last_updated": max(loc_fallback_ts, rem_fallback_ts) or _now_iso(),
    }

    diff_from_remote = (
        merged_entries != rem_entries
        or merged_ets != rem_ets
        or merged_custom_games != _dedupe_strs(remote_p.get("custom_games") or [])
        or merged_custom_methods != _dedupe_strs(remote_p.get("custom_methods") or [])
    )
    return merged, diff_from_remote


def _hunt_ts(h: dict[str, Any], fallback_ts: str) -> str:
    return (
        _parse_iso(h.get("updated_at"))
        or _parse_iso(h.get("completed_at"))
        or _parse_iso(h.get("started_at"))
        or fallback_ts
    )


def _merge_hunts(
    local_h: dict[str, Any],
    remote_h: dict[str, Any],
    local_bundle_ts: str,
    remote_bundle_ts: str,
) -> tuple[dict[str, Any], bool]:
    loc_fb = _parse_iso(local_h.get("updated_at")) or local_bundle_ts
    rem_fb = _parse_iso(remote_h.get("updated_at")) or remote_bundle_ts

    loc_del = local_h.get("deleted_ids") if isinstance(local_h.get("deleted_ids"), dict) else {}
    rem_del = remote_h.get("deleted_ids") if isinstance(remote_h.get("deleted_ids"), dict) else {}
    merged_del: dict[str, str] = {}
    for hid in set(loc_del.keys()) | set(rem_del.keys()):
        merged_del[str(hid)] = max(_parse_iso(loc_del.get(hid)), _parse_iso(rem_del.get(hid)))

    loc_act = {str(h["id"]): h for h in (local_h.get("active") or []) if isinstance(h, dict) and h.get("id")}
    rem_act = {str(h["id"]): h for h in (remote_h.get("active") or []) if isinstance(h, dict) and h.get("id")}
    loc_cmp = {str(h["id"]): h for h in (local_h.get("completed") or []) if isinstance(h, dict) and h.get("id")}
    rem_cmp = {str(h["id"]): h for h in (remote_h.get("completed") or []) if isinstance(h, dict) and h.get("id")}

    all_hids = set(loc_act.keys()) | set(rem_act.keys()) | set(loc_cmp.keys()) | set(rem_cmp.keys())
    merged_active: list[dict[str, Any]] = []
    merged_completed: list[dict[str, Any]] = []

    for hid in all_hids:
        del_ts = merged_del.get(hid, "")
        in_cmp = hid in loc_cmp or hid in rem_cmp
        if in_cmp:
            l_obj = loc_cmp.get(hid)
            r_obj = rem_cmp.get(hid)
            l_t = _hunt_ts(l_obj, loc_fb) if l_obj else ""
            r_t = _hunt_ts(r_obj, rem_fb) if r_obj else ""
            best_obj = l_obj if (l_obj and (not r_obj or l_t >= r_t)) else r_obj
            best_t = max(l_t, r_t)
            if best_obj and (not del_ts or best_t > del_ts):
                merged_completed.append(copy.deepcopy(best_obj))
            continue

        l_obj = loc_act.get(hid)
        r_obj = rem_act.get(hid)
        l_t = _hunt_ts(l_obj, loc_fb) if l_obj else ""
        r_t = _hunt_ts(r_obj, rem_fb) if r_obj else ""
        if l_obj and r_obj:
            if l_t > r_t:
                pick = l_obj
                best_t = l_t
            elif r_t > l_t:
                pick = r_obj
                best_t = r_t
            else:
                l_score = (int(l_obj.get("phase", 1) or 1), int(l_obj.get("encounters", 0) or 0))
                r_score = (int(r_obj.get("phase", 1) or 1), int(r_obj.get("encounters", 0) or 0))
                pick = l_obj if l_score >= r_score else r_obj
                best_t = l_t
        else:
            pick = l_obj or r_obj
            best_t = l_t if l_obj else r_t

        if pick and (not del_ts or best_t > del_ts):
            merged_active.append(copy.deepcopy(pick))

    merged_active.sort(key=lambda h: _parse_iso(h.get("started_at")), reverse=True)
    merged_completed.sort(
        key=lambda h: _parse_iso(h.get("completed_at")) or _parse_iso(h.get("caught_date")),
        reverse=True,
    )

    merged = {
        "active": merged_active,
        "completed": merged_completed,
        "deleted_ids": merged_del,
        "updated_at": max(loc_fb, rem_fb) or _now_iso(),
    }

    diff_from_remote = (
        merged_active != [h for h in (remote_h.get("active") or []) if isinstance(h, dict)]
        or merged_completed != [h for h in (remote_h.get("completed") or []) if isinstance(h, dict)]
        or merged_del != rem_del
    )
    # Normalisierte Vergleichs-Prüfung (Sortierreihenfolge egal, falls identischer Inhalt)
    if diff_from_remote:
        rem_act_cmp = sorted(
            [h for h in (remote_h.get("active") or []) if isinstance(h, dict) and h.get("id")],
            key=lambda h: _parse_iso(h.get("started_at")),
            reverse=True,
        )
        rem_cmp_cmp = sorted(
            [h for h in (remote_h.get("completed") or []) if isinstance(h, dict) and h.get("id")],
            key=lambda h: _parse_iso(h.get("completed_at")) or _parse_iso(h.get("caught_date")),
            reverse=True,
        )
        diff_from_remote = (
            merged_active != rem_act_cmp
            or merged_completed != rem_cmp_cmp
            or merged_del != rem_del
        )
    return merged, diff_from_remote


def _merge_ui_prefs(
    local_u: dict[str, Any],
    remote_u: dict[str, Any],
    local_bundle_ts: str,
    remote_bundle_ts: str,
) -> tuple[dict[str, Any], bool]:
    loc_ts = _parse_iso(local_u.get("updated_at")) or local_bundle_ts
    rem_ts = _parse_iso(remote_u.get("updated_at")) or remote_bundle_ts
    local_newer = loc_ts >= rem_ts

    # Per-Item Wishlist Merge mit Tombstone-Timestamps
    loc_wl = _dedupe_strs(local_u.get("wishlist") or [])
    rem_wl = _dedupe_strs(remote_u.get("wishlist") or [])
    loc_wl_set = set(loc_wl)
    rem_wl_set = set(rem_wl)
    loc_wl_ts = local_u.get("wishlist_ts") if isinstance(local_u.get("wishlist_ts"), dict) else {}
    rem_wl_ts = remote_u.get("wishlist_ts") if isinstance(remote_u.get("wishlist_ts"), dict) else {}

    wl_winners: set[str] = set()
    merged_wl_ts: dict[str, str] = {}
    for iid in loc_wl_set | rem_wl_set | set(loc_wl_ts.keys()) | set(rem_wl_ts.keys()):
        l_has = iid in loc_wl_set or iid in loc_wl_ts
        r_has = iid in rem_wl_set or iid in rem_wl_ts
        l_t = _parse_iso(loc_wl_ts.get(iid)) or (loc_ts if iid in loc_wl_set else "")
        r_t = _parse_iso(rem_wl_ts.get(iid)) or (rem_ts if iid in rem_wl_set else "")
        if l_has and (not r_has or l_t >= r_t):
            if iid in loc_wl_set:
                wl_winners.add(iid)
            if l_t:
                merged_wl_ts[iid] = l_t
        elif r_has:
            if iid in rem_wl_set:
                wl_winners.add(iid)
            if r_t:
                merged_wl_ts[iid] = r_t

    primary_wl = loc_wl if local_newer else rem_wl
    secondary_wl = rem_wl if local_newer else loc_wl
    merged_wl: list[str] = []
    seen_wl: set[str] = set()
    for sx in primary_wl + secondary_wl:
        if sx in wl_winners and sx not in seen_wl:
            seen_wl.add(sx)
            merged_wl.append(sx)

    merged = copy.deepcopy(remote_u if not local_newer else local_u)
    other = local_u if not local_newer else remote_u
    for scalar_key in ("rotom_skin", "rotom_pinned_look", "rotom_idle_freq", "sound_fx"):
        if scalar_key not in merged and scalar_key in other:
            merged[scalar_key] = other[scalar_key]
    merged["wishlist"] = merged_wl
    merged["wishlist_ts"] = merged_wl_ts
    merged["updated_at"] = max(loc_ts, rem_ts) or _now_iso()

    diff_from_remote = (
        merged["wishlist"] != rem_wl
        or merged["wishlist_ts"] != rem_wl_ts
        or any(merged.get(k) != remote_u.get(k) for k in ("rotom_skin", "rotom_pinned_look", "rotom_idle_freq", "sound_fx"))
    )
    return merged, diff_from_remote


def merge_bundle(local: dict[str, Any], remote: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    """Zeitstempel-basiertes 2-Wege-Merge des kompletten Rotom-Dex-Zustands."""
    loc_b_ts = _parse_iso(local.get("updated_at"))
    rem_b_ts = _parse_iso(remote.get("updated_at"))

    merged_p, p_diff = _merge_progress(
        local.get("progress") if isinstance(local.get("progress"), dict) else {},
        remote.get("progress") if isinstance(remote.get("progress"), dict) else {},
        loc_b_ts,
        rem_b_ts,
    )
    merged_h, h_diff = _merge_hunts(
        local.get("hunts") if isinstance(local.get("hunts"), dict) else {},
        remote.get("hunts") if isinstance(remote.get("hunts"), dict) else {},
        loc_b_ts,
        rem_b_ts,
    )
    merged_u, u_diff = _merge_ui_prefs(
        local.get("ui_prefs") if isinstance(local.get("ui_prefs"), dict) else {},
        remote.get("ui_prefs") if isinstance(remote.get("ui_prefs"), dict) else {},
        loc_b_ts,
        rem_b_ts,
    )

    merged_ts = max(
        loc_b_ts,
        rem_b_ts,
        _parse_iso(merged_p.get("last_updated")),
        _parse_iso(merged_h.get("updated_at")),
        _parse_iso(merged_u.get("updated_at")),
    ) or _now_iso()

    merged = {
        "version": 1,
        "updated_at": merged_ts,
        "progress": merged_p,
        "hunts": merged_h,
        "ui_prefs": merged_u,
    }
    return merged, (p_diff or h_diff or u_diff)


def build_local_bundle() -> dict[str, Any]:
    from dex.hunts import load_hunts
    from dex.rotom_skins import load_all_prefs
    from dex.storage import load_progress

    progress = load_progress()
    hunts = load_hunts()
    ui_prefs = load_all_prefs()
    ts = max(
        _parse_iso(progress.get("last_updated")),
        _parse_iso(hunts.get("updated_at")),
        _parse_iso(ui_prefs.get("updated_at")),
    ) or _now_iso()
    return {
        "version": 1,
        "updated_at": ts,
        "progress": progress,
        "hunts": hunts,
        "ui_prefs": ui_prefs,
    }


def apply_bundle_locally(bundle: dict[str, Any]) -> None:
    from dex.hunts import save_hunts
    from dex.rotom_skins import save_all_prefs
    from dex.storage import save_progress

    if isinstance(bundle.get("progress"), dict):
        save_progress(bundle["progress"], sync_remote=False)
    if isinstance(bundle.get("hunts"), dict):
        save_hunts(bundle["hunts"], sync_remote=False)
    if isinstance(bundle.get("ui_prefs"), dict):
        save_all_prefs(bundle["ui_prefs"], sync_remote=False)


def test_connection() -> tuple[bool, str]:
    cfg = load_sync_config()
    if not cfg["url"] or not cfg["key"]:
        return False, "Keine Supabase-Zugangsdaten hinterlegt."
    try:
        r = requests.get(
            _rest_url(cfg["url"]),
            params={"select": "app_key,updated_at", "app_key": f"eq.{cfg['app_key']}"},
            headers=_headers(cfg["key"]),
            timeout=TIMEOUT_S,
        )
        if r.status_code == 200:
            rows = r.json()
            if rows:
                return True, f"Verbunden! Cloud-Eintrag für „{cfg['app_key']}“ gefunden."
            return True, f"Verbunden! Tabelle bereit (erster Sync legt „{cfg['app_key']}“ an)."
        extra = f" {_key_diag_hint(cfg['key'])}" if r.status_code == 401 else ""
        return False, f"Supabase HTTP {r.status_code}: {r.text[:160]}{extra}"
    except Exception as exc:
        return False, f"Verbindungsfehler: {exc}"


def push_bundle(bundle: dict[str, Any]) -> tuple[bool, str]:
    cfg = load_sync_config()
    if not cfg["url"] or not cfg["key"]:
        return False, "Supabase nicht konfiguriert."
    ts = _parse_iso(bundle.get("updated_at")) or _now_iso()
    body = {
        "app_key": cfg["app_key"],
        "payload": bundle,
        "updated_at": ts,
    }
    try:
        r = requests.post(
            _rest_url(cfg["url"]),
            params={"on_conflict": "app_key"},
            headers=_headers(cfg["key"], prefer="resolution=merge-duplicates,return=minimal"),
            json=body,
            timeout=TIMEOUT_S,
        )
        if r.status_code in (200, 201, 204):
            return True, "Cloud-Stand aktualisiert."
        extra = f" {_key_diag_hint(cfg['key'])}" if r.status_code == 401 else ""
        return False, f"Push fehlgeschlagen (HTTP {r.status_code}): {r.text[:160]}{extra}"
    except Exception as exc:
        return False, f"Cloud-Push nicht erreichbar: {exc}"


def pull_and_merge_bundle(local_bundle: dict[str, Any]) -> tuple[bool, str, dict[str, Any]]:
    cfg = load_sync_config()
    if not cfg["url"] or not cfg["key"]:
        return False, "Supabase nicht konfiguriert.", local_bundle
    try:
        r = requests.get(
            _rest_url(cfg["url"]),
            params={"select": "payload,updated_at", "app_key": f"eq.{cfg['app_key']}"},
            headers=_headers(cfg["key"]),
            timeout=TIMEOUT_S,
        )
        if r.status_code != 200:
            extra = f" {_key_diag_hint(cfg['key'])}" if r.status_code == 401 else ""
            return False, f"Pull fehlgeschlagen (HTTP {r.status_code}): {r.text[:160]}{extra}", local_bundle
        rows = r.json()
        if not rows:
            ok_p, msg_p = push_bundle(local_bundle)
            if ok_p:
                return True, "Erster Cloud-Upload abgeschlossen!", local_bundle
            return False, msg_p, local_bundle

        remote_payload = rows[0].get("payload") or {}
        if not isinstance(remote_payload, dict):
            remote_payload = {}
        if not remote_payload.get("updated_at") and rows[0].get("updated_at"):
            remote_payload["updated_at"] = str(rows[0]["updated_at"])

        merged, should_push = merge_bundle(local_bundle, remote_payload)
        if should_push:
            ok_p, msg_p = push_bundle(merged)
            if not ok_p:
                return False, f"Merge lokal geladen, aber Push fehlgeschlagen: {msg_p}", merged
            return True, "Synchronisiert (lokale Änderungen in die Cloud übertragen).", merged
        return True, "Synchronisiert (aktueller Cloud-Stand geladen).", merged
    except Exception as exc:
        return False, f"Offline / Cloud nicht erreichbar: {exc}", local_bundle


def push_current_bundle_async() -> None:
    if not is_cloud_sync_configured():
        return
    snapshot = copy.deepcopy(build_local_bundle())
    threading.Thread(target=push_bundle, args=(snapshot,), daemon=True).start()


def sync_with_cloud() -> tuple[bool, str, dict[str, Any]]:
    """Zieht den aktuellen Cloud-Stand, merged ihn per Zeitstempel lokal und pusht bei Bedarf."""
    local_bundle = build_local_bundle()
    ok, msg, merged = pull_and_merge_bundle(local_bundle)
    if ok:
        apply_bundle_locally(merged)
    return ok, msg, merged
