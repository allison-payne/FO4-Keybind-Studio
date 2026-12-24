import { useState } from "react";
import type { PresetEntry } from "../types";

interface PresetsPanelProps {
  presets: PresetEntry[];
  busy: boolean;
  onApplyPreset: (presetId: string) => Promise<void>;
  onCreatePreset: (name: string, desc: string, scope: string) => Promise<void>;
  onDeletePreset: (presetId: string) => Promise<void>;
}

export function PresetsPanel({
  presets,
  busy,
  onApplyPreset,
  onCreatePreset,
  onDeletePreset,
}: PresetsPanelProps) {
  const [name, setName] = useState("");
  const [desc, setDesc] = useState("");
  const [scope, setScope] = useState<"mods_only" | "all">("mods_only");

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    await onCreatePreset(name.trim(), desc.trim(), scope);
    setName("");
    setDesc("");
  };

  const suggested = presets.filter((p) => p.source !== "user");
  const userPresets = presets.filter((p) => p.source === "user");

  return (
    <section className="editor-stack">
      <div className="visual-card">
        <div className="visual-hdr">
          <h2>Save Current Loadout as Preset</h2>
          <span className="pill-badge">Backed up automatically</span>
        </div>
        <form className="editor-form-row" onSubmit={handleCreate}>
          <input
            className="text-input"
            type="text"
            placeholder="Preset name (e.g. Controller Cozy)"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
          />
          <input
            className="text-input grow"
            type="text"
            placeholder="Short description (optional)"
            value={desc}
            onChange={(e) => setDesc(e.target.value)}
          />
          <select value={scope} onChange={(e) => setScope(e.target.value as "mods_only" | "all")}>
            <option value="mods_only">Mod Hotkeys Only</option>
            <option value="all">All Editable Binds</option>
          </select>
          <button className="btn active" type="submit" disabled={busy || !name.trim()}>
            Save Preset
          </button>
        </form>
      </div>

      <div className="visual-card">
        <div className="visual-hdr">
          <h2>Suggested Load-Order Presets</h2>
          <span className="pill-badge live">{suggested.length}</span>
        </div>
        {suggested.length === 0 ? (
          <div className="empty-note">No suggested presets available for this load order.</div>
        ) : (
          <div className="editor-list">
            {suggested.map((p) => (
              <article className="editor-row" key={p.id}>
                <div className="editor-row-main">
                  <div className="brand-row">
                    <strong>{p.name}</strong>
                    <span className="pill-badge live">
                      {p.changes.length} {p.changes.length === 1 ? "change" : "changes"}
                    </span>
                  </div>
                  <p className="editor-note">{p.desc}</p>
                  {p.changes.length > 0 && (
                    <div className="preset-preview">
                      {p.changes.slice(0, 4).map((ch, idx) => (
                        <div className="editor-note" key={idx}>
                          • {ch.label}
                        </div>
                      ))}
                      {p.changes.length > 4 && (
                        <div className="editor-note">…and {p.changes.length - 4} more</div>
                      )}
                    </div>
                  )}
                </div>
                <div className="editor-actions">
                  <button className="btn active" disabled={busy} onClick={() => onApplyPreset(p.id)}>
                    Apply Preset
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </div>

      <div className="visual-card">
        <div className="visual-hdr">
          <h2>Your Saved Presets</h2>
          <span className="pill-badge">{userPresets.length}</span>
        </div>
        {userPresets.length === 0 ? (
          <div className="empty-note">No custom presets saved yet — snapshot your current setup above!</div>
        ) : (
          <div className="editor-list">
            {userPresets.map((p) => (
              <article className="editor-row" key={p.id}>
                <div className="editor-row-main">
                  <div className="brand-row">
                    <strong>{p.name}</strong>
                    <span className="pill-badge">{p.changes.length} changes</span>
                  </div>
                  {p.desc && <p className="editor-note">{p.desc}</p>}
                </div>
                <div className="editor-actions">
                  <button className="btn active" disabled={busy} onClick={() => onApplyPreset(p.id)}>
                    Apply
                  </button>
                  <button className="btn" disabled={busy} onClick={() => onDeletePreset(p.id)}>
                    Delete
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
