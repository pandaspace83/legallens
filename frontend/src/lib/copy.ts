// Fixed phrases used everywhere the same way (FRONTEND_TODO.md §2.4). Change them here, never inline.
export const COPY = {
  answerFound: 'From your documents',
  answerPartial: 'Partially found in your documents',
  answerNotFound: 'Not found in your documents',
  draftNotReviewed: 'AI draft · not reviewed',
  draftAdopted: 'Reviewed and adopted',
  localOnly: 'Runs locally · nothing leaves this computer',
  documentsLocal: 'Your documents stay on this Mac',
  disclaimer: 'LegalLens can be wrong. Check every citation before you rely on it.',
  // General mode (DEC-112, DEC-115)
  generalNotice:
    'This question is sent to Anthropic exactly as you typed it. Leave out client names and details.',
  generalAnswer: 'General answer from Claude, not from your documents',
  generalDisclaimer: 'Claude can be wrong. Look up any law it names before you rely on it.',
} as const

// Checked against Anthropic's privacy articles and Commercial Terms on 2026-11-07. Both agreement screens show it: if
// it changes, bump CURRENT_VERSION and DESKTOP_VERSION in services/ai_consent.py so everyone is asked again.
export const ANTHROPIC_RETENTION =
  'Under its commercial terms, Anthropic does not train its models on this text and deletes it within 30 days. Text its safety systems flag may be kept for up to 2 years.'
