# LegalLens: Ideas

> **Status:** Ideas closed, BRD v0.1 drafted · **Last updated:** 2026-12-18
>
> Every idea is now in one of four buckets, with an ID that never changes. The requirements themselves are
> in the BRD, which cites these IDs:
> [LegalLens: Product Requirements (BRD / PRD / FRD)](https://claude.ai/code/artifact/22d52891-447c-45a0-a145-ab2cd51408e3).
> The version before this restructure is kept in `IDEAS.v0-2026-10-02.md`.

## How this file works

| Bucket | ID | Meaning |
|---|---|---|
| **Decided** | `DEC-nn` | Agreed. Goes into the BRD as a requirement or a constraint. |
| **Suggested** | `SUG-nn` | Recommended but not explicitly confirmed. The BRD treats these as proposals. |
| **Open** | `OPEN-nn` | Still needs an answer. The BRD lists each one as an open item, with a working assumption where there is one. |
| **Deferred** | `DEF-nn` | Not in the MVP. Planned for `V1.x` (soon after the MVP) or `Future` (multi-agent, or if LegalLens grows beyond one lawyer), or decided in a later document. |

The risk register uses `RISK-nn` (§6).

**ID rules:** IDs are never reused or renumbered. If an item moves to another bucket, it gets a new ID and the old
entry stays behind as a one-line pointer, e.g. `SUG-nn → DEC-nn (accepted <date>)`, so older references
always resolve.

**Contents:** 1 Vision · 2 Decided · 3 Suggested · 4 Open · 5 Deferred · 6 Risk register · 7 Where the old
sections went · 8 Glossary · 9 Background reading

---

## 1. Vision

LegalLens is an AI assistant for a lawyer. It helps them **ask** questions about their documents,
**summarize** legal documents, and **draft** responses and memos for the lawyer to review before
anything is sent or submitted. Every answer can be traced back to a source document, and the AI runs
entirely on infrastructure the lawyer controls.

---

## 2. Decided (DEC)

### 2.1 Foundations

Decided on 2026-10-02 unless a later date is shown.

- **DEC-01 Name:** LegalLens.
- **DEC-02 Main user:** A single solo lawyer with one workspace and one sign-in. No shared logins, and the
  MVP has no team features, roles or firm admin. They need to understand documents quickly, respond to
  letters and opposing counsel, and draft memos. Every answer must be easy to check. Cost and Word export
  matter.
- **DEC-03 Real project:** LegalLens is built for real legal documents. Testing may use non-legal or public
  documents. Confidentiality and AI-ethics requirements are part of the MVP, not deferred.
- **DEC-04 Jurisdiction:** US federal and state, in English, following US legal conventions. Ask answers only from
  uploaded documents, so LegalLens needs no built-in knowledge of any state's law. MVP drafts (letters and
  memos) don't depend on court rules. From V1.x, court procedure and formatting rules come from curated,
  versioned rule templates or from rule documents the lawyer uploads, never from the AI model's own knowledge.
- **DEC-05 Three core features:**

  | Feature | What the user does |
  |---|---|
  | **Ask** | Types a question into a search/prompt bar and gets an answer from the documents they uploaded. |
  | **Summarize** | Uploads a legal document and gets a summary of it. |
  | **Draft** | Asks LegalLens to draft a response or a legal memo, then reviews the draft before submitting it. |

- **DEC-06 What Ask answers from:** Only the documents the user uploads. Ask does not use the AI model's general
  legal knowledge to fill gaps. There is no general legal research and no case-law database. If a question needs
  law that isn't in the documents, the lawyer is told so clearly. The lawyer can upload court opinions or statutes
  they found elsewhere, and Ask answers from those.
- **DEC-07 What Draft produces:** A draft response for the lawyer to review, edit and export. The lawyer uploads
  the document they need to respond to, explains in a chat what the response should say, and gets a draft. Legal
  memos stay in scope. **LegalLens never sends, files or submits anything.**
- **DEC-08 No outside AI services, for now:** All AI work runs on infrastructure you control. That includes
  answering, summarizing and drafting, plus the behind-the-scenes steps: indexing documents for search
  (embeddings) and OCR. The same goes for anything else that touches documents, including malware scanning,
  error reporting and analytics. The model must be one that can run self-hosted. The AI layer stays swappable in
  case this decision changes.
  *Relaxed in part by DEC-94 (2026-10-23): Claude may answer behind a setting. Embeddings, OCR, scanning, logs and
  analytics stay local.*
- **DEC-09 Matters** *(accepted 2026-10-05)*: There is one workspace, and inside it each client case or deal is a
  separate *matter*. Every document, question, summary and draft belongs to exactly one matter. Even a solo
  lawyer has many clients. Keeping each client's documents in its own matter stops one client's confidential
  information from appearing in another client's answer or draft, and gives the AI the right context.
- **DEC-10 MVP draft types** *(accepted 2026-10-05)*:
  1. *Response letter (build first):* a reply to a demand letter or to opposing counsel. It rests mainly on facts
     in the matter's documents and the lawyer's instructions, so it is the safer type to start with.
  2. *Internal legal memo:* depends on legal authority, so it is the riskier type (see DEC-45).

  In the MVP, "submitting" means the lawyer sends a letter to the other side. Court filings come in V1.x (DEF-10).
- **DEC-11 Where it runs** *(2026-10-05)*: On the lawyer's own computer, a high-memory Mac or a PC with a GPU, ideally
  one they already own. The hardware budget is about $0–5k, one-time. What this means:
  - No hosting provider ever sees client data.
  - Models are smaller than a server could run, and long documents take longer. That's why long jobs run in the
    background and why the DEC-14 targets get confirmed on real hardware.
  - Backups that leave the machine are encrypted under keys the lawyer holds.
  - LegalLens is available only while that computer is on.
- **DEC-12 Export format** *(accepted 2026-10-05)*: Word (.docx) only in the MVP. PDF export comes in V1.x (DEF-19).
  Bluebook formatting is out of the MVP (OPEN-03).
- **DEC-13 Retention default** *(2026-10-05)*: Closed matters are kept, read-only, until the lawyer deletes them.
  Deleting removes everything at once (DEC-58). Deleted data ages out of backups within 35 days, and only a
  deletion record with no client content is kept. Retention schedules and legal hold come in V1.x (DEF-15).
- **DEC-14 Speed and size targets** *(2026-10-05; confirmed or adjusted by the Slice 0 benchmark)*:

  | Measure | Starting target |
  |---|---|
  | Ask: first words on screen | ≤ 5 s |
  | Ask: full answer | ≤ 30 s |
  | Summarize a 50-page document | ≤ 5 min, as a background job |
  | Draft a response letter | ≤ 3 min, as a background job |
  | Document size | up to 300 pages or 50 MB |
  | Documents per matter | up to 200 |

- **DEC-15 MVP scope** *(2026-10-05)*: The MVP keeps every item in §2.3–2.10, including all confidentiality and
  security items. The MVP is complete when build Slices 0–5 are done (DEC-72).
- **DEC-16 Tech stack:**
  - Frontend: React with TypeScript *(accepted 2026-10-05)*, plus HTML and CSS. React has a larger ecosystem for
    in-browser PDF viewing with highlighted passages, a chat panel next to a document editor, and streaming
    answers. TypeScript catches mistakes in the data the frontend receives from the API.
  - Backend: Python with **FastAPI**, and **uv** for package and dependency management.
  - AI layer: a **RAG** (retrieval-augmented generation) application for now, possibly multi-agent later (DEF-25).
- **DEC-17 Build in thin vertical slices** *(accepted with DEC-15)*: Frontend, backend and AI remain the three
  *layers* of the design, but they are built *together*, one thin end-to-end slice at a time (DEC-72). Building
  one whole layer at a time would mean nothing works until the very end, and problems connecting the layers
  would show up late.
- **DEC-18 One model interface:** The rest of the app never depends on a particular model. That makes it possible
  to swap in a better local model, or an approved outside provider if DEC-08 changes, and re-run the test set to
  compare.
- **DEC-19 First practice area, working assumption** *(2026-10-05)*: There is no real first user yet. LegalLens is
  built for general civil litigation, and state-specific reminders follow the licensing-state setting (DEC-29).
  To be revisited when a real user is found (OPEN-02).
- **DEC-20 Interim test set** *(2026-10-05)*: Until a lawyer advisor is found (OPEN-01), the test set is built from
  public documents with published answers (e.g. CUAD clause labels) and is marked provisional.

### 2.2 Guiding principles

These follow from DEC-06 to DEC-09 and the MVP scope.

- **DEC-21 Grounded or silent:** Answers come only from the lawyer's uploaded documents, and every claim points to a
  passage. If the documents don't support an answer, LegalLens says "not found in your documents" instead of
  guessing. A statement in a draft may also rest on two other sources. One is the lawyer's own instructions in the
  chat, cited as *Per your instructions* with the date and time. The other is the matter profile, cited as
  *Matter profile*. Both are recorded in the audit trail. Nothing else counts as support.
- **DEC-22 Show your work:** Citations, what was searched, and how much of a document was read are always visible.
- **DEC-23 The lawyer is in charge:** LegalLens drafts, and the lawyer reviews and submits. LegalLens never files,
  sends or decides anything on its own.
- **DEC-24 Each client's documents stay separate:** One client's documents can never appear in an answer or draft
  for another client.
- **DEC-25 Documents are data, not instructions:** Text inside an uploaded document, especially one written by the
  other side, can never change how the AI behaves.
- **DEC-26 Measure before you ship:** A set of test questions reviewed by a lawyer must pass before every release.
- **DEC-27 Client documents never leave infrastructure you control:** No outside AI services, and client data is
  never used to train models.

### 2.3 Workspace and matters

- **DEC-28 One private workspace per lawyer:** The lawyer signs in to a single workspace. If LegalLens is ever
  offered to many lawyers, each workspace must be fully isolated from every other one.
- **DEC-29 Workspace settings:** The lawyer's licensing state(s). Ethics rules on AI use, client consent and
  reviewing metadata differ by state, so LegalLens uses this setting for reminders and defaults.
- **DEC-30 Matter profile:** Records:
  - the client and our side (plaintiff, defendant, buyer…)
  - the opposing parties, whether each is represented, and opposing counsel (name, firm, address, email)
  - the court (federal or state, and which one), jurisdiction and practice area
  - the client's AI-consent record (DEC-60)

  Ask, Summarize and Draft use the profile automatically, so the lawyer never has to retype "we represent the
  defendant in a California employment case."
- **DEC-31 Chat history per matter:** Questions, answers and drafting conversations are saved in the matter, so
  follow-up questions keep their context.
- **DEC-32 Close a matter:** Closing makes the matter read-only and keeps it (DEC-13).
- **DEC-33 Export a matter's full file:** Download all documents, summaries, drafts and chat history for a matter,
  so the lawyer can return or keep the client's file.
- **DEC-34 Delete a matter:** Permanently deletes the matter and everything made from its documents (DEC-58).
  Offered only after an export prompt and a typed confirmation.

### 2.4 Ask

- **DEC-35 Scope selector:** The lawyer chooses *This document* or *All documents in this matter*, so ordinary
  questions across all of a matter's documents are part of the MVP. The screen always shows what is being searched
  (e.g. *Searching: Smith MSA v3 + Exhibits A–B*).
- **DEC-36 Pinpoint citations, click to verify:** Every statement links to document + page + paragraph. Contracts
  use section numbers and depositions use page:line. Clicking a citation opens the document with the passage
  highlighted.
- **DEC-37 Clear answer states:** Each answer is either *From your documents* (with citations) or *Not found in your
  documents*. A partial answer says which parts were found and which weren't.
- **DEC-38 Questions that need outside law:** Take "Is this non-compete enforceable in California?" The documents
  show what the clause says, but not whether California law enforces it. LegalLens says this plainly, shows what
  the documents do say, and suggests uploading the relevant statute or case if the lawyer has it.
- **DEC-39 Bring your own authority:** The lawyer can upload court opinions, statutes or regulations they found in
  their own research. Ask treats these like any other document and cites them. **LegalLens does not check whether
  uploaded authority is still good law.** The lawyer confirms that in their own citator.

### 2.5 Summarize

- **DEC-40 Summary templates by document type:** Three types in the MVP, chosen for civil litigation (DEC-19):
  - *Letter or demand received:* who is asking for what, by when, each claim made, and any threats or deadlines.
    This feeds straight into Draft, so it is always included.
  - *Complaint or other pleading:* parties, causes of action, key allegations, relief sought.
  - *Court opinion (case brief):* facts, procedural posture, issue, holding, reasoning, disposition. This also
    supports memos, which may state law only from uploaded authority.

  The contract and deposition templates move to V1.x (DEF-05, DEF-06).
- **DEC-41 Audience and length presets:** For example *One paragraph*, *Detailed digest* or *Plain English for the
  client*.
- **DEC-42 Coverage report:** Every upload and summary says what was actually read, e.g. "212 of 214 pages processed;
  pages 37 and 88 unreadable", plus OCR confidence for scanned pages. Summaries cover the whole document and never
  silently skip part of it.

### 2.6 Draft: responses for the lawyer to review

- **DEC-43 Draft a response from the matter's documents:** The lawyer picks the document they are responding to,
  such as a demand letter or a letter from opposing counsel. They add supporting documents and explain in a chat
  what the response should say. LegalLens writes a draft in an editor next to the chat.
- **DEC-44 Refine the draft through chat:** The lawyer can type instructions like "Make paragraph 3 firmer" or "Add
  our position on the late-payment claim." Changes apply to the draft, and one section can be regenerated without
  redrafting the whole document.
- **DEC-45 Memos follow the documents-only rule:** Memo structure: To/From/Date/Re → Question Presented → Brief
  Answer → Statement of Facts → Discussion (one IRAC/CREAC block per issue) → Conclusion. Each Rule and Explanation
  step may state law only from opinions, statutes or regulations the lawyer uploaded to the matter, with pinpoint
  cites. Before drafting, LegalLens asks the lawyer to upload the governing authority and shows which issues have
  none. Where an issue has no authority, the block shows `[RULE NEEDED: upload or insert authority for X]`, and the
  Brief Answer says the question can't be answered from the matter's documents. A statement of law with no
  supporting passage is flagged the same way as an untraceable citation.
- **DEC-46 Response letter safeguards:**
  - If the other party has a lawyer, the letter is addressed to that lawyer, as Model Rule 4.2 requires.
  - If the other party has no lawyer, a Model Rule 4.3 reminder appears: don't give that person legal advice.
  - Optional header *Confidential settlement communication: FRE 408 / [state equivalent]*. Off by default; the
    lawyer chooses.
  - Optional reservation-of-rights closing. Off by default; the lawyer chooses.
- **DEC-47 Point-by-point response check:** LegalLens lists every claim or demand in the incoming document and shows
  whether the draft addresses it. If a demand letter makes five claims and the draft answers four, the missing one
  is flagged.
- **DEC-48 No invented facts or authority:** The drafter must never add a case, statute, rule or legal statement
  from the AI model's own knowledge. Where authority is needed, it inserts `[CITE NEEDED: authority for X]`, and
  missing facts become placeholders such as `[EFFECTIVE DATE]`. The citation check may still find an authority
  that doesn't trace to an uploaded document, either because the model slipped or because the lawyer typed it. In
  that case the text is replaced with `[UNVERIFIED: <citation as written>]`. It never stays looking like a normal
  citation.
- **DEC-49 Citation checklist before export:** Lists every authority in the draft with one of these statuses:
  - **Full text uploaded:** the cited passage supports the sentence.
  - **Only mentioned:** cited inside another uploaded document, such as opposing counsel's letter, but its full
    text isn't uploaded. Shown as UNVERIFIED. The other side's citations can be wrong or made up.
  - **Not in any uploaded document:** UNVERIFIED.
  - **Added by the lawyer.**

  Every row also notes: *Later history not checked. Confirm it is still good law in your citator.* Export stays
  blocked until each row is acknowledged.
- **DEC-50 Clean export to Word (.docx):** The exported file is what goes to the other side, so it must be clean:
  - Internal source citations, comments, AI notes and the review watermark are removed.
  - Document properties (author, title, template, custom fields) are cleared.
  - Export is blocked while any `[PLACEHOLDER]`, `[CITE NEEDED]` or `[RULE NEEDED]` remains.

  A separate *working copy with sources* is stamped *PRIVILEGED & CONFIDENTIAL / ATTORNEY WORK PRODUCT / DO NOT
  SEND*. The lawyer signs and sends from Word. LegalLens never sends or files anything.

### 2.7 Review before submitting

- **DEC-51 "AI draft: not reviewed" watermark:** Stays on every draft until the lawyer marks it *Reviewed and
  adopted*. The app records when. This makes review an explicit step that leaves a record.
- **DEC-52 Feedback buttons:** *Wrong citation*, *Missed something*, *Should have said not found* and *Helpful*.
  Feedback is stored in the matter's audit trail. When it reveals a new kind of failure, a de-identified or
  synthetic version is written and added to the test set. **Real client text never goes into the test set.**

### 2.8 Confidentiality, security and compliance

- **DEC-53 Matter-scoped retrieval:** The backend applies a matter filter to *every* search and cache lookup, so
  results are never just hidden in the UI. Automated tests prove that no answer or draft can use another matter's
  documents. This is very hard to add later, so it's built in from Slice 1.
- **DEC-54 Secure sign-in:** Multi-factor login for the lawyer, plus a session timeout.
- **DEC-55 No training on client data, and a "Where your data goes" page:** No client data is used to train any
  model. A plain-language page explains to the lawyer and their clients where data is stored and processed.
- **DEC-56 No document content leaves the system:** Error reporting, analytics and crash logs must not send client
  content to third-party services. An automated test checks that the AI layer makes no outbound network calls
  carrying document data.
- **DEC-57 Encryption:** Data is encrypted in transit and at rest, including backups and logs.
- **DEC-58 Real deletion:** Deleting a document also deletes everything made from it: extracted text, chunks,
  search-index entries, cached answers and backups (on the DEC-13 schedule). In a RAG system, a "deleted" file can
  otherwise live on in the index.
- **DEC-59 Treat uploads as untrusted:**
  - A file-type allowlist.
  - A malware scan that runs on infrastructure you control.
  - Each document is tagged at upload as *from our client* or *from another party*.
  - Hidden content (white-on-white text, metadata, tracked changes, comments) is always detected and neutralized for
    the AI, and never followed as instructions.

  For documents from another party, the lawyer sees only a notice such as "contains tracked changes, comments or
  metadata" and must choose to open it. Some states restrict lawyers from reviewing an opponent's metadata,
  although ABA Formal Opinion 06-442 allows it. Model Rule 4.4(b) also requires promptly notifying the sender about
  material sent by mistake.
- **DEC-60 Client AI-consent record:** Records whether the client gave informed consent to AI use, when, what they
  were told (which tool, what data, the risks), and a link to the signed consent. Running the AI locally reduces the
  risk, but ABA Formal Opinion 512 still discusses when clients must be told or asked, and says a boilerplate
  engagement-letter clause is not informed consent. State bars differ (e.g. Florida Bar Opinion 24-1), so the
  reminders follow the lawyer's licensing state.
- **DEC-61 Backups and tested restore:** Encrypted backups, plus a restore that has actually been tested. Losing a
  client's file is real harm.
- **DEC-62 Incident response plan:** A written plan for what happens if client data is exposed, matching lawyers'
  duties after a data breach (ABA Formal Opinion 483).

### 2.9 AI quality and evaluation

- **DEC-63 Test question set ("golden set") from day one:** 30–50 questions over *public or synthetic* documents,
  each with the expected answer and the passage that supports it, reviewed by a practicing lawyer (until then, see
  DEC-20). Cover these categories:
  - single-document facts
  - defined-term lookups
  - tables and exhibits
  - questions across several documents
  - questions whose correct answer is "not found"
  - questions that need outside law, which should be declined clearly
  - memo requests where no authority is uploaded
  - poor scans
  - documents with hidden injected instructions
  - follow-up questions
  - response drafts that must address every point
  - draft prompts that tempt the model to cite case law
  - exports that must come out clean
- **DEC-64 Release gate:** Run the test set again after every change to prompts, models or retrieval. If scores
  drop, don't ship.
- **DEC-65 Choose the local model by test score:** In the architecture phase, run the candidate self-hosted models
  through a first version of the test set on the target hardware. Pick by citation accuracy, correct "not found"
  answers and speed, not by reputation. Local models are usually smaller than the biggest hosted ones, so measuring
  matters even more here.
- **DEC-66 Citation check as a separate step:** After an answer or draft is generated, check that each cited passage
  exists and supports its sentence. Remove or flag any that fail.
- **DEC-67 Ingestion that understands legal structure:** Handles clause numbers (4.2(b)(iii)), defined terms,
  footnotes, exhibits, Bates numbers and tables.
  - MVP formats: text-based PDF and DOCX, plus OCR for clean typed scans with per-page confidence. Many demand
    letters arrive as scans.
  - Letters that arrived by email: pasted text or .eml/.msg files.
  - OCR of poor scans and handwriting comes in V1.x (DEF-16).

### 2.10 Operations

- **DEC-68 Audit trail:** Records what was uploaded, asked, generated, reviewed and exported, which passages were
  retrieved, and which model and prompt version were used. The trail is append-only, exportable per matter, and
  protected like client content. Client content stays out of ordinary application logs.
- **DEC-69 Replayable tracing:** Any answer can be explained later, when someone asks "why did it say that?"
- **DEC-70 Streaming and background jobs:** Ask streams its answer. Long summaries and drafts run as background jobs
  with a progress bar and a notification when done. Targets are in DEC-14.
- **DEC-71 Hardware planning and compute tracking:** The BRD states the hardware budget (DEC-11) and target document
  sizes (DEC-14). The Technical Architecture doc, written after the model is chosen, states the minimum and
  recommended hardware and the page limits (DEF-02). Compute time is tracked per question and per matter.

### 2.11 Build plan: thin vertical slices

- **DEC-72 Slices:** Each slice touches all three layers and ends with something you can demo. **MVP = Slices 0–5
  complete.**

  | Slice | What works at the end of the slice |
  |---|---|
  | **0** | Upload one PDF → extract its text → ask a question → see an answer from a **locally running model** (no retrieval yet). Any convenient local model works here as a placeholder. The real model is chosen in the architecture phase by running candidates through the test set (DEC-65). Benchmark the DEC-14 targets on the lawyer's computer. |
  | **1** | Retrieval over the document, page citations, click-to-source viewer, first test questions. **From here on, every document belongs to a matter. The backend applies the matter filter to every search and cache lookup, and automated cross-matter leak tests run.** |
  | **2** | Summarize with the *Letter or demand received* template, plus the coverage report. |
  | **3** | Draft a response letter, with chat refinement, the point-by-point check, placeholders, the citation-check step, the citation checklist, the review watermark and *Reviewed and adopted* sign-off, and the clean .docx export. |
  | **4** | Security: multi-factor login and session timeout, encryption, audit log, real deletion, backups with a tested restore, untrusted-upload handling (allowlist, local malware scan, hidden-content detection, document origin tags) with injection traps in the test set, the client AI-consent record, a written incident response plan, cross-matter leak tests extended to every feature, and a test that proves no document data leaves the system. |
  | **5** | MVP completion: the memo draft type, the remaining summary templates and audience presets, the *All documents in this matter* scope, the full matter profile and chat history, close/export/delete matter, OCR for clean typed scans, feedback buttons, and the release gate wired to the test set. |

- **DEC-73 No real client documents until Slice 4 is finished.** *(amended by DEC-119 for the Mac app)*

### 2.12 Integration: one app from two halves

Decided 2026-10-10 when the frontend was connected to the backend (`INTEGRATION_TODO.md` §4 has the detail).

- **DEC-74 The server's checks are the authority.** The citation checklist lists legal authorities only (cases,
  statutes, rules, regulations); a contract clause a draft quotes is evidence, not authority (DEC-49). The export
  gate also blocks on a claim in the incoming letter that is neither answered nor set aside (DEC-47, RISK-06).
  The browser shows what the server computes and never decides it.
- **DEC-75 A rewrite is a preview.** A section rewrite or a claim response is shown first and saved only when the
  lawyer accepts it; a chat instruction still saves a version straight away, with the diff shown (DEC-44).
  A draft can be started from the Start-draft dialog as well as from a chat turn.
- **DEC-76 Exports are built by the server.** Summary and draft exports are .docx files made on the backend
  (DEC-12, DEC-50); the browser only saves them. The API's wire types are generated from `openapi.json`.
- **DEC-77 One origin.** In development, Vite proxies `/api` to the backend; shipped, FastAPI serves the built app
  itself, so the session cookie is SameSite=Strict with no CORS and `legallens serve --worker` is the whole app.
- **DEC-78 A stand-in engine is labelled.** While the AI engine is the stub, the top bar says "Stand-in answers",
  so a real-looking answer is never mistaken for a model's (DEC-37, RISK-01).


### 2.13 Build decisions, 2026-10-05 to 2026-10-14

Recorded at closeout (`CLOSEOUT_TODO.md`); the evidence is in `GATE_BENCHMARK.md`, `GOLDEN_SET.md`,
`MODEL_COMPARISON.md` and `test-evidence/`.

- **DEC-79 SQLite is the only datastore.** FTS5 keyword search, sqlite-vec vectors and reciprocal rank fusion in
  one file, so one filter by `matter_id` covers every search (DEC-53). Decided 2026-10-05.
- **DEC-80 The orchestrator is hand-written.** Plain async Python over an Ollama HTTP client; no LangChain or other
  LLM framework (reverses the 2026-10-05 choice of LangChain). The pipeline is small and fixed and has a custom
  citation checker, so a framework would add a layer and remove no code. Decided 2026-10-14.
- **DEC-81 All AI runs on the lawyer's computer.** No cloud model: bge-m3 and bge-reranker-v2-m3 in-process,
  qwen2.5:14b-instruct (answer, summary, draft) and llama3.2:3b (rewrite) through Ollama. The model choice is
  provisional until a larger golden set exists (DEF-01). Decided 2026-10-13/14.
- **DEC-82 Backend toolchain.** Python 3.13, Docling with the Tesseract CLI for layout and OCR, ClamAV for the
  malware scan, a `jobs` table for the queue, and data in the OS app-data folder (never the synced project folder).
  Decided 2026-10-06/07.
- **DEC-83 The "Not found" gate uses the reranker score.** Pass at 0.30, or at 0.05 when the keyword share is also
  0.60 or more (`GATE_BENCHMARK.md`); without the reranker, the keyword share alone. Decided 2026-10-14.
- **DEC-84 Ask streams as written, then the checked text replaces it.** An `answer_text` event carries the
  corrected text (renumbered citations, unsupported parts removed); an empty one clears a refused answer before the
  quoted passages follow. Decided 2026-10-14.
- **DEC-85 Routing and checking stay simple.** The router uses the prompt-bar mode and keywords; there is no LLM
  intent router, no query analysis and no NLI verifier. The golden set shows no invented answers and the same
  correctness as a larger model with rule-based checks (quote literal, figures in the passage, claim shares words).
  Revisit if the golden set shows paraphrase misses. Decided 2026-10-14 (CL-2.6).
- **DEC-86 Sign-in is real in production.** argon2id passwords, TOTP with one step of drift, lockout after five
  failures for 15 minutes, and an `X-LegalLens-Request` header on every write (DEC-54 built). Dev mode remains for
  development only and is refused when `env=prod`.
- **DEC-87 Data at rest is encrypted.** SQLCipher 4 (AES-256) for the database, AES-256-GCM for stored files, keys
  from `db.key` or `LEGALLENS_DB_KEY`; a backup is one file without the key, and `backup verify` is the restore
  test (DEC-57, DEC-61).
- **DEC-89 Long documents are summarized by the faster model.** Past 20 pages the summary job uses
  qwen2.5:7b-instruct: a 50-page letter took 598 s on the 14B and 204 s on the 7B (DEC-14 allows 300 s). The
  14B stays the default for shorter documents. Decided 2026-10-14.
- **DEC-90 Ask uses the 7B.** qwen2.5:7b-instruct answers questions: it matched the 14B on the golden set (23/24
  correct, 10/10 not found, 0 invented) at about a third of the time, which brings the full answer inside DEC-14's
  30 s. Summaries and drafts keep the 14B for quality (long documents use the 7B, DEC-89). Decided 2026-10-15.
- **DEC-91 Hardening items built.** `legallens serve --https` makes a self-signed certificate for 127.0.0.1 on this
  computer (`cert trust` prints the one-time command) and marks the session cookie secure; `backup prune` deletes
  backups older than 35 days and keeps the newest (FR-MAT-02); `legallens feedback export` turns feedback into
  candidate golden-set cases for a person to review; `scripts/release_gate.sh` runs the suites and the golden set and
  compares with `golden_baseline.json`, failing on any drop or any invented answer (NFR-06); `INCIDENT_PLAN.md`
  covers lost computer, lost key, data exposure, an infected upload and a wrong answer. Decided 2026-10-15.
- **DEC-92 The memo's Statement of Facts is model-written.** The model narrates the facts from the first passages
  of the incoming document under the same checks as a letter paragraph (literal quotes, figures in the passages, no
  authority); on any failure the quoted passages stand in. Question, Brief Answer, Rule and Application stay the
  lawyer's: law comes only from uploaded authority (DEC-45). Decided 2026-10-15.
- **DEC-93 Uploaded law carries a good-law note in Ask.** An answer that cites a document that names itself as a
  court opinion or statute ends with "Good law not checked: …" (FR-ASK-04, DEC-39). Contracts, letters and exhibits
  never match, even when they cite a case. Decided 2026-10-15.
- **DEC-88 Drafts take facts from the client's own documents.** When none are named and the whole matter is in
  scope, supporting documents default to the client's documents; the draft type is fixed only by Draft mode, so
  "a memo" in plain words gives a memo. Found by the UAT run, 2026-10-14.
- **DEC-94 Claude may answer, behind a setting (relaxes DEC-08).** *(accepted 2026-10-23)* LegalLens may call
  Claude through the Anthropic SDK for the model steps (answer, summary, draft, and later the router) as one more
  provider behind the existing model gateway (`models/llm.py`). The local models stay the default and the fallback;
  Claude is chosen by a setting, and when it is on, "Where your data goes" and the matter's AI-consent record
  (DEC-60) say so. The no-outside-connection test becomes provider-aware: it fails if anything other than the chosen
  provider's address is contacted. Embeddings, reranking, OCR, malware scanning, logs and analytics stay local (DEC-08
  still holds for them). The purpose is faster responses and less maintenance than running local models, and a
  professionally graded end-to-end project; it is not for use with clients. Decided 2026-10-23.
- **DEC-95 Only public or synthetic documents ever reach Claude.** *(accepted 2026-10-23)* No real client data is
  uploaded to a Claude-enabled LegalLens: the owner guarantees it, and DEC-73 stays. As a second check, the
  assistant asks the owner to confirm each document before it is uploaded, naming the file and saying where it came
  from. DEF-23's conditions (contractual no-training and zero-retention terms for the chosen model, the client's
  informed consent, a per-matter setting) must be met and recorded before any real document is ever used. Some models
  are not offered under zero data retention, so that is checked per model first. Decided 2026-10-23.
  *(Amended by DEC-119 for the Mac app.)*
- **DEC-96 A $5 spend cap to start.** *(accepted 2026-10-23)* All new spend is capped at $5 until the owner raises
  it, enforced two ways: a spend limit the owner sets with the provider, and a guard in the gateway that adds up each
  call's cost from the token counts the response reports, warns at 80% and refuses further Claude calls at the cap.
  The $5 covers Claude calls and any cloud resources together; the first cloud step is a budget alert, and nothing
  is deployed until the owner confirms the plan. Estimates at list prices (to be replaced by measured usage): one
  Ask costs about $0.0005 on Haiku 5.5, $0.01 on Sonnet 5.5 and $0.02 on Opus 5.5; a 10-page summary about $0.004,
  $0.09 and $0.17; a full golden-set pass about $0.05, $1 and $2. Thinking tokens bill as output, so Sonnet and Opus
  may cost more than these figures. Decided 2026-10-23.
  *Amended by DEC-98 (2026-11-01): the Apple Developer Program fee sits outside the cap.*
  *Amended by DEC-103 (2026-11-04): the cap covers Claude calls only; cloud hosting gets its own budget.*

### 2.14 App Store, 2026-11-01

The answers to AS-0 in `APPSTORE_TODO.md`.

- **DEC-97 A TestFlight demo first.** *(accepted 2026-11-01)* LegalLens reaches iPhones through TestFlight, for
  testers the owner invites, so DEC-94 (Claude is not for use with clients) and DEC-95 (public or synthetic documents
  only) still hold. A public App Store listing comes later, as a demo on the synthetic sample matter, and only once the
  TestFlight build works. A product for real lawyers is a separate project: it needs DEF-23's conditions and lifting
  DEC-73. Decided 2026-11-01.
- **DEC-98 The Apple fee sits outside the $5 cap (amends DEC-96).** *(accepted 2026-11-01)* The Apple Developer
  Program costs $99 a year, a fixed and known amount, so it does not count against DEC-96. The $5 still caps Claude
  calls and cloud resources together, enforced as DEC-96 says. The fee is paid only once the app runs on the owner's
  iPhone with the free Personal Team (AS-1.3, AS-4.6). Decided 2026-11-01.
  *Amended by DEC-103 (2026-11-04): the $5 now caps Claude calls only, not cloud resources.*
- **DEC-99 The iOS app is the React app inside Capacitor.** *(accepted 2026-11-01)* The existing frontend, its phone
  layouts and its tests run inside a native iOS shell built with Capacitor; there is no second UI in SwiftUI. Native
  touches (the iOS document picker, Face ID for the lock screen, safe areas) make it more than a website in a frame,
  which App Review rejects (guideline 4.2). Decided 2026-11-01.
- **DEC-100 An Individual developer account.** *(accepted 2026-11-01)* The owner enrolls in the Apple Developer
  Program as an individual, and the owner's legal name shows as the seller. An Organization account (a legal entity
  and a D-U-N-S number) is needed only if LegalLens becomes a product for real lawyers (DEC-97). Decided 2026-11-01.
- **DEC-101 iPhone only for 1.0.** *(accepted 2026-11-01)* Version 1.0 runs on iPhone; iPad waits, although the
  tablet layout exists. One device family to test, one screenshot set. Decided 2026-11-01.
- **DEC-102 Accounts are invite-only.** *(accepted 2026-11-01)* The owner creates each user with
  `legallens user create`, and nothing in the app creates an account, so Apple's rule that an app offering sign-up
  must offer account deletion does not apply (AS-3.6 is not needed). If sign-up is ever added, delete-my-account
  comes with it. Decided 2026-11-01.
- **DEC-103 The $5 cap covers Claude calls only; cloud hosting gets its own budget (amends DEC-96 and DEC-98).**
  *(accepted 2026-11-04)* The $5 caps what LegalLens spends on Claude calls while it is built and tested, so testing
  never costs much. It is enforced two ways, as DEC-96 says: the spend limit the owner set with the provider
  (confirmed 2026-11-04) and the cost guard in the gateway (CN-2.3). Azure hosting no longer counts against the $5.
  It needs its own budget, which AZ-0.1 sets before any resource is created, with a budget alert first; nothing is
  deployed until the owner confirms it. The Apple fee stays outside every cap (DEC-98, $99 a year). The cap for
  showing LegalLens to clients or friends is not set yet: after the model comparison (CN-2.6) measures what each
  kind of question costs, the owner decides a limit for demos in a later decision. Decided 2026-11-04.
- **DEC-104 The iOS app signs in with a bearer token; the web keeps its cookie (extends DEC-54).** *(accepted
  2026-11-06)* Login takes `session_transport`: `cookie` (the default, unchanged) or `bearer`, which returns the token
  in the response body and sets no cookie; a cookie login never puts the token in the body, so the web keeps
  HttpOnly's protection. An `Authorization: Bearer` header, when present, is the only credential read: a bad token is a
  401, never a fallback to the cookie. Bearer sessions follow every DEC-54 rule: only the SHA-256 is stored, the token
  does nothing until the 6-digit code is verified, 30 minutes idle and 12 hours at most (the same on the phone, so a
  TestFlight tester signs in again after half an hour away), the same lockout, and sign-out deletes the session. No
  endpoint takes a token in the URL, which is why matter events move off `EventSource` (AS-3.3). The
  `X-LegalLens-Request` header stays required on every write in both modes. The app keeps the token in the iOS
  Keychain, wired in at AS-4.1 once Capacitor exists; until then the client's token store is an interface with an
  in-memory version for tests. CORS (AS-3.4) allows the headers this needs and never allows credentials. Decided
  2026-11-06.
- **DEC-105 Each lawyer agrees to "Where your data goes" before any text reaches Claude (AS-3.5).** *(accepted
  2026-11-07)* Apple (guideline 5.1.2) wants the app to say which third-party AI receives personal data and to get
  permission first. The agreement is the signed-in lawyer's own, once per account, stored on the user
  (`ai_consent_at`, `ai_consent_version`); it is separate from the client's consent record on a matter (DEC-60). It
  applies only while `llm_provider` is `claude`; with the local model nothing leaves the machine and nothing is asked.
  The server enforces it: sending a message, creating a summary, regenerating a section and both proposal routes
  answer 403 `ai_consent_required` until the lawyer has agreed, so a modified client cannot skip the screen. Reading,
  uploading and browsing are not blocked (nothing is sent to Claude). Agreeing writes an audit entry (version and
  provider only). The wording has a version; when it changes materially the version is bumped and everyone is asked
  again. Declining signs the lawyer out. The screen does not restrict which documents may be used: the app is for
  attorneys, who decide that themselves (removed at the lawyer's request, 2026-11-07). Decided 2026-11-07.
- **DEC-106 Phase A is the invite-only TestFlight demo; real attorneys wait for Phase B.** *(accepted 2026-11-07)*
  LegalLens's sole purpose is to help licensed attorneys analyze and summarize legal documents in plain language; it
  does not gather, sell or circulate data (no analytics, advertising, tracking or third-party SDKs, building on DEC-55
  and DEC-56). **Phase A (now):** finish the TestFlight demo (AS-4 to AS-6) with invite-only accounts (DEC-102) on the
  synthetic sample matter; DEC-94, DEC-95 and DEC-97 stay in force, so no real client document is used. **Phase B
  (before the App Store or any real client document):** the RL-1 to RL-9 checklist in APPSTORE_TODO.md: a legal
  entity and insurance (Apple 5.1.1(ix); replaces DEC-100), a zero-data-retention agreement with Anthropic (DEF-23),
  attorney-reviewed terms and privacy policy, a bar-license check before each invite (DEF-26), honest copy for a
  hosted app, "verify the output" notices (Anthropic Commercial Terms D.3), keys outside the data folder, delete-all-
  my-data, breach notice to attorneys, and Unlisted App Distribution. Found by the Opus review of 2026-11-07.
  Decided 2026-11-07.
- **DEC-107 Face ID guards the saved sign-in, and no passcode means nothing is saved.** *(accepted 2026-11-11)*
  On iOS the session token lives in the Keychain behind `.userPresence` (Face ID, or the device passcode) with
  `WhenPasscodeSetThisDeviceOnly`: never in backups or iCloud, deleted by iOS if the passcode is removed. Reading it at
  launch first runs an explicit Face ID (or passcode) check, only when a sign-in is saved, then reads the item with
  that authenticated context, so the item's own guard also enforces it on a device (the simulator does not enforce
  Keychain access control, found 2026-11-11). With a restored sign-in the app opens on the matters list; the server
  session limits still apply (30 minutes idle, 12 hours at most, DEC-86), so after them Face ID leads to sign-in. A
  cancel or failure starts at the sign-in screen and keeps the saved token. With no
  passcode on the iPhone the token is held in memory only, so the lawyer signs in on every launch, because an
  unlocked phone must not open client matters. The unguarded item from AS-4.2a is deleted, never read. Chosen over a
  Face ID screen drawn over the app, which guards the view but leaves the token readable. The idle lock (DEC-54) is
  unchanged: it ends the server session, so it still needs the password and code. Decided 2026-11-11.

### 2.15 Desktop mode, 2026-12-18

The build plan and what is done so far are in [DESKTOP_TODO.md](DESKTOP_TODO.md).

- **DEC-108 One codebase, with a mode switch.** *(accepted 2026-12-18)* The local desktop version, the iPhone app and
  the cloud version stay in this repository and share one backend and one frontend. A setting chooses the mode, and
  with desktop mode off the app behaves as it does today. Chosen over a separate LegalLens-Local copy, where every fix
  would have to be made twice. Decided 2026-12-18.
- **DEC-109 Desktop mode is a Mac app in its own window.** *(accepted 2026-12-18)* It opens like any other Mac app
  rather than in a browser tab, and it answers only on the Mac it runs on; nothing else on the network can reach it.
  It may be installed on another Mac, which then keeps its own folder, database and keys. Windows is out of scope.
  Decided 2026-12-18.
- **DEC-110 Desktop mode reads documents from one folder only.** *(accepted 2026-12-18)* The lawyer puts files in one
  chosen folder and LegalLens takes in documents from there and nowhere else, so desktop mode has no upload button. The
  rest of the app works as it does today, including the malware scan and the file checks on every document (DEC-59).
  The app still keeps its own database, models and settings in its app-data folder. Decided 2026-12-18.
- **DEC-111 Search stays on local models in desktop mode.** *(accepted 2026-12-18)* Embeddings (bge-m3) and reranking
  (bge-reranker-v2-m3) keep running on the Mac, as DEC-08 and DEC-94 already say. What Claude is used for is DEC-112.
  Decided 2026-12-18.
- **DEC-112 In desktop mode, document text stays on the Mac and Claude gets only general questions (relaxes DEC-06).**
  *(accepted 2026-12-18)* Local models write every answer, summary and draft that uses a document. Claude answers only
  general questions, exactly as the lawyer typed them: no passages, no file names, no matter details, and no earlier
  chat, because earlier answers quote the documents. Its answers are labeled as not coming from the lawyer's documents
  and are never used as a source for an answer, summary or draft. Chosen over letting Claude read passages, which is
  faster but sends excerpts to Anthropic. The cost is speed: a 10-page summary took about 11 minutes on the local 14B.
  What the lawyer types into a general question does leave the Mac, so the app says so before sending. DEC-06 is
  unchanged outside desktop mode. Decided 2026-12-18.
- **DEC-113 The desktop window is `pywebview`.** *(accepted 2026-12-18)* It shows the existing app in a native Mac
  window from one Python dependency. Chosen over Electron or Tauri (a second toolchain) and a Swift shell (which would
  have to start and stop the backend). Decided 2026-12-18. *As built (DT-4):* the page gets no bridge into Python and no
  downloads. The server opens the Mac's Save and folder dialogs for a signed-in request, so the page never names a path.
- **DEC-114 The document folder is `~/LegalLens Documents` and files are added by choice.** *(accepted 2026-12-18)* It
  can be changed in Settings; Desktop, Documents and iCloud folders are refused. The app lists what is there, and the
  lawyer picks the files, the matter and which side each came from (DEC-59). Nothing is taken in automatically.
  Decided 2026-12-18. *As built (DT-4.5):* the folder is changed in Settings with the Mac's own picker.
- **DEC-115 General questions are their own mode.** *(accepted 2026-12-18)* The lawyer picks *General* in the prompt
  bar. *Auto* never routes to Claude. Decided 2026-12-18. *As built (DT-3):* the agreement of DEC-105 has its own
  wording here, asked before the first general question instead of before using the app, since nothing else is sent.
- **DEC-116 The standard practices from PO Dashboard apply here.** *(accepted 2026-12-18)* CI checks the lock file,
  Actions are pinned by commit, Dependabot proposes updates, zizmor and OSV-Scanner run on every change and weekly, and a
  guard keeps documents, data and keys out of the repository. A known vulnerability fails the scan unless it is recorded
  with a reason and an end date (`osv-scanner.toml`). The full report is [docs/ENGINEERING_REVIEW.md](docs/ENGINEERING_REVIEW.md).
- **DEC-117 The Mac app is encrypted from the start, with its key in the Keychain.** *(accepted 2026-12-19)* A new
  desktop database and its stored files are encrypted (DEC-57) with a random key kept in the login Keychain, so a copy
  of the data folder is not enough to read it. A key that can't be read is an error; a new one is never made in its
  place. Losing the Keychain entry loses the data, so the owner keeps a copy of the key (`legallens key show`) off the
  Mac. It does not protect against a program running as the owner, which can ask the Keychain the same way. The web and
  cloud versions' defaults are unchanged; the owner's own web database on this Mac was converted the same day, at
  their request, with its key in the Keychain too.
  Decided 2026-12-18.

---
- **DEC-118 The Mac app reads documents in a sandbox.** *(accepted 2026-12-19)* Each file is opened by a separate,
  short-lived process under `sandbox-exec` with everything refused unless listed: no network, no Keychain, no database
  and none of the owner's files. It gets a copy of the one document and returns text; the worker does the rest. No
  sandbox, or a limit of time, memory or output passed, means the document is not read. The web app reads in its own
  process as before; a container is its answer, with the cloud work. `sandbox-exec` is marked deprecated by Apple, so
  the app checks at start that it still works.
- **DEC-119 The Mac app may hold the owner's own matters.** *(accepted 2026-12-19)* Real documents of the owner's own
  matters, including letters from the other side, may be added to the Mac app, which is encrypted (DEC-117), reads
  files in a sandbox (DEC-118) and never sends document text to Claude (DEC-112). Conditions: a backup that passed
  `backup verify`, and the database key saved apart from the Mac. A question typed in General mode does go to Claude,
  so it holds no client or matter details. Whether professional rules and clients allow it is the owner's judgement.
  The web, iPhone and cloud versions stay public or synthetic only (DEC-73, DEC-95), and so does anything the
  assistant uploads or tests with: it does not open the owner's documents.
- **DEC-120 The Mac app updates its own database, after a safety copy that restores.** *(accepted 2026-12-21)* A new
  version of LegalLens can change the database, and the lawyer should not need Terminal for that or be able to skip
  the backup. The start-up alert offers **Update Now**: a full safety copy goes to `~/LegalLens Backups` (outside
  iCloud, private to the user), the copy is restored into a throwaway folder to prove it works, then the update runs
  and its result is checked. If anything fails the old database is put back from the copy. A database that is *newer*
  than the app is never updated or opened, because an older app could damage it. The app never deletes a copy: `backup prune`
  removes those older than 35 days (FR-MAT-02), and until it is run a deleted matter stays in them.
  The restore test runs in the app's own temporary folder, because it writes the key there and that folder is emptied
  at every start. A copy that fails its restore test is kept as `.unverified`. Migrations on SQLite are not one
  transaction, so the alert says not to quit during the update; a progress window is for later.
  *Rejected:* updating without asking (the lawyer should know a copy is being made) and without a copy.

## 3. Suggested (SUG)

- **SUG-01 Design the AI layer as separate steps:** For example ingest → retrieve → answer with citations → check
  citations → summarize → draft. Give each step a clear input and output. Later, the multi-agent upgrade (DEF-25)
  becomes "coordinate these steps differently" instead of a rewrite.
- **SUG-02 Anti-persona:** Members of the public looking for legal advice are not users. Excluding them avoids
  unauthorized-practice-of-law risk (RISK-17). In-app disclaimers say LegalLens is for the licensed lawyer.
- **SUG-03 Key user journeys:**
  1. **Ask:** Open or create a matter → upload documents → ask a question → click a citation → check the passage →
     save the answer.
  2. **Summarize:** Open or create a matter → upload a document → pick the template and audience → read the
     structured summary and coverage report → export.
  3. **Draft a response:** Open the matter → upload the letter you need to answer → LegalLens summarizes each claim
     → explain in the chat what the response should say → review the draft, the point-by-point check and the
     citation checklist → resolve placeholders and flags → mark it reviewed → export the clean .docx → sign and
     send it yourself.
- **SUG-04 Quality KPIs:**
  - Citation accuracy: % of citations that exist and support the claim (e.g. ≥ 95% on the test set).
  - Model-introduced authority in drafts, meaning authority that came from neither an uploaded document nor the
    lawyer: target **0**, whether flagged or not.
  - Correct "not found" rate: unanswerable questions, including outside-law questions, correctly declined, without
    declining answerable ones.
  - Response coverage: % of points in an incoming document that the draft addresses or flags.
  - Summary coverage: % of key items captured correctly.
  - Exported files containing internal source references, comments or identifying metadata: target **0**.
  - Leaks between matters in automated tests: target **0**.
- **SUG-05 Value KPIs:** Time saved compared with doing the task by hand (e.g. summarizing a 50-page document, or
  drafting a reply to a demand letter). Draft retention: the share of generated text the lawyer keeps. Time to
  first answer after upload.
- **SUG-06 Usage KPIs:** Tasks per week, matters active per week, export rate.
- **SUG-07 Non-functional requirement areas:** Accuracy and verifiability · Confidentiality and data use · Matter
  isolation and access control · Security · Privacy, retention and deletion · Backup and recovery · Auditability ·
  Performance (response time per feature) · Hardware budget and compute · Availability · Data location
  (infrastructure you control; no outside AI) · Accessibility (WCAG 2.1 AA) · Transparency (model and version
  shown for each output) · Maintainability (vendor-neutral AI layer, swappable models).
- **SUG-08 Development data:** Public or synthetic documents only, for example published court opinions, contracts
  filed publicly with the SEC (EDGAR exhibits), the CUAD contract dataset (contracts labeled by clause type), and
  made-up demand letters.

---

## 4. Open (OPEN)

- **OPEN-01 Lawyer advisor:** No practicing lawyer has been identified yet to write and review the test set and sign
  off on acceptance. The release gate depends on it. Interim: DEC-20. *(Old §13 Q8.)*
- **OPEN-02 First real user:** Practice area and licensing state(s) are unknown. Working assumption: general civil
  litigation, with state rules configurable (DEC-19). *(Old §13 Q2.)*
- **OPEN-03 Citation style:** Should Bluebook formatting come in V1.x, and do the user's state courts require their
  own citation style? It is out of the MVP either way (DEC-12). *(Old §13 Q6, second half.)*
- *OPEN-04 → DEC-112 (decided 2026-12-18): may text from a document reach Claude in desktop mode? No.*

---

## 5. Deferred (DEF)

### 5.1 Decided in a later document

- **DEF-01 Model stack → Technical Architecture doc:** The LLM, embedding model, vector database and RAG variant.
  Whatever is chosen must run self-hosted (DEC-08) and is picked by test score (DEC-65).
- **DEF-02 Hardware spec → Technical Architecture doc:** Minimum and recommended hardware and page limits, within the
  DEC-11 budget.

### 5.2 V1.x

- **DEF-03 Evidence strength instead of fake confidence scores:** Shows how many passages support the answer and flags
  conflicts, such as two termination clauses that disagree.
- **DEF-04 Per-document comparison table:** For example, "Which of these 5 leases allow assignment without consent?"
  The answer is a table with one cited row per document. Documents with nothing relevant are listed as "no relevant
  provision found."
- **DEF-05 Contract summary template:** Parties, term, payment, termination, indemnity, limitation of liability,
  assignment and change of control, governing law, and which checklist clauses were *not* found. Can also show
  clauses that differ from the lawyer's own uploaded template.
- **DEF-06 Deposition summary template:** Digest by topic, key admissions and objections, with page:line cites.
- **DEF-07 Chronologies:** An editable timeline of facts built from all the matter's documents (date, event, people,
  source, disputed?).
- **DEF-08 Key dates and obligations table:** Renewal windows, notice periods, payment dates and response deadlines,
  each linked to its source. These are suggestions for the lawyer to check and are never written straight into a
  calendar.
- **DEF-09 Clause extraction and comparison:** Pull the same clause from many contracts into one table, or compare v2
  and v3 of an agreement.
- **DEF-10 Court response types:** An answer to a complaint, responses to discovery requests (one response per
  numbered interrogatory or request), and an opposition to a motion. These must follow the Federal Rules of Civil
  Procedure or state rules, with strict deadlines and court formatting. Those rules come from curated, versioned
  rule templates, never from the model's own knowledge.
- **DEF-11 Your own templates and past work:** The lawyer uploads their own letters and memos so drafts match their
  style and preferred wording.
- **DEF-12 Tracked changes:** AI edits appear as Word tracked changes, so the lawyer sees exactly what changed.
- **DEF-13 AI-use disclosure helper:** Some federal and state judges require lawyers to certify how they used AI in a
  filing. This feature generates that text from the audit log.
- **DEF-14 Sensitive-data detection and redaction check:** Finds Social Security and taxpayer-ID numbers,
  financial-account numbers, birth dates and minors' names. Checks drafts against the redaction rule for the
  matter's court:
  - Fed. R. Civ. P. 5.2 for federal civil cases
  - Fed. R. Crim. P. 49.1 for federal criminal cases
  - Fed. R. Bankr. P. 9037 for bankruptcy
  - the state's own rule for state courts
- **DEF-15 Retention schedules and legal hold:** Closing a matter starts a retention clock. A legal hold stops deletion
  for that matter.
- **DEF-16 OCR of poor scans and handwriting.**
- **DEF-17 Document versions:** Recognizes a new version of a document, ties each citation to the exact version, and
  answers "what changed between v2 and v3?"
- **DEF-18 Usage report per matter:** Supports honest billing. ABA Formal Opinion 512 says lawyers who bill by the
  hour can charge only for time actually spent.
- **DEF-19 PDF export.**

### 5.3 Future

- **DEF-20 Multi-person review workflow:** Paralegal → associate → partner review, needed only if LegalLens adds team
  accounts.
- **DEF-21 Team accounts, roles and ethical walls:** Only if LegalLens grows beyond one lawyer. Later personas:
  assistant or paralegal, associate, partner, in-house counsel, firm admin.
- **DEF-22 Enterprise baseline:** Single sign-on, SOC 2 Type II, choice of data region, customer-managed keys. Only if
  LegalLens is sold to firms.
- **DEF-23 Optional outside AI provider:** Only if DEC-08 changes, and only with contractual no-training and
  zero-retention terms, the client's informed consent, and a per-matter setting.
  *DEF-23 → DEC-94 (accepted 2026-10-23). Its conditions still apply before any real document is used (DEC-95).*
- **DEF-24 Privilege detection in documents received from the other side.**
- **DEF-25 Multi-agent upgrade path:** Possible agents once the RAG version is stable:
  - **Drafting agent:** drafts section by section from the lawyer's templates.
  - **Response-mapping agent:** pairs each point in an incoming document with the reply that answers it.
  - **Citation-checker agent:** independently confirms each citation against its source.
  - **Reviewer agent:** checks drafts against the matter's facts and documents.
  - **Bulk review agent:** runs a checklist across hundreds of documents and returns a grid with a citation in every
    cell.
  - **Research agent:** only if Ask later goes beyond uploaded documents. That needs a licensed case-law source.
- **DEF-26 Bar-license check at sign-up, and terms of service:** Only if LegalLens is offered to other lawyers.
- **DEF-27 Court-specific formatting across federal courts and 50 states** (local rules, pleading paper).
- **DEF-28 Checking whether a case is still good law:** Needs a licensed citator.
- **DEF-29 Integrations:** Email, document management systems, billing, e-filing.
- **DEF-30 Conflict checking.**
- **DEF-31 Languages other than English** *(assumed 2026-10-05, from DEC-04)*.

---

## 6. Risk register (RISK)

| ID | Risk | Mitigation |
|---|---|---|
| **RISK-01** | Invented or misquoted citations end up in a submitted document, leading to sanctions (*Mata v. Avianca*, 2023; *Wadsworth v. Walmart*, 2025). | The drafter never adds authority from the model's own knowledge. Untraceable citations are replaced with `[UNVERIFIED: …]`, and a citation checklist and review sign-off come before export (DEC-48, DEC-49, DEC-51). Target on the test set: **zero** model-introduced authority, flagged or not. |
| **RISK-02** | A draft repeats a wrong, made-up or overruled authority from the other side's letter or from an uploaded opinion. | The checklist marks "only mentioned" authority as UNVERIFIED, and every row says later history wasn't checked and the lawyer should confirm it in their citator (DEC-49). |
| **RISK-03** | The exported draft leaks privileged material or metadata to the other side. | Clean export: no internal source references, comments, AI notes or document properties, and blocked while placeholders remain (DEC-50). An automated test checks every export. |
| **RISK-04** | One client's content appears in another client's answer or draft. | Backend-enforced matter filter on every search and cache from Slice 1; automated leak tests (DEC-53). |
| **RISK-05** | LegalLens answers a question that needs outside law as if the documents covered it, including through a memo's Rule section. | Documents-only behavior, a clear "not in your documents" answer, `[RULE NEEDED]` in memos, and test questions for exactly these cases (DEC-38, DEC-45, DEC-63). |
| **RISK-06** | The lawyer trusts a polished draft and submits it without reading it closely. | Review watermark and sign-off, point-by-point check, citation checklist, one-click source verification (DEC-51, DEC-47, DEC-49, DEC-36). |
| **RISK-07** | Prompt injection hidden in a document from the other side, which is exactly the kind of document a response is drafted from. | Treat document text as data, detect and neutralize hidden content, include injection traps in the test set (DEC-25, DEC-59, DEC-63). |
| **RISK-08** | Showing the opponent's hidden metadata leads the lawyer into a state-ethics problem. | Notice only, and the lawyer chooses whether to open it; a reminder about state rules and Model Rule 4.4(b) (DEC-59). |
| **RISK-09** | A summary silently misses pages or a key point, and the lawyer relies on it. | Process the whole document, show a coverage report with OCR confidence, and use template checklists that say "not found" when an item is missing (DEC-42). |
| **RISK-10** | A court draft uses the wrong court's rules or format. | Court response types are V1.x (DEF-10), with rules from curated, versioned templates. Court and jurisdiction are in the matter profile (DEC-30). |
| **RISK-11** | Privilege and confidentiality concerns around AI use. The law is unsettled. *United States v. Heppner* (S.D.N.Y. 2026) held that a defendant's own chats with a consumer AI tool were not privileged or work product, while *Warner v. Gilbarco* (E.D. Mich. 2026) protected a pro se litigant's ChatGPT materials as work product. | AI runs only on the lawyer's own computer (DEC-11), so no outside AI service or hosting provider sees client content. Backups that leave the machine are encrypted under keys the lawyer holds, and any backup provider is named on the *Where your data goes* page (DEC-55). LegalLens is used by or at the direction of the lawyer. Privilege legends on working copies are notice only, because labels don't create protection. |
| **RISK-12** | AI logs become an unprotected copy of privileged data. | Give logs the same encryption, access control and retention rules as the documents (DEC-57, DEC-68). |
| **RISK-13** | Client files are lost, including if the lawyer's computer fails or is stolen. | Encrypted backups with a tested restore; export before delete (DEC-61, DEC-34). |
| **RISK-14** | Local models are less capable than the largest hosted models, so answers or drafts are weaker. | Choose the model by test-set score; keep the MVP scope narrow (documents-only answers, response letters first); keep the model swappable (DEC-65, DEC-18). |
| **RISK-15** | The lawyer's computer is too slow for long documents. | Benchmark in Slice 0 against DEC-14; minimum hardware and page limits in the architecture doc (DEF-02); run long jobs in the background (DEC-70). |
| **RISK-16** | A model's license doesn't allow commercial use, or a self-hosted model stops getting security updates. | Check license terms before choosing a model; plan model updates as routine maintenance, each followed by the test set (DEC-64). |
| **RISK-17** | Unauthorized practice of law if non-lawyers use it. | MVP: a single account for the licensed lawyer who owns the workspace, plus in-app disclaimers (SUG-02). If LegalLens is ever offered to other lawyers: a bar-license check at sign-up and terms of service (DEF-26). |
| **RISK-18** | Quality silently drops when a model or prompt changes. | Pin and log versions; the test set gates every release (DEC-64, DEC-68). |
| **RISK-19** | Assuming RAG prevents hallucination. Research found commercial legal AI tools marketed as RAG-based still hallucinated on roughly 17–33% of queries. | Never claim "hallucination-free". Measure accuracy and report it honestly (SUG-04). |
| **RISK-20** | No lawyer reviews the test set, so the release gate measures the wrong things. | Provisional set from public documents with published answers (DEC-20) until OPEN-01 is resolved. |

---

## 7. Where the old sections went

The open questions from the old §13 were answered on 2026-10-05.

| Old item | Answer | Now |
|---|---|---|
| §13 Q1 Where LegalLens runs | The lawyer's own computer | DEC-11 |
| §13 Q2 Practice area and licensing | No real user yet; assume general civil litigation | DEC-19, OPEN-02 |
| §13 Q3 Matters inside the workspace | Agreed | DEC-09 |
| §13 Q4 What "submitting" means | Letters and memos in the MVP; court responses in V1.x | DEC-10, DEF-10 |
| §13 Q5 Documents | Starting size targets; formats as before | DEC-14, DEC-67 |
| §13 Q6 Outputs | .docx only in the MVP; Bluebook still open | DEC-12, DEF-19, OPEN-03 |
| §13 Q7 Retention | Keep until the lawyer deletes | DEC-13 |
| §13 Q8 Lawyer advisor | Not yet | OPEN-01, DEC-20 |
| §13 Q9 Speed | Starting targets, confirmed in Slice 0 | DEC-14 |
| §13 Q10 Hardware budget | About $0–5k, the lawyer's own computer | DEC-11 |
| §13 Q11 Later scope | Assumed: English only; teams and integrations later | DEC-04, DEF-21, DEF-29, DEF-31 |
| §3 Recommendations | React + TS accepted; thin slices accepted; separate AI steps suggested; one model interface decided | DEC-16, DEC-17, SUG-01, DEC-18 |
| §14 Draft BRD outline | Superseded by the BRD (feature-first structure) | — |

---

## 8. Glossary

| Term | Meaning |
|---|---|
| **Matter** | A client case or deal. The unit lawyers use to organize and bill work. |
| **RAG** | Retrieval-augmented generation: find the relevant passages first, then have the AI answer using only them. |
| **Grounded answer** | An answer where every claim is supported by a retrieved source passage. |
| **Self-hosted (local) model** | An AI model that runs on infrastructure you control, so data sent to it never leaves that infrastructure. |
| **Embeddings** | Numeric representations of text used to find relevant passages. Creating them is also an AI step, so it must run locally too. |
| **Pinpoint citation** | A reference to the exact page, paragraph or line, not just the document. |
| **Citator** | A service such as KeyCite or Shepard's that shows whether a case has been reversed, overruled or questioned, i.e. whether it is still "good law". |
| **Demand letter** | A letter, often from the other side's lawyer, demanding payment or action and usually setting a deadline. |
| **Discovery** | The pre-trial process where each side requests documents and answers from the other. |
| **Metadata** | Hidden information inside a file, such as author, edit history, tracked changes and comments. |
| **IRAC / CREAC** | Ways to structure legal analysis: Issue-Rule-Application-Conclusion / Conclusion-Rule-Explanation-Application-Conclusion. |
| **Ethical wall** | A block that stops specific people in a firm from seeing specific matters, usually because of a conflict of interest. |
| **Work product** | Documents prepared in anticipation of litigation or for trial, by or for a party or its representative (including its lawyer). Protection is qualified and can be overcome by substantial need, but a lawyer's mental impressions and legal theories are strongly protected (Fed. R. Civ. P. 26(b)(3); states have their own versions). |
| **Golden set** | A fixed set of test questions with known correct answers, used to measure quality after every change. |
| **Prompt injection** | Hidden instructions inside content (e.g. an uploaded document) that try to hijack the AI. |

---

## 9. Background reading

- [ABA Formal Opinion 512: Generative Artificial Intelligence Tools (July 2024)](https://www.americanbar.org/content/dam/aba/administrative/professional_responsibility/ethics-opinions/aba-formal-opinion-512.pdf): how lawyers' duties of competence, confidentiality, communication, meritorious claims and candor toward the court, supervision, and fees apply to AI.
- [Florida Bar Ethics Opinion 24-1 (Jan 2024)](https://www.lawnext.com/wp-content/uploads/2024/01/FL-Bar-Ethics-Op-24-1.pdf): an example of state-level AI guidance, including informed consent before sharing confidential information with third-party AI.
- [ABA Formal Opinion 06-442](https://www.americanbar.org/content/dam/aba/administrative/professional_responsibility/ethics-opinions/06-442.pdf): reviewing and using metadata in documents received from the other side. Several states take a stricter view.
- *Mata v. Avianca* (S.D.N.Y. 2023): lawyers were sanctioned $5,000 for filing case citations made up by ChatGPT.
- [*Wadsworth v. Walmart* (D. Wyo. 2025)](https://news.bloomberglaw.com/litigation/morgan-morgan-lawyers-fined-for-hallucinated-ai-citations): 8 of 9 cited cases did not exist. They came from the firm's own in-house AI tool.
- [*United States v. Heppner* (S.D.N.Y. 2026)](https://harvardlawreview.org/blog/2026/03/united-states-v-heppner/) and [*Warner v. Gilbarco* (E.D. Mich. 2026)](https://perkinscoie.com/insights/update/heppner-and-gilbarco-courts-apply-privilege-and-work-product-protection-generative): two decisions issued on the same day that reached different results on AI and privilege/work product.
- [Magesh et al., "Hallucination-Free? Assessing the Reliability of Leading AI Legal Research Tools" (Stanford RegLab/HAI, 2024)](https://arxiv.org/abs/2405.20362).
- [OWASP Top 10 for LLM Applications](https://owasp.org/www-project-top-10-for-large-language-model-applications/): prompt injection is risk #1.
