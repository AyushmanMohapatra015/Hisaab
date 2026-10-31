import {expect, test} from '@playwright/test'
import {en} from '../src/strings.en'
import {hi} from '../src/strings.hi'

for (const [language, strings] of [['en', en], ['hi', hi]] as const) {
  test(`${language}: rejected access code is explained and retry can start a profile`, async ({page}) => {
    await page.addInitScript(value => localStorage.setItem('hisaab-ui-language', value), language)
    let first = true
    await page.route('**/api/profile', async route => {
      if (first) {
        first = false
        expect(route.request().postDataJSON().access_code).toBe('synthetic-code')
        await route.fulfill({status:403, contentType:'application/json', body:JSON.stringify({detail:'access_code_required'})})
      } else await route.continue()
    })
    await page.goto('/app/')
    await page.getByLabel(strings.access, {exact:true}).fill('  synthetic-code  ')
    await page.getByRole('button', {name:strings.start, exact:true}).click()
    await expect(page.getByText(strings.accessRejected, {exact:true})).toBeVisible()
    expect(await page.evaluate(() => localStorage.getItem('hisaab-token'))).toBeNull()
    await page.getByRole('button', {name:strings.start, exact:true}).click()
    await expect(page.getByRole('heading', {name:strings.home, exact:true})).toBeVisible()
    await expect(page.getByText(strings.accessRejected, {exact:true})).toHaveCount(0)
  })

  test(`${language}: server failure is not labelled an incorrect code`, async ({page}) => {
    await page.addInitScript(value => localStorage.setItem('hisaab-ui-language', value), language)
    await page.route('**/api/profile', route => route.fulfill({status:503, body:'Unavailable'}))
    await page.goto('/app/')
    await page.getByLabel(strings.access, {exact:true}).fill('synthetic-code')
    await page.getByRole('button', {name:strings.start, exact:true}).click()
    await expect(page.getByText(strings.error, {exact:true})).toBeVisible()
    await expect(page.getByText(strings.accessRejected, {exact:true})).toHaveCount(0)
  })
}
