"""Standalone desktop live keybind editor, conflict resolver, and mod scanner for Fallout 4 MO2."""

from __future__ import annotations

import ctypes
import datetime
import importlib
import json
import logging
import os
import re
import shutil
import socketserver
import sys
import threading
from ctypes import wintypes
from logging.handlers import RotatingFileHandler
from typing import Any, Optional, cast

import controller_detect as cd
import controlmap_manager as cmm
import generate_keybinds_map as gkm
import live_state_pipe as lsp
import presets_manager as pm
import studio_config as sc

HOST = "127.0.0.1"

_active_config: Optional[sc.StudioConfig] = None
_desktop_window: Any = None
STATE_LOCK = threading.Lock()
LOGGER = logging.getLogger("fo4_keybind_studio")
_last_logged_game: Optional[str] = None
_last_logged_controller: Optional[str] = None
_live_pipe = lsp.LiveStatePipeClient()


GAME_PROCESS_NAMES = ("fallout4.exe", "fallout4vr.exe", "f4se_loader.exe")


class _PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


def detect_running_game() -> Optional[str]:
    """Return running Fallout 4 process name if active, without spawning subprocesses."""
    if os.name != "nt":
        return None
    kernel32 = ctypes.windll.kernel32
    snap = kernel32.CreateToolhelp32Snapshot(0x00000002, 0)
    if snap == ctypes.c_void_p(-1).value or snap == -1:
        return None
    found: set[str] = set()
    try:
        entry = _PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(_PROCESSENTRY32W)
        ok = kernel32.Process32FirstW(snap, ctypes.byref(entry))
        while ok:
            low = entry.szExeFile.lower()
            if low in GAME_PROCESS_NAMES:
                found.add(entry.szExeFile)
            ok = kernel32.Process32NextW(snap, ctypes.byref(entry))
    finally:
        kernel32.CloseHandle(snap)

    for preferred in GAME_PROCESS_NAMES:
        for f in found:
            if f.lower() == preferred:
                return f
    return None


def get_log_path() -> str:
    """Return path to the rotating diagnostic log file next to the app."""
    return os.path.join(sc.get_app_dir(), "logs", "FO4-Keybind-Studio.log")


def setup_logging() -> str:
    """Initialize rotating file logging (safe for PyInstaller --windowed builds)."""
    log_path = get_log_path()
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    LOGGER.setLevel(logging.INFO)
    LOGGER.propagate = False
    if not LOGGER.handlers:
        fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
        file_handler = RotatingFileHandler(log_path, maxBytes=1_048_576, backupCount=3, encoding="utf-8")
        file_handler.setFormatter(fmt)
        LOGGER.addHandler(file_handler)
        if sys.stdout is not None:
            stream_handler = logging.StreamHandler(sys.stdout)
            stream_handler.setFormatter(fmt)
            LOGGER.addHandler(stream_handler)

    def _sys_excepthook(exc_type: type[BaseException], exc_val: BaseException, exc_tb: Any) -> None:
        if issubclass(exc_type, KeyboardInterrupt):
            return
        LOGGER.critical("Unhandled exception", exc_info=(exc_type, exc_val, exc_tb))

    def _thread_excepthook(args: threading.ExceptHookArgs) -> None:
        if args.exc_type is not SystemExit and args.exc_value is not None:
            tname = args.thread.name if args.thread else "unknown"
            LOGGER.critical(
                "Unhandled thread exception (%s)",
                tname,
                exc_info=(args.exc_type, args.exc_value, args.exc_traceback),
            )

    sys.excepthook = _sys_excepthook
    threading.excepthook = _thread_excepthook
    return log_path


def safe_log(msg: str) -> None:
    """Write an informational message to the rotating log (and console if attached)."""
    if not LOGGER.handlers:
        setup_logging()
    LOGGER.info("%s", msg.strip())


def get_backup_root() -> str:
    return os.path.join(sc.get_app_dir(), "keybinds_backups")


def backup_file(src_path: str, stamp_dir: str, base_dir: Optional[str] = None) -> None:
    """Copy existing Settings file into keybinds_backups/<stamp>/ preserving relative path."""
    if not os.path.isfile(src_path):
        return
    base = base_dir or (_active_config.settings_dir if _active_config else os.path.dirname(src_path))
    try:
        rel = os.path.relpath(src_path, base)
    except ValueError:
        rel = os.path.basename(src_path)
    dst = os.path.join(stamp_dir, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not os.path.isfile(dst):
        shutil.copy2(src_path, dst)


def update_ini_key(path: str, section: str, key: str, value: str, stamp_dir: str) -> None:
    """Update or insert key=value inside [section] of an INI file while preserving comments."""
    if not os.path.isfile(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"[{section}]\n{key}={value}\n")
        return
    backup_file(path, stamp_dir)
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()

    out: list[str] = []
    cur_sec = ""
    sec_found = False
    replaced = False
    sec_low = section.lower()
    key_re = re.compile(r"^(\s*)" + re.escape(key) + r"(\s*=\s*)([^;\r\n]*)(.*)$", re.IGNORECASE)

    for raw in lines:
        stripped = raw.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            if cur_sec == sec_low and not replaced:
                out.append(f"{key}={value}\n")
                replaced = True
            cur_sec = stripped[1:-1].strip().lower()
            if cur_sec == sec_low:
                sec_found = True
            out.append(raw)
            continue
        if cur_sec == sec_low and not stripped.startswith((";", "#", "//")):
            m = key_re.match(raw.rstrip("\r\n"))
            if m and not replaced:
                out.append(f"{m.group(1)}{key}={value}{m.group(4)}\n")
                replaced = True
                continue
        out.append(raw)

    if not sec_found:
        if out and not out[-1].endswith("\n"):
            out.append("\n")
        out.append(f"\n[{section}]\n{key}={value}\n")
    elif cur_sec == sec_low and not replaced:
        out.append(f"{key}={value}\n")

    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.writelines(out)


def update_toml_str(path: str, section: str, key: str, value: str, stamp_dir: str) -> None:
    """Update or insert a quoted string field inside a TOML [section]."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.isfile(path):
        backup_file(path, stamp_dir)
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()
    else:
        lines = []

    cur_sec = ""
    sec_found = False
    out: list[str] = []
    replaced = False
    key_quoted_re = re.compile(
        r'^(\s*(?:"' + re.escape(key) + r'"|' + re.escape(key) + r'))(\s*=\s*)"([^"]*)"(.*)$', re.IGNORECASE
    )
    fmt_key = f'"{key}"' if (":" in key or " " in key) else key

    for raw in lines:
        s = raw.strip()
        if s.startswith("[") and s.endswith("]"):
            if cur_sec == section.lower() and not replaced:
                out.append(f'{fmt_key} = "{value}"\n')
                replaced = True
            cur_sec = s[1:-1].strip().lower()
            if cur_sec == section.lower():
                sec_found = True
            out.append(raw)
            continue
        if cur_sec == section.lower() and not s.startswith("#"):
            m = key_quoted_re.match(raw.rstrip("\r\n"))
            if m and not replaced:
                out.append(f'{m.group(1)}{m.group(2)}"{value}"{m.group(4)}\n')
                replaced = True
                continue
        out.append(raw)

    if not sec_found:
        if out and not out[-1].endswith("\n"):
            out.append("\n")
        out.append(f'\n[{section}]\n{fmt_key} = "{value}"\n')
    elif cur_sec == section.lower() and not replaced:
        out.append(f'{fmt_key} = "{value}"\n')

    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.writelines(out)


def parse_combo_to_vk(combo_str: str) -> tuple[int, int]:
    """Parse 'Shift+Ctrl+P' or 'U' or 'Unbound' into (vk_code, mod_bits)."""
    s = str(combo_str).strip()
    if not s or s.lower() in ("unbound", "none", "0"):
        return 0, 0
    parts = [p.strip() for p in s.split("+") if p.strip()]
    mods = 0
    main_key = parts[-1]
    for p in parts[:-1]:
        pl = p.lower()
        if "shift" in pl:
            mods |= 1
        elif "ctrl" in pl or "control" in pl:
            mods |= 2
        elif "alt" in pl:
            mods |= 4
    vk = gkm.LABEL_TO_VK.get(main_key.lower())
    if vk is None:
        raise ValueError(f"Unknown key label: {main_key}")
    return vk, mods


def update_mcm_keybind(cfg: sc.StudioConfig, mod_name: str, hotkey_id: str, new_value: str, stamp_dir: str) -> None:
    """Insert, update, or remove a hotkey inside Settings\\MCM\\Settings\\Keybinds.json."""
    path = os.path.join(cfg.settings_dir, "MCM", "Settings", "Keybinds.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.isfile(path):
        backup_file(path, stamp_dir)
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            data = cast(dict[str, Any], json.load(f))
    else:
        existing = gkm.find_vfs_file(cfg, gkm.load_enabled_mods(cfg), os.path.join("MCM", "Settings", "Keybinds.json"))
        if existing and os.path.isfile(existing):
            shutil.copy2(existing, path)
            backup_file(path, stamp_dir)
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                data = cast(dict[str, Any], json.load(f))
        else:
            data: dict[str, Any] = {"version": 1, "keybinds": []}

    vk, mods = parse_combo_to_vk(new_value)
    raw_items = cast(list[dict[str, Any]], data.get("keybinds", []))
    items: list[dict[str, Any]] = [
        kb for kb in raw_items if not (kb.get("modName") == mod_name and kb.get("id") == hotkey_id)
    ]
    if vk != 0:
        items.append({"id": hotkey_id, "keycode": vk, "modName": mod_name, "modifiers": mods})
    data["version"] = data.get("version", 1)
    data["keybinds"] = items

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    # Keep F4SEMenuFramework/PluginHotkeys.ini aligned if Settings overrides it with matching MCM.<mod>.<id>
    ph_rel = os.path.join("F4SE", "Plugins", "F4SEMenuFramework", "PluginHotkeys.ini")
    ph_settings = os.path.join(cfg.settings_dir, ph_rel)
    if os.path.isfile(ph_settings):
        ph_key = f"MCM.{mod_name}.{hotkey_id}"
        try:
            with open(ph_settings, "r", encoding="utf-8", errors="ignore") as f:
                txt = f.read()
            if re.search(r"^\s*" + re.escape(ph_key) + r"\s*=", txt, re.IGNORECASE | re.MULTILINE):
                val = "NONE" if vk == 0 else str(new_value).strip()
                update_ini_key(ph_settings, "Hotkeys", ph_key, val, stamp_dir)
        except Exception:
            pass


def _seed_if_missing(cfg: sc.StudioConfig, rel_path: str) -> str:
    dst = os.path.join(cfg.settings_dir, rel_path)
    if not os.path.isfile(dst):
        existing = gkm.find_vfs_file(cfg, gkm.load_enabled_mods(cfg), rel_path)
        if existing and os.path.isfile(existing):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(existing, dst)
    return dst


def apply_change(cfg: sc.StudioConfig, target: dict[str, Any], new_value: str, stamp_dir: str) -> None:
    """Apply one structured bind/setting change into the target override directory."""
    kind = str(target["kind"])

    if kind == "controlmap_kb":
        vk, _ = parse_combo_to_vk(new_value)
        new_hex = "0xff" if vk == 0 else f"0x{vk:02x}"
        cmm.update_controlmap_event(
            cfg, gkm.load_enabled_mods(cfg), str(target["event"]), 1, new_hex, stamp_dir, backup_file
        )
    elif kind == "controlmap_mouse":
        code = gkm.FO4_MOUSE_REV.get(str(new_value).lower())
        if code is None:
            raise ValueError(f"Unsupported mouse input '{new_value}'.")
        new_hex = "0xff" if code == 255 else f"0x{code:x}"
        cmm.update_controlmap_event(
            cfg, gkm.load_enabled_mods(cfg), str(target["event"]), 2, new_hex, stamp_dir, backup_file
        )
    elif kind == "ini_vk":
        vk, _ = parse_combo_to_vk(new_value)
        path = _seed_if_missing(cfg, str(target["file"]))
        update_ini_key(path, str(target["section"]), str(target["key"]), str(vk), stamp_dir)
    elif kind == "ini_vk_hex":
        vk, _ = parse_combo_to_vk(new_value)
        path = _seed_if_missing(cfg, str(target["file"]))
        hex_val = f"0x{vk:02X}" if vk else "0"
        update_ini_key(path, str(target["section"]), str(target["key"]), hex_val, stamp_dir)
    elif kind == "ini_mouse":
        code = gkm.FO4_MOUSE_REV.get(str(new_value).lower())
        if code is None:
            raise ValueError(f"Unsupported mouse input '{new_value}'. Pick from the mouse buttons shown.")
        path = _seed_if_missing(cfg, str(target["file"]))
        update_ini_key(path, str(target["section"]), str(target["key"]), str(code), stamp_dir)
    elif kind == "ini_xinput":
        code = gkm.XINPUT_REV.get(str(new_value).lower())
        if code is None:
            raise ValueError(f"Unsupported Xbox button '{new_value}'. Pick from the controller buttons shown.")
        path = _seed_if_missing(cfg, str(target["file"]))
        update_ini_key(path, str(target["section"]), str(target["key"]), str(code), stamp_dir)
    elif kind == "ini_name":
        val = "None" if str(new_value).lower() == "unbound" else str(new_value)
        path = _seed_if_missing(cfg, str(target["file"]))
        update_ini_key(path, str(target["section"]), str(target["key"]), val, stamp_dir)
    elif kind == "toml_str":
        val = "none" if str(new_value).lower() == "unbound" else str(new_value)
        path = _seed_if_missing(cfg, str(target["file"]))
        update_toml_str(path, str(target["section"]), str(target["key"]), val, stamp_dir)
    elif kind == "ttp_kb":
        code = gkm.TTP_KB_REV.get(str(new_value).lower())
        if code is None:
            raise ValueError(f"True Third Person does not support key '{new_value}'. Use its dropdown choices.")
        update_ini_key(
            _seed_if_missing(cfg, "F4SE/Plugins/TrueThirdPerson.ini"), "TargetLock", "Key", str(code), stamp_dir
        )
        update_ini_key(
            _seed_if_missing(cfg, "MCM/Settings/TrueThirdPerson.ini"), "TargetLock", "iKey", str(code), stamp_dir
        )
    elif kind == "ttp_pad":
        code = gkm.TTP_PAD_REV.get(str(new_value).lower())
        if code is None:
            raise ValueError(f"Unknown True Third Person gamepad button '{new_value}'.")
        update_ini_key(
            _seed_if_missing(cfg, "F4SE/Plugins/TrueThirdPerson.ini"),
            "TargetLock",
            "GamepadKey",
            str(code),
            stamp_dir,
        )
        update_ini_key(
            _seed_if_missing(cfg, "MCM/Settings/TrueThirdPerson.ini"),
            "TargetLock",
            "iGamepadKey",
            str(code),
            stamp_dir,
        )
    elif kind == "tacticool_opt":
        update_ini_key(
            _seed_if_missing(cfg, "F4SE/Plugins/ProcWeapons.ini"),
            str(target["section"]),
            str(target["key"]),
            str(new_value),
            stamp_dir,
        )
        update_ini_key(
            _seed_if_missing(cfg, "MCM/Settings/Tacticool.ini"),
            str(target["section"]),
            str(target["key"]),
            str(new_value),
            stamp_dir,
        )
    elif kind == "mwb_opt":
        b_bool = "true" if str(new_value) in ("1", "true", "True") else "false"
        b_int = "1" if b_bool == "true" else "0"
        update_ini_key(
            _seed_if_missing(cfg, "F4SE/Plugins/MWB.ini"),
            str(target["section"]),
            str(target["key"]),
            b_bool,
            stamp_dir,
        )
        update_ini_key(
            _seed_if_missing(cfg, "MCM/Settings/ModernWeaponBehavior.ini"),
            str(target["section"]),
            str(target["key"]),
            f" {b_int}",
            stamp_dir,
        )
    elif kind == "mcm_keybind":
        update_mcm_keybind(cfg, str(target["modName"]), str(target["hotkeyId"]), new_value, stamp_dir)
    else:
        raise ValueError(f"Unsupported target kind: {kind}")


class StudioHandler(socketserver.StreamRequestHandler):
    def _send(self, code: int, status_text: str, content_type: str, body_bytes: bytes) -> None:
        hdr = (
            f"HTTP/1.1 {code} {status_text}\r\n"
            f"Content-Type: {content_type}\r\n"
            f"Content-Length: {len(body_bytes)}\r\n"
            f"Access-Control-Allow-Origin: *\r\n"
            f"Access-Control-Allow-Methods: GET, POST, OPTIONS\r\n"
            f"Access-Control-Allow-Headers: Content-Type\r\n"
            f"Connection: close\r\n\r\n"
        ).encode("ascii")
        try:
            self.wfile.write(hdr + body_bytes)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    @staticmethod
    def _read_in_game_hud_theme(cfg: sc.StudioConfig | None) -> dict[str, str] | None:
        """Read HUD, Pip-Boy, and Power Armor colors from Fallout4Prefs.ini."""
        candidates: list[str] = []
        if cfg is not None:
            if getattr(cfg, "mo2_dir", "") and getattr(cfg, "profile", ""):
                candidates.append(
                    os.path.join(cfg.mo2_dir, "profiles", cfg.profile, "Fallout4Prefs.ini")
                )
            for attr in ("mo2_profile_dir", "profile_dir"):
                p = getattr(cfg, attr, "")
                if p:
                    candidates.append(os.path.join(p, "Fallout4Prefs.ini"))
            for attr in ("my_games_dir", "docs_dir"):
                p = getattr(cfg, attr, "")
                if p:
                    candidates.append(os.path.join(p, "Fallout4Prefs.ini"))
        candidates.append(
            os.path.join(os.path.expanduser("~"), "Documents", "My Games", "Fallout4", "Fallout4Prefs.ini")
        )

        prefs_path = next((p for p in candidates if p and os.path.isfile(p)), None)
        if not prefs_path:
            return None

        vals: dict[str, str] = {}
        try:
            with open(prefs_path, "r", encoding="utf-8-sig", errors="ignore") as f:
                for raw in f:
                    line = raw.strip()
                    if not line or line.startswith((";", "#", "[")) or "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    vals[k.strip().lower()] = v.strip()
        except Exception:
            return None

        def _clamp_byte(x: float) -> int:
            return max(0, min(255, int(round(x))))

        def _rgb_int(r_k: str, g_k: str, b_k: str) -> str | None:
            if r_k in vals and g_k in vals and b_k in vals:
                try:
                    return f"#{_clamp_byte(float(vals[r_k])):02x}{_clamp_byte(float(vals[g_k])):02x}{_clamp_byte(float(vals[b_k])):02x}"
                except ValueError:
                    return None
            return None

        def _rgb_flt(r_k: str, g_k: str, b_k: str) -> str | None:
            if r_k in vals and g_k in vals and b_k in vals:
                try:
                    return f"#{_clamp_byte(float(vals[r_k]) * 255.0):02x}{_clamp_byte(float(vals[g_k]) * 255.0):02x}{_clamp_byte(float(vals[b_k]) * 255.0):02x}"
                except ValueError:
                    return None
            return None

        pipboy = _rgb_flt("fpipboyeffectcolorr", "fpipboyeffectcolorg", "fpipboyeffectcolorb") or "#39ff6a"
        hud = _rgb_int("ihudcolorr", "ihudcolorg", "ihudcolorb") or pipboy
        pa = _rgb_flt("fmodmenueffectpacolorr", "fmodmenueffectpacolorg", "fmodmenueffectpacolorb") or "#ffd168"
        return {"hudHex": hud, "pipboyHex": pipboy, "paHex": pa, "source": os.path.basename(prefs_path)}

    def _send_json(self, code: int, obj: dict[str, Any]) -> None:
        self._send(
            code,
            "OK" if code == 200 else "Bad Request",
            "application/json; charset=utf-8",
            json.dumps(obj).encode("utf-8"),
        )

    def handle(self) -> None:
        global _active_config
        req_line = self.rfile.readline(65536).decode("utf-8", "replace").strip()
        if not req_line:
            return
        parts = req_line.split()
        if len(parts) < 2:
            return
        method, path = parts[0], parts[1]
        content_len = 0
        while True:
            ln = self.rfile.readline(65536).decode("utf-8", "replace")
            if not ln or ln in ("\r\n", "\n"):
                break
            if ln.lower().startswith("content-length:"):
                content_len = int(ln.split(":", 1)[1].strip())

        if method == "OPTIONS":
            self._send(204, "No Content", "text/plain", b"")
            return

        if method == "GET":
            if path == "/api/game-status":
                global _last_logged_game, _last_logged_controller
                proc = detect_running_game()
                ctrl = cd.detect_connected_controllers()
                proc_str = proc or ""
                if proc_str != _last_logged_game:
                    _last_logged_game = proc_str
                    if proc_str:
                        LOGGER.info("Game detected running: %s", proc_str)
                    else:
                        LOGGER.info("Game process no longer running")
                ctrl_sig = f"{ctrl.get('detectedType') or 'none'}:{ctrl.get('detectedName')}"
                if ctrl_sig != _last_logged_controller:
                    _last_logged_controller = ctrl_sig
                    LOGGER.info("Controller status: %s (%s)", ctrl.get("detectedType"), ctrl.get("detectedName"))
                self._send_json(
                    200,
                    {
                        "gameRunning": bool(proc),
                        "processName": proc_str,
                        "controller": ctrl,
                        "inGameTheme": self._read_in_game_hud_theme(_active_config),
                        "liveState": _live_pipe.snapshot(),
                    },
                )
                return
            if path == "/api/live-state":
                self._send_json(200, _live_pipe.snapshot())
                return
            with STATE_LOCK:
                assert _active_config is not None
                cfg = _active_config
                if path == "/" or path.startswith("/?"):
                    state = gkm.collect_bindings(cfg)
                    page = gkm.render_html(state, live_mode=True).encode("utf-8")
                    self._send(200, "OK", "text/html; charset=utf-8", page)
                elif path == "/api/state":
                    self._send_json(200, {"state": gkm.collect_bindings(cfg)})
                elif path == "/api/config":
                    self._send_json(200, {"config": cfg.to_dict(), "logFile": get_log_path()})
                else:
                    self._send(404, "Not Found", "text/plain", b"Not Found")
            return

        if method == "POST":
            raw = self.rfile.read(content_len).decode("utf-8", "replace") if content_len else "{}"
            try:
                raw_body: Any = json.loads(raw)
                if not isinstance(raw_body, dict):
                    raise ValueError("Request body must be a JSON object.")
                body = cast(dict[str, Any], raw_body)
            except Exception as e:
                self._send_json(400, {"error": f"Invalid JSON: {e}"})
                return

            with STATE_LOCK:
                assert _active_config is not None
                stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                stamp_dir = os.path.join(get_backup_root(), stamp)
                try:
                    if path == "/api/save-bind":
                        apply_change(
                            _active_config, cast(dict[str, Any], body["target"]), str(body["newValue"]), stamp_dir
                        )
                        msg = f"Saved '{body['newValue']}' (backup in keybinds_backups/{stamp})."
                    elif path == "/api/apply-changes":
                        items = cast(list[dict[str, Any]], body.get("changes") or [])
                        if not items:
                            raise ValueError("No changes specified.")
                        for item in items:
                            apply_change(
                                _active_config,
                                cast(dict[str, Any], item["target"]),
                                str(item["newValue"]),
                                stamp_dir,
                            )
                        msg = f"Applied {len(items)} conflict fix(es) (backup in keybinds_backups/{stamp})."
                    elif path == "/api/apply-preset":
                        pid = str(body["presetId"])
                        state_now = gkm.collect_bindings(_active_config)
                        presets = cast(list[dict[str, Any]], state_now["presets"])
                        preset = next((p for p in presets if p.get("id") == pid), None)
                        if not preset:
                            raise ValueError(f"Unknown preset: {pid}")
                        for ch in cast(list[dict[str, Any]], preset["changes"]):
                            t = cast(dict[str, Any], ch["target"])
                            apply_change(_active_config, t, str(t["newValue"]), stamp_dir)
                        msg = f"Applied preset '{preset['name']}' (backup in keybinds_backups/{stamp})."
                    elif path == "/api/rescan":
                        msg = "Rescanned active MO2 mods, translations, and ControlMap."
                    elif path == "/api/user-presets":
                        state_now = gkm.collect_bindings(_active_config)
                        created = pm.create_user_preset(
                            name=str(body.get("name", "")),
                            desc=str(body.get("desc", "")),
                            binds=cast(list[dict[str, Any]], state_now["binds"]),
                            scope=str(body.get("scope", "mods_only")),
                            profile=_active_config.profile,
                        )
                        msg = f"Saved preset '{created['name']}' ({len(created['changes'])} bindings)."
                    elif path == "/api/delete-preset":
                        pid = str(body.get("presetId", ""))
                        if not pm.delete_user_preset(pid):
                            raise ValueError("Preset not found.")
                        msg = "Deleted custom preset."
                    elif path == "/api/config":
                        raw_mo2 = str(body.get("mo2_dir", "")).strip()
                        candidate = sc.StudioConfig(
                            game_dir=os.path.normpath(str(body.get("game_dir", "")).strip()),
                            mo2_dir=os.path.normpath(raw_mo2) if raw_mo2 else "",
                            profile=str(body.get("profile", "Default")).strip() or "Default",
                            settings_mod=str(body.get("settings_mod", "Settings")).strip() or "Settings",
                            port=_active_config.port,
                        )
                        err = sc.validate_paths(candidate)
                        if err:
                            raise ValueError(err)
                        sc.save_config(candidate)
                        _active_config = candidate
                        msg = f"Paths updated & rescanned ({candidate.profile} -> {candidate.settings_mod})."
                    else:
                        self._send(404, "Not Found", "text/plain", b"Not Found")
                        return

                    new_state = gkm.write_snapshot(_active_config, gkm.collect_bindings(_active_config))
                    LOGGER.info("API %s succeeded: %s", path, msg)
                    self._send_json(200, {"state": new_state, "message": msg})
                except Exception as e:
                    LOGGER.exception("API %s failed: %s", path, e)
                    self._send_json(400, {"error": str(e)})


class ThreadingStudioServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


def start_server(cfg: sc.StudioConfig) -> tuple[ThreadingStudioServer, int]:
    for port in list(range(cfg.port, cfg.port + 12)) + [0]:
        try:
            srv = ThreadingStudioServer((HOST, port), StudioHandler)
            return srv, int(srv.server_address[1])
        except OSError:
            continue
    raise RuntimeError(f"Could not bind local server on ports {cfg.port}-{cfg.port + 11}")


def _run_on_ui_thread(win: Any, callback: Any) -> bool:
    """Marshal a WinForms UI action onto the form's STA thread so WebView2/COM never deadlocks."""
    wf: Any = None
    try:
        wf = importlib.import_module("webview.platforms.winforms")
        form = wf.BrowserView.instances.get(win.uid)
    except Exception:
        form = None
    if form is None:
        callback()
        return False
    if getattr(form, "InvokeRequired", False):
        winforms = getattr(wf, "WinForms", None) or importlib.import_module("System.Windows.Forms")
        form.Invoke(winforms.MethodInvoker(callback))
    else:
        callback()
    return True


class StudioDesktopApi:
    """Bridge exposed to window.pywebview.api inside the native desktop window.

    Keep zero UI/Form attributes on this instance so pywebview never serializes .NET objects.
    """

    def browseFolder(self, initial_dir: str = "") -> str:
        import webview

        win = _desktop_window or webview.active_window()
        if win is None:
            return ""
        start_dir = initial_dir if (initial_dir and os.path.isdir(initial_dir)) else ""
        picked: dict[str, str] = {"path": ""}

        def _show_dialog() -> None:
            res = win.create_file_dialog(webview.FileDialog.FOLDER, directory=start_dir)
            if res and len(res) > 0:
                picked["path"] = os.path.normpath(str(res[0]))

        _run_on_ui_thread(win, _show_dialog)
        return picked["path"]

    def setOnTop(self, enabled: bool) -> bool:
        import webview

        win = _desktop_window or webview.active_window()
        if win is None:
            return False
        target = bool(enabled)
        state: dict[str, bool] = {"top": False}

        def _apply() -> None:
            try:
                wf = importlib.import_module("webview.platforms.winforms")
                form = cast(Any, wf).BrowserView.instances.get(win.uid)
            except Exception:
                form = None
            if form is not None:
                form.TopMost = target
                state["top"] = bool(form.TopMost)
            else:
                win.on_top = target
                state["top"] = bool(win.on_top)

        _run_on_ui_thread(win, _apply)
        return state["top"]

    def openLogsFolder(self) -> bool:
        log_dir = os.path.dirname(get_log_path())
        os.makedirs(log_dir, exist_ok=True)
        try:
            os.startfile(log_dir)
            LOGGER.info("Opened logs folder: %s", log_dir)
            return True
        except Exception as exc:
            LOGGER.warning("Could not open logs folder %s: %s", log_dir, exc)
            return False


def run_desktop_window(url: str, server: ThreadingStudioServer) -> int:
    """Run local HTTP backend cleanly behind a native Edge WebView2 desktop window."""
    global _desktop_window
    import webview

    srv_thread = threading.Thread(target=server.serve_forever, daemon=True)
    srv_thread.start()

    api = StudioDesktopApi()
    _desktop_window = cast(Any, webview).create_window(
        "Fallout 4 — Keybind Studio",
        url=url,
        js_api=api,
        width=1480,
        height=940,
        min_size=(960, 680),
        background_color="#0c0f14",
        text_select=True,
    )
    try:
        webview.start(gui="edgechromium")
    finally:
        _desktop_window = None
        server.shutdown()
        server.server_close()
    return 0


def main() -> int:
    global _active_config
    log_path = setup_logging()
    mode = "exe" if getattr(sys, "frozen", False) else "script"
    LOGGER.info("=== Fallout 4 Keybind Studio starting (%s) -> %s ===", mode, log_path)
    cfg, args = sc.resolve_startup_config()
    if cfg is None:
        LOGGER.info("Startup aborted at folder setup prompt.")
        return 0
    _active_config = cfg

    safe_log(f"Scanning MO2 mods in: {cfg.mo2_dir} (profile: {cfg.profile})")
    safe_log(f"Game folder:         {cfg.game_dir}")
    safe_log(f"Target Settings mod: {cfg.settings_dir}")
    initial_state = gkm.write_snapshot(cfg)
    overlaps = cast(list[dict[str, Any]], initial_state["overlaps"])
    ctrl = cast(dict[str, Any], initial_state.get("controller") or {})
    safe_log(f"Controller detected: {ctrl.get('detectedType') or 'none'} ({ctrl.get('detectedName', 'Unknown')})")
    safe_log(
        f"Scan complete: {initial_state['enabled_count']} enabled mods, "
        f"{len(initial_state['binds'])} binds, "
        f"{initial_state['auto_discovered_count']} auto-scanned, "
        f"{len(initial_state['unbound_mcm'])} unbound MCM, "
        f"{sum(1 for o in overlaps if o.get('severity') == 'warn')} warning conflicts."
    )

    if args.snapshot_only:
        return 0

    _live_pipe.start()
    server, bound_port = start_server(cfg)
    url = f"http://{HOST}:{bound_port}/"
    safe_log(f"Fallout 4 Keybind Studio running at {url}")

    if args.no_browser:
        safe_log("Running in headless server-only mode (--no-browser). Press Ctrl+C to stop.")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            safe_log("\nStopping Fallout 4 Keybind Studio.")
            _live_pipe.stop()
            server.shutdown()
            server.server_close()
        return 0

    try:
        return run_desktop_window(url, server)
    finally:
        _live_pipe.stop()


if __name__ == "__main__":
    sys.exit(main())
