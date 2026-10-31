import {expect,test} from '@playwright/test'
import {hi} from '../src/strings.hi'

test('final review names its entire 1/2/3-entry scope in both languages and protects the draft',async ({page})=>{
  await page.goto('/app/')
  await page.getByRole('button',{name:'Get started'}).click()
  await expect(page.getByRole('heading',{name:'My ledger',exact:true})).toBeVisible()
  for(const count of [1,2,3]){
    await page.reload()
    await page.getByLabel('Interface language').selectOption('en')
    const ops=Array.from({length:count},(_,i)=>({kind:i===0?'WORK':'PAYMENT',employer:'Synthetic employer',date:'2026-10-30',days:1,rate_inr:500,amount_inr:200}))
    await page.route('**/api/utterance',r=>r.fulfill({json:{state:'AWAITING_CONFIRM',confirmation_stage:'FINAL',ops_preview:ops,reply_text:'Synthetic review',batch_id:'synthetic',retry_allowed:false}}),{times:1})
    await page.getByRole('button',{name:'Work and payment example'}).click()
    await expect(page.locator('.draft-scope')).toContainText(`Review ${count} ${count===1?'entry':'entries'}. Nothing saved yet.`)
    await expect(page.getByRole('button',{name:`Yes, confirm — save ${count} ${count===1?'entry':'entries'}`,exact:false})).toBeVisible()
    await expect(page.locator('.review-entry')).toHaveCount(count)
    await expect(page.locator('time[datetime="2026-10-30"]').first()).toContainText('30 Oct 2026')
    await expect(page.getByRole('button',{name:'Work and payment example'})).toBeDisabled()
    await expect(page.locator('.employer')).toHaveCount(0)
    await page.getByLabel('Interface language').selectOption('hi')
    await expect(page.locator('.draft-scope')).toContainText(String(count))
    await expect(page.getByRole('button',{name:(count===1?hi.finalSaveOne:hi.finalSaveMany.replace('{count}',String(count))),exact:true})).toBeVisible()
    await expect(page.locator('.review-entry')).toHaveCount(count)
    await expect(page.locator('.employer')).toHaveCount(0)
  }
})
