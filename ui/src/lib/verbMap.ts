import type { ControlMapEntry, HumanGameState } from "../types";

export interface ShortVerbInfo {
  verb: string;
  group: "Core" | "Movement" | "Combat" | "Workshop" | "UI" | "System";
}

// Concise 1–2 word labels designed for 0.5-second scannability in Live HUD Mode.
const EVENT_VERBS: Record<string, ShortVerbInfo> = {
  // Main Gameplay
  Forward: { verb: "Forward", group: "Movement" },
  Back: { verb: "Back", group: "Movement" },
  StrafeLeft: { verb: "Left", group: "Movement" },
  StrafeRight: { verb: "Right", group: "Movement" },
  Jump: { verb: "Jump", group: "Movement" },
  Sprint: { verb: "Sprint", group: "Movement" },
  Sneak: { verb: "Sneak", group: "Movement" },
  Run: { verb: "Walk/Run", group: "Movement" },
  ToggleAlwaysRun: { verb: "Auto-Run", group: "Movement" },
  AutoMove: { verb: "Auto-Move", group: "Movement" },
  PrimaryAttack: { verb: "Fire / Hit", group: "Combat" },
  SecondaryAttack: { verb: "ADS / Block", group: "Combat" },
  Melee: { verb: "Bash / Grenade", group: "Combat" },
  ReadyWeapon: { verb: "Reload / Draw", group: "Combat" },
  VATS: { verb: "V.A.T.S.", group: "Combat" },
  Activate: { verb: "Interact", group: "Core" },
  Pipboy: { verb: "Pip-Boy / Light", group: "UI" },
  TogglePOV: { verb: "Camera / Build", group: "Core" },
  Quickkeys: { verb: "Favorites", group: "UI" },
  QuickStats: { verb: "Stats", group: "UI" },
  QuickInventory: { verb: "Inventory", group: "UI" },
  QuickData: { verb: "Data", group: "UI" },
  QuickMap: { verb: "Map", group: "UI" },
  QuickRadio: { verb: "Radio", group: "UI" },
  Quicksave: { verb: "Quicksave", group: "System" },
  Quickload: { verb: "Quickload", group: "System" },
  Pause: { verb: "Pause", group: "System" },
  Screenshot: { verb: "Screenshot", group: "System" },
  Console: { verb: "Console", group: "System" },
  // Common Workshop / Menu Events
  Accept: { verb: "Select / Place", group: "Workshop" },
  Cancel: { verb: "Back / Exit", group: "Workshop" },
  CloseMenu: { verb: "Exit Menu", group: "UI" },
  XButton: { verb: "Scrap / Action", group: "Workshop" },
  YButton: { verb: "Jump / Alt", group: "Workshop" },
  LTrigger: { verb: "Rotate Left", group: "Workshop" },
  RTrigger: { verb: "Rotate Right", group: "Workshop" },
  LShoulder: { verb: "Prev Category", group: "Workshop" },
  RShoulder: { verb: "Next Category", group: "Workshop" },
  AlternateControlsKey: { verb: "Alt Modifier", group: "Workshop" },
  Up: { verb: "Menu Up", group: "UI" },
  Down: { verb: "Menu Down", group: "UI" },
  Left: { verb: "Menu Left", group: "UI" },
  Right: { verb: "Menu Right", group: "UI" },
  // Lockpick / Scope / Wait
  RotatePick: { verb: "Turn Pick", group: "Core" },
  Pick: { verb: "Try Lock", group: "Core" },
  Steady: { verb: "Hold Breath", group: "Combat" },
  StartWait: { verb: "Start Wait", group: "Core" },
};

const WORKSHOP_OVERRIDES: Record<string, ShortVerbInfo> = {
  Accept: { verb: "Place / Select", group: "Workshop" },
  Cancel: { verb: "Store / Back", group: "Workshop" },
  XButton: { verb: "Scrap / Wire", group: "Workshop" },
  LTrigger: { verb: "Rotate Left", group: "Workshop" },
  RTrigger: { verb: "Rotate Right", group: "Workshop" },
  LShoulder: { verb: "Prev Item", group: "Workshop" },
  RShoulder: { verb: "Next Item", group: "Workshop" },
  CloseMenu: { verb: "Exit Build", group: "Workshop" },
  Jump: { verb: "Jump", group: "Movement" },
  AlternateControlsKey: { verb: "Precision Move", group: "Workshop" },
};

export function toShortVerb(entry: ControlMapEntry, state: HumanGameState): ShortVerbInfo {
  if (state === "Workshop" && WORKSHOP_OVERRIDES[entry.event]) {
    return WORKSHOP_OVERRIDES[entry.event];
  }
  if (EVENT_VERBS[entry.event]) {
    return EVENT_VERBS[entry.event];
  }
  if (/^Quickkey\d+$/.test(entry.event)) {
    return { verb: `Fav ${entry.event.replace("Quickkey", "")}`, group: "UI" };
  }
  return {
    verb: entry.event.replace(/([a-z])([A-Z])/g, "$1 $2"),
    group: state === "Workshop" ? "Workshop" : "Core",
  };
}

export function isEntryRelevantToState(entry: ControlMapEntry, state: HumanGameState): boolean {
  if (entry.context !== "MainGameplay") return true;
  const info = toShortVerb(entry, state);
  if (state === "Exploration") {
    return info.group !== "Combat" || entry.event === "ReadyWeapon";
  }
  if (state === "Combat" || state === "Armed") {
    return info.group === "Combat" || info.group === "Movement" || info.group === "Core" || entry.event === "Quickkeys";
  }
  if (state === "Stealth") {
    return info.group === "Movement" || info.group === "Combat" || info.group === "Core";
  }
  return true;
}

export function compactActionLabel(action: string): string {
  const raw = action.trim();

  // DMUI namespaced actions:
  //   "DMUI Action: dearmodding.cs.performance-overlay.toggle" -> "Toggle Performance Overlay"
  //   "DMUI Action: dearmodding.cs.renderdoc.multi-capture" -> "RenderDoc Multi Capture"
  //   "DMUI Action: engine_save_manager.rotating_save" -> "Rotating Save"
  const dmuiMatch = raw.match(/^DMUI\s+Action:\s*(.+)$/i);
  if (dmuiMatch) {
    const segs = dmuiMatch[1]
      .trim()
      .split(".")
      .filter((s) => s && !["dearmodding", "cs", "f4se"].includes(s.toLowerCase()));
    if (segs.length >= 2 && segs[segs.length - 1].toLowerCase() === "toggle") {
      segs.pop();
      segs.unshift("toggle");
    } else if (segs.length >= 2 && segs[0].toLowerCase() === "engine_save_manager") {
      segs.shift();
    }
    const label = segs
      .join(" ")
      .replace(/[_-]+/g, " ")
      .replace(/([a-z0-9])([A-Z])/g, "$1 $2")
      .replace(/\s+/g, " ")
      .trim()
      .split(" ")
      .map((w) => {
        if (w.toLowerCase() === "renderdoc") return "RenderDoc";
        return w.charAt(0).toUpperCase() + w.slice(1);
      })
      .join(" ");
    if (label) return label;
  }

  // AAF compact direction/alt labels so Numpad & PgUp/PgDn stay distinguishable
  const aafNudge = raw.match(/^AAF\s+Nudge\s+Actor\s+([NSEW]{1,2}|North|South|East|West)$/i);
  if (aafNudge) {
    const dir = aafNudge[1].toUpperCase().replace("NORTH", "N").replace("SOUTH", "S").replace("EAST", "E").replace("WEST", "W");
    return `Nudge ${dir}`;
  }
  const aafAlt = raw.match(/^AAF\s+Wizard\s+Alt\s+(Up|Down)/i);
  if (aafAlt) {
    return `Alt ${aafAlt[1]}`;
  }

  // Combo descriptions like "Sprint + Crouch = Slide" -> show the result ("Slide")
  const eqMatch = raw.match(/^[^=]+=\s*(.+)$/);
  if (eqMatch) {
    const rhs = eqMatch[1]
      .replace(/\(.*?\)/g, "")
      .replace(/[()]/g, "")
      .trim();
    if (rhs) return rhs;
  }

  // Auto-scanned code keys look like:
  //   "fo4pool.ini [Keys] iCallPocket"
  //   "PluginHotkeys.ini [Hotkeys] MCM.PACE.PACETeleportAll"
  const autoMatch = raw.match(/^(?:[^\s]+\.(?:ini|toml|json))\s+\[[^\]]+\]\s+(.+)$/i);
  if (autoMatch) {
    let token = autoMatch[1].trim();
    // Keep only the final dotted segment (e.g., MCM.DynamicOutfitSwitcher.combatHotkey -> combatHotkey)
    if (token.includes(".")) {
      const segs = token.split(".").filter(Boolean);
      const ns = segs.length >= 2 ? segs[segs.length - 2] : "";
      token = segs[segs.length - 1];
      // Strip repeated mod acronym prefix like PACE in PACE.PACETeleportAll
      if (ns && token.toLowerCase().startsWith(ns.toLowerCase()) && token.length > ns.length) {
        token = token.slice(ns.length);
      }
    }
    // Strip common Hungarian / INI key prefixes when followed by a capital letter or separator
    token = token
      .replace(/^(?:vk|dx|sc|key|hotkey|btn)[_-]+/i, "")
      .replace(/^[iusbfk](?=[A-Z])/, "")
      .replace(/(?:Hotkey|Keycode|Key|Button|Btn)$/i, "")
      .replace(/[_-]+/g, " ")
      .replace(/([a-z0-9])([A-Z])/g, "$1 $2")
      .replace(/([A-Z]+)([A-Z][a-z])/g, "$1 $2")
      .replace(/\s+/g, " ")
      .trim();

    if (token) {
      const words = token.split(" ").map((w) => {
        if (w.length <= 3 && w === w.toUpperCase()) return w;
        return w.charAt(0).toUpperCase() + w.slice(1);
      });
      return words.length <= 3 ? words.join(" ") : words.slice(0, 3).join(" ");
    }
  }

  const cleaned = raw
    .replace(/\(.*?\)/g, "")
    .replace(/[()]/g, "")
    .replace(/\s*\/\s*/g, " / ")
    .trim();
  const words = cleaned.split(/\s+/);
  const sliced = words.length <= 3 ? words : words.slice(0, 3);
  while (sliced.length > 1 && ["/", "vs", "in", "of", "to", "for", "and", "&"].includes(sliced[sliced.length - 1].toLowerCase())) {
    sliced.pop();
  }
  return sliced.join(" ");
}
