import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Proxies /api/* directly to the existing Python Keybind Studio backend (port 8742)
// so we can iterate on the React/TS frontend before porting the host shell to Tauri.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8742",
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: "dist",
    emptyOutDir: true,
  },
});
