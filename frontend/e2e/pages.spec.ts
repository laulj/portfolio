import { addTrade, expect, register, test } from './helpers.ts';

test('visitors see the market and can search it', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('row').filter({ hasText: 'Bitcoin' })).toContainText('$200.00');
  await page.getByLabel('Find a coin').fill('eth');
  await expect(page.getByRole('row').filter({ hasText: 'Ethereum' })).toBeVisible();
  await expect(page.getByRole('row').filter({ hasText: 'Bitcoin' })).toHaveCount(0);
});

test.describe('unknown addresses', () => {
  test.use({ expected: /^404 \/no-such-page$/ });

  test('get a page that says so', async ({ page }) => {
    const response = await page.goto('/no-such-page');
    expect(response?.status()).toBe(404);
    await expect(page.getByRole('heading', { name: "This page doesn't exist" })).toBeVisible();
  });
});

test('no page is wider than the screen', async ({ page }, info) => {
  await register(page);
  await addTrade(page, { quantity: '12.34567891', price: '100', date: '2025-01-01T10:00:00' });
  await addTrade(page, { coin: 'Ethereum', quantity: '100', price: '40', date: '2025-02-01T10:00:00' });
  await addTrade(page, { type: 'Sold', quantity: '2', price: '150', date: '2025-06-01T10:00:00' });
  await expect(page.locator('.worth-chart canvas').first()).toBeVisible();
  for (const path of ['/dashboard', '/transactions', '/profile', '/']) {
    await page.goto(path);
    await expect(page.getByRole('heading').first()).toBeAttached();
    await expect(page.getByRole('status')).toHaveCount(0);
    const extra = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    expect(extra, path).toBeLessThanOrEqual(0);
    await page.screenshot({ path: `screens/${info.project.name}-${path.slice(1) || 'market'}.png`, fullPage: true });
  }
  await page.emulateMedia({ colorScheme: 'dark' });
  await page.goto('/dashboard');
  await expect(page.locator('.worth-chart canvas').first()).toBeVisible();
  await page.screenshot({ path: `screens/${info.project.name}-dashboard-dark.png`, fullPage: true });
  await page.getByRole('button', { name: 'Add transaction' }).click();
  await page.screenshot({ path: `screens/${info.project.name}-add.png` });
});
