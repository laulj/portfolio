import { expect, PASSWORD, register, test } from './helpers.ts';

test('signing out and in again returns to the page that was asked for', async ({ page }) => {
  const username = await register(page);
  await page.getByRole('button', { name: 'Sign out' }).click();
  await expect(page.getByRole('heading', { name: /See what you paid/ })).toBeVisible();

  await page.goto('/transactions');
  await expect(page).toHaveURL('/login');
  // Any case will do
  await page.getByLabel('Username').fill(username.toUpperCase());
  await page.getByLabel('Password').fill(PASSWORD);
  await page.getByRole('button', { name: 'Sign in' }).click();
  await expect(page).toHaveURL('/transactions');
});

test.describe('refusals', () => {
  test.use({ expected: /^400 \/api\/(login|register|profile|password)$/ });

  test('a wrong password is said plainly', async ({ page }) => {
    await page.goto('/login');
    await page.getByLabel('Username').fill('nobody');
    await page.getByLabel('Password').fill('wrong');
    await page.getByRole('button', { name: 'Sign in' }).click();
    await expect(page.getByRole('alert')).toHaveText("That username and password don't match.");
  });

  test('registration shows each problem at its field', async ({ page }) => {
    await page.goto('/register');
    await page.getByLabel('Username').fill('someone');
    await page.getByLabel('Password', { exact: true }).fill('12345678');
    await page.getByLabel('Repeat password').fill('12345678');
    await page.getByRole('button', { name: 'Create account' }).click();
    await expect(page.getByLabel('Email')).toHaveAttribute('aria-invalid', 'true');
    await expect(page.getByText('This password is entirely numeric.')).toBeVisible();
  });

  test('the password changes only with the current one', async ({ page }) => {
    await register(page);
    await page.goto('/profile');
    await page.getByLabel('Current password').fill('not-it');
    await page.getByLabel('New password', { exact: true }).fill('An0ther!Pass9');
    await page.getByLabel('Repeat new password').fill('An0ther!Pass9');
    await page.getByRole('button', { name: 'Change password' }).click();
    await expect(page.getByText('Your old password was entered incorrectly.')).toBeVisible();

    await page.getByLabel('Current password').fill(PASSWORD);
    await page.getByRole('button', { name: 'Change password' }).click();
    await expect(page.getByText('Password changed')).toBeVisible();
    await page.reload();
    await expect(page.getByRole('heading', { name: 'Profile' })).toBeVisible();
  });
});

test('the profile can be renamed and given an image', async ({ page }) => {
  const username = await register(page);
  await page.goto('/profile');
  await page.getByLabel('Username').fill(`${username}x`);
  await page.getByLabel('Profile image').setInputFiles({
    name: 'me.png',
    mimeType: 'image/png',
    buffer: Buffer.from(
      'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==',
      'base64',
    ),
  });
  await page.getByRole('button', { name: 'Save profile' }).click();
  await expect(page.getByText('Profile saved')).toBeVisible();
  await page.reload();
  await expect(page.getByLabel('Username')).toHaveValue(`${username}x`);
  await expect(page.locator('img.avatar.large')).toHaveAttribute('src', /^\/media\/profileImg\//);
});
