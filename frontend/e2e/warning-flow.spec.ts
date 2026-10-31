import { expect, test } from '@playwright/test'

// Existing Hindi-flow regressions explicitly select Hindi; English is tested separately.
test.beforeEach(async ({page}) => {
  await page.addInitScript(() => localStorage.setItem('hisaab-ui-language', 'hi'))
})

test('duplicate warning needs acknowledgement and a separate final yes', async ({ page }) => {
  await page.goto('/app/')
  await page.getByRole('button', { name: 'शुरू करें →' }).click()
  const example = page.getByRole('button', { name: '＋ काम और पैसे का उदाहरण' })
  const yes = page.getByRole('button', { name: '✓ हाँ, सही है' })
  await example.click()
  await expect(page.getByText('नया मालिक शर्मा जी जोड़ूँ?')).toBeVisible()
  await yes.click()
  await expect(page.getByText(/तारीख .*सही है\?/)).toBeVisible()
  await yes.click()
  const employer = page.getByRole('button', { name: /शर्मा जी.*दिन का काम/ })
  await expect(employer).toContainText('₹300')

  await example.click()
  await expect(page.getByText('यह पहले ही लिखा है। फिर से जोड़ूँ?')).toBeVisible()
  await expect(employer).toContainText('₹300')
  await yes.click()
  await expect(page.getByText(/तारीख .*सही है\?/)).toBeVisible()
  await expect(employer).toContainText('₹300')
  await yes.click()
  await expect(employer).toContainText('₹600')
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBeTruthy()
})
