export type PadProfile = "xbox" | "playstation" | "steam";
export type PadProfileMode = "auto" | PadProfile;

export const PAD_SLOTS = [
  "LT",
  "LB",
  "D-Pad Up",
  "D-Pad Down",
  "D-Pad Left",
  "D-Pad Right",
  "L3",
  "View",
  "RT",
  "RB",
  "Y",
  "X",
  "B",
  "A",
  "R3",
  "Menu",
] as const;

export type PadSlot = (typeof PAD_SLOTS)[number];

export const LEFT_SLOTS: PadSlot[] = [
  "LT",
  "LB",
  "View",
  "L3",
  "D-Pad Up",
  "D-Pad Down",
  "D-Pad Left",
  "D-Pad Right",
];

export const RIGHT_SLOTS: PadSlot[] = ["RT", "RB", "Menu", "Y", "X", "B", "A", "R3"];

const GLYPHS: Record<PadProfile, Record<PadSlot, string>> = {
  xbox: {
    LT: "LT",
    LB: "LB",
    RT: "RT",
    RB: "RB",
    A: "A",
    B: "B",
    X: "X",
    Y: "Y",
    L3: "L3",
    R3: "R3",
    View: "View",
    Menu: "Menu",
    "D-Pad Up": "D-Up",
    "D-Pad Down": "D-Down",
    "D-Pad Left": "D-Left",
    "D-Pad Right": "D-Right",
  },
  playstation: {
    LT: "L2",
    LB: "L1",
    RT: "R2",
    RB: "R1",
    A: "✕",
    B: "○",
    X: "□",
    Y: "△",
    L3: "L3",
    R3: "R3",
    View: "Create",
    Menu: "Options",
    "D-Pad Up": "D-Up",
    "D-Pad Down": "D-Down",
    "D-Pad Left": "D-Left",
    "D-Pad Right": "D-Right",
  },
  steam: {
    LT: "L2",
    LB: "L1",
    RT: "R2",
    RB: "R1",
    A: "A",
    B: "B",
    X: "X",
    Y: "Y",
    L3: "L3",
    R3: "R3",
    View: "View",
    Menu: "Menu",
    "D-Pad Up": "D-Up",
    "D-Pad Down": "D-Down",
    "D-Pad Left": "D-Left",
    "D-Pad Right": "D-Right",
  },
};

export function padGlyph(slot: PadSlot, profile: PadProfile): string {
  return GLYPHS[profile][slot] ?? slot;
}

/** Normalize raw XInput label strings from CustomControlMap.txt into canonical PadSlots. */
export function normalizePadToken(raw: string): PadSlot | null {
  const s = raw.trim().toLowerCase();
  if (!s || s === "unbound") return null;
  if (s === "a" || s === "0x1000" || s === "pad 0x1000") return "A";
  if (s === "b" || s === "0x2000" || s === "pad 0x2000") return "B";
  if (s === "x" || s === "0x4000" || s === "pad 0x4000") return "X";
  if (s === "y" || s === "0x8000" || s === "pad 0x8000") return "Y";
  if (s === "lb" || s === "l1" || s === "0x0100" || s === "pad 0x100") return "LB";
  if (s === "rb" || s === "r1" || s === "0x0200" || s === "pad 0x200") return "RB";
  if (s === "lt" || s === "l2" || s === "0x0009" || s === "pad 0x9") return "LT";
  if (s === "rt" || s === "r2" || s === "0x000a" || s === "pad 0xa") return "RT";
  if (s === "l3" || s === "ls" || s === "0x0040" || s === "pad 0x40") return "L3";
  if (s === "r3" || s === "rs" || s === "0x0080" || s === "pad 0x80") return "R3";
  if (s === "view" || s === "back" || s === "select" || s === "0x0020" || s === "pad 0x20")
    return "View";
  if (s === "menu" || s === "start" || s === "0x0010" || s === "pad 0x10") return "Menu";
  if (s.includes("up") || s === "pad 0x1") return "D-Pad Up";
  if (s.includes("down") || s === "pad 0x2") return "D-Pad Down";
  if (s.includes("left") || s === "pad 0x4") return "D-Pad Left";
  if (s.includes("right") || s === "pad 0x8") return "D-Pad Right";
  return null;
}

export function extractPadSlots(label: string): PadSlot[] {
  if (!label || label === "Unbound") return [];
  const out: PadSlot[] = [];
  for (const part of label.split("/")) {
    const slot = normalizePadToken(part);
    if (slot && !out.includes(slot)) out.push(slot);
  }
  return out;
}
