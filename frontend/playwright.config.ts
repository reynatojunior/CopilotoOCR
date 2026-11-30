import { defineConfig } from '@playwright/test';

const reuseLocalServers = process.env['COPILOTO_E2E_REUSE_SERVERS'] === '1';

export default defineConfig({
  testDir: './e2e',
  timeout: 240_000,
  workers: 1,
  reporter: 'list',
  use: {
    baseURL: 'http://127.0.0.1:4301',
    channel: 'chrome',
    headless: true,
    screenshot: 'only-on-failure',
  },
  webServer: [
    {
      command: '.\\.venv\\Scripts\\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8101',
      cwd: '..',
      url: 'http://127.0.0.1:8101/health',
      reuseExistingServer: reuseLocalServers,
      timeout: 60_000,
    },
    {
      command: 'npm.cmd run start',
      cwd: '.',
      url: 'http://127.0.0.1:4301/',
      reuseExistingServer: reuseLocalServers,
      timeout: 90_000,
    },
  ],
});
