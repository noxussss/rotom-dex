"""
Aktive Shiny-Hunts Persistenz, Shiny-Odds-Tabelle & Wahrscheinlichkeits-Rechner.
"""

from __future__ import annotations

import json
import uuid
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from dex.storage import DATA_DIR, normalize_game_name

HUNTS_PATH = DATA_DIR / "hunts.json"

# (odds_without_charm, odds_with_charm)
METHOD_ODDS: dict[str, tuple[int, int]] = {
    "Outbreak + Sandwich": (683, 512),
    "Sandwich": (1024, 683),
    "Mass Outbreak": (1365, 819),
    "Massive Mass Outbreak": (315, 216),
    "Masuda": (683, 512),
    "Random Encounter": (4096, 1365),
    "Full Odds": (4096, 1365),
    "Soft Reset": (4096, 1365),
    "Dynamax Adventure": (300, 100),
    "Tera-Raid / Raid": (4103, 4103),
    "SOS-Chaining": (315, 273),
    "PokéRadar": (99, 99),
    "DexNav": (683, 476),
    "Chain Fishing": (100, 100),
    "Horde Encounter": (819, 273),
    "Friend Safari": (819, 585),
    "Ultra Wormhole": (100, 100),
    "Catch Combo": (315, 273),
    "Community Day (GO)": (25, 25),
    "GO Wild / Research / Raid": (64, 64),
    "Event / Mystery Gift": (1, 1),
    "Entwicklung": (1, 1),
    "Tausch / Trade": (1, 1),
}


def get_default_odds(method: str, shiny_charm: bool) -> int:
    pair = METHOD_ODDS.get(method, (4096, 1365))
    return pair[1] if shiny_charm else pair[0]


def cumulative_shiny_prob(encounters: int, odds_denom: int) -> float:
    """Wahrscheinlichkeit (in %), nach `encounters` Versuchen mindestens 1 Shiny gesehen zu haben."""
    if encounters <= 0 or odds_denom <= 0:
        return 0.0
    if odds_denom == 1:
        return 100.0
    p = 1.0 - (1.0 - 1.0 / odds_denom) ** encounters
    return min(99.99, max(0.0, p * 100.0))


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _default_hunts_payload() -> dict[str, Any]:
    return {
        "active": [],
        "completed": [],
        "deleted_ids": {},
        "updated_at": "",
    }


def load_hunts() -> dict[str, Any]:
    if not HUNTS_PATH.exists():
        return _default_hunts_payload()
    try:
        data = json.loads(HUNTS_PATH.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return _default_hunts_payload()
        data.setdefault("active", [])
        data.setdefault("completed", [])
        data.setdefault("deleted_ids", {})
        data.setdefault("updated_at", "")
        return data
    except (OSError, json.JSONDecodeError):
        return _default_hunts_payload()


def save_hunts(data: dict[str, Any], *, sync_remote: bool = True) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    data.setdefault("deleted_ids", {})
    if sync_remote or not data.get("updated_at"):
        data["updated_at"] = _utc_now_iso()
    tmp = HUNTS_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(HUNTS_PATH)
    if sync_remote:
        from dex.cloud_sync import push_current_bundle_async

        push_current_bundle_async()


def create_hunt(
    entry_id: str,
    *,
    game: str,
    method: str,
    shiny_charm: bool,
    odds_denom: int,
    notes: str = "",
) -> dict[str, Any]:
    data = load_hunts()
    now_iso = _utc_now_iso()
    hunt = {
        "id": uuid.uuid4().hex[:10],
        "entry_id": entry_id,
        "game": normalize_game_name(game),
        "method": (method or "").strip(),
        "shiny_charm": bool(shiny_charm),
        "odds_denom": max(1, int(odds_denom)),
        "encounters": 0,
        "phase": 1,
        "phase_log": [],
        "notes": (notes or "").strip(),
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "updated_at": now_iso,
    }
    data["active"].insert(0, hunt)
    save_hunts(data)
    return hunt


def adjust_encounters(hunt_id: str, delta: int | None = None, absolute: int | None = None) -> None:
    data = load_hunts()
    now_iso = _utc_now_iso()
    for h in data["active"]:
        if h["id"] == hunt_id:
            if absolute is not None:
                h["encounters"] = max(0, int(absolute))
            elif delta is not None:
                h["encounters"] = max(0, int(h.get("encounters", 0)) + int(delta))
            h["updated_at"] = now_iso
            break
    save_hunts(data)


def add_phase(hunt_id: str, phase_pokemon: str = "") -> None:
    data = load_hunts()
    now_iso = _utc_now_iso()
    for h in data["active"]:
        if h["id"] == hunt_id:
            cur_phase = int(h.get("phase", 1))
            cur_enc = int(h.get("encounters", 0))
            h.setdefault("phase_log", []).append({
                "phase": cur_phase,
                "encounters": cur_enc,
                "pokemon": (phase_pokemon or "").strip() or "Phasen-Shiny",
                "date": date.today().isoformat(),
            })
            h["phase"] = cur_phase + 1
            h["updated_at"] = now_iso
            break
    save_hunts(data)


def delete_hunt(hunt_id: str) -> None:
    data = load_hunts()
    data["active"] = [h for h in data["active"] if h["id"] != hunt_id]
    data.setdefault("deleted_ids", {})[hunt_id] = _utc_now_iso()
    save_hunts(data)


def complete_hunt(hunt_id: str) -> dict[str, Any] | None:
    """Verschiebt den Hunt in `completed` und gibt ihn zur Übernahme in den Living Dex zurück."""
    data = load_hunts()
    now_iso = _utc_now_iso()
    target = None
    remaining = []
    for h in data["active"]:
        if h["id"] == hunt_id and target is None:
            target = dict(h)
            target["completed_at"] = datetime.now().isoformat(timespec="seconds")
            target["caught_date"] = date.today().isoformat()
            target["updated_at"] = now_iso
        else:
            remaining.append(h)
    if target is None:
        return None
    data["active"] = remaining
    data["completed"].insert(0, target)
    save_hunts(data)
    return target
