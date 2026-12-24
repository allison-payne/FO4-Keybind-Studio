import {
  LEFT_SLOTS,
  RIGHT_SLOTS,
  padGlyph,
  type PadProfile,
  type PadProfileMode,
  type PadSlot,
} from "../lib/controllerGlyphs";

export interface SlotBinding {
  verb: string;
  tooltip: string;
  active: boolean;
}

interface ControllerMapProps {
  profile: PadProfile;
  profileMode: PadProfileMode;
  onProfileModeChange: (mode: PadProfileMode) => void;
  slotMap: Map<PadSlot, SlotBinding>;
  detectedName?: string;
}

function SlotPill({
  slot,
  profile,
  binding,
  align,
}: {
  slot: PadSlot;
  profile: PadProfile;
  binding?: SlotBinding;
  align: "left" | "right";
}) {
  const isActive = Boolean(binding?.active);
  return (
    <div
      className={`pad-slot ${align} ${isActive ? "active" : "dimmed"}`}
      title={binding?.tooltip ?? `${slot}: unbound in this context`}
    >
      <span className="keycap">{padGlyph(slot, profile)}</span>
      <span className="pad-slot-verb">{binding?.verb ?? "—"}</span>
    </div>
  );
}

function padShortAct(slotMap: Map<PadSlot, SlotBinding>, slot: PadSlot, fallback: string): string {
  const raw = slotMap.get(slot)?.verb;
  if (!raw) return fallback;
  return raw.split(" / ")[0];
}

function ControllerDiagram({
  profile,
  slotMap,
}: {
  profile: PadProfile;
  slotMap: Map<PadSlot, SlotBinding>;
}) {
  const isActive = (s: PadSlot) => Boolean(slotMap.get(s)?.active);
  const dpadActive =
    isActive("D-Pad Up") ||
    isActive("D-Pad Down") ||
    isActive("D-Pad Left") ||
    isActive("D-Pad Right");

  const nodeFill = (active: boolean) => (active ? "var(--accent-dim)" : "var(--bg)");
  const nodeStroke = (active: boolean, base = "var(--border)") => (active ? "var(--accent)" : base);
  const textFill = (active: boolean, base = "var(--muted)") => (active ? "var(--accent)" : base);

  const bumperHeader = (lbLbl: string, rbLbl: string, ltLbl: string, rtLbl: string) => {
    const lbAct = padShortAct(slotMap, "LB", "—");
    const rbAct = padShortAct(slotMap, "RB", "—");
    const ltAct = padShortAct(slotMap, "LT", "—");
    const rtAct = padShortAct(slotMap, "RT", "—");
    return (
      <>
        <text x="70" y="12" textAnchor="middle" fill={textFill(isActive("LT"))} fontSize="7.8">
          {ltLbl}: {ltAct}
        </text>
        <text x="210" y="12" textAnchor="middle" fill={textFill(isActive("RT"))} fontSize="7.8">
          {rtLbl}: {rtAct}
        </text>
        <rect
          x="32"
          y="18"
          width="76"
          height="16"
          rx="7"
          fill={nodeFill(isActive("LB"))}
          stroke={nodeStroke(isActive("LB"), "var(--accent)")}
          strokeWidth="1.4"
        />
        <text
          x="70"
          y="29"
          textAnchor="middle"
          fill={textFill(isActive("LB"), "var(--fg)")}
          fontSize="7.6"
          fontWeight="700"
        >
          {lbLbl} · {lbAct}
        </text>
        <rect
          x="172"
          y="18"
          width="76"
          height="16"
          rx="7"
          fill={nodeFill(isActive("RB"))}
          stroke={nodeStroke(isActive("RB"), "var(--border)")}
          strokeWidth="1.4"
        />
        <text
          x="210"
          y="29"
          textAnchor="middle"
          fill={textFill(isActive("RB"), "var(--fg)")}
          fontSize="7.6"
          fontWeight="700"
        >
          {rbLbl} · {rbAct}
        </text>
      </>
    );
  };

  if (profile === "playstation") {
    return (
      <svg className="pad-svg" viewBox="0 0 280 200" aria-label="PlayStation Controller Diagram">
        <defs>
          <linearGradient id="padBodyPs" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="var(--surface-2)" />
            <stop offset="100%" stopColor="var(--bg)" />
          </linearGradient>
        </defs>
        {bumperHeader("L1", "R1", "L2", "R2")}
        <path
          d="M50,36 C30,36 16,74 12,132 C9,166 26,184 44,178 C60,172 72,140 94,136 L186,136 C208,140 220,172 236,178 C254,184 271,166 268,132 C264,74 250,36 230,36 Z"
          fill="url(#padBodyPs)"
          stroke="var(--border)"
          strokeWidth="2"
        />
        <rect x="108" y="42" width="64" height="34" rx="6" fill="var(--bg)" stroke="var(--border)" strokeWidth="1.3" />
        <text x="140" y="61" textAnchor="middle" fill="var(--muted)" fontSize="7" fontWeight="600">
          Touchpad
        </text>
        <rect
          x="92"
          y="46"
          width="11"
          height="16"
          rx="3"
          fill={nodeFill(isActive("View"))}
          stroke={nodeStroke(isActive("View"))}
          strokeWidth="1.2"
        />
        <rect
          x="177"
          y="46"
          width="11"
          height="16"
          rx="3"
          fill={nodeFill(isActive("Menu"))}
          stroke={nodeStroke(isActive("Menu"))}
          strokeWidth="1.2"
        />
        <text x="97" y="72" textAnchor="middle" fill={textFill(isActive("View"))} fontSize="6">
          Create
        </text>
        <text x="178" y="72" textAnchor="end" fill={textFill(isActive("Menu"))} fontSize="5.6">
          Opts
        </text>
        <path
          d="M62,56 h12 v12 h12 v12 h-12 v12 h-12 v-12 h-12 v-12 h12 z"
          fill={nodeFill(dpadActive)}
          stroke={nodeStroke(dpadActive)}
          strokeWidth="1.4"
        />
        <circle
          cx="104"
          cy="112"
          r="16"
          fill={nodeFill(isActive("L3"))}
          stroke={nodeStroke(isActive("L3"))}
          strokeWidth="1.6"
        />
        <text x="104" y="115" textAnchor="middle" fill={textFill(isActive("L3"), "var(--fg)")} fontSize="8" fontWeight="700">
          L3
        </text>
        <circle
          cx="176"
          cy="112"
          r="16"
          fill={nodeFill(isActive("R3"))}
          stroke={nodeStroke(isActive("R3"))}
          strokeWidth="1.6"
        />
        <text x="176" y="115" textAnchor="middle" fill={textFill(isActive("R3"), "var(--fg)")} fontSize="8" fontWeight="700">
          R3
        </text>
        <circle cx="140" cy="112" r="8" fill="var(--bg)" stroke="var(--border)" strokeWidth="1.2" />
        <text x="140" y="115" textAnchor="middle" fill="var(--fg)" fontSize="6.5" fontWeight="700">
          PS
        </text>
        <circle cx="212" cy="58" r="9.5" fill={nodeFill(isActive("Y"))} stroke={nodeStroke(isActive("Y"))} strokeWidth="1.4" />
        <text x="212" y="61" textAnchor="middle" fill={textFill(isActive("Y"), "var(--fg)")} fontSize="8" fontWeight="700">
          △
        </text>
        <circle cx="195" cy="74" r="9.5" fill={nodeFill(isActive("X"))} stroke={nodeStroke(isActive("X"))} strokeWidth="1.4" />
        <text x="195" y="77" textAnchor="middle" fill={textFill(isActive("X"), "var(--fg)")} fontSize="8" fontWeight="700">
          □
        </text>
        <circle cx="229" cy="74" r="9.5" fill={nodeFill(isActive("B"))} stroke={nodeStroke(isActive("B"))} strokeWidth="1.4" />
        <text x="229" y="77" textAnchor="middle" fill={textFill(isActive("B"), "var(--fg)")} fontSize="8" fontWeight="700">
          ○
        </text>
        <circle cx="212" cy="90" r="9.5" fill={nodeFill(isActive("A"))} stroke={nodeStroke(isActive("A"))} strokeWidth="1.4" />
        <text x="212" y="93" textAnchor="middle" fill={textFill(isActive("A"), "var(--fg)")} fontSize="8" fontWeight="700">
          ✕
        </text>
        <text x="140" y="160" textAnchor="middle" fill="var(--accent)" fontSize="7.4" fontWeight="600">
          Create x2 = F4SE Menu · L3 + R3 = Slide
        </text>
        <text x="140" y="172" textAnchor="middle" fill="var(--muted)" fontSize="7.2">
          D-Pad = Favorites Wheel
        </text>
      </svg>
    );
  }

  if (profile === "steam") {
    return (
      <svg className="pad-svg" viewBox="0 0 280 200" aria-label="Steam Controller Diagram">
        <defs>
          <linearGradient id="padBodySteam" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="var(--surface-2)" />
            <stop offset="100%" stopColor="var(--bg)" />
          </linearGradient>
        </defs>
        {bumperHeader("LB", "RB", "LT", "RT")}
        <path
          d="M46,36 C26,38 14,76 14,132 C14,168 30,184 48,176 C64,168 78,136 100,132 L180,132 C202,136 216,168 232,176 C250,184 266,168 266,132 C266,76 254,38 234,36 Z"
          fill="url(#padBodySteam)"
          stroke="var(--border)"
          strokeWidth="2"
        />
        <circle cx="64" cy="74" r="24" fill={nodeFill(dpadActive)} stroke={nodeStroke(dpadActive)} strokeWidth="1.6" />
        <line x1="64" y1="54" x2="64" y2="94" stroke="var(--border)" strokeWidth="1.5" />
        <line x1="44" y1="74" x2="84" y2="74" stroke="var(--border)" strokeWidth="1.5" />
        <text x="64" y="77" textAnchor="middle" fill={textFill(dpadActive, "var(--fg)")} fontSize="7.5" fontWeight="700">
          L-Pad
        </text>
        <circle
          cx="216"
          cy="74"
          r="24"
          fill={nodeFill(isActive("R3"))}
          stroke={nodeStroke(isActive("R3"))}
          strokeWidth="1.6"
        />
        <text x="216" y="72" textAnchor="middle" fill={textFill(isActive("R3"), "var(--fg)")} fontSize="7.5" fontWeight="700">
          R-Pad
        </text>
        <text x="216" y="82" textAnchor="middle" fill="var(--muted)" fontSize="6.2">
          Click = R3
        </text>
        <circle cx="140" cy="64" r="10.5" fill="var(--bg)" stroke="var(--border)" strokeWidth="1.5" />
        <text x="140" y="67" textAnchor="middle" fill="var(--fg)" fontSize="6.3" fontWeight="700">
          Steam
        </text>
        <rect
          x="106"
          y="59"
          width="16"
          height="10"
          rx="4"
          fill={nodeFill(isActive("View"))}
          stroke={nodeStroke(isActive("View"))}
          strokeWidth="1.3"
        />
        <text x="114" y="67" textAnchor="middle" fill={textFill(isActive("View"), "var(--fg)")} fontSize="7.5" fontWeight="700">
          &lt;
        </text>
        <rect
          x="158"
          y="59"
          width="16"
          height="10"
          rx="4"
          fill={nodeFill(isActive("Menu"))}
          stroke={nodeStroke(isActive("Menu"))}
          strokeWidth="1.3"
        />
        <text x="166" y="67" textAnchor="middle" fill={textFill(isActive("Menu"), "var(--fg)")} fontSize="7.5" fontWeight="700">
          &gt;
        </text>
        <circle
          cx="98"
          cy="112"
          r="15"
          fill={nodeFill(isActive("L3"))}
          stroke={nodeStroke(isActive("L3"))}
          strokeWidth="1.5"
        />
        <text x="98" y="115" textAnchor="middle" fill={textFill(isActive("L3"), "var(--fg)")} fontSize="7.5" fontWeight="700">
          L3
        </text>
        <circle cx="174" cy="96" r="7" fill={nodeFill(isActive("Y"))} stroke={nodeStroke(isActive("Y"))} strokeWidth="1.2" />
        <text x="174" y="98.5" textAnchor="middle" fill={textFill(isActive("Y"), "var(--fg)")} fontSize="6.5" fontWeight="700">
          Y
        </text>
        <circle cx="161" cy="108" r="7" fill={nodeFill(isActive("X"))} stroke={nodeStroke(isActive("X"))} strokeWidth="1.2" />
        <text x="161" y="110.5" textAnchor="middle" fill={textFill(isActive("X"), "var(--fg)")} fontSize="6.5" fontWeight="700">
          X
        </text>
        <circle cx="187" cy="108" r="7" fill={nodeFill(isActive("B"))} stroke={nodeStroke(isActive("B"))} strokeWidth="1.2" />
        <text x="187" y="110.5" textAnchor="middle" fill={textFill(isActive("B"), "var(--fg)")} fontSize="6.5" fontWeight="700">
          B
        </text>
        <circle cx="174" cy="120" r="7" fill={nodeFill(isActive("A"))} stroke={nodeStroke(isActive("A"))} strokeWidth="1.2" />
        <text x="174" y="122.5" textAnchor="middle" fill={textFill(isActive("A"), "var(--fg)")} fontSize="6.5" fontWeight="700">
          A
        </text>
        <text x="140" y="158" textAnchor="middle" fill="var(--accent)" fontSize="7.3" fontWeight="600">
          L-Pad = Favorites · R-Pad = Look / R3
        </text>
        <text x="140" y="170" textAnchor="middle" fill="var(--muted)" fontSize="7">
          Back Grips (LG / RG): Steam Input custom
        </text>
      </svg>
    );
  }

  return (
    <svg className="pad-svg" viewBox="0 0 280 200" aria-label="Xbox Controller Diagram">
      <defs>
        <linearGradient id="padBodyXbox" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="var(--surface-2)" />
          <stop offset="100%" stopColor="var(--bg)" />
        </linearGradient>
      </defs>
      {bumperHeader("LB", "RB", "LT", "RT")}
      <path
        d="M52,36 C32,36 16,74 12,130 C9,165 26,184 44,178 C62,172 72,140 88,136 L192,136 C208,140 218,172 236,178 C254,184 271,165 268,130 C264,74 248,36 228,36 Z"
        fill="url(#padBodyXbox)"
        stroke="var(--border)"
        strokeWidth="2"
      />
      <circle cx="140" cy="58" r="11" fill="var(--bg)" stroke="var(--accent)" strokeWidth="1.5" />
      <text x="140" y="61" textAnchor="middle" fill="var(--fg)" fontSize="8" fontWeight="700">
        X
      </text>
      <rect
        x="103"
        y="68"
        width="18"
        height="11"
        rx="4"
        fill={nodeFill(isActive("View"))}
        stroke={nodeStroke(isActive("View"))}
        strokeWidth="1.3"
      />
      <text x="112" y="76" textAnchor="middle" fill={textFill(isActive("View"), "var(--fg)")} fontSize="6.5" fontWeight="700">
        View
      </text>
      <rect
        x="159"
        y="68"
        width="18"
        height="11"
        rx="4"
        fill={nodeFill(isActive("Menu"))}
        stroke={nodeStroke(isActive("Menu"))}
        strokeWidth="1.3"
      />
      <text x="168" y="76" textAnchor="middle" fill={textFill(isActive("Menu"), "var(--fg)")} fontSize="6.5" fontWeight="700">
        Menu
      </text>
      <circle
        cx="72"
        cy="76"
        r="18"
        fill={nodeFill(isActive("L3"))}
        stroke={nodeStroke(isActive("L3"))}
        strokeWidth="1.6"
      />
      <text x="72" y="79" textAnchor="middle" fill={textFill(isActive("L3"), "var(--fg)")} fontSize="8" fontWeight="700">
        L3
      </text>
      <path
        d="M98,98 h12 v12 h12 v12 h-12 v12 h-12 v-12 h-12 v-12 h12 z"
        fill={nodeFill(dpadActive)}
        stroke={nodeStroke(dpadActive)}
        strokeWidth="1.5"
      />
      <text x="104" y="119" textAnchor="middle" fill={textFill(dpadActive, "var(--fg)")} fontSize="6.6" fontWeight="700">
        D-Pad
      </text>
      <circle
        cx="174"
        cy="112"
        r="18"
        fill={nodeFill(isActive("R3"))}
        stroke={nodeStroke(isActive("R3"))}
        strokeWidth="1.6"
      />
      <text x="174" y="115" textAnchor="middle" fill={textFill(isActive("R3"), "var(--fg)")} fontSize="8" fontWeight="700">
        R3
      </text>
      <circle cx="212" cy="60" r="9.5" fill={nodeFill(isActive("Y"))} stroke={nodeStroke(isActive("Y"))} strokeWidth="1.4" />
      <text x="212" y="63" textAnchor="middle" fill={textFill(isActive("Y"), "var(--fg)")} fontSize="8" fontWeight="700">
        Y
      </text>
      <circle cx="195" cy="76" r="9.5" fill={nodeFill(isActive("X"))} stroke={nodeStroke(isActive("X"))} strokeWidth="1.4" />
      <text x="195" y="79" textAnchor="middle" fill={textFill(isActive("X"), "var(--fg)")} fontSize="8" fontWeight="700">
        X
      </text>
      <circle cx="229" cy="76" r="9.5" fill={nodeFill(isActive("B"))} stroke={nodeStroke(isActive("B"))} strokeWidth="1.4" />
      <text x="229" y="79" textAnchor="middle" fill={textFill(isActive("B"), "var(--fg)")} fontSize="8" fontWeight="700">
        B
      </text>
      <circle cx="212" cy="92" r="9.5" fill={nodeFill(isActive("A"))} stroke={nodeStroke(isActive("A"))} strokeWidth="1.4" />
      <text x="212" y="95" textAnchor="middle" fill={textFill(isActive("A"), "var(--fg)")} fontSize="8" fontWeight="700">
        A
      </text>
      <text x="140" y="160" textAnchor="middle" fill="var(--accent)" fontSize="7.4" fontWeight="600">
        View x2 = F4SE Menu · Sprint + R3 = Slide
      </text>
      <text x="140" y="172" textAnchor="middle" fill="var(--muted)" fontSize="7.2">
        D-Pad = Favorites Wheel
      </text>
    </svg>
  );
}

export function ControllerMap({
  profile,
  profileMode,
  onProfileModeChange,
  slotMap,
  detectedName,
}: ControllerMapProps) {
  const activeCount = Array.from(slotMap.values()).filter((v) => v.active).length;

  return (
    <section className="visual-card">
      <div className="visual-hdr">
        <div className="brand-row">
          <h2>Controller</h2>
          <span className="pill-badge live">{activeCount} active</span>
          {profileMode === "auto" && detectedName && (
            <span className="pill-badge">{detectedName}</span>
          )}
        </div>
        <div className="header-controls">
          {(["auto", "xbox", "playstation", "steam"] as PadProfileMode[]).map((mode) => (
            <button
              key={mode}
              className={`btn ${profileMode === mode ? "active" : ""}`}
              onClick={() => onProfileModeChange(mode)}
            >
              {mode === "auto"
                ? "Auto"
                : mode === "xbox"
                  ? "Xbox"
                  : mode === "playstation"
                    ? "PS"
                    : "Steam"}
            </button>
          ))}
        </div>
      </div>

      <div className="pad-layout">
        <div className="pad-col">
          {LEFT_SLOTS.map((slot) => (
            <SlotPill
              key={slot}
              slot={slot}
              profile={profile}
              binding={slotMap.get(slot)}
              align="left"
            />
          ))}
        </div>

        <ControllerDiagram profile={profile} slotMap={slotMap} />

        <div className="pad-col">
          {RIGHT_SLOTS.map((slot) => (
            <SlotPill
              key={slot}
              slot={slot}
              profile={profile}
              binding={slotMap.get(slot)}
              align="right"
            />
          ))}
        </div>
      </div>
    </section>
  );
}
