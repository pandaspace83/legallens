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

// General questions (DEC-112, DEC-115): agreed to once, announced in the prompt bar, and labeled in the chat.
test('ask Claude a general question, and see that it is not from the documents', async ({
  page,
}) => {
  await page.goto('/m/smith')
  const panel = await devPanel(page)
  await panel.getByRole('switch', { name: 'Desktop mode' }).click()
  await panel.getByRole('button', { name: 'Close dev panel' }).click()

  await page.getByRole('button', { name: 'Auto' }).click()
  await expect(page.getByRole('menuitem', { name: /General/ })).toBeVisible()
  await page.screenshot({ path: 'test-results/general-menu.png' })
  expect((await axe(page)).violations).toEqual([])
  await page.getByRole('menuitem', { name: /General/ }).click()
  const dialog = page.getByRole('dialog', { name: 'Ask Claude a general question' })
  await expect(dialog.getByText('Stays on this Mac')).toBeVisible()
  expect((await axe(page)).violations).toEqual([])
  await page.screenshot({ path: 'test-results/general-agree.png' })
  await dialog.getByRole('button', { name: 'Agree and use General' }).click()

  const notice = page.getByText('This question is sent to Anthropic exactly as you typed it.')
  await expect(notice).toBeVisible()
  await expect(page.getByRole('button', { name: 'Attach documents' })).toHaveCount(0)
  expect((await axe(page)).violations).toEqual([])
  await page.screenshot({ path: 'test-results/general-composer.png' })

  await page.getByRole('textbox', { name: 'Ask Claude a general question' }).fill('Iowa limit?')
  await page.keyboard.press('Enter')
  const answer = page.getByRole('article', { name: 'Answer' })
  await expect(
    answer.getByText('General answer from Claude, not from your documents'),
  ).toBeVisible()
  await expect(answer.getByText('Look these up before you rely on them:')).toBeVisible({
    timeout: 20_000,
  })
  await expect(page.getByText('General question for Claude')).toBeVisible()
  expect((await axe(page)).violations).toEqual([])
  await page.screenshot({ path: 'test-results/general-answer.png' })
  await page.setViewportSize({ width: 390, height: 844 })
  await page.screenshot({ path: 'test-results/general-answer-narrow.png' })
  expect((await axe(page)).violations).toEqual([])
  await page.setViewportSize({ width: 1440, height: 900 })

  await page.getByRole('button', { name: 'Documents stay local' }).click()
  await expect(page.getByText('Your documents stay on this Mac')).toBeVisible()
  await page.screenshot({ path: 'test-results/general-badge.png' })
  await page.getByRole('link', { name: /Where your data goes/ }).click()
  await expect(
    page.getByRole('heading', { name: 'Sent to Anthropic when you use General mode' }),
  ).toBeVisible()
  expect((await axe(page)).violations).toEqual([])
  await page.screenshot({ path: 'test-results/general-data.png', fullPage: true })
})

// The folder can be changed in Settings (DEC-114). The Mac's own picker opens on the server's side; the demo fakes it.
test('see and change the documents folder in Settings', async ({ page }) => {
  await page.goto('/settings')
  await expect(page.getByRole('region', { name: 'Security' })).toBeVisible()
  await expect(page.getByRole('region', { name: 'Documents folder' })).toHaveCount(0)
  const panel = await devPanel(page)
  await panel.getByRole('switch', { name: 'Desktop mode' }).click()
  await panel.getByRole('button', { name: 'Close dev panel' }).click()

  const section = page.getByRole('region', { name: 'Documents folder' })
  await expect(section.getByText('/Users/you/LegalLens Documents')).toBeVisible()
  await section.scrollIntoViewIfNeeded()
  await page.screenshot({ path: 'test-results/desktop-folder.png' })
  expect((await axe(page)).violations).toEqual([])
  await section.getByRole('button', { name: 'Choose another folder…' }).click()
  await expect(section.getByText('/Users/you/Case files')).toBeVisible()
  await page.setViewportSize({ width: 390, height: 844 })
  await section.scrollIntoViewIfNeeded()
  await page.screenshot({ path: 'test-results/desktop-folder-narrow.png' })
  expect((await axe(page)).violations).toEqual([])
})

// DT-5.1: what the Mac app says about where data goes has to be true there.
test('the words on screen fit the Mac app', async ({ page }) => {
  await page.goto('/m/smith')
  const panel = await devPanel(page)
  await panel.getByRole('switch', { name: 'Desktop mode' }).click()
  await panel.getByRole('button', { name: 'Close dev panel' }).click()

  await page.getByRole('button', { name: 'Documents stay local' }).click()
  await expect(page.getByText('Database and files on this Mac, not encrypted yet')).toBeVisible()
  await page.getByRole('link', { name: /Where your data goes/ }).click()
  await expect(page.getByRole('heading', { name: 'Stays on this Mac' })).toBeVisible()
  await expect(page.getByText(/Backups can be made only once encryption/)).toBeVisible()
  await expect(page.getByText(/nightly backup/)).toHaveCount(0)
  expect((await axe(page)).violations).toEqual([])
  await page.screenshot({ path: 'test-results/desktop-data.png', fullPage: true })

  // Signing out keeps the page loaded; reloading would switch the demo back to the web app.
  await page.getByRole('button', { name: 'Account menu' }).click()
  await page.getByRole('menuitem', { name: 'Sign out' }).click()
  await expect(page.getByText('Your documents stay on this Mac').first()).toBeVisible()
  await expect(page.getByText(/nothing leaves/i)).toHaveCount(0)
  await expect(page.getByLabel('Email')).toHaveValue('')
  await page.screenshot({ path: 'test-results/desktop-signin.png' })
})
