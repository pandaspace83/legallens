import { expect, test } from '@playwright/test'
import { axe, devPanel } from './helpers.js'

// The desktop app (DEC-108, DEC-110): documents come from one folder, and deleting keeps the lawyer's original.
test('add a document from the folder, then delete it and keep the original', async ({ page }) => {
  await page.goto('/m/smith/documents')
  const panel = await devPanel(page)
  await panel.getByRole('switch', { name: 'Desktop mode' }).click()
  await panel.getByRole('button', { name: 'Close dev panel' }).click()

  await expect(page.getByRole('button', { name: 'Upload documents' })).toHaveCount(0)
  await page.getByRole('button', { name: 'Add from folder' }).first().click()
  const dialog = page.getByRole('dialog', { name: 'Add from your folder' })
  await expect(dialog.getByText('Smith/Exhibit D.pdf')).toBeVisible()
  expect((await axe(page)).violations).toEqual([])
  await dialog.getByRole('checkbox', { name: 'Add Smith/Exhibit D.pdf' }).click()
  await dialog.getByRole('radio', { name: 'Our client' }).click()
  expect((await axe(page)).violations).toEqual([])
  await page.screenshot({ path: 'test-results/desktop-add.png' })
  await dialog.getByRole('button', { name: 'Add 1 file' }).click()

  await expect(page.getByText(/Ready to search · \d+ pages? read/)).toBeVisible({ timeout: 20_000 })
  await page.getByRole('button', { name: 'Done' }).click()

  await page.getByRole('button', { name: 'Options for Exhibit D.pdf' }).click()
  await page.getByRole('menuitem', { name: /Delete/ }).click()
  const confirm = page.getByRole('dialog', { name: 'Delete this document?' })
  await expect(confirm.getByText('Your original stays in your LegalLens folder.')).toBeVisible()
  await expect(confirm.getByText(/LegalLens’s copy of the file/)).toBeVisible()
  await expect(confirm.getByRole('button', { name: 'Show folder in Finder' })).toBeVisible()
  expect((await axe(page)).violations).toEqual([])
  await page.screenshot({ path: 'test-results/desktop-delete.png' })

  await page.setViewportSize({ width: 390, height: 844 })
  await page.screenshot({ path: 'test-results/desktop-delete-narrow.png' })
  await confirm.getByRole('button', { name: 'Cancel' }).click()
  await page.getByRole('button', { name: 'Add from folder' }).first().click()
  await expect(dialog.getByText('Smith/Exhibit D.pdf')).toBeVisible()
  await page.screenshot({ path: 'test-results/desktop-add-narrow.png' })
  expect((await axe(page)).violations).toEqual([])
})
