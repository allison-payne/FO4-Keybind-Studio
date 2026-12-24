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

export type StudioTab = "live" | "conflicts" | "presets" | "bindings" | "paths";

export interface OverlapEntry {
  id: string;
  key: string;
  device: string;
  mods: string[];
  severity: "warning" | "info" | string;
  note?: string;
}

export interface AutoResolveItem {
  overlapId: string;
  conflictKey: string;
  resolvable: boolean;
  mod: string;
  action: string;
  target: Record<string, unknown>;
  currentKey: string;
  proposedKey: string;
  options: string[];
  reason: string;
}

export interface PresetChange {
  label: string;
  target: Record<string, unknown>;
}

export interface PresetEntry {
  id: string;
  name: string;
  desc: string;
  source: "suggested" | "user" | string;
  changes: PresetChange[];
}

export interface StudioPathsConfig {
  game_dir: string;
  mo2_dir: string;
  profile: string;
  settings_mod: string;
  port: number;
}

export interface StudioState {
  generated_at: string;
  enabled_count: number;
  auto_discovered_count?: number;
  mcm_file_count?: number;
  controlmap_source: string;
  controlmap_contexts?: Record<string, ControlMapEntry[]>;
  binds: StudioBind[];
  unbound_mcm?: UnboundMcmEntry[];
  overlaps?: OverlapEntry[];
  auto_resolve_plan?: AutoResolveItem[];
  presets?: PresetEntry[];
  free_keys?: string[];
  config?: StudioPathsConfig;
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
