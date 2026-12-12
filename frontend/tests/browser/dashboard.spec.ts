import { expect, test } from '@playwright/test';
import { dashboard, geojson } from '../fixture';

test('renders accepted trips and applies intersecting filters to the chart data', async ({ page }, testInfo) => {
  await page.setViewportSize({ width: 1440, height: 960 });
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const pageErrors: string[] = [];
  page.on('pageerror', (error) => pageErrors.push(error.message));
  await page.route('**/data/dashboard.json', (route) => route.fulfill({ json: dashboard }));
  await page.route('**/data/taxi-zones.geojson', (route) => route.fulfill({ json: geojson }));
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Executive dashboard' })).toBeVisible();
  await expect(page.getByTestId('accepted-records')).toHaveText('20');
  await expect(page.getByRole('img', { name: 'Monthly demand chart' }).locator('canvas').first()).toBeVisible();
  await expect(page.getByRole('img', { name: 'Geographic pickup demand chart' }).locator('canvas').first()).toBeAttached();
  await testInfo.attach('Fixture dashboard rendering', { body: await page.screenshot(), contentType: 'image/png' });
  await page.getByRole('link', { name: 'Demand analytics' }).click();
  await page.getByLabel('Month', { exact: true }).selectOption('2024-01');
  await page.getByLabel('Borough', { exact: true }).selectOption('Queens');
  await page.getByLabel('Pickup zone', { exact: true }).selectOption('132');
  await page.getByLabel('Day of week', { exact: true }).selectOption('2');
  await page.getByLabel('Hour', { exact: true }).selectOption('17');
  await expect(page.getByTestId('filtered-trips')).toHaveText('9');
  const details = page.getByTestId('monthly-demand-details');
  await details.getByText('View data').click();
  await expect(details.getByRole('cell', { name: 'Jan 2024' })).toBeVisible();
  await expect(details.getByRole('cell', { name: '9' })).toBeVisible();
  await expect(details.getByRole('cell', { name: 'Feb 2024' })).toHaveCount(0);
  await page.getByRole('button', { name: 'Reset filters' }).click();
  await expect(page.getByTestId('filtered-trips')).toHaveText('20');
  await expect(details.getByRole('cell', { name: 'Feb 2024' })).toBeVisible();
  expect(pageErrors).toEqual([]);
});

test('offers navigable evidence and handles mobile layout without horizontal overflow', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.route('**/data/dashboard.json', (route) => route.fulfill({ json: dashboard }));
  await page.route('**/data/taxi-zones.geojson', (route) => route.fulfill({ json: geojson }));
  await page.goto('/#pipeline');
  await expect(page.getByRole('heading', { name: 'Data engineering pipeline' })).toBeVisible();
  await expect(page.getByText('january', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Open navigation' }).click();
  await page.getByRole('link', { name: 'API documentation', exact: true }).click();
  await expect(page.getByText('Recorded API demonstration', { exact: true })).toBeVisible();
  await expect(page.getByText('Service health', { exact: true })).toBeVisible();
  await expect(page.getByRole('link', { name: 'Local Swagger UI' })).toHaveAttribute('href', 'http://localhost:8080/swagger-ui/index.html');
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  await page.goBack();
  await expect(page.getByRole('heading', { name: 'Data engineering pipeline' })).toBeVisible();
});

test('explains when no pipeline release data is available', async ({ page }) => {
  await page.route('**/data/dashboard.json', (route) => route.fulfill({ status: 404 }));
  await page.goto('/');
  await expect(page.getByText('No snapshot available', { exact: true })).toBeVisible();
  await expect(page.getByTestId('accepted-records')).toHaveCount(0);
});
