import path from "node:path";
import { defineConfig } from "@playwright/test";

const testDb = path.join(import.meta.dirname, "e2e", "undercover-e2e.db");

export default defineConfig({
  testDir: "e2e",
  outputDir: "e2e/test-results",
  reporter: "list",
  globalSetup: "e2e/global-setup.ts",
  use: { baseURL: "http://localhost:5174" },
  webServer: [
    {
      command: "uv run -m uvicorn backend.main:app --port 8010",
      url: "http://127.0.0.1:8010/api/health",
      env: { UNDERCOVER_DB: testDb },
      reuseExistingServer: false,
    },
    {
      command: "npx vite dashboard --port 5174 --strictPort --bypass-lock",
      url: "http://localhost:5174",
      env: { UNDERCOVER_API_URL: "http://127.0.0.1:8010" },
      reuseExistingServer: false,
    },
  ],
});
