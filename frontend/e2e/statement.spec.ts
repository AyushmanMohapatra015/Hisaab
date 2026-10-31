import fs from 'fs/promises'
import { expect, test, type Page, type Route } from '@playwright/test'

// Existing Hindi-flow regressions explicitly select Hindi; English is tested separately.
test.beforeEach(async ({page}) => {
  await page.addInitScript(() => localStorage.setItem('hisaab-ui-language', 'hi'))
})
import { hi } from '../src/strings.hi'

const VALID_PDF_A = Buffer.from('%PDF-1.7\n%' + 'A'.repeat(180) + '\n%%EOF\n', 'utf-8')
const VALID_PDF_B = Buffer.from('%PDF-1.7\n%' + 'B'.repeat(220) + '\n%%EOF\n', 'utf-8')

async function setupCommittedEmployer(page: Page) {
  await page.goto('/app/')
  await page.getByRole('button', { name: hi.start, exact: true }).click()
  await page.getByRole('button', { name: hi.mockAdd, exact: true }).click()
  // Stage 1: IDENTITY acknowledgement
  await expect(page.getByText('नया मालिक शर्मा जी जोड़ूँ?')).toBeVisible()
  await page.getByRole('button', { name: hi.yes, exact: false }).click()
  // Stage 2: FINAL read-back confirmation
  await expect(page.getByText(/तारीख .*सही है\?/)).toBeVisible()
  await page.getByRole('button', { name: hi.yes, exact: false }).click()
  // Part A / P0 financial expectation: 1 day @ 500 - 200 received = ₹300 balance
  const employerCard = page.getByRole('button', { name: /शर्मा जी.*दिन का काम/ })
  await expect(employerCard).toContainText('₹300')
  await employerCard.click()
  await expect(page.getByRole('heading', { name: hi.statementSection, exact: true })).toBeVisible()
}

test('prepares and downloads an authenticated statement PDF without leaking bearer tokens in URL or file', async ({ page }, testInfo) => {
  const seenRequests: { url: string; auth: string | undefined }[] = []
  await page.route('**/api/statement.pdf*', async route => {
    const req = route.request()
    seenRequests.push({ url: req.url(), auth: req.headers()['authorization'] })
    const url = new URL(req.url())
    const month = url.searchParams.get('month') || '2026-10'
    await route.fulfill({
      status: 200,
      contentType: 'application/pdf',
      headers: {
        'Content-Disposition': `attachment; filename="hisaab-statement-${month}-empsharm.pdf"`,
        'Cache-Control': 'private, no-store',
        'X-Content-Type-Options': 'nosniff',
      },
      body: VALID_PDF_A,
    })
  })

  await setupCommittedEmployer(page)
  const token = await page.evaluate(() => localStorage.getItem('hisaab-token'))
  expect(token).toBeTruthy()

  const monthInput = page.locator('#statement-month')
  await expect(monthInput).toHaveValue(/^\d{4}-(0[1-9]|1[0-2])$/)
  await monthInput.fill('2026-10')

  await page.getByRole('button', { name: hi.statementPrepare, exact: true }).click()
  await expect(page.getByText(`${hi.statementReady} (2026-10)`)).toBeVisible()
  await page.screenshot({path: testInfo.outputPath('statement-ready.png'), fullPage: true})

  expect(seenRequests).toHaveLength(1)
  expect(seenRequests[0].auth).toBe(`Bearer ${token}`)
  expect(seenRequests[0].url).not.toContain(token!)
  expect(seenRequests[0].url).toContain('month=2026-10')

  const downloadPromise = page.waitForEvent('download')
  await page.getByRole('button', { name: hi.statementDownload, exact: true }).click()
  const download = await downloadPromise
  expect(download.suggestedFilename()).toBe('hisaab-statement-2026-10-empsharm.pdf')
  const filePath = await download.path()
  expect(filePath).toBeTruthy()
  const content = await fs.readFile(filePath!)
  expect(content.subarray(0, 5).toString('ascii')).toBe('%PDF-')
  expect(content.toString('utf-8')).not.toContain(token!)
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBeTruthy()
})

test('deterministic race: when month A finishes after month B, only month B can be downloaded or shared', async ({ page }) => {
  let routeMonthA: Route | undefined
  let routeMonthB: Route | undefined

  await page.route('**/api/statement.pdf*', async route => {
    const url = new URL(route.request().url())
    const month = url.searchParams.get('month')
    if (month === '2026-09') {
      routeMonthA = route
      return
    }
    if (month === '2026-10') {
      routeMonthB = route
      return
    }
    await route.abort()
  })

  await setupCommittedEmployer(page)
  const monthInput = page.locator('#statement-month')

  // 1. Select Month A (2026-09, empty month notice shown) and start preparation
  await monthInput.fill('2026-09')
  await expect(page.getByText(hi.statementEmptyMonth)).toBeVisible()
  await page.getByRole('button', { name: hi.statementPrepare, exact: true }).click()
  await expect.poll(() => Boolean(routeMonthA)).toBe(true)

  // 2. Switch to Month B (2026-10) before Month A finishes, and start Month B preparation
  await monthInput.fill('2026-10')
  await page.getByRole('button', { name: hi.statementPrepare, exact: true }).click()
  await expect.poll(() => Boolean(routeMonthB)).toBe(true)

  // 3. Complete Month B first
  await routeMonthB!.fulfill({
    status: 200,
    contentType: 'application/pdf',
    headers: { 'Content-Disposition': 'attachment; filename="hisaab-statement-2026-10-monthB.pdf"' },
    body: VALID_PDF_B,
  })
  await expect(page.getByText(`${hi.statementReady} (2026-10)`)).toBeVisible()

  // 4. Now attempt to fulfill stale Month A after Month B is already ready
  await routeMonthA!
    .fulfill({
      status: 200,
      contentType: 'application/pdf',
      headers: { 'Content-Disposition': 'attachment; filename="hisaab-statement-2026-09-monthA.pdf"' },
      body: VALID_PDF_A,
    })
    .catch(() => {
      /* Aborted request cannot be fulfilled. */
    })
  await page.evaluate(() => new Promise<void>(r => requestAnimationFrame(() => requestAnimationFrame(() => r()))))

  // 5. Prove only Month B is displayed and downloaded
  await expect(page.getByText(`${hi.statementReady} (2026-09)`)).toHaveCount(0)
  await expect(page.getByText(`${hi.statementReady} (2026-10)`)).toBeVisible()

  const downloadPromise = page.waitForEvent('download')
  await page.getByRole('button', { name: hi.statementDownload, exact: true }).click()
  const download = await downloadPromise
  expect(download.suggestedFilename()).toBe('hisaab-statement-2026-10-monthB.pdf')
  const downloadedBytes = await fs.readFile((await download.path())!)
  expect(downloadedBytes.equals(VALID_PDF_B)).toBe(true)

  // 6. Changing month again immediately invalidates Month B's download button
  await monthInput.fill('2026-08')
  await expect(page.getByRole('button', { name: hi.statementDownload, exact: true })).toHaveCount(0)
})

test('Web Share API: supports file share, treats user cancel as non-error, and hides button when unsupported', async ({ page }) => {
  await page.addInitScript(() => {
    const shareState = { calls: 0, mode: 'resolve' as 'resolve' | 'cancel' | 'unsupported', lastFileName: '' }
    Object.assign(window, { __testShare: shareState })
    Object.defineProperty(navigator, 'canShare', {
      configurable: true,
      value: (data?: { files?: File[] }) =>
        shareState.mode !== 'unsupported' && Array.isArray(data?.files) && data.files.length === 1 && data.files[0].type === 'application/pdf',
    })
    Object.defineProperty(navigator, 'share', {
      configurable: true,
      value: async (data: { files?: File[] }) => {
        shareState.calls += 1
        shareState.lastFileName = data.files?.[0]?.name || ''
        if (shareState.mode === 'cancel') {
          throw new DOMException('Share cancelled', 'AbortError')
        }
      },
    })
  })

  await page.route('**/api/statement.pdf*', route =>
    route.fulfill({
      status: 200,
      contentType: 'application/pdf',
      headers: { 'Content-Disposition': 'attachment; filename="hisaab-statement-2026-10-share.pdf"' },
      body: VALID_PDF_A,
    }),
  )

  await setupCommittedEmployer(page)
  await page.getByRole('button', { name: hi.statementPrepare, exact: true }).click()
  const shareBtn = page.getByRole('button', { name: hi.statementShare, exact: true })
  await expect(shareBtn).toBeVisible()

  // 1. Successful share
  await shareBtn.click()
  const afterResolve = await page.evaluate(() => (window as unknown as { __testShare: { calls: number; lastFileName: string } }).__testShare)
  expect(afterResolve.calls).toBe(1)
  expect(afterResolve.lastFileName).toBe('hisaab-statement-2026-10-share.pdf')

  // 2. User cancels share sheet -> no error banner shown
  await page.evaluate(() => {
    ;(window as unknown as { __testShare: { mode: string } }).__testShare.mode = 'cancel'
  })
  await shareBtn.click()
  await expect(page.getByRole('alert')).toHaveCount(0)

  // 3. When canShare is false -> Share button is omitted while Download remains available
  await page.evaluate(() => {
    ;(window as unknown as { __testShare: { mode: string } }).__testShare.mode = 'unsupported'
  })
  await page.locator('#statement-month').fill('2026-09')
  await page.getByRole('button', { name: hi.statementPrepare, exact: true }).click()
  await expect(page.getByRole('button', { name: hi.statementDownload, exact: true })).toBeVisible()
  await expect(page.getByRole('button', { name: hi.statementShare, exact: true })).toHaveCount(0)
})

test('handles 503 unavailable, 413 oversize, HTML rejection, retry, and preserves saved financial state', async ({ page }) => {
  let attempt = 0
  await page.route('**/api/statement.pdf*', async route => {
    attempt += 1
    if (attempt === 1) {
      await route.fulfill({ status: 503, json: { detail: 'pdf_renderer_unavailable' } })
    } else if (attempt === 2) {
      await route.fulfill({ status: 413, json: { detail: 'statement_row_limit_exceeded' } })
    } else if (attempt === 3) {
      // Malformed HTML disguised with 200 OK must be rejected before creating a download
      await route.fulfill({ status: 200, contentType: 'text/html', body: '<html>error</html>' })
    } else {
      await route.fulfill({
        status: 200,
        contentType: 'application/pdf',
        headers: { 'Content-Disposition': 'attachment; filename="hisaab-statement-2026-10-retry.pdf"' },
        body: VALID_PDF_A,
      })
    }
  })

  await setupCommittedEmployer(page)
  const prepareBtn = page.getByRole('button', { name: hi.statementPrepare, exact: true })

  // Attempt 1: 503 renderer unavailable
  await prepareBtn.click()
  await expect(page.getByRole('alert')).toContainText(hi.statementUnavailable)
  await expect(page.getByRole('button', { name: hi.statementDownload, exact: true })).toHaveCount(0)

  // Attempt 2: 413 oversize statement
  await prepareBtn.click()
  await expect(page.getByRole('alert')).toContainText(hi.statementTooLarge)

  // Attempt 3: HTML body rejected
  await prepareBtn.click()
  await expect(page.getByRole('alert')).toContainText(hi.statementError)

  // Attempt 4: Retry succeeds; saved ledger entries (₹500 WORK and ₹200 PAYMENT) remain intact
  await prepareBtn.click()
  await expect(page.getByText(`${hi.statementReady} (`)).toBeVisible()
  await expect(page.locator('.entry')).toHaveCount(2)
})

test('stale-session statement response after profile deletion is discarded and never cached in CacheStorage', async ({ page }) => {
  let pendingPdf: Route | undefined
  await page.route('**/api/statement.pdf*', route => {
    pendingPdf = route
  })

  await setupCommittedEmployer(page)
  await page.getByRole('button', { name: hi.statementPrepare, exact: true }).click()
  await expect.poll(() => Boolean(pendingPdf)).toBe(true)

  // Delete profile while statement request is in flight
  await page.getByRole('button', { name: hi.settings, exact: true }).click()
  await page.getByRole('button', { name: hi.delete, exact: true }).click()
  await page.getByRole('button', { name: hi.deleteYes, exact: true }).click()
  await expect(page.getByRole('button', { name: hi.start, exact: true })).toBeVisible()

  await pendingPdf!
    .fulfill({
      status: 200,
      contentType: 'application/pdf',
      body: VALID_PDF_A,
    })
    .catch(() => {})

  await expect(page.getByRole('button', { name: hi.statementDownload, exact: true })).toHaveCount(0)

  // Verify no /api/ or /media/ or statement.pdf entries exist in browser CacheStorage
  const cachedUrls = await page.evaluate(async () => {
    if (!('caches' in window)) return []
    const names = await caches.keys()
    const urls: string[] = []
    for (const name of names) {
      const cache = await caches.open(name)
      const keys = await cache.keys()
      urls.push(...keys.map(k => k.url))
    }
    return urls
  })
  expect(cachedUrls.filter(u => u.includes('/api/') || u.includes('/media/') || u.includes('statement.pdf'))).toEqual([])
})

