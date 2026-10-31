import { expect, test, type Page, type Route } from '@playwright/test'

// Existing Hindi-flow regressions explicitly select Hindi; English is tested separately.
test.beforeEach(async ({page}) => {
  await page.addInitScript(() => localStorage.setItem('hisaab-ui-language', 'hi'))
})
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

async function installSoundLevels(page:Page) {
  await installMicrophone(page)
  await page.addInitScript(()=>{
    Object.assign(window,{__soundAmplitude:4})
    class MeterContext {
      state='running'
      createMediaStreamSource(){return {connect:()=>{}}}
      createAnalyser(){return {fftSize:1024,getByteTimeDomainData:(data:Uint8Array)=>{
        data.fill(128+(window as unknown as {__soundAmplitude:number}).__soundAmplitude)
      }}}
      async close(){}
    }
    Object.defineProperty(window,'AudioContext',{configurable:true,value:MeterContext})
  })
}

for (const deferred of [false, true]) {
  test(`opening an employer releases ${deferred ? 'late-permission' : 'active'} microphone without uploading`,async ({page})=>{
    await prepare(page,false)
    await installMicrophone(page,deferred)
    await page.route('**/api/ledger?*',r=>r.fulfill({json:[]}))
    const uploads:string[]=[]
    page.on('request',r=>{if(r.url().includes('/api/utterance')) uploads.push(r.url())})
    await page.goto('/app/')
    await page.locator('.mic').click()
    await expect.poll(async ()=>(await micState(page)).requested).toBe(1)
    await page.locator('.employer').click()
    await expect(page.getByRole('heading',{name:privateEmployer.name,exact:true})).toBeVisible()
    if (deferred) await page.evaluate(()=>(window as unknown as {__testMic:{allow:()=>void}}).__testMic.allow())
    await expect.poll(async ()=>(await micState(page)).liveTracks).toBe(0)
    await expect(page.locator('.workspace-assistant')).toHaveCount(0)
    await expect(page.locator('.capture-dock')).toHaveCount(0)
    expect(uploads).toEqual([])
    await page.getByRole('button',{name:hi.back,exact:true}).click()
    await expect(page.locator('.mic')).not.toHaveClass(/recording/)
    expect((await micState(page)).started).toBe(deferred ? 0 : 1)
  })
}

test('microphone halo follows actual sampled levels and resets when stopped',async ({page})=>{
  await prepare(page,false)
  await installSoundLevels(page)
  await page.route('**/api/utterance',r=>r.fulfill({json:{state:'NEEDS_CLARIFICATION',reply_text:'Test recording complete',retry_allowed:false}}))
  await page.goto('/app/')
  const mic=page.locator('.mic')
  await mic.click()
  const level=()=>mic.evaluate(e=>Number((e as HTMLElement).style.getPropertyValue('--mic-level')))
  await expect.poll(level).toBeGreaterThan(0)
  const quiet=await level()
  const scale=()=>mic.evaluate(e=>new DOMMatrixReadOnly(getComputedStyle(e,'::before').transform).a)
  await expect.poll(scale).toBeGreaterThan(1)
  const quietScale=await scale()
  await page.evaluate(()=>Object.assign(window,{__soundAmplitude:40}))
  await expect.poll(level).toBeGreaterThan(quiet+.5)
  await expect.poll(scale).toBeGreaterThan(quietScale+.05)
  await page.evaluate(()=>Object.assign(window,{__soundAmplitude:2}))
  await expect.poll(level).toBeLessThan(.05)
  await mic.click()
  await expect(mic).not.toHaveClass(/recording/)
  expect(await level()).toBe(0)
  expect((await micState(page)).liveTracks).toBe(0)
})

test('reduced motion keeps the recording halo static and Settings removes it',async ({page})=>{
  await page.emulateMedia({reducedMotion:'reduce'})
  await prepare(page,false)
  await installSoundLevels(page)
  await page.goto('/app/')
  await page.locator('.mic').click()
  await page.evaluate(()=>Object.assign(window,{__soundAmplitude:40}))
  await expect.poll(()=>page.locator('.mic').evaluate(e=>Number((e as HTMLElement).style.getPropertyValue('--mic-level')))).toBeGreaterThan(.5)
  expect(await page.locator('.mic').evaluate(e=>getComputedStyle(e,'::before').transform)).toBe('none')
  await page.getByRole('button',{name:hi.settings,exact:true}).click()
  await expect(page.locator('.mic')).toHaveCount(0)
  expect((await micState(page)).liveTracks).toBe(0)
  await page.getByRole('button',{name:hi.back,exact:true}).click()
  await expect(page.locator('.mic')).not.toHaveClass(/recording/)
})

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

test('entering Settings releases the microphone without uploading and restores controls on return',async ({page})=>{
  await prepare(page,false)
  await installMicrophone(page)
  const uploads:string[]=[]
  page.on('request',r=>{if(r.url().endsWith('/api/utterance'))uploads.push(r.url())})
  await page.goto('/app/')
  await page.getByRole('button',{name:hi.talk,exact:true}).click()
  await expect.poll(async()=>(await micState(page)).liveTracks).toBe(1)
  await page.getByRole('button',{name:hi.settings,exact:true}).click()
  await expect.poll(async()=>(await micState(page)).liveTracks).toBe(0)
  await expect(page.locator('.workspace-assistant')).toHaveCount(0)
  await page.locator('audio').dispatchEvent('ended')
  expect((await micState(page)).requested).toBe(1)
  expect(uploads).toEqual([])
  await page.getByRole('button',{name:hi.back,exact:true}).click()
  await expect(page.getByRole('button',{name:hi.talk,exact:true})).toBeVisible()
})

test('a reply arriving in Settings stays silent and is available after returning',async ({page})=>{
  await prepare(page)
  await page.addInitScript(()=>{
    Object.assign(window,{__settingsPlayCalls:0})
    HTMLMediaElement.prototype.play=async function(){
      const state=window as unknown as {__settingsPlayCalls:number}
      state.__settingsPlayCalls+=1
    }
  })
  let pending:Route|undefined
  await page.route('**/api/utterance',r=>{pending=r})
  await page.goto('/app/')
  await page.getByRole('button',{name:hi.mockAdd,exact:true}).click()
  await expect.poll(()=>Boolean(pending)).toBe(true)
  await page.getByRole('button',{name:hi.settings,exact:true}).click()
  const response=page.waitForResponse(r=>r.url().endsWith('/api/utterance'))
  await pending!.fulfill({json:{state:'AWAITING_CONFIRM',reply_text:'Deferred review example',reply_audio_url:'/media/deferred.wav',batch_id:'deferred-batch',retry_allowed:false}})
  await (await response).finished()
  await page.evaluate(()=>new Promise<void>(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))))
  await expect(page.locator('.capture-dock')).toHaveCount(0)
  await page.getByRole('button',{name:hi.back,exact:true}).click()
  await expect(page.getByText('Deferred review example')).toBeVisible()
  expect(await page.evaluate(()=>(window as unknown as {__settingsPlayCalls:number}).__settingsPlayCalls)).toBe(0)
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
  await expect(page.getByRole('button', {name: hi.yes, exact: false})).toHaveCount(0)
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
