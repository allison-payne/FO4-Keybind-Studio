import type { HumanGameState, LivePipePayload, StudioBind } from "../types";

// Transient overlay contexts that shouldn't hijack the cheat-sheet
// when a real gameplay/workshop/menu context sits underneath.
const NOISE_CONTEXTS = new Set([
  "Cursor",
  "LThumbCursor",
  "BasicMenuNav",
  "ThumbNav",
  "VirtualController",
  "DebugOverlay",
  "DebugText",
]);

const DIRECT_CONTEXT_MAP: Record<string, HumanGameState> = {
  Workshop: "Workshop",
  WorkshopAddendum: "Workshop",
  VATS: "VATS",
  VATSPlayback: "VATS",
  Lockpick: "Lockpick",
  LooksMenu: "LooksMenu",
  QuickContainerMenu: "QuickContainer",
  QuickContainerMenuPerk: "QuickContainer",
  Scope: "Scope",
  PauseMenu: "PauseMenu",
  Console: "Console",
  Book: "Book",
  SitWait: "SitWait",
};

export function resolveEffectiveContext(state: LivePipePayload | null): string {
  if (!state) return "MainGameplay";
  const stack = state.contextStack ?? [];
  for (let i = stack.length - 1; i >= 0; i--) {
    const ctx = stack[i];
    if (!NOISE_CONTEXTS.has(ctx)) {
      return ctx;
    }
  }
  return state.topContext || "MainGameplay";
}

export function synthesizeHumanState(state: LivePipePayload | null): HumanGameState {
  if (!state) return "Exploration";
  const eff = resolveEffectiveContext(state);
  const direct = DIRECT_CONTEXT_MAP[eff];
  if (direct) return direct;

  if (state.inCombat) return "Combat";
  if (state.weaponDrawn) return "Armed";
  if (state.sneaking) return "Stealth";
  return "Exploration";
}

export function humanStateToControlMapKey(human: HumanGameState): string {
  switch (human) {
    case "Workshop":
      return "Workshop";
    case "VATS":
      return "VATS";
    case "Lockpick":
      return "Lockpick";
    case "LooksMenu":
      return "LooksMenu";
    case "QuickContainer":
      return "QuickContainerMenu";
    case "Scope":
      return "Scope";
    case "PauseMenu":
      return "PauseMenu";
    case "Console":
      return "Console";
    case "Book":
      return "Book";
    case "SitWait":
      return "SitWait";
    default:
      return "MainGameplay";
  }
}

const BASE_SOURCES = new Set(["Fallout 4 Base (ControlMap)", "Fallout 4 Base (Xbox)"]);

const GAMEPLAY_STATES = new Set<HumanGameState>(["Exploration", "Combat", "Armed", "Stealth"]);

export function isBindRelevantToState(bind: StudioBind, state: HumanGameState): boolean {
  if (BASE_SOURCES.has(bind.mod)) return false;

  const mod = (bind.mod ?? "").toLowerCase();
  const cat = (bind.category ?? "").toLowerCase();
  const note = (bind.note ?? "").toLowerCase();

  const isWorkshop =
    mod.includes("place everywhere") ||
    mod.includes("workshop") ||
    mod.includes("sim settlements") ||
    mod.includes("ss2") ||
    cat.includes("workshop") ||
    cat.includes("settlement") ||
    note.includes("workshop mode");
  if (isWorkshop) return state === "Workshop";

  const isScene =
    mod.includes("aaf") ||
    mod.includes("rapport") ||
    mod.includes("chemistry") ||
    mod.includes("overture") ||
    mod.includes("silhouette") ||
    mod.includes("player idle") ||
    mod.includes("fo4hhs") ||
    mod.includes("high heels") ||
    cat.includes("scene");
  if (isScene) {
    // Allow quick-entry toggle keys during Exploration only if not deep scene controls
    return state === "Scene";
  }

  const isLooksMenu = mod.includes("looksmenu") || note.includes("looksmenu");
  if (isLooksMenu) return state === "LooksMenu";

  // General gameplay / UI mod hotkeys belong in exploration/combat/armed/stealth
  return GAMEPLAY_STATES.has(state);
}

export const QUICK_PEEK_STATES: HumanGameState[] = [
  "Exploration",
  "Combat",
  "Armed",
  "Stealth",
  "Workshop",
  "Scene",
  "LooksMenu",
  "VATS",
  "Lockpick",
  "QuickContainer",
  "PauseMenu",
];
