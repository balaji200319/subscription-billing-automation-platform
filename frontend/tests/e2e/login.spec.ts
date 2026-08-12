import { test, expect } from '@playwright/test'

test('home page shows login section', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: /login/i })).toBeVisible()
  await expect(page.getByRole('button', { name: /login/i })).toBeVisible()
})
