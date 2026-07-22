import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In Docker Compose the API is reachable as http://api:8000; for local `npm run dev`
// it's http://localhost:8000. Override with VITE_API_TARGET.
const target = process.env.VITE_API_TARGET || "http://localhost:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    port: 5173,
    proxy: {
      "/api": { target, changeOrigin: true },
      "/health": { target, changeOrigin: true },
      "/ws": { target, changeOrigin: true, ws: true },
    },
  },
});
