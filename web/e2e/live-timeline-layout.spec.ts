import { readFileSync } from 'node:fs'
import { test, expect } from '@playwright/test'

// Real component styles with deterministic synthetic rows. No API, audio or model.
const styles = readFileSync(new URL('../src/styles/tokens.css', import.meta.url), 'utf8') +
  readFileSync(new URL('../src/pages/LiveCheck.css', import.meta.url), 'utf8')

for (const theme of ['light', 'dark']) {
  for (const width of [220, 260, 300, 340, 400, 600]) {
    test(`Live timeline keeps every cell visible: ${theme}, ${width}px panel`, async ({ page }) => {
      await page.setContent(`<html data-theme="${theme}"><head><style>${styles}</style></head><body>
        <section class="live-timeline" style="width:${width}px;box-sizing:content-box">
          <h2>Audio windows</h2><ol class="live-window-list">
          ${['Likely authentic', 'Likely synthetic', 'Cannot decide', 'No speech'].map((label, index) => `
            <li><span class="live-window-index">${index + 1}</span>
            <span class="live-window-time">598–600s</span>
            <span class="live-window-label">${label}</span>
            <span class="live-window-score mono">${index === 3 ? '—' : '0.500'}</span></li>`).join('')}
          </ol>
        </section></body></html>`)
      const geometry = await page.locator('.live-window-list').evaluate((list) => {
        const left = list.getBoundingClientRect().left + list.clientLeft
        const right = left + list.clientWidth
        return {
          overflow: list.scrollWidth > list.clientWidth + 1,
          clipped: [...list.querySelectorAll('li > span')].some((cell) => {
            const box = cell.getBoundingClientRect()
            return box.left < left - 1 || box.right > right + 1
          }),
        }
      })
      expect(geometry).toEqual({ overflow: false, clipped: false })
      await expect(page.getByText('0.500', { exact: true })).toHaveCount(3)
      await expect(page.getByText('No speech', { exact: true })).toBeVisible()
    })
  }
}
