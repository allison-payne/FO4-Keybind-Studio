# Future State & Refactoring Roadmap

This document captures the agreed UX and migration direction for **Fallout 4 Keybind Studio** now that the live named-pipe bridge (`\\.\pipe\FO4KeybindStudio`) is validated end-to-end.

## Core Design Principle: Two Distinct Modes

1. **Editor Mode (Pre-Launch / Alt-Tabbed)**
   - Full keyboard & controller diagrams, conflict resolver, preset manager, raw INI/MCM/`CustomControlMap.txt` editing, and MO2 path settings.
2. **Live Game Mode / HUD Cheat-Sheet (Second Monitor / Pinned Overlay)**
   - Zero editing chrome, zero verbose essays, pure **0.5-second scannability** driven by `\\.\pipe\FO4KeybindStudio`.
   - **Short Action Verbs Only (1–2 words):** Display `Rotate L`, `Store`, `Scrap`, `Bash / Grenade`, `VATS`, `Reload` on keycaps and cheat-sheet rows; keep full descriptions, tap/hold rules, and mod names inside hover tooltips.
   - **Dim Irrelevant Keys, Highlight Active:** Fade keys not active in the current context down so eyes snap straight to the keys/buttons that actually do something right now.
   - **Intent-Grouped Action Strip:** Compact `[Keycap] Short Verb` rows grouped by intent (*Core*, *Movement*, *Combat*, *Workshop*, *Mod Hotkeys*) rather than mod name.
   - **Human State Synthesis:** Map raw `ControlMap::INPUT_CONTEXT_ID` + `PlayerCharacter` flags into real player states:
     - Direct contexts: `Workshop`, `VATS`, `Lockpick`, `LooksMenu`, `QuickContainerMenu`, `PauseMenu`, `Scope`, `SitWait`, `Book`, `Console`
     - Inside `MainGameplay`: `inCombat` → **Combat**, `weaponDrawn` → **Armed**, `sneaking` → **Stealth**, otherwise → **Exploration**
     - **Overlay Noise Filter:** Ignore transient `Cursor` / `DearModdingUI_Frame` overlays when a real gameplay/workshop/menu context sits underneath so the cheat-sheet doesn't flicker.
   - **Single-Click Peek & Pin:** Quick top pills (`Auto` · `Explore` · `Combat` · `Armed` · `Stealth` · `Workshop` · `VATS` · `Lockpick`) let you peek at another state without losing auto-follow.

## Phased Migration Plan

Never rewrite the frontend and backend in the same pass:

- **Phase 1 — Vite + React + TypeScript Frontend (`ui/`)** *(Current)*
  - Scaffold a real typed frontend consuming the **existing Python HTTP API** (`http://127.0.0.1:8742`) via Vite dev proxy.
  - Shared TypeScript contract (`src/types.ts`) for `/api/state`, `/api/game-status`, and `/api/live-state`.
  - Keep all 5 CSS-variable themes (`Pip-Boy Green`, `Mojave Amber`, `Vault-Tec Blue`, `Nuka Quantum`, `Vault Manual`).
- **Phase 2 — Game Mode v2 + Interactive Maps**
  - Port the interactive controller (Xbox / PlayStation / Steam glyphs) and keyboard/numpad/mouse visual maps into typed React components with dim-inactive highlighting and short-verb callouts.
  - Port Editor Mode tabs (Presets, Conflicts, Bindings & MCM, Paths).
  - **Planned feature — Auto-Match In-Game Pip-Boy / HUD Theme:** Read `fPipboyEffectColorR/G/B` and `fHUDColorR/G/B` from `Fallout4Prefs.ini` (and optionally stream live changes over `\\.\pipe\FO4KeybindStudio` from `FO4KeybindStudioLive.dll`) to expose an **"Auto: In-Game HUD"** theme option alongside the 5 built-in themes.
- **Phase 3 — Tauri v2 (Rust) Desktop Shell**
  - Wrap `ui/` in Tauri v2 (reusing Edge WebView2), port the named-pipe reader, process/controller detection, and add true **click-through always-on-top overlay** support.
  - **Zero changes to `FO4KeybindStudioLive.dll`** — the named-pipe protocol stays strictly newline-delimited JSON over `\\.\pipe\FO4KeybindStudio`.
- **Phase 4 — Public Nexus Release**
  - Ship once Game Mode v2's end-game visuals (short-verb cheat sheet + dim-inactive controller/key maps + click-through overlay) feel crisp and effortless in real play.
  - Bundle `FO4KeybindStudioLive.dll` + the Tauri desktop app with clean first-run instructions and zero Python requirement for end users.

## Pipe Message Schema (v1 — Host-Agnostic Contract)

```json
{
  "version": 1,
  "topContext": "Workshop",
  "contextId": 16,
  "contextStack": ["MainGameplay", "Workshop"],
  "openMenus": ["WorkshopMenu"],
  "inCombat": false,
  "inPowerArmor": false,
  "sneaking": false,
  "weaponDrawn": false
}
```
