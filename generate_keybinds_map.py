"""Generate & power the dual-monitor Fallout 4 Xbox Controller & Keyboard hotkey map and live studio."""

from __future__ import annotations

import datetime
import json
import os
import re
from typing import Any, Optional, cast

import conflict_resolver as cr
import controller_detect as cd
import controlmap_manager as cmm
import presets_manager as pm
import studio_config as sc

VK_NAMES: dict[int, str] = {
    0: "Unbound",
    8: "Backspace",
    9: "Tab",
    13: "Enter",
    16: "Shift",
    17: "Ctrl",
    18: "Alt",
    19: "Pause",
    20: "CapsLock",
    27: "Esc",
    32: "Space",
    33: "PgUp",
    34: "PgDn",
    35: "End",
    36: "Home",
    37: "Left",
    38: "Up",
    39: "Right",
    40: "Down",
    44: "PrtSc",
    45: "Insert",
    46: "Delete",
    96: "Num 0",
    97: "Num 1",
    98: "Num 2",
    99: "Num 3",
    100: "Num 4",
    101: "Num 5",
    102: "Num 6",
    103: "Num 7",
    104: "Num 8",
    105: "Num 9",
    106: "Num *",
    107: "Num +",
    109: "Num -",
    110: "Num .",
    111: "Num /",
    112: "F1",
    113: "F2",
    114: "F3",
    115: "F4",
    116: "F5",
    117: "F6",
    118: "F7",
    119: "F8",
    120: "F9",
    121: "F10",
    122: "F11",
    123: "F12",
    144: "NumLk",
    145: "ScrLk",
    160: "LShift",
    161: "RShift",
    162: "LCtrl",
    163: "RCtrl",
    164: "LAlt",
    165: "RAlt",
    186: ";",
    187: "=",
    188: ",",
    189: "-",
    190: ".",
    191: "/",
    192: "`",
    219: "[",
    220: "\\",
    221: "]",
    222: "'",
    255: "Unbound",
    257: "Left Click",
    258: "Right Click",
    259: "Mouse 4",
    260: "Mouse 5",
    261: "Wheel Up",
    262: "Wheel Down",
}
for _c in range(65, 91):
    VK_NAMES[_c] = chr(_c)
for _c in range(48, 58):
    VK_NAMES[_c] = chr(_c)

LABEL_TO_VK: dict[str, int] = {v.lower(): k for k, v in VK_NAMES.items() if k != 255}
LABEL_TO_VK.update(
    {
        "lalt": 164,
        "ralt": 165,
        "alt": 164,
        "lctrl": 162,
        "rctrl": 163,
        "ctrl": 162,
        "lshift": 160,
        "rshift": 161,
        "shift": 160,
        "unbound": 0,
        "none": 0,
    }
)

TTP_KB_KEYS = {
    0: "Middle Mouse",
    1: "Mouse 4",
    2: "Mouse 5",
    3: "B",
    4: "H",
    5: "K",
    6: "L",
    7: "N",
    8: "O",
    9: "P",
    10: "U",
    11: "X",
    12: "Y",
    13: "Z",
    14: "Unbound",
    15: "Q",
    16: "E",
    17: "R",
    18: "F",
}
TTP_KB_REV = {v.lower(): k for k, v in TTP_KB_KEYS.items()}

TTP_PAD_KEYS = {
    0: "R3",
    1: "L3",
    2: "RB",
    3: "LB",
    4: "A",
    5: "B",
    6: "X",
    7: "Y",
    8: "D-Pad Up",
    9: "D-Pad Down",
    10: "D-Pad Left",
    11: "D-Pad Right",
    12: "Unbound",
}
TTP_PAD_REV = {v.lower(): k for k, v in TTP_PAD_KEYS.items()}

FO4_MOUSE_NAMES = {
    0: "Left Click",
    1: "Right Click",
    2: "Middle Mouse",
    3: "Mouse 4",
    4: "Mouse 5",
    2048: "Wheel Up",
    2304: "Wheel Down",
    255: "Unbound",
}
FO4_MOUSE_REV = {v.lower(): k for k, v in FO4_MOUSE_NAMES.items()}

XINPUT_NAMES = {
    0: "Unbound",
    1: "D-Pad Up",
    2: "D-Pad Down",
    4: "D-Pad Left",
    8: "D-Pad Right",
    16: "Menu",
    32: "View",
    64: "L3",
    128: "R3",
    256: "LB",
    512: "RB",
    4096: "A",
    8192: "B",
    16384: "X",
    32768: "Y",
}
XINPUT_REV = {v.lower(): k for k, v in XINPUT_NAMES.items()}

# SmartHeal / WIO gamepad dropdown labels (0..16)
WIO_GP_LABELS = [
    "Unbound",
    "D-Pad Up",
    "D-Pad Down",
    "D-Pad Left",
    "D-Pad Right",
    "Menu",
    "View",
    "L3",
    "R3",
    "LB",
    "RB",
    "A",
    "B",
    "X",
    "Y",
    "LT",
    "RT",
]

SAFE_CANDIDATE_KEYS = list(cr.UNSHIFTED_CANDIDATE_POOL)

VALID_NAMED_KEYS = (
    {
        "unbound",
        "none",
        "esc",
        "escape",
        "tab",
        "enter",
        "return",
        "space",
        "backspace",
        "insert",
        "delete",
        "del",
        "home",
        "end",
        "pgup",
        "pageup",
        "pgdn",
        "pagedown",
        "pause",
        "capslock",
        "scrolllock",
        "scrlk",
        "prtsc",
        "printscreen",
        "up",
        "down",
        "left",
        "right",
        "back",
        "shift",
        "lshift",
        "rshift",
        "ctrl",
        "lctrl",
        "rctrl",
        "alt",
        "lalt",
        "ralt",
        "middle mouse",
        "mouse 4",
        "mouse 5",
        "left click",
        "right click",
    }
    | {f"f{i}" for i in range(1, 25)}
    | {chr(c).lower() for c in range(65, 91)}
)


def esc(s: object) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def vk_label(code_str: object) -> str:
    s = str(code_str).strip()
    if not s or s.lower() in ("none", "unbound"):
        return "Unbound"
    code = int(s, 16) if s.lower().startswith("0x") else int(float(s))
    return VK_NAMES.get(code, f"VK {code}")


def read_ini_flat(path: str, include_commented_keys: bool = False) -> dict[str, dict[str, str]]:
    data: dict[str, dict[str, str]] = {}
    commented: dict[str, dict[str, str]] = {}
    if not os.path.isfile(path):
        return data
    sec = ""
    with open(path, "r", encoding="utf-8-sig", errors="ignore") as f:
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            is_comment = line.startswith((";", "#", "//"))
            if is_comment:
                if not include_commented_keys:
                    continue
                inner = line.lstrip(";#/ ").strip()
                if inner.startswith("[") and inner.endswith("]"):
                    continue
                if "=" in inner:
                    k, v = inner.split("=", 1)
                    k_clean = k.strip().lower()
                    if re.match(r"^[a-z0-9_]+$", k_clean):
                        commented.setdefault(sec, {}).setdefault(k_clean, v.split(";", 1)[0].strip())
                continue
            if line.startswith("[") and line.endswith("]"):
                sec = line[1:-1].strip().lower()
                data.setdefault(sec, {})
                continue
            if "=" in line:
                k, v = line.split("=", 1)
                data.setdefault(sec, {})[k.strip().lower()] = v.split(";", 1)[0].strip()

    if include_commented_keys:
        for s_name, kv in commented.items():
            target = data.setdefault(s_name, {})
            for k, v in kv.items():
                target.setdefault(k, v)
    return data


def read_toml_simple(path: str) -> dict[tuple[str, str], str]:
    out: dict[tuple[str, str], str] = {}
    if not os.path.isfile(path):
        return out
    sec = ""
    with open(path, "r", encoding="utf-8-sig", errors="ignore") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("[") and line.endswith("]"):
                sec = line[1:-1].strip().lower()
                continue
            if "=" in line:
                k, v = line.split("=", 1)
                k_clean = k.strip().strip('"').strip("'").lower()
                v_clean = v.split("#", 1)[0].strip().strip('"').strip("'")
                out[(sec, k_clean)] = v_clean
    return out


def load_enabled_mods(cfg: sc.StudioConfig) -> list[str]:
    """Return enabled mods from lowest priority (bottom of modlist.txt) to highest priority (top)."""
    if not cfg.modlist_path or not os.path.isfile(cfg.modlist_path):
        return []
    with open(cfg.modlist_path, "r", encoding="utf-8", errors="ignore") as f:
        lines = [ln.strip() for ln in f if ln.strip() and not ln.startswith("#")]
    return [ln[1:] for ln in reversed(lines) if ln.startswith("+") and not ln.endswith("_separator")]


def iter_vfs_layers_low_to_high(cfg: sc.StudioConfig, enabled_low_to_high: list[str]) -> list[tuple[str, str]]:
    """Return (layer_name, dir_path) in effective priority order (MO2 VFS or direct Data folder)."""
    if not cfg.mo2_dir:
        data_dir = os.path.join(cfg.game_dir, "Data") if cfg.game_dir else ""
        return [("Fallout 4 Data", data_dir)] if data_dir and os.path.isdir(data_dir) else []
    layers: list[tuple[str, str]] = []
    for mod in enabled_low_to_high:
        if cfg.settings_mod and mod == cfg.settings_mod:
            continue
        p = os.path.join(cfg.mods_dir, mod)
        if os.path.isdir(p):
            layers.append((mod, p))
    if cfg.settings_dir and os.path.isdir(cfg.settings_dir) and cfg.settings_mod.lower() != "overwrite":
        layers.append((cfg.settings_mod, cfg.settings_dir))
    ow = os.path.join(cfg.mo2_dir, "overwrite") if cfg.mo2_dir else ""
    if ow and os.path.isdir(ow):
        layers.append(("Overwrite", ow))
    return layers


def find_vfs_file(
    cfg: sc.StudioConfig, enabled_low_to_high: list[str], rel_path: str, preferred_mod: Optional[str] = None
) -> Optional[str]:
    """Resolve the highest-priority existing copy of rel_path across settings/VFS/preferred_mod."""
    if cfg.settings_dir:
        cand = os.path.join(cfg.settings_dir, rel_path)
        if os.path.isfile(cand):
            return cand
    layers = iter_vfs_layers_low_to_high(cfg, enabled_low_to_high)
    for _name, base in reversed(layers):
        cand = os.path.join(base, rel_path)
        if os.path.isfile(cand):
            return cand
    if preferred_mod and cfg.mods_dir:
        cand = os.path.join(cfg.mods_dir, preferred_mod, rel_path)
        if os.path.isfile(cand):
            return cand
    if cfg.game_dir:
        cand = os.path.join(cfg.game_dir, "Data", rel_path)
        if os.path.isfile(cand):
            return cand
    return None


def _read_text_auto_encoding(path: str) -> str:
    with open(path, "rb") as f:
        raw = f.read()
    if raw.startswith(b"\xff\xfe"):
        return raw.decode("utf-16-le", errors="ignore")
    if raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16-be", errors="ignore")
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw[3:].decode("utf-8", errors="ignore")
    # Heuristic for BOM-less UTF-16LE
    if b"\x00" in raw[:128]:
        return raw.decode("utf-16-le", errors="ignore")
    return raw.decode("utf-8", errors="ignore")


def load_translations(cfg: sc.StudioConfig, enabled_low_to_high: list[str]) -> dict[str, str]:
    """Load *_en.txt translation pairs across all enabled mods in priority order."""
    table: dict[str, str] = {}
    layers = iter_vfs_layers_low_to_high(cfg, enabled_low_to_high)
    for _mod_name, base in layers:
        tr_dir = os.path.join(base, "Interface", "Translations")
        if not os.path.isdir(tr_dir):
            continue
        for fname in sorted(os.listdir(tr_dir)):
            if not fname.lower().endswith("_en.txt"):
                continue
            fpath = os.path.join(tr_dir, fname)
            if not os.path.isfile(fpath):
                continue
            try:
                content = _read_text_auto_encoding(fpath)
                for line in content.splitlines():
                    ln = line.lstrip("\ufeff").strip()
                    if not ln or ln.startswith((";", "#")):
                        continue
                    parts = ln.split("\t", 1)
                    if len(parts) == 2:
                        k, v = parts[0].strip(), parts[1].strip()
                        if k.startswith("$") and v:
                            table[k] = v
            except Exception:
                continue
    return table


def resolve_tr(text: str, translations: dict[str, str]) -> str:
    if not text:
        return ""
    s = str(text).strip()
    if s in translations:
        return translations[s]
    return s


def add_bind(
    binds: list[dict[str, Any]],
    mod: str,
    cat: str,
    device: str,
    keys: list[str],
    action: str,
    note: str = "",
    edit: Optional[dict[str, Any]] = None,
) -> None:
    binds.append(
        {
            "mod": mod,
            "category": cat,
            "device": device,
            "keys": keys,
            "action": action,
            "note": note,
            "edit": edit,
        }
    )


def compute_free_keys(binds: list[dict[str, Any]]) -> dict[str, list[str]]:
    used_all: set[str] = set()
    used_non_ws: set[str] = set()
    for b in binds:
        if b["device"] == "xbox":
            continue
        for k in cast(list[str], b["keys"]):
            kl = k.lower()
            used_all.add(kl)
            if b["category"] != "Settlement & Workshop":
                used_non_ws.add(kl)
    return {
        "free_everywhere": [k for k in SAFE_CANDIDATE_KEYS if k.lower() not in used_all],
        "free_outside_workshop": [k for k in SAFE_CANDIDATE_KEYS if k.lower() not in used_non_ws],
    }


def compute_overlaps(binds: list[dict[str, Any]], enabled_set: set[str]) -> list[dict[str, Any]]:
    return cr.compute_overlaps(binds, enabled_set)


_KEY_NAME_POSITIVE = re.compile(
    r"(^hotkey|^key$|^key_|_key$|hotkey|keycode|togglekey|keyvk|button$|"
    r"^(?:i|u|k|s)?(?:key|toggle|open|close|lean|inspect|ammo|chamber|lock|lower)[a-z0-9_]*$)",
    re.IGNORECASE,
)
_KEY_NAME_NEGATIVE = re.compile(
    r"(enable|disable|delay|time|duration|scale|speed|mode|cooldown|threshold|percent|"
    r"weight|distance|alpha|opacity|blur|font|size|pos|offset|color|sound|notify|message|"
    r"chance|rate|factor|mult|step|idx|version|count|max|min|pad|gamepad|modifier|direction|hyst)",
    re.IGNORECASE,
)


def _looks_like_named_key(val: str) -> bool:
    parts = [p.strip().lower() for p in val.split("+") if p.strip()]
    if not parts:
        return False
    return parts[-1] in VALID_NAMED_KEYS and all(
        p in VALID_NAMED_KEYS or p in ("shift", "ctrl", "alt", "lshift", "rshift", "lctrl", "rctrl", "lalt", "ralt")
        for p in parts
    )


def _auto_scan_f4se_plugins(
    cfg: sc.StudioConfig,
    enabled_low_to_high: list[str],
    claimed_rel_paths: set[str],
    binds: list[dict[str, Any]],
    seen_mcm: Optional[set[tuple[str, str]]] = None,
) -> int:
    """Discover hotkey entries in any newly added or uncurated F4SE plugin .ini/.toml configs."""
    discovered_files: dict[str, tuple[str, str]] = {}  # norm_rel -> (owner_mod, full_path)
    for mod_name, base in iter_vfs_layers_low_to_high(cfg, enabled_low_to_high):
        pdir = os.path.join(base, "F4SE", "Plugins")
        if not os.path.isdir(pdir):
            continue
        for root, dirs, files in os.walk(pdir):
            # Keep scan focused on root Plugins/ and 1 level deep
            rel_sub = os.path.relpath(root, pdir)
            if rel_sub != "." and os.sep in rel_sub:
                dirs[:] = []
                continue
            for fn in files:
                low = fn.lower()
                if not low.endswith((".ini", ".toml")):
                    continue
                if any(skip in low for skip in ("facegen", "blacklist", "custom_example", "imgui", "presets", "ocbp")):
                    continue
                full = os.path.join(root, fn)
                rel = os.path.relpath(full, base).replace("\\", "/")
                rel_low = rel.lower()
                if rel_low in claimed_rel_paths:
                    continue
                # Preserve non-override owner mod label when Settings/Overwrite overrides the file
                prev_mod = discovered_files[rel_low][0] if rel_low in discovered_files else None
                owner = mod_name
                if prev_mod and mod_name in (cfg.settings_mod, "Overwrite"):
                    owner = prev_mod
                discovered_files[rel_low] = (owner, full)

    count = 0
    for rel_low, (owner_mod, fpath) in sorted(discovered_files.items()):
        # Recompute canonical forward-slash relative path starting at F4SE/...
        idx = fpath.lower().find("f4se" + os.sep)
        rel_canon = fpath[idx:].replace("\\", "/") if idx >= 0 else os.path.basename(fpath)

        if fpath.lower().endswith(".toml"):
            parsed = read_toml_simple(fpath)
            for (sec, k_low), v in parsed.items():
                if _KEY_NAME_NEGATIVE.search(k_low) or not _KEY_NAME_POSITIVE.search(k_low):
                    continue
                if _looks_like_named_key(v):
                    disp = "Unbound" if v.lower() in ("none", "unbound") else v
                    parts = [p.strip() for p in disp.split("+")] if disp != "Unbound" else ["Unbound"]
                    add_bind(
                        binds,
                        owner_mod,
                        "Auto-Discovered Hotkeys",
                        "kb",
                        parts,
                        f"{os.path.basename(fpath)} [{sec or 'root'}] {k_low}",
                        f"[Auto-Scanned] {rel_canon}",
                        edit={
                            "kind": "toml_str",
                            "id": f"auto.{rel_low}.{sec}.{k_low}",
                            "file": rel_canon,
                            "section": sec,
                            "key": k_low,
                            "value": disp,
                        },
                    )
                    count += 1
        else:
            # Parse INI preserving original section/key casing for safe round-trip writes
            sec_orig = ""
            sec_map: dict[str, list[tuple[str, str]]] = {}
            try:
                with open(fpath, "r", encoding="utf-8-sig", errors="ignore") as f:
                    for raw in f:
                        line = raw.strip()
                        if not line or line.startswith((";", "#", "//")):
                            continue
                        if line.startswith("[") and line.endswith("]"):
                            sec_orig = line[1:-1].strip()
                            sec_map.setdefault(sec_orig, [])
                            continue
                        if "=" in line:
                            k_part, v_part = line.split("=", 1)
                            sec_map.setdefault(sec_orig, []).append((k_part.strip(), v_part.split(";", 1)[0].strip()))
            except Exception:
                continue

            for sec_name, kv_list in sec_map.items():
                for k_orig, v_raw in kv_list:
                    k_low = k_orig.lower()
                    # PluginHotkeys.ini mirrors MCM Keybinds.json as MCM.<ModName>.<HotkeyId>.
                    # Skip duplicates AND skip stale entries for disabled/removed MCM mods.
                    if rel_low.endswith("f4semenuframework/pluginhotkeys.ini") and k_low.startswith("mcm."):
                        if seen_mcm:
                            rest = k_orig[4:]
                            if "." in rest:
                                mcm_mod, mcm_id = rest.split(".", 1)
                                active_mcm_names = {m.lower() for m, _ in seen_mcm}
                                if (mcm_mod, mcm_id) in seen_mcm or mcm_mod.lower() not in active_mcm_names:
                                    continue
                    if k_low.startswith(("b", "f")):
                        continue
                    if _KEY_NAME_NEGATIVE.search(k_low):
                        continue
                    if not (_KEY_NAME_POSITIVE.search(k_low) or sec_name.lower() in ("keys", "hotkeys", "keybinds")):
                        continue

                    v_clean = v_raw.strip().strip('"').strip("'")
                    edit_spec = None
                    lbl = None

                    if re.match(r"^0x[0-9a-f]+$", v_clean, re.IGNORECASE):
                        code = int(v_clean, 16)
                        if code == 0 or (8 <= code <= 281):
                            lbl = vk_label(v_clean)
                            edit_spec = {
                                "kind": "ini_vk_hex",
                                "id": f"auto.{rel_low}.{sec_name}.{k_orig}",
                                "file": rel_canon,
                                "section": sec_name,
                                "key": k_orig,
                                "value": lbl,
                            }
                    elif re.match(r"^\d+$", v_clean):
                        code = int(v_clean)
                        explicit_vk = any(t in k_low for t in ("vk", "keycode", "hotkey")) or k_low.startswith(
                            ("ikey", "key")
                        )
                        if (code == 0 and explicit_vk) or (
                            8 <= code <= 281 and (explicit_vk or sec_name.lower() in ("keys", "hotkeys"))
                        ):
                            lbl = vk_label(v_clean)
                            edit_spec = {
                                "kind": "ini_vk",
                                "id": f"auto.{rel_low}.{sec_name}.{k_orig}",
                                "file": rel_canon,
                                "section": sec_name,
                                "key": k_orig,
                                "value": lbl,
                            }
                    elif _looks_like_named_key(v_clean):
                        lbl = "Unbound" if v_clean.lower() in ("none", "unbound") else v_clean
                        edit_spec = {
                            "kind": "ini_name",
                            "id": f"auto.{rel_low}.{sec_name}.{k_orig}",
                            "file": rel_canon,
                            "section": sec_name,
                            "key": k_orig,
                            "value": lbl,
                        }

                    if edit_spec and lbl is not None:
                        parts = [p.strip() for p in lbl.split("+")] if lbl != "Unbound" else ["Unbound"]
                        dev = "mouse" if any("Mouse" in p or "Click" in p or "Wheel" in p for p in parts) else "kb"
                        resolved_mod = owner_mod
                        if owner_mod == "Settings":
                            if rel_low.endswith("f4semenuframework/pluginhotkeys.ini"):
                                segs = k_orig.split(".")
                                if segs[0].lower() == "mcm" and len(segs) >= 3:
                                    resolved_mod = re.sub(r"([a-z])([A-Z])", r"\1 \2", segs[1])
                                elif len(segs) >= 2:
                                    resolved_mod = re.sub(r"([a-z])([A-Z])", r"\1 \2", segs[0])
                            else:
                                stem = os.path.splitext(os.path.basename(fpath))[0]
                                if stem.lower() == "procweapons":
                                    if "Modern Weapon Behavior" not in enabled_low_to_high:
                                        continue
                                    resolved_mod = "Modern Weapon Behavior"
                                else:
                                    resolved_mod = re.sub(r"([a-z])([A-Z])", r"\1 \2", stem)
                        add_bind(
                            binds,
                            resolved_mod,
                            "Auto-Discovered Hotkeys",
                            dev,
                            parts,
                            f"{os.path.basename(fpath)} [{sec_name or 'General'}] {k_orig}",
                            f"[Auto-Scanned] {rel_canon}",
                            edit=edit_spec,
                        )
                        count += 1
    return count


def collect_bindings(cfg: sc.StudioConfig) -> dict[str, Any]:
    enabled = load_enabled_mods(cfg)
    enabled_set = set(enabled)
    translations = load_translations(cfg, enabled)
    binds: list[dict[str, Any]] = []
    claimed_f4se: set[str] = set()

    # 1. Default Fallout 4 Controls (from active CustomControlMap.txt) + Xbox Base
    xbox_base = [
        (["LT"], "Aim Down Sights / Block", "Base / Combat"),
        (["RT"], "Fire / Attack", "Base / Combat"),
        (["LB"], "Real-time VATS", "Fallout 76 VATS" if "Fallout 76 VATS" in enabled_set else "VATS"),
        (["RB"], "Bash (Tap) / Power Attack / Throw Grenade (Hold)", "Base / Combat"),
        (["A"], "Activate / Take / Talk", "Base Control"),
        (["B"], "Open Pip-Boy (Hold: Pip-Boy Light)", "Base Control"),
        (["X"], "Reload (Tap) / Draw & Holster Weapon (Hold)", "Base Control"),
        (["Y"], "Jump", "Base Control"),
        (["L3"], "Sprint (Hold: Breath in Scopes)", "Base / Movement"),
        (["R3"], "Sneak / Crouch (Sprint+R3 = Slide)", "Also True Third Person Melee Lock"),
        (["View"], "Toggle 1st/3rd Person (Hold: Workshop)", "Double-press = F4SE Menu Framework"),
        (["Menu"], "Pause / System Menu", "Base Control"),
    ]
    for keys, act, note in xbox_base:
        add_bind(binds, "Fallout 4 Base (Xbox)", "Base & Xbox", "xbox", keys, act, note)

    cm_entries, cm_source = cmm.read_controlmap_gameplay_binds(cfg, enabled, VK_NAMES, FO4_MOUSE_NAMES)
    cm_contexts, _ = cmm.read_controlmap_all_contexts(cfg, enabled, VK_NAMES, FO4_MOUSE_NAMES, XINPUT_NAMES)
    for cm in cm_entries:
        ev = cm["event"]
        kb_lbl = cm["kb_label"]
        ms_lbl = cm["mouse_label"]
        if ev in ("PrimaryAttack", "SecondaryAttack") and kb_lbl == "Unbound" and ms_lbl != "Unbound":
            add_bind(
                binds,
                "Fallout 4 Base (ControlMap)",
                "Base & Movement",
                "mouse",
                [ms_lbl],
                cm["desc"],
                f"{cm['subcat']} · {cm_source}",
                edit={
                    "kind": "controlmap_mouse",
                    "id": f"cm.mouse.{ev}",
                    "event": ev,
                    "col": 2,
                    "value": ms_lbl,
                    "choices": list(FO4_MOUSE_NAMES.values()),
                },
            )
        else:
            note = f"{cm['subcat']} · Active map: {cm_source}"
            if ms_lbl != "Unbound":
                note += f" · Mouse: {ms_lbl}"
            add_bind(
                binds,
                "Fallout 4 Base (ControlMap)",
                "Base & Movement",
                "kb",
                [kb_lbl],
                cm["desc"],
                note,
                edit={
                    "kind": "controlmap_kb",
                    "id": f"cm.kb.{ev}",
                    "event": ev,
                    "col": 1,
                    "value": kb_lbl,
                },
            )

    # 2. Tacticool
    tac_ini = find_vfs_file(
        cfg, enabled, os.path.join("F4SE", "Plugins", "ProcWeapons.ini"), "Tacticool - Procedural Weapon Handling"
    )
    tac = read_ini_flat(tac_ini) if (tac_ini and "Tacticool - Procedural Weapon Handling" in enabled_set) else {}
    tacticool_toggles: dict[str, str] = {}
    if tac:
        claimed_f4se.add("f4se/plugins/procweapons.ini")
        keys_sec = tac.get("keys", {})
        t_items = [
            ("iinspect", "iInspect", "Inspect gun (turns both sides)", "Press again to stop"),
            ("iammocheck", "iAmmoCheck", "Magazine check (pull & gauge ammo)", "Checks magazine fullness"),
            (
                "ichambercheck",
                "iChamberCheck",
                "Chamber check / Rack bolt / Clear jam",
                "Works in 3rd/PA for jams",
            ),
            ("ilower", "iLower", "Lower or raise weapon", "Auto-lowers after 3s at rest"),
            ("ileanleft", "iLeanLeft", "Lean Left (tap toggle / hold)", "Walk & shoot while leaning"),
            ("ileanright", "iLeanRight", "Lean Right (tap toggle / hold)", "Walk & shoot while leaning"),
            (
                "ilean",
                "iLean",
                "Blind Fire modifier (+ W over / + S side)",
                "Hold modifier + W or S in 1st person",
            ),
        ]
        for kl, orig_k, desc, note in t_items:
            lbl = vk_label(keys_sec.get(kl, "0"))
            dev = "mouse" if "Mouse" in lbl else "kb"
            keys_list = [lbl, "W / S"] if (kl == "ilean" and lbl != "Unbound") else [lbl]
            add_bind(
                binds,
                "Tacticool",
                "Combat & Guns",
                dev,
                keys_list,
                desc,
                note,
                edit={
                    "kind": "ini_vk",
                    "id": f"tacticool.{orig_k}",
                    "file": "F4SE/Plugins/ProcWeapons.ini",
                    "section": "Keys",
                    "key": orig_k,
                    "value": lbl,
                },
            )
        if tac.get("flourish", {}).get("benabled", "1") == "1":
            add_bind(
                binds,
                "Tacticool",
                "Combat & Guns",
                "kb",
                ["R"],
                "Double-tap R: Weapon Flourish (full mag)",
                "Uses game Ready/Reload key",
            )

        tac_mcm_path = find_vfs_file(cfg, enabled, os.path.join("MCM", "Settings", "Tacticool.ini"))
        tac_mcm = read_ini_flat(tac_mcm_path) if tac_mcm_path else {}
        src_r = tac_mcm.get("reload", tac.get("reload", {}))
        src_c = tac_mcm.get("chamber", tac.get("chamber", {}))
        src_h = tac_mcm.get("hud", tac.get("hud", {}))
        src_rec = tac_mcm.get("recoil", tac.get("recoil", {}))
        tacticool_toggles = {
            "iManual": src_r.get("imanual", "1"),
            "bManualChamber": src_c.get("bmanual", "1"),
            "bHideAmmoCounter": src_h.get("bhideammocounter", "1"),
            "fAimingRecoil": src_rec.get("faiming", "0.30"),
        }

    # 3. F4SE Menu Framework
    f4mf_ini = find_vfs_file(
        cfg, enabled, os.path.join("F4SE", "Plugins", "F4SEMenuFramework.ini"), "F4SE Menu Framework"
    )
    if f4mf_ini and "F4SE Menu Framework" in enabled_set:
        claimed_f4se.add("f4se/plugins/f4semenuframework.ini")
        f4mf = read_ini_flat(f4mf_ini)
        g = f4mf.get("general", {})
        tk = g.get("togglekey", "F1")
        tm = g.get("togglemode", "SINGLEPRESS")
        gk = g.get("togglekeygamepad", "BACK")
        gm = g.get("togglemodegamepad", "DOUBLEPRESS")
        add_bind(
            binds,
            "F4SE Menu Framework",
            "UI & Menus",
            "kb",
            [tk],
            f"Open F4SE Menu ({tm.lower()})",
            "Mod config menu",
            edit={
                "kind": "ini_name",
                "id": "f4mf.ToggleKey",
                "file": "F4SE/Plugins/F4SEMenuFramework.ini",
                "section": "General",
                "key": "ToggleKey",
                "value": tk,
            },
        )
        if gk.upper() not in ("NONE", "UNBOUND", "0", ""):
            pad_lbl = "View" if gk.upper() == "BACK" else gk
            add_bind(
                binds,
                "F4SE Menu Framework",
                "UI & Menus",
                "xbox",
                [pad_lbl],
                f"Open F4SE Menu ({gm.lower()})",
                "Gamepad toggle",
            )

    # 4. Dear Modding UI + [Hotkeys] registered by DMUI plugins
    dmui_path = find_vfs_file(cfg, enabled, os.path.join("F4SE", "Plugins", "DearModdingUI.toml"), "Dear Modding UI")
    if dmui_path and "Dear Modding UI" in enabled_set:
        claimed_f4se.add("f4se/plugins/dearmoddingui.toml")
        dmui = read_toml_simple(dmui_path)
        k_kb = dmui.get(("additional", "smenutogglekey"), "End")
        k_gp = dmui.get(("additional", "smenutogglegamepad"), "PadBack+PadLB+PadRB")
        add_bind(
            binds,
            "Dear Modding UI",
            "UI & Menus",
            "kb",
            [k_kb],
            "Toggle Dear Modding UI overlay",
            "",
            edit={
                "kind": "toml_str",
                "id": "dearmui.ToggleKey",
                "file": "F4SE/Plugins/DearModdingUI.toml",
                "section": "Additional",
                "key": "sMenuToggleKey",
                "value": k_kb,
            },
        )
        if k_gp.lower() not in ("none", "unbound", ""):
            gp_parts = [p.replace("PadBack", "View").replace("Pad", "") for p in k_gp.split("+")]
            add_bind(
                binds,
                "Dear Modding UI",
                "UI & Menus",
                "xbox",
                gp_parts,
                "Toggle Dear Modding UI overlay",
                f"Combo: {' + '.join(gp_parts)}",
            )

        for (sec, key_id), chord in sorted(dmui.items()):
            if sec == "hotkeys" and chord:
                parts = [p.strip() for p in chord.split("+") if p.strip()] or ["Unbound"]
                add_bind(
                    binds,
                    "Dear Modding UI Plugins",
                    "UI & Menus",
                    "kb",
                    parts,
                    f"DMUI Action: {key_id}",
                    "Saved in DearModdingUI.toml [Hotkeys]",
                    edit={
                        "kind": "toml_str",
                        "id": f"dmui.hk.{key_id}",
                        "file": "F4SE/Plugins/DearModdingUI.toml",
                        "section": "Hotkeys",
                        "key": key_id,
                        "value": chord,
                    },
                )
            elif sec == "gamepadhotkeys" and chord:
                parts = [p.strip() for p in chord.split("+") if p.strip()] or ["Unbound"]
                add_bind(
                    binds,
                    "Dear Modding UI Plugins",
                    "UI & Menus",
                    "xbox",
                    parts,
                    f"DMUI Gamepad Action: {key_id}",
                    "Saved in DearModdingUI.toml [GamepadHotkeys]",
                )

    # 5. Wheel Menu Remastered
    wm_path = find_vfs_file(
        cfg, enabled, os.path.join("F4SE", "Plugins", "Fallout4WheelMenu.ini"), "Wheel Menu Remastered (F4SE)"
    )
    if wm_path and "Wheel Menu Remastered (F4SE)" in enabled_set:
        claimed_f4se.add("f4se/plugins/fallout4wheelmenu.ini")
        wm = read_ini_flat(wm_path).get("main", {})
        act_mode = wm.get("activationmode", "0")
        cfg_hk = vk_label(wm.get("confighotkey", "220"))
        add_bind(
            binds,
            "Wheel Menu Remastered",
            "UI & Menus",
            "kb",
            [cfg_hk],
            "Open Wheel Menu Settings Overlay",
            "ImGui config editor",
            edit={
                "kind": "ini_vk",
                "id": "wheel.ConfigHotkey",
                "file": "F4SE/Plugins/Fallout4WheelMenu.ini",
                "section": "Main",
                "key": "ConfigHotkey",
                "value": cfg_hk,
            },
        )
        if act_mode == "0":
            add_bind(
                binds,
                "Wheel Menu Remastered",
                "UI & Menus",
                "xbox",
                ["D-Pad Up", "D-Pad Down", "D-Pad Left", "D-Pad Right"],
                "Open Wheel Menu (replaces Vanilla Favorites)",
                "ActivationMode=0",
            )
            add_bind(
                binds,
                "Wheel Menu Remastered",
                "UI & Menus",
                "kb",
                ["F"],
                "Open Wheel Menu (Favorites key)",
                "ActivationMode=0",
            )
        else:
            wh_lbl = vk_label(wm.get("wheelhotkey", "71"))
            add_bind(
                binds,
                "Wheel Menu Remastered",
                "UI & Menus",
                "kb",
                [wh_lbl],
                "Open Wheel Menu (Independent hotkey)",
                "",
                edit={
                    "kind": "ini_vk",
                    "id": "wheel.WheelHotkey",
                    "file": "F4SE/Plugins/Fallout4WheelMenu.ini",
                    "section": "Main",
                    "key": "WheelHotkey",
                    "value": wh_lbl,
                },
            )

    # 6. True Third Person
    ttp_path = find_vfs_file(
        cfg, enabled, os.path.join("F4SE", "Plugins", "TrueThirdPerson.ini"), "True Third Person - F4SE"
    )
    if ttp_path and "True Third Person - F4SE" in enabled_set:
        claimed_f4se.add("f4se/plugins/truethirdperson.ini")
        ttp = read_ini_flat(ttp_path)
        tl = ttp.get("targetlock", {})
        if tl.get("enabled", "1") == "1":
            kb_l = TTP_KB_KEYS.get(int(tl.get("key", "0")), "Unbound")
            pad_l = TTP_PAD_KEYS.get(int(tl.get("gamepadkey", "0")), "Unbound")
            add_bind(
                binds,
                "True Third Person",
                "Camera & Movement",
                "mouse" if "Mouse" in kb_l else "kb",
                [kb_l],
                "Melee Target Lock (3rd person)",
                "",
                edit={
                    "kind": "ttp_kb",
                    "id": "ttp.TargetLockKey",
                    "file": "F4SE/Plugins/TrueThirdPerson.ini",
                    "section": "TargetLock",
                    "key": "Key",
                    "value": kb_l,
                    "choices": list(TTP_KB_KEYS.values()),
                },
            )
            add_bind(
                binds,
                "True Third Person",
                "Camera & Movement",
                "xbox",
                [pad_l],
                "Melee Target Lock (3rd person)",
                "Shares R3 with Sneak by default",
                edit={
                    "kind": "ttp_pad",
                    "id": "ttp.TargetLockPad",
                    "file": "F4SE/Plugins/TrueThirdPerson.ini",
                    "section": "TargetLock",
                    "key": "GamepadKey",
                    "value": pad_l,
                    "choices": list(TTP_PAD_KEYS.values()),
                },
            )

    # 7. Visible Favorites
    vf_path = find_vfs_file(
        cfg,
        enabled,
        os.path.join("F4SE", "Plugins", "VisibleFavorites", "VisibleFavorites.ini"),
        "Visible Favorites - F4SE",
    )
    if vf_path and "Visible Favorites - F4SE" in enabled_set:
        claimed_f4se.add("f4se/plugins/visiblefavorites/visiblefavorites.ini")
        vf = read_ini_flat(vf_path)
        hk = vf.get("hotkeys", {})
        if "iopenkey" in hk:
            val = hk["iopenkey"]
            add_bind(
                binds,
                "Visible Favorites",
                "UI & Menus",
                "kb",
                [p.strip() for p in val.split("+")],
                "Open Visible Favorites Position Editor",
                "",
                edit={
                    "kind": "ini_name",
                    "id": "visfav.OpenKey",
                    "file": "F4SE/Plugins/VisibleFavorites/VisibleFavorites.ini",
                    "section": "Hotkeys",
                    "key": "iOpenKey",
                    "value": val,
                },
            )
        if "ihideallkey" in hk:
            val = hk["ihideallkey"]
            add_bind(
                binds,
                "Visible Favorites",
                "UI & Menus",
                "kb",
                [p.strip() for p in val.split("+")],
                "Hide/Show all Visible Favorites gear",
                "",
                edit={
                    "kind": "ini_name",
                    "id": "visfav.HideAllKey",
                    "file": "F4SE/Plugins/VisibleFavorites/VisibleFavorites.ini",
                    "section": "Hotkeys",
                    "key": "iHideAllKey",
                    "value": val,
                },
            )

    # 8. Smooth Headtracking
    sht_path = find_vfs_file(
        cfg, enabled, os.path.join("F4SE", "Plugins", "SmoothHeadtracking.ini"), "Smooth Headtracking"
    )
    if sht_path and "Smooth Headtracking" in enabled_set:
        claimed_f4se.add("f4se/plugins/smoothheadtracking.ini")
        sht = read_ini_flat(sht_path).get("settings", {})
        if "togglekeyvk" in sht:
            lbl = vk_label(sht["togglekeyvk"])
            add_bind(
                binds,
                "Smooth Headtracking",
                "Camera & Movement",
                "kb",
                [lbl],
                "Toggle Smooth Headtracking",
                "Optional toggle",
                edit={
                    "kind": "ini_vk",
                    "id": "sht.ToggleKeyVK",
                    "file": "F4SE/Plugins/SmoothHeadtracking.ini",
                    "section": "Settings",
                    "key": "ToggleKeyVK",
                    "value": lbl,
                },
            )

    # 8b. LooksMenu Player Rotation
    lpr_path = find_vfs_file(
        cfg, enabled, os.path.join("F4SE", "Plugins", "LooksmenuPlayerRotation.ini"), "Looksmenu Player Rotation"
    )
    if lpr_path and "Looksmenu Player Rotation" in enabled_set:
        claimed_f4se.add("f4se/plugins/looksmenuplayerrotation.ini")
        lpr = read_ini_flat(lpr_path)
        lkeys = lpr.get("keys", {})
        lpatch = lpr.get("patches", {})
        new_game_note = (
            "LooksMenu only (bDisabledInNewGame=true)"
            if lpatch.get("bdisabledinnewgame", "true").lower() == "true"
            else "LooksMenu only"
        )
        for lk, orig_lk, act_desc in [
            ("ikeyrotate", "iKeyRotate", "Rotate character (hold activation key)"),
            ("ikeyleftright", "iKeyLeftRight", "Pan character left/right (hold activation key)"),
            ("ikeyupdown", "iKeyUpDown", "Move character up/down (hold activation key)"),
            ("ikeyzoomin", "iKeyZoomIn", "Zoom in (hold activation key)"),
            ("ikeyzoomout", "iKeyZoomOut", "Zoom out (hold activation key)"),
        ]:
            if lk in lkeys:
                mc = int(float(lkeys[lk]))
                mlbl = FO4_MOUSE_NAMES.get(mc, f"Mouse {mc}")
                add_bind(
                    binds,
                    "LooksMenu Player Rotation",
                    "Camera & Movement",
                    "mouse",
                    [mlbl],
                    act_desc,
                    new_game_note,
                    edit={
                        "kind": "ini_mouse",
                        "id": f"lpr.{orig_lk}",
                        "file": "F4SE/Plugins/LooksmenuPlayerRotation.ini",
                        "section": "Keys",
                        "key": orig_lk,
                        "value": mlbl,
                        "choices": list(FO4_MOUSE_NAMES.values()),
                    },
                )
        if "ikeyactivate" in lkeys:
            albl = vk_label(lkeys["ikeyactivate"])
            add_bind(
                binds,
                "LooksMenu Player Rotation",
                "Camera & Movement",
                "kb",
                [albl],
                "Hold to enable LooksMenu rotate/move/zoom",
                new_game_note,
                edit={
                    "kind": "ini_vk",
                    "id": "lpr.iKeyActivate",
                    "file": "F4SE/Plugins/LooksmenuPlayerRotation.ini",
                    "section": "Keys",
                    "key": "iKeyActivate",
                    "value": albl,
                    "choices": ["LShift", "RShift", "LCtrl", "LAlt", "Space", "Z"],
                },
            )
        if "ikeyreposcharacter" in lkeys:
            rlbl = vk_label(lkeys["ikeyreposcharacter"])
            add_bind(
                binds,
                "LooksMenu Player Rotation",
                "Camera & Movement",
                "kb",
                [rlbl],
                "Reset / reposition character",
                new_game_note,
                edit={
                    "kind": "ini_vk",
                    "id": "lpr.iKeyReposCharacter",
                    "file": "F4SE/Plugins/LooksmenuPlayerRotation.ini",
                    "section": "Keys",
                    "key": "iKeyReposCharacter",
                    "value": rlbl,
                },
            )
        for jk, orig_jk, jdesc, jnote in [
            (
                "ijoyswitch",
                "iJoySwitch",
                "Cycle Move <-> Rotate/Zoom mode (LooksMenu)",
                f"XInput mask; default L3 (64) · {new_game_note}",
            ),
            (
                "ijoyreposcharacter",
                "iJoyReposCharacter",
                "Reset / reposition character (LooksMenu)",
                f"XInput mask; default R3 (128) · {new_game_note}",
            ),
        ]:
            if jk in lkeys:
                jc = int(float(lkeys[jk]))
                jlbl = XINPUT_NAMES.get(jc, f"XInput {jc}")
                add_bind(
                    binds,
                    "LooksMenu Player Rotation",
                    "Camera & Movement",
                    "xbox",
                    [jlbl],
                    jdesc,
                    jnote,
                    edit={
                        "kind": "ini_xinput",
                        "id": f"lpr.{orig_jk}",
                        "file": "F4SE/Plugins/LooksmenuPlayerRotation.ini",
                        "section": "Keys",
                        "key": orig_jk,
                        "value": jlbl,
                        "choices": list(XINPUT_NAMES.values()),
                    },
                )

    # 8c. LooksMenu Orbit Camera
    lmc_path = find_vfs_file(
        cfg, enabled, os.path.join("F4SE", "Plugins", "LooksMenuOrbitCamera.ini"), "Looksmenu Camera"
    )
    if lmc_path and "Looksmenu Camera" in enabled_set:
        claimed_f4se.add("f4se/plugins/looksmenuorbitcamera.ini")
        lmc = read_ini_flat(lmc_path)
        lmc_gen = lmc.get("general", {})
        if lmc and lmc_gen.get("benableorbitcamera", "1") != "0":
            lmc_ctrl = lmc.get("controls", {})
            lmc_pad = lmc.get("controller", {})
            rot_map = {"0": "Always", "1": "Left Click", "2": "Right Click", "3": "Middle Mouse"}
            rot_btn = rot_map.get(lmc_ctrl.get("irotatemousebutton", "2"), "Right Click")
            if lmc_gen.get("benablemousekeyboard", "1") != "0":
                rot_desc = (
                    "Orbit LooksMenu camera (always rotates)"
                    if rot_btn == "Always"
                    else f"Hold {rot_btn} + move mouse: Orbit LooksMenu camera"
                )
                add_bind(
                    binds,
                    "LooksMenu Orbit Camera",
                    "Camera & Movement",
                    "mouse",
                    ["Mouse" if rot_btn == "Always" else rot_btn],
                    rot_desc,
                    "LooksMenu only",
                )
                wheel_keys = (
                    ["Mouse Wheel"]
                    if lmc_ctrl.get("bwheelzoomonlywhilerotating", "1") == "0" or rot_btn == "Always"
                    else [rot_btn, "Mouse Wheel"]
                )
                add_bind(
                    binds,
                    "LooksMenu Orbit Camera",
                    "Camera & Movement",
                    "mouse",
                    wheel_keys,
                    "Zoom LooksMenu camera",
                    "LooksMenu only",
                )
                for k_low, k_orig, desc_fmt in [
                    ("ikeycameraup", "iKeyCameraUp", "Raise LooksMenu camera (while holding rotate)"),
                    ("ikeycameradown", "iKeyCameraDown", "Lower LooksMenu camera (while holding rotate)"),
                    ("ikeycameraupalways", "iKeyCameraUpAlways", "Raise LooksMenu camera (any time)"),
                    ("ikeycameradownalways", "iKeyCameraDownAlways", "Lower LooksMenu camera (any time)"),
                    ("ikeyreset", "iKeyReset", "Reset LooksMenu camera (optional KB key)"),
                ]:
                    if k_low in lmc_ctrl:
                        lbl = vk_label(lmc_ctrl[k_low])
                        keys_list = (
                            [rot_btn, lbl]
                            if (
                                k_low in ("ikeycameraup", "ikeycameradown") and rot_btn != "Always" and lbl != "Unbound"
                            )
                            else [lbl]
                        )
                        add_bind(
                            binds,
                            "LooksMenu Orbit Camera",
                            "Camera & Movement",
                            "kb",
                            keys_list,
                            desc_fmt,
                            "LooksMenu only",
                            edit={
                                "kind": "ini_vk_hex",
                                "id": f"lmc.{k_orig}",
                                "file": "F4SE/Plugins/LooksMenuOrbitCamera.ini",
                                "section": "Controls",
                                "key": k_orig,
                                "value": lbl,
                            },
                        )
            if lmc_gen.get("benablecontroller", "1") != "0":
                add_bind(
                    binds,
                    "LooksMenu Orbit Camera",
                    "Camera & Movement",
                    "xbox",
                    ["Right Stick"],
                    "Orbit LooksMenu camera (Hold R3 + Right Stick = Zoom)",
                    "LooksMenu only",
                )
                if lmc_ctrl.get("benableresetcamera", "1") != "0":
                    add_bind(
                        binds,
                        "LooksMenu Orbit Camera",
                        "Camera & Movement",
                        "xbox",
                        ["R3"],
                        "Tap R3: Reset LooksMenu camera / Hold: Zoom & D-Pad Height",
                        "LooksMenu only",
                    )
                dpad_mode = lmc_pad.get("idpadraiselower", "1")
                if dpad_mode == "1":
                    add_bind(
                        binds,
                        "LooksMenu Orbit Camera",
                        "Camera & Movement",
                        "xbox",
                        ["R3", "D-Pad Up", "D-Pad Down"],
                        "Hold R3 + D-Pad Up/Down: Adjust LooksMenu camera height",
                        "LooksMenu only",
                    )
                elif dpad_mode == "2":
                    add_bind(
                        binds,
                        "LooksMenu Orbit Camera",
                        "Camera & Movement",
                        "xbox",
                        ["D-Pad Up", "D-Pad Down"],
                        "D-Pad Up/Down: Adjust LooksMenu camera height (always)",
                        "LooksMenu only",
                    )

    # 9. ZK's Fluid Movement
    if "ZK's Fluid Movement" in enabled_set:
        add_bind(
            binds,
            "ZK's Fluid Movement",
            "Camera & Movement",
            "xbox",
            ["L3", "R3"],
            "Sprint + Crouch = Slide",
            "Jump at ledges = Climb / Vault",
        )
        add_bind(
            binds,
            "ZK's Fluid Movement",
            "Camera & Movement",
            "kb",
            ["LShift", "LCtrl"],
            "Sprint + Crouch = Slide",
            "Space at ledges = Climb / Vault",
        )

    # 10. Sun Shadow Sync Fix
    sssf_path = find_vfs_file(
        cfg, enabled, os.path.join("F4SE", "Plugins", "SunShadowSyncFix.ini"), "Sun Shadow Sync Fix - F4SE"
    )
    if sssf_path and "Sun Shadow Sync Fix - F4SE" in enabled_set:
        claimed_f4se.add("f4se/plugins/sunshadowsyncfix.ini")
        sssf = read_ini_flat(sssf_path).get("general", {})
        if sssf and sssf.get("comparekey", "0") == "1":
            lbl = vk_label(sssf.get("togglekey", "122"))
            add_bind(
                binds,
                "Sun Shadow Sync Fix",
                "Scenes & Utility",
                "kb",
                [lbl],
                "Toggle Sun Shadow Sync Fix compare",
                "",
                edit={
                    "kind": "ini_vk",
                    "id": "sssf.ToggleKey",
                    "file": "F4SE/Plugins/SunShadowSyncFix.ini",
                    "section": "General",
                    "key": "ToggleKey",
                    "value": lbl,
                },
            )

    # 11. Extended Dialogue Interface
    if "Extended Dialogue Interface" in enabled_set:
        add_bind(
            binds,
            "Extended Dialogue Interface",
            "UI & Menus",
            "kb",
            ["1", "2", "3", "4", "5", "6", "7", "8", "9"],
            "Select dialogue option 1-9",
            "During dialogue",
        )

    # 12. Place Everywhere (now live-editable via place.ini [keys]!)
    pe_path = find_vfs_file(cfg, enabled, os.path.join("F4SE", "Plugins", "place.ini"), "Place Everywhere")
    if pe_path or "Place Everywhere" in enabled_set:
        claimed_f4se.add("f4se/plugins/place.ini")
        pe_keys = read_ini_flat(pe_path, include_commented_keys=True).get("keys", {}) if pe_path else {}
        pe_meta = [
            ("main", "main", "0x77", "Toggle Place Everywhere mode (main)"),
            ("snap", "snap", "0x70", "Toggle object snap"),
            ("ground", "ground", "0x71", "Toggle ground/surface snap"),
            ("workshopsnap", "workshopSnap", "0x72", "Toggle workshop grid snap"),
            ("outlinetoggle", "outlineToggle", "0x73", "Toggle object outline"),
            ("extraoutlinetoggle", "extraOutlineToggle", "0x2D", "Toggle extra object outline selection"),
            ("timeoutfreeze", "timeoutFreeze", "0x74", "Freeze workshop exit timeout"),
            ("clampedstoretoggle", "clampedStoreToggle", "0x75", "Toggle clamped objects storing"),
            ("lockobject", "lockObject", "0x76", "Lock/Unlock selected object"),
            ("changerotateaxis", "changeRotateAxis", "0x11", "Cycle rotate axis (X / Y / Z)"),
            ("rotateleft", "rotateLeft", "0xBC", "Rotate Left"),
            ("rotateright", "rotateRight", "0xBE", "Rotate Right"),
            ("rotatestepminus", "rotateStepMinus", "0x6D", "Decrease rotation step"),
            ("rotatestepplus", "rotateStepPlus", "0x6B", "Increase rotation step"),
            ("resetangles", "resetAngles", "0x60", "Reset angles"),
            ("removetremor", "removeTremor", "0x65", "Remove tremor"),
            ("moveleft", "moveLeft", "0x64", "Nudge Left"),
            ("moveright", "moveRight", "0x66", "Nudge Right"),
            ("movedown", "moveDown", "0x62", "Nudge Down"),
            ("moveup", "moveUp", "0x68", "Nudge Up"),
            ("moveback", "moveBack", "0x67", "Nudge Back"),
            ("moveforth", "moveForth", "0x69", "Nudge Forth"),
            ("scaledown", "scaleDown", "0x61", "Scale Down"),
            ("scaleup", "scaleUp", "0x63", "Scale Up"),
            ("scalereset", "scaleReset", "0x6E", "Reset Scale"),
            ("scalestepminus", "scaleStepMinus", "0x22", "Decrease scale step"),
            ("scalestepplus", "scaleStepPlus", "0x21", "Increase scale step"),
            ("undo", "undo", "0x08", "Undo last move/rotate/scale"),
            ("deletekey", "deleteKey", "0x2E", "Delete highlighted object"),
            ("duplicatekey", "duplicateKey", "0xBF", "Duplicate object"),
            ("physicson", "physicsOn", "0x24", "Enable object physics"),
            ("physicsoff", "physicsOff", "0x23", "Disable object physics"),
            ("timescaletoggle", "timescaleToggle", "0x7A", "Toggle build timescale"),
            ("globalmovetoggle", "globalMoveToggle", "0xA4", "Toggle global vs player-relative movement"),
        ]
        for k_low, k_orig, default_hex, desc in pe_meta:
            lbl = vk_label(pe_keys.get(k_low, default_hex))
            add_bind(
                binds,
                "Place Everywhere",
                "Settlement & Workshop",
                "kb",
                [lbl],
                desc,
                "Workshop mode only · place.ini",
                edit={
                    "kind": "ini_vk_hex",
                    "id": f"pe.{k_orig}",
                    "file": "F4SE/Plugins/place.ini",
                    "section": "keys",
                    "key": k_orig,
                    "value": lbl,
                },
            )

    # 13. AAF
    aaf_path = find_vfs_file(cfg, enabled, os.path.join("AAF", "AAF_settings.ini"), "Advanced Animation Framework")
    if aaf_path and "Advanced Animation Framework" in enabled_set:
        aaf = read_ini_flat(aaf_path).get("hotkeys", {})
        aaf_map = [
            ("toggle_key_1", "Open / Toggle AAF Wizard"),
            ("toggle_key_2", "Secondary AAF toggle key"),
            ("toggle_key_3", "Tertiary AAF toggle key"),
            ("quickscene_key", "Start AAF Quick Scene"),
            ("end_key", "End active AAF scene"),
            ("camera_mode_key", "Cycle AAF scene camera (3rd / POV)"),
            ("cycle_key_1", "Cycle / Reset in AAF Wizard"),
            ("cycle_key_2", "Cycle Back in AAF Wizard"),
            ("cycle_key_3", "Cycle Camera Angle / Actor POV"),
            ("alt_key_1", "AAF Wizard Alt Up / Prev"),
            ("alt_key_2", "AAF Wizard Alt Down / Next"),
            ("select_key_1", "AAF Wizard Select"),
            ("arrow_key_up", "AAF Wizard Move Up"),
            ("arrow_key_down", "AAF Wizard Move Down"),
            ("arrow_key_left", "AAF Wizard Move Left"),
            ("arrow_key_right", "AAF Wizard Move Right"),
            ("direction_nw", "AAF Nudge Actor NW"),
            ("direction_n", "AAF Nudge Actor North"),
            ("direction_ne", "AAF Nudge Actor NE"),
            ("direction_w", "AAF Nudge Actor West"),
            ("direction_e", "AAF Nudge Actor East"),
            ("direction_sw", "AAF Nudge Actor SW"),
            ("direction_s", "AAF Nudge Actor South"),
            ("direction_se", "AAF Nudge Actor SE"),
        ]
        for k, desc in aaf_map:
            if k in aaf:
                lbl = vk_label(aaf[k])
                add_bind(
                    binds,
                    "AAF (Animation Framework)",
                    "Scenes & Utility",
                    "kb",
                    [lbl],
                    desc,
                    "AAF_settings.ini [HOTKEYS]",
                    edit={
                        "kind": "ini_vk",
                        "id": f"aaf.{k}",
                        "file": "AAF/AAF_settings.ini",
                        "section": "HOTKEYS",
                        "key": k,
                        "value": lbl,
                    },
                )

    # 13b. WIO-SmartHeal Gamepad Keys (MCM Settings INI)
    sh_ini_path = find_vfs_file(cfg, enabled, os.path.join("MCM", "Settings", "WIO-SmartHeal.ini"))
    if sh_ini_path or any("SmartHeal" in m or "Smart Heal" in m for m in enabled_set):
        sh_ini = read_ini_flat(sh_ini_path).get("input", {}) if sh_ini_path else {}
        for k_low, k_orig, desc in [
            ("igamepadkey", "iGamepadKey", "Smart Heal (Gamepad button)"),
            ("ineedsgamepadkey", "iNeedsGamepadKey", "Smart Needs AN76 (Gamepad button)"),
        ]:
            idx = int(sh_ini.get(k_low, "0")) if str(sh_ini.get(k_low, "0")).isdigit() else 0
            mod_idx_k = "igamepadmodifier" if k_low == "igamepadkey" else "ineedsgamepadmodifier"
            mod_idx = int(sh_ini.get(mod_idx_k, "0")) if str(sh_ini.get(mod_idx_k, "0")).isdigit() else 0
            btn_lbl = WIO_GP_LABELS[idx] if 0 <= idx < len(WIO_GP_LABELS) else "Unbound"
            mod_lbl = WIO_GP_LABELS[mod_idx] if 0 <= mod_idx < len(WIO_GP_LABELS) else "Unbound"
            if btn_lbl != "Unbound":
                keys = [mod_lbl, btn_lbl] if mod_lbl != "Unbound" else [btn_lbl]
                add_bind(
                    binds,
                    "WattzIO - Smart Heal",
                    "Combat & Guns",
                    "xbox",
                    keys,
                    desc,
                    "MCM INI (WIO-SmartHeal.ini)",
                )

    # 14. MCM Keybinds.json + dynamic scan across ALL enabled mods/Settings/Overwrite
    kb_json_path = find_vfs_file(cfg, enabled, os.path.join("MCM", "Settings", "Keybinds.json"))
    bound_mcm: dict[tuple[str, str], tuple[list[str], str, int]] = {}
    if kb_json_path and os.path.isfile(kb_json_path):
        try:
            with open(kb_json_path, "r", encoding="utf-8", errors="ignore") as f:
                kj = cast(dict[str, Any], json.load(f))
            for item in cast(list[dict[str, Any]], kj.get("keybinds", [])):
                modn = str(item.get("modName", ""))
                kid = str(item.get("id", ""))
                key_lbl = vk_label(item.get("keycode", 0))
                mod_bits = int(item.get("modifiers", 0))
                mods: list[str] = []
                if mod_bits & 1:
                    mods.append("Shift")
                if mod_bits & 2:
                    mods.append("Ctrl")
                if mod_bits & 4:
                    mods.append("Alt")
                bound_mcm[(modn, kid)] = (mods + [key_lbl], key_lbl, mod_bits)
        except Exception:
            pass

    unbound_mcm: list[dict[str, Any]] = []
    seen_mcm: set[tuple[str, str]] = set()
    mcm_file_count = 0

    # Walk highest priority to lowest so override mods (e.g., User Patches - WIO-SmartHeal AN76 & DMUI) win!
    for mod_name, base in reversed(iter_vfs_layers_low_to_high(cfg, enabled)):
        cfg_dir = os.path.join(base, "MCM", "Config")
        if not os.path.isdir(cfg_dir):
            continue
        for sub in sorted(os.listdir(cfg_dir)):
            kj_file = os.path.join(cfg_dir, sub, "keybinds.json")
            if os.path.isfile(kj_file):
                mcm_file_count += 1
                try:
                    with open(kj_file, "r", encoding="utf-8", errors="ignore") as f:
                        data = cast(dict[str, Any], json.load(f))
                    mname = str(data.get("modName", sub))
                    for kb in cast(list[dict[str, Any]], data.get("keybinds", [])):
                        kid = str(kb.get("id", ""))
                        raw_desc = str(kb.get("desc", kid))
                        desc = resolve_tr(raw_desc, translations)
                        if desc == raw_desc and raw_desc.startswith("$"):
                            desc = f"{kid} ({raw_desc})"
                        sig = (mname, kid)
                        if sig in seen_mcm:
                            continue
                        seen_mcm.add(sig)
                        if sig in bound_mcm:
                            entry = bound_mcm[sig]
                            keys_full: list[str] = entry[0]
                            base_k: str = entry[1]
                            mod_bits: int = entry[2]
                            add_bind(
                                binds,
                                mod_name,
                                "MCM Custom Hotkeys",
                                "kb",
                                keys_full,
                                desc,
                                "Saved in Keybinds.json",
                                edit={
                                    "kind": "mcm_keybind",
                                    "id": f"mcm.{mname}.{kid}",
                                    "modName": mname,
                                    "hotkeyId": kid,
                                    "value": "+".join(keys_full),
                                    "keycode": LABEL_TO_VK.get(base_k.lower(), 0),
                                    "modifiers": mod_bits,
                                },
                            )
                        elif mname != "Tacticool":
                            unbound_mcm.append(
                                {
                                    "mod": mod_name,
                                    "mcm_id": mname,
                                    "id": kid,
                                    "desc": desc,
                                    "edit": {
                                        "kind": "mcm_keybind",
                                        "id": f"mcm.{mname}.{kid}",
                                        "modName": mname,
                                        "hotkeyId": kid,
                                        "value": "Unbound",
                                        "keycode": 0,
                                        "modifiers": 0,
                                    },
                                }
                            )
                except Exception:
                    pass

            # Also discover hotkey widgets declared only inside MCM config.json
            cj_file = os.path.join(cfg_dir, sub, "config.json")
            if os.path.isfile(cj_file):
                try:
                    with open(cj_file, "r", encoding="utf-8", errors="ignore") as f:
                        cdata = cast(dict[str, Any], json.load(f))
                    mname = str(cdata.get("modName", sub))
                    pages: list[dict[str, Any]] = [{"content": cdata.get("content", [])}] + cast(
                        list[dict[str, Any]], cdata.get("pages", [])
                    )
                    for pg in pages:
                        for item in cast(list[dict[str, Any]], pg.get("content", [])):
                            if item.get("type") == "hotkey" and item.get("id"):
                                kid = str(item["id"])
                                sig = (mname, kid)
                                if sig in seen_mcm:
                                    continue
                                seen_mcm.add(sig)
                                desc = resolve_tr(str(item.get("text", kid)), translations)
                                if sig in bound_mcm:
                                    keys_full, base_k, mod_bits = bound_mcm[sig]
                                    add_bind(
                                        binds,
                                        mod_name,
                                        "MCM Custom Hotkeys",
                                        "kb",
                                        keys_full,
                                        desc,
                                        "MCM config hotkey",
                                        edit={
                                            "kind": "mcm_keybind",
                                            "id": f"mcm.{mname}.{kid}",
                                            "modName": mname,
                                            "hotkeyId": kid,
                                            "value": "+".join(keys_full),
                                            "keycode": LABEL_TO_VK.get(base_k.lower(), 0),
                                            "modifiers": mod_bits,
                                        },
                                    )
                                else:
                                    unbound_mcm.append(
                                        {
                                            "mod": mod_name,
                                            "mcm_id": mname,
                                            "id": kid,
                                            "desc": desc,
                                            "edit": {
                                                "kind": "mcm_keybind",
                                                "id": f"mcm.{mname}.{kid}",
                                                "modName": mname,
                                                "hotkeyId": kid,
                                                "value": "Unbound",
                                                "keycode": 0,
                                                "modifiers": 0,
                                            },
                                        }
                                    )
                except Exception:
                    pass

    # 15. Auto-discover NEW / uncurated F4SE plugin .ini/.toml mods!
    auto_count = _auto_scan_f4se_plugins(cfg, enabled, claimed_f4se, binds, seen_mcm=seen_mcm)

    # MWB Slide overlap state
    mwb_path = find_vfs_file(cfg, enabled, os.path.join("MCM", "Settings", "ModernWeaponBehavior.ini"))
    mwb_mcm = read_ini_flat(mwb_path) if mwb_path else {}
    mwb_slide = mwb_mcm.get("slide", {}).get("benabled", "0")

    overlaps = compute_overlaps(binds, enabled_set)
    free_keys = compute_free_keys(binds)
    auto_resolve_plan = cr.build_resolve_plan(binds, overlaps)

    suggested_presets = pm.build_suggested_presets(
        binds=binds,
        unbound_mcm=unbound_mcm,
        auto_resolve_plan=auto_resolve_plan,
        enabled_set=enabled_set,
        tacticool_toggles=tacticool_toggles,
        mwb_slide=mwb_slide,
    )
    user_presets = pm.load_user_presets()
    presets = suggested_presets + user_presets

    return {
        "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "log_file": os.path.join(sc.get_app_dir(), "logs", "FO4-Keybind-Studio.log"),
        "controller": cd.detect_connected_controllers(),
        "enabled_count": len(enabled),
        "auto_discovered_count": auto_count,
        "mcm_file_count": mcm_file_count,
        "controlmap_source": cm_source,
        "controlmap_contexts": cm_contexts,
        "config": cfg.to_dict(),
        "binds": binds,
        "unbound_mcm": unbound_mcm,
        "overlaps": overlaps,
        "auto_resolve_plan": auto_resolve_plan,
        "free_keys": free_keys,
        "presets": presets,
        "suggested_presets": suggested_presets,
        "user_presets": user_presets,
        "tacticool_toggles": tacticool_toggles,
        "mwb_slide": mwb_slide,
    }


def render_html(payload: dict[str, Any], live_mode: bool = False) -> str:
    data_json = json.dumps(payload, indent=2).replace("</", "<\\/")
    gen_ts = esc(payload["generated_at"])
    enabled_cnt = payload["enabled_count"]
    auto_cnt = payload.get("auto_discovered_count", 0)
    settings_dir_disp = esc(
        os.path.join(payload["config"]["mo2_dir"], "mods", payload["config"]["settings_mod"])
        if payload["config"]["settings_mod"].lower() != "overwrite"
        else os.path.join(payload["config"]["mo2_dir"], "overwrite")
    )
    live_flag = "true" if live_mode else "false"
    mode_badge = "LIVE STUDIO" if live_mode else "STATIC SNAPSHOT"
    subtitle = (
        f"Saving edits to {settings_dir_disp} with automatic backups · Profile: {esc(payload['config']['profile'])}"
        if live_mode
        else (
            "Read-only snapshot · Launch FO4-Keybind-Studio.exe to edit keys, "
            "remap default controls, and rescan new mods."
        )
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Fallout 4 — Keybind Studio</title>
  <style>
    :root {{
      color-scheme: dark;
      --bg: #0c0f14;
      --panel: #141922;
      --panel-2: #1b222e;
      --sidebar-bg: #0f131b;
      --topbar-bg: rgba(12, 15, 20, 0.96);
      --game-topbar-bg: #09130d;
      --border: #2a3444;
      --text: #e6edf5;
      --heading-text: #c9d7ea;
      --muted: #8b9bb4;
      --accent: #42fa60;
      --accent-soft: rgba(66, 250, 96, 0.14);
      --accent-border: rgba(66, 250, 96, 0.45);
      --blue: #58a6ff;
      --blue-soft: rgba(88, 166, 255, 0.14);
      --blue-border: rgba(88, 166, 255, 0.45);
      --amber: #f0b429;
      --purple: #b392f0;
      --rose: #ff6b81;
      --teal: #2dd4bf;
      --key-bg: #10151d;
      --key-border: #263040;
      --key-text: #b7c5d8;
      --kbd-bg: #0b0e13;
      --kbd-border: #39465c;
      --kbd-text: #f3f7fc;
      --inspector-bg: #0f141c;
      --capture-bg: #0d1219;
      --toast-bg: #112419;
      --pad-grad-1: #222b3a;
      --pad-grad-2: #131821;
      --pad-stroke: #334157;
      --pad-well: #0f141d;
      --pad-btn: #1b2330;
    }}
    html[data-theme="mojave-amber"] {{
      color-scheme: dark;
      --bg: #110d08;
      --panel: #1a140d;
      --panel-2: #241b12;
      --sidebar-bg: #140f0a;
      --topbar-bg: rgba(17, 13, 8, 0.96);
      --game-topbar-bg: #1f1408;
      --border: #3d2e1e;
      --text: #f7ead7;
      --heading-text: #f2cfa0;
      --muted: #b59978;
      --accent: #ffb627;
      --accent-soft: rgba(255, 182, 39, 0.15);
      --accent-border: rgba(255, 182, 39, 0.48);
      --blue: #5bc0eb;
      --blue-soft: rgba(91, 192, 235, 0.14);
      --blue-border: rgba(91, 192, 235, 0.45);
      --amber: #ff7b54;
      --purple: #d4a5ff;
      --rose: #ff6b6b;
      --teal: #5eead4;
      --key-bg: #16100a;
      --key-border: #37291b;
      --key-text: #e6d1b3;
      --kbd-bg: #120c07;
      --kbd-border: #4b3926;
      --kbd-text: #fff3e0;
      --inspector-bg: #140f0a;
      --capture-bg: #161009;
      --toast-bg: #261b0b;
      --pad-grad-1: #2b2015;
      --pad-grad-2: #16100a;
      --pad-stroke: #54402b;
      --pad-well: #140e08;
      --pad-btn: #241b12;
    }}
    html[data-theme="vault-tec"] {{
      color-scheme: dark;
      --bg: #09111e;
      --panel: #101b2e;
      --panel-2: #17263f;
      --sidebar-bg: #0c1627;
      --topbar-bg: rgba(9, 17, 30, 0.96);
      --game-topbar-bg: #0c1e36;
      --border: #253b5e;
      --text: #e8f1ff;
      --heading-text: #b9d4ff;
      --muted: #88a4cc;
      --accent: #f5c542;
      --accent-soft: rgba(245, 197, 66, 0.15);
      --accent-border: rgba(245, 197, 66, 0.5);
      --blue: #58a6ff;
      --blue-soft: rgba(88, 166, 255, 0.16);
      --blue-border: rgba(88, 166, 255, 0.5);
      --amber: #ff9f43;
      --purple: #b89aff;
      --rose: #ff6b81;
      --teal: #38d9c0;
      --key-bg: #0d1626;
      --key-border: #223759;
      --key-text: #c7dbf7;
      --kbd-bg: #08101c;
      --kbd-border: #324f7a;
      --kbd-text: #f3f8ff;
      --inspector-bg: #0b1422;
      --capture-bg: #0c1729;
      --toast-bg: #12243b;
      --pad-grad-1: #1b2d4a;
      --pad-grad-2: #0f1a2d;
      --pad-stroke: #345282;
      --pad-well: #0b1424;
      --pad-btn: #16243d;
    }}
    html[data-theme="nuka-quantum"] {{
      color-scheme: dark;
      --bg: #0d0a16;
      --panel: #151024;
      --panel-2: #1e1732;
      --sidebar-bg: #100c1c;
      --topbar-bg: rgba(13, 10, 22, 0.96);
      --game-topbar-bg: #111b2e;
      --border: #30264f;
      --text: #eef0ff;
      --heading-text: #c9d2ff;
      --muted: #9893bd;
      --accent: #38e8ff;
      --accent-soft: rgba(56, 232, 255, 0.14);
      --accent-border: rgba(56, 232, 255, 0.48);
      --blue: #7aa2ff;
      --blue-soft: rgba(122, 162, 255, 0.16);
      --blue-border: rgba(122, 162, 255, 0.45);
      --amber: #f7b733;
      --purple: #d18aff;
      --rose: #ff4d79;
      --teal: #2ee6b8;
      --key-bg: #120d1f;
      --key-border: #2b2245;
      --key-text: #cbd0f5;
      --kbd-bg: #0b0814;
      --kbd-border: #42356b;
      --kbd-text: #f6f7ff;
      --inspector-bg: #100c1d;
      --capture-bg: #130f22;
      --toast-bg: #102430;
      --pad-grad-1: #241c3d;
      --pad-grad-2: #130e21;
      --pad-stroke: #43346e;
      --pad-well: #100b1d;
      --pad-btn: #1d1633;
    }}
    html[data-theme="vault-manual"] {{
      color-scheme: light;
      --bg: #eef2f7;
      --panel: #ffffff;
      --panel-2: #e4eaf2;
      --sidebar-bg: #dfe6ef;
      --topbar-bg: rgba(255, 255, 255, 0.95);
      --game-topbar-bg: #e1f4e8;
      --border: #c2cedd;
      --text: #151e29;
      --heading-text: #1e2d40;
      --muted: #526378;
      --accent: #0f8a3e;
      --accent-soft: rgba(15, 138, 62, 0.12);
      --accent-border: rgba(15, 138, 62, 0.45);
      --blue: #1b65d6;
      --blue-soft: rgba(27, 101, 214, 0.12);
      --blue-border: rgba(27, 101, 214, 0.42);
      --amber: #b86a00;
      --purple: #6f42c1;
      --rose: #c92a4a;
      --teal: #0b7a75;
      --key-bg: #f6f8fb;
      --key-border: #c2cedd;
      --key-text: #223042;
      --kbd-bg: #e7edf5;
      --kbd-border: #aab8cb;
      --kbd-text: #131c28;
      --inspector-bg: #f4f7fb;
      --capture-bg: #eef3fa;
      --toast-bg: #e5f6ec;
      --pad-grad-1: #dce4f0;
      --pad-grad-2: #c5d1e2;
      --pad-stroke: #889bb5;
      --pad-well: #edf2f8;
      --pad-btn: #ffffff;
    }}
    * {{ box-sizing: border-box; }}
    html, body {{ height: 100%; }}
    body {{
      margin: 0; background: var(--bg); color: var(--text);
      font-family: "Segoe UI", system-ui, sans-serif; line-height: 1.4;
      display: grid; grid-template-columns: auto 1fr; height: 100vh; overflow: hidden;
    }}

    /* Left Collapsible Sidebar */
    .sidebar {{
      width: 224px; background: var(--sidebar-bg); border-right: 1px solid var(--border);
      display: flex; flex-direction: column; justify-content: space-between;
      overflow: hidden; z-index: 60; flex-shrink: 0;
    }}
    body.sidebar-collapsed .sidebar {{ width: 56px; }}
    .sb-top {{ padding: 12px 10px 8px; display: flex; flex-direction: column; gap: 6px; }}
    .sb-brand {{
      display: flex; align-items: center; justify-content: space-between; gap: 8px;
      padding: 4px 6px 10px; border-bottom: 1px solid var(--border); margin-bottom: 4px;
    }}
    .sb-title {{
      font-weight: 800; font-size: 0.92rem; color: var(--accent); white-space: nowrap; letter-spacing: 0.03em;
    }}
    body.sidebar-collapsed .sb-title,
    body.sidebar-collapsed .nav-label,
    body.sidebar-collapsed .nav-badge,
    body.sidebar-collapsed .sb-meta {{ display: none; }}
    .sb-toggle {{
      background: var(--panel-2); color: var(--muted); border: 1px solid var(--border);
      width: 30px; height: 28px; border-radius: 7px; cursor: pointer; font-size: 0.9rem; flex-shrink: 0;
      display: inline-flex; align-items: center; justify-content: center;
    }}
    .sb-toggle:hover {{ color: var(--text); border-color: #465773; }}
    .nav-item {{
      width: 100%; background: transparent; border: 1px solid transparent; color: var(--muted);
      border-radius: 9px; padding: 9px 10px; cursor: pointer;
      display: flex; align-items: center; gap: 10px; font-size: 0.85rem; font-weight: 600;
      text-align: left; white-space: nowrap;
    }}
    .nav-item:hover {{ background: rgba(255,255,255,0.04); color: var(--text); }}
    .nav-item.active {{
      background: var(--accent-soft); color: var(--accent); border-color: var(--accent-border);
    }}
    .nav-icon {{ width: 18px; text-align: center; font-size: 0.95rem; flex-shrink: 0; }}
    .nav-badge {{
      margin-left: auto; font-size: 0.7rem; font-weight: 700; padding: 1px 7px;
      border-radius: 999px; background: var(--panel-2); color: var(--muted); border: 1px solid var(--border);
    }}
    .nav-badge.warn {{
      background: rgba(240, 180, 41, 0.18); color: var(--amber); border-color: rgba(240, 180, 41, 0.5);
    }}
    .sb-bottom {{
      padding: 10px; border-top: 1px solid var(--border); display: flex; flex-direction: column; gap: 6px;
    }}
    .sb-meta {{ font-size: 0.72rem; color: var(--muted); padding: 2px 6px; }}
    .game-pill {{
      background: var(--blue-soft); border: 1px solid var(--blue-border); color: var(--blue);
    }}
    .game-pill.active {{
      background: var(--accent-soft); border-color: var(--accent); color: var(--accent);
    }}

    /* Main Workspace + Contextual Collapsible Toolbar */
    .main-shell {{
      display: flex; flex-direction: column; min-width: 0; height: 100vh; overflow: hidden;
    }}
    .topbar {{
      background: var(--topbar-bg); border-bottom: 1px solid var(--border);
      padding: 9px 18px; display: flex; flex-direction: column; gap: 8px; flex-shrink: 0;
    }}
    .topbar-head {{
      display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
    }}
    .title-wrap h1 {{ margin: 0; font-size: 1.04rem; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
    .badge {{
      font-size: 0.7rem; font-weight: 700; padding: 2px 8px; border-radius: 999px;
      background: var(--accent-soft); color: var(--accent); border: 1px solid var(--accent-border);
    }}
    .badge.blue {{ background: var(--blue-soft); color: var(--blue); border-color: var(--blue-border); }}
    .badge.amber {{ background: rgba(240, 180, 41, 0.14); color: var(--amber); border-color: rgba(240, 180, 41, 0.4); }}
    .meta {{ font-size: 0.75rem; color: var(--muted); margin-top: 2px; }}
    .global-actions {{ display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }}
    .ctx-toolbar {{
      display: flex; flex-wrap: wrap; gap: 7px; align-items: center;
      padding-top: 6px; border-top: 1px solid rgba(42,52,68,0.6);
    }}
    body.toolbar-collapsed .ctx-toolbar,
    body.toolbar-collapsed .meta {{ display: none; }}
    body.toolbar-collapsed .topbar {{ padding: 6px 18px; gap: 0; }}
    input[type="search"], input[type="text"], select, textarea {{
      background: var(--panel-2); border: 1px solid var(--border); color: var(--text);
      padding: 6px 10px; border-radius: 8px; font-size: 0.83rem;
    }}
    input[type="search"] {{ min-width: 210px; }}
    input:focus, select:focus {{ outline: 2px solid var(--accent); border-color: transparent; }}
    .btn-pill, .btn-action {{
      background: var(--panel-2); color: var(--muted); border: 1px solid var(--border);
      padding: 5px 10px; border-radius: 8px; font-size: 0.77rem; font-weight: 600; cursor: pointer;
    }}
    .btn-pill:hover, .btn-action:hover {{ color: var(--text); border-color: #465773; }}
    .btn-pill.active {{ background: var(--accent-soft); color: var(--accent); border-color: var(--accent); }}
    .btn-action.primary {{
      background: var(--accent-soft); color: var(--accent); border-color: var(--accent-border);
    }}
    .btn-action.blue {{
      background: var(--blue-soft); color: var(--blue); border-color: var(--blue-border);
    }}
    .theme-select {{
      background: var(--panel-2); color: var(--text); border: 1px solid var(--border);
      padding: 4px 8px; border-radius: 8px; font-size: 0.77rem; font-weight: 600; cursor: pointer;
    }}
    .btn-action.danger {{
      background: rgba(255, 107, 129, 0.14); color: var(--rose); border-color: rgba(255, 107, 129, 0.45);
    }}
    .btn-action.small {{ padding: 2px 8px; font-size: 0.72rem; }}

    .view-body {{ flex: 1; overflow-y: auto; padding: 14px 18px 28px; }}
    .view-panel {{ max-width: 1760px; margin: 0 auto; display: grid; gap: 14px; }}
    .maps-grid {{ display: grid; grid-template-columns: minmax(380px, 1.04fr) minmax(520px, 1.46fr); gap: 14px; }}
    @media (max-width: 1180px) {{ .maps-grid {{ grid-template-columns: 1fr; }} }}
    .card {{ background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 13px 15px; }}
    .card-hdr {{
      display: flex; align-items: center; justify-content: space-between;
      margin-bottom: 10px; gap: 10px; flex-wrap: wrap;
    }}
    .card-hdr h2 {{
      margin: 0; font-size: 0.92rem; text-transform: uppercase;
      letter-spacing: 0.06em; color: var(--heading-text);
    }}
    .hint {{ font-size: 0.77rem; color: var(--muted); }}

    /* Game Mode: hides sidebar/secondary chrome, maximizes Controller & Keyboard legibility */
    body.game-mode {{ grid-template-columns: 1fr; }}
    body.game-mode .sidebar {{ display: none !important; }}
    body.game-mode .ctx-toolbar,
    body.game-mode .meta {{ display: none !important; }}
    body.game-mode .topbar {{
      padding: 6px 16px; background: var(--game-topbar-bg); border-bottom-color: var(--accent);
    }}
    body.game-mode .view-body {{ padding: 10px 14px; }}
    body.game-mode .maps-grid {{ gap: 12px; }}
    body.game-mode .k {{ min-height: 44px; padding: 4px 5px; }}
    body.game-mode .k .klbl {{ font-size: 0.8rem; }}
    body.game-mode .k .ksub {{ font-size: 0.65rem; }}
    body.game-mode .pad-slot {{ padding: 7px 10px; }}
    body.game-mode .pad-act {{ font-size: 0.82rem; }}

    .xbox-wrap {{ display: grid; grid-template-columns: 1fr minmax(210px, 260px) 1fr; gap: 10px; align-items: start; }}
    @media (max-width: 720px) {{ .xbox-wrap {{ grid-template-columns: 1fr; }} }}
    .pad-col {{ display: flex; flex-direction: column; gap: 5px; }}
    .pad-slot {{
      background: var(--panel-2); border: 1px solid var(--border); border-left: 3px solid var(--blue);
      border-radius: 7px; padding: 4px 8px; cursor: pointer;
    }}
    .pad-slot:hover, .pad-slot.selected {{ border-color: var(--accent); }}
    .pad-slot.modded {{ border-left-color: var(--accent); }}
    .pad-slot.combo {{ border-left-color: var(--purple); }}
    .pad-btn-name {{
      font-size: 0.72rem; font-weight: 700; color: var(--accent);
      display: flex; justify-content: space-between; gap: 6px;
    }}
    .pad-act {{
      font-size: 0.72rem; color: var(--text); margin-top: 1px;
      display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
    }}

    .kb-board {{ display: flex; flex-direction: column; gap: 5px; user-select: none; }}
    .kb-main-and-nav {{
      display: grid; grid-template-columns: minmax(0, 15fr) minmax(0, 3.2fr) minmax(0, 4.1fr);
      gap: 10px; align-items: start;
    }}
    @media (max-width: 820px) {{ .kb-main-and-nav {{ grid-template-columns: 1fr; }} }}
    .kb-block {{ display: flex; flex-direction: column; gap: 4px; }}
    .kb-row {{ display: flex; gap: 4px; }}
    .k {{
      flex: 1; min-height: 36px; background: var(--key-bg); border: 1px solid var(--key-border); border-radius: 6px;
      padding: 3px 4px; display: flex; flex-direction: column; justify-content: space-between;
      font-size: 0.68rem; position: relative; cursor: pointer; overflow: hidden;
    }}
    .k:hover {{ border-color: var(--muted); }}
    .k.selected {{ outline: 2px solid var(--accent); z-index: 2; }}
    .k .klbl {{ font-weight: 700; font-size: 0.72rem; color: var(--key-text); }}
    .k .ksub {{
      font-size: 0.59rem; line-height: 1.05; white-space: nowrap;
      overflow: hidden; text-overflow: ellipsis; width: 100%; color: var(--muted);
    }}
    .k.w125 {{ flex: 1.25; }} .k.w15 {{ flex: 1.5; }} .k.w175 {{ flex: 1.75; }} .k.w2 {{ flex: 2; }}
    .k.w225 {{ flex: 2.25; }} .k.w275 {{ flex: 2.75; }} .k.w6 {{ flex: 6.2; }}
    .k.spacer {{ visibility: hidden; pointer-events: none; }}
    .k.cat-combat {{ background: var(--accent-soft); border-color: var(--accent-border); }}
    .k.cat-combat .klbl {{ color: var(--accent); }}
    .k.cat-ui {{ background: var(--blue-soft); border-color: var(--blue-border); }}
    .k.cat-ui .klbl {{ color: var(--blue); }}
    .k.cat-workshop {{ background: rgba(240, 180, 41, 0.13); border-color: rgba(240, 180, 41, 0.5); }}
    .k.cat-workshop .klbl {{ color: var(--amber); }}
    .k.cat-scene {{ background: rgba(179, 146, 240, 0.14); border-color: rgba(179, 146, 240, 0.5); }}
    .k.cat-scene .klbl {{ color: var(--purple); }}
    .k.cat-base {{ background: rgba(45, 212, 191, 0.08); border-color: rgba(45, 212, 191, 0.3); }}
    .k.cat-base .klbl {{ color: var(--teal); }}
    .k.cat-mcm {{ background: rgba(240, 180, 41, 0.2); border-color: var(--amber); }}
    .k.cat-mcm .klbl {{ color: var(--amber); }}
    .k.cat-auto {{ background: rgba(255, 107, 129, 0.14); border-color: rgba(255, 107, 129, 0.5); }}
    .k.cat-auto .klbl {{ color: var(--rose); }}
    .k.multi::after {{
      content: "●"; position: absolute; top: 2px; right: 4px; font-size: 0.55rem; color: var(--rose);
    }}
    .legend {{ display: flex; flex-wrap: wrap; gap: 12px; font-size: 0.74rem; color: var(--muted); margin-top: 8px; }}
    .leg-dot {{
      display: inline-block; width: 9px; height: 9px; border-radius: 3px;
      margin-right: 5px; vertical-align: middle;
    }}
    .mouse-strip {{
      display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
      gap: 6px; margin-top: 8px;
    }}
    .inspector {{
      margin-top: 10px; padding: 8px 12px; background: var(--inspector-bg);
      border: 1px dashed var(--border); border-radius: 8px; font-size: 0.82rem;
    }}

    .cards-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(360px, 1fr)); gap: 14px; }}
    .presets-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(330px, 1fr)); gap: 12px; }}
    .preset-card {{
      background: var(--panel-2); border: 1px solid var(--border); border-radius: 10px;
      padding: 12px; display: flex; flex-direction: column; justify-content: space-between; gap: 10px;
    }}
    .preset-card ul {{ margin: 6px 0 0; padding-left: 18px; font-size: 0.78rem; color: var(--heading-text); }}
    .bind-row {{
      display: flex; justify-content: space-between; align-items: center; gap: 10px;
      padding: 6px 0; border-bottom: 1px solid var(--border); font-size: 0.82rem;
    }}
    .bind-row:last-child {{ border-bottom: none; }}
    .kbd-pill {{
      display: inline-block; font-family: ui-monospace, Consolas, monospace; font-size: 0.74rem; font-weight: 700;
      padding: 2px 7px; border-radius: 5px; background: var(--kbd-bg); border: 1px solid var(--kbd-border);
      color: var(--kbd-text); white-space: nowrap;
    }}
    .kbd-pill.xbox {{ border-color: var(--accent-border); color: var(--accent); }}
    .warn-box {{
      border-left: 3px solid var(--amber); background: rgba(240, 180, 41, 0.06);
      padding: 8px 10px; border-radius: 6px; margin-bottom: 8px; font-size: 0.82rem;
    }}
    .warn-box.ok {{ border-left-color: var(--accent); background: var(--accent-soft); }}
    .warn-box.info {{ border-left-color: var(--blue); background: var(--blue-soft); }}
    .hidden {{ display: none !important; }}
    body.compact .bind-row {{ padding: 3px 0; font-size: 0.77rem; }}
    body.compact .card {{ padding: 10px 12px; }}

    dialog {{
      background: var(--panel); color: var(--text); border: 1px solid var(--accent);
      border-radius: 12px; padding: 18px 20px; max-width: 560px; width: 92vw;
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.65);
    }}
    dialog::backdrop {{ background: rgba(5, 8, 12, 0.75); backdrop-filter: blur(4px); }}
    .capture-box {{
      margin: 12px 0; padding: 18px; border: 2px dashed var(--blue); border-radius: 10px;
      text-align: center; background: var(--capture-bg); font-weight: 700; font-size: 1rem;
    }}
    .field-grid {{ display: grid; gap: 10px; margin-top: 10px; }}
    .field-grid label {{ font-size: 0.78rem; color: var(--muted); display: grid; gap: 4px; }}
    .toast {{
      position: fixed; bottom: 18px; right: 20px; z-index: 90;
      background: var(--toast-bg); border: 1px solid var(--accent); color: var(--text);
      padding: 10px 14px; border-radius: 9px; font-size: 0.84rem; display: none;
    }}
    .live-ctx-card {{
      margin-top: 12px;
      padding: 12px 14px;
    }}
    .live-ctx-chips {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      align-items: center;
      margin: 8px 0 10px;
    }}
    .live-ctx-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(230px, 1fr));
      gap: 8px;
      max-height: 280px;
      overflow-y: auto;
    }}
    .live-ctx-item {{
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 7px 9px;
      background: rgba(255,255,255,0.02);
      display: flex;
      flex-direction: column;
      gap: 3px;
    }}
    .live-ctx-item-title {{
      font-weight: 600;
      font-size: 0.82rem;
    }}
    .live-ctx-item-keys {{
      font-size: 0.75rem;
      opacity: 0.85;
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }}
    .live-ctx-select {{
      background: var(--bg);
      color: var(--fg);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 4px 8px;
      font-size: 0.8rem;
    }}
  </style>
</head>
<body>
  <aside class="sidebar" id="sidebar">
    <div class="sb-top">
      <div class="sb-brand">
        <span class="sb-title">FO4 KEYBIND STUDIO</span>
        <button class="sb-toggle" id="sidebarToggleBtn" title="Collapse or expand sidebar">&#9776;</button>
      </div>
      <button class="nav-item active" data-view="layout" title="Visual Controller &amp; Keyboard Layout">
        <span class="nav-icon">&#9000;</span>
        <span class="nav-label">Layout</span>
      </button>
      <button class="nav-item" data-view="presets" title="Suggested &amp; Custom Presets">
        <span class="nav-icon">&#9733;</span>
        <span class="nav-label">Presets</span>
        <span class="nav-badge" id="navPresetsCount">0</span>
      </button>
      <button class="nav-item" data-view="conflicts" title="Shared Keys &amp; Conflict Resolver">
        <span class="nav-icon">&#9888;</span>
        <span class="nav-label">Conflicts</span>
        <span class="nav-badge" id="navConflictsCount">0</span>
      </button>
      <button class="nav-item" data-view="bindings" title="All Mod Bindings &amp; Unbound MCM Hotkeys">
        <span class="nav-icon">&#9881;</span>
        <span class="nav-label">Bindings &amp; MCM</span>
        <span class="nav-badge" id="navBindsCount">0</span>
      </button>
    </div>
    <div class="sb-bottom">
      <button class="nav-item game-pill" id="gameModeBtn"
        title="Toggle Game Mode (compact Controller + Keyboard monitor)">
        <span class="nav-icon">&#9654;</span>
        <span class="nav-label" id="gameModeLabel">Game Mode</span>
      </button>
      <button class="nav-item" id="sbPathsBtn" title="Paths &amp; Configuration">
        <span class="nav-icon">&#128193;</span>
        <span class="nav-label">Paths &amp; Config</span>
      </button>
      <div class="sb-meta" id="sbMetaStats">{enabled_cnt} mods · {auto_cnt} auto</div>
    </div>
  </aside>

  <div class="main-shell">
    <header class="topbar" id="topbar">
      <div class="topbar-head">
        <div class="title-wrap">
          <h1>
            <span id="viewHeading">Controller &amp; Keyboard Layout</span>
            <span class="badge">{mode_badge}</span>
            <span class="badge blue" id="statSummary">{enabled_cnt} active mods</span>
            <span class="badge amber hidden" id="gameLiveBadge">Fallout4.exe Active</span>
          </h1>
          <div class="meta" id="metaLine">Updated {gen_ts} · {subtitle}</div>
        </div>
        <div class="global-actions">
          <select id="themeSelect" class="theme-select" title="Visual Theme Preset">
            <option value="pipboy-green">Theme: Pip-Boy Green</option>
            <option value="mojave-amber">Theme: Mojave Amber</option>
            <option value="vault-tec">Theme: Vault-Tec Blue</option>
            <option value="nuka-quantum">Theme: Nuka Quantum</option>
            <option value="vault-manual">Theme: Vault Manual (Light)</option>
          </select>
          <button class="btn-action primary hidden" id="autoResolveBtn"
            title="Preview &amp; automatically resolve gameplay conflicts">Auto-Resolve</button>
          <button class="btn-pill hidden" id="gmPinTopBtn"
            title="Keep Keybind Studio pinned above other windows">Pin On Top</button>
          <button class="btn-action primary hidden" id="gmExitBtn">Exit Game Mode</button>
          <button class="btn-action blue" id="rescanBtn"
            title="Scan MO2 folders for newly installed or modified mods">Rescan</button>
          <button class="btn-action" id="pathsBtn">Paths</button>
          <button class="sb-toggle" id="toolbarToggleBtn"
            title="Collapse or expand contextual toolbar">&#9652;</button>
        </div>
      </div>

      <div class="ctx-toolbar" id="ctxToolbar">
        <div data-ctx="layout" class="controls"
          style="display:flex;flex-wrap:wrap;gap:7px;align-items:center;width:100%;">
          <button class="btn-pill" id="clearSelBtn">Clear Pin</button>
          <button class="btn-pill" id="layoutGameBtn">Enter Game Mode</button>
          <span class="hint" id="freeKeysLayoutHint" style="margin-left:auto;"></span>
        </div>

        <div data-ctx="presets" class="controls hidden"
          style="display:flex;flex-wrap:wrap;gap:7px;align-items:center;width:100%;">
          <button class="btn-action primary" id="savePresetBtn">+ Save Current as Preset</button>
          <span class="hint" id="freeKeysHint" style="margin-left:auto;"></span>
        </div>

        <div data-ctx="conflicts" class="controls hidden"
          style="display:flex;flex-wrap:wrap;gap:7px;align-items:center;width:100%;">
          <input type="search" id="conflictSearchBox" placeholder="Search conflict key or mod..." />
          <button class="btn-pill active" data-ovfilter="all">All Overlaps</button>
          <button class="btn-pill" data-ovfilter="warn">Warnings Only</button>
          <button class="btn-pill" data-ovfilter="info">Intentional / Info</button>
          <button class="btn-action primary" id="overlapsResolveBtn"
            style="margin-left:auto;">Auto-Resolve All</button>
        </div>

        <div data-ctx="bindings" class="controls hidden"
          style="display:flex;flex-wrap:wrap;gap:7px;align-items:center;width:100%;">
          <input type="search" id="searchBox" placeholder="Search key, mod, or action..." />
          <button class="btn-pill active" data-filter="all">All</button>
          <button class="btn-pill" data-filter="Base & Movement">Default Controls</button>
          <button class="btn-pill" data-filter="xbox">Controller</button>
          <button class="btn-pill" data-filter="Combat & Guns">Combat / Guns</button>
          <button class="btn-pill" data-filter="UI & Menus">UI &amp; Menus</button>
          <button class="btn-pill" data-filter="MCM Custom Hotkeys">MCM Custom</button>
          <button class="btn-pill" data-filter="Auto-Discovered Hotkeys">Auto-Scanned</button>
          <button class="btn-pill" data-filter="Settlement & Workshop">Workshop</button>
          <button class="btn-pill" data-filter="unbound_only">Unbound MCM</button>
          <button class="btn-pill" id="compactBtn">Compact</button>
        </div>
      </div>
    </header>

    <main class="view-body">
      <section class="view-panel" id="view-layout">
        <div class="maps-grid">
          <div class="card">
            <div class="card-hdr">
              <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                <h2 id="padLayoutTitle">Xbox Controller Layout</h2>
                <span class="badge blue" id="padDetectBadge">Auto</span>
              </div>
              <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;" id="padProfilePills">
                <button class="btn-pill active" data-padmode="auto"
                  title="Use automatically detected controller">Auto</button>
                <button class="btn-pill" data-padmode="xbox">Xbox</button>
                <button class="btn-pill" data-padmode="playstation">PlayStation</button>
                <button class="btn-pill" data-padmode="steam">Steam</button>
              </div>
            </div>
            <div class="xbox-wrap">
              <div class="pad-col" id="xboxLeftCol"></div>
              <div id="controllerSvgWrap"></div>
              <div class="pad-col" id="xboxRightCol"></div>
            </div>
          </div>

          <div class="card">
            <div class="card-hdr">
              <h2>Keyboard &amp; Mouse Map</h2>
              <span class="hint">Click any key to inspect or remap</span>
            </div>
            <div class="kb-board" id="kbBoard"></div>
            <div class="mouse-strip" id="mouseStrip"></div>
            <div class="legend">
              <span><span class="leg-dot" style="background:var(--accent)"></span>Combat / Guns</span>
              <span><span class="leg-dot" style="background:var(--blue)"></span>UI / Menus</span>
              <span><span class="leg-dot" style="background:var(--amber)"></span>Workshop / MCM</span>
              <span><span class="leg-dot" style="background:var(--purple)"></span>AAF / Scenes</span>
              <span><span class="leg-dot" style="background:var(--teal)"></span>Default Controls</span>
              <span><span class="leg-dot" style="background:var(--rose)"></span>Auto-Scanned / Shared</span>
            </div>
          </div>
        </div>
        <div class="card inspector" id="keyInspector">
          Click any Controller slot or Keyboard/Mouse key above to inspect &amp; edit bindings.
        </div>
        <div class="card live-ctx-card" id="liveContextCard">
          <div class="card-hdr" style="margin-bottom:4px;">
            <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
              <h2>Live Context Controls</h2>
              <span class="badge" id="livePipeBadge">Pipe: Waiting</span>
              <span class="badge blue" id="liveContextBadge">MainGameplay</span>
            </div>
            <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
              <button class="btn-pill active" id="liveAutoFollowBtn"
                title="Automatically switch displayed controls when Fallout 4 changes input context">Auto-Follow</button>
              <select id="liveContextSelect" class="live-ctx-select" title="Inspect any ControlMap context"></select>
            </div>
          </div>
          <div class="live-ctx-chips" id="liveContextChips"></div>
          <div class="live-ctx-grid" id="liveContextGrid"></div>
        </div>
      </section>

      <section class="view-panel hidden" id="view-presets">
        <div class="card">
          <div class="card-hdr">
            <h2>Suggested for Current Load Order</h2>
            <span class="hint">Built dynamically at startup from active mods, conflicts, and unbound MCM</span>
          </div>
          <div class="presets-grid" id="suggestedPresetsGrid"></div>
        </div>
        <div class="card">
          <div class="card-hdr">
            <h2>Your Saved Presets</h2>
            <span class="hint" id="userPresetsHint">
              Snapshot your current setup anytime to switch loadouts cleanly
            </span>
          </div>
          <div class="presets-grid" id="userPresetsGrid"></div>
        </div>
      </section>

      <section class="view-panel hidden" id="view-conflicts">
        <div class="card" id="overlapsCard">
          <div class="card-hdr">
            <h2>Shared Keys &amp; Live Overlap Warnings</h2>
            <span class="hint" id="conflictsSummaryHint">
              Real gameplay conflicts appear in amber; intentional/contextual shares in blue
            </span>
          </div>
          <div id="overlapsList"></div>
        </div>
      </section>

      <section class="view-panel hidden" id="view-bindings">
        <section class="cards-grid" id="cardsGrid"></section>
        <section class="card" id="unboundCard">
          <div class="card-hdr">
            <h2>Available MCM Hotkeys (Click Bind to Assign)</h2>
            <span class="hint">Saves to Settings\\MCM\\Settings\\Keybinds.json</span>
          </div>
          <div class="cards-grid" id="unboundList"></div>
        </section>
      </section>
    </main>
  </div>

  <dialog id="savePresetDialog">
    <h3 style="margin:0 0 6px;">Save Current Setup as Preset</h3>
    <div class="hint">
      Creates a reusable snapshot in <code>user_presets.json</code> so you can switch or restore keybinds later.
    </div>
    <div class="field-grid">
      <label>Preset Name
        <input type="text" id="presetNameInput" placeholder="e.g., Combat + Controller Cozy" />
      </label>
      <label>Description (optional)
        <input type="text" id="presetDescInput" placeholder="Notes about this setup" />
      </label>
      <label>Bindings to Include
        <select id="presetScopeSelect">
          <option value="mods_only">All Mod &amp; MCM Hotkeys (keep Base ControlMap)</option>
          <option value="all">Everything (Mods + Base Fallout 4 Controls)</option>
        </select>
      </label>
    </div>
    <div id="presetErr" class="warn-box hidden" style="margin-top:10px;"></div>
    <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:14px;">
      <button class="btn-action" id="presetCancelBtn">Cancel</button>
      <button class="btn-action primary" id="presetSaveBtn">Save Preset</button>
    </div>
  </dialog>

  <dialog id="editDialog">
    <h3 id="dlgTitle" style="margin:0 0 6px;">Edit Keybind</h3>
    <div id="dlgDesc" class="hint"></div>
    <div class="capture-box" id="dlgCapture">Click here and press any key (or choose below)</div>
    <div id="dlgChoices" style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:10px;"></div>
    <div id="dlgConflict" class="warn-box hidden"></div>
    <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:12px;">
      <button class="btn-action" id="dlgUnbindBtn">Unbind</button>
      <button class="btn-action" id="dlgCancelBtn">Cancel</button>
      <button class="btn-action primary" id="dlgSaveBtn">Save to Settings</button>
    </div>
  </dialog>

  <dialog id="resolveDialog" style="max-width:760px;">
    <h3 id="resDlgTitle" style="margin:0 0 6px;">Auto-Resolve Keybind Conflicts</h3>
    <div id="resDlgDesc" class="hint">
      Review proposed conflict fixes below. Uncheck any row or pick a different free key before applying
      (Settings files are backed up automatically).
    </div>
    <div id="resDlgList" style="max-height:52vh;overflow-y:auto;margin-top:12px;display:grid;gap:8px;"></div>
    <div id="resDlgErr" class="warn-box hidden" style="margin-top:10px;"></div>
    <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:14px;">
      <button class="btn-action" id="resCancelBtn">Cancel</button>
      <button class="btn-action primary" id="resApplyBtn">Apply Selected &amp; Backup</button>
    </div>
  </dialog>

  <dialog id="pathsDialog">
    <h3 style="margin:0 0 6px;">Studio Paths &amp; Configuration</h3>
    <div class="hint">
      Configure Fallout 4 install folder, Mod Organizer 2 directory, profile, and override target mod.
    </div>
    <div class="field-grid">
      <label>Fallout 4 Game Folder
        <div style="display:flex;gap:6px;">
          <input type="text" id="cfgGameDir" style="flex:1;" />
          <button type="button" class="btn-action native-browse hidden"
            data-target="cfgGameDir">Browse...</button>
        </div>
      </label>
      <label>Mod Organizer 2 Folder
        <div style="display:flex;gap:6px;">
          <input type="text" id="cfgMo2Dir" style="flex:1;" />
          <button type="button" class="btn-action native-browse hidden"
            data-target="cfgMo2Dir">Browse...</button>
        </div>
      </label>
      <label>MO2 Profile
        <input type="text" id="cfgProfile" />
      </label>
      <label>Target Override Mod (e.g., Settings or Overwrite)
        <input type="text" id="cfgSettingsMod" />
      </label>
      <label>Diagnostic Log File
        <div style="display:flex;gap:6px;">
          <input type="text" id="cfgLogFile" readonly style="flex:1;opacity:0.85;" />
          <button type="button" class="btn-action" id="openLogsBtn">Open Logs</button>
        </div>
      </label>
    </div>
    <div id="cfgErr" class="warn-box hidden" style="margin-top:10px;"></div>
    <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:14px;">
      <button class="btn-action" id="cfgCancelBtn">Cancel</button>
      <button class="btn-action primary" id="cfgSaveBtn">Save &amp; Rescan</button>
    </div>
  </dialog>

  <div class="toast" id="toast"></div>

  <script>
    const LIVE_MODE = {live_flag};
    let PAYLOAD = {data_json};

    const KB_MAIN_ROWS = [
      [
        ["Esc",1], ["F1",1], ["F2",1], ["F3",1], ["F4",1], ["F5",1], ["F6",1],
        ["F7",1], ["F8",1], ["F9",1], ["F10",1], ["F11",1], ["F12",1]
      ],
      [
        ["`",1], ["1",1], ["2",1], ["3",1], ["4",1], ["5",1], ["6",1],
        ["7",1], ["8",1], ["9",1], ["0",1], ["-",1], ["=",1], ["Backspace",2]
      ],
      [
        ["Tab",1.5], ["Q",1], ["W",1], ["E",1], ["R",1], ["T",1], ["Y",1],
        ["U",1], ["I",1], ["O",1], ["P",1], ["[",1], ["]",1], ["\\\\",1.5]
      ],
      [
        ["CapsLock",1.75], ["A",1], ["S",1], ["D",1], ["F",1], ["G",1], ["H",1],
        ["J",1], ["K",1], ["L",1], [";",1], ["'",1], ["Enter",2.25]
      ],
      [
        ["LShift",2.25], ["Z",1], ["X",1], ["C",1], ["V",1], ["B",1], ["N",1],
        ["M",1], [",",1], [".",1], ["/",1], ["RShift",2.75]
      ],
      [["LCtrl",1.25], ["Win",1.25], ["LAlt",1.25], ["Space",6.2], ["RAlt",1.25], ["RCtrl",1.5]]
    ];
    const KB_NAV_ROWS = [
      [["PrtSc",1], ["ScrLk",1], ["Pause",1]],
      [["Insert",1], ["Home",1], ["PgUp",1]],
      [["Delete",1], ["End",1], ["PgDn",1]],
      [["",1], ["Up",1], ["",1]],
      [["Left",1], ["Down",1], ["Right",1]]
    ];
    const KB_NUM_ROWS = [
      [["NumLk",1], ["Num /",1], ["Num *",1], ["Num -",1]],
      [["Num 7",1], ["Num 8",1], ["Num 9",1], ["Num +",1]],
      [["Num 4",1], ["Num 5",1], ["Num 6",1]],
      [["Num 1",1], ["Num 2",1], ["Num 3",1], ["NumEnt",1]],
      [["Num 0",2], ["Num .",1]]
    ];

    let activeView = "layout";
    let activeFilter = "all";
    let overlapFilter = "all";
    let pinnedKey = null;
    let editingSpec = null;
    let pendingValue = "";
    let gameModeActive = false;
    let gameRunningNow = false;
    let gameProcessName = "";
    let gameModeDismissedForRun = false;
    let liveAutoFollow = localStorage.getItem("fo4ks_live_autofollow") !== "0";
    let selectedContextName = "MainGameplay";
    let livePipeState = {{ connected: false, state: null }};
    let padProfileMode = localStorage.getItem("fo4ks_pad_mode") || "auto";
    if (!["auto", "xbox", "playstation", "steam"].includes(padProfileMode)) padProfileMode = "auto";
    let detectedCtrl = PAYLOAD.controller || {{ detectedType: null, detectedName: "None detected" }};
    let browserPadType = null;
    let browserPadName = "";

    const CONTROLLER_PROFILES = {{
      xbox: {{
        title: "Xbox Controller Layout",
        shortName: "Xbox",
        labels: {{
          A: "A", B: "B", X: "X", Y: "Y",
          LB: "LB", RB: "RB", LT: "LT", RT: "RT",
          L3: "L3", R3: "R3", View: "View", Menu: "Menu",
          "D-Pad Up": "D-Pad Up", "D-Pad Down": "D-Pad Down",
          "D-Pad Left": "D-Pad Left", "D-Pad Right": "D-Pad Right",
          "View + LB + RB": "View + LB + RB",
        }},
        slotTitles: {{
          "D-Pad Up": "D-Pad (All)",
        }},
      }},
      playstation: {{
        title: "PlayStation Controller Layout",
        shortName: "PlayStation",
        labels: {{
          A: "✕ Cross", B: "○ Circle", X: "□ Square", Y: "△ Triangle",
          LB: "L1", RB: "R1", LT: "L2", RT: "R2",
          L3: "L3", R3: "R3", View: "Create / Touch", Menu: "Options",
          "D-Pad Up": "D-Pad Up", "D-Pad Down": "D-Pad Down",
          "D-Pad Left": "D-Pad Left", "D-Pad Right": "D-Pad Right",
          "View + LB + RB": "Create + L1 + R1",
        }},
        slotTitles: {{
          LT: "L2", LB: "L1", RT: "R2", RB: "R1",
          A: "✕ Cross", B: "○ Circle", X: "□ Square", Y: "△ Triangle",
          View: "Create / Touch", Menu: "Options",
          "D-Pad Up": "D-Pad (All)",
          "View + LB + RB": "Create + L1 + R1",
        }},
      }},
      steam: {{
        title: "Steam Controller Layout",
        shortName: "Steam Controller",
        labels: {{
          A: "A", B: "B", X: "X", Y: "Y",
          LB: "LB", RB: "RB", LT: "LT (Pull)", RT: "RT (Pull)",
          L3: "L-Stick Click", R3: "R-Pad Click (R3)", View: "< Back", Menu: "> Start",
          "D-Pad Up": "Left Pad (Up)", "D-Pad Down": "Left Pad (Down)",
          "D-Pad Left": "Left Pad (Left)", "D-Pad Right": "Left Pad (Right)",
          "View + LB + RB": "< + LB + RB",
        }},
        slotTitles: {{
          LT: "Left Trigger", LB: "Left Bumper", RT: "Right Trigger", RB: "Right Bumper",
          L3: "Analog Stick Click", R3: "Right Pad Click",
          View: "< Back", Menu: "> Start",
          "D-Pad Up": "Left Trackpad (D-Pad)",
          "View + LB + RB": "< + LB + RB",
        }},
      }},
    }};

    function classifyBrowserGamepadId(idStr) {{
      const s = String(idStr || "").toLowerCase();
      if (/054c|sony|dualshock|dualsense|playstation|ps4|ps5|sixaxis/.test(s)) return "playstation";
      if (/28de|valve|steam controller|steam deck|neptune/.test(s)) return "steam";
      if (/045e|xbox|xinput/.test(s)) return "xbox";
      return null;
    }}

    function refreshBrowserGamepad() {{
      try {{
        const pads = navigator.getGamepads ? Array.from(navigator.getGamepads()).filter(Boolean) : [];
        if (!pads.length) {{
          browserPadType = null;
          browserPadName = "";
          return;
        }}
        const nonVirtual = pads.find(p => {{
          const t = classifyBrowserGamepadId(p.id);
          return t && t !== "xbox";
        }}) || pads[0];
        browserPadType = classifyBrowserGamepadId(nonVirtual.id);
        browserPadName = nonVirtual.id || "";
      }} catch (e) {{
        browserPadType = null;
      }}
    }}

    function activePadProfileKey() {{
      if (padProfileMode !== "auto") return padProfileMode;
      const hw = detectedCtrl?.detectedType;
      if (browserPadType && (!hw || hw === "xbox" || browserPadType !== "xbox")) {{
        if (browserPadType !== "xbox") return browserPadType;
      }}
      return hw || browserPadType || "xbox";
    }}

    function formatPadKey(key, profileKey = activePadProfileKey()) {{
      const prof = CONTROLLER_PROFILES[profileKey] || CONTROLLER_PROFILES.xbox;
      return prof.labels[key] || key;
    }}

    function padShortAct(slot, fallback) {{
      const hit = PAYLOAD.binds.find(b => b.device === "xbox" && b.keys.includes(slot));
      if (!hit) return fallback;
      const clean = hit.action.split("(")[0].split("/")[0].trim();
      return clean.length > 10 ? clean.slice(0, 9) + "…" : clean;
    }}

    function buildControllerSvg(profileKey) {{
      const lbAct = escH(padShortAct("LB", "VATS"));
      const rbAct = escH(padShortAct("RB", "Bash"));
      const ltAct = escH(padShortAct("LT", "Aim"));
      const rtAct = escH(padShortAct("RT", "Fire"));
      const defs = `<defs><linearGradient id="padBody" x1="0" y1="0" x2="0" y2="1">`
        + `<stop offset="0%" style="stop-color:var(--pad-grad-1)"/>`
        + `<stop offset="100%" style="stop-color:var(--pad-grad-2)"/>`
        + `</linearGradient></defs>`;
      function bumperHeader(lbLbl, rbLbl, ltLbl, rtLbl) {{
        return `<rect x="40" y="18" width="60" height="16" rx="7"
            fill="var(--pad-btn)" stroke="var(--accent)" stroke-width="1.5"/>
          <text x="70" y="29" text-anchor="middle" fill="var(--accent)"
            font-size="8.5" font-weight="700">${{lbLbl}} · ${{lbAct}}</text>
          <rect x="180" y="18" width="60" height="16" rx="7"
            fill="var(--pad-btn)" stroke="var(--blue)" stroke-width="1.5"/>
          <text x="210" y="29" text-anchor="middle" fill="var(--blue)"
            font-size="8.5" font-weight="700">${{rbLbl}} · ${{rbAct}}</text>
          <text x="70" y="12" text-anchor="middle" fill="var(--muted)" font-size="8">${{ltLbl}}: ${{ltAct}}</text>
          <text x="210" y="12" text-anchor="middle" fill="var(--muted)" font-size="8">${{rtLbl}}: ${{rtAct}}</text>`;
      }}

      if (profileKey === "playstation") {{
        return `<svg viewBox="0 0 280 200" width="280" height="200"
          style="width:100%;max-width:280px;height:auto;display:block;margin:0 auto;"
          aria-label="PlayStation Controller Diagram">${{defs}}
          ${{bumperHeader("L1", "R1", "L2", "R2")}}
          <path d="M50,36 C30,36 16,74 12,132 C9,166 26,184 44,178 C60,172 72,140
            94,136 L186,136 C208,140 220,172 236,178 C254,184 271,166 268,132
            C264,74 250,36 230,36 Z" fill="url(#padBody)" stroke="var(--pad-stroke)" stroke-width="2"/>
          <rect x="108" y="42" width="64" height="34" rx="6"
            fill="var(--pad-well)" stroke="var(--blue)" stroke-width="1.3"/>
          <text x="140" y="61" text-anchor="middle" fill="var(--muted)" font-size="7" font-weight="600">Touchpad</text>
          <rect x="92" y="46" width="11" height="16" rx="3"
            fill="var(--pad-well)" stroke="var(--purple)" stroke-width="1.2"/>
          <rect x="177" y="46" width="11" height="16" rx="3"
            fill="var(--pad-well)" stroke="var(--blue)" stroke-width="1.2"/>
          <text x="97" y="72" text-anchor="middle" fill="var(--purple)" font-size="6">Create</text>
          <text x="183" y="72" text-anchor="middle" fill="var(--blue)" font-size="6">Opts</text>
          <path d="M62,56 h12 v12 h12 v12 h-12 v12 h-12 v-12 h-12 v-12 h12 z"
            fill="var(--pad-well)" stroke="var(--accent)" stroke-width="1.4"/>
          <circle cx="104" cy="112" r="16" fill="var(--pad-well)" stroke="var(--teal)" stroke-width="1.6"/>
          <text x="104" y="115" text-anchor="middle" fill="var(--teal)" font-size="8" font-weight="700">L3</text>
          <circle cx="176" cy="112" r="16" fill="var(--pad-well)" stroke="var(--amber)" stroke-width="1.6"/>
          <text x="176" y="115" text-anchor="middle" fill="var(--amber)" font-size="8" font-weight="700">R3</text>
          <circle cx="140" cy="112" r="8" fill="var(--pad-well)" stroke="var(--blue)" stroke-width="1.2"/>
          <text x="140" y="115" text-anchor="middle" fill="var(--text)" font-size="6.5" font-weight="700">PS</text>
          <circle cx="212" cy="58" r="9.5" fill="var(--pad-btn)" stroke="var(--teal)" stroke-width="1.4"/>
          <text x="212" y="61" text-anchor="middle" fill="var(--teal)" font-size="8" font-weight="700">△</text>
          <circle cx="195" cy="74" r="9.5" fill="var(--pad-btn)" stroke="var(--purple)" stroke-width="1.4"/>
          <text x="195" y="77" text-anchor="middle" fill="var(--purple)" font-size="8" font-weight="700">□</text>
          <circle cx="229" cy="74" r="9.5" fill="var(--pad-btn)" stroke="var(--rose)" stroke-width="1.4"/>
          <text x="229" y="77" text-anchor="middle" fill="var(--rose)" font-size="8" font-weight="700">○</text>
          <circle cx="212" cy="90" r="9.5" fill="var(--pad-btn)" stroke="var(--blue)" stroke-width="1.4"/>
          <text x="212" y="93" text-anchor="middle" fill="var(--blue)" font-size="8" font-weight="700">✕</text>
          <text x="140" y="160" text-anchor="middle" fill="var(--purple)" font-size="7.8" font-weight="600">
            Create x2 = F4SE Menu · L3 + R3 = Slide</text>
          <text x="140" y="172" text-anchor="middle" fill="var(--muted)" font-size="7.5">D-Pad = Favorites Wheel</text>
        </svg>`;
      }}

      if (profileKey === "steam") {{
        return `<svg viewBox="0 0 280 200" width="280" height="200"
          style="width:100%;max-width:280px;height:auto;display:block;margin:0 auto;"
          aria-label="Steam Controller Diagram">${{defs}}
          ${{bumperHeader("LB", "RB", "LT", "RT")}}
          <path d="M46,36 C26,38 14,76 14,132 C14,168 30,184 48,176 C64,168 78,136
            100,132 L180,132 C202,136 216,168 232,176 C250,184 266,168 266,132
            C266,76 254,38 234,36 Z" fill="url(#padBody)" stroke="var(--blue)" stroke-width="1.8"/>
          <circle cx="64" cy="74" r="24" fill="var(--pad-well)" stroke="var(--accent)" stroke-width="1.6"/>
          <line x1="64" y1="54" x2="64" y2="94" stroke="var(--pad-stroke)" stroke-width="1.5"/>
          <line x1="44" y1="74" x2="84" y2="74" stroke="var(--pad-stroke)" stroke-width="1.5"/>
          <text x="64" y="77" text-anchor="middle" fill="var(--accent)" font-size="7.5" font-weight="700">L-Pad</text>
          <circle cx="216" cy="74" r="24" fill="var(--pad-well)" stroke="var(--amber)" stroke-width="1.6"/>
          <text x="216" y="72" text-anchor="middle" fill="var(--amber)" font-size="7.5" font-weight="700">R-Pad</text>
          <text x="216" y="82" text-anchor="middle" fill="var(--muted)" font-size="6.5">Click = R3</text>
          <circle cx="140" cy="64" r="10.5" fill="var(--pad-well)" stroke="var(--blue)" stroke-width="1.5"/>
          <text x="140" y="67" text-anchor="middle" fill="var(--text)" font-size="6.5" font-weight="700">Steam</text>
          <rect x="106" y="59" width="16" height="10" rx="4"
            fill="var(--pad-well)" stroke="var(--purple)" stroke-width="1.3"/>
          <text x="114" y="67" text-anchor="middle" fill="var(--purple)" font-size="7.5" font-weight="700">&lt;</text>
          <rect x="158" y="59" width="16" height="10" rx="4"
            fill="var(--pad-well)" stroke="var(--blue)" stroke-width="1.3"/>
          <text x="166" y="67" text-anchor="middle" fill="var(--blue)" font-size="7.5" font-weight="700">&gt;</text>
          <circle cx="98" cy="112" r="15" fill="var(--pad-well)" stroke="var(--teal)" stroke-width="1.5"/>
          <text x="98" y="115" text-anchor="middle" fill="var(--teal)" font-size="7.5" font-weight="700">L3</text>
          <circle cx="174" cy="96" r="7" fill="var(--pad-btn)" stroke="var(--amber)" stroke-width="1.2"/>
          <text x="174" y="98.5" text-anchor="middle" fill="var(--amber)" font-size="6.5" font-weight="700">Y</text>
          <circle cx="161" cy="108" r="7" fill="var(--pad-btn)" stroke="var(--blue)" stroke-width="1.2"/>
          <text x="161" y="110.5" text-anchor="middle" fill="var(--blue)" font-size="6.5" font-weight="700">X</text>
          <circle cx="187" cy="108" r="7" fill="var(--pad-btn)" stroke="var(--rose)" stroke-width="1.2"/>
          <text x="187" y="110.5" text-anchor="middle" fill="var(--rose)" font-size="6.5" font-weight="700">B</text>
          <circle cx="174" cy="120" r="7" fill="var(--pad-btn)" stroke="var(--accent)" stroke-width="1.2"/>
          <text x="174" y="122.5" text-anchor="middle" fill="var(--accent)" font-size="6.5" font-weight="700">A</text>
          <text x="140" y="158" text-anchor="middle" fill="var(--purple)" font-size="7.6" font-weight="600">
            L-Pad = Favorites · R-Pad = Look / R3</text>
          <text x="140" y="170" text-anchor="middle" fill="var(--muted)" font-size="7.2">
            Back Grips (LG / RG): Steam Input custom</text>
        </svg>`;
      }}

      return `<svg viewBox="0 0 280 200" width="280" height="200"
        style="width:100%;max-width:280px;height:auto;display:block;margin:0 auto;"
        aria-label="Xbox Controller Diagram">${{defs}}
        ${{bumperHeader("LB", "RB", "LT", "RT")}}
        <path d="M52,36 C32,36 16,74 12,130 C9,165 26,184 44,178 C62,172 72,140
          88,136 L192,136 C208,140 218,172 236,178 C254,184 271,165 268,130
          C264,74 248,36 228,36 Z" fill="url(#padBody)" stroke="var(--pad-stroke)" stroke-width="2"/>
        <circle cx="140" cy="58" r="11" fill="var(--pad-well)" stroke="var(--accent)" stroke-width="1.5"/>
        <text x="140" y="61" text-anchor="middle" fill="var(--text)" font-size="8" font-weight="700">X</text>
        <rect x="103" y="68" width="18" height="11" rx="4"
          fill="var(--pad-well)" stroke="var(--purple)" stroke-width="1.3"/>
        <text x="112" y="76" text-anchor="middle" fill="var(--purple)" font-size="6.5" font-weight="700">View</text>
        <rect x="159" y="68" width="18" height="11" rx="4"
          fill="var(--pad-well)" stroke="var(--blue)" stroke-width="1.3"/>
        <text x="168" y="76" text-anchor="middle" fill="var(--blue)" font-size="6.5" font-weight="700">Menu</text>
        <circle cx="72" cy="76" r="18" fill="var(--pad-well)" stroke="var(--teal)" stroke-width="1.6"/>
        <text x="72" y="79" text-anchor="middle" fill="var(--teal)" font-size="8" font-weight="700">L3</text>
        <path d="M98,98 h12 v12 h12 v12 h-12 v12 h-12 v-12 h-12 v-12 h12 z"
          fill="var(--pad-well)" stroke="var(--accent)" stroke-width="1.5"/>
        <text x="104" y="119" text-anchor="middle" fill="var(--accent)" font-size="7" font-weight="700">Wheel</text>
        <circle cx="174" cy="112" r="18" fill="var(--pad-well)" stroke="var(--amber)" stroke-width="1.6"/>
        <text x="174" y="115" text-anchor="middle" fill="var(--amber)" font-size="8" font-weight="700">R3</text>
        <circle cx="212" cy="60" r="9.5" fill="var(--pad-btn)" stroke="var(--amber)" stroke-width="1.4"/>
        <text x="212" y="63" text-anchor="middle" fill="var(--amber)" font-size="8" font-weight="700">Y</text>
        <circle cx="195" cy="76" r="9.5" fill="var(--pad-btn)" stroke="var(--blue)" stroke-width="1.4"/>
        <text x="195" y="79" text-anchor="middle" fill="var(--blue)" font-size="8" font-weight="700">X</text>
        <circle cx="229" cy="76" r="9.5" fill="var(--pad-btn)" stroke="var(--rose)" stroke-width="1.4"/>
        <text x="229" y="79" text-anchor="middle" fill="var(--rose)" font-size="8" font-weight="700">B</text>
        <circle cx="212" cy="92" r="9.5" fill="var(--pad-btn)" stroke="var(--accent)" stroke-width="1.4"/>
        <text x="212" y="95" text-anchor="middle" fill="var(--accent)" font-size="8" font-weight="700">A</text>
        <text x="140" y="160" text-anchor="middle" fill="var(--purple)" font-size="8" font-weight="600">
          View x2 = F4SE Menu · Sprint + R3 = Slide</text>
        <text x="140" y="172" text-anchor="middle" fill="var(--muted)" font-size="7.5">D-Pad = Favorites Wheel</text>
      </svg>`;
    }}

    const VIEW_TITLES = {{
      layout: "Controller & Keyboard Layout",
      presets: "Load-Order Suggestions & User Presets",
      conflicts: "Conflicts & Overlap Resolver",
      bindings: "Mod Bindings & Unbound MCM Hotkeys",
    }};

    function setActiveView(viewName) {{
      if (!VIEW_TITLES[viewName]) viewName = "layout";
      activeView = viewName;
      document.querySelectorAll(".nav-item[data-view]").forEach(btn => {{
        btn.classList.toggle("active", btn.dataset.view === viewName);
      }});
      Object.keys(VIEW_TITLES).forEach(v => {{
        const panel = document.getElementById(`view-${{v}}`);
        if (panel) panel.classList.toggle("hidden", v !== viewName);
        const ctx = document.querySelector(`.ctx-toolbar [data-ctx="${{v}}"]`);
        if (ctx) ctx.classList.toggle("hidden", v !== viewName);
      }});
      document.getElementById("viewHeading").textContent = gameModeActive
        ? `Game Mode — ${{gameProcessName || "Controller & Keyboard"}}`
        : VIEW_TITLES[viewName];
    }}

    function setGameMode(enabled, manual = false) {{
      gameModeActive = !!enabled;
      document.body.classList.toggle("game-mode", gameModeActive);
      const gmBtn = document.getElementById("gameModeBtn");
      const exitBtn = document.getElementById("gmExitBtn");
      const pinBtn = document.getElementById("gmPinTopBtn");
      if (gmBtn) gmBtn.classList.toggle("active", gameModeActive);
      if (exitBtn) exitBtn.classList.toggle("hidden", !gameModeActive);
      if (pinBtn) pinBtn.classList.toggle("hidden", !gameModeActive || !window.pywebview?.api?.setOnTop);
      if (gameModeActive) {{
        setActiveView("layout");
      }} else {{
        if (manual && gameRunningNow) gameModeDismissedForRun = true;
        if (pinBtn && pinBtn.classList.contains("active")) {{
          pinBtn.classList.remove("active");
          if (window.pywebview?.api?.setOnTop) {{
            window.pywebview.api.setOnTop(false);
          }}
        }}
        setActiveView(activeView);
      }}
    }}

    function escH(s) {{
      return String(s)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }}

    function showToast(msg) {{
      const t = document.getElementById("toast");
      t.textContent = msg;
      t.style.display = "block";
      clearTimeout(t._timer);
      t._timer = setTimeout(() => {{ t.style.display = "none"; }}, 3600);
    }}

    function keyFromEvent(e) {{
      if (e.code?.startsWith("Numpad")) {{
        const map = {{
          NumpadDivide: "Num /", NumpadMultiply: "Num *", NumpadSubtract: "Num -",
          NumpadAdd: "Num +", NumpadDecimal: "Num .", NumpadEnter: "Enter"
        }};
        if (map[e.code]) return map[e.code];
        const m = e.code.match(/^Numpad(\\d)$/);
        if (m) return "Num " + m[1];
      }}
      const special = {{
        Escape: "Esc", Tab: "Tab", Backspace: "Backspace", Enter: "Enter", Space: "Space",
        CapsLock: "CapsLock", Insert: "Insert", Delete: "Delete", Home: "Home", End: "End",
        PageUp: "PgUp", PageDown: "PgDn", ArrowUp: "Up", ArrowDown: "Down",
        ArrowLeft: "Left", ArrowRight: "Right", Backquote: "`", Minus: "-", Equal: "=",
        BracketLeft: "[", BracketRight: "]", Backslash: "\\\\", Semicolon: ";", Quote: "'",
        Comma: ",", Period: ".", Slash: "/", Pause: "Pause", ScrollLock: "ScrLk",
        ControlRight: "RCtrl", ControlLeft: "LCtrl", ShiftLeft: "LShift", ShiftRight: "RShift",
        AltLeft: "LAlt", AltRight: "RAlt"
      }};
      if (special[e.code]) return special[e.code];
      if (/^F\\d{{1,2}}$/.test(e.code)) return e.code;
      if (/^Key([A-Z])$/.test(e.code)) return e.code.slice(3);
      if (/^Digit(\\d)$/.test(e.code)) return e.code.slice(5);
      return e.key.length === 1 ? e.key.toUpperCase() : e.key;
    }}

    function catClass(cat) {{
      if (cat === "Combat & Guns") return "cat-combat";
      if (cat === "UI & Menus") return "cat-ui";
      if (cat === "Settlement & Workshop") return "cat-workshop";
      if (cat === "MCM Custom Hotkeys") return "cat-mcm";
      if (cat === "Auto-Discovered Hotkeys") return "cat-auto";
      if (cat === "Scenes & Utility" || cat === "Utility") return "cat-scene";
      return "cat-base";
    }}

    function priorityCategory(list) {{
      const order = [
        "Combat & Guns", "MCM Custom Hotkeys", "Auto-Discovered Hotkeys",
        "UI & Menus", "Scenes & Utility", "Settlement & Workshop",
        "Base & Movement", "Camera & Movement"
      ];
      for (const c of order) if (list.some(b => b.category === c)) return c;
      return list[0]?.category || "";
    }}

    function updateHeaderBadges() {{
      document.getElementById("statSummary").textContent = `${{PAYLOAD.enabled_count}} active mods`;
      const warnCount = (PAYLOAD.overlaps || []).filter(o => o.severity === "warn").length;
      const totalOv = (PAYLOAD.overlaps || []).length;
      const presetCnt = (PAYLOAD.presets || []).length;
      const bindsCnt = (PAYLOAD.binds || []).length;

      const sbMeta = document.getElementById("sbMetaStats");
      if (sbMeta) sbMeta.textContent = `${{PAYLOAD.enabled_count}} mods · ${{bindsCnt}} binds`;
      const navPresets = document.getElementById("navPresetsCount");
      if (navPresets) navPresets.textContent = String(presetCnt);
      const navConflicts = document.getElementById("navConflictsCount");
      if (navConflicts) {{
        navConflicts.textContent = warnCount ? `${{warnCount}}!` : String(totalOv);
        navConflicts.classList.toggle("warn", warnCount > 0);
      }}
      const navBinds = document.getElementById("navBindsCount");
      if (navBinds) navBinds.textContent = String(bindsCnt);

      const topBtn = document.getElementById("autoResolveBtn");
      const cardBtn = document.getElementById("overlapsResolveBtn");
      if (topBtn) {{
        topBtn.textContent = warnCount ? `Auto-Resolve (${{warnCount}})` : "0 Conflicts";
        topBtn.classList.toggle("hidden", !LIVE_MODE || warnCount === 0);
      }}
      if (cardBtn) {{
        cardBtn.classList.toggle("hidden", !LIVE_MODE || warnCount === 0);
      }}
      const gmLive = document.getElementById("gameLiveBadge");
      if (gmLive) {{
        gmLive.textContent = gameProcessName ? `${{gameProcessName}} Active` : "Game Active";
        gmLive.classList.toggle("hidden", !gameRunningNow);
      }}
    }}

    function presetCardHtml(p, isUser) {{
      const delBtn = (LIVE_MODE && isUser)
        ? `<button class="btn-action small danger" onclick="deleteUserPreset('${{escH(p.id)}}')">Delete</button>`
        : "";
      const badge = isUser
        ? `<span class="badge blue">Saved Preset</span>`
        : `<span class="badge">Suggested</span>`;
      const changes = p.changes || [];
      const previewItems = changes.slice(0, 8).map(c => `<li>${{escH(c.label)}}</li>`).join("");
      const extraCount = changes.length > 8
        ? `<div class="hint" style="margin-top:4px;">+ ${{changes.length - 8}} more bindings</div>`
        : "";
      return `
        <div class="preset-card">
          <div>
            <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;">
              <div style="font-weight:700;font-size:0.9rem;color:var(--accent);">${{escH(p.name)}}</div>
              ${{badge}}
            </div>
            <div class="hint" style="margin-top:4px;">${{escH(p.desc || "")}}</div>
            <ul>${{previewItems}}</ul>
            ${{extraCount}}
          </div>
          <div style="display:flex;gap:8px;align-items:center;justify-content:space-between;">
            ${{LIVE_MODE
              ? `<button class="btn-action primary" onclick="applyPreset('${{escH(p.id)}}')">Apply Preset</button>`
              : `<span class="hint">Launch app to apply</span>`}}
            ${{delBtn}}
          </div>
        </div>
      `;
    }}

    function renderPresets() {{
      const freeAll = (PAYLOAD.free_keys?.free_everywhere || [])
        .map(k => `<span class="kbd-pill">${{escH(k)}}</span>`)
        .join(" ");
      const freeHtml = `Free everywhere: ${{freeAll || "None (using modifiers)"}}`;
      const hint = document.getElementById("freeKeysHint");
      if (hint) hint.innerHTML = freeHtml;
      const layoutHint = document.getElementById("freeKeysLayoutHint");
      if (layoutHint) layoutHint.innerHTML = freeHtml;

      const suggested = PAYLOAD.suggested_presets || (PAYLOAD.presets || []).filter(p => p.source !== "user");
      const userList = PAYLOAD.user_presets || (PAYLOAD.presets || []).filter(p => p.source === "user");

      const sugGrid = document.getElementById("suggestedPresetsGrid");
      if (sugGrid) {{
        sugGrid.innerHTML = suggested.length
          ? suggested.map(p => presetCardHtml(p, false)).join("")
          : `<div class="warn-box ok">Load order looks clean—no urgent startup adjustments needed.</div>`;
      }}

      const usrGrid = document.getElementById("userPresetsGrid");
      if (usrGrid) {{
        usrGrid.innerHTML = userList.length
          ? userList.map(p => presetCardHtml(p, true)).join("")
          : `<div class="hint">No custom presets saved yet. Click `
            + `<strong>+ Save Current as Preset</strong> above to snapshot your current keybinds.</div>`;
      }}
    }}

    function keyMatchesBind(lbl, b) {{
      if (b.keys.includes(lbl)) return true;
      if (lbl === "LAlt" && b.keys.includes("Alt")) return true;
      if (lbl === "LCtrl" && b.keys.includes("Ctrl")) return true;
      if (lbl === "LShift" && b.keys.includes("Shift")) return true;
      return false;
    }}

    function renderKeyboard() {{
      const board = document.getElementById("kbBoard");
      const wrap = document.createElement("div");
      wrap.className = "kb-main-and-nav";

      function makeBlock(rows) {{
        const block = document.createElement("div");
        block.className = "kb-block";
        rows.forEach(row => {{
          const rEl = document.createElement("div");
          rEl.className = "kb-row";
          row.forEach(([lbl, w]) => {{
            const kEl = document.createElement("div");
            if (!lbl) {{ kEl.className = "k spacer"; rEl.appendChild(kEl); return; }}
            const matches = PAYLOAD.binds.filter(b => b.device !== "xbox" && keyMatchesBind(lbl, b));
            const cls = ["k"];
            if (w === 1.25) cls.push("w125");
            else if (w === 1.5) cls.push("w15");
            else if (w === 1.75) cls.push("w175");
            else if (w === 2) cls.push("w2");
            else if (w === 2.25) cls.push("w225");
            else if (w === 2.75) cls.push("w275");
            else if (w === 6.2) cls.push("w6");
            if (matches.length) cls.push(catClass(priorityCategory(matches)));
            if (matches.length > 1) cls.push("multi");
            if (pinnedKey && pinnedKey.key === lbl) cls.push("selected");
            kEl.className = cls.join(" ");
            const shortAct = matches.length
              ? matches[0].action.split("(")[0].split(":")[0].trim()
              : "";
            kEl.innerHTML = `<span class="klbl">${{escH(lbl)}}</span>`
              + `<span class="ksub">${{escH(shortAct)}}</span>`;
            kEl.title = matches.length
              ? matches.map(m => `${{m.mod}}: ${{m.action}}`).join("\\n")
              : `${{lbl}} (Free)`;
            kEl.onclick = () => selectKey(lbl, "kb");
            rEl.appendChild(kEl);
          }});
          block.appendChild(rEl);
        }});
        return block;
      }}

      wrap.appendChild(makeBlock(KB_MAIN_ROWS));
      wrap.appendChild(makeBlock(KB_NAV_ROWS));
      wrap.appendChild(makeBlock(KB_NUM_ROWS));
      board.innerHTML = "";
      board.appendChild(wrap);

      const ms = document.getElementById("mouseStrip");
      ms.innerHTML = "";
      ["Left Click", "Right Click", "Middle Mouse", "Mouse 4", "Mouse 5"].forEach(mk => {{
        const list = PAYLOAD.binds.filter(b => b.keys.includes(mk));
        const div = document.createElement("div");
        div.className = "pad-slot " + (list.some(x => x.category === "Combat & Guns") ? "modded" : "");
        if (pinnedKey && pinnedKey.key === mk) div.classList.add("selected");
        div.innerHTML = `<div class="pad-btn-name"><span>${{escH(mk)}}</span>`
          + `<span>${{escH(list[0]?.mod || "Free")}}</span></div>
          <div class="pad-act">${{escH(list.length ? list.map(x => x.action).join(" · ") : "Unbound")}}</div>`;
        div.onclick = () => selectKey(mk, "mouse");
        ms.appendChild(div);
      }});
    }}

    function renderControllerPanel() {{
      refreshBrowserGamepad();
      const profileKey = activePadProfileKey();
      const prof = CONTROLLER_PROFILES[profileKey] || CONTROLLER_PROFILES.xbox;

      const titleEl = document.getElementById("padLayoutTitle");
      if (titleEl) titleEl.textContent = prof.title;

      const badgeEl = document.getElementById("padDetectBadge");
      if (badgeEl) {{
        const hwName = browserPadName || detectedCtrl?.detectedName || "None detected";
        if (padProfileMode === "auto") {{
          badgeEl.textContent = detectedCtrl?.detectedType || browserPadType
            ? `Detected: ${{hwName}}`
            : "No Pad (Default: Xbox)";
        }} else {{
          badgeEl.textContent = `Preview: ${{prof.shortName}}`;
        }}
      }}

      document.querySelectorAll("#padProfilePills .btn-pill[data-padmode]").forEach(btn => {{
        btn.classList.toggle("active", btn.dataset.padmode === padProfileMode);
      }});

      const svgWrap = document.getElementById("controllerSvgWrap");
      if (svgWrap) svgWrap.innerHTML = buildControllerSvg(profileKey);

      const leftSlots = ["LT", "LB", "L3", "D-Pad Up", "View", "View + LB + RB"];
      const rightSlots = ["RT", "RB", "A", "B", "X", "Y", "R3", "Menu"];
      function buildCol(elId, slots) {{
        const col = document.getElementById(elId);
        col.innerHTML = "";
        slots.forEach(slot => {{
          const list = slot === "View + LB + RB"
            ? PAYLOAD.binds.filter(b => b.device === "xbox" && b.keys.length === 3 && b.keys.includes("View"))
            : PAYLOAD.binds.filter(b => b.device === "xbox" && b.keys.includes(slot));
          const div = document.createElement("div");
          const isModded = list.some(b => !b.mod.startsWith("Fallout 4 Base"));
          div.className = "pad-slot" + (slot.includes("+") ? " combo" : (isModded ? " modded" : ""));
          if (pinnedKey && pinnedKey.key === slot) div.classList.add("selected");
          div.title = list.map(x => `${{x.mod}}: ${{x.action}}`).join("\\n");
          const slotLabel = prof.slotTitles[slot] || formatPadKey(slot, profileKey);
          const modLabel = list.length > 1 ? list.length + " binds" : escH(list[0]?.mod || "");
          div.innerHTML = `<div class="pad-btn-name"><span>${{escH(slotLabel)}}</span>`
            + `<span>${{modLabel}}</span></div>
            <div class="pad-act">${{escH(list.map(x => x.action).join(" · "))}}</div>`;
          div.onclick = () => selectKey(slot, "xbox");
          col.appendChild(div);
        }});
      }}
      buildCol("xboxLeftCol", leftSlots);
      buildCol("xboxRightCol", rightSlots);
    }}

    function selectKey(key, device) {{
      pinnedKey = (pinnedKey && pinnedKey.key === key && pinnedKey.device === device) ? null : {{ key, device }};
      renderAll();
    }}

    function renderInspector() {{
      const insp = document.getElementById("keyInspector");
      if (!pinnedKey) {{
        insp.innerHTML = "Click any Controller slot or Keyboard/Mouse key above to inspect &amp; edit bindings.";
        return;
      }}
      const list = PAYLOAD.binds.filter(b => keyMatchesBind(pinnedKey.key, b));
      const dispKey = pinnedKey.device === "xbox" ? formatPadKey(pinnedKey.key) : pinnedKey.key;
      if (!list.length) {{
        insp.innerHTML = `<strong>${{escH(dispKey)}}</strong>: Completely FREE (no active bindings detected).`;
        return;
      }}
      insp.innerHTML = `<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:6px;">
        <strong>Pinned: ${{escH(dispKey)}} (${{list.length}} bind${{list.length === 1 ? "" : "s"}})</strong>
        <button class="btn-action small" onclick="pinnedKey=null;renderAll();">Clear Pin</button>
      </div>` + list.map(b => {{
        const editCall = (LIVE_MODE && b.edit)
          ? `openEditModal(${{JSON.stringify(b.mod)}}, ${{JSON.stringify(b.action)}}, `
            + `${{JSON.stringify(b.edit)}})`
          : "";
        const editBtn = editCall
          ? `<button class="btn-action small primary" onclick='${{editCall}}'>Edit</button>`
          : "";
        const devCls = b.device === "xbox" ? "xbox" : "";
        const noteHtml = b.note ? ` <span class="hint">(${{escH(b.note)}})</span>` : "";
        return `<div class="bind-row">
          <div><span class="kbd-pill ${{devCls}}">${{escH(b.mod)}}</span> `
          + `<strong>${{escH(b.action)}}</strong>${{noteHtml}}</div>
          ${{editBtn}}
        </div>`;
      }}).join("");
    }}

    function renderOverlaps(cq) {{
      const wrap = document.getElementById("overlapsList");
      const list = (PAYLOAD.overlaps || []).filter(o => {{
        if (overlapFilter !== "all" && o.severity !== overlapFilter) return false;
        if (cq && !JSON.stringify(o).toLowerCase().includes(cq)) return false;
        return true;
      }});
      if (!list.length) {{
        wrap.innerHTML = `<div class="warn-box ok">No matching overlaps under current filter.</div>`;
        return;
      }}
      wrap.innerHTML = list.map(o => {{
        const fixCall = `openResolveDialog(${{JSON.stringify(o.id || ("kb:" + o.key))}})`;
        const fixBtn = (LIVE_MODE && o.severity === "warn")
          ? `<button class="btn-action small primary" onclick='${{fixCall}}'>Fix...</button>`
          : "";
        const rowStyle = "display:flex;justify-content:space-between;align-items:flex-start;gap:12px;";
        const dispKey = o.device === "xbox" ? formatPadKey(o.key) : o.key;
        const devTitle = o.device === "xbox"
          ? CONTROLLER_PROFILES[activePadProfileKey()]?.shortName || "CONTROLLER"
          : o.device.toUpperCase();
        return `<div class="warn-box ${{escH(o.severity)}}" style="${{rowStyle}}">
          <div>
            <strong>${{escH(dispKey)}}</strong> (${{escH(devTitle)}}): ${{escH(o.mods.join(" · "))}}
            <div class="hint" style="margin-top:3px;">${{escH(o.note)}}</div>
          </div>
          ${{fixBtn}}
        </div>`;
      }}).join("");
    }}

    function renderCards(q) {{
      const grid = document.getElementById("cardsGrid");
      const unboundCard = document.getElementById("unboundCard");
      const unboundList = document.getElementById("unboundList");

      const showOnlyUnbound = activeFilter === "unbound_only";
      const filtered = showOnlyUnbound ? [] : PAYLOAD.binds.filter(b => {{
        if (activeFilter === "xbox" && b.device !== "xbox") return false;
        if (activeFilter !== "all" && activeFilter !== "xbox" && b.category !== activeFilter) return false;
        if (q) {{
          const hay = (
            b.mod + " " + b.category + " " + b.action + " " + b.note + " " + b.keys.join(" ")
          ).toLowerCase();
          if (!hay.includes(q)) return false;
        }}
        return true;
      }});

      const groups = {{}};
      filtered.forEach(b => {{ (groups[b.mod] = groups[b.mod] || []).push(b); }});

      grid.innerHTML = showOnlyUnbound ? "" : Object.entries(groups).map(([modName, items]) => `
        <div class="card">
          <div class="card-hdr"><h2>${{escH(modName)}}</h2><span class="hint">${{escH(items[0].category)}}</span></div>
          ${{items.map(b => {{
            const editCall = (LIVE_MODE && b.edit)
              ? `openEditModal(${{JSON.stringify(b.mod)}}, `
                + `${{JSON.stringify(b.action)}}, ${{JSON.stringify(b.edit)}})`
              : "";
            const editBtn = editCall
              ? `<button class="btn-action small" onclick='${{editCall}}'>Edit</button>`
              : "";
            const noteHtml = b.note ? `<div class="hint">${{escH(b.note)}}</div>` : "";
            const keyPills = b.keys.map(k => {{
              const devCls = b.device === "xbox" ? "xbox" : "";
              const label = b.device === "xbox" ? formatPadKey(k) : k;
              return `<span class="kbd-pill ${{devCls}}">${{escH(label)}}</span>`;
            }}).join(" ");
            return `<div class="bind-row">
              <div><div>${{escH(b.action)}}</div>${{noteHtml}}</div>
              <div style="display:flex;align-items:center;gap:6px;flex-shrink:0;">
                ${{keyPills}}
                ${{editBtn}}
              </div>
            </div>`;
          }}).join("")}}
        </div>
      `).join("");

      const ub = (PAYLOAD.unbound_mcm || []).filter(
        u => !q || JSON.stringify(u).toLowerCase().includes(q)
      );
      const showUnbound = (
        activeFilter === "all"
        || activeFilter === "unbound_only"
        || activeFilter === "UI & Menus"
        || activeFilter === "MCM Custom Hotkeys"
      );
      if (showUnbound && ub.length) {{
        unboundCard.classList.remove("hidden");
        const uGroups = {{}};
        ub.forEach(u => {{ (uGroups[u.mod] = uGroups[u.mod] || []).push(u); }});
        unboundList.innerHTML = Object.entries(uGroups).map(([m, list]) => `
          <div class="card" style="background:var(--panel-2);">
            <div class="card-hdr"><h2>${{escH(m)}}</h2><span class="hint">${{list.length}} unbound</span></div>
            ${{list.map(x => {{
              const bindCall = `openEditModal(${{JSON.stringify(x.mod)}}, `
                + `${{JSON.stringify(x.desc)}}, ${{JSON.stringify(x.edit)}})`;
              const editBtn = LIVE_MODE
                ? `<button class="btn-action small primary" onclick='${{bindCall}}'>Bind</button>`
                : "";
              return `<div class="bind-row"><span>${{escH(x.desc)}}</span>`
                + `<div style="display:flex;gap:6px;align-items:center;">`
                + `<span class="kbd-pill">Unbound</span>${{editBtn}}</div></div>`;
            }}).join("")}}
          </div>
        `).join("");
      }} else {{
        unboundCard.classList.add("hidden");
      }}
    }}

    function updateConflictPreview(val) {{
      const box = document.getElementById("dlgConflict");
      if (!val || val === "Unbound") {{ box.classList.add("hidden"); return; }}
      const hits = PAYLOAD.binds.filter(b => keyMatchesBind(val, b) && (!editingSpec || b.edit?.id !== editingSpec.id));
      if (!hits.length) {{
        box.className = "warn-box ok";
        box.textContent = `'${{val}}' is completely FREE.`;
        box.classList.remove("hidden");
      }} else {{
        box.className = "warn-box";
        box.textContent = `Shares '${{val}}' with: ` + hits.map(h => `${{h.mod}} (${{h.action}})`).join(", ");
        box.classList.remove("hidden");
      }}
    }}

    window.openEditModal = function(modName, actionDesc, spec) {{
      editingSpec = spec;
      pendingValue = spec.value || "";
      document.getElementById("dlgTitle").textContent = `${{modName}} — Rebind`;
      document.getElementById("dlgDesc").textContent = actionDesc;
      const cap = document.getElementById("dlgCapture");
      const isPadSpec = spec.kind === "ttp_pad" || spec.kind === "ini_xinput";
      const dispCur = isPadSpec ? formatPadKey(pendingValue) : pendingValue;
      cap.textContent = `Current: ${{dispCur}} — Press a key or mouse button (Mouse 4/5 supported)...`;
      const choices = document.getElementById("dlgChoices");
      if (spec.choices) {{
        choices.innerHTML = spec.choices.map(c => {{
          const lbl = isPadSpec ? formatPadKey(c) : c;
          return `<button class="btn-pill" onclick="setCaptured('${{escH(c)}}')">${{escH(lbl)}}</button>`;
        }}).join("");
      }} else {{
        const freeSlice = (PAYLOAD.free_keys?.free_everywhere || []).slice(0, 8);
        choices.innerHTML = freeSlice.map(c =>
          `<button class="btn-pill" onclick="setCaptured('${{escH(c)}}')">Free: ${{escH(c)}}</button>`
        ).join("");
      }}
      updateConflictPreview(pendingValue);
      document.getElementById("editDialog").showModal();
    }};

    window.setCaptured = function(val) {{
      pendingValue = val;
      document.getElementById("dlgCapture").textContent = `Selected: ${{val}}`;
      updateConflictPreview(val);
    }};

    const dlg = document.getElementById("editDialog");
    window.addEventListener("keydown", (e) => {{
      const nonKbKinds = ["ttp_pad", "ini_xinput", "controlmap_mouse"];
      if (!dlg.open || !editingSpec || nonKbKinds.includes(editingSpec.kind)) return;
      if (["Shift", "Control", "Alt", "Meta"].includes(e.key)) {{
        if (editingSpec.kind !== "controlmap_kb") return;
      }}
      e.preventDefault();
      let k = keyFromEvent(e);
      if (editingSpec.kind === "mcm_keybind") {{
        const parts = [];
        if (e.shiftKey) parts.push("Shift");
        if (e.ctrlKey) parts.push("Ctrl");
        if (e.altKey) parts.push("Alt");
        parts.push(k);
        k = parts.join("+");
      }}
      setCaptured(k);
    }});
    document.getElementById("dlgCapture").addEventListener("mousedown", (e) => {{
      if (!dlg.open || !editingSpec) return;
      const mb = {{ 0: "Left Click", 1: "Middle Mouse", 2: "Right Click", 3: "Mouse 4", 4: "Mouse 5" }}[e.button];
      if (!mb) return;
      const isDefaultMouse = mb === "Left Click" || mb === "Right Click";
      if (editingSpec.kind === "controlmap_mouse" || !isDefaultMouse) {{
        e.preventDefault();
        setCaptured(mb);
      }}
    }});
    document.getElementById("dlgCancelBtn").onclick = () => dlg.close();
    document.getElementById("dlgUnbindBtn").onclick = () => {{ setCaptured("Unbound"); saveCurrentEdit(); }};
    document.getElementById("dlgSaveBtn").onclick = saveCurrentEdit;

    async function saveCurrentEdit() {{
      if (!editingSpec) return;
      const res = await fetch("/api/save-bind", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ target: editingSpec, newValue: pendingValue }})
      }});
      const data = await res.json();
      if (!res.ok) {{ showToast("Error: " + (data.error || "Save failed")); return; }}
      PAYLOAD = data.state;
      dlg.close();
      renderAll();
      showToast(data.message || "Saved to Settings!");
    }}

    window.applyPreset = async function(presetId) {{
      const res = await fetch("/api/apply-preset", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ presetId }})
      }});
      const data = await res.json();
      if (!res.ok) {{ showToast("Error: " + (data.error || "Apply failed")); return; }}
      PAYLOAD = data.state;
      renderAll();
      showToast(data.message || "Preset applied & Settings backed up!");
    }};

    const resDlg = document.getElementById("resolveDialog");
    let activeResolveItems = [];

    window.openResolveDialog = function(filterOverlapId = null) {{
      if (!LIVE_MODE) {{ showToast("Run FO4 Keybind Studio app to apply conflict fixes."); return; }}
      const plan = PAYLOAD.auto_resolve_plan || [];
      activeResolveItems = filterOverlapId ? plan.filter(p => p.overlapId === filterOverlapId) : plan.slice();
      const wrap = document.getElementById("resDlgList");
      const errBox = document.getElementById("resDlgErr");
      errBox.classList.add("hidden");
      document.getElementById("resDlgTitle").textContent = filterOverlapId
        ? `Fix Conflict (${{activeResolveItems[0]?.conflictKey || filterOverlapId}})`
        : `Auto-Resolve Conflicts (${{activeResolveItems.filter(x => x.resolvable).length}} proposed)`;

      if (!activeResolveItems.length) {{
        wrap.innerHTML = `<div class="warn-box ok">No active gameplay warning conflicts detected.</div>`;
      }} else {{
        wrap.innerHTML = activeResolveItems.map((item, idx) => {{
          if (!item.resolvable) {{
            return `<div class="warn-box"><strong>${{escH(item.conflictKey)}}</strong> — `
              + `${{escH(item.mod)}}: ${{escH(item.action)}}`
              + `<div class="hint" style="margin-top:3px;">${{escH(item.reason)}}</div></div>`;
          }}
          const optsHtml = (item.options || [item.proposedKey]).map(opt =>
            `<option value="${{escH(opt)}}" ${{opt === item.proposedKey ? "selected" : ""}}>${{escH(opt)}}</option>`
          ).join("");
          const rowHdrStyle = "display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;";
          return `<div class="warn-box info" style="display:grid;gap:6px;">
            <div style="${{rowHdrStyle}}">
              <label style="display:flex;align-items:center;gap:8px;cursor:pointer;">
                <input type="checkbox" class="res-check" data-idx="${{idx}}" checked />
                <span><strong>${{escH(item.mod)}}</strong> — ${{escH(item.action)}}</span>
              </label>
              <div style="display:flex;align-items:center;gap:6px;">
                <span class="kbd-pill">${{escH(item.currentKey)}}</span>
                <span class="hint">→</span>
                <select class="res-select" data-idx="${{idx}}">${{optsHtml}}</select>
              </div>
            </div>
            <div class="hint">${{escH(item.reason)}}</div>
          </div>`;
        }}).join("");
      }}
      document.getElementById("resApplyBtn").disabled = !activeResolveItems.some(x => x.resolvable);
      resDlg.showModal();
    }};

    document.getElementById("resCancelBtn").onclick = () => resDlg.close();
    document.getElementById("autoResolveBtn").onclick = () => openResolveDialog(null);
    document.getElementById("overlapsResolveBtn").onclick = () => openResolveDialog(null);
    document.getElementById("resApplyBtn").onclick = async () => {{
      const changes = [];
      document.querySelectorAll(".res-check").forEach(cb => {{
        if (!cb.checked) return;
        const item = activeResolveItems[Number(cb.dataset.idx)];
        const sel = document.querySelector(`.res-select[data-idx="${{cb.dataset.idx}}"]`);
        if (item && item.target && sel) {{
          changes.push({{ target: item.target, newValue: sel.value }});
        }}
      }});
      if (!changes.length) {{ resDlg.close(); return; }}
      const res = await fetch("/api/apply-changes", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ changes }})
      }});
      const data = await res.json();
      if (!res.ok) {{
        const errBox = document.getElementById("resDlgErr");
        errBox.textContent = data.error || "Failed to apply conflict fixes.";
        errBox.classList.remove("hidden");
        return;
      }}
      PAYLOAD = data.state;
      resDlg.close();
      renderAll();
      showToast(data.message || `Applied ${{changes.length}} conflict fix(es)!`);
    }};

    window.deleteUserPreset = async function(presetId) {{
      if (!LIVE_MODE) return;
      const res = await fetch("/api/delete-preset", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ presetId }})
      }});
      const data = await res.json();
      if (!res.ok) {{ showToast("Error: " + (data.error || "Delete failed")); return; }}
      PAYLOAD = data.state;
      renderAll();
      showToast(data.message || "Preset deleted.");
    }};

    const savePresetDlg = document.getElementById("savePresetDialog");
    document.getElementById("savePresetBtn").onclick = () => {{
      if (!LIVE_MODE) {{ showToast("Launch app to save custom presets."); return; }}
      document.getElementById("presetNameInput").value = "";
      document.getElementById("presetDescInput").value = "";
      document.getElementById("presetErr").classList.add("hidden");
      savePresetDlg.showModal();
    }};
    document.getElementById("presetCancelBtn").onclick = () => savePresetDlg.close();
    document.getElementById("presetSaveBtn").onclick = async () => {{
      const name = document.getElementById("presetNameInput").value.trim();
      const desc = document.getElementById("presetDescInput").value.trim();
      const scope = document.getElementById("presetScopeSelect").value;
      const res = await fetch("/api/user-presets", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ name, desc, scope }})
      }});
      const data = await res.json();
      if (!res.ok) {{
        const errBox = document.getElementById("presetErr");
        errBox.textContent = data.error || "Could not save preset.";
        errBox.classList.remove("hidden");
        return;
      }}
      PAYLOAD = data.state;
      savePresetDlg.close();
      renderAll();
      showToast(data.message || "Saved preset!");
    }};

    const pathsDlg = document.getElementById("pathsDialog");
    function openPathsDialog() {{
      if (!LIVE_MODE) {{ showToast("Launch FO4 Keybind Studio app to configure paths live."); return; }}
      document.getElementById("cfgGameDir").value = PAYLOAD.config.game_dir || "";
      document.getElementById("cfgMo2Dir").value = PAYLOAD.config.mo2_dir || "";
      document.getElementById("cfgProfile").value = PAYLOAD.config.profile || "Default";
      document.getElementById("cfgSettingsMod").value = PAYLOAD.config.settings_mod || "Settings";
      const logEl = document.getElementById("cfgLogFile");
      if (logEl) logEl.value = PAYLOAD.log_file || "";
      document.getElementById("cfgErr").classList.add("hidden");
      pathsDlg.showModal();
    }}
    const openLogsBtn = document.getElementById("openLogsBtn");
    if (openLogsBtn) {{
      openLogsBtn.onclick = () => {{
        if (window.pywebview?.api?.openLogsFolder) {{
          window.pywebview.api.openLogsFolder();
        }} else {{
          showToast(PAYLOAD.log_file || "logs/FO4-Keybind-Studio.log");
        }}
      }};
    }}
    document.querySelectorAll(".native-browse").forEach(btn => {{
      if (window.pywebview?.api?.browseFolder) btn.classList.remove("hidden");
      btn.onclick = async () => {{
        const input = document.getElementById(btn.dataset.target);
        if (!window.pywebview?.api?.browseFolder || !input) return;
        const picked = await window.pywebview.api.browseFolder(input.value.trim());
        if (picked) input.value = picked;
      }};
    }});
    window.addEventListener("pywebviewready", () => {{
      document.querySelectorAll(".native-browse").forEach(btn => btn.classList.remove("hidden"));
      const pinBtn = document.getElementById("gmPinTopBtn");
      if (pinBtn) pinBtn.classList.toggle("hidden", !gameModeActive || !window.pywebview?.api?.setOnTop);
    }});
    document.getElementById("pathsBtn").onclick = openPathsDialog;
    document.getElementById("sbPathsBtn").onclick = openPathsDialog;
    document.getElementById("cfgCancelBtn").onclick = () => pathsDlg.close();
    document.getElementById("cfgSaveBtn").onclick = async () => {{
      const res = await fetch("/api/config", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{
          game_dir: document.getElementById("cfgGameDir").value.trim(),
          mo2_dir: document.getElementById("cfgMo2Dir").value.trim(),
          profile: document.getElementById("cfgProfile").value.trim(),
          settings_mod: document.getElementById("cfgSettingsMod").value.trim(),
        }})
      }});
      const data = await res.json();
      if (!res.ok) {{
        const errBox = document.getElementById("cfgErr");
        errBox.textContent = data.error || "Invalid paths";
        errBox.classList.remove("hidden");
        return;
      }}
      PAYLOAD = data.state;
      pathsDlg.close();
      renderAll();
      showToast(data.message || "Configuration saved & rescanned!");
    }};

    document.getElementById("rescanBtn").onclick = async () => {{
      if (!LIVE_MODE) {{ showToast("Rescan requires running FO4-Keybind-Studio.exe."); return; }}
      const res = await fetch("/api/rescan", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: "{{}}"
      }});
      const data = await res.json();
      if (!res.ok) {{ showToast("Error: " + (data.error || "Rescan failed")); return; }}
      PAYLOAD = data.state;
      renderAll();
      showToast(data.message || "Mods rescanned!");
    }};

    function renderAll() {{
      updateHeaderBadges();
      const q = (document.getElementById("searchBox")?.value || "").trim().toLowerCase();
      const cq = (document.getElementById("conflictSearchBox")?.value || "").trim().toLowerCase();
      renderPresets();
      renderControllerPanel();
      renderKeyboard();
      renderInspector();
      renderOverlaps(cq);
      renderCards(q);
    }}

    document.querySelectorAll(".nav-item[data-view]").forEach(btn => {{
      btn.addEventListener("click", () => setActiveView(btn.dataset.view));
    }});
    document.getElementById("sidebarToggleBtn").addEventListener("click", () => {{
      const collapsed = document.body.classList.toggle("sidebar-collapsed");
      try {{ localStorage.setItem("fo4ks_sb_collapsed", collapsed ? "1" : "0"); }} catch (e) {{}}
    }});
    document.getElementById("toolbarToggleBtn").addEventListener("click", (e) => {{
      const collapsed = document.body.classList.toggle("toolbar-collapsed");
      e.currentTarget.innerHTML = collapsed ? "&#9662;" : "&#9652;";
      try {{ localStorage.setItem("fo4ks_tb_collapsed", collapsed ? "1" : "0"); }} catch (e) {{}}
    }});
    try {{
      if (localStorage.getItem("fo4ks_sb_collapsed") === "1") document.body.classList.add("sidebar-collapsed");
      if (localStorage.getItem("fo4ks_tb_collapsed") === "1") {{
        document.body.classList.add("toolbar-collapsed");
        document.getElementById("toolbarToggleBtn").innerHTML = "&#9662;";
      }}
    }} catch (e) {{}}

    document.getElementById("gameModeBtn").addEventListener("click", () => setGameMode(!gameModeActive, true));
    document.getElementById("layoutGameBtn").addEventListener("click", () => setGameMode(true, false));
    document.getElementById("gmExitBtn").addEventListener("click", () => setGameMode(false, true));
    document.getElementById("gmPinTopBtn").addEventListener("click", async (e) => {{
      const btn = e.currentTarget;
      if (!btn || !window.pywebview?.api?.setOnTop) return;
      const next = !btn.classList.contains("active");
      const applied = await window.pywebview.api.setOnTop(next);
      btn.classList.toggle("active", !!applied);
    }});

    function populateLiveContextSelect() {{
      const sel = document.getElementById("liveContextSelect");
      if (!sel) return;
      const ctxMap = PAYLOAD.controlmap_contexts || {{}};
      const names = Object.keys(ctxMap);
      if (!names.length) return;
      if (!ctxMap[selectedContextName]) selectedContextName = names[0];
      sel.innerHTML = names.map(n => `<option value="${{escH(n)}}">${{escH(n)}} (${{(ctxMap[n] || []).length}})</option>`).join("");
      sel.value = selectedContextName;
    }}

    function renderLiveContextPanel() {{
      const pipeBadge = document.getElementById("livePipeBadge");
      const ctxBadge = document.getElementById("liveContextBadge");
      const followBtn = document.getElementById("liveAutoFollowBtn");
      const chips = document.getElementById("liveContextChips");
      const grid = document.getElementById("liveContextGrid");
      const sel = document.getElementById("liveContextSelect");
      if (!grid || !chips || !pipeBadge || !ctxBadge) return;

      const ctxMap = PAYLOAD.controlmap_contexts || {{}};
      const st = livePipeState && livePipeState.state;
      const connected = !!(livePipeState && livePipeState.connected);

      pipeBadge.textContent = connected ? "Pipe: Live" : "Pipe: Waiting";
      pipeBadge.className = connected ? "badge amber" : "badge";
      if (followBtn) followBtn.classList.toggle("active", liveAutoFollow);

      if (connected && st && st.topContext && liveAutoFollow && ctxMap[st.topContext]) {{
        selectedContextName = st.topContext;
      }}
      if (sel && sel.value !== selectedContextName && ctxMap[selectedContextName]) {{
        sel.value = selectedContextName;
      }}
      ctxBadge.textContent = selectedContextName || "MainGameplay";

      const chipList = [];
      if (connected && st) {{
        if (st.inCombat) chipList.push('<span class="badge amber">In Combat</span>');
        if (st.inPowerArmor) chipList.push('<span class="badge blue">Power Armor</span>');
        if (st.sneaking) chipList.push('<span class="badge">Sneaking</span>');
        if (st.weaponDrawn) chipList.push('<span class="badge">Weapon Drawn</span>');
        if (Array.isArray(st.openMenus) && st.openMenus.length) {{
          chipList.push(`<span class="hint">Menus: ${{escH(st.openMenus.join(", "))}}</span>`);
        }}
        if (Array.isArray(st.contextStack) && st.contextStack.length) {{
          chipList.push(`<span class="hint">Stack: ${{escH(st.contextStack.join(" → "))}}</span>`);
        }}
      }} else {{
        chipList.push('<span class="hint">Launch Fallout 4 with FO4KeybindStudioLive.dll to auto-switch contexts live, or pick a context manually.</span>');
      }}
      chips.innerHTML = chipList.join("");

      const rows = ctxMap[selectedContextName] || [];
      if (!rows.length) {{
        grid.innerHTML = '<div class="hint">No entries parsed for this context.</div>';
        return;
      }}
      grid.innerHTML = rows.map(r => {{
        const parts = [];
        if (r.kb_label && r.kb_label !== "Unbound") parts.push(`KB: ${{escH(r.kb_label)}}`);
        if (r.mouse_label && r.mouse_label !== "Unbound") parts.push(`Mouse: ${{escH(r.mouse_label)}}`);
        if (r.pad_label && r.pad_label !== "Unbound") parts.push(`Pad: ${{escH(r.pad_label)}}`);
        const keysHtml = parts.length ? parts.join(" · ") : "Unbound";
        return `<div class="live-ctx-item">
          <div class="live-ctx-item-title">${{escH(r.desc || r.event)}}</div>
          <div class="live-ctx-item-keys">${{keysHtml}}</div>
        </div>`;
      }}).join("");
    }}

    document.getElementById("liveAutoFollowBtn")?.addEventListener("click", () => {{
      liveAutoFollow = !liveAutoFollow;
      localStorage.setItem("fo4ks_live_autofollow", liveAutoFollow ? "1" : "0");
      renderLiveContextPanel();
    }});
    document.getElementById("liveContextSelect")?.addEventListener("change", (e) => {{
      selectedContextName = e.target.value;
      liveAutoFollow = false;
      localStorage.setItem("fo4ks_live_autofollow", "0");
      renderLiveContextPanel();
    }});

    populateLiveContextSelect();
    renderLiveContextPanel();

    async function pollGameStatus() {{
      if (!LIVE_MODE) return;
      try {{
        const res = await fetch("/api/game-status");
        if (!res.ok) return;
        const st = await res.json();
        if (st.controller) {{
          const prevSig = `${{detectedCtrl?.detectedType}}:${{detectedCtrl?.detectedName}}`;
          const nextSig = `${{st.controller.detectedType}}:${{st.controller.detectedName}}`;
          detectedCtrl = st.controller;
          if (prevSig !== nextSig && padProfileMode === "auto") {{
            renderAll();
          }}
        }}
        const wasRunning = gameRunningNow;
        gameRunningNow = !!st.gameRunning;
        gameProcessName = st.processName || "";
        if (!gameRunningNow) {{
          gameModeDismissedForRun = false;
        }} else if (!wasRunning && !gameModeDismissedForRun && !gameModeActive) {{
          setGameMode(true, false);
          showToast(`Game Mode enabled (${{gameProcessName || "Fallout4.exe"}} detected)`);
        }}
        if (st.liveState) {{
          livePipeState = st.liveState;
          renderLiveContextPanel();
        }}
        updateHeaderBadges();
        if (gameModeActive) {{
          const titleSuffix = gameProcessName || "Controller & Keyboard";
          document.getElementById("viewHeading").textContent = `Game Mode — ${{titleSuffix}}`;
        }}
      }} catch (e) {{}}
    }}

    document.getElementById("searchBox").addEventListener("input", renderAll);
    document.getElementById("conflictSearchBox").addEventListener("input", renderAll);
    document.querySelectorAll(".btn-pill[data-ovfilter]").forEach(btn => {{
      btn.addEventListener("click", () => {{
        document.querySelectorAll(".btn-pill[data-ovfilter]").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        overlapFilter = btn.dataset.ovfilter;
        renderAll();
      }});
    }});
    document.querySelectorAll(".btn-pill[data-filter]").forEach(btn => {{
      btn.addEventListener("click", () => {{
        document.querySelectorAll(".btn-pill[data-filter]").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        activeFilter = btn.dataset.filter;
        renderAll();
      }});
    }});
    document.getElementById("compactBtn").addEventListener("click", (e) => {{
      document.body.classList.toggle("compact");
      e.currentTarget.classList.toggle("active");
    }});
    document.getElementById("clearSelBtn").addEventListener("click", () => {{ pinnedKey = null; renderAll(); }});
    document.querySelectorAll("#padProfilePills .btn-pill[data-padmode]").forEach(btn => {{
      btn.addEventListener("click", () => {{
        padProfileMode = btn.dataset.padmode || "auto";
        try {{ localStorage.setItem("fo4ks_pad_mode", padProfileMode); }} catch (e) {{}}
        renderAll();
      }});
    }});
    window.addEventListener("gamepadconnected", () => {{ if (padProfileMode === "auto") renderAll(); }});
    window.addEventListener("gamepaddisconnected", () => {{ if (padProfileMode === "auto") renderAll(); }});

    const VALID_THEMES = ["pipboy-green", "mojave-amber", "vault-tec", "nuka-quantum", "vault-manual"];
    function applyTheme(themeId) {{
      const picked = VALID_THEMES.includes(themeId) ? themeId : "pipboy-green";
      document.documentElement.setAttribute("data-theme", picked);
      const sel = document.getElementById("themeSelect");
      if (sel && sel.value !== picked) sel.value = picked;
      try {{ localStorage.setItem("fo4ks_theme", picked); }} catch (e) {{}}
    }}
    const themeSel = document.getElementById("themeSelect");
    if (themeSel) {{
      themeSel.addEventListener("change", (e) => applyTheme(e.target.value));
    }}
    let savedTheme = "pipboy-green";
    try {{ savedTheme = localStorage.getItem("fo4ks_theme") || "pipboy-green"; }} catch (e) {{}}
    applyTheme(savedTheme);

    setActiveView("layout");
    renderAll();
    if (LIVE_MODE) {{
      pollGameStatus();
      setInterval(pollGameStatus, 3000);
    }}
  </script>
</body>
</html>
"""


def write_snapshot(cfg: sc.StudioConfig, payload: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    state = payload if payload is not None else collect_bindings(cfg)
    out_html = os.path.join(sc.get_app_dir(), "Fallout4_Keybinds.html")
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(render_html(state, live_mode=False))
    return state
