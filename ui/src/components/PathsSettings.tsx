import { useEffect, useState } from "react";
import type { StudioPathsConfig } from "../types";

interface PathsSettingsProps {
  config?: StudioPathsConfig;
  busy: boolean;
  onSaveConfig: (next: Omit<StudioPathsConfig, "port">) => Promise<void>;
}

export function PathsSettings({ config, busy, onSaveConfig }: PathsSettingsProps) {
  const [gameDir, setGameDir] = useState(config?.game_dir ?? "");
  const [mo2Dir, setMo2Dir] = useState(config?.mo2_dir ?? "");
  const [profile, setProfile] = useState(config?.profile ?? "Default");
  const [settingsMod, setSettingsMod] = useState(config?.settings_mod ?? "Settings");

  useEffect(() => {
    if (!config) return;
    setGameDir(config.game_dir);
    setMo2Dir(config.mo2_dir);
    setProfile(config.profile);
    setSettingsMod(config.settings_mod);
  }, [config]);

  const isMo2 = Boolean(mo2Dir.trim());

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await onSaveConfig({
      game_dir: gameDir.trim(),
      mo2_dir: mo2Dir.trim(),
      profile: profile.trim() || "Default",
      settings_mod: settingsMod.trim() || "Settings",
    });
  };

  return (
    <section className="visual-card">
      <div className="visual-hdr">
        <div className="brand-row">
          <h2>Game &amp; Mod Manager Paths</h2>
          <span className="pill-badge live">
            {isMo2 ? "Mode: MO2" : "Mode: Direct Data (Vortex / Manual)"}
          </span>
          {config?.port && <span className="pill-badge">API :{config.port}</span>}
        </div>
        <span className="pill-badge">Validated before saving</span>
      </div>

      <form className="paths-form" onSubmit={handleSubmit}>
        <label className="field-row">
          <span>Fallout 4 Game Directory</span>
          <input
            className="text-input grow"
            type="text"
            value={gameDir}
            onChange={(e) => setGameDir(e.target.value)}
            required
          />
        </label>
        <label className="field-row">
          <span>Mod Organizer 2 Root (optional)</span>
          <input
            className="text-input grow"
            type="text"
            placeholder="Leave blank for Vortex / manual Fallout 4\Data mode"
            value={mo2Dir}
            onChange={(e) => setMo2Dir(e.target.value)}
          />
        </label>
        {isMo2 && (
          <>
            <label className="field-row">
              <span>Active MO2 Profile</span>
              <input
                className="text-input"
                type="text"
                value={profile}
                onChange={(e) => setProfile(e.target.value)}
              />
            </label>
            <label className="field-row">
              <span>Target Settings / Override Mod</span>
              <input
                className="text-input"
                type="text"
                value={settingsMod}
                onChange={(e) => setSettingsMod(e.target.value)}
              />
            </label>
          </>
        )}

        <div className="header-controls" style={{ justifyContent: "flex-end" }}>
          <button className="btn active" type="submit" disabled={busy}>
            Save Paths &amp; Rescan
          </button>
        </div>
      </form>
    </section>
  );
}
