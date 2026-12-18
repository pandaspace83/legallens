import { useNavigate } from 'react-router'
import { useSendMessage } from '@/api/queries/chat'
import type { ID, Mode } from '@/api/types'
import {
  useMatterDraftType,
  useMatterMode,
  useMatterScope,
  useMatterSummaryPick,
} from '@/stores/composer'

// Sends a question with the matter's current scope and mode; a new chat opens its conversation page.
// `ask` never sends to Claude as a general question, even while General is selected: "Ask again" and the suggested
// questions use it, and those are about the documents. Only the prompt bar, which shows what will be sent, calls
// `askGeneral` (DEC-112).
export function useAsk(matterId: ID, conversationId?: ID) {
  const navigate = useNavigate()
  const scope = useMatterScope(matterId)
  const mode = useMatterMode(matterId)
  const summary = useMatterSummaryPick(matterId)
  const draftType = useMatterDraftType(matterId)
  const send = useSendMessage(matterId)

  const submit = (content: string, mode: Mode) => {
    const text = content.trim()
    if (!text || send.isPending) return
    send.mutate(
      {
        conversationId,
        content: text,
        scope,
        mode,
        summary,
        // Only a deliberate Draft mode fixes the type; in Auto the words ("a memo on …") decide it.
        draft: mode === 'draft' ? { type: draftType } : undefined,
      },
      { onSuccess: (r) => !conversationId && navigate(`/m/${matterId}/c/${r.conversationId}`) },
    )
  }

  const ask = (content: string) => submit(content, mode === 'general' ? 'auto' : mode)
  const askGeneral = (content: string) => submit(content, 'general')

  return { ask, askGeneral, sending: send.isPending, error: send.error }
}
