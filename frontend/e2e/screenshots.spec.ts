/**
 * Screenshot capture for design verification.
 * Captures desktop, phone (393px), phone (320px), and reduced-motion views.
 * Run with: npx playwright test e2e/screenshots.spec.ts --project=desktop
 */
import { expect, test, type Page } from '@playwright/test'

// Existing Hindi-flow regressions explicitly select Hindi; English is tested separately.
test.beforeEach(async ({page}) => {
  await page.addInitScript(() => localStorage.setItem('hisaab-ui-language', 'hi'))
})
import { resolve } from 'path'

const screenshotDir = resolve(process.cwd(), '..', 'data', 'screenshots')

async function captureFullPage(page: Page, filename: string) {
  // Visit every reveal section, then return sticky navigation to its real
  // initial position before capturing the full document.
  for (const section of await page.locator('section').all()) await section.scrollIntoViewIfNeeded()
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }))
  await page.waitForTimeout(500)
  await page.screenshot({ path: `${screenshotDir}/${filename}`, fullPage: true })
}

test.describe('Landing page screenshots', () => {
  test('desktop views', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 900 })
    await page.goto('/')
    await page.waitForTimeout(1500)
    // Hero viewport
    await page.screenshot({ path: `${screenshotDir}/landing-desktop-hero.png`, fullPage: false })

    // Scroll to reveal lower sections
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight))
    await page.waitForTimeout(600)
    await captureFullPage(page, 'landing-desktop-full.png')

    // Lower page focus (How it works & Trust)
    const howSection = page.locator('#how')
    await howSection.scrollIntoViewIfNeeded()
    await page.waitForTimeout(400)
    await page.screenshot({ path: `${screenshotDir}/landing-desktop-lower.png`, fullPage: false })
  })

  test('phone 393px views', async ({ page }) => {
    await page.setViewportSize({ width: 393, height: 852 })
    await page.goto('/')
    await page.waitForTimeout(1500)
    await page.screenshot({ path: `${screenshotDir}/landing-phone-393-hero.png`, fullPage: false })

    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight))
    await page.waitForTimeout(600)
    await captureFullPage(page, 'landing-phone-393-full.png')

    const howSection = page.locator('#how')
    await howSection.scrollIntoViewIfNeeded()
    await page.waitForTimeout(400)
    await page.screenshot({ path: `${screenshotDir}/landing-phone-393-lower.png`, fullPage: false })
  })

  test('phone 320px views', async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 568 })
    await page.goto('/')
    await page.waitForTimeout(1500)
    await page.screenshot({ path: `${screenshotDir}/landing-phone-320-hero.png`, fullPage: false })

    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight))
    await page.waitForTimeout(600)
    await captureFullPage(page, 'landing-phone-320-full.png')

    const howSection = page.locator('#how')
    await howSection.scrollIntoViewIfNeeded()
    await page.waitForTimeout(400)
    await page.screenshot({ path: `${screenshotDir}/landing-phone-320-lower.png`, fullPage: false })
  })

  test('reduced motion', async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' })
    await page.setViewportSize({ width: 1280, height: 900 })
    await page.goto('/')
    await page.waitForTimeout(800)
    await page.screenshot({ path: `${screenshotDir}/landing-reduced-motion.png`, fullPage: false })
  })
})

test.describe('Worker app screenshots', () => {
  test('desktop worker confirmation and home', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 900 })
    await page.goto('/app/')
    await expect(page.getByText('अभ्यास मोड')).toBeVisible()
    await page.getByRole('button', { name: 'शुरू करें →' }).click()
    await page.getByRole('button', { name: '＋ काम और पैसे का उदाहरण' }).click()
    const confirmBtn = page.getByRole('button', { name: '✓ हाँ, सही है' })
    await expect(confirmBtn).toBeVisible()
    await confirmBtn.click()
    await expect(page.getByText(/तारीख .*सही है\?/)).toBeVisible()
    await confirmBtn.scrollIntoViewIfNeeded()
    await page.waitForTimeout(300)
    await page.screenshot({ path: `${screenshotDir}/worker-desktop-confirm.png`, fullPage: false })

    // Confirm and capture home state with employer card
    await confirmBtn.click()
    await expect(page.getByRole('button', { name: /शर्मा जी/ })).toBeVisible()
    await page.screenshot({ path: `${screenshotDir}/worker-desktop-home.png`, fullPage: false })
  })

  test('phone 393px worker confirmation', async ({ page }) => {
    await page.setViewportSize({ width: 393, height: 852 })
    await page.goto('/app/')
    await expect(page.getByText('अभ्यास मोड')).toBeVisible()
    await page.getByRole('button', { name: 'शुरू करें →' }).click()
    await page.getByRole('button', { name: '＋ काम और पैसे का उदाहरण' }).click()
    const confirmBtn = page.getByRole('button', { name: '✓ हाँ, सही है' })
    await expect(confirmBtn).toBeVisible()
    await confirmBtn.click()
    await expect(page.getByText(/तारीख .*सही है\?/)).toBeVisible()
    await confirmBtn.scrollIntoViewIfNeeded()
    await page.waitForTimeout(300)
    await page.screenshot({ path: `${screenshotDir}/worker-phone-393-confirm.png`, fullPage: false })
  })

  test('phone 320px worker confirmation', async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 568 })
    await page.goto('/app/')
    await expect(page.getByText('अभ्यास मोड')).toBeVisible()
    await page.getByRole('button', { name: 'शुरू करें →' }).click()
    await page.getByRole('button', { name: '＋ काम और पैसे का उदाहरण' }).click()
    const confirmBtn = page.getByRole('button', { name: '✓ हाँ, सही है' })
    await expect(confirmBtn).toBeVisible()
    await confirmBtn.scrollIntoViewIfNeeded()
    await page.waitForTimeout(300)
    await page.screenshot({ path: `${screenshotDir}/worker-phone-320-confirm.png`, fullPage: false })
  })
})
