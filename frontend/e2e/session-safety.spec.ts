import { expect, test, type Page, type Route } from '@playwright/test'
import { hi } from '../src/strings.hi'

const tokenKey = 'hisaab-token'
const privateEmployer = {
  id: 'old-employer', name: 'गुप्त मालिक', balance_inr: 300,
  days_total: 1, earned: 500, received: 200,
}

async function prepare(page: Page, mock = true) {
  await page.addInitScript(() => localStorage.setItem('hisaab-token', 'old-token'))
  await page.route('**/api/health', route => route.fulfill({json: {mock, confirm_by_voice: true}}))
  await page.route('**/api/employers', route => route.fulfill({
    json: route.request().headers().authorization === 'Bearer old-token' ? [privateEmployer] : [],
  }))
  await page.route('**/api/me', route => route.fulfill({status: 204}))
  await page.route('**/api/profile', route => route.fulfill({json: {token: 'new-token'}}))
}

async function removeProfile(page: Page) {
  await page.getByRole('button', {name: hi.settings, exact: true}).click()
  await page.getByRole('button', {name: hi.delete, exact: true}).click()
  await page.getByRole('button', {name: hi.deleteYes, exact: true}).click()
  await expect(page.getByRole('button', {name: hi.start, exact: true})).toBeVisible()
}

async function installMicrophone(page: Page, deferPermission = false) {
  await page.addInitScript(({deferPermission}) => {
    const state = {
      liveTracks: 0, requested: 0, granted: 0, started: 0,
      allow: null as null | (() => void),
    }
    Object.assign(window, {__testMic: state})
    Object.defineProperty(navigator, 'mediaDevices', {configurable: true, value: {
      getUserMedia: async () => {
        state.requested += 1
        if (deferPermission) await new Promise<void>(resolve => { state.allow = resolve })
        state.liveTracks += 1
        state.granted += 1
        let stopped = false
        return {getTracks: () => [{stop: () => {
          if (!stopped) { stopped = true; state.liveTracks -= 1 }
        }}]}
      },
    }})
    class Recorder {
      static isTypeSupported() { return true }
      state = 'inactive'
      mimeType = 'audio/webm'
      ondataavailable: null | ((event: {data: Blob}) => void) = null
      onstop: null | (() => void) = null
      onerror = null
      start() { this.state = 'recording'; state.started += 1 }
      stop() {
        this.state = 'inactive'
        queueMicrotask(() => {
          this.ondataavailable?.({data: new Blob(['synthetic audio'])})
          this.onstop?.()
        })
      }
    }
    Object.defineProperty(window, 'MediaRecorder', {configurable: true, value: Recorder})
    Object.defineProperty(window, 'AudioContext', {configurable: true, value: undefined})
    HTMLMediaElement.prototype.play = async () => {}
    HTMLMediaElement.prototype.pause = () => {}
    HTMLMediaElement.prototype.load = () => {}
  }, {deferPermission})
}

async function micState(page: Page) {
  return page.evaluate(() => (window as unknown as {
    __testMic: {liveTracks: number; requested: number; granted: number; started: number}
  }).__testMic)
}

test('deleting a profile stops capture and discards its onstop upload', async ({page}) => {
  await prepare(page, false)
  await installMicrophone(page)
  const uploads: string[] = []
  page.on('request', request => { if (request.url().endsWith('/api/utterance')) uploads.push(request.url()) })
  await page.goto('/app/')
  await page.getByRole('button', {name: hi.talk, exact: true}).click()
  await expect.poll(async () => (await micState(page)).liveTracks).toBe(1)

  await removeProfile(page)
  await expect.poll(async () => (await micState(page)).liveTracks).toBe(0)
  await page.locator('audio').dispatchEvent('ended')
  expect((await micState(page)).requested).toBe(1)
  expect(uploads).toEqual([])
  expect(await page.evaluate(key => localStorage.getItem(key), tokenKey)).toBeNull()
})

test('permission granted after deletion is immediately released without recording', async ({page}) => {
  await prepare(page, false)
  await installMicrophone(page, true)
  await page.goto('/app/')
  await page.getByRole('button', {name: hi.talk, exact: true}).click()
  await expect.poll(async () => (await micState(page)).requested).toBe(1)
  await removeProfile(page)
  await page.evaluate(() => (window as unknown as {__testMic: {allow: () => void}}).__testMic.allow())
  await expect.poll(async () => (await micState(page)).granted).toBe(1)
  await expect.poll(async () => (await micState(page)).liveTracks).toBe(0)
  expect((await micState(page)).started).toBe(0)
})

test('a late private reply cannot populate a newly created profile', async ({page}) => {
  await prepare(page)
  let pending: Route | undefined
  await page.route('**/api/utterance', route => { pending = route })
  await page.goto('/app/')
  await page.getByRole('button', {name: hi.mockAdd, exact: true}).click()
  await expect.poll(() => Boolean(pending)).toBe(true)
  await removeProfile(page)
  await page.getByRole('button', {name: hi.start, exact: true}).click()
  await expect(page.getByRole('heading', {name: hi.home, exact: true})).toBeVisible()
  await pending!.fulfill({json: {
    state: 'AWAITING_CONFIRM', reply_text: 'OLD PROFILE PRIVATE REPLY',
    batch_id: 'old-batch', retry_allowed: false,
  }}).catch(() => { /* A cancelled request can no longer be fulfilled. */ })
  await page.evaluate(() => new Promise<void>(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))))
  await expect(page.getByText('OLD PROFILE PRIVATE REPLY')).toHaveCount(0)
  await expect(page.getByRole('button', {name: hi.yes, exact: true})).toHaveCount(0)
  await expect(page.getByText(privateEmployer.name, {exact: true})).toHaveCount(0)
  expect(await page.evaluate(key => localStorage.getItem(key), tokenKey)).toBe('new-token')
})

test('an expired session clears private UI and returns to onboarding from any API action', async ({page}) => {
  await prepare(page)
  await page.route('**/api/integrity', route => route.fulfill({status: 401, json: {detail: 'profile_required'}}))
  await page.goto('/app/')
  await expect(page.getByText(privateEmployer.name, {exact: true})).toBeVisible()
  await page.getByRole('button', {name: hi.settings, exact: true}).click()
  await page.getByRole('button', {name: hi.integrity, exact: true}).click()
  await expect(page.getByRole('button', {name: hi.start, exact: true})).toBeVisible()
  await expect(page.getByText(hi.sessionExpired, {exact: true})).toBeVisible()
  expect(await page.evaluate(key => localStorage.getItem(key), tokenKey)).toBeNull()
  await page.getByRole('button', {name: hi.start, exact: true}).click()
  await expect(page.getByRole('heading', {name: hi.home, exact: true})).toBeVisible()
  await expect(page.getByText(privateEmployer.name, {exact: true})).toHaveCount(0)
})

test('a late 401 for the previous token does not remove a newer profile token', async ({page}) => {
  await prepare(page)
  let oldHealth: Route | undefined
  await page.route('**/api/health', route => {
    if (route.request().headers().authorization === 'Bearer old-token') oldHealth = route
    else return route.fulfill({json: {mock: true, confirm_by_voice: true}})
  })
  await page.goto('/app/')
  await expect.poll(() => Boolean(oldHealth)).toBe(true)
  await expect(page.getByText(privateEmployer.name, {exact: true})).toBeVisible()
  await removeProfile(page)
  await page.getByRole('button', {name: hi.start, exact: true}).click()
  await expect(page.getByRole('heading', {name: hi.home, exact: true})).toBeVisible()
  const response = page.waitForResponse(value => value.url().endsWith('/api/health') && value.status() === 401)
  await oldHealth!.fulfill({status: 401, json: {detail: 'profile_required'}})
  await response
  await page.evaluate(() => new Promise<void>(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))))
  expect(await page.evaluate(key => localStorage.getItem(key), tokenKey)).toBe('new-token')
  await expect(page.getByRole('heading', {name: hi.home, exact: true})).toBeVisible()
  await expect(page.getByText(hi.sessionExpired, {exact: true})).toHaveCount(0)
})
