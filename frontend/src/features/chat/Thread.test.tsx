import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { describe, expect, it } from 'vitest'
import { createMockApiClient } from '@/api/mock/MockApiClient'
import type { Message } from '@/api/types'
import { AppProviders } from '@/app/providers'
import { createQueryClient } from '@/app/queryClient'
import { Thread } from '@/features/chat/Thread'
import { COPY } from '@/lib/copy'
import type { LiveAnswer } from '@/stores/runs'

// The server lists an answer from the moment its question is sent, with no text until it is finished.
const at = '2026-12-18T12:00:00Z'
const asked: Message = {
  id: 'q',
  conversationId: 'c',
  role: 'user',
  content: 'Why?',
  createdAt: at,
}
const unfinished: Message = {
  id: 'a',
  conversationId: 'c',
  role: 'assistant',
  content: '',
  createdAt: at,
}
const live: LiveAnswer = {
  runId: 'r',
  messageId: 'a',
  conversationId: 'c',
  stepsDone: [],
  step: 'generating',
  text: 'Because the notice',
  citations: [],
  finished: false,
}

const client = createMockApiClient()
const queries = createQueryClient()
const page = (messages: Message[], answer?: LiveAnswer) => (
  <MemoryRouter>
    <AppProviders client={client} queryClient={queries}>
      <Thread messages={messages} live={answer} />
    </AppProviders>
  </MemoryRouter>
)
const show = (messages: Message[], answer?: LiveAnswer) => render(page(messages, answer))

describe('an answer that is still being written', () => {
  it('shows its steps and text, once, though the server already lists it', () => {
    show([asked, unfinished], live)
    expect(screen.getAllByRole('article', { name: 'Answer' })).toHaveLength(1)
    expect(screen.getByText(/Because the notice/)).toBeInTheDocument()
    expect(screen.getByText('Writing the answer')).toBeInTheDocument()
  })

  it('says why a general question failed, not only that it did', () => {
    const error = 'Anthropic refused the API key. Check the key, then try again.'
    const row = { ...unfinished, general: true, failed: true }
    show([asked, row], { ...live, general: true, finished: true, text: '', error })
    expect(screen.getByRole('alert')).toHaveTextContent(error)
    expect(screen.queryByText(COPY.generalAnswer)).not.toBeInTheDocument() // there is no answer to label
  })

  it('keeps its place, and the keyboard focus in it, when the saved answer replaces it', () => {
    const done = { ...live, finished: true, step: undefined, text: 'Because the notice was late.' }
    const { rerender } = render(page([asked, unfinished], done))
    const answer = screen.getByRole('article', { name: 'Answer' })
    const copy = screen.getByRole('button', { name: 'Copy with sources' })
    copy.focus()
    rerender(page([asked, { ...unfinished, content: 'Because the notice was late.' }]))
    expect(screen.getByRole('article', { name: 'Answer' })).toBe(answer)
    expect(copy).toHaveFocus()
  })
})
