import {expect, test} from '@playwright/test'
import {hi} from '../src/strings.hi'

async function openLedger(page: import('@playwright/test').Page) {
  await page.goto('/app/')
  await page.getByRole('button',{name:'Get started'}).click()
  await page.getByRole('button',{name:'Work and payment example'}).click()
  await page.getByRole('button',{name:'Yes, confirm'}).click()
  await page.getByRole('button',{name:'Yes, confirm'}).click()
  await expect(page.locator('.employer')).toHaveCount(1)
  await page.locator('.employer').click()
  await page.locator('#statement-month').fill('2026-10')
}

test('monthly image downloads a real PNG from owned totals without ledger writes',async ({page})=>{
  await openLedger(page)
  const mutations: string[] = []
  page.on('request',r=>{if(r.url().includes('/api/') && r.method() !== 'GET') mutations.push(r.url())})
  const response = page.waitForResponse(r=>r.url().includes('/api/statement-summary?'))
  await page.getByRole('button',{name:'Prepare image summary',exact:true}).click()
  const summary = await (await response).json()
  expect(summary.period_earned_inr).toBe(500)
  expect(summary.period_received_inr).toBe(200)
  expect(summary.closing_balance_inr).toBe(300)
  const image = page.getByRole('img',{name:'Monthly balance summary'})
  await expect(image).toBeVisible()
  await expect(page.getByText(/Sharing this image reveals/)).toBeVisible()
  expect(await image.evaluate((el:HTMLImageElement)=>({width:el.naturalWidth,height:el.naturalHeight}))).toEqual({width:1200,height:1400})
  const downloaded = page.waitForEvent('download')
  await page.getByRole('button',{name:'Download image',exact:false}).click()
  const file = await downloaded
  expect(file.suggestedFilename()).toMatch(/^hisaab-summary-2026-10-[A-Za-z0-9_-]+\.png$/)
  const stream = await file.createReadStream()
  const chunks: Buffer[] = []
  for await (const chunk of stream!) chunks.push(Buffer.from(chunk))
  const bytes = Buffer.concat(chunks)
  expect([...bytes.subarray(0,8)]).toEqual([137,80,78,71,13,10,26,10])
  expect(bytes.readUInt32BE(16)).toBe(1200)
  expect(bytes.readUInt32BE(20)).toBe(1400)
  expect(mutations).toEqual([])
  expect(await page.locator('body').evaluate(el=>el.scrollWidth <= window.innerWidth)).toBe(true)
  await page.locator('#statement-month').fill('2026-09')
  await expect(image).toHaveCount(0)
  await expect(page.getByRole('button',{name:'Download image',exact:false})).toHaveCount(0)
})

test('late image response cannot restore a cleared export after leaving the ledger',async ({page})=>{
  await openLedger(page)
  let release!: () => void
  const held = new Promise<void>(resolve=>{release=resolve})
  let entered!: () => void
  const started = new Promise<void>(resolve=>{entered=resolve})
  await page.route('**/api/statement-summary?*',async route=>{
    const response = await route.fetch()
    entered()
    await held
    await route.fulfill({response}).catch(()=>{})
  })
  await page.getByRole('button',{name:'Prepare image summary',exact:true}).click()
  await started
  await expect(page.getByRole('button',{name:'Preparing image…',exact:true})).toBeDisabled()
  await expect(page.getByRole('button',{name:'Prepare PDF',exact:true})).toBeDisabled()
  await expect(page.locator('.statement-box')).toHaveAttribute('aria-busy','true')
  await page.getByRole('button',{name:'Settings',exact:true}).click()
  release()
  await expect(page.getByRole('heading',{name:'Settings',exact:true})).toBeVisible()
  await expect(page.locator('.summary-preview')).toHaveCount(0)
  await page.getByRole('button',{name:'Back',exact:false}).click()
  await page.locator('.employer').click()
  await expect(page.locator('.summary-preview')).toHaveCount(0)
  await expect(page.getByRole('button',{name:'Download image',exact:false})).toHaveCount(0)
})

test('Hindi summary shares an actual PNG file only after the share button is pressed',async ({page})=>{
  await page.addInitScript(()=>{
    Object.defineProperty(navigator,'canShare',{configurable:true,value:({files}:{files:File[]})=>files?.[0]?.type === 'image/png'})
    Object.defineProperty(navigator,'share',{configurable:true,value:async ({files}:{files:File[]})=>{
      Object.assign(window,{__sharedSummary:{name:files[0].name,type:files[0].type,size:files[0].size}})
    }})
  })
  await openLedger(page)
  await page.getByLabel('Interface language').selectOption('hi')
  await page.getByRole('button',{name:hi.summaryPrepare,exact:true}).click()
  await expect(page.getByRole('img',{name:hi.summaryTitle})).toBeVisible()
  expect(await page.evaluate(()=>('__sharedSummary' in window))).toBe(false)
  await page.getByRole('button',{name:hi.summaryShare,exact:true}).click()
  const shared = await page.evaluate(()=>(window as unknown as {__sharedSummary:{name:string;type:string;size:number}}).__sharedSummary)
  expect(shared.type).toBe('image/png')
  expect(shared.name).toMatch(/\.png$/)
  expect(shared.size).toBeGreaterThan(1000)
})
