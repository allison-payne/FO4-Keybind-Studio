import { useMemo, useState } from "react";
import { compactActionLabel } from "../lib/verbMap";
import type { StudioBind, UnboundMcmEntry } from "../types";

interface BindingsEditorProps {
  binds: StudioBind[];
  unboundMcm: UnboundMcmEntry[];
  busy: boolean;
  onSaveBind: (target: Record<string, unknown>, newValue: string) => Promise<void>;
}

type BindFilter = "all" | "editable" | "unbound";

export function BindingsEditor({
  binds,
  unboundMcm,
  busy,
  onSaveBind,
}: BindingsEditorProps) {
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<BindFilter>("all");
  const [drafts, setDrafts] = useState<Record<string, string>>({});

  const rows = useMemo(() => {
    const q = query.trim().toLowerCase();
    const out: Array<{
      id: string;
      mod: string;
      device: string;
      action: string;
      rawAction: string;
      note: string;
      value: string;
      edit: Record<string, unknown> | null;
      isUnbound: boolean;
    }> = [];

    if (filter !== "unbound") {
      binds.forEach((b, idx) => {
        const val = b.keys.join(" + ") || "Unbound";
        const edit = (b.edit as Record<string, unknown> | null) ?? null;
        if (filter === "editable" && !edit) return;
        const row = {
          id: edit?.id ? String(edit.id) : `bind-${idx}-${b.mod}`,
          mod: b.mod,
          device: b.device,
          action: compactActionLabel(b.action),
          rawAction: b.action,
          note: b.note ?? "",
          value: val,
          edit,
          isUnbound: val.toLowerCase() === "unbound" || val.toLowerCase() === "none",
        };
        if (
          q &&
          !row.mod.toLowerCase().includes(q) &&
          !row.action.toLowerCase().includes(q) &&
          !row.rawAction.toLowerCase().includes(q) &&
          !row.value.toLowerCase().includes(q)
        ) {
          return;
        }
        out.push(row);
      });
    }

    if (filter === "all" || filter === "unbound" || filter === "editable") {
      unboundMcm.forEach((u, idx) => {
        const edit = (u.edit as Record<string, unknown> | null) ?? null;
        if (filter === "editable" && !edit) return;
        const row = {
          id: edit?.id ? String(edit.id) : `unbound-${idx}-${u.id}`,
          mod: u.mod,
          device: "kb",
          action: compactActionLabel(u.desc),
          rawAction: `${u.mcm_id}.${u.id}: ${u.desc}`,
          note: "MCM keybinds.json (unbound)",
          value: "Unbound",
          edit,
          isUnbound: true,
        };
        if (
          q &&
          !row.mod.toLowerCase().includes(q) &&
          !row.action.toLowerCase().includes(q) &&
          !row.rawAction.toLowerCase().includes(q)
        ) {
          return;
        }
        out.push(row);
      });
    }

    return out;
  }, [binds, unboundMcm, query, filter]);

  return (
    <section className="visual-card">
      <div className="visual-hdr">
        <div className="brand-row">
          <h2>Bindings &amp; MCM Editor</h2>
          <span className="pill-badge live">{rows.length} shown</span>
        </div>
        <div className="header-controls">
          <input
            className="text-input"
            type="search"
            placeholder="Filter mod, action, or key…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          {(["all", "editable", "unbound"] as BindFilter[]).map((f) => (
            <button
              key={f}
              className={`btn ${filter === f ? "active" : ""}`}
              onClick={() => setFilter(f)}
            >
              {f === "all" ? "All" : f === "editable" ? "Editable" : "Unbound MCM"}
            </button>
          ))}
        </div>
      </div>

      <div className="editor-table-wrap">
        <table className="editor-table">
          <thead>
            <tr>
              <th>Mod</th>
              <th>Action</th>
              <th>Device</th>
              <th>Keybind</th>
              <th>Save</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => {
              const draft = drafts[row.id] ?? row.value;
              const dirty = draft.trim() !== row.value.trim();
              return (
                <tr key={row.id} className={row.isUnbound ? "row-dim" : ""}>
                  <td className="cell-mod">{row.mod}</td>
                  <td title={`${row.rawAction}${row.note ? `\n${row.note}` : ""}`}>
                    <strong>{row.action}</strong>
                  </td>
                  <td>
                    <span className="pill-badge">{row.device.toUpperCase()}</span>
                  </td>
                  <td>
                    {row.edit ? (
                      <input
                        className="text-input key-input"
                        type="text"
                        value={draft}
                        disabled={busy}
                        onChange={(e) =>
                          setDrafts((prev) => ({ ...prev, [row.id]: e.target.value }))
                        }
                      />
                    ) : (
                      <span className="keycap muted">{row.value}</span>
                    )}
                  </td>
                  <td>
                    {row.edit ? (
                      <button
                        className={`btn ${dirty ? "active" : ""}`}
                        disabled={busy || !dirty}
                        onClick={() => onSaveBind(row.edit!, draft.trim())}
                      >
                        Save
                      </button>
                    ) : (
                      <span className="editor-note">Read-only</span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
