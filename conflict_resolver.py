"""Conflict classification and automatic resolution planner for Fallout 4 Keybind Studio."""

from __future__ import annotations

from typing import Any, Optional, cast

# Vanilla ControlMap actions that should never be moved automatically unless nothing else is movable.
CORE_VANILLA_EVENTS = {
    "Forward",
    "Back",
    "StrafeLeft",
    "StrafeRight",
    "PrimaryAttack",
    "SecondaryAttack",
    "Melee",
    "Activate",
    "ReadyWeapon",
    "Pipboy",
    "TogglePOV",
    "Jump",
    "Sprint",
    "VATS",
    "Sneak",
    "Run",
    "ToggleAlwaysRun",
    "AutoMove",
    "Quickkeys",
    "Quicksave",
    "Quickload",
    "Pause",
    "Screenshot",
    "Console",
    *(f"Quickkey{i}" for i in range(1, 13)),
}

SECONDARY_VANILLA_EVENTS = {
    "QuickStats",
    "QuickInventory",
    "QuickData",
    "QuickMap",
    "QuickRadio",
}

DEBUG_VANILLA_EVENTS = {
    "CameraPath",
    "ConsoleToggles",
}

UNSHIFTED_CANDIDATE_POOL = [
    "P",
    "Pause",
    "[",
    "]",
    ";",
    "'",
    ",",
    ".",
    "\\",
    "Z",
    "U",
    "F10",
    "F12",
    "F2",
    "F3",
    "F4",
    "F6",
    "F7",
    "F8",
    "F9",
    "ScrLk",
    "Num *",
    "Num /",
    "Num -",
    "Num +",
]

MODIFIER_BASE_KEYS = [
    "P",
    "U",
    "K",
    "L",
    "H",
    "J",
    "N",
    "M",
    "B",
    "G",
    "T",
    "Y",
    "O",
    "[",
    "]",
    ";",
    "'",
    ",",
    ".",
    "F2",
    "F3",
    "F4",
    "F6",
    "F7",
    "F8",
]

MODIFIER_PREFIXES = ("Shift", "Ctrl", "Alt")

CANONICAL_MODIFIER_MAP = {
    "lshift": "Shift",
    "rshift": "Shift",
    "shift": "Shift",
    "lctrl": "Ctrl",
    "rctrl": "Ctrl",
    "ctrl": "Ctrl",
    "control": "Ctrl",
    "lalt": "Alt",
    "ralt": "Alt",
    "alt": "Alt",
}


def normalize_combo(keys: list[str] | str) -> str:
    """Normalize a key or chord (e.g. ['LShift', 'H'] -> 'Shift+H') for conflict comparisons."""
    if isinstance(keys, str):
        parts = [p.strip() for p in keys.split("+") if p.strip()]
    else:
        parts = [str(p).strip() for p in keys if str(p).strip()]
    if not parts:
        return "Unbound"
    if len(parts) == 1 and parts[0].lower() in ("unbound", "none", "0"):
        return "Unbound"
    mods: list[str] = []
    main = parts[-1]
    for p in parts[:-1]:
        canon = CANONICAL_MODIFIER_MAP.get(p.lower())
        if canon and canon not in mods:
            mods.append(canon)
    ordered_mods = [m for m in MODIFIER_PREFIXES if m in mods]
    return "+".join(ordered_mods + [main])


def _is_multi_key_alias(k: str) -> str:
    """Keep left/right physical keys (LCtrl vs RCtrl, LShift vs RShift, LAlt vs RAlt) distinct."""
    return k


def bind_signatures(b: dict[str, Any]) -> list[str]:
    """Return comparison key tokens for a non-xbox bind."""
    raw_keys = b.get("keys")
    if not isinstance(raw_keys, list) or not raw_keys:
        return []
    keys = [str(k) for k in cast(list[Any], raw_keys)]
    # Multi-key binds on mods (e.g. Shift+H or Mod+W/S) produce a chord signature.
    if len(keys) > 1 and not str(b.get("mod", "")).startswith("Fallout 4 Base"):
        if keys == ["Z", "W / S"] or (len(keys) == 2 and "/" in keys[1]):
            return [_is_multi_key_alias(keys[0])]
        sig = normalize_combo(keys)
        return [] if sig == "Unbound" else [sig]
    out: list[str] = []
    for k in keys:
        if k in ("Unbound", "W", "A", "S", "D", "1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "-", "="):
            continue
        out.append(_is_multi_key_alias(k))
    return out


def _is_wheel_favorites_pair(items: list[dict[str, Any]]) -> bool:
    """True when all items on key F are just Vanilla Favorites + Wheel Menu Favorites intercept."""
    mods = {str(i.get("mod", "")) for i in items}
    if mods != {"Fallout 4 Base (ControlMap)", "Wheel Menu Remastered"}:
        return False
    for i in items:
        edit = cast(Optional[dict[str, Any]], i.get("edit"))
        if not ((edit and edit.get("event") == "Quickkeys") or "Favorites key" in str(i.get("action", ""))):
            return False
    return True


def compute_overlaps(binds: list[dict[str, Any]], enabled_set: set[str]) -> list[dict[str, Any]]:
    """Classify shared keys into intentional/contextual 'info' vs real gameplay 'warn' conflicts."""
    overlaps: list[dict[str, Any]] = []
    if "True Third Person - F4SE" in enabled_set or "ZK's Fluid Movement" in enabled_set:
        overlaps.append(
            {
                "id": "xbox:R3",
                "key": "R3 (Xbox)",
                "device": "xbox",
                "mods": [
                    "Fallout 4: Sneak / Crouch",
                    "True Third Person: Melee Target Lock",
                    "ZK's Fluid Movement: Sprint + R3 = Slide",
                ],
                "severity": "info",
                "note": "Normal setup — TTP lock only runs with melee drawn; ZK slide only runs while sprinting.",
            }
        )
    if "F4SE Menu Framework" in enabled_set or "Dear Modding UI" in enabled_set:
        overlaps.append(
            {
                "id": "xbox:View",
                "key": "View (Xbox)",
                "device": "xbox",
                "mods": [
                    "Fallout 4: Toggle POV / Hold: Workshop",
                    "F4SE Menu Framework: Double-press View",
                    "Dear Modding UI",
                ],
                "severity": "info",
                "note": "Distinct gestures (tap, hold, double-press) — safe together.",
            }
        )

    by_kb_key: dict[str, list[dict[str, Any]]] = {}
    for b in binds:
        if b.get("device") == "xbox":
            continue
        for sig in bind_signatures(b):
            by_kb_key.setdefault(sig, []).append(b)

    for k, items in sorted(by_kb_key.items()):
        mods = {i["mod"] for i in items}
        if len(mods) < 2:
            continue
        if k == "F" and _is_wheel_favorites_pair(items):
            overlaps.append(
                {
                    "id": f"kb:{k}",
                    "key": k,
                    "device": "kb",
                    "mods": [f"{i['mod']}: {i['action']}" for i in items],
                    "severity": "info",
                    "note": "Intentional — Wheel Menu Remastered replaces vanilla Favorites on 'F' (ActivationMode=0).",
                }
            )
            continue

        non_ws = [i for i in items if i["category"] != "Settlement & Workshop"]
        ws = [i for i in items if i["category"] == "Settlement & Workshop"]
        if len({i["mod"] for i in non_ws}) >= 2:
            real_gameplay = [i for i in non_ws if "LooksMenu only" not in i.get("note", "")]
            lm_only = [i for i in non_ws if "LooksMenu only" in i.get("note", "")]
            if len({i["mod"] for i in real_gameplay}) >= 2:
                overlaps.append(
                    {
                        "id": f"kb:{k}",
                        "key": k,
                        "device": "kb",
                        "mods": [f"{i['mod']}: {i['action']}" for i in items],
                        "severity": "warn",
                        "note": f"Multiple active mods listen to '{k}' during gameplay.",
                    }
                )
            elif real_gameplay and lm_only:
                overlaps.append(
                    {
                        "id": f"kb:{k}",
                        "key": k,
                        "device": "kb",
                        "mods": [f"{i['mod']}: {i['action']}" for i in items],
                        "severity": "info",
                        "note": (
                            f"'{k}' is shared between {real_gameplay[0]['mod']} "
                            f"and {lm_only[0]['mod']} (LooksMenu screen only)."
                        ),
                    }
                )
        elif non_ws and ws:
            overlaps.append(
                {
                    "id": f"kb:{k}",
                    "key": k,
                    "device": "kb",
                    "mods": [f"{i['mod']}: {i['action']}" for i in items],
                    "severity": "info",
                    "note": f"'{k}' is shared between {non_ws[0]['mod']} and Place Everywhere (Workshop mode only).",
                }
            )
    return overlaps


def supports_modifiers(edit: Optional[dict[str, Any]]) -> bool:
    """Return True if the target config format accepts Shift+/Ctrl+/Alt+ chords."""
    if not edit:
        return False
    kind = edit.get("kind", "")
    if kind == "mcm_keybind":
        return True
    if kind == "ini_name" and "visiblefavorites" in str(edit.get("file", "")).lower():
        return True
    if kind == "toml_str" and edit.get("section", "").lower() == "hotkeys":
        return True
    return False


def bind_move_priority(b: dict[str, Any]) -> tuple[int, str]:
    """Return (stay_priority, reason). Lower score is moved first when resolving a conflict."""
    edit = b.get("edit")
    if not edit:
        return 110, "Not directly editable in config"

    mod = b.get("mod", "")
    cat = b.get("category", "")
    if mod == "Fallout 4 Base (ControlMap)":
        ev = edit.get("event", "")
        if ev in DEBUG_VANILLA_EVENTS:
            return 5, f"Debug vanilla bind ({ev})"
        if ev in SECONDARY_VANILLA_EVENTS:
            return 75, f"Secondary vanilla shortcut ({ev})"
        if ev in CORE_VANILLA_EVENTS:
            return 100, f"Core vanilla control ({ev})"
        return 80, f"Base ControlMap ({ev})"

    if mod in ("Tacticool", "True Third Person", "Smooth Headtracking"):
        return 62, "Combat / camera gameplay bind"
    if mod in ("F4SE Menu Framework", "Dear Modding UI", "Wheel Menu Remastered"):
        return 60, "Primary UI overlay hotkey"
    if mod == "AAF (Animation Framework)":
        return 35, "Scene hotkey (AAF)"
    if cat == "MCM Custom Hotkeys":
        return 30, "MCM custom hotkey"
    if cat == "Auto-Discovered Hotkeys":
        return 20, "Auto-discovered mod hotkey"
    if cat == "Settlement & Workshop":
        return 45, "Workshop-only hotkey"
    return 40, "Mod hotkey"


def collect_used_sets(binds: list[dict[str, Any]]) -> tuple[set[str], set[str]]:
    used_all: set[str] = set()
    used_non_ws: set[str] = set()
    for b in binds:
        if b.get("device") == "xbox":
            continue
        for sig in bind_signatures(b):
            low = sig.lower()
            used_all.add(low)
            if b.get("category") != "Settlement & Workshop":
                used_non_ws.add(low)
    return used_all, used_non_ws


def candidate_keys_for_bind(
    b: dict[str, Any],
    used_all: set[str],
    used_non_ws: set[str],
    reserved: set[str],
    limit: int = 12,
) -> list[str]:
    """Return ordered collision-free replacement keys compatible with b['edit']."""
    edit = b.get("edit")
    if not edit:
        return []

    choices = edit.get("choices")
    candidates: list[str] = []
    is_ws = b.get("category") == "Settlement & Workshop"

    def is_free(lbl: str, allow_ws_shared: bool) -> bool:
        low = lbl.lower()
        if low in reserved:
            return False
        if allow_ws_shared and not is_ws:
            return low not in used_non_ws
        return low not in used_all

    if choices:
        for c in choices:
            if c != "Unbound" and is_free(c, allow_ws_shared=False):
                candidates.append(c)
        for c in choices:
            if c != "Unbound" and c not in candidates and is_free(c, allow_ws_shared=True):
                candidates.append(c)
        return candidates[:limit]

    # Tier 1: Unshifted keys completely free everywhere
    for k in UNSHIFTED_CANDIDATE_POOL:
        if is_free(k, allow_ws_shared=False) and k not in candidates:
            candidates.append(k)

    # Tier 2: Modifier combos for targets that support modifiers cleanly
    if supports_modifiers(edit):
        for mod in MODIFIER_PREFIXES:
            for base in MODIFIER_BASE_KEYS:
                chord = f"{mod}+{base}"
                if is_free(chord, allow_ws_shared=False) and chord not in candidates:
                    candidates.append(chord)
                if len(candidates) >= limit * 2:
                    break

    # Tier 3: Unshifted keys free outside Workshop (for non-workshop binds)
    if not is_ws:
        for k in UNSHIFTED_CANDIDATE_POOL:
            if is_free(k, allow_ws_shared=True) and k not in candidates:
                candidates.append(k)

    return candidates[:limit]


def build_resolve_plan(binds: list[dict[str, Any]], overlaps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build deterministic conflict-resolution proposals for every 'warn' overlap."""
    used_all, used_non_ws = collect_used_sets(binds)
    reserved: set[str] = set()
    proposals: list[dict[str, Any]] = []

    by_key: dict[str, list[dict[str, Any]]] = {}
    for b in binds:
        if b.get("device") == "xbox":
            continue
        for sig in bind_signatures(b):
            by_key.setdefault(sig, []).append(b)

    for ov in overlaps:
        if ov.get("severity") != "warn" or ov.get("device") != "kb":
            continue
        key = ov["key"]
        candidates_in_conflict = [
            b
            for b in by_key.get(key, [])
            if b.get("category") != "Settlement & Workshop" and "LooksMenu only" not in b.get("note", "")
        ]
        # Deduplicate bind identities in case a multi-key bind appeared twice
        seen_ids: set[str] = set()
        unique_binds: list[dict[str, Any]] = []
        for b in candidates_in_conflict:
            edit_d = cast(Optional[dict[str, Any]], b.get("edit"))
            bid = str(edit_d.get("id") if edit_d else "") or f"{b.get('mod')}::{b.get('action')}"
            if bid not in seen_ids:
                seen_ids.add(bid)
                unique_binds.append(b)

        # Rank ascending by move priority so lowest priority is moved while highest stays
        ranked = sorted(unique_binds, key=lambda b: (bind_move_priority(b)[0], b.get("mod", ""), b.get("action", "")))
        movable = [b for b in ranked if b.get("edit") and bind_move_priority(b)[0] < 100]
        anchor = ranked[-1] if ranked else None

        # Only resolve excess colliding items (leave highest-priority anchor in place)
        to_move = movable[:-1] if (anchor in movable and len(movable) == len(ranked) and len(ranked) > 1) else movable
        if not to_move and ranked:
            # Edge case: multiple items have <100 score; keep highest-priority one
            to_move = [b for b in movable if b is not anchor]

        if not to_move:
            proposals.append(
                {
                    "overlapId": ov.get("id", f"kb:{key}"),
                    "conflictKey": key,
                    "resolvable": False,
                    "mod": unique_binds[0]["mod"] if unique_binds else "",
                    "action": unique_binds[0]["action"] if unique_binds else "",
                    "currentKey": key,
                    "proposedKey": "",
                    "options": [],
                    "reason": "All conflicting bindings are protected core controls or non-editable.",
                }
            )
            continue

        for target_bind in to_move:
            edit = target_bind["edit"]
            _score, why = bind_move_priority(target_bind)
            # Unused debug ControlMap binds (CameraPath / ConsoleToggles) are cleanly unbound.
            if target_bind.get("mod") == "Fallout 4 Base (ControlMap)" and edit.get("event") in DEBUG_VANILLA_EVENTS:
                alt_opts = ["Unbound"] + candidate_keys_for_bind(target_bind, used_all, used_non_ws, reserved, limit=6)
                proposals.append(
                    {
                        "overlapId": ov.get("id", f"kb:{key}"),
                        "conflictKey": key,
                        "resolvable": True,
                        "mod": target_bind["mod"],
                        "action": target_bind["action"],
                        "target": edit,
                        "currentKey": edit.get("value", key),
                        "proposedKey": "Unbound",
                        "options": alt_opts,
                        "reason": f"{why} — unbinding frees '{key}' for {anchor['mod'] if anchor else 'active mod'}.",
                    }
                )
                continue

            opts = candidate_keys_for_bind(target_bind, used_all, used_non_ws, reserved, limit=12)
            if target_bind.get("mod") != "Fallout 4 Base (ControlMap)":
                opts_with_unbind = opts + ["Unbound"]
            else:
                opts_with_unbind = opts

            if not opts:
                proposals.append(
                    {
                        "overlapId": ov.get("id", f"kb:{key}"),
                        "conflictKey": key,
                        "resolvable": False,
                        "mod": target_bind["mod"],
                        "action": target_bind["action"],
                        "target": edit,
                        "currentKey": edit.get("value", key),
                        "proposedKey": "",
                        "options": ["Unbound"] if target_bind.get("mod") != "Fallout 4 Base (ControlMap)" else [],
                        "reason": "No compatible free key left in pool; unbind manually or pick a combo.",
                    }
                )
                continue

            chosen = opts[0]
            reserved.add(chosen.lower())
            keep_label = f"{anchor['mod']} ({anchor['action']})" if anchor else "existing bind"
            proposals.append(
                {
                    "overlapId": ov.get("id", f"kb:{key}"),
                    "conflictKey": key,
                    "resolvable": True,
                    "mod": target_bind["mod"],
                    "action": target_bind["action"],
                    "target": edit,
                    "currentKey": edit.get("value", key),
                    "proposedKey": chosen,
                    "options": opts_with_unbind,
                    "reason": (
                        f"Keeps {keep_label} on '{key}'; moves lower-priority bind ({why.lower()}) to free '{chosen}'."
                    ),
                }
            )

    return proposals
