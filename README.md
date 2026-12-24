# Fallout 4 Keybind Studio

A standalone Windows desktop hotkey mapper, conflict auto-resolver, and live configuration editor for **Fallout 4 Mod Organizer 2 (MO2)** setups.

## Features

- **Native Desktop App**: Runs in a dedicated Edge WebView2 window (`pywebview`) with a collapsible sidebar (`Layout`, `Presets`, `Conflicts`, `Bindings & MCM`) and contextual collapsible toolbar—no external browser tab or console window required.
- **Controller Auto-Detection & Multi-Controller Layouts**:
  - Combines Windows RawInput HID (`GetRawInputDeviceList` / `GetRawInputDeviceInfoW`), live `XInputGetState(0..3)`, and browser Gamepad API detection.
  - Supports **Xbox** (`0x045E` & XInput), **PlayStation** (`0x054C` DualShock 3/4, DualSense, DualSense Edge), and **Steam** (`0x28DE` Steam Controller wired/wireless & Steam Deck), prioritizing physical hardware over virtual XInput wrappers.
  - Includes `Auto | Xbox | PlayStation | Steam` switcher pills to preview any controller diagram and translated slot/modal notation (`✕ Cross`, `L1`, `Create / Options`, Steam `Left Trackpad` / `Right Pad Click`) while saving standard XInput values underneath.
- **Automatic Game Mode & Pin On Top**:
  - Polls active processes (`Fallout4.exe`, `Fallout4VR.exe`, `f4se_loader.exe`) and switches into a compact, high-legibility Controller & Keyboard view when the game launches, with an optional **Pin On Top** toggle safely marshaled on the UI thread.
- **5 Visual Theme Presets**:
  - Instant switching via CSS custom properties across surfaces, keys, dialogs, and controller diagrams, persisted in `localStorage`: **Pip-Boy Green**, **Mojave Amber**, **Vault-Tec Blue**, **Nuka Quantum**, and **Vault Manual (Light)**.
- **Smart Conflict Detection & Auto-Resolver**:
  - Distinguishes context-isolated/intentional shares (such as Workshop or Wheel/Favorites overlaps) from real gameplay collisions and proposes deterministic non-colliding key assignments before writing changes.
- **Dynamic Suggestions & Custom Presets**:
  - Generates load-order-aware preset suggestions at startup and lets you snapshot and restore custom layouts (`user_presets.json`), choosing either Mod & MCM hotkeys only or everything including base `CustomControlMap.txt`.
- **Full MO2 & Mod Discovery + Live Editing**:
  - Parses MO2 active modlists, `Interface/Translations/*_en.txt`, `F4SE/CustomControlMap.txt`, `MCM/Settings/Keybinds.json`, `MCM/Config/*/config.json`, `DearModdingUI.toml`, and F4SE `.ini`/`.toml` plugin configs while deduplicating mirrored `PluginHotkeys.ini` entries.
  - Click any keyboard key, mouse slot, controller button, binding row, or unbound MCM action to capture a new bind cleanly.
- **Non-Destructive Overrides, Backups & Rotating Logs**:
  - Writes edits strictly to your configured MO2 override mod (`Settings` or `Overwrite`)—never modifying vanilla game root files—and automatically backs up every modified file to `keybinds_backups/<timestamp>/`.
  - Records startup scans, controller/game transitions, write actions, and unhandled exceptions to rotating UTF-8 logs at `logs/FO4-Keybind-Studio.log` (`1 MB` × `3` backups), accessible via **Paths & Config → Open Logs**.

## Quick Start

### Standalone Executable (Recommended)
1. Download `FO4-Keybind-Studio.exe` from the [GitHub Releases](../../releases) page.
2. Run `FO4-Keybind-Studio.exe`.
3. On first launch (or anytime via **Paths & Config** / `--setup`), select your Fallout 4 folder, MO2 folder, active profile, and target override mod (`Settings` or `Overwrite`).

### Running From Source
1. Install Python `3.12` and create `.venv` with `pywebview`:
   ```powershell
   uv venv .venv --python 3.12
   uv pip install --python .\.venv\Scripts\python.exe pywebview
   ```
2. Launch with `Launch_Keybind_Studio.bat` or run directly:
   ```powershell
   .\.venv\Scripts\python.exe keybinds_studio.py
   ```

### CLI Options
```text
--setup                Open the startup folder configuration dialog before launching
--game-dir <path>      Override Fallout 4 install folder
--mo2-dir <path>       Override Mod Organizer 2 portable folder
--profile <name>       MO2 profile name (default: Default)
--settings-mod <name>  Target MO2 override mod or "Overwrite"
--port <int>           Local HTTP backend port (default: 8742)
--no-browser           Run the local HTTP backend headless without opening WebView2
--snapshot-only        Scan active mods, write Fallout4_Keybinds.html, and exit
```

## Building the Standalone EXE

Run [build_exe.ps1](build_exe.ps1) in PowerShell:

```powershell
.\build_exe.ps1
```

This creates an isolated `.venv` via `uv`, installs `pyinstaller` + `pywebview`, and outputs `dist\FO4-Keybind-Studio.exe`.

## Repository Structure

| File | Purpose |
| --- | --- |
| `keybinds_studio.py` | Desktop app entry point (`pywebview` host), threaded HTTP API, game polling, WinForms UI-thread marshaling, rotating logger |
| `generate_keybinds_map.py` | VFS mod scanner, translation/MCM/F4SE parser, HTML/CSS/SVG/JS studio UI renderer |
| `controller_detect.py` | Windows RawInput HID + XInput hardware classifier (`xbox`, `playstation`, `steam`) |
| `controlmap_manager.py` | `CustomControlMap.txt` parser (all 33 `INPUT_CONTEXT_ID` sections + Section 0 editor) and rebinding writer (`0x..` DX/VK codes) |
| `live_state_pipe.py` | Background `ctypes` client for the `\\.\pipe\FO4KeybindStudio` named pipe (live context snapshots from the F4SE companion DLL) |
| `f4se-plugin/` | Read-only CommonLibF4RD F4SE plugin skeleton streaming `ControlMap` / menu / player state over the named pipe |
| `ROADMAP.md` | Future-state notes (validate live state on Python first, then evaluate a Tauri/TS refactor) |
| `conflict_resolver.py` | Gameplay overlap analyzer and non-colliding key resolver |
| `presets_manager.py` | Load-order preset generator and `user_presets.json` storage |
| `studio_config.py` | Persistent configuration (`keybind_studio_config.json`), CLI args, Tkinter setup dialog |
| `build_exe.ps1` / `Launch_Keybind_Studio.bat` | One-click PyInstaller build script and launcher |

## Development Checks

```powershell
uvx --from pyright pyright
uvx --from ruff ruff check .
uvx --from ruff ruff format --check .
```
