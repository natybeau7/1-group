import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/admin/login": "http://127.0.0.1:8000",
      "/admin/documents": "http://127.0.0.1:8000",
      "/assistant/ask": "http://127.0.0.1:8000",
      "/assistant/voice": "http://127.0.0.1:8000",
      "/assistant/welcome": "http://127.0.0.1:8000",
      "/assistant/documents": "http://127.0.0.1:8000",
      "/health": "http://127.0.0.1:8000",
    },
  },
});
