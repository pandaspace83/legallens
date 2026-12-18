import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it } from 'vitest'
import { mockControls } from '@/api/mock/devControls'
import { renderRoute } from '@/test/render'
import { useUploadDialog } from '@/stores/ui'

const wait = { timeout: 5000 }

// The desktop app adds documents from one folder instead of uploading them (DEC-110).
describe('desktop mode: documents', () => {
  afterEach(() => {
    mockControls.reset()
    useUploadDialog.getState().close()
  })

  async function open() {
    mockControls.set({ desktopMode: true })
    renderRoute('/m/smith/documents')
    const user = userEvent.setup()
    const [button] = await screen.findAllByRole('button', { name: 'Add from folder' }, wait)
    await user.click(button!)
    const dialog = await screen.findByRole('dialog', { name: 'Add from your folder' })
    await within(dialog).findByText('Smith/Exhibit D.pdf', {}, wait)
    return { user, dialog }
  }

  it('offers the folder, not an upload', async () => {
    const { dialog } = await open()
    expect(screen.queryByRole('button', { name: 'Upload documents' })).not.toBeInTheDocument()
    expect(within(dialog).queryByLabelText('Choose files to upload')).not.toBeInTheDocument()
    expect(within(dialog).getByText('/Users/you/LegalLens Documents')).toBeInTheDocument()
    expect(within(dialog).getByText(/1 item not shown/)).toBeInTheDocument()
    expect(within(dialog).getByRole('button', { name: 'Add' })).toBeDisabled()
  })

  it('adds only the ticked file, once it is said who it came from', async () => {
    const { user, dialog } = await open()
    await user.click(within(dialog).getByRole('checkbox', { name: 'Add Smith/Exhibit D.pdf' }))
    expect(within(dialog).getByRole('button', { name: 'Tag 1 file to continue' })).toBeDisabled()
    await user.click(within(dialog).getByRole('radio', { name: 'Our client' }))
    await user.click(within(dialog).getByRole('button', { name: 'Add 1 file' }))
    const progress = await screen.findByRole(
      'dialog',
      { name: /Processing documents|Documents processed/ },
      wait,
    )
    expect(await within(progress).findByText('Exhibit D.pdf', {}, wait)).toBeInTheDocument()
    expect(within(progress).queryByText('Notice letter.docx')).not.toBeInTheDocument()
  })

  it('says dropped files are not added', async () => {
    const { dialog } = await open()
    expect(within(dialog).queryByText(/Dropped files aren’t added/)).not.toBeInTheDocument()
    useUploadDialog.getState().show([new File(['x'], 'dropped.txt')])
    expect(await screen.findByText(/Dropped files aren’t added/)).toBeInTheDocument()
  })

  it('pauses adding while the malware scanner is down', async () => {
    mockControls.set({ scannerOffline: true })
    const { user, dialog } = await open()
    await user.click(within(dialog).getByRole('checkbox', { name: 'Add Smith/Exhibit D.pdf' }))
    await user.click(within(dialog).getByRole('radio', { name: 'Our client' }))
    expect(
      await within(dialog).findByText(/Adding files is\s+paused/, {}, wait),
    ).toBeInTheDocument()
    expect(within(dialog).getByRole('button', { name: 'Add 1 file' })).toBeDisabled()
  })
})
