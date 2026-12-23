import { expect, test as base, type Page } from '@playwright/test';

export const PASSWORD = 'Str0ngPass!23';
let count = 0;

/** Every test also fails on a browser error or an unexpected answer. */
export const test = base.extend<{ expected: RegExp | null; watch: void }>({
  expected: [null, { option: true }],
  watch: [
    async ({ page, expected }, use) => {
      const problems: string[] = [];
      const add = (text: string) => {
        if (!expected?.test(text)) problems.push(text);
      };
      page.on('pageerror', (error) => add(`error: ${error.message}`));
      page.on('console', (message) => {
        // A refused request is reported below, with its address
        if (message.type() === 'error' && !message.text().startsWith('Failed to load resource')) {
          add(`console: ${message.text()}`);
        }
      });
      page.on('response', (response) => {
        if (response.status() >= 400) add(`${response.status()} ${new URL(response.url()).pathname}`);
      });
      await use();
      expect(problems).toEqual([]);
    },
    { auto: true },
  ],
});

export { expect };

export async function register(page: Page) {
  count += 1;
  const username = `e2e${Date.now().toString(36)}${count}`;
  await page.goto('/register');
  await page.getByLabel('Username').fill(username);
  await page.getByLabel('Email').fill(`${username}@example.com`);
  await page.getByLabel('Password', { exact: true }).fill(PASSWORD);
  await page.getByLabel('Repeat password').fill(PASSWORD);
  await page.getByRole('button', { name: 'Create account' }).click();
  await expect(page).toHaveURL('/dashboard');
  return username;
}

type Trade = { type?: 'Bought' | 'Sold'; coin?: string; quantity: string; price: string; date?: string };

export async function fillTrade(page: Page, { type = 'Bought', coin = 'Bitcoin', quantity, price, date }: Trade) {
  await page.getByRole('button', { name: 'Add transaction' }).first().click();
  const dialog = page.getByRole('dialog');
  await dialog.getByText(type, { exact: true }).click();
  await dialog.getByRole('combobox', { name: 'Coin' }).fill(coin);
  await dialog.getByRole('option', { name: coin }).click();
  await dialog.getByLabel('Quantity').fill(quantity);
  await dialog.getByLabel('Price per coin').fill(price);
  if (date) await dialog.getByLabel('Date and time').fill(date);
  await dialog.getByRole('button', { name: 'Add transaction' }).click();
}

export async function addTrade(page: Page, trade: Trade) {
  await fillTrade(page, trade);
  await expect(page.getByRole('dialog')).toHaveCount(0);
}
