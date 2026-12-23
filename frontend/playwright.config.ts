import { defineConfig, devices } from '@playwright/test';

const port = Number(process.env.E2E_PORT ?? 8011);
const baseURL = `http://127.0.0.1:${port}`;
const python = process.env.E2E_PYTHON ?? 'python3';

/** Drives the real app: Django, its database and the built pages. Only the price
 *  services are replaced, by backend/tests/fake_market.py. */
export default defineConfig({
  testDir: './e2e',
  workers: 1, // one SQLite database
  forbidOnly: Boolean(process.env.CI),
  reporter: process.env.CI ? [['list'], ['html', { open: 'never' }]] : 'list',
  use: {
    baseURL,
    channel: process.env.E2E_BROWSER ?? 'chrome', // the one installed on this computer
    timezoneId: 'Asia/Kuala_Lumpur',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [
    { name: 'desktop', use: { viewport: { width: 1280, height: 800 } } },
    { name: 'phone', use: { ...devices['Pixel 7'], defaultBrowserType: undefined } },
  ],
  webServer: {
    command: `${python} manage.py migrate --noinput && ${python} manage.py runserver 127.0.0.1:${port} --noreload`,
    cwd: '../portfolio',
    url: `${baseURL}/api/session`,
    env: {
      SECRET_KEY: 'browser-tests-only',
      DEBUG: 'True',
      DATABASE_PATH: 'e2e.sqlite3',
      MARKET_PROVIDER: 'backend.tests.fake_market.FakeProvider',
    },
  },
});
