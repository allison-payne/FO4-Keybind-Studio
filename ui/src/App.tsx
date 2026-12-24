import { useEffect, useMemo, useState } from "react";
import { BindingsEditor } from "./components/BindingsEditor";
import { ConflictsPanel } from "./components/ConflictsPanel";
import { ControllerMap, type SlotBinding } from "./components/ControllerMap";
import {
  KeyboardMap,
  NumpadMouseMap,
  normalizeKeyId,
  type KeyBinding,
} from "./components/KeyboardMap";
import { PathsSettings } from "./components/PathsSettings";
import { PresetsPanel } from "./components/PresetsPanel";
import {
  extractPadSlots,
  type PadProfile,
  type PadProfileMode,
  type PadSlot,
} from "./lib/controllerGlyphs";
import {
  QUICK_PEEK_STATES,
  humanStateToControlMapKey,
  isBindRelevantToState,
  resolveEffectiveContext,
  synthesizeHumanState,
} from "./lib/gameState";
import {
  apiUrl,
  fetchNativeLiveState,
  isTauriRuntime,
  setOverlayMode,
  setWindowOpacity,
} from "./lib/runtime";
import { compactActionLabel, isEntryRelevantToState, toShortVerb } from "./lib/verbMap";
import type {
  ControlMapEntry,
  GameStatusResponse,
  HumanGameState,
  InGameTheme,
  InputFilter,
  LivePipeSnapshot,
  StudioBind,
  StudioPathsConfig,
  StudioState,
  StudioTab,
  ThemeId,
  UnboundMcmEntry,
} from "./types";

type LayoutMode = "both" | "maps" | "sheet";

const THEME_OPTIONS: Array<{ id: ThemeId; label: string }> = [
  { id: "auto-hud", label: "Auto: In-Game HUD" },
  { id: "pipboy-green", label: "Pip-Boy Green" },
  { id: "mojave-amber", label: "Mojave Amber" },
  { id: "vault-tec", label: "Vault-Tec Blue" },
  { id: "nuka-quantum", label: "Nuka Quantum" },
  { id: "vault-manual", label: "Vault Manual (Light)" },
];

function hexToRgb(hex: string): [number, number, number] {
  const clean = hex.replace("#", "").trim();
  const full = clean.length === 3 ? clean.split("").map((c) => c + c).join("") : clean;
  const n = parseInt(full, 16);
  if (Number.isNaN(n)) return [57, 255, 106];
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

function applyAutoHudVars(root: HTMLElement, hex: string): void {
  const [r, g, b] = hexToRgb(hex);
  const mix = (ch: number, base: number, t: number) => Math.round(base + (ch - base) * t);
  const rgb = (br: number, bg: number, bb: number, t: number) =>
    `rgb(${mix(r, br, t)}, ${mix(g, bg, t)}, ${mix(b, bb, t)})`;

  root.style.setProperty("--accent", hex);
  root.style.setProperty("--accent-dim", `rgba(${r}, ${g}, ${b}, 0.16)`);
  root.style.setProperty("--bg", rgb(10, 12, 12, 0.06));
  root.style.setProperty("--surface", rgb(16, 18, 19, 0.08));
  root.style.setProperty("--surface-2", rgb(24, 27, 28, 0.1));
  root.style.setProperty("--key-bg", rgb(26, 30, 31, 0.11));
  root.style.setProperty("--border", `rgba(${r}, ${g}, ${b}, 0.32)`);
  root.style.setProperty("--fg", rgb(244, 247, 248, 0.18));
  root.style.setProperty("--muted", `rgba(${mix(r, 200, 0.45)}, ${mix(g, 206, 0.45)}, ${mix(b, 210, 0.45)}, 0.85)`);
}

function clearAutoHudVars(root: HTMLElement): void {
  for (const v of [
    "--accent",
    "--accent-dim",
    "--bg",
    "--surface",
    "--surface-2",
    "--key-bg",
    "--border",
    "--fg",
    "--muted",
  ]) {
    root.style.removeProperty(v);
  }
}

export default function App() {
  const [theme, setTheme] = useState<ThemeId>(() => {
    const saved = localStorage.getItem("fo4ks_theme") as ThemeId | null;
    return saved && THEME_OPTIONS.some((t) => t.id === saved) ? saved : "pipboy-green";
  });
  const [padProfileMode, setPadProfileMode] = useState<PadProfileMode>(() => {
    const saved = localStorage.getItem("fo4ks_pad_mode") as PadProfileMode | null;
    return saved && ["auto", "xbox", "playstation", "steam"].includes(saved) ? saved : "auto";
  });
  const [layoutMode, setLayoutMode] = useState<LayoutMode>("both");
  const [activeTab, setActiveTab] = useState<StudioTab>("live");
  const [apiBusy, setApiBusy] = useState(false);
  const [toast, setToast] = useState<{ kind: "ok" | "err"; text: string } | null>(null);
  const [alwaysOnTop, setAlwaysOnTop] = useState(false);
  const [clickThrough, setClickThrough] = useState(false);
  const [opacity, setOpacity] = useState<number>(() => {
    const saved = Number(localStorage.getItem("fo4ks_opacity"));
    return Number.isFinite(saved) && saved >= 0.3 && saved <= 1 ? saved : 1;
  });
  const inTauri = isTauriRuntime();
  const [studio, setStudio] = useState<StudioState | null>(null);
  const [gameRunning, setGameRunning] = useState(false);
  const [detectedPad, setDetectedPad] = useState<{
    detectedType: PadProfile | null;
    detectedName: string;
  }>({ detectedType: null, detectedName: "" });
  const [inGameTheme, setInGameTheme] = useState<InGameTheme | null>(null);
  const [showUnboundMcm, setShowUnboundMcm] = useState(false);
  const [liveSnap, setLiveSnap] = useState<LivePipeSnapshot>({
    connected: false,
    pipeName: "\\\\.\\pipe\\FO4KeybindStudio",
    state: null,
    lastUpdate: 0,
  });
  const [autoFollow, setAutoFollow] = useState(true);
  const [peekState, setPeekState] = useState<HumanGameState>("Exploration");
  const [inputFilter, setInputFilter] = useState<InputFilter>("all");
  const [showDimmed, setShowDimmed] = useState(false);
  const [backendError, setBackendError] = useState<string | null>(null);

  const postAction = async (endpoint: string, body: Record<string, unknown>) => {
    setApiBusy(true);
    setToast(null);
    try {
      const res = await fetch(apiUrl(endpoint), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = (await res.json()) as {
        state?: StudioState;
        message?: string;
        error?: string;
      };
      if (!res.ok || data.error) {
        throw new Error(data.error || `HTTP ${res.status}`);
      }
      if (data.state) setStudio(data.state);
      if (data.message) setToast({ kind: "ok", text: data.message });
    } catch (err) {
      setToast({ kind: "err", text: String(err) });
    } finally {
      setApiBusy(false);
    }
  };

  useEffect(() => {
    if (!inTauri) return;
    const win = window as unknown as {
      __TAURI__?: {
        event?: {
          listen?: <T>(
            event: string,
            cb: (ev: { payload: T }) => void,
          ) => Promise<() => void>;
        };
      };
    };
    const listen = win.__TAURI__?.event?.listen;
    if (!listen) return;
    let unlisten: (() => void) | undefined;
    listen<{ alwaysOnTop: boolean; clickThrough: boolean }>("overlay-mode-changed", (ev) => {
      setAlwaysOnTop(ev.payload.alwaysOnTop);
      setClickThrough(ev.payload.clickThrough);
    }).then((fn) => {
      unlisten = fn;
    });
    return () => {
      unlisten?.();
    };
  }, [inTauri]);

  useEffect(() => {
    if (!inTauri) return;
    setWindowOpacity(opacity);
    localStorage.setItem("fo4ks_opacity", String(opacity));
  }, [inTauri, opacity]);

  useEffect(() => {
    const root = document.documentElement;
    root.setAttribute("data-theme", theme === "auto-hud" ? "pipboy-green" : theme);
    if (theme === "auto-hud") {
      const hex = liveSnap.state?.inPowerArmor
        ? inGameTheme?.paHex ?? "#ffd168"
        : inGameTheme?.hudHex ?? inGameTheme?.pipboyHex ?? "#39ff6a";
      applyAutoHudVars(root, hex);
    } else {
      clearAutoHudVars(root);
    }
    localStorage.setItem("fo4ks_theme", theme);
  }, [theme, inGameTheme, liveSnap.state?.inPowerArmor]);

  useEffect(() => {
    localStorage.setItem("fo4ks_pad_mode", padProfileMode);
  }, [padProfileMode]);

  useEffect(() => {
    let cancelled = false;
    let retryTimer: number | undefined;
    const loadState = () => {
      fetch(apiUrl("/api/state"))
        .then((res) => {
          if (!res.ok) throw new Error(`HTTP ${res.status}`);
          return res.json() as Promise<{ state: StudioState }>;
        })
        .then((data) => {
          if (!cancelled) {
            setStudio(data.state);
            setBackendError(null);
          }
        })
        .catch((err) => {
          if (!cancelled) {
            setBackendError(
              inTauri
                ? `Starting local backend… (${String(err)})`
                : `Python backend not reachable on :8742 (${String(err)}). Start Launch_Keybind_Studio.bat --no-browser.`,
            );
            retryTimer = window.setTimeout(loadState, 1200);
          }
        });
    };
    loadState();
    return () => {
      cancelled = true;
      if (retryTimer) window.clearTimeout(retryTimer);
    };
  }, [inTauri]);

  useEffect(() => {
    let cancelled = false;
    const poll = () => {
      if (inTauri) {
        fetchNativeLiveState().then((nativeSnap) => {
          if (!cancelled && nativeSnap) setLiveSnap(nativeSnap);
        });
      }
      fetch(apiUrl("/api/game-status"))
        .then((res) => (res.ok ? (res.json() as Promise<GameStatusResponse>) : null))
        .then((data) => {
          if (!cancelled && data) {
            setGameRunning(data.gameRunning);
            if (!inTauri) setLiveSnap(data.liveState);
            if (data.controller) {
              setDetectedPad({
                detectedType: data.controller.detectedType,
                detectedName: data.controller.detectedName,
              });
            }
            if (data.inGameTheme) {
              setInGameTheme(data.inGameTheme);
            }
          }
        })
        .catch(() => {
          // Keep last known snapshot quietly during backend restarts
        });
    };
    poll();
    const timer = window.setInterval(poll, 1200);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, []);

  const activePadProfile: PadProfile =
    padProfileMode === "auto" ? detectedPad.detectedType ?? "xbox" : padProfileMode;
  const synthesizedState = synthesizeHumanState(liveSnap.connected ? liveSnap.state : null);
  const activeState: HumanGameState = autoFollow && liveSnap.connected ? synthesizedState : peekState;
  const effectiveRawContext = resolveEffectiveContext(liveSnap.state);
  const cmKey = humanStateToControlMapKey(activeState);

  const { groupedEntries, modGroups, slotMap, keyMap } = useMemo(() => {
    const rawList: ControlMapEntry[] = studio?.controlmap_contexts?.[cmKey] ?? [];
    const groups = new Map<string, Array<{ entry: ControlMapEntry; verb: string; relevant: boolean }>>();
    const mods = new Map<string, StudioBind[]>();
    const slots = new Map<PadSlot, SlotBinding>();
    const keys = new Map<string, KeyBinding>();

    for (const entry of rawList) {
      const info = toShortVerb(entry, activeState);
      const relevant = isEntryRelevantToState(entry, activeState);
      const tooltip = `${entry.desc}\nContext: ${entry.context} · Source: ${entry.source}`;

      // Feed visual ControllerMap
      if (relevant) {
        for (const slot of extractPadSlots(entry.pad_label)) {
          if (!slots.has(slot)) {
            slots.set(slot, { verb: info.verb, tooltip, active: true });
          }
        }
        // Feed visual KeyboardMap (keyboard + mouse)
        for (const rawTok of [entry.kb_label, entry.mouse_label]) {
          if (!rawTok || rawTok === "Unbound") continue;
          for (const part of rawTok.split("/")) {
            const keyId = normalizeKeyId(part);
            if (keyId && !keys.has(keyId)) {
              keys.set(keyId, { verb: info.verb, tooltip, active: true });
            }
          }
        }
      }

      const hasPad = entry.pad_label && entry.pad_label !== "Unbound";
      const hasKbm =
        (entry.kb_label && entry.kb_label !== "Unbound") ||
        (entry.mouse_label && entry.mouse_label !== "Unbound");
      if (inputFilter === "pad" && !hasPad) continue;
      if (inputFilter === "kbm" && !hasKbm) continue;
      if (!relevant && !showDimmed) continue;

      const bucket = groups.get(info.group) ?? [];
      bucket.push({ entry, verb: info.verb, relevant });
      groups.set(info.group, bucket);
    }

    // Include context-relevant mod hotkeys (e.g. Place Everywhere in Workshop mode)
    const binds = studio?.binds ?? [];
    for (const bind of binds) {
      if (!isBindRelevantToState(bind, activeState)) continue;

      const verb = compactActionLabel(bind.action);
      const modTooltip = `${bind.mod}: ${bind.action}${bind.note ? `\n${bind.note}` : ""}`;

      // Plot mod hotkeys onto KeyboardMap / ControllerMap
      if (bind.device === "kb" || bind.device === "mouse") {
        const primaryKey = bind.keys[bind.keys.length - 1];
        const keyId = primaryKey ? normalizeKeyId(primaryKey) : null;
        if (keyId && bind.keys.length === 1) {
          const prev = keys.get(keyId);
          keys.set(keyId, {
            verb,
            tooltip: prev ? `${modTooltip}\nBase: ${prev.verb}` : modTooltip,
            active: true,
          });
        }
      } else if (bind.device === "xbox") {
        for (const k of bind.keys) {
          for (const slot of extractPadSlots(k)) {
            if (!slots.has(slot)) {
              slots.set(slot, { verb, tooltip: modTooltip, active: true });
            }
          }
        }
      }

      if (inputFilter === "pad" && bind.device !== "xbox") continue;
      if (inputFilter === "kbm" && bind.device !== "kb" && bind.device !== "mouse") continue;

      const modName = bind.mod || "Mod Hotkeys";
      const bucket = mods.get(modName) ?? [];
      bucket.push(bind);
      mods.set(modName, bucket);
    }

    return {
      groupedEntries: Array.from(groups.entries()),
      modGroups: Array.from(mods.entries()),
      slotMap: slots,
      keyMap: keys,
    };
  }, [studio, cmKey, activeState, inputFilter, showDimmed]);

  const unboundMcmGroups = useMemo(() => {
    const list = studio?.unbound_mcm ?? [];
    const grouped = new Map<string, UnboundMcmEntry[]>();
    for (const item of list) {
      const pseudo: StudioBind = {
        mod: item.mod,
        category: "",
        device: "kb",
        keys: [],
        action: item.desc,
      };
      if (!isBindRelevantToState(pseudo, activeState)) continue;
      const bucket = grouped.get(item.mod) ?? [];
      bucket.push(item);
      grouped.set(item.mod, bucket);
    }
    return Array.from(grouped.entries());
  }, [studio, activeState]);

  const warningCount = (studio?.overlaps ?? []).filter(
    (o) => o.severity === "warn" || o.severity === "warning",
  ).length;

  return (
    <div className="app-shell">
      <header className="hud-header">
        <div className="brand-row">
          <h1>FO4 Keybind Studio</h1>
          <span className={`pill-badge ${liveSnap.connected ? "live" : ""}`}>
            {liveSnap.connected ? "Pipe: Live" : "Pipe: Waiting"}
          </span>
          <span className="pill-badge live">{activeState}</span>
          {gameRunning && <span className="pill-badge">Game Running</span>}
          {liveSnap.state?.inCombat && <span className="pill-badge warn">Combat</span>}
          {liveSnap.state?.inPowerArmor && <span className="pill-badge">Power Armor</span>}
          {liveSnap.state?.sneaking && <span className="pill-badge">Sneaking</span>}
        </div>

        <div className="header-controls">
          {inTauri && (
            <>
              <button
                className={`btn ${alwaysOnTop ? "active" : ""}`}
                onClick={async () => {
                  const next = !alwaysOnTop;
                  if (await setOverlayMode(next, clickThrough)) setAlwaysOnTop(next);
                }}
              >
                {alwaysOnTop ? "Pinned" : "Pin Top"}
              </button>
              <button
                className={`btn ${clickThrough ? "active" : ""}`}
                onClick={async () => {
                  const next = !clickThrough;
                  if (await setOverlayMode(alwaysOnTop, next)) setClickThrough(next);
                }}
                title="Pass mouse clicks straight through to Fallout 4 (Global toggle: Ctrl+Shift+F9)"
              >
                {clickThrough ? "Click-Through ON (Ctrl+Shift+F9)" : "Click-Through (Ctrl+Shift+F9)"}
              </button>
              <label className="opacity-ctl" title="Overlay window opacity">
                <span>{Math.round(opacity * 100)}%</span>
                <input
                  type="range"
                  min={0.3}
                  max={1}
                  step={0.05}
                  value={opacity}
                  onChange={(e) => setOpacity(Number(e.target.value))}
                />
              </label>
            </>
          )}
          <button
            className="btn"
            disabled={apiBusy}
            onClick={() => postAction("/api/rescan", {})}
            title="Rescan active MO2 mods, translations, and ControlMap"
          >
            {apiBusy ? "Working…" : "Rescan"}
          </button>
          <select value={theme} onChange={(e) => setTheme(e.target.value as ThemeId)}>
            {THEME_OPTIONS.map((t) => (
              <option key={t.id} value={t.id}>
                {t.label}
              </option>
            ))}
          </select>
        </div>
      </header>

      <nav className="tab-bar" aria-label="Studio Mode">
        {(
          [
            { id: "live", label: "Live HUD" },
            { id: "conflicts", label: `Conflicts${warningCount ? ` (${warningCount})` : ""}` },
            { id: "presets", label: "Presets" },
            { id: "bindings", label: "Bindings & MCM" },
            { id: "paths", label: "Paths" },
          ] as Array<{ id: StudioTab; label: string }>
        ).map((tab) => (
          <button
            key={tab.id}
            className={`btn ${activeTab === tab.id ? "active" : ""}`}
            onClick={() => setActiveTab(tab.id)}
          >
            {tab.label}
          </button>
        ))}

        {activeTab === "live" && (
          <div className="header-controls" style={{ marginLeft: "auto" }}>
            {(["both", "maps", "sheet"] as LayoutMode[]).map((mode) => (
              <button
                key={mode}
                className={`btn ${layoutMode === mode ? "active" : ""}`}
                onClick={() => setLayoutMode(mode)}
              >
                {mode === "both" ? "Visual + Sheet" : mode === "maps" ? "Maps Only" : "Sheet Only"}
              </button>
            ))}
            <button
              className={`btn ${inputFilter === "all" ? "active" : ""}`}
              onClick={() => setInputFilter("all")}
            >
              All
            </button>
            <button
              className={`btn ${inputFilter === "pad" ? "active" : ""}`}
              onClick={() => setInputFilter("pad")}
            >
              Controller
            </button>
            <button
              className={`btn ${inputFilter === "kbm" ? "active" : ""}`}
              onClick={() => setInputFilter("kbm")}
            >
              KB+M
            </button>
          </div>
        )}
      </nav>

      {toast && (
        <div className={`toast-banner ${toast.kind === "err" ? "err" : "ok"}`}>
          <span>{toast.text}</span>
          <button className="btn" onClick={() => setToast(null)}>
            Dismiss
          </button>
        </div>
      )}

      {activeTab === "live" && (
        <nav className="state-strip" aria-label="Context Peek">
        <button
          className={`btn ${autoFollow ? "active" : ""}`}
          onClick={() => setAutoFollow(true)}
          title="Automatically follow live Fallout 4 context over \\.\pipe\FO4KeybindStudio"
        >
          Auto Follow
        </button>
        {QUICK_PEEK_STATES.map((st) => (
          <button
            key={st}
            className={`btn ${activeState === st && !autoFollow ? "active" : ""}`}
            onClick={() => {
              setAutoFollow(false);
              setPeekState(st);
            }}
          >
            {st}
          </button>
        ))}
        <button
          className={`btn ${showUnboundMcm ? "active" : ""}`}
          style={{ marginLeft: "auto" }}
          onClick={() => setShowUnboundMcm((prev) => !prev)}
          title="Show configurable MCM keybinds.json entries that aren't bound yet"
        >
          Unbound MCM ({unboundMcmGroups.reduce((n, [, list]) => n + list.length, 0)})
        </button>
        <button
          className={`btn ${showDimmed ? "active" : ""}`}
          onClick={() => setShowDimmed((prev) => !prev)}
          title="Show irrelevant context controls dimmed instead of hiding them"
        >
          Show Dimmed
        </button>
      </nav>
      )}

      {backendError && <div className="empty-note">{backendError}</div>}

      {activeTab === "live" && !backendError && (layoutMode === "both" || layoutMode === "maps") && (
        <div className={`maps-grid ${inputFilter === "pad" ? "pad-only" : inputFilter === "kbm" ? "kbm-only" : ""}`}>
          {inputFilter !== "pad" && <KeyboardMap keyMap={keyMap} />}
          <div className={`maps-lower ${inputFilter !== "all" ? "single" : ""}`}>
            {inputFilter !== "kbm" && (
              <ControllerMap
                profile={activePadProfile}
                profileMode={padProfileMode}
                onProfileModeChange={setPadProfileMode}
                slotMap={slotMap}
                detectedName={detectedPad.detectedName}
              />
            )}
            {inputFilter !== "pad" && <NumpadMouseMap keyMap={keyMap} />}
          </div>
        </div>
      )}

      {activeTab === "live" && !backendError && (layoutMode === "both" || layoutMode === "sheet") && (
        <main className="cheat-grid">
          {groupedEntries.map(([groupName, rows]) => (
            <section className="group-card" key={groupName}>
              <h2>
                <span>{groupName}</span>
                <span>{rows.length}</span>
              </h2>
              {rows.map(({ entry, verb, relevant }) => {
                const tooltip = `${entry.desc}\nContext: ${entry.context} · Source: ${entry.source}`;
                return (
                  <div
                    className={`bind-row ${relevant ? "" : "dimmed"}`}
                    key={`${entry.context}-${entry.event}`}
                    title={tooltip}
                  >
                    <span className="bind-verb">{verb}</span>
                    <span className="keycap-group">
                      {inputFilter !== "kbm" && entry.pad_label && entry.pad_label !== "Unbound" && (
                        <span className="keycap">{entry.pad_label}</span>
                      )}
                      {inputFilter !== "pad" && entry.kb_label && entry.kb_label !== "Unbound" && (
                        <span className="keycap muted">{entry.kb_label}</span>
                      )}
                      {inputFilter !== "pad" &&
                        entry.mouse_label &&
                        entry.mouse_label !== "Unbound" && (
                          <span className="keycap muted">{entry.mouse_label}</span>
                        )}
                    </span>
                  </div>
                );
              })}
            </section>
          ))}

          {modGroups.map(([modName, binds]) => (
            <section className="group-card" key={modName}>
              <h2>
                <span>{modName}</span>
                <span>{binds.length}</span>
              </h2>
              {binds.map((bind, idx) => (
                <div
                  className="bind-row"
                  key={`${modName}-${bind.action}-${idx}`}
                  title={`${modName}: ${bind.action}${bind.note ? ` (${bind.note})` : ""}`}
                >
                  <span className="bind-verb">{compactActionLabel(bind.action)}</span>
                  <span className="keycap-group">
                    <span className="keycap">{bind.keys.join(" + ") || "Unbound"}</span>
                  </span>
                </div>
              ))}
            </section>
          ))}
          {showUnboundMcm &&
            unboundMcmGroups.map(([modName, items]) => (
              <section className="group-card" key={`unbound-${modName}`}>
                <h2>
                  <span>{modName} (Unbound)</span>
                  <span>{items.length}</span>
                </h2>
                {items.map((item, idx) => (
                  <div
                    className="bind-row dimmed"
                    key={`${modName}-${item.id}-${idx}`}
                    title={`${item.mcm_id} · ${item.id}: ${item.desc}`}
                  >
                    <span className="bind-verb">{compactActionLabel(item.desc)}</span>
                    <span className="keycap-group">
                      <span className="keycap muted">Unbound</span>
                    </span>
                  </div>
                ))}
              </section>
            ))}
        </main>
      )}

      {activeTab === "conflicts" && !backendError && (
        <ConflictsPanel
          overlaps={studio?.overlaps ?? []}
          plan={studio?.auto_resolve_plan ?? []}
          busy={apiBusy}
          onApplyOne={(target, newValue) => postAction("/api/save-bind", { target, newValue })}
          onApplyAll={(changes) => postAction("/api/apply-changes", { changes })}
        />
      )}

      {activeTab === "presets" && !backendError && (
        <PresetsPanel
          presets={studio?.presets ?? []}
          busy={apiBusy}
          onApplyPreset={(presetId) => postAction("/api/apply-preset", { presetId })}
          onCreatePreset={(name, desc, scope) =>
            postAction("/api/user-presets", { name, desc, scope })
          }
          onDeletePreset={(presetId) => postAction("/api/delete-preset", { presetId })}
        />
      )}

      {activeTab === "bindings" && !backendError && (
        <BindingsEditor
          binds={studio?.binds ?? []}
          unboundMcm={studio?.unbound_mcm ?? []}
          busy={apiBusy}
          onSaveBind={(target, newValue) => postAction("/api/save-bind", { target, newValue })}
        />
      )}

      {activeTab === "paths" && !backendError && (
        <PathsSettings
          config={studio?.config}
          busy={apiBusy}
          onSaveConfig={(next: Omit<StudioPathsConfig, "port">) =>
            postAction("/api/config", next)
          }
        />
      )}

      <footer className="meta-foot">
        <span>
          Raw context: <strong>{effectiveRawContext}</strong> → ControlMap section:{" "}
          <strong>{cmKey}</strong>
        </span>
        <span>
          {studio
            ? `${studio.enabled_count} active mods · ${studio.controlmap_source}`
            : "Waiting for /api/state…"}
        </span>
      </footer>
    </div>
  );
}
