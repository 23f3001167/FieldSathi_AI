import { defineConfig } from "@playwright/test";
import { randomBytes } from "node:crypto";
import { resolve } from "node:path";
const run = randomBytes(12).toString("hex");
const dir = resolve("../var/e2e-" + run);
process.env.DEMO_PASSWORD ??= randomBytes(24).toString("hex");
export default defineConfig({
  workers: 1,
  timeout: 100000,
  testDir: "tests",
  use: { baseURL: "http://127.0.0.1:3188" },
  webServer: [
    {
      command: "python -m backend.tests.serve",
      cwd: "..",
      url: "http://127.0.0.1:8110/api/v1/health",
      env: {
        APP_SECRET: randomBytes(32).toString("hex"),
        DEMO: "true",
        DEMO_PASSWORD: process.env.DEMO_PASSWORD,
        DATA_DIR: dir,
        DATABASE_URL: "sqlite:///" + dir.replaceAll("\\", "/") + "/test.db",
      },
      timeout: 90000,
    },
    {
      command: "npm run start -- --hostname 127.0.0.1 --port 3188",
      url: "http://127.0.0.1:3188",
      timeout: 90000,
    },
  ],
});
