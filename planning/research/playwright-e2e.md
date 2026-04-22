# Playwright E2E Testing with Next.js

## Setup
```bash
npm init playwright@latest
# OR
npx create-next-app --example with-playwright my-app
```
Produces: `playwright.config.ts`, `tests/` directory, GitHub Actions workflow.

## webServer Config (auto-start Next.js)
```ts
// playwright.config.ts
import { defineConfig } from '@playwright/test';
export default defineConfig({
  webServer: {
    command: 'npm run dev',
    url: 'http://localhost:3000',
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
  },
  use: { baseURL: 'http://localhost:3000' },
});
```

## Directory Structure
```
e2e/
  auth.setup.ts       # auth setup project
  search.spec.ts      # feature specs
  alerts.spec.ts
playwright/
  .auth/              # gitignored — storageState files
  fixtures.ts         # Page Object Models
playwright.config.ts
```

## Authentication (storageState)
```ts
// e2e/auth.setup.ts
import { test as setup } from '@playwright/test';
const authFile = 'playwright/.auth/user.json';

setup('authenticate', async ({ page }) => {
  await page.goto('/login');
  await page.getByLabel('Email').fill('test@example.com');
  await page.getByLabel('Password').fill('password');
  await page.getByRole('button', { name: 'Sign in' }).click();
  await page.waitForURL('/');
  await page.context().storageState({ path: authFile });
});
```
```ts
// playwright.config.ts — projects
projects: [
  { name: 'setup', testMatch: /.*\.setup\.ts/ },
  {
    name: 'chromium',
    use: { ...devices['Desktop Chrome'], storageState: 'playwright/.auth/user.json' },
    dependencies: ['setup'],
  },
],
```
Add `playwright/.auth` to `.gitignore`.

## Service Worker Testing
- **Chromium only** — SW not supported in Firefox/WebKit in Playwright
- Grant permissions: `await context.grantPermissions(['notifications'])`
- Wait for SW activation:
```ts
await page.evaluate(async () => {
  const reg = await navigator.serviceWorker.getRegistration();
  if (reg?.active?.state !== 'activated') {
    await new Promise(r => navigator.serviceWorker.addEventListener('controllerchange', r));
  }
});
```

## GitHub Actions CI
```yaml
# .github/workflows/playwright.yml
name: Playwright Tests
on: [push, pull_request]
jobs:
  test:
    timeout-minutes: 60
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-node@v5
        with: { node-version: lts/* }
      - run: npm ci
      - run: npx playwright install --with-deps
      - run: npx playwright test
      - uses: actions/upload-artifact@v4
        if: ${{ !cancelled() }}
        with:
          name: playwright-report
          path: playwright-report/
          retention-days: 30
```

## Key APIs for Search-Heavy App
```ts
// Fill and search
await page.getByRole('searchbox').fill('metformin');
await page.keyboard.press('Enter');

// Wait for API response
const responsePromise = page.waitForResponse(
  resp => resp.url().includes('/api/search') && resp.status() === 200
);
await page.getByRole('button', { name: 'Search' }).click();
const response = await responsePromise;

// Assertions
await expect(page.getByRole('listitem')).toHaveCount(10);
await expect(page.locator('.drug-name').first()).toContainText('Metformin');
await expect(page).toHaveURL(/q=metformin/);

// Mock API
await page.route('**/api/search*', route =>
  route.fulfill({ json: { results: [{ name: 'Metformin 500mg', price: 12 }] } })
);
```

## Sources
- https://playwright.dev/docs/intro
- https://nextjs.org/docs/app/building-your-application/testing/playwright
- https://playwright.dev/docs/auth
- https://playwright.dev/docs/service-workers
- https://github.com/vercel/next.js/tree/canary/examples/with-playwright
