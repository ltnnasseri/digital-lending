import { defineConfig } from "vite";
import react from "@vitejs/plugin-react-swc";
import path from "path";

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  server: {
    port: 5173,
    proxy: {
      // Proxy all /api and /health requests from the browser through the Vite
      // dev server to the backend. Inside Docker, host.docker.internal resolves
      // to the Windows/Mac host machine where uvicorn is running.
      "/api": {
        target: process.env.VITE_BACKEND_URL ?? "http://host.docker.internal:8000",
        changeOrigin: true,
      },
      "/health": {
        target: process.env.VITE_BACKEND_URL ?? "http://host.docker.internal:8000",
        changeOrigin: true,
      },
    },
  },
});
