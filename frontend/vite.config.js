// vite.config.js
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/query": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
      "/ingest_pdf": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
      "/status": {
        target: "http://localhost:8000",
        changeOrigin: true,
      }
    }
  }
});
