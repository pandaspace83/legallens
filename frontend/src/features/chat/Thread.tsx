import type { Message } from '@/api/types'
import { AssistantMessage, type AnswerView } from '@/features/chat/AssistantMessage'
import { UserMessage } from '@/features/chat/UserMessage'
import type { LiveAnswer } from '@/stores/runs'

// The messages of one chat, plus the answer being streamed (FE-4.9). Virtualisation arrives in FE-9.2.
function fromMessage(m: Message, question?: string): AnswerView {
  return {
    messageId: m.id,
    question,
    text: m.content,
    citations: m.citations ?? [],
    state: m.answerState,
    outsideLaw: m.outsideLaw,
    searched: m.searched,
    stopped: m.stopped,
    general: m.general,
    uncheckedLaw: m.uncheckedLaw,
    error: m.general && m.failed ? 'Claude didn’t answer this question.' : undefined,
    job: m.job,
    streaming: false,
  }
}

function fromLive(a: LiveAnswer, question?: string): AnswerView {
  return {
    // No messageId until the saved message arrives: the live id can't take feedback.
    question,
    text: a.text,
    citations: a.citations,
    state: a.state,
    outsideLaw: a.outsideLaw,
    searched: a.searched,
    general: a.general,
    error: a.error,
    job: a.job,
    streaming: !a.finished,
    step: a.step,
    stepsDone: a.stepsDone,
    scopeLabel: a.scopeLabel,
  }
}

// The last user message before position i: what an answer there was a reply to.
function questionBefore(messages: Message[], i: number): string | undefined {
  for (let k = i - 1; k >= 0; k--) {
    const m = messages[k]
    if (m?.role === 'user') return m.content
  }
  return undefined
}

export function Thread({ messages, live }: { messages: Message[]; live?: LiveAnswer }) {
  // The server lists an answer from the start, empty until it is finished, so the live one takes its place.
  const stored = live ? messages.filter((m) => m.id !== live.messageId) : messages
  const rows = stored.map((m, i) =>
    m.role === 'user' ? (
      <UserMessage key={m.id} content={m.content} general={m.general} />
    ) : (
      <AssistantMessage key={m.id} answer={fromMessage(m, questionBefore(stored, i))} />
    ),
  )
  // Same list and key as the saved answer that replaces it, so the page keeps the element, and with it the focus of
  // someone who has already tabbed to a citation.
  if (live)
    rows.push(
      <AssistantMessage
        key={live.messageId ?? live.runId}
        answer={fromLive(live, questionBefore(stored, stored.length))}
      />,
    )
  return (
    <div role="log" aria-label="Conversation" className="space-y-9">
      {rows}
    </div>
  )
}
