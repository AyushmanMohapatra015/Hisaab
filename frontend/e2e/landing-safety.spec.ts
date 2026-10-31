import { expect, test } from '@playwright/test'

// Existing Hindi-flow regressions explicitly select Hindi; English is tested separately.
test.beforeEach(async ({page}) => {
  await page.addInitScript(() => localStorage.setItem('hisaab-ui-language', 'hi'))
})

test('example requires explicit confirmation and never calls an API or changes a profile', async ({page}) => {
  await page.addInitScript(() => localStorage.setItem('hisaab-token', 'existing-private-token'))
  const calls: string[] = []
  page.on('request', r => { if (r.url().includes('/api/')) calls.push(r.url()) })
  await page.goto('/')
  await expect(page.getByText('Draft · not saved', {exact:true})).toBeVisible()
  await page.waitForTimeout(400)
  await expect(page.getByRole('button', {name:'Reset example'})).toHaveCount(0)
  await page.getByRole('button', {name:'Confirm example entry'}).click()
  await expect(page.getByText('Example confirmed', {exact:true}).first()).toBeVisible()
  await page.getByRole('button', {name:'Reset example'}).click()
  await expect(page.getByRole('button', {name:'Confirm example entry'})).toBeVisible()
  expect(calls).toEqual([])
  expect(await page.evaluate(() => localStorage.getItem('hisaab-token'))).toBe('existing-private-token')
})

test('desktop scrubs while phone playback is opt-in and pauses offscreen', async ({page}, info) => {
  const media: string[] = []
  page.on('request', r => { if (r.url().includes('hero-motion.mp4')) media.push(r.url()) })
  await page.goto('/')
  if (info.project.name === 'phone') {
    await expect(page.getByRole('button', {name:'Play animation'})).toBeVisible()
    expect(media).toEqual([])
    await page.getByRole('button', {name:'Play animation'}).click()
    await expect(page.getByRole('button', {name:'Stop animation'})).toBeVisible()
    await page.locator('#trust').scrollIntoViewIfNeeded()
    await expect.poll(() => page.locator('video').evaluate(v => (v as HTMLVideoElement).paused)).toBe(true)
  } else {
    await expect(page.locator('video')).toHaveClass(/--visible/)
    await page.mouse.move(250, 400)
    await expect.poll(() => page.locator('video').evaluate(v => (v as HTMLVideoElement).currentTime)).toBeGreaterThan(1)
    const before = await page.locator('video').evaluate(v => (v as HTMLVideoElement).currentTime)
    await page.mouse.move(1100, 400)
    await expect.poll(() => page.locator('video').evaluate(v => (v as HTMLVideoElement).currentTime)).toBeGreaterThan(before + 1)
  }
})

test('reduced motion keeps a static poster and a usable draft example', async ({page}) => {
  await page.emulateMedia({reducedMotion:'reduce'})
  const media: string[] = []
  page.on('request', r => {if(r.url().includes('hero-motion.mp4')) media.push(r.url())})
  await page.goto('/')
  await expect(page.locator('video')).toHaveCount(0)
  await expect(page.locator('.hl-hero-poster')).toBeVisible()
  await expect(page.getByRole('button', {name:'Play animation'})).toHaveCount(0)
  await page.getByRole('button', {name:'Confirm example entry'}).click()
  await expect(page.getByRole('button', {name:'Reset example'})).toBeVisible()
  expect(media).toEqual([])
})

test('missing media leaves readable content and the real app link', async ({page}) => {
  await page.route('**/landing/hero-*', r => r.abort())
  await page.goto('/')
  await expect(page.getByRole('heading', {level:1})).toBeVisible()
  await expect(page.getByRole('link', {name:'Open Hisaab',exact:true}).first()).toHaveAttribute('href','/app/')
  await expect.poll(() => page.locator('.hl-hero-poster').count()).toBe(0)
  await page.getByRole('button', {name:'Confirm example entry'}).click()
  await expect(page.getByRole('button', {name:'Reset example'})).toBeVisible()
})

test('narrow screen headline fits and keyboard skip reaches it', async ({page}) => {
  await page.setViewportSize({width:320,height:700})
  await page.goto('/')
  await page.keyboard.press('Tab')
  await expect(page.getByRole('link', {name:'Skip to content'})).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(page.getByRole('heading', {level:1})).toBeFocused()
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  expect(await page.locator('.hl-headline-line').evaluateAll(nodes => nodes.every(n => n.getBoundingClientRect().right <= innerWidth))).toBe(true)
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
