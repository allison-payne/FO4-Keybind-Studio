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
          <h2>MO2 &amp; Game Paths</h2>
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
          <span>Mod Organizer 2 Instance Root</span>
          <input
            className="text-input grow"
            type="text"
            value={mo2Dir}
            onChange={(e) => setMo2Dir(e.target.value)}
            required
          />
        </label>
        <label className="field-row">
          <span>Active MO2 Profile</span>
          <input
            className="text-input"
            type="text"
            value={profile}
            onChange={(e) => setProfile(e.target.value)}
            required
          />
        </label>
        <label className="field-row">
          <span>Target Settings / Override Mod</span>
          <input
            className="text-input"
            type="text"
            value={settingsMod}
            onChange={(e) => setSettingsMod(e.target.value)}
            required
          />
        </label>

        <div className="header-controls" style={{ justifyContent: "flex-end" }}>
          <button className="btn active" type="submit" disabled={busy}>
            Save Paths &amp; Rescan
          </button>
        </div>
      </form>
    </section>
  );
}
