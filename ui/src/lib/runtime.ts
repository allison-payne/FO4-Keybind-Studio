import type { LivePipeSnapshot } from "../types";

interface TauriCoreLike {
  invoke?: <T>(cmd: string, args?: Record<string, unknown>) => Promise<T>;
}

function getTauriInvoke(): (<T>(cmd: string, args?: Record<string, unknown>) => Promise<T>) | null {
  const win = window as unknown as {
    __TAURI__?: { core?: TauriCoreLike };
    __TAURI_INTERNALS__?: TauriCoreLike;
  };
  return win.__TAURI__?.core?.invoke ?? win.__TAURI_INTERNALS__?.invoke ?? null;
}

export function isTauriRuntime(): boolean {
  return getTauriInvoke() !== null;
}

export function apiUrl(path: string): string {
  if (isTauriRuntime()) {
    return `http://127.0.0.1:8742${path.startsWith("/") ? path : `/${path}`}`;
  }
  return path;
}

export async function fetchNativeLiveState(): Promise<LivePipeSnapshot | null> {
  const invoke = getTauriInvoke();
  if (!invoke) return null;
  try {
    return await invoke<LivePipeSnapshot>("get_live_state");
  } catch {
    return null;
  }
}

export async function setOverlayMode(
  alwaysOnTop: boolean,
  clickThrough: boolean,
): Promise<boolean> {
  const invoke = getTauriInvoke();
  if (!invoke) return false;
  try {
    await invoke("set_overlay_mode", { alwaysOnTop, clickThrough });
    return true;
  } catch {
    return false;
  }
}

export async function setWindowOpacity(opacity: number): Promise<boolean> {
  const invoke = getTauriInvoke();
  if (!invoke) return false;
  try {
    await invoke("set_window_opacity", { opacity });
    return true;
  } catch {
    return false;
  }
}
