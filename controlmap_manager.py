"""Locate, parse, and safely edit Fallout 4 CustomControlMap.txt keyboard/mouse controls."""

from __future__ import annotations

import os
import re
from typing import Callable, Optional

from studio_config import StudioConfig

# Exact 1:1 mapping with RE::UserEvents::INPUT_CONTEXT_ID in CommonLibF4RD
# (blank-line-delimited sections 0..32 of Fallout 4 CustomControlMap.txt)
CONTEXT_ID_NAMES: tuple[str, ...] = (
    "MainGameplay",
    "BasicMenuNav",
    "ThumbNav",
    "VirtualController",
    "Cursor",
    "LThumbCursor",
    "Console",
    "DebugText",
    "Book",
    "DebugOverlay",
    "TFC",
    "DebugMap",
    "Lockpick",
    "VATS",
    "VATSPlayback",
    "MultiActivate",
    "Workshop",
    "Scope",
    "SitWait",
    "LooksMenu",
    "WorkshopAddendum",
    "PauseMenu",
    "LevelupMenu",
    "LevelupMenuPrevNext",
    "MainMenu",
    "QuickContainerMenu",
    "SpecialActivateRollover",
    "TwoButtonRollover",
    "QuickContainerMenuPerk",
    "VertiBird",
    "PlayBinkMenu",
    "RobotModAddendum",
    "CreationClub",
)

# Friendly descriptions for Main Gameplay (Section 0) events in Fallout 4 CustomControlMap.txt
EVENT_META: dict[str, tuple[str, str]] = {
    "Forward": ("Move Forward", "Movement"),
    "Back": ("Move Backward", "Movement"),
    "StrafeLeft": ("Strafe Left", "Movement"),
    "StrafeRight": ("Strafe Right", "Movement"),
    "PrimaryAttack": ("Primary Attack / Fire", "Combat & Weapons"),
    "SecondaryAttack": ("Aim Down Sights / Block", "Combat & Weapons"),
    "Melee": ("Bash (Tap) / Power Attack / Throw Grenade (Hold)", "Combat & Weapons"),
    "Activate": ("Activate / Take / Interact", "Interaction"),
    "ReadyWeapon": ("Reload (Tap) / Draw & Holster Weapon (Hold)", "Combat & Weapons"),
    "Pipboy": ("Open Pip-Boy (Hold: Pip-Boy Light)", "UI & Pip-Boy"),
    "TogglePOV": ("Toggle 1st/3rd Person (Hold: Workshop)", "Camera & Workshop"),
    "Jump": ("Jump", "Movement"),
    "Sprint": ("Sprint (Tap / Hold)", "Movement"),
    "VATS": ("V.A.T.S.", "Combat & Weapons"),
    "Sneak": ("Sneak / Crouch", "Movement"),
    "Run": ("Walk / Run (Hold)", "Movement"),
    "ToggleAlwaysRun": ("Toggle Always Run", "Movement"),
    "AutoMove": ("Auto-Move", "Movement"),
    "Quickkeys": ("Favorites Menu", "UI & Favorites"),
    "Quicksave": ("Quicksave", "System"),
    "Quickload": ("Quickload", "System"),
    "Pause": ("Pause / System Menu", "System"),
    "Screenshot": ("Screenshot", "System"),
    "Console": ("Developer Console", "System"),
    "ConsoleToggles": ("Console Toggles", "System"),
    "CameraPath": ("Toggle Free Camera Path", "System"),
    "QuickStats": ("Pip-Boy Quick: Status", "UI & Pip-Boy"),
    "QuickInventory": ("Pip-Boy Quick: Inventory", "UI & Pip-Boy"),
    "QuickData": ("Pip-Boy Quick: Data", "UI & Pip-Boy"),
    "QuickMap": ("Pip-Boy Quick: Map", "UI & Pip-Boy"),
    "QuickRadio": ("Pip-Boy Quick: Radio", "UI & Pip-Boy"),
    "Quickkey1": ("Favorite Slot 1", "UI & Favorites"),
    "Quickkey2": ("Favorite Slot 2", "UI & Favorites"),
    "Quickkey3": ("Favorite Slot 3", "UI & Favorites"),
    "Quickkey4": ("Favorite Slot 4", "UI & Favorites"),
    "Quickkey5": ("Favorite Slot 5", "UI & Favorites"),
    "Quickkey6": ("Favorite Slot 6", "UI & Favorites"),
    "Quickkey7": ("Favorite Slot 7", "UI & Favorites"),
    "Quickkey8": ("Favorite Slot 8", "UI & Favorites"),
    "Quickkey9": ("Favorite Slot 9", "UI & Favorites"),
    "Quickkey10": ("Favorite Slot 10", "UI & Favorites"),
    "Quickkey11": ("Favorite Slot 11", "UI & Favorites"),
    "Quickkey12": ("Favorite Slot 12", "UI & Favorites"),
}

FALLBACK_SECTION0 = """Forward\t\t\t0x57\t\t\t\t0xff\t0xff\t\t\t\t1\t1\t0\t0x1
Back\t\t\t\t0x53\t\t\t\t0xff\t0xff\t\t\t\t1\t1\t0\t0x1
StrafeLeft\t\t\t0x41\t\t\t\t0xff\t0xff\t\t\t\t1\t1\t0\t0x1
StrafeRight\t\t0x44\t\t\t\t0xff\t0xff\t\t\t\t1\t1\t0\t0x1
PrimaryAttack\t\t0xff\t\t\t\t0x0\t\t0x000a\t\t\t\t1\t1\t1\t0x40
SecondaryAttack\t0xff\t\t\t\t0x1\t\t0x0009\t\t\t\t1\t1\t1\t0x40
Melee\t\t\t\t0xa4\t\t\t\t0xff\t0x0200\t\t\t\t1\t1\t1\t0x40
Activate\t\t\t0x45\t\t\t\t0xff\t0x1000\t\t\t\t1\t1\t1\t0x04
ReadyWeapon\t\t0x52\t\t\t\t0xff\t0x4000\t\t\t\t1\t1\t1\t0x40
Pipboy\t\t\t\t0x09\t\t\t\t0xff\t0x2000\t\t\t\t1\t1\t1\t0x108
TogglePOV\t\t\t0x56\t\t\t\t0x2\t\t0x0020\t\t\t\t1\t1\t1\t0x20
Jump\t\t\t\t0x20\t\t\t\t0xff\t0x8000\t\t\t\t1\t1\t1\t0x401
Sprint\t\t\t\t0xa0\t\t\t\t0xff\t0x0040\t\t\t\t1\t1\t1\t0x1
VATS\t\t\t\t0x51\t\t\t\t0xff\t0x0100\t\t\t\t1\t1\t1\t0x40
Sneak\t\t\t\t0xa2\t\t\t\t0xff\t0x0080\t\t\t\t1\t1\t1\t0x81
Run\t\t\t\t\t0x43\t\t\t\t0xff\t0xff\t\t\t\t1\t1\t0\t0x1
ToggleAlwaysRun\t0x14\t\t\t\t0xff\t0xff\t\t\t\t1\t1\t0\t0x1
AutoMove\t\t\t0x58\t\t\t\t0xff\t0xff\t\t\t\t1\t1\t0\t0x1
Quickkeys\t\t\t0x46\t\t\t\t0xff\t0xff\t\t\t\t1\t0\t0\t0x8
Quickkey1\t\t\t0x31\t\t\t\t0xff\t0xff\t\t\t\t0\t0\t0\t0x8
Quickkey2\t\t\t0x32\t\t\t\t0xff\t0xff\t\t\t\t0\t0\t0\t0x8
Quickkey3\t\t\t0x33\t\t\t\t0xff\t0xff\t\t\t\t0\t0\t0\t0x8
Quickkey4\t\t\t0x34\t\t\t\t0xff\t0xff\t\t\t\t0\t0\t0\t0x8
Quickkey5\t\t\t0x35\t\t\t\t0xff\t0xff\t\t\t\t0\t0\t0\t0x8
Quickkey6\t\t\t0x36\t\t\t\t0xff\t0xff\t\t\t\t0\t0\t0\t0x8
Quickkey7\t\t\t0x37\t\t\t\t0xff\t0xff\t\t\t\t0\t0\t0\t0x8
Quickkey8\t\t\t0x38\t\t\t\t0xff\t0xff\t\t\t\t0\t0\t0\t0x8
Quickkey9\t\t\t0x39\t\t\t\t0xff\t0xff\t\t\t\t0\t0\t0\t0x8
Quickkey10\t\t\t0x30\t\t\t\t0xff\t0xff\t\t\t\t0\t0\t0\t0x8
Quickkey11\t\t\t0xbd\t\t\t\t0xff\t0xff\t\t\t\t0\t0\t0\t0x8
Quickkey12\t\t\t0xbb\t\t\t\t0xff\t0xff\t\t\t\t0\t0\t0\t0x8
Quicksave\t\t\t0x74\t\t\t\t0xff\t0xff\t\t\t\t1\t0\t0
Quickload\t\t\t0x78\t\t\t\t0xff\t0xff\t\t\t\t1\t0\t0
Pause\t\t\t\t0x1b\t\t\t\t0xff\t0x0010\t\t\t\t1\t1\t1\t0x8
Screenshot\t\t\t0x2c\t\t\t\t0xff\t0xff\t\t\t\t0\t0\t0\t0x10
Console\t\t\t\t0xc0\t\t\t\t0xff\t0xff\t\t\t\t0\t0\t0\t0x10
ConsoleToggles\t\t0x2d\t\t\t\t0xff\t0xff\t\t\t\t0\t0\t0\t0x10
CameraPath\t\t\t0x7b\t\t\t\t0xff\t0xff\t\t\t\t0\t0\t0
QuickStats\t\t\t0x4b\t\t\t\t0xff\t0xff\t\t\t\t1\t1\t0\t0x108
QuickInventory\t\t0x49\t\t\t\t0xff\t0xff\t\t\t\t1\t1\t0\t0x108
QuickData\t\t\t0x4a\t\t\t\t0xff\t0xff\t\t\t\t1\t1\t0\t0x108
QuickMap\t\t\t0x4d\t\t\t\t0xff\t0xff\t\t\t\t1\t1\t0\t0x108
QuickRadio\t\t\t0x4f\t\t\t\t0xff\t0xff\t\t\t\t1\t1\t0\t0x108
"""


def find_active_controlmap(cfg: StudioConfig, enabled_low_to_high: list[str]) -> tuple[Optional[str], str]:
    """Find the highest-priority CustomControlMap.txt in MO2 VFS or Fallout 4 root."""
    rel_candidates = [
        os.path.join("F4SE", "CustomControlMap.txt"),
        os.path.join("Interface", "Controls", "PC", "ControlMap.txt"),
    ]
    roots: list[tuple[str, str]] = []
    if cfg.mo2_dir:
        ow = os.path.join(cfg.mo2_dir, "overwrite")
        if os.path.isdir(ow):
            roots.append(("Overwrite", ow))
        if cfg.settings_dir and os.path.isdir(cfg.settings_dir):
            roots.append((cfg.settings_mod, cfg.settings_dir))
        for mod_name in reversed(enabled_low_to_high):
            if mod_name == cfg.settings_mod:
                continue
            roots.append((mod_name, os.path.join(cfg.mods_dir, mod_name)))

    for label, base in roots:
        for rel in rel_candidates:
            candidate = os.path.join(base, rel)
            if os.path.isfile(candidate):
                return candidate, f"{label} ({rel.replace(os.sep, '/')})"

    if cfg.game_dir:
        for rel in (os.path.join("Data", "F4SE", "CustomControlMap.txt"), "CustomControlMap.txt"):
            candidate = os.path.join(cfg.game_dir, rel)
            if os.path.isfile(candidate):
                return candidate, f"Game Root ({rel.replace(os.sep, '/')})"

    return None, "Built-in Vanilla Defaults"


def _parse_hex_token(tok: str) -> Optional[int]:
    t = tok.strip().split(",")[0].strip()
    if not t or t.startswith("!") or t.lower() in ("0xff", "0xffff", "ff"):
        return None
    try:
        return int(t, 16) if t.lower().startswith("0x") else int(t)
    except ValueError:
        return None


def _parse_hex_token_all(tok: str) -> list[int]:
    """Parse comma-separated hex/int tokens (e.g. '0x41,0x25'), ignoring unbound markers."""
    out: list[int] = []
    for part in tok.strip().split(","):
        t = part.strip()
        if not t or t.startswith("!") or t.lower() in ("0xff", "0xffff", "ff", "ffff"):
            continue
        try:
            out.append(int(t, 16) if t.lower().startswith("0x") else int(t))
        except ValueError:
            continue
    return out


def _format_code_list(codes: list[int], lookup: dict[int, str], fallback_prefix: str) -> str:
    if not codes:
        return "Unbound"
    return " / ".join(lookup.get(c, f"{fallback_prefix} 0x{c:X}") for c in codes)


def read_controlmap_all_contexts(
    cfg: StudioConfig,
    enabled_low_to_high: list[str],
    vk_names: dict[int, str],
    mouse_names: dict[int, str],
    xinput_names: Optional[dict[int, str]] = None,
) -> tuple[dict[str, list[dict[str, str]]], str]:
    """Parse all blank-line-separated sections (0..32) of CustomControlMap.txt by INPUT_CONTEXT_ID name."""
    src_path, src_label = find_active_controlmap(cfg, enabled_low_to_high)
    if src_path:
        with open(src_path, "r", encoding="utf-8-sig", errors="ignore") as f:
            lines = f.read().splitlines()
    else:
        lines = FALLBACK_SECTION0.splitlines()

    contexts: dict[str, list[dict[str, str]]] = {}
    sec_idx = 0
    in_sec = False
    xmap = {
        0x9: "LT",
        0xA: "RT",
        0xB: "Left Stick",
        0xC: "Right Stick",
        **(xinput_names or {}),
    }
    mmap = {
        0xA: "Mouse Move",
        0xA00: "Mouse Move",
        **mouse_names,
    }

    for raw in lines:
        stripped = raw.strip()
        if not stripped:
            if in_sec:
                sec_idx += 1
                in_sec = False
            continue
        if stripped.startswith(("//", ";", "#")):
            continue
        cols = re.split(r"\t+", stripped)
        if len(cols) < 4:
            continue
        in_sec = True
        ctx_name = CONTEXT_ID_NAMES[sec_idx] if sec_idx < len(CONTEXT_ID_NAMES) else f"Context_{sec_idx}"
        event = cols[0].strip()
        kb_codes = _parse_hex_token_all(cols[1])
        mouse_codes = _parse_hex_token_all(cols[2])
        pad_codes = _parse_hex_token_all(cols[3])

        kb_lbl = _format_code_list(kb_codes, vk_names, "VK")
        mouse_lbl = _format_code_list(mouse_codes, mmap, "Mouse")
        pad_lbl = _format_code_list(pad_codes, xmap, "Pad")

        meta = EVENT_META.get(event) if sec_idx == 0 else None
        contexts.setdefault(ctx_name, []).append(
            {
                "event": event,
                "context": ctx_name,
                "context_id": str(sec_idx),
                "desc": meta[0] if meta else event,
                "subcat": meta[1] if meta else ctx_name,
                "kb_label": kb_lbl,
                "mouse_label": mouse_lbl,
                "pad_label": pad_lbl,
                "source": src_label,
            }
        )

    return contexts, src_label


def read_controlmap_gameplay_binds(
    cfg: StudioConfig,
    enabled_low_to_high: list[str],
    vk_names: dict[int, str],
    mouse_names: dict[int, str],
) -> tuple[list[dict[str, str]], str]:
    """Parse Section 0 (Main Gameplay) keyboard & mouse controls from active ControlMap."""
    src_path, src_label = find_active_controlmap(cfg, enabled_low_to_high)
    if src_path:
        with open(src_path, "r", encoding="utf-8-sig", errors="ignore") as f:
            lines = f.read().splitlines()
    else:
        lines = FALLBACK_SECTION0.splitlines()

    entries: list[dict[str, str]] = []
    for raw in lines:
        stripped = raw.strip()
        if not stripped:
            # Blank line marks the end of Section 0 (Main Gameplay)
            if entries:
                break
            continue
        if stripped.startswith(("//", ";", "#")):
            continue
        cols = re.split(r"\t+", stripped)
        if len(cols) < 4:
            continue
        event = cols[0].strip()
        kb_tok = cols[1].strip()
        mouse_tok = cols[2].strip()

        if event not in EVENT_META:
            continue
        desc, subcat = EVENT_META[event]
        kb_code = _parse_hex_token(kb_tok)
        mouse_code = _parse_hex_token(mouse_tok)

        kb_lbl = vk_names.get(kb_code, f"VK {kb_code}") if kb_code is not None else "Unbound"
        mouse_lbl = mouse_names.get(mouse_code, f"Mouse 0x{mouse_code:X}") if mouse_code is not None else "Unbound"

        entries.append(
            {
                "event": event,
                "desc": desc,
                "subcat": subcat,
                "kb_label": kb_lbl,
                "mouse_label": mouse_lbl,
                "source": src_label,
            }
        )

    return entries, src_label


def update_controlmap_event(
    cfg: StudioConfig,
    enabled_low_to_high: list[str],
    event_name: str,
    col_index: int,
    new_hex: str,
    stamp_dir: str,
    backup_fn: Callable[[str, str], None],
) -> str:
    """Update a Section 0 event column inside <settings_dir>/F4SE/CustomControlMap.txt."""
    target_path = os.path.join(cfg.settings_dir, "F4SE", "CustomControlMap.txt")
    os.makedirs(os.path.dirname(target_path), exist_ok=True)

    if os.path.isfile(target_path):
        backup_fn(target_path, stamp_dir)
        with open(target_path, "r", encoding="utf-8-sig", errors="ignore") as f:
            raw_text = f.read()
    else:
        src_path, _ = find_active_controlmap(cfg, enabled_low_to_high)
        if src_path and os.path.isfile(src_path):
            with open(src_path, "r", encoding="utf-8-sig", errors="ignore") as f:
                raw_text = f.read()
        else:
            raw_text = FALLBACK_SECTION0

    lines = raw_text.splitlines()
    out: list[str] = []
    in_sec0 = True
    seen_entry = False
    replaced = False

    # Replace exact column token while preserving original tab indentation between fields
    tok_re = re.compile(r"(\S+|\t+)")

    for ln in lines:
        stripped = ln.strip()
        if in_sec0 and not stripped and seen_entry:
            in_sec0 = False
        if in_sec0 and stripped and not stripped.startswith(("//", ";", "#")):
            seen_entry = True
            parts = tok_re.findall(ln)
            non_ws_indices = [i for i, p in enumerate(parts) if not p.startswith("\t")]
            if non_ws_indices and parts[non_ws_indices[0]] == event_name and len(non_ws_indices) > col_index:
                parts[non_ws_indices[col_index]] = new_hex
                ln = "".join(parts)
                replaced = True
        out.append(ln)

    if not replaced:
        raise ValueError(f"Control '{event_name}' not found in Main Gameplay section of CustomControlMap.txt")

    with open(target_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")

    return target_path
