import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Loads VITE_* environment variables exclusively from frontend/.env.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173 },
});
