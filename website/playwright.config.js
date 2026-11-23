import { defineConfig, devices } from "@playwright/test";

// Local E2E spins up the Vite dev server on :3000 via webServer.
// The API must be reachable on :8000 (docker compose up), or override BASE_URL
// to test another deployment. The suite registers real users and writes real
// predictions against the test API; one worker keeps shared API/DB state predictable.
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: [["list"], ["html", { open: "never" }]],
  webServer: {
    command: "npm run dev",
    url: "http://localhost:3000",
    reuseExistingServer: !process.env.CI,
    timeout: 120000,
  },
  use: {
    baseURL: process.env.BASE_URL || "http://localhost:3000",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
