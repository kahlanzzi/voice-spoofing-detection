// D67 sign-in layout on the real browser stack. No credentials or POST are used.
import { expectNoAxeViolations } from './support/axe.ts'
import { expect, test } from './support/fixtures.ts'

for (const width of [1440, 390]) {
  test(`sign-in at ${width} px: layout, no side scroll, and axe`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 })
    await page.goto('/signin')
    await expect(page.getByRole('heading', { name: 'Welcome back' })).toBeVisible()
    await expect(page.getByRole('textbox', { name: 'Username' })).toBeVisible()
    await expect(page.getByLabel('Password', { exact: true })).toBeVisible()
    const intro = page.getByRole('complementary', { name: 'About VoiceCheck' })
    if (width === 390) await expect(intro).toBeHidden()
    else await expect(intro).toBeVisible()
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
    await expectNoAxeViolations(page, `D67 sign-in ${width} px`)
  })
}
