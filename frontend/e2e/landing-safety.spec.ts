import { expect, test } from '@playwright/test'

test('illustrative entry waits for confirmation and reject never saves', async ({ page }) => {
  const requests: string[] = []
  page.on('request', request => {
    if (request.url().includes('/api/')) requests.push(request.url())
  })
  await page.goto('/')
  const ledger = page.locator('.ledger-object')
  await expect(ledger).toHaveAttribute('data-stage', '2')
  await page.waitForTimeout(1400)
  await expect(ledger).toHaveAttribute('data-stage', '2')
  await expect(page.getByText('✓ हिसाब लिख लिया', { exact: true })).toHaveCount(0)
  await page.getByRole('button', { name: '✕ नहीं', exact: true }).click()
  await expect(page.getByRole('status')).toHaveText('Example discarded. No record saved.')
  await page.getByRole('button', { name: 'Next step' }).click()
  await page.getByRole('button', { name: 'Next step' }).click()
  await page.getByRole('button', { name: '✓ हाँ, सही है', exact: true }).click()
  await expect(ledger).toHaveAttribute('data-stage', '3')
  expect(requests).toEqual([])
  expect(await page.evaluate(() => localStorage.getItem('hisaab-token'))).toBeNull()
})

test('hero pauses offscreen and resumes when the example returns', async ({ page }) => {
  await page.goto('/')
  const ledger = page.locator('.ledger-object')
  await expect(ledger).toHaveAttribute('data-stage', '0')
  await page.locator('.l-footer').scrollIntoViewIfNeeded()
  await expect(page.locator('.ledger-scene')).toHaveAttribute('data-paused', 'true')
  const pausedStage = await ledger.getAttribute('data-stage')
  await page.waitForTimeout(1500)
  await expect(ledger).toHaveAttribute('data-stage', pausedStage!)
  await ledger.scrollIntoViewIfNeeded()
  await expect(ledger).toHaveAttribute('data-stage', '2')
})

test('reduced motion has a static completed example and usable review controls', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/')
  await expect(page.locator('.ledger-object')).toHaveAttribute('data-stage', '3')
  expect(await page.locator('.ledger-object').evaluate(element => {
    const transform = getComputedStyle(element).transform
    return transform === 'none' || new DOMMatrixReadOnly(transform).isIdentity
  })).toBeTruthy()
  await page.getByRole('button', { name: 'Review example' }).click()
  await expect(page.getByRole('button', { name: '✓ हाँ, सही है', exact: true })).toBeVisible()
  await page.getByRole('button', { name: '✓ हाँ, सही है', exact: true }).click()
  await expect(page.locator('.ledger-object')).toHaveAttribute('data-stage', '3')
})

test('only worker app registers a service worker and API stays unavailable offline', async ({ page, context }) => {
  await page.goto('/')
  expect(await page.evaluate(async () => (await navigator.serviceWorker.getRegistrations()).length)).toBe(0)
  await page.getByRole('link', { name: /Open Hisaab/ }).first().click()
  await page.evaluate(() => navigator.serviceWorker.ready.then(() => undefined))
  expect(await page.evaluate(async () => (await navigator.serviceWorker.getRegistrations())
    .map(registration => new URL(registration.scope).pathname))).toEqual(['/app/'])
  await page.reload()
  expect(await page.evaluate(async () => (await fetch('/api/health')).ok)).toBeTruthy()
  const cachedPaths = await page.evaluate(async () => {
    const paths: string[] = []
    for (const name of await caches.keys()) {
      for (const request of await (await caches.open(name)).keys()) paths.push(new URL(request.url).pathname)
    }
    return paths
  })
  expect(cachedPaths.some(path => /^\/(api|media)(\/|$)/.test(path))).toBeFalsy()
  await context.setOffline(true)
  await page.reload()
  await expect(page.getByRole('button', { name: 'शुरू करें →' })).toBeVisible()
  expect(await page.evaluate(async () => {
    try { await fetch('/api/health'); return true } catch { return false }
  })).toBeFalsy()
})

test('visiting landing retires the former root-scoped Hisaab service worker', async ({ page }) => {
  await page.goto('/')
  await page.evaluate(async () => {
    await navigator.serviceWorker.register('/sw.js', { scope: '/' })
    await navigator.serviceWorker.ready
  })
  expect(await page.evaluate(async () => (await navigator.serviceWorker.getRegistrations())
    .some(registration => new URL(registration.scope).pathname === '/'))).toBeTruthy()
  await page.reload()
  await expect.poll(() => page.evaluate(async () => (await navigator.serviceWorker.getRegistrations())
    .map(registration => new URL(registration.scope).pathname))).toEqual([])
  await expect(page.getByRole('heading', { name: 'बोल दो, हिसाब पक्का।' })).toBeVisible()
})
