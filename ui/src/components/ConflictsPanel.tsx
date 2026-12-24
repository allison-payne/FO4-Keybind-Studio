import { useMemo, useState } from "react";
import { compactActionLabel } from "../lib/verbMap";
import type { AutoResolveItem, OverlapEntry } from "../types";

interface ConflictsPanelProps {
  overlaps: OverlapEntry[];
  plan: AutoResolveItem[];
  busy: boolean;
  onApplyOne: (target: Record<string, unknown>, newValue: string) => Promise<void>;
  onApplyAll: (changes: Array<{ target: Record<string, unknown>; newValue: string }>) => Promise<void>;
}

export function ConflictsPanel({
  overlaps,
  plan,
  busy,
  onApplyOne,
  onApplyAll,
}: ConflictsPanelProps) {
  const [showInfo, setShowInfo] = useState(false);
  const [pickedKeys, setPickedKeys] = useState<Record<string, string>>({});

  const planById = useMemo(() => {
    const m = new Map<string, AutoResolveItem>();
    for (const item of plan) m.set(item.overlapId, item);
    return m;
  }, [plan]);

  const isWarn = (sev: string) => sev === "warn" || sev === "warning";
  const warnings = overlaps.filter((o) => isWarn(o.severity));
  const infos = overlaps.filter((o) => !isWarn(o.severity));
  const resolvable = plan.filter((p) => p.resolvable);

  const handleApplyAll = async () => {
    const changes = resolvable.map((p) => ({
      target: p.target,
      newValue: pickedKeys[p.overlapId] ?? p.proposedKey,
    }));
    await onApplyAll(changes);
  };

  return (
    <section className="editor-stack">
      <div className="visual-card">
        <div className="visual-hdr">
          <div className="brand-row">
            <h2>Conflicts &amp; Overlap Resolver</h2>
            <span className={`pill-badge ${warnings.length > 0 ? "warn" : "live"}`}>
              {warnings.length} warnings
            </span>
            <span className="pill-badge">{infos.length} safe overlaps</span>
          </div>
          <div className="header-controls">
            <button
              className={`btn ${showInfo ? "active" : ""}`}
              onClick={() => setShowInfo((p) => !p)}
            >
              {showInfo ? "Hide Safe Overlaps" : "Show Safe Overlaps"}
            </button>
            {resolvable.length > 0 && (
              <button className="btn active" disabled={busy} onClick={handleApplyAll}>
                Apply All {resolvable.length} Fixes
              </button>
            )}
          </div>
        </div>

        {warnings.length === 0 ? (
          <div className="empty-note">Zero gameplay warnings! Every overlap left is gesture/context-safe.</div>
        ) : (
          <div className="editor-list">
            {warnings.map((ov) => {
              const fix = planById.get(ov.id);
              const selectedKey = fix ? pickedKeys[ov.id] ?? fix.proposedKey : "";
              return (
                <article className="editor-row warn-row" key={ov.id}>
                  <div className="editor-row-main">
                    <div className="brand-row">
                      <span className="keycap">{ov.key}</span>
                      <span className="pill-badge warn">warning</span>
                      {ov.note && <span className="editor-note">{ov.note}</span>}
                    </div>
                    <div className="editor-mods">
                      {ov.mods.map((m, idx) => (
                        <span className="pill-badge" key={idx}>
                          {m}
                        </span>
                      ))}
                    </div>
                    {fix && (
                      <p className="editor-note">
                        Suggested fix: move <strong>{fix.mod}</strong> ({compactActionLabel(fix.action)}) —{" "}
                        {fix.reason}
                      </p>
                    )}
                  </div>

                  {fix?.resolvable && (
                    <div className="editor-actions">
                      <select
                        value={selectedKey}
                        disabled={busy}
                        onChange={(e) =>
                          setPickedKeys((prev) => ({ ...prev, [ov.id]: e.target.value }))
                        }
                      >
                        {fix.options.map((opt) => (
                          <option key={opt} value={opt}>
                            {opt}
                          </option>
                        ))}
                      </select>
                      <button
                        className="btn active"
                        disabled={busy}
                        onClick={() => onApplyOne(fix.target, selectedKey)}
                      >
                        Fix
                      </button>
                    </div>
                  )}
                </article>
              );
            })}
          </div>
        )}
      </div>

      {showInfo && infos.length > 0 && (
        <div className="visual-card">
          <div className="visual-hdr">
            <h2>Safe / Context-Split Overlaps</h2>
            <span className="pill-badge">{infos.length}</span>
          </div>
          <div className="editor-list">
            {infos.map((ov) => (
              <article className="editor-row" key={ov.id}>
                <div className="editor-row-main">
                  <div className="brand-row">
                    <span className="keycap muted">{ov.key}</span>
                    {ov.note && <span className="editor-note">{ov.note}</span>}
                  </div>
                  <div className="editor-mods">
                    {ov.mods.map((m, idx) => (
                      <span className="pill-badge" key={idx}>
                        {m}
                      </span>
                    ))}
                  </div>
                </div>
              </article>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
