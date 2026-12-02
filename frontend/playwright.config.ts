import { defineConfig, devices } from "@playwright/test";

/**
 * End-to-end tests against a RUNNING stack (local or production).
 *
 *   $env:E2E_BASE_URL = "http://localhost:3000"     # default
 *   $env:E2E_EMAIL = "..."; $env:E2E_PASSWORD = "..."  # a verified test account
 *   npm run test:e2e
 *
 * Sign-up needs an email click, so the test signs in with an existing test account.
 * Without E2E_EMAIL/E2E_PASSWORD the tests are skipped (not failed).
 */
export default defineConfig({
  testDir: "./tests/e2e",
  timeout: 180_000, // AI parsing + a possible cold start on free hosting
  expect: { timeout: 30_000 },
  retries: 0,
  reporter: [["list"], ["html", { open: "never", outputFolder: "playwright-report" }]],
  use: {
    baseURL: process.env.E2E_BASE_URL ?? "http://localhost:3000",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
