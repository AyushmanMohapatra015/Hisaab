import {expect, test} from '@playwright/test'

test('English interface exposes the original Hindi phrase and its meaning',async ({page})=>{
  await page.goto('/app/')
  await page.getByRole('button',{name:'Get started'}).click()
  await page.getByText('Hindi phrase to try',{exact:true}).click()
  await expect(page.locator('.voice-example [lang=hi]')).toContainText('पाँच सौ')
  await expect(page.locator('.voice-example [lang=en]')).toContainText('₹500')
  await page.getByRole('button',{name:'Settings',exact:true}).click()
  await expect(page.locator('.voice-example')).toHaveCount(0)
})

test('Settings shows only settings and preserves an unsaved review on return',async ({page})=>{
  await page.goto('/app/')
  await page.getByRole('button',{name:'Get started'}).click()
  await page.getByRole('button',{name:'Work and payment example'}).click()
  await expect(page.getByText(/Add new employer:/)).toBeVisible()
  await page.getByRole('button',{name:'Settings',exact:true}).click()
  await expect(page.getByRole('heading',{name:'Settings',exact:true})).toBeVisible()
  await expect(page.locator('.workspace-assistant')).toHaveCount(0)
  await expect(page.locator('.capture-dock')).toHaveCount(0)
  await expect(page.locator('.reply')).toHaveCount(0)
  await expect(page.locator('.mock-tools')).toHaveCount(0)
  await expect(page.getByRole('button',{name:'Download my data',exact:false})).toBeVisible()
  await page.getByRole('button',{name:'Back',exact:false}).click()
  await expect(page.getByRole('heading',{name:'Record work'})).toBeVisible()
  await expect(page.getByText(/Add new employer:/)).toBeVisible()
  await expect(page.locator('.employer')).toHaveCount(0)
  await page.getByRole('button',{name:'Yes, confirm'}).click()
  await expect(page.getByText(/Check every detail before saving/)).toBeVisible()
  await expect(page.locator('.employer')).toHaveCount(0)
})

test('all current clarification and recovery templates have fixed English equivalents',async ({page})=>{
  await page.goto('/app/')
  await page.getByRole('button',{name:'Get started'}).click()
  const cases = [
    ['समझ नहीं आया, फिर से बोलिए।','I could not understand. Please speak again in Hindi.'],
    ['थोड़ी देर बाद फिर कोशिश करें।','Please try again shortly.'],
    ['किसके यहाँ काम किया?','Who did you work for?'],
    ['दिहाड़ी कितनी थी?','What was your daily rate?'],
    ['रकम फिर से बोलिए।','Please repeat the amount.'],
    ['कितने दिन काम किया?','How many days did you work?'],
    ['किसका हिसाब बताऊँ?','Which employer’s balance would you like?'],
    ['अभी हिसाब दिनों में लिख सकते हैं। कितने दिन काम किया?','Work is currently recorded in days. How many days did you work?'],
    ['यह रिकॉर्डिंग अब उपलब्ध नहीं है। कृपया फिर से बोलिए।','This recording is no longer available. Please record again.'],
  ]
  for(const [original,english] of cases){
    await page.route('**/api/utterance',r=>r.fulfill({json:{state:'NEEDS_CLARIFICATION',reply_text:original,retry_allowed:false}}),{times:1})
    await page.getByRole('button',{name:'Work and payment example'}).click()
    await expect(page.getByText(english,{exact:true})).toBeVisible()
  }
})

test('English is default and switching language remembers choice without creating a profile', async ({page}) => {
  const mutations:string[]=[]
  page.on('request',r=>{if(r.url().includes('/api/')&&r.method()!=='GET')mutations.push(r.url())})
  await page.goto('/app/')
  await expect(page.getByRole('button',{name:'Get started'})).toBeVisible()
  await expect(page.locator('html')).toHaveAttribute('lang','en')
  await page.getByLabel('Interface language').selectOption('hi')
  await page.reload()
  await expect(page.locator('html')).toHaveAttribute('lang','hi')
  expect(mutations).toEqual([])
  expect(await page.evaluate(()=>localStorage.getItem('hisaab-token'))).toBeNull()
})

test('English review preserves separate identity/final gates and exact void target',async ({page})=>{
  await page.goto('/app/')
  await page.getByRole('button',{name:'Get started'}).click()
  await page.getByRole('button',{name:'Work and payment example'}).click()
  await expect(page.getByText(/Add new employer:/)).toBeVisible()
  await expect(page.locator('.employer')).toHaveCount(0)
  await page.getByRole('button',{name:'Yes, confirm'}).click()
  await expect(page.getByText(/Check every detail before saving/)).toBeVisible()
  await expect(page.locator('.review-fields').first()).toContainText('₹500')
  await expect(page.locator('.review-fields').nth(1)).toContainText('₹200')
  await expect(page.locator('.english-review')).not.toContainText('NaN')
  await page.getByLabel('Interface language').selectOption('hi')
  await expect(page.locator('.employer')).toHaveCount(0)
  await page.getByLabel('Interface language').selectOption('en')
  await page.getByRole('button',{name:'Yes, confirm'}).click()
  await expect(page.locator('.employer')).toContainText('₹300')
  await page.locator('.employer').click()
  await expect(page.locator('.workspace-assistant')).toHaveCount(0)
  await expect(page.locator('.capture-dock')).toHaveCount(0)
  await expect(page.locator('.voice-example')).toHaveCount(0)
  await expect(page.locator('.reply')).toHaveCount(0)
  await page.getByRole('button',{name:'Remove entry',exact:false}).first().click()
  await expect(page.locator('.ledger-review .reply')).toBeVisible()
  await expect(page.locator('.workspace-assistant')).toHaveCount(0)
  await expect(page.getByText('Remove this entry?',{exact:false})).toBeVisible()
  await expect(page.locator('.review-fields')).toContainText('₹200')
  await expect(page.locator('.review-fields')).toContainText('Payment')
  await expect(page.locator('.ledger-summary')).toContainText('₹300')
  await page.getByRole('button',{name:'Yes, confirm'}).click()
  await expect(page.locator('.ledger-summary')).toContainText('₹500')
})

test('English keypad preserves typed digits across language changes',async ({page})=>{
  await page.goto('/app/')
  await page.getByRole('button',{name:'Get started'}).click()
  await page.getByRole('button',{name:'Numeric entry example'}).click()
  await expect(page.getByText('What was your daily rate?',{exact:true})).toBeVisible()
  await page.getByRole('button',{name:'Enter amount using digits'}).click()
  await page.locator('#keypad-value').fill('500')
  await page.getByLabel('Interface language').selectOption('hi')
  await expect(page.locator('#keypad-value')).toHaveValue('500')
  await page.getByLabel('Interface language').selectOption('en')
  await page.getByRole('button',{name:'Submit amount'}).click()
  await expect(page.locator('.employer')).toHaveCount(0)
  await expect(page.getByText(/Add new employer:/)).toBeVisible()
})

test('English unusual-value warnings expose each supplied reason',async ({page})=>{
  await page.goto('/app/')
  await page.getByRole('button',{name:'Get started'}).click()
  await page.route('**/api/utterance',r=>r.fulfill({json:{state:'AWAITING_CONFIRM',reply_text:'Synthetic Hindi warning',confirmation_stage:'PLAUSIBILITY',confirmation_context:{replaced:true,reasons:[{code:'rate_out_of_bounds',rate_inr:5},{code:'days_out_of_bounds',days:50},{code:'payment_exceeds_limit',amount_inr:90000},{code:'overpayment',receipts_inr:800}]},ops_preview:[],retry_allowed:false}}))
  await page.getByRole('button',{name:'Work and payment example'}).click()
  await expect(page.getByText(/Daily rate ₹5 is outside/)).toBeVisible()
  await expect(page.getByText(/50 days of work/)).toBeVisible()
  await expect(page.getByText(/Payment ₹90,000 exceeds/)).toBeVisible()
  await expect(page.getByText(/Receipts of ₹800 exceed/)).toBeVisible()
  await expect(page.getByText(/previous draft was not saved/)).toBeVisible()
})
