import { Globe } from 'lucide-react'

// The lawyer's question, right-aligned in a soft bubble (FE-4.5). A general question says it was for Claude.
export function UserMessage({ content, general }: { content: string; general?: boolean }) {
  return (
    <div className="flex flex-col items-end">
      <p className="max-w-[82%] rounded-[20px] rounded-br-[6px] bg-hover px-4 py-2.5 text-[15px] leading-relaxed whitespace-pre-wrap text-fg">
        {content}
      </p>
      {general ? (
        <p className="mt-1.5 flex items-center gap-1.5 text-[12px] text-fg-subtle">
          <Globe className="size-3.5" aria-hidden /> General question for Claude
        </p>
      ) : null}
    </div>
  )
}
