import { defineConfig } from "vite";
import tailwindcss from "@tailwindcss/vite";
export default defineConfig({
  plugins: [tailwindcss()],
  cacheDir: "node_modules/.vite-assistant",
  server: {
    host: "127.0.0.1",
    port: 5182,
    strictPort: true,
    proxy: { "/api": "http://127.0.0.1:8012" },
  },
});
