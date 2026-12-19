import {
  Ban,
  Cpu,
  Database,
  FileLock2,
  HardDriveUpload,
  KeyRound,
  Search,
  ShieldCheck,
  type LucideIcon,
} from 'lucide-react'
import { useMe } from '@/api/queries/auth'
import { useGeneralQuestions } from '@/features/composer/useGeneralQuestions'
import { SystemBanner } from '@/features/shell/SystemBanner'
import { TopBar } from '@/features/shell/TopBar'
import { ANTHROPIC_RETENTION } from '@/lib/copy'

// Where your data goes: a plain-language account of what stays on this computer (FE-8.2, DEC-55).
const LOCAL: { Icon: LucideIcon; title: string; body: string }[] = [
  {
    Icon: FileLock2,
    title: 'Your documents',
    body: 'Stored encrypted (AES-256), one folder per matter.',
  },
  {
    Icon: Database,
    title: 'Chats, drafts and the audit log',
    body: 'Kept in one encrypted database file on this computer.',
  },
  {
    Icon: Search,
    title: 'The search index',
    body: 'Built and searched locally, always filtered to one matter.',
  },
  {
    Icon: Cpu,
    title: 'The AI model',
    body: 'Runs on this computer. Your text is never sent to an AI company.',
  },
]

const NEVER = [
  'Sent to outside AI services, other than Anthropic when Claude is on',
  'Used to train any AI model',
  'Included in analytics, crash reports or tracing tools',
  'Mixed between matters: each matter’s documents are searched on their own',
]

// The desktop app with General questions on (DEC-112).
const LOCAL_MODEL =
  'Answers, summaries and drafts about your documents are written on this computer. Document text is never sent to an AI company.'

// The Mac app's own wording: documents come from a folder, and encryption is on only once it has been turned on.
function desktopBody(title: string, encrypted: boolean): string | undefined {
  if (title === 'Your documents')
    return encrypted
      ? 'The originals stay in your LegalLens folder. LegalLens keeps its own copy for each matter, encrypted (AES-256).'
      : 'The originals stay in your LegalLens folder. LegalLens keeps its own copy for each matter. The copies are not encrypted yet.'
  if (title === 'Chats, drafts and the audit log')
    return encrypted
      ? 'Kept in one encrypted database file on this Mac.'
      : 'Kept in one database file on this Mac, not encrypted yet.'
}

export function DataFlowPage() {
  const me = useMe().data
  const desktop = me?.appMode === 'desktop'
  const claude = me?.llmProvider === 'claude'
  const general = useGeneralQuestions().available
  const local = LOCAL.filter((item) => !claude || item.title !== 'The AI model').map((item) => {
    if (general && item.title === 'The AI model') return { ...item, body: LOCAL_MODEL }
    const body = desktop ? desktopBody(item.title, me.encrypted === true) : undefined
    return body ? { ...item, body } : item
  })
  const never = general
    ? ['Sent to any AI service, if it comes from a document', ...NEVER.slice(1)]
    : desktop
      ? ['Sent to any outside AI service', ...NEVER.slice(1)]
      : NEVER
  return (
    <div className="min-h-dvh bg-app">
      <TopBar />
      <SystemBanner />
      <main className="mx-auto max-w-[880px] px-6 py-12">
        <span className="flex size-11 items-center justify-center rounded-full bg-success-tint text-success">
          <ShieldCheck className="size-5" aria-hidden />
        </span>
        <h1 className="mt-5 font-serif text-[34px] leading-tight tracking-[-0.015em] text-fg">
          Where your data goes
        </h1>
        <p className="mt-2 max-w-[620px] text-[15px] leading-relaxed text-fg-muted">
          {claude
            ? 'Claude is on, so the questions you ask and the passages it needs are sent to Anthropic. The rest stays on this computer. This page explains it in plain language.'
            : general
              ? 'Your documents, and everything LegalLens does with them, stay on this computer. Only a question you ask in General mode is sent to Anthropic. This page explains it in plain language, for you and for your clients.'
              : 'Everything LegalLens does happens on this computer. This page explains it in plain language, for you and for your clients.'}
        </p>

        <section className="mt-10">
          <h2 className="text-[11px] font-semibold tracking-[0.06em] text-fg-subtle uppercase">
            {desktop ? 'Stays on this Mac' : 'Stays on this computer'}
          </h2>
          <ul className="mt-3 grid gap-3 sm:grid-cols-2">
            {local.map(({ Icon, title, body }) => (
              <li
                key={title}
                className="flex gap-3.5 rounded-card border border-line bg-surface p-4 shadow-raised"
              >
                <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-primary-tint text-primary">
                  <Icon className="size-[18px]" aria-hidden />
                </span>
                <div>
                  <h3 className="font-semibold text-fg">{title}</h3>
                  <p className="mt-0.5 text-[13.5px] text-fg-muted">{body}</p>
                </div>
              </li>
            ))}
          </ul>
        </section>

        {claude ? (
          <section
            aria-labelledby="claude-heading"
            className="mt-10 rounded-card border border-warning/40 bg-warning-tint p-5"
          >
            <h2 id="claude-heading" className="font-semibold text-fg">
              Sent to Anthropic while Claude is on
            </h2>
            <p className="mt-2 text-[13.5px] leading-relaxed text-fg-muted">
              Each question, the passages from your documents it needs to answer, and any text you
              ask it to summarize or draft from go to Anthropic’s servers. LegalLens counts what
              each call costs and stops at the spending limit. Use public or synthetic documents
              only; real client files must not be used with Claude.
            </p>
          </section>
        ) : null}

        {general ? (
          <section
            aria-labelledby="general-heading"
            className="mt-10 rounded-card border border-warning/40 bg-warning-tint p-5"
          >
            <h2 id="general-heading" className="font-semibold text-fg">
              Sent to Anthropic when you use General mode
            </h2>
            <p className="mt-2 text-[13.5px] leading-relaxed text-fg-muted">
              The question, exactly as you typed it, and a fixed instruction from LegalLens. Nothing
              from your documents, the matter or your other chats goes with it. Leave out client
              names and details. {ANTHROPIC_RETENTION}
            </p>
          </section>
        ) : null}

        <section className="mt-10 grid gap-4 sm:grid-cols-2">
          <div className="rounded-card border border-line bg-surface p-5">
            <h2 className="flex items-center gap-2 font-semibold text-fg">
              <Ban className="size-4 text-danger" aria-hidden /> Your data is never
            </h2>
            <ul className="mt-3 space-y-2 text-[13.5px] text-fg-muted">
              {never.map((line) => (
                <li key={line} className="flex gap-2">
                  <span aria-hidden className="mt-2 size-1 shrink-0 rounded-full bg-fg-subtle" />
                  {line}
                </li>
              ))}
            </ul>
          </div>
          <div className="rounded-card border border-line bg-surface p-5">
            <h2 className="flex items-center gap-2 font-semibold text-fg">
              <HardDriveUpload className="size-4 text-primary" aria-hidden />{' '}
              {general || desktop ? 'Backups' : 'The one thing that leaves'}
            </h2>
            {desktop ? (
              <p className="mt-3 text-[13.5px] leading-relaxed text-fg-muted">
                LegalLens doesn’t back anything up by itself. Until you make a backup, a lost or
                broken Mac means lost work.{' '}
                {me.encrypted
                  ? 'A backup is one file, encrypted under your key. Keep a copy of the key somewhere else.'
                  : 'Backups can be made only once encryption is turned on.'}
              </p>
            ) : (
              <>
                <p className="mt-3 text-[13.5px] leading-relaxed text-fg-muted">
                  A nightly backup, so a lost or broken computer doesn’t mean a lost client file. It
                  is encrypted before it leaves, under a key only you hold.
                </p>
                <p className="mt-3 flex items-center gap-2 text-[12.5px] text-fg-subtle">
                  <KeyRound className="size-3.5" aria-hidden /> Without your key, the backup can’t
                  be read by anyone.
                </p>
              </>
            )}
          </div>
        </section>
      </main>
    </div>
  )
}
