import { AlertCircle } from 'lucide-react'
import { useAcceptAiConsent, useMe } from '@/api/queries/auth'
import { Button } from '@/components/ui/Button'
import { Dialog, DialogBody, DialogContent, DialogFooter } from '@/components/ui/Dialog'
import { ANTHROPIC_RETENTION } from '@/lib/copy'
import { errorText } from '@/lib/errors'

// Asked once, before the first general question (DEC-105, DEC-112). The server refuses general questions until this is
// agreed. A change to this wording needs a new DESKTOP_VERSION in services/ai_consent.py.
const SENT = [
  'Your question, exactly as you typed it, with a fixed instruction from LegalLens.',
  'As with any online service, your internet address and the type of computer you use.',
  ANTHROPIC_RETENTION,
]

const KEPT = [
  'Your documents, their names and their text.',
  'The matter’s name, parties and details, and everything else in your chats.',
  'Questions in every other mode. Auto never chooses General.',
]

export function GeneralAgreementDialog({
  open,
  onOpenChange,
  onAgreed,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
  onAgreed: () => void
}) {
  const { data: me } = useMe()
  const accept = useAcceptAiConsent()

  const agree = () => {
    if (!me?.aiConsentVersion) return
    accept.mutate(me.aiConsentVersion, {
      onSuccess: () => {
        onAgreed()
        onOpenChange(false)
      },
    })
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent
        title="Ask Claude a general question"
        description="General mode is the one part of LegalLens that sends something off this Mac. It asks Claude, an AI service from Anthropic."
      >
        <DialogBody className="space-y-5">
          <List heading="Sent to Anthropic" lines={SENT} />
          <List heading="Stays on this Mac" lines={KEPT} />
          <p className="text-[14px] leading-relaxed text-fg">
            Leave out client names and any detail that could identify a client. Each question is
            charged to your Anthropic account, and LegalLens stops at its spending limit.
          </p>
          {accept.error ? (
            <div
              role="alert"
              className="flex items-start gap-2.5 rounded-control border border-danger/20 bg-danger-tint px-3.5 py-3 text-[13.5px] text-danger"
            >
              <AlertCircle className="mt-0.5 size-4 shrink-0" aria-hidden />
              {errorText(accept.error)}
            </div>
          ) : null}
        </DialogBody>
        <DialogFooter>
          <Button variant="secondary" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button
            variant="primary"
            disabled={!me?.aiConsentVersion}
            loading={accept.isPending}
            onClick={agree}
          >
            Agree and use General
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

function List({ heading, lines }: { heading: string; lines: string[] }) {
  return (
    <section>
      <h3 className="text-[11px] font-semibold tracking-[0.06em] text-fg-subtle uppercase">
        {heading}
      </h3>
      <ul className="mt-2 list-disc space-y-1.5 pl-5 text-[14px] leading-relaxed text-fg">
        {lines.map((line) => (
          <li key={line}>{line}</li>
        ))}
      </ul>
    </section>
  )
}
