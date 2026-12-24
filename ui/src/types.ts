export type ThemeId =
  | "auto-hud"
  | "pipboy-green"
  | "mojave-amber"
  | "vault-tec"
  | "nuka-quantum"
  | "vault-manual";

export type HumanGameState =
  | "Exploration"
  | "Combat"
  | "Armed"
  | "Stealth"
  | "Workshop"
  | "Scene"
  | "VATS"
  | "Lockpick"
  | "LooksMenu"
  | "QuickContainer"
  | "Scope"
  | "PauseMenu"
  | "Console"
  | "Book"
  | "SitWait";

export type InputFilter = "all" | "pad" | "kbm";

export interface ControlMapEntry {
  event: string;
  context: string;
  context_id: string;
  desc: string;
  subcat: string;
  kb_label: string;
  mouse_label: string;
  pad_label: string;
  source: string;
}

export interface StudioBind {
  mod: string;
  category: string;
  device: string;
  keys: string[];
  action: string;
  note?: string;
  edit?: Record<string, unknown> | null;
}

export interface UnboundMcmEntry {
  mod: string;
  mcm_id: string;
  id: string;
  desc: string;
  edit?: Record<string, unknown> | null;
}

export interface InGameTheme {
  hudHex: string;
  pipboyHex: string;
  paHex: string;
  source: string;
}

export interface StudioState {
  generated_at: string;
  enabled_count: number;
  controlmap_source: string;
  controlmap_contexts?: Record<string, ControlMapEntry[]>;
  binds: StudioBind[];
  unbound_mcm?: UnboundMcmEntry[];
}

export interface LivePipePayload {
  version: number;
  topContext: string;
  contextId: number;
  contextStack: string[];
  openMenus: string[];
  inCombat: boolean;
  inPowerArmor: boolean;
  sneaking: boolean;
  weaponDrawn: boolean;
}

export interface LivePipeSnapshot {
  connected: boolean;
  pipeName: string;
  state: LivePipePayload | null;
  lastUpdate: number;
}

export interface GameStatusResponse {
  gameRunning: boolean;
  processName: string;
  controller?: {
    detectedType: "xbox" | "playstation" | "steam" | null;
    detectedName: string;
  };
  inGameTheme?: InGameTheme | null;
  liveState: LivePipeSnapshot;
}
