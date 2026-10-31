import {expect, test} from '@playwright/test'
import {en} from '../src/strings.en'
import {hi} from '../src/strings.hi'

for (const [language, strings] of [['en',en], ['hi',hi]] as const) {
  test(`${language}: deletion review focuses Cancel and Escape restores the opener without deleting`, async ({page}) => {
    await page.addInitScript(value => localStorage.setItem('hisaab-ui-language',value),language)
    let deletes=0
    page.on('request',request=>{if(request.method()==='DELETE' && request.url().endsWith('/api/me')) deletes++})
    await page.goto('/app/')
    await page.getByRole('button',{name:strings.start,exact:true}).click()
    await page.getByRole('button',{name:strings.settings,exact:true}).click()
    const opener=page.getByRole('button',{name:strings.delete,exact:true})
    await opener.focus()
    await page.keyboard.press('Enter')
    const review=page.getByRole('alertdialog',{name:strings.delete,exact:true})
    await expect(review).toBeVisible()
    await expect(review.getByRole('button',{name:strings.cancel,exact:true})).toBeFocused()
    await expect(review).toHaveAccessibleDescription(strings.deleteConfirm)
    await page.keyboard.press('Escape')
    await expect(review).toHaveCount(0)
    await expect(opener).toBeFocused()
    await page.keyboard.press('Enter')
    await expect(review.getByRole('button',{name:strings.cancel,exact:true})).toBeFocused()
    await page.keyboard.press('Enter')
    await expect(review).toHaveCount(0)
    await expect(opener).toBeFocused()
    expect(deletes).toBe(0)
    const response=await page.request.get('/api/ledger',{headers:{Authorization:`Bearer ${await page.evaluate(()=>localStorage.getItem('hisaab-token'))}`}})
    expect(response.status()).toBe(200)
  })
}
