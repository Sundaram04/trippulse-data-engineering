import { expect, test } from '@playwright/test';

test.skip(process.env.TRIPPULSE_REAL_SNAPSHOT !== '1', 'Requires the six-month warehouse export.');

test('renders and filters the real warehouse-backed release on desktop', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const pageErrors: string[] = [];
  page.on('pageerror', (error) => pageErrors.push(error.message));
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Executive dashboard' })).toBeVisible();
  await expect(page.getByText('1,200,000', { exact: true })).toBeVisible();
  const accepted = Number((await page.getByTestId('accepted-records').innerText()).replaceAll(',', ''));
  expect(accepted).toBeGreaterThan(0);
  expect(accepted).toBeLessThanOrEqual(1_200_000);
  await expect.poll(() => page.locator('.snapshot-strip .metric-value').evaluateAll((values) =>
    values.every((value) => {
      const text = document.createRange();
      text.selectNodeContents(value);
      const lines = text.getClientRects();
      return lines.length === 1 && lines[0].width <= value.getBoundingClientRect().width + 0.5;
    }))).toBe(true);
  await expect(page.getByRole('img', { name: 'Monthly demand chart' }).locator('canvas').first()).toBeVisible();
  await expect(page.getByRole('img', { name: 'Geographic pickup demand chart' }).locator('canvas').first()).toBeAttached();
  await page.screenshot({ path: 'test-results/dashboard-desktop.png', animations: 'disabled' });

  await page.getByRole('link', { name: 'Demand analytics' }).click();
  await expect(page.getByTestId('filtered-trips')).toHaveText(accepted.toLocaleString('en-US'));
  await page.getByLabel('Month', { exact: true }).selectOption('2024-01');
  const january = Number((await page.getByTestId('filtered-trips').innerText()).replaceAll(',', ''));
  expect(january).toBeGreaterThan(0);
  expect(january).toBeLessThanOrEqual(200_000);
  const details = page.getByTestId('monthly-demand-details');
  await details.getByText('View data').click();
  await expect(details.getByRole('cell', { name: 'Jan 2024' })).toBeVisible();
  await expect(details.getByRole('cell', { name: 'Feb 2024' })).toHaveCount(0);
  expect(pageErrors).toEqual([]);
});

test('keeps the real dashboard usable on a narrow viewport', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 900 });
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/');
  await expect(page.getByText('1,200,000', { exact: true })).toBeVisible();
  await expect(page.getByRole('img', { name: 'Monthly demand chart' }).locator('canvas').first()).toBeAttached();
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  await page.screenshot({ path: 'test-results/dashboard-mobile.png', animations: 'disabled' });

  await page.getByRole('button', { name: 'Open navigation' }).click();
  await page.getByRole('link', { name: 'Demand analytics' }).click();
  await page.getByLabel('Month', { exact: true }).selectOption('2024-06');
  await page.getByLabel('Borough', { exact: true }).selectOption('Manhattan');
  const filtered = Number((await page.getByTestId('filtered-trips').innerText()).replaceAll(',', ''));
  expect(filtered).toBeGreaterThan(0);
  expect(filtered).toBeLessThanOrEqual(200_000);
  await expect(page.getByRole('img', { name: 'Geographic pickup demand chart' }).locator('canvas').first()).toBeAttached();
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
});
