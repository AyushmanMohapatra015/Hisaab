import {expect, test, type Page} from '@playwright/test'

// Existing Hindi-flow regressions explicitly select Hindi; English is tested separately.
test.beforeEach(async ({page}) => {
  await page.addInitScript(() => localStorage.setItem('hisaab-ui-language', 'hi'))
})
import {hi} from '../src/strings.hi'

function wav() {
  const b = Buffer.alloc(32044)
  b.write('RIFF'); b.writeUInt32LE(b.length - 8,4); b.write('WAVEfmt ',8)
  b.writeUInt32LE(16,16); b.writeUInt16LE(1,20); b.writeUInt16LE(1,22)
  b.writeUInt32LE(16000,24); b.writeUInt32LE(32000,28)
  b.writeUInt16LE(2,32); b.writeUInt16LE(16,34); b.write('data',36); b.writeUInt32LE(32000,40)
  return b
}
async function prepare(page: Page, field: 'rate'|'amount' = 'rate') {
  await page.goto('/app/')
  await page.getByRole('button',{name:hi.start,exact:true}).click()
  // Replace only the sample audio with a synthetic missing-field fixture;
  // the resulting turn still goes through the real backend handler and ledger.
  await page.route('**/api/utterance',async route => {
    const response = await page.request.post('/api/utterance', {
      headers:{Authorization:route.request().headers().authorization},
      multipart:{audio:{name:`keypad-${field}.wav`,mimeType:'audio/wav',buffer:wav()}},
    })
    await route.fulfill({response})
  },{times:1})
  await page.getByRole('button',{name:hi.mockAdd,exact:true}).click()
  await page.getByRole('button',{name:hi.keypadOpen,exact:true}).click()
  const token = await page.evaluate(() => localStorage.getItem('hisaab-token')!)
  return {Authorization:`Bearer ${token}`}
}
for (const field of ['rate','amount'] as const) {
  test(`typed ${field} reaches readback but requires final yes`,async ({page},info) => {
    const headers = await prepare(page,field)
    await page.locator('#keypad-value').fill(field === 'rate' ? '500' : '200')
    await page.screenshot({path:info.outputPath('keypad.png'),fullPage:true})
    const [typed] = await Promise.all([
      page.waitForResponse(r => r.url().endsWith('/api/clarification/keypad')),
      page.getByRole('button',{name:hi.keypadSubmit,exact:true}).click(),
    ])
    expect((await typed.json()).confirmation_stage).toBe('IDENTITY')
    expect(await (await page.request.get('/api/ledger',{headers})).json()).toEqual([])
    for (const expected of field === 'amount' ? ['PLAUSIBILITY','FINAL',undefined] : ['FINAL',undefined]) {
      const button = page.getByRole('button',{name:hi.yes,exact:false})
      await expect(button).toBeEnabled()
      const [response] = await Promise.all([
        page.waitForResponse(r => r.url().endsWith('/api/confirm')), button.click(),
      ])
      const body = await response.json()
      expect(body.confirmation_stage).toBe(expected)
      if (expected) expect(await (await page.request.get('/api/ledger',{headers})).json()).toEqual([])
      else expect(body.state).toBe('COMMITTED')
    }
    const rows = await (await page.request.get('/api/ledger',{headers})).json()
    expect(rows).toHaveLength(1)
    expect(rows[0].amount_inr).toBe(field === 'rate' ? 500 : 200)
    expect(rows[0].keypad_inputs[0].value_inr).toBe(field === 'rate' ? 500 : 200)
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  })
}

test('invalid drafts are preserved and cannot submit; cancel/navigation clear digits',async ({page}) => {
  await prepare(page)
  const input = page.locator('#keypad-value')
  const submit = page.getByRole('button',{name:hi.keypadSubmit,exact:true})
  for (const text of ['5.5','-5','1e3','1234567890','05','१२']) {
    await input.fill(text)
    await expect(input).toHaveValue(text)
    await expect(submit).toBeDisabled()
    await expect(page.getByText(hi.keypadInvalid,{exact:true})).toBeVisible()
  }
  await page.getByRole('button',{name:hi.keypadCancel,exact:true}).click()
  await page.getByRole('button',{name:hi.keypadOpen,exact:true}).click()
  await expect(input).toHaveValue('')
  await input.fill('500')
  await page.getByRole('button',{name:hi.settings,exact:true}).click()
  await page.getByRole('button',{name:hi.back,exact:true}).click()
  await expect(input).toHaveCount(0)
  await expect(page.getByRole('button',{name:hi.keypadOpen,exact:true})).toHaveCount(0)
})

test('double submit sends one authenticated request and holds navigation until reply',async ({page}) => {
  await prepare(page)
  await page.locator('#keypad-value').fill('500')
  let release!:()=>void
  const held = new Promise<void>(resolve => {release=resolve})
  let count=0
  await page.route('**/api/clarification/keypad',async route => {
    count++
    expect(route.request().headers().authorization).toMatch(/^Bearer /)
    expect(route.request().postDataJSON().value).toBe('500')
    expect(new URL(route.request().url()).search).toBe('')
    await held
    await route.continue()
  })
  await page.getByRole('button',{name:hi.keypadSubmit,exact:true}).evaluate((button:HTMLButtonElement) => {button.click();button.click()})
  await expect.poll(()=>count).toBe(1)
  await expect(page.getByRole('button',{name:hi.settings,exact:true})).toBeDisabled()
  release()
  await expect(page.getByRole('button',{name:hi.yes,exact:false})).toBeVisible()
  expect(count).toBe(1)
})

test('profile change clears digits and ignores an older keypad error',async ({page}) => {
  await prepare(page)
  await page.locator('#keypad-value').fill('500')
  let release!:()=>void
  const held = new Promise<void>(resolve => {release=resolve})
  let seen=false
  await page.route('**/api/clarification/keypad',async route => {
    seen=true
    await held
    await route.fulfill({status:409,json:{detail:'stale'}}).catch(()=>{})
  })
  await page.getByRole('button',{name:hi.keypadSubmit,exact:true}).click()
  await expect.poll(()=>seen).toBe(true)
  const token = (await (await page.request.post('/api/profile',{data:{}})).json()).token
  await page.evaluate(token => {
    const oldValue=localStorage.getItem('hisaab-token')
    localStorage.setItem('hisaab-token',token)
    window.dispatchEvent(new StorageEvent('storage',{key:'hisaab-token',oldValue,newValue:token,storageArea:localStorage}))
  },token)
  release()
  await expect(page.locator('#keypad-value')).toHaveCount(0)
  await expect(page.getByRole('button',{name:hi.settings,exact:true})).toBeEnabled()
  await expect(page.getByText(hi.keypadStale,{exact:true})).toHaveCount(0)
  expect(await page.evaluate(()=>localStorage.getItem('hisaab-token'))).toBe(token)
})
