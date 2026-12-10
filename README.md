# Fallout 4 Keybind Studio

Standalone desktop visual hotkey map, conflict resolver, and live configuration editor for Fallout 4 Mod Organizer 2 setups.

## Features
- **Native Desktop Window**: Launches directly as a windowed desktop app powered by Edge WebView2 (no browser tabs or console window needed).
- **Auto-Scans on Startup (+ Live Rescan)**: Scans MO2 active mods, `Settings`/`Overwrite`, `Interface/Translations/*_en.txt`, `MCM/Config/*/keybinds.json`, `DearModdingUI.toml`, and newly installed F4SE `.ini`/`.toml` & MCM hotkey mods automatically while deduplicating mirrored `PluginHotkeys.ini` entries.
- **One-Click Conflict Auto-Resolver**: Classifies intentional/context-isolated shares (`Workshop`, `LooksMenu`, `Wheel Menu <-> Favorites`) separately from real gameplay collisions, and previews deterministic non-colliding fixes with automatic backups before applying.
- **Remap Default Fallout 4 Controls**: Edits `F4SE/CustomControlMap.txt` inside your MO2 override mod (`Settings` or `Overwrite`) so movement, combat, Quickkeys 1-12, Pip-Boy shortcuts, and system keys can all be rebound cleanly without modifying vanilla game files.
- **Standalone Executable + Startup Folder Config**: Prompts to configure Fallout 4 install folder, MO2 folder, active profile, and target Settings mod on first launch (or `--setup`), or accepts CLI flags (`--game-dir`, `--mo2-dir`, `--profile`, `--settings-mod`, `--port`).
- **Automatic Backups**: Every edit, conflict fix, or preset backs up touched files under `keybinds_backups/<timestamp>/`.

## Usage
- Double-click `dist\FO4-Keybind-Studio.exe` (or run `Launch_Keybind_Studio.bat`).
- Pass `--setup` anytime to reopen the folder configuration dialog, or click **Paths & Config** inside the app (with native folder Browse buttons).

## Building Standalone EXE
```powershell
.\build_exe.ps1
```
Produces `dist\FO4-Keybind-Studio.exe`.
