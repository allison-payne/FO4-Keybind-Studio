"""Startup configuration, CLI parsing, and path persistence for FO4 Keybind Studio."""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import sys
from typing import Any, Optional, cast


def get_app_dir() -> str:
    """Return the portable base directory (exe folder when frozen, repo folder otherwise)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def get_config_path() -> str:
    return os.path.join(get_app_dir(), "keybind_studio_config.json")


@dataclasses.dataclass
class StudioConfig:
    game_dir: str = ""
    mo2_dir: str = ""
    profile: str = "Default"
    settings_mod: str = "Settings"
    port: int = 8742

    @property
    def mods_dir(self) -> str:
        return os.path.join(self.mo2_dir, "mods") if self.mo2_dir else ""

    @property
    def profiles_dir(self) -> str:
        return os.path.join(self.mo2_dir, "profiles") if self.mo2_dir else ""

    @property
    def modlist_path(self) -> str:
        return os.path.join(self.mo2_dir, "profiles", self.profile, "modlist.txt") if self.mo2_dir else ""

    @property
    def is_mo2(self) -> bool:
        return bool(self.mo2_dir)

    @property
    def settings_dir(self) -> str:
        if not self.mo2_dir:
            return os.path.join(self.game_dir, "Data") if self.game_dir else ""
        if self.settings_mod.lower() == "overwrite":
            return os.path.join(self.mo2_dir, "overwrite")
        return os.path.join(self.mo2_dir, "mods", self.settings_mod)

    def is_valid(self) -> bool:
        if not (bool(self.game_dir) and os.path.isdir(os.path.join(self.game_dir, "Data"))):
            return False
        if not self.mo2_dir:
            return True
        return os.path.isdir(self.mods_dir) and os.path.isfile(self.modlist_path)

    def to_dict(self) -> dict[str, Any]:
        return {
            "game_dir": self.game_dir,
            "mo2_dir": self.mo2_dir,
            "profile": self.profile,
            "settings_mod": self.settings_mod,
            "port": self.port,
        }


def list_profiles(mo2_dir: str) -> list[str]:
    pdir = os.path.join(mo2_dir, "profiles")
    if not os.path.isdir(pdir):
        return ["Default"]
    out = [
        d
        for d in sorted(os.listdir(pdir))
        if os.path.isdir(os.path.join(pdir, d)) and os.path.isfile(os.path.join(pdir, d, "modlist.txt"))
    ]
    return out or ["Default"]


def list_override_targets(mo2_dir: str, profile: str) -> list[str]:
    targets = ["Settings", "Overwrite"]
    ml = os.path.join(mo2_dir, "profiles", profile, "modlist.txt")
    if os.path.isfile(ml):
        with open(ml, "r", encoding="utf-8", errors="ignore") as f:
            for ln in f:
                s = ln.strip()
                if s.startswith("+") and not s.endswith("_separator"):
                    name = s[1:]
                    if name not in targets and os.path.isdir(os.path.join(mo2_dir, "mods", name)):
                        targets.append(name)
    mods_dir = os.path.join(mo2_dir, "mods")
    if os.path.isdir(mods_dir):
        for name in sorted(os.listdir(mods_dir)):
            if name not in targets and not name.endswith("_separator") and os.path.isdir(os.path.join(mods_dir, name)):
                if any(k in name.lower() for k in ("setting", "patch", "config", "override", "output")):
                    targets.append(name)
    return targets


def detect_defaults() -> StudioConfig:
    cfg = StudioConfig()
    for cand in (
        r"E:\SteamLibrary\steamapps\common\Fallout 4",
        r"C:\Program Files (x86)\Steam\steamapps\common\Fallout 4",
        r"D:\SteamLibrary\steamapps\common\Fallout 4",
        r"C:\SteamLibrary\steamapps\common\Fallout 4",
    ):
        if os.path.isdir(cand) and os.path.isfile(os.path.join(cand, "Fallout4.exe")):
            cfg.game_dir = cand
            break

    for cand in (
        r"E:\MO2 Fallout 4",
        r"C:\Modding\MO2",
        r"D:\MO2 Fallout 4",
    ):
        if os.path.isdir(os.path.join(cand, "mods")) and os.path.isdir(os.path.join(cand, "profiles")):
            cfg.mo2_dir = cand
            break

    if cfg.mo2_dir:
        profs = list_profiles(cfg.mo2_dir)
        cfg.profile = "Default" if "Default" in profs else profs[0]
        if not os.path.isdir(os.path.join(cfg.mo2_dir, "mods", "Settings")):
            cfg.settings_mod = "Overwrite"

    return cfg


def load_saved_config() -> tuple[StudioConfig, bool]:
    path = get_config_path()
    if not os.path.isfile(path):
        return detect_defaults(), False
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw_obj: Any = json.load(f)
        if not isinstance(raw_obj, dict):
            return detect_defaults(), False
        raw = cast(dict[str, Any], raw_obj)
        cfg = StudioConfig(
            game_dir=str(raw.get("game_dir", "")).strip(),
            mo2_dir=str(raw.get("mo2_dir", "")).strip(),
            profile=str(raw.get("profile", "Default")).strip() or "Default",
            settings_mod=str(raw.get("settings_mod", "Settings")).strip() or "Settings",
            port=int(raw.get("port", 8742)),
        )
        return cfg, True
    except Exception:
        return detect_defaults(), False


def save_config(cfg: StudioConfig) -> None:
    path = get_config_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg.to_dict(), f, indent=2)


def validate_paths(cfg: StudioConfig) -> Optional[str]:
    if not cfg.game_dir or not os.path.isdir(cfg.game_dir):
        return f"Fallout 4 folder does not exist: '{cfg.game_dir}'"
    if not os.path.isdir(os.path.join(cfg.game_dir, "Data")):
        return f"Fallout 4 Data folder not found inside '{cfg.game_dir}'"
    if cfg.mo2_dir:
        if not os.path.isdir(cfg.mo2_dir):
            return f"Mod Organizer 2 folder does not exist: '{cfg.mo2_dir}'"
        if not os.path.isdir(cfg.mods_dir):
            return f"MO2 mods folder not found: '{cfg.mods_dir}'"
        if not os.path.isfile(cfg.modlist_path):
            return f"MO2 profile modlist.txt not found: '{cfg.modlist_path}'"
    return None


def show_setup_dialog(initial: StudioConfig) -> Optional[StudioConfig]:
    """Show a clean dark-themed tkinter startup setup dialog to configure Game & MO2 paths."""
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    result: dict[str, Optional[StudioConfig]] = {"cfg": None}

    root = tk.Tk()
    root.title("FO4 Keybind Studio — Startup Configuration")
    root.geometry("680x360")
    root.resizable(False, False)
    root.configure(bg="#141922")

    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("TLabel", background="#141922", foreground="#e6edf5", font=("Segoe UI", 9))
    style.configure("Header.TLabel", background="#141922", foreground="#42fa60", font=("Segoe UI", 12, "bold"))
    style.configure("Hint.TLabel", background="#141922", foreground="#8b9bb4", font=("Segoe UI", 8))
    style.configure("TFrame", background="#141922")
    style.configure("TButton", padding=5)

    frame = ttk.Frame(root, padding=18)
    frame.pack(fill="both", expand=True)

    ttk.Label(frame, text="Fallout 4 Keybind Studio — Folder Setup", style="Header.TLabel").grid(
        row=0, column=0, columnspan=3, sticky="w", pady=(0, 4)
    )
    ttk.Label(
        frame,
        text=(
            "Configure your Fallout 4 game directory, Mod Organizer 2 folder, "
            "active profile, and target Settings override mod."
        ),
        style="Hint.TLabel",
    ).grid(row=1, column=0, columnspan=3, sticky="w", pady=(0, 14))

    game_var = tk.StringVar(value=initial.game_dir)
    mo2_var = tk.StringVar(value=initial.mo2_dir)
    profile_var = tk.StringVar(value=initial.profile or "Default")
    settings_var = tk.StringVar(value=initial.settings_mod or "Settings")
    port_var = tk.StringVar(value=str(initial.port or 8742))

    def refresh_dropdowns(*_args: object) -> None:
        m = mo2_var.get().strip()
        profs = list_profiles(m)
        prof_combo["values"] = profs
        if profile_var.get() not in profs:
            profile_var.set(profs[0])
        targets = list_override_targets(m, profile_var.get())
        set_combo["values"] = targets
        if settings_var.get() not in targets and targets:
            settings_var.set(targets[0])

    def browse_game() -> None:
        d = filedialog.askdirectory(title="Select Fallout 4 Install Folder", initialdir=game_var.get() or None)
        if d:
            game_var.set(os.path.normpath(d))

    def browse_mo2() -> None:
        d = filedialog.askdirectory(title="Select Mod Organizer 2 Portable Folder", initialdir=mo2_var.get() or None)
        if d:
            mo2_var.set(os.path.normpath(d))
            refresh_dropdowns()

    ttk.Label(frame, text="Fallout 4 Folder:").grid(row=2, column=0, sticky="w", pady=5)
    ttk.Entry(frame, textvariable=game_var, width=62).grid(row=2, column=1, sticky="ew", padx=8, pady=5)
    ttk.Button(frame, text="Browse...", command=browse_game).grid(row=2, column=2, pady=5)

    ttk.Label(frame, text="MO2 Folder:").grid(row=3, column=0, sticky="w", pady=5)
    ttk.Entry(frame, textvariable=mo2_var, width=62).grid(row=3, column=1, sticky="ew", padx=8, pady=5)
    ttk.Button(frame, text="Browse...", command=browse_mo2).grid(row=3, column=2, pady=5)

    ttk.Label(frame, text="MO2 Profile:").grid(row=4, column=0, sticky="w", pady=5)
    prof_combo = ttk.Combobox(frame, textvariable=profile_var, state="readonly", width=36)
    prof_combo.grid(row=4, column=1, sticky="w", padx=8, pady=5)
    prof_combo.bind("<<ComboboxSelected>>", refresh_dropdowns)

    ttk.Label(frame, text="Save Edits To Mod:").grid(row=5, column=0, sticky="w", pady=5)
    set_combo = ttk.Combobox(frame, textvariable=settings_var, width=36)
    set_combo.grid(row=5, column=1, sticky="w", padx=8, pady=5)

    ttk.Label(frame, text="Local Web Port:").grid(row=6, column=0, sticky="w", pady=5)
    ttk.Entry(frame, textvariable=port_var, width=12).grid(row=6, column=1, sticky="w", padx=8, pady=5)

    ttk.Label(
        frame,
        text="Tip: Run with --setup anytime (or click 'Paths & Rescan' inside Studio) to change folders.",
        style="Hint.TLabel",
    ).grid(row=7, column=0, columnspan=3, sticky="w", pady=(10, 8))

    btn_row = ttk.Frame(frame)
    btn_row.grid(row=8, column=0, columnspan=3, sticky="e", pady=(6, 0))

    def on_launch() -> None:
        try:
            port = int(port_var.get().strip())
        except ValueError:
            messagebox.showerror("Invalid Port", "Port must be an integer (e.g., 8742).")
            return
        candidate = StudioConfig(
            game_dir=os.path.normpath(game_var.get().strip()),
            mo2_dir=os.path.normpath(mo2_var.get().strip()),
            profile=profile_var.get().strip() or "Default",
            settings_mod=settings_var.get().strip() or "Settings",
            port=port,
        )
        err = validate_paths(candidate)
        if err:
            messagebox.showerror("Invalid Folder Configuration", err)
            return
        save_config(candidate)
        result["cfg"] = candidate
        root.destroy()

    def on_cancel() -> None:
        root.destroy()

    ttk.Button(btn_row, text="Cancel", command=on_cancel).pack(side="right", padx=(8, 0))
    ttk.Button(btn_row, text="Save & Launch Studio", command=on_launch).pack(side="right")

    frame.columnconfigure(1, weight=1)
    mo2_var.trace_add("write", refresh_dropdowns)
    refresh_dropdowns()
    root.mainloop()
    return result["cfg"]


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Fallout 4 Keybind Studio")
    p.add_argument("--game-dir", help="Path to Fallout 4 install folder")
    p.add_argument("--mo2-dir", help="Path to Mod Organizer 2 folder")
    p.add_argument("--profile", help="MO2 profile name (default: Default)")
    p.add_argument("--settings-mod", help="MO2 override mod name or 'Overwrite'")
    p.add_argument("--port", type=int, help="HTTP port for the studio UI (default: 8742)")
    p.add_argument("--setup", action="store_true", help="Open startup folder configuration window before launching")
    p.add_argument("--no-browser", action="store_true", help="Do not open the web browser automatically")
    p.add_argument("--snapshot-only", action="store_true", help="Scan mods, write Fallout4_Keybinds.html, and exit")
    return p.parse_args(argv)


def resolve_startup_config(argv: Optional[list[str]] = None) -> tuple[Optional[StudioConfig], argparse.Namespace]:
    args = parse_args(argv)
    cfg, had_file = load_saved_config()
    cli_supplied = any([args.game_dir, args.mo2_dir, args.profile, args.settings_mod, args.port])

    if args.game_dir:
        cfg.game_dir = os.path.normpath(args.game_dir)
    if args.mo2_dir:
        cfg.mo2_dir = os.path.normpath(args.mo2_dir)
    if args.profile:
        cfg.profile = args.profile
    if args.settings_mod:
        cfg.settings_mod = args.settings_mod
    if args.port:
        cfg.port = args.port

    if cli_supplied and not args.setup and cfg.is_valid():
        save_config(cfg)

    if args.setup or (not had_file and not cli_supplied) or not cfg.is_valid():
        if getattr(args, "no_browser", False):
            if cfg.is_valid():
                save_config(cfg)
            return cfg, args
        chosen = show_setup_dialog(cfg)
        return chosen, args

    return cfg, args
