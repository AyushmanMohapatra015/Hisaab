import { defineConfig, devices } from '@playwright/test'

const port = parseInt(process.env.HISAAB_E2E_PORT || '8001', 10)
const baseURL = `http://127.0.0.1:${port}`
const dataDir = process.env.HISAAB_E2E_DATA_DIR || './data/e2e'

export default defineConfig({
  testDir: './e2e', fullyParallel: false, workers: 1,
  timeout: 30000,
  use: { baseURL, channel: 'chrome', trace: 'retain-on-failure',
    screenshot: 'only-on-failure' },
  projects: [
    {name:'desktop', use: {...devices['Desktop Chrome']}},
    {name:'phone', use: {...devices['Pixel 5'], defaultBrowserType: 'chromium'}, testIgnore: '**/screenshots.spec.ts'},
  ],
  webServer: {
    command: `${process.platform === 'win32' ? '".venv\\Scripts\\python.exe"' : 'python'} -m uvicorn app.main:app --host 127.0.0.1 --port ${port} --no-access-log`,
    cwd: '..', url: `${baseURL}/api/health`, reuseExistingServer: false,
    env: {GNANI_MOCK:'1', CREDIT_CALL_BUDGET:'0', DEMO_ACCESS_CODE:'', DATA_DIR:dataDir, DB_URL:`sqlite:///${dataDir}/app.db`},
  },
})
