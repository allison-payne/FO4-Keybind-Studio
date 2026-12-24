# FO4KeybindStudioLive (F4SE Plugin Skeleton)

Read-only F4SE companion plugin that broadcasts live Fallout 4 input context snapshots to **Fallout 4 Keybind Studio** over the Windows named pipe `\\.\pipe\FO4KeybindStudio`.

## What It Emits

Newline-delimited JSON whenever the active state changes (polled at ~150 ms):

```json
{"version":1,"topContext":"Workshop","contextId":16,"contextStack":["MainGameplay","Workshop"],"openMenus":["WorkshopMenu"],"inCombat":false,"inPowerArmor":false,"sneaking":false,"weaponDrawn":false}
```

## Build Notes

This skeleton matches the `xmake` + `commonlibf4rd` setup used by `TimeScaleGuard`.

1. Add or symlink `commonlibf4rd` at `f4se-plugin/lib/commonlibf4rd`.
2. Build with:
   ```powershell
   cd G:\Repositories\FO4-Keybind-Studio\f4se-plugin
   xmake f -m release
   xmake
   ```
3. Verify the exact `ControlMap::contextPriorityStack` / `PlayerCharacter` member names against your checked-out `commonlibf4rd` headers on first compile.
4. Package the built DLL into a dedicated MO2 mod folder under `F4SE/Plugins/FO4KeybindStudioLive.dll`.
