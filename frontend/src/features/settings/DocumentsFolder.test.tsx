import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it } from 'vitest'
import { mockControls } from '@/api/mock/devControls'
import { renderRoute } from '@/test/render'

const wait = { timeout: 5000 }

// The desktop app's folder can be changed in Settings, with the Mac's own picker (DEC-114).
describe('Settings: documents folder', () => {
  afterEach(() => mockControls.reset())

  it('shows the folder and changes it', async () => {
    mockControls.set({ desktopMode: true })
    renderRoute('/settings')
    const section = await screen.findByRole('region', { name: 'Documents folder' }, wait)
    expect(
      await within(section).findByText('/Users/you/LegalLens Documents', {}, wait),
    ).toBeInTheDocument()
    expect(within(section).getByRole('button', { name: 'Show folder in Finder' })).toBeEnabled()
    await userEvent.click(within(section).getByRole('button', { name: 'Choose another folder…' }))
    expect(await within(section).findByText('/Users/you/Case files', {}, wait)).toBeInTheDocument()
    expect(await screen.findByText('Documents folder changed')).toBeInTheDocument()
  })

  it('is not in the web app', async () => {
    renderRoute('/settings')
    await screen.findByRole('region', { name: 'Security' }, wait)
    expect(screen.queryByText('Documents folder')).not.toBeInTheDocument()
  })
})
