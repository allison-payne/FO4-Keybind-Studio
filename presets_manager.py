"""Dynamic startup preset suggestions and user-created preset storage for FO4 Keybind Studio."""

from __future__ import annotations

import datetime
import json
import os
import re
from typing import Any, cast

import conflict_resolver as cr
import studio_config as sc

# Preferred QoL MCM hotkeys considered first when building the startup unbound-MCM suggestion.
QOL_MCM_PRIORITY = [
    ("Dank_ECO", "hotkeyDropUW", "ECO Mobile Universal Workbench"),
    ("Dank_ECO", "hotkeyQuickMod", "ECO Quick Modification"),
    ("CommonwealthCamera", "shoulderSwap", "Commonwealth Camera Shoulder Swap"),
    ("WIO-SmartHeal", "hotkeySmartHeal", "Smart Heal Hotkey"),
    ("SS2UI", "OpenMenuHotkey", "SS2 Settlers UI Menu"),
    ("PACE", "PACEToggleHotkey", "PACE Companion Direct Orders"),
    ("Flashy_PersonalEssentials", "ANMEDKITS", "Advanced Needs 76 Medical"),
]


def get_user_presets_path() -> str:
    return os.path.join(sc.get_app_dir(), "user_presets.json")


def load_user_presets() -> list[dict[str, Any]]:
    path = get_user_presets_path()
    if not os.path.isfile(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw_obj: Any = json.load(f)
        if isinstance(raw_obj, list):
            out: list[dict[str, Any]] = []
            for p in cast(list[Any], raw_obj):
                if isinstance(p, dict):
                    p_dict = cast(dict[str, Any], p)
                    p_dict.setdefault("source", "user")
                    out.append(p_dict)
            return out
    except Exception:
        pass
    return []


def _write_user_presets(presets: list[dict[str, Any]]) -> None:
    path = get_user_presets_path()
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(presets, f, indent=2)


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    return slug or "custom"


def snapshot_binds_to_changes(binds: list[dict[str, Any]], scope: str = "mods_only") -> list[dict[str, Any]]:
    """Convert active editable binds into replayable preset change records."""
    changes: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for b in binds:
        edit = b.get("edit")
        if not edit:
            continue
        is_base = b.get("mod") == "Fallout 4 Base (ControlMap)"
        if scope == "mods_only" and is_base:
            continue
        eid = edit.get("id") or f"{b.get('mod')}::{b.get('action')}"
        if eid in seen_ids:
            continue
        seen_ids.add(eid)
        cur_val = str(edit.get("value") or "Unbound")
        target = dict(edit)
        target["newValue"] = cur_val
        changes.append(
            {
                "label": f"{b.get('mod')}: {b.get('action')} -> {cur_val}",
                "target": target,
            }
        )
    return changes


def create_user_preset(
    name: str,
    desc: str,
    binds: list[dict[str, Any]],
    scope: str = "mods_only",
    profile: str = "Default",
) -> dict[str, Any]:
    clean_name = name.strip()
    if not clean_name:
        raise ValueError("Preset name cannot be empty.")
    changes = snapshot_binds_to_changes(binds, scope=scope)
    if not changes:
        raise ValueError("No editable bindings found for the selected scope.")

    existing = load_user_presets()
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    preset = {
        "id": f"user_{_slugify(clean_name)}_{stamp}",
        "name": clean_name,
        "desc": desc.strip() or f"Saved from profile '{profile}' ({len(changes)} bindings).",
        "source": "user",
        "scope": scope,
        "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "changes": changes,
    }
    existing.insert(0, preset)
    _write_user_presets(existing)
    return preset


def delete_user_preset(preset_id: str) -> bool:
    existing = load_user_presets()
    filtered = [p for p in existing if p.get("id") != preset_id]
    if len(filtered) == len(existing):
        return False
    _write_user_presets(filtered)
    return True


def _pick_free_key(used_all: set[str], used_non_ws: set[str], reserved: set[str], edit: dict[str, Any]) -> str:
    fake_bind: dict[str, Any] = {
        "mod": "MCM",
        "category": "MCM Custom Hotkeys",
        "device": "kb",
        "keys": [],
        "action": "",
        "edit": edit,
    }
    opts = cr.candidate_keys_for_bind(fake_bind, used_all, used_non_ws, reserved, limit=1)
    if not opts:
        return ""
    reserved.add(opts[0].lower())
    return opts[0]


def build_suggested_presets(
    binds: list[dict[str, Any]],
    unbound_mcm: list[dict[str, Any]],
    auto_resolve_plan: list[dict[str, Any]],
    enabled_set: set[str],
    tacticool_toggles: dict[str, str],
    mwb_slide: str,
) -> list[dict[str, Any]]:
    """Build 2-3 load-order-aware preset suggestions dynamically on startup."""
    suggestions: list[dict[str, Any]] = []
    used_all, used_non_ws = cr.collect_used_sets(binds)

    # 1. Conflict cleanup suggestion derived directly from live auto-resolve plan
    resolvable = [p for p in auto_resolve_plan if p.get("resolvable") and p.get("target")]
    if resolvable:
        changes: list[dict[str, Any]] = []
        for p in resolvable:
            tgt = dict(p["target"])
            tgt["newValue"] = p["proposedKey"]
            changes.append(
                {
                    "label": f"[{p['conflictKey']}] {p['mod']}: {p['action']} -> {p['proposedKey']}",
                    "target": tgt,
                }
            )
        suggestions.append(
            {
                "id": "suggest_zero_conflicts",
                "name": f"Zero-Conflict Loadout ({len(changes)} Fix{'es' if len(changes) != 1 else ''})",
                "desc": (
                    "Generated from your current load order's gameplay warnings — keeps core "
                    "vanilla controls intact and moves lower-priority mod/debug binds to free keys."
                ),
                "source": "suggested",
                "changes": changes,
            }
        )

    # 2. Combat & UI Hygiene suggestion tailored to currently enabled combat/UI mods
    hygiene_changes: list[dict[str, Any]] = []
    has_tac = "Tacticool - Procedural Weapon Handling" in enabled_set
    has_zk = "ZK's Fluid Movement" in enabled_set
    has_mwb = any("modern weapon behavior" in m.lower() for m in enabled_set)
    if has_mwb and has_zk:
        target_state = "0"
        note_tag = "already OFF" if mwb_slide == "0" else "turn OFF (keep ZK Slide)"
        hygiene_changes.append(
            {
                "label": f"MWB Slide -> OFF ({note_tag})",
                "target": {"kind": "mwb_opt", "section": "Slide", "key": "bEnabled", "newValue": target_state},
            }
        )
    if has_tac:
        cur_mc = tacticool_toggles.get("bManualChamber", "1")
        cur_ha = tacticool_toggles.get("bHideAmmoCounter", "1")
        hygiene_changes.append(
            {
                "label": f"Tacticool Manual Chambering -> OFF (was {cur_mc})",
                "target": {"kind": "tacticool_opt", "section": "Chamber", "key": "bManual", "newValue": "0"},
            }
        )
        hygiene_changes.append(
            {
                "label": f"Tacticool Hide Ammo Counter -> OFF (was {cur_ha})",
                "target": {"kind": "tacticool_opt", "section": "HUD", "key": "bHideAmmoCounter", "newValue": "0"},
            }
        )

    # Also offer clean non-overlapping UI toggle keys if those UI mods are active
    reserved_ui: set[str] = set()
    by_edit_id = {b["edit"]["id"]: b for b in binds if b.get("edit") and b["edit"].get("id")}
    for eid, label_name, preferred in [
        ("f4mf.ToggleKey", "F4SE Menu Framework", ["F10", "P", "Pause"]),
        ("wheel.ConfigHotkey", "Wheel Menu Config", ["]", "[", "P"]),
        ("dearmui.ToggleKey", "Dear Modding UI", ["F12", "Pause", ";"]),
    ]:
        if eid in by_edit_id:
            b = by_edit_id[eid]
            cur = b["edit"].get("value", "")
            # Only include if unbound or colliding; otherwise keep current non-conflicting setting
            pick = next((k for k in preferred if k.lower() not in used_non_ws and k.lower() not in reserved_ui), cur)
            if cur in ("Unbound", "") or any(p.get("conflictKey") == cur for p in resolvable):
                tgt = dict(b["edit"])
                tgt["newValue"] = pick
                reserved_ui.add(pick.lower())
                hygiene_changes.append({"label": f"{label_name} -> {pick}", "target": tgt})

    if hygiene_changes:
        suggestions.append(
            {
                "id": "suggest_combat_ui_hygiene",
                "name": "Combat & UI Streamlined Preset",
                "desc": (
                    "Tailored to your enabled combat/movement/UI mods (ZK Fluid Movement / MWB / "
                    "Tacticool / UI overlays) to eliminate duplicate slide triggers and streamline combat toggles."
                ),
                "source": "suggested",
                "changes": hygiene_changes,
            }
        )

    # 3. Quick-Bind Top Unbound MCM Hotkeys using live free keys
    if unbound_mcm:
        reserved_mcm: set[str] = set()
        picked_mcm: list[dict[str, Any]] = []
        used_ids: set[tuple[str, str]] = set()

        # Priority matches first
        for mod_id, hk_id, friendly in QOL_MCM_PRIORITY:
            match = next((u for u in unbound_mcm if u.get("mcm_id") == mod_id and u.get("id") == hk_id), None)
            if not match:
                continue
            free_k = _pick_free_key(used_all, used_non_ws, reserved_mcm, match["edit"])
            if not free_k:
                break
            tgt = dict(match["edit"])
            tgt["newValue"] = free_k
            used_ids.add((mod_id, hk_id))
            picked_mcm.append({"label": f"{friendly} -> {free_k}", "target": tgt})
            if len(picked_mcm) >= 4:
                break

        # Fill up to 4 with remaining unbound MCM hotkeys from load order
        if len(picked_mcm) < 4:
            for u in unbound_mcm:
                sig = (u.get("mcm_id", ""), u.get("id", ""))
                if sig in used_ids:
                    continue
                free_k = _pick_free_key(used_all, used_non_ws, reserved_mcm, u["edit"])
                if not free_k:
                    break
                tgt = dict(u["edit"])
                tgt["newValue"] = free_k
                used_ids.add(sig)
                picked_mcm.append({"label": f"{u.get('mod')}: {u.get('desc')} -> {free_k}", "target": tgt})
                if len(picked_mcm) >= 4:
                    break

        if picked_mcm:
            suggestions.append(
                {
                    "id": "suggest_unbound_mcm_starter",
                    "name": f"Quick-Bind Top {len(picked_mcm)} Unbound MCM Hotkeys",
                    "desc": (
                        "Assigns collision-free keys (including modifier fallback if single keys are full) "
                        "to top unbound MCM actions detected in your load order."
                    ),
                    "source": "suggested",
                    "changes": picked_mcm,
                }
            )

    # Ensure at least 2 suggestions even when the load order has 0 conflicts and 0 unbound MCMs
    if len(suggestions) < 2 and has_tac:
        suggestions.append(
            {
                "id": "suggest_tactical_realism",
                "name": "Tacticool Full Manual Realism",
                "desc": (
                    "Enables Tacticool manual chambering and hides the HUD ammo counter for hardcore weapon handling."
                ),
                "source": "suggested",
                "changes": [
                    {
                        "label": "Tacticool Manual Chambering -> ON (1)",
                        "target": {
                            "kind": "tacticool_opt",
                            "section": "Chamber",
                            "key": "bManual",
                            "newValue": "1",
                        },
                    },
                    {
                        "label": "Tacticool Hide Ammo Counter -> ON (1)",
                        "target": {
                            "kind": "tacticool_opt",
                            "section": "HUD",
                            "key": "bHideAmmoCounter",
                            "newValue": "1",
                        },
                    },
                ],
            }
        )

    return suggestions[:3]
