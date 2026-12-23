import { addTrade, expect, fillTrade, register, test } from './helpers.ts';

test('a transaction can be added, edited and deleted', async ({ page }) => {
  await register(page);
  await page.goto('/transactions');
  // No date given: this moment in Malaysia, which the old app refused
  await addTrade(page, { quantity: '0.12345678', price: '100' });
  const row = page.getByRole('row').filter({ hasText: 'BTC' });
  await expect(row).toContainText('0.12345678');
  await expect(row).toContainText('Bought');

  await row.getByRole('button', { name: /^Edit/ }).click();
  const dialog = page.getByRole('dialog');
  await expect(dialog.getByLabel('Quantity')).toHaveValue('0.12345678');
  await expect(dialog.getByLabel('Default')).toBeChecked();
  await dialog.getByLabel('Quantity').fill('3');
  await dialog.getByRole('button', { name: 'Save changes' }).click();
  await expect(dialog).toHaveCount(0);
  await expect(row).toContainText('$300.00');

  await row.getByRole('button', { name: /^Delete/ }).click();
  await page.getByRole('button', { name: 'Delete transaction' }).click();
  await expect(page.getByRole('heading', { name: 'No transactions yet' })).toBeVisible();
});

test('the list can be filtered', async ({ page }) => {
  await register(page);
  await page.goto('/transactions');
  await addTrade(page, { quantity: '1', price: '100' });
  await addTrade(page, { coin: 'Ethereum', quantity: '7', price: '10' });
  await page.getByLabel('Coin').selectOption({ label: 'ETH' });
  await expect(page.getByRole('row').filter({ hasText: 'ETH' })).toBeVisible();
  await expect(page.getByRole('row').filter({ hasText: 'BTC' })).toHaveCount(0);
});

test('a coin can be picked with the keyboard and priced with one press', async ({ page }) => {
  await register(page);
  await page.getByRole('button', { name: 'Add transaction' }).click();
  const dialog = page.getByRole('dialog');
  await dialog.getByRole('combobox', { name: 'Coin' }).fill('eth');
  await expect(dialog.getByRole('option')).toHaveCount(1);
  await page.keyboard.press('Enter');
  await expect(dialog.getByText('Ethereum')).toBeVisible();
  await dialog.getByRole('button', { name: 'Use the current price' }).click();
  await expect(dialog.getByLabel('Price per coin')).toHaveValue('20');
  await page.keyboard.press('Escape');
  await expect(dialog).toHaveCount(0);
});

test.describe('refusals', () => {
  test.use({ expected: /^400 \/api\/transactions$|^409 \/api\/transactions\/\d+$/ });

  test('selling more than was held keeps the form open and says why', async ({ page }) => {
    await register(page);
    await addTrade(page, { quantity: '1', price: '100', date: '2026-01-01T10:00:00' });
    await fillTrade(page, { type: 'Sold', quantity: '2', price: '100' });
    await expect(page.getByRole('dialog')).toContainText('Default would not hold enough BTC for every sale.');
    await page.getByRole('dialog').getByLabel('Quantity').fill('1');
    await page.getByRole('dialog').getByRole('button', { name: 'Add transaction' }).click();
    await expect(page.getByText('You have sold everything in this portfolio.')).toBeVisible();
  });

  test('a purchase that a sale depends on stays', async ({ page }) => {
    await register(page);
    await page.goto('/transactions');
    await addTrade(page, { quantity: '1', price: '100', date: '2026-01-01T10:00:00' });
    await addTrade(page, { type: 'Sold', quantity: '1', price: '100' });
    await page.getByRole('row').filter({ hasText: 'Bought' }).getByRole('button', { name: /^Delete/ }).click();
    await page.getByRole('button', { name: 'Delete transaction' }).click();
    await expect(page.getByRole('alert')).toContainText('A later BTC sale depends on this purchase');
  });
});
