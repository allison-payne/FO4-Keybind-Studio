export interface KeyBinding {
  verb: string;
  tooltip: string;
  active: boolean;
}

interface KeyboardMapProps {
  keyMap: Map<string, KeyBinding>;
}

const KB_ROWS: Array<Array<{ id: string; label: string; w?: number }>> = [
  [
    { id: "esc", label: "ESC" },
    { id: "f1", label: "F1" },
    { id: "f2", label: "F2" },
    { id: "f3", label: "F3" },
    { id: "f4", label: "F4" },
    { id: "f5", label: "F5" },
    { id: "f6", label: "F6" },
    { id: "f7", label: "F7" },
    { id: "f8", label: "F8" },
    { id: "f9", label: "F9" },
    { id: "f10", label: "F10" },
    { id: "f11", label: "F11" },
    { id: "f12", label: "F12" },
  ],
  [
    { id: "1", label: "1" },
    { id: "2", label: "2" },
    { id: "3", label: "3" },
    { id: "4", label: "4" },
    { id: "5", label: "5" },
    { id: "6", label: "6" },
    { id: "7", label: "7" },
    { id: "8", label: "8" },
    { id: "9", label: "9" },
    { id: "0", label: "0" },
    { id: "backspace", label: "BKSP", w: 1.9 },
  ],
  [
    { id: "tab", label: "TAB", w: 1.4 },
    { id: "q", label: "Q" },
    { id: "w", label: "W" },
    { id: "e", label: "E" },
    { id: "r", label: "R" },
    { id: "t", label: "T" },
    { id: "y", label: "Y" },
    { id: "u", label: "U" },
    { id: "i", label: "I" },
    { id: "o", label: "O" },
    { id: "p", label: "P" },
  ],
  [
    { id: "caps", label: "CAPS", w: 1.6 },
    { id: "a", label: "A" },
    { id: "s", label: "S" },
    { id: "d", label: "D" },
    { id: "f", label: "F" },
    { id: "g", label: "G" },
    { id: "h", label: "H" },
    { id: "j", label: "J" },
    { id: "k", label: "K" },
    { id: "l", label: "L" },
    { id: "enter", label: "ENTER", w: 1.6 },
  ],
  [
    { id: "lshift", label: "LSHIFT", w: 2.2 },
    { id: "z", label: "Z" },
    { id: "x", label: "X" },
    { id: "c", label: "C" },
    { id: "v", label: "V" },
    { id: "b", label: "B" },
    { id: "n", label: "N" },
    { id: "m", label: "M" },
    { id: ",", label: "," },
    { id: ".", label: "." },
    { id: "/", label: "/" },
    { id: "rshift", label: "RSHIFT", w: 2.2 },
  ],
  [
    { id: "lctrl", label: "LCTRL", w: 1.5 },
    { id: "lalt", label: "LALT", w: 1.5 },
    { id: "space", label: "SPACE", w: 6.2 },
    { id: "ralt", label: "RALT", w: 1.5 },
    { id: "rctrl", label: "RCTRL", w: 1.5 },
  ],
];

const NAV_ROWS: Array<Array<{ id: string; label: string }>> = [
  [
    { id: "insert", label: "INS" },
    { id: "home", label: "HOME" },
    { id: "pgup", label: "PGUP" },
  ],
  [
    { id: "delete", label: "DEL" },
    { id: "end", label: "END" },
    { id: "pgdn", label: "PGDN" },
  ],
];

const NUMPAD_ROWS: Array<Array<{ id: string; label: string; w?: number }>> = [
  [
    { id: "numlock", label: "NUM" },
    { id: "numdiv", label: "/" },
    { id: "nummul", label: "*" },
    { id: "numsub", label: "-" },
  ],
  [
    { id: "num7", label: "7" },
    { id: "num8", label: "8" },
    { id: "num9", label: "9" },
    { id: "numadd", label: "+" },
  ],
  [
    { id: "num4", label: "4" },
    { id: "num5", label: "5" },
    { id: "num6", label: "6" },
    { id: "numenter", label: "ENT" },
  ],
  [
    { id: "num1", label: "1" },
    { id: "num2", label: "2" },
    { id: "num3", label: "3" },
    { id: "num0", label: "0" },
  ],
  [
    { id: "numdec", label: ".", w: 1 },
  ],
];

const MOUSE_BTNS = [
  { id: "lmb", label: "LMB" },
  { id: "rmb", label: "RMB" },
  { id: "mmb", label: "MMB" },
  { id: "m4", label: "M4" },
  { id: "m5", label: "M5" },
  { id: "wheelup", label: "Wheel+" },
  { id: "wheeldown", label: "Wheel-" },
];

export function normalizeKeyId(raw: string): string | null {
  const s = raw.trim().toLowerCase();
  if (!s || s === "unbound") return null;
  if (s === "escape" || s === "esc") return "esc";
  if (s === "return" || s === "enter") return "enter";
  if (s === "spacebar" || s === "space") return "space";
  if (s === "left shift" || s === "lshift" || s === "shift") return "lshift";
  if (s === "right shift" || s === "rshift") return "rshift";
  if (s === "left ctrl" || s === "lctrl" || s === "ctrl") return "lctrl";
  if (s === "right ctrl" || s === "rctrl") return "rctrl";
  if (s === "left alt" || s === "lalt" || s === "alt") return "lalt";
  if (s === "right alt" || s === "ralt") return "ralt";
  if (s === "capslock" || s === "caps lock" || s === "caps") return "caps";
  if (s === "backspace" || s === "bksp") return "backspace";
  if (s === "insert" || s === "ins") return "insert";
  if (s === "delete" || s === "del") return "delete";
  if (s === "home") return "home";
  if (s === "end") return "end";
  if (s === "pgup" || s === "pageup" || s === "page up") return "pgup";
  if (s === "pgdn" || s === "pagedown" || s === "page down") return "pgdn";
  // Numpad aliases (Fallout 4 / MCM / INI naming variants)
  const compact = s.replace(/\s+/g, "");
  const numMatch = compact.match(/^(?:numpad|num|np)[_-]*([0-9])$/);
  if (numMatch) return `num${numMatch[1]}`;
  if (compact === "numlock") return "numlock";
  if (compact === "numpad/" || compact === "num/" || compact === "divide" || compact === "numpaddivide") return "numdiv";
  if (compact === "numpad*" || compact === "num*" || compact === "multiply" || compact === "numpadmultiply") return "nummul";
  if (compact === "numpad-" || compact === "num-" || compact === "subtract" || compact === "numpadsubtract") return "numsub";
  if (compact === "numpad+" || compact === "num+" || compact === "add" || compact === "numpadadd") return "numadd";
  if (compact === "numpad." || compact === "num." || compact === "decimal" || compact === "numpaddecimal") return "numdec";
  if (compact === "numpadenter" || compact === "numenter") return "numenter";
  // Mouse aliases
  if (s === "mouse1" || s === "left mouse" || s === "lmb" || s === "mouse 0x0") return "lmb";
  if (s === "mouse2" || s === "right mouse" || s === "rmb" || s === "mouse 0x1") return "rmb";
  if (s === "mouse3" || s === "middle mouse" || s === "mmb" || s === "mouse 0x2") return "mmb";
  if (s === "mouse4" || s === "m4" || s === "mouse 0x3") return "m4";
  if (s === "mouse5" || s === "m5" || s === "mouse 0x4") return "m5";
  if (s.includes("wheel up") || s === "wheelup") return "wheelup";
  if (s.includes("wheel down") || s === "wheeldown") return "wheeldown";
  if (s.startsWith("up")) return "up";
  if (s.startsWith("down")) return "down";
  if (s.startsWith("left")) return "left";
  if (s.startsWith("right")) return "right";
  if (s.length === 1 || /^f\d{1,2}$/.test(s) || s === "tab") return s;
  return null;
}

export function KeyboardMap({ keyMap }: KeyboardMapProps) {
  const activeCount = KB_ROWS.flat().filter((k) => keyMap.get(k.id)?.active).length;

  return (
    <section className="visual-card kb-card">
      <div className="visual-hdr">
        <div className="brand-row">
          <h2>Keyboard</h2>
          <span className="pill-badge live">{activeCount} active</span>
        </div>
        <span className="pill-badge">Hover any key for details</span>
      </div>

      <div className="kb-grid">
        {KB_ROWS.map((row, rIdx) => (
          <div className="kb-row" key={rIdx}>
            {row.map((k) => {
              const binding = keyMap.get(k.id);
              const isActive = Boolean(binding?.active);
              return (
                <div
                  key={k.id}
                  className={`kb-key ${isActive ? "active" : "dimmed"}`}
                  style={{ flex: k.w ?? 1 }}
                  title={binding?.tooltip ?? `${k.label}: unbound in this context`}
                >
                  <span className="kb-label">{k.label}</span>
                  {isActive && (
                    <span className="kb-verb">{binding?.verb.split(" / ")[0]}</span>
                  )}
                </div>
              );
            })}
          </div>
        ))}
      </div>
    </section>
  );
}

export function NumpadMouseMap({ keyMap }: KeyboardMapProps) {
  const numActive =
    NAV_ROWS.flat().filter((k) => keyMap.get(k.id)?.active).length +
    NUMPAD_ROWS.flat().filter((k) => keyMap.get(k.id)?.active).length;
  const mouseActive = MOUSE_BTNS.filter((m) => keyMap.get(m.id)?.active).length;

  return (
    <section className="visual-card numpad-card">
      <div className="visual-hdr">
        <div className="brand-row">
          <h2>Nav, Numpad &amp; Mouse</h2>
          <span className="pill-badge live">{numActive + mouseActive} active</span>
        </div>
      </div>

      <div className="kb-side-col">
        <div className="nav-grid" aria-label="Navigation Keys">
          {NAV_ROWS.map((row, rIdx) => (
            <div className="kb-row" key={rIdx}>
              {row.map((k) => {
                const binding = keyMap.get(k.id);
                const isActive = Boolean(binding?.active);
                return (
                  <div
                    key={k.id}
                    className={`kb-key nav-key ${isActive ? "active" : "dimmed"}`}
                    style={{ flex: 1 }}
                    title={binding?.tooltip ?? `${k.label}: unbound in this context`}
                  >
                    <span className="kb-label">{k.label}</span>
                    {isActive && (
                      <span className="kb-verb">{binding?.verb.split(" / ")[0]}</span>
                    )}
                  </div>
                );
              })}
            </div>
          ))}
        </div>

        <div className="numpad-grid" aria-label="Numpad">
          {NUMPAD_ROWS.map((row, rIdx) => (
            <div className="kb-row" key={rIdx}>
              {row.map((k) => {
                const binding = keyMap.get(k.id);
                const isActive = Boolean(binding?.active);
                return (
                  <div
                    key={k.id}
                    className={`kb-key num-key ${isActive ? "active" : "dimmed"}`}
                    style={{ flex: k.w ?? 1 }}
                    title={binding?.tooltip ?? `Numpad ${k.label}: unbound in this context`}
                  >
                    <span className="kb-label">{k.label}</span>
                    {isActive && (
                      <span className="kb-verb">{binding?.verb.split(" / ")[0]}</span>
                    )}
                  </div>
                );
              })}
            </div>
          ))}
        </div>
      </div>

      <div className="mouse-row" aria-label="Mouse">
        {MOUSE_BTNS.map((m) => {
          const binding = keyMap.get(m.id);
          const isActive = Boolean(binding?.active);
          return (
            <div
              key={m.id}
              className={`mouse-key ${isActive ? "active" : "dimmed"}`}
              title={binding?.tooltip ?? `${m.label}: unbound in this context`}
            >
              <span className="kb-label">{m.label}</span>
              {isActive && <span className="kb-verb">{binding?.verb.split(" / ")[0]}</span>}
            </div>
          );
        })}
      </div>
    </section>
  );
}
