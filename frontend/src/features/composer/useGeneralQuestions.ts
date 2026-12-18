import { useMe } from '@/api/queries/auth'
import type { ID, Mode } from '@/api/types'
import { useMatterMode } from '@/stores/composer'

/** General questions to Claude (DEC-115): offered in the desktop app, available with an API key, used once agreed. */
export function useGeneralQuestions() {
  const { data: me } = useMe()
  return {
    offered: me?.appMode === 'desktop',
    available: me?.appMode === 'desktop' && me.generalQuestions?.available === true,
    agreed: me?.generalQuestions?.agreed === true,
  }
}

/** The mode the prompt bar is in. General counts only while it can be used; otherwise the question stays local. */
export function useComposerMode(matterId: ID): Mode {
  const mode = useMatterMode(matterId)
  const { available, agreed } = useGeneralQuestions()
  return mode === 'general' && !(available && agreed) ? 'auto' : mode
}
