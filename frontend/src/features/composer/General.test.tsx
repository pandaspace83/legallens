import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { ApiClient } from '@/api/client'
import { mockControls } from '@/api/mock/devControls'
import { createMockApiClient } from '@/api/mock/MockApiClient'
import { COPY } from '@/lib/copy'
import { useComposer } from '@/stores/composer'
import { renderRoute } from '@/test/render'

const wait = { timeout: 5000 }
const QUESTION = 'What is the limit for a claim on a written contract in Iowa?'

// General questions to Claude (DEC-112, DEC-115): off in the web app, agreed to once, sent only from the prompt bar.
describe('General mode', () => {
  afterEach(() => {
    mockControls.reset()
    useComposer.setState({ mode: {}, scope: {} })
  })

  function open(
    path = '/m/smith',
    { desktop = true, ...overrides }: Partial<ApiClient> & { desktop?: boolean } = {},
  ) {
    mockControls.set({ desktopMode: desktop, latencyScale: 0 })
    const client = { ...createMockApiClient(), ...overrides }
    const send = vi.spyOn(client, 'sendMessage')
    const accept = vi.spyOn(client, 'acceptAiConsent')
    renderRoute(path, client)
    const modes = () => send.mock.calls.map(([input]) => input.mode)
    return { user: userEvent.setup(), send, accept, modes }
  }

  async function chooseGeneral(user: ReturnType<typeof userEvent.setup>) {
    await user.click(await screen.findByRole('button', { name: 'Auto' }, wait))
    await user.click(await screen.findByRole('menuitem', { name: /General/ }))
  }

  async function useGeneral(user: ReturnType<typeof userEvent.setup>) {
    await chooseGeneral(user)
    await user.click(await screen.findByRole('button', { name: 'Agree and use General' }))
    await screen.findByText(COPY.generalNotice, {}, wait)
  }

  it('is not offered in the web app', async () => {
    const { user } = open('/m/smith', { desktop: false })
    await user.click(await screen.findByRole('button', { name: 'Auto' }, wait))
    expect(await screen.findByRole('menuitem', { name: /Draft/ })).toBeInTheDocument()
    expect(screen.queryByRole('menuitem', { name: /General/ })).not.toBeInTheDocument()
  })

  it('cannot be chosen without an API key', async () => {
    const base = createMockApiClient()
    const { user } = open('/m/smith', {
      getMe: async () => ({
        ...(await base.getMe()),
        generalQuestions: { available: false, agreed: false },
      }),
    })
    await user.click(await screen.findByRole('button', { name: 'Auto' }, wait))
    const item = await screen.findByRole('menuitem', { name: /General/ })
    expect(item).toHaveAttribute('aria-disabled', 'true')
    expect(item).toHaveTextContent('Needs an Anthropic API key')
  })

  it('asks for agreement first, and Cancel changes nothing', async () => {
    const { user, accept } = open()
    await chooseGeneral(user)
    const dialog = await screen.findByRole('dialog', { name: 'Ask Claude a general question' })
    expect(within(dialog).getByText(/exactly as you typed it/)).toBeInTheDocument()
    await user.click(within(dialog).getByRole('button', { name: 'Cancel' }))
    expect(screen.queryByText(COPY.generalNotice)).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Auto' })).toBeInTheDocument()
    expect(accept).not.toHaveBeenCalled()
  })

  it('says what is sent, drops the document controls, and labels the answer', async () => {
    const { user, accept, send } = open()
    await useGeneral(user)
    expect(accept).toHaveBeenCalledWith('desktop-1')
    expect(screen.queryByRole('button', { name: 'Attach documents' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /All documents/ })).not.toBeInTheDocument()
    const box = screen.getByRole('textbox', { name: 'Ask Claude a general question' })
    expect(box).toHaveAccessibleDescription(COPY.generalNotice)
    await user.type(box, QUESTION)
    await user.click(screen.getByRole('button', { name: 'Send to Claude' }))

    const answer = await screen.findByRole('article', { name: 'Answer' }, wait)
    expect(await within(answer).findByText(COPY.generalAnswer, {}, wait)).toBeInTheDocument()
    expect(
      await within(answer).findByText('The law in this answer has not been checked', {}, wait),
    ).toBeInTheDocument()
    expect(await within(answer).findByRole('listitem', {}, wait)).toHaveTextContent('§ 614.1')
    expect(within(answer).queryByText(/cited passages/)).not.toBeInTheDocument()
    expect(within(answer).queryByRole('button', { name: /Source/ })).not.toBeInTheDocument()
    expect(within(answer).queryByRole('button', { name: 'Ask again' })).not.toBeInTheDocument()
    expect(screen.getByText('General question for Claude')).toBeInTheDocument()
    expect(send).toHaveBeenCalledTimes(1)
    expect(send.mock.calls[0]![0]).toMatchObject({ content: QUESTION, mode: 'general' })

    const write = vi.spyOn(navigator.clipboard, 'writeText')
    await user.click(within(answer).getByRole('button', { name: 'Copy' }))
    expect(write.mock.calls[0]![0]).toMatch(
      /^General answer from Claude, not from your documents\./,
    )
  })

  it('never sends a suggested question to Claude', async () => {
    const { user, modes } = open()
    await useGeneral(user)
    await user.click(screen.getByRole('button', { name: /What notice do we need/ }))
    await waitFor(() => expect(modes()).toEqual(['auto']), wait)
  })

  it('never sends "Ask again" to Claude', async () => {
    const { user, modes } = open('/m/smith/c/c-termination')
    await useGeneral(user)
    const [again] = await screen.findAllByRole('button', { name: 'Ask again' }, wait)
    await user.click(again!)
    await waitFor(() => expect(modes()).toEqual(['auto']), wait)
  })

  it('stays local if General was chosen but can no longer be used', async () => {
    useComposer.getState().setMode('smith', 'general')
    const { user, modes } = open('/m/smith', { desktop: false })
    await user.type(await screen.findByRole('textbox', { name: /Ask about/ }, wait), 'Notice?')
    await user.click(screen.getByRole('button', { name: 'Send' }))
    await waitFor(() => expect(modes()).toEqual(['auto']), wait)
  })

  it('works while the local engine is down', async () => {
    mockControls.set({ engineOffline: true })
    const { user, modes } = open()
    await useGeneral(user)
    await user.type(screen.getByRole('textbox', { name: /Ask Claude/ }), QUESTION)
    await user.click(screen.getByRole('button', { name: 'Send to Claude' }))
    await waitFor(() => expect(modes()).toEqual(['general']), wait)
  })

  it('shows why Claude did not answer', async () => {
    const message =
      'LegalLens couldn’t reach Claude. Check the internet connection, then try again.'
    const { user } = open('/m/smith', {
      streamRun: async (runId, onEvent) => {
        onEvent({ type: 'run.started', runId, messageId: 'm-x' })
        onEvent({ type: 'intent', intent: 'general', confidence: 1 })
        onEvent({ type: 'error', code: 'claude_unreachable', message })
      },
    })
    await useGeneral(user)
    await user.type(screen.getByRole('textbox', { name: /Ask Claude/ }), QUESTION)
    await user.click(screen.getByRole('button', { name: 'Send to Claude' }))
    expect(await screen.findByRole('alert', {}, wait)).toHaveTextContent(message)
  })
})
