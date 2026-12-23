import { addTrade, expect, register, test } from './helpers.ts';

// The stand-in prices are $200 for Bitcoin, $20 for Ethereum and $1 for Tether.

test('a new portfolio invites the first transaction', async ({ page }) => {
  await register(page);
  await expect(page.getByRole('heading', { name: 'Nothing in Default yet' })).toBeVisible();
});

test('profit is right after selling half of a coin that doubled', async ({ page }) => {
  await register(page);
  await addTrade(page, { quantity: '10', price: '100', date: '2026-01-01T10:00:00' });
  await addTrade(page, { type: 'Sold', quantity: '5', price: '200', date: '2026-02-01T10:00:00' });

  const worth = page.getByRole('region', { name: 'Net worth' });
  await expect(worth).toContainText('$1,000.00');
  await expect(worth).toContainText('+$500.00 (+100.0%) on the $500.00 you paid');
  await expect(worth).toContainText('Sales so far made +$500.00');
  await expect(page.getByRole('img', { name: 'Paid $500.00, worth $1,000.00, +$500.00' })).toBeVisible();
});

test('the chart covers the whole period, whatever order trades were entered in', async ({ page }) => {
  await register(page);
  await addTrade(page, { quantity: '1', price: '100', date: '2026-03-01T10:00:00' });
  await addTrade(page, { quantity: '1', price: '100', date: '2026-01-01T10:00:00' });

  const chart = page.locator('.worth-chart');
  await expect(chart.locator('canvas').first()).toBeVisible();
  await expect(chart).toContainText('Worth $400.00');
  await expect(chart).toContainText('Paid $200.00');
  expect(Number(await chart.locator('.canvas').getAttribute('data-points'))).toBeGreaterThan(50);
});

test('a coin without a price is named and left out of the totals', async ({ page }) => {
  await register(page);
  await addTrade(page, { quantity: '1', price: '100' });
  await addTrade(page, { coin: 'Obscure', quantity: '10', price: '5' });
  await expect(page.getByText('No price for OBS right now')).toBeVisible();
  await expect(page.getByRole('region', { name: 'Net worth' })).toContainText('$200.00');
});

test('portfolios can be added, renamed, switched and deleted', async ({ page }) => {
  await register(page);
  await expect(page.getByRole('button', { name: /^Delete/ })).toHaveCount(0); // the only one stays
  await addTrade(page, { quantity: '1', price: '100' });

  await page.getByRole('button', { name: 'New portfolio' }).click();
  await page.getByLabel('Name', { exact: true }).fill('LongTerm');
  await page.getByRole('button', { name: 'Create portfolio' }).click();
  await expect(page.getByRole('heading', { name: 'Nothing in LongTerm yet' })).toBeVisible();

  await page.getByRole('button', { name: 'Rename LongTerm' }).click();
  await page.getByLabel('Name', { exact: true }).fill('Hold');
  await page.getByRole('button', { name: 'Save name' }).click();
  await expect(page.getByRole('button', { name: 'Hold', exact: true })).toHaveAttribute('aria-pressed', 'true');

  await page.getByRole('button', { name: 'Default', exact: true }).click();
  await expect(page.getByRole('region', { name: 'Net worth' })).toContainText('$200.00');

  await page.getByRole('button', { name: 'Delete Default' }).click();
  await page.getByRole('button', { name: 'Delete portfolio' }).click();
  await expect(page.getByRole('button', { name: 'Default', exact: true })).toHaveCount(0);
  await expect(page.getByRole('heading', { name: 'Nothing in Hold yet' })).toBeVisible();
});
