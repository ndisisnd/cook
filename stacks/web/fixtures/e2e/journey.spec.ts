import { test as base, expect } from '@playwright/test';

// A fixture with Playwright's `use` function: the React hook rules must not report it.
const test = base.extend<{ firstCount: string }>({
  firstCount: async ({ page }, use) => {
    await page.goto('/');
    await use('Clicks: 1');
  },
});

test('a visitor adds one', async ({ page, firstCount }) => {
  await page.getByRole('button', { name: 'Add one' }).click();
  await expect(page.getByText(firstCount)).toBeVisible();
});
