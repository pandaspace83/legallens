import {
  Check,
  ChevronDown,
  FileText,
  Globe,
  MessageSquareText,
  PenLine,
  Sparkles,
} from 'lucide-react'
import { useState } from 'react'
import type { ID, Mode } from '@/api/types'
import { Menu, MenuContent, MenuItem, MenuTrigger } from '@/components/ui/DropdownMenu'
import { GeneralAgreementDialog } from '@/features/composer/GeneralAgreementDialog'
import { useComposerMode, useGeneralQuestions } from '@/features/composer/useGeneralQuestions'
import { useComposer } from '@/stores/composer'

// Auto, Ask, Summarize or Draft. Auto lets the intent router decide (FE-4.4).
const MODES: { id: Mode; label: string; hint: string; Icon: typeof Sparkles }[] = [
  { id: 'auto', label: 'Auto', hint: 'LegalLens picks the right task', Icon: Sparkles },
  {
    id: 'ask',
    label: 'Ask',
    hint: 'Answer from your documents, with citations',
    Icon: MessageSquareText,
  },
  {
    id: 'summarize',
    label: 'Summarize',
    hint: 'A structured summary of one document',
    Icon: FileText,
  },
  { id: 'draft', label: 'Draft', hint: 'A response letter or memo for your review', Icon: PenLine },
]

// The desktop app only (DEC-115). Choosing it the first time asks for the lawyer's agreement.
const GENERAL: (typeof MODES)[number] = {
  id: 'general',
  label: 'General',
  hint: 'Ask Claude, without your documents',
  Icon: Globe,
}

export function ModeSelector({ matterId }: { matterId: ID }) {
  const mode = useComposerMode(matterId)
  const setMode = useComposer((s) => s.setMode)
  const { offered, available, agreed } = useGeneralQuestions()
  const [agreeing, setAgreeing] = useState(false)
  const modes = offered ? [...MODES, GENERAL] : MODES
  const current = modes.find((m) => m.id === mode) ?? MODES[0]!

  const choose = (id: Mode) => {
    if (id === 'general' && !agreed) setAgreeing(true)
    else setMode(matterId, id)
  }

  return (
    <>
      <Menu>
        <MenuTrigger asChild>
          <button
            type="button"
            className="inline-flex h-8 items-center gap-1.5 rounded-full border border-line px-3 text-[12.5px] font-medium text-fg-muted transition-colors hover:border-line-strong hover:bg-hover hover:text-fg data-[state=open]:bg-hover"
          >
            <current.Icon className="size-3.5" aria-hidden />
            {current.label}
            <ChevronDown className="size-3.5 text-fg-subtle" aria-hidden />
          </button>
        </MenuTrigger>
        <MenuContent side="top" className="w-[300px]">
          {modes.map(({ id, label, hint, Icon }) => (
            <MenuItem
              key={id}
              disabled={id === 'general' && !available}
              onSelect={() => choose(id)}
              icon={<Icon />}
              hint={
                id === mode ? <Check className="size-4 text-primary" aria-label="Selected" /> : null
              }
              className="py-2"
            >
              <span className="block font-medium">{label}</span>
              <span className="block text-xs text-fg-subtle">
                {id === 'general' && !available ? 'Needs an Anthropic API key' : hint}
              </span>
            </MenuItem>
          ))}
        </MenuContent>
      </Menu>
      <GeneralAgreementDialog
        open={agreeing}
        onOpenChange={setAgreeing}
        onAgreed={() => setMode(matterId, 'general')}
      />
    </>
  )
}
