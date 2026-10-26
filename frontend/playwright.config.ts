import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './e2e', fullyParallel: false, workers: 1,
  use: { baseURL: 'http://127.0.0.1:8001', channel: 'chrome', trace: 'retain-on-failure' },
  projects: [
    {name:'desktop', use: {...devices['Desktop Chrome']}},
    {name:'phone', use: {...devices['Pixel 5'], defaultBrowserType: 'chromium'}},
  ],
  webServer: {
    command: `${process.platform === 'win32' ? '".venv\\Scripts\\python.exe"' : 'python'} -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --no-access-log`,
    cwd: '..', url: 'http://127.0.0.1:8001/api/health', reuseExistingServer: false,
    env: {GNANI_MOCK:'1', DEMO_ACCESS_CODE:'', DATA_DIR:'./data/e2e', DB_URL:'sqlite:///./data/e2e/app.db'},
  },
})
