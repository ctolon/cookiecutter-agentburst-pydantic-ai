import { defineConfig, devices } from "@playwright/test";

/** Against the running Compose stack: E2E_STAFF_KEY=$(…create-key…) npm run e2e */
export default defineConfig({
  testDir: "e2e",
  timeout: 45_000,
  expect: { timeout: 15_000 },
  fullyParallel: true,
  workers: 3,
  reporter: "list",
  use: { baseURL: process.env.E2E_WEB_URL ?? "http://127.0.0.1:3100", locale: "en-US", trace: "retain-on-failure", permissions: ["microphone"], launchOptions: { args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"] } },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"] } },
    { name: "phone", use: { ...devices["Pixel 7"] }, grep: /@phone/ },
  ],
});
