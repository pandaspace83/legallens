import { Scale } from 'lucide-react'

// Under every general answer (DT-3.4): Claude looked nothing up, so the law it names may not exist. LegalLens lists
// what it recognized as law; the first sentence covers what it didn't.
export function UncheckedLawNotice({ law = [] }: { law?: string[] }) {
  return (
    <div
      role="note"
      className="mt-5 flex gap-3 rounded-card border border-warning/20 bg-warning-tint px-4 py-3.5"
    >
      <Scale className="mt-0.5 size-[18px] shrink-0 text-warning" aria-hidden />
      <div className="min-w-0 text-[13.5px] leading-relaxed">
        <p className="font-semibold text-fg">The law in this answer has not been checked</p>
        <p className="mt-0.5 text-fg-muted">
          Claude wrote it without looking anything up, so it can be out of date, and a case or
          statute it names may not exist. Not legal advice.
        </p>
        {law.length ? (
          <>
            <p className="mt-2 font-medium text-fg">Look these up before you rely on them:</p>
            <ul className="mt-1 list-disc space-y-0.5 pl-5 break-words text-fg-muted">
              {law.map((name) => (
                <li key={name}>{name}</li>
              ))}
            </ul>
          </>
        ) : null}
      </div>
    </div>
  )
}
