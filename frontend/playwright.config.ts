import { defineConfig } from "@playwright/test";
export default defineConfig({
  use: { channel: "chrome", baseURL: "http://127.0.0.1:5174" },
  webServer: [
    {
      command: "cd .. && .venv/bin/python -m scripts.browser_fixture",
      url: "http://127.0.0.1:8001/api/demo",
    },
    {
      command: "npm run dev -- --config vite.test.config.ts",
      url: "http://127.0.0.1:5174",
    },
  ],
});
