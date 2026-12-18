import type { DocumentOrigin } from '@/api/types'

// Who a document came from, asked whenever one is added.
export const ORIGINS: { value: DocumentOrigin; label: string }[] = [
  { value: 'client', label: 'Our client' },
  { value: 'other_party', label: 'Other side' },
]
