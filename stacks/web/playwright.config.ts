// cook web stack 0.5.0. Installed by copy; this project owns its copy.
import { defineConfig, devices } from '@playwright/test';

// A port of its own, so the tests never run against a dev server you already have open.
const port = 4199;
const baseURL = `http://localhost:${String(port)}`;

export default defineConfig({
  testDir: 'e2e',
  testMatch: '**/*.spec.ts',
  // A leftover test.only would skip every other test without saying so.
  forbidOnly: true,
  // A test that passes only on the second try is a fault to fix.
  retries: 0,
  // Plain text only: the HTML report starts a server after a failure and never exits.
  reporter: 'list',
  use: {
    baseURL,
    // Shorter than the test timeout, so a failed click says why (for example, what covers the button).
    actionTimeout: 10_000,
    trace: 'retain-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: {
    command: `npx vite --port ${String(port)} --strictPort`,
    // Wait for the port, not a page, so a project with no index.html yet does not time out.
    port,
    reuseExistingServer: false,
  },
});
