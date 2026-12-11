import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development, Vite serves the screens and passes /api on to FastAPI (uvicorn on port 8000).
// After "npm run build", FastAPI serves the built screens itself, from frontend/dist.
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
});
