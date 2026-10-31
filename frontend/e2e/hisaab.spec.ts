import { expect, test } from '@playwright/test'

// Existing Hindi-flow regressions explicitly select Hindi; English is tested separately.
test.beforeEach(async ({page}) => {
  await page.addInitScript(() => localStorage.setItem('hisaab-ui-language', 'hi'))
})

// ── Existing worker test — updated URL from / to /app/ ──
test('worker confirms a batch, checks the ledger, voids payment, exports and deletes', async ({page}) => {
  await page.goto('/app/')
  await expect(page.getByText('अभ्यास मोड · तय उदाहरण और बीप की आवाज़')).toBeVisible()
  await page.getByRole('button',{name:'शुरू करें →'}).click()
  await page.getByRole('button',{name:'＋ काम और पैसे का उदाहरण'}).click()
  await expect(page.getByRole('button',{name:'✓ हाँ, सही है'})).toBeVisible()
  // There are no employer cards until an explicit confirmation.
  await expect(page.getByRole('button',{name:/शर्मा जी.*दिन का काम/})).toHaveCount(0)
  await page.getByRole('button',{name:'✓ हाँ, सही है'}).click()
  await expect(page.getByText('नया मालिक शर्मा जी जोड़ूँ?')).toHaveCount(0)
  await expect(page.getByRole('button',{name:/शर्मा जी.*दिन का काम/})).toHaveCount(0)
  // Employer acknowledgement is separate from the final full-entry read-back.
  await expect(page.getByText(/तारीख .*सही है\?/)).toBeVisible()
  await page.getByRole('button',{name:'✓ हाँ, सही है'}).click()
  const employer = page.getByRole('button',{name:/शर्मा जी.*दिन का काम/})
  await expect(employer).toContainText('₹300')
  await employer.click()
  await expect(page.getByRole('heading',{name:'पूरा हिसाब'})).toBeVisible()
  await page.getByRole('button',{name:'↶ हटाएँ'}).first().click()
  await expect(page.getByText(/यह एंट्री हटाऊँ/)).toBeVisible()
  await page.getByRole('button',{name:'✓ हाँ, सही है'}).click()
  await page.getByRole('button',{name:'← वापस',exact:true}).click()
  await expect(page.getByRole('button',{name:/शर्मा जी.*दिन का काम/})).toContainText('₹500')
  expect(await page.evaluate(()=>document.documentElement.scrollWidth <= window.innerWidth)).toBeTruthy()
  await page.getByRole('button',{name:'सेटिंग',exact:true}).click()
  const download = page.waitForEvent('download')
  await page.getByRole('button',{name:'मेरा डेटा डाउनलोड करें',exact:false}).click()
  expect((await download).suggestedFilename()).toBe('hisaab-export.json')
  await page.getByRole('button',{name:'रिकॉर्ड जाँचें'}).click()
  await expect(page.getByText('✓ रिकॉर्ड की कड़ियाँ सही हैं')).toBeVisible()
  await page.getByRole('button',{name:'मेरा सारा डेटा मिटाएँ',exact:true}).click()
  await page.getByRole('button',{name:'हाँ, सारा डेटा मिटाएँ',exact:true}).click()
  await expect(page.getByRole('button',{name:'शुरू करें →'})).toBeVisible()
  expect(await page.evaluate(()=>localStorage.getItem('hisaab-token'))).toBeNull()
})

// ── Landing page tests ──
test('landing loads and CTA links to worker app', async ({page}) => {
  await page.goto('/')
  // Hero content is visible
  await expect(page.getByRole('heading', {name: 'बोल दो, हिसाब पक्का।'})).toBeVisible()
  await expect(page.getByText('Record work and payments in Hindi. Review every entry before saving.')).toBeVisible()
  // Primary CTA links to /app/
  const cta = page.getByRole('link', {name: /Open Hisaab/}).first()
  await expect(cta).toBeVisible()
  await expect(cta).toHaveAttribute('href', '/app/')
  // No horizontal overflow
  expect(await page.evaluate(()=>document.documentElement.scrollWidth <= window.innerWidth)).toBeTruthy()
})

test('landing creates no profile, recording, or ledger mutation', async ({page}) => {
  const apiCalls: string[] = []
  page.on('request', req => { if (req.url().includes('/api/')) apiCalls.push(req.url()) })
  await page.goto('/')
  // Wait for page to settle
  await page.waitForTimeout(1500)
  // No profile token set
  expect(await page.evaluate(()=>localStorage.getItem('hisaab-token'))).toBeNull()
  // No API calls to /api/profile or /api/utterance
  await page.waitForTimeout(500)
  expect(apiCalls).toHaveLength(0)
})

test('landing sections and navigation work', async ({page}) => {
  await page.goto('/')
  // How it works section
  await expect(page.getByRole('heading', {name: 'How it works'})).toBeVisible()
  await expect(page.getByRole('heading', {name: 'Speak'})).toBeVisible()
  await expect(page.getByRole('heading', {name: 'Review', exact:true})).toBeVisible()
  await expect(page.getByRole('heading', {name: 'Confirm', exact:true})).toBeVisible()
  // Trust section
  await expect(page.getByRole('heading', {name: 'Privacy & control'})).toBeVisible()
  // Illustrative example label
  await expect(page.getByText('Illustrative example')).toBeVisible()
  // Footer CTA
  const footerCta = page.getByRole('link', {name: /Open Hisaab/}).last()
  await expect(footerCta).toHaveAttribute('href', '/app/')
  // No horizontal overflow
  expect(await page.evaluate(()=>document.documentElement.scrollWidth <= window.innerWidth)).toBeTruthy()
})

test('direct /app/ load works against production build', async ({page}) => {
  await page.goto('/app/')
  await expect(page.getByText('बोल दो, हिसाब पक्का।')).toBeVisible()
  await expect(page.getByRole('button',{name:'शुरू करें →'})).toBeVisible()
  // Refresh should still work
  await page.reload()
  await expect(page.getByRole('button',{name:'शुरू करें →'})).toBeVisible()
})
