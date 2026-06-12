import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./tests/e2e",
  timeout: 120_000,
  expect: {
    timeout: 10_000,
  },
  fullyParallel: false,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? "github" : "list",
  use: {
    baseURL: process.env.E2E_BASE_URL ?? "http://127.0.0.1:3210",
    trace: "retain-on-failure",
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
  webServer: [
    {
      command: "cd .. && FRONTEND_BASE_URL=http://127.0.0.1:3210 CORS_ALLOWED_ORIGINS=http://127.0.0.1:3210,http://localhost:3210 CSRF_TRUSTED_ORIGINS=http://127.0.0.1:3210,http://localhost:3210 ./.venv/bin/python manage.py runserver 127.0.0.1:8765",
      url: "http://127.0.0.1:8765/api/health/",
      reuseExistingServer: true,
      timeout: 60_000,
    },
    {
      command: "NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8765/api NEXT_PUBLIC_DJANGO_BASE_URL=http://127.0.0.1:8765 npm run dev -- --hostname 127.0.0.1 --port 3210",
      url: "http://127.0.0.1:3210",
      reuseExistingServer: true,
      timeout: 90_000,
    },
  ],
});
