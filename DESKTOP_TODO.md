# LegalLens desktop mode: step by step

> **Status:** Approved 2026-12-18. DT-0 to DT-6.5 done; the two native dialogs still need a try by hand (test
> checklist, section J). DT-6.6 is built and waits on its hand test (TC-48). DT-6.7 part A is built; part B is not
> (the trial did not support it). DT-7 is for later.
> IDs: `DT-<phase>.<n>`. Decisions: DEC-108 (one codebase, a mode switch), DEC-109 (Mac app, own window), DEC-110 (one
> document folder), DEC-111 (local search models), DEC-112 (document text stays on the Mac), DEC-113 to DEC-115 (the DT-0 choices) in [IDEAS.md](IDEAS.md).

## What it is

LegalLens as a Mac app in its own window. It takes in documents from one folder, answers from them with local models,
and can ask Claude general questions that carry no document text. The iPhone and cloud plans keep working from the same
code, with desktop mode off.

| | Today (web, iPhone, cloud) | Desktop mode |
|---|---|---|
| Opens in | A browser, or the iPhone app | Its own window on the Mac |
| Documents come from | The Upload button | One folder |
| Answers, summaries, drafts | Ollama, or Claude when switched on | Ollama only |
| Claude | Off, or reads passages | General questions only, as typed |
| Search, OCR, malware scan | Local | Local, unchanged |

## How we work

- One step at a time, each on its own branch with the fast suite green. With desktop mode off, every existing test
  passes unchanged; that is the proof that the other versions are left as they are.
- A step that calls Claude states its cost first and waits for a yes (DEC-96, DEC-103).
- Synthetic documents only until DT-6 is done.

## DT-0: Confirm the choices (nothing is built)

- [x] **DT-0.1 The window: `pywebview`.** One new Python dependency (BSD license) that shows the existing app in a
      native Mac window. Chosen over Electron or Tauri, which add a second toolchain, and over a Swift shell, which
      would have to start and stop the Python backend itself.
- [x] **DT-0.2 The folder: `~/LegalLens Documents`,** changeable in Settings. Desktop, Documents and iCloud folders are
      refused, because they can sync to a cloud drive (the same rule as the database, DEC-08).
- [x] **DT-0.3 Adding is a choice, not automatic.** The app lists what is in the folder; the lawyer picks files, the
      matter, and whether each came from the client or the other side (DEC-59). Automatic intake would have to guess both.
- [x] **DT-0.4 General questions are a separate mode, never automatic.** The lawyer picks *General* in the prompt bar.
      *Auto* never routes to Claude, so a question about a document can't reach it by mistake.
- [x] **DT-0.5 Two model downloads, about 6.7 GB.** Ask uses `qwen2.5:7b-instruct` (about 4.7 GB) and
      `llama3.2:3b` (about 2 GB). Neither is on this Mac now; only the 14B is.

## DT-1: The switch

- [x] **DT-1.1 Tag `main`** before any change, so there is a fixed point to return to.
      *Done: tag `pre-desktop-mode`.*
- [x] **DT-1.2 `LEGALLENS_APP_MODE` = `web` (default) or `desktop`.** The frontend learns the mode from `/me`. *Check:*
      the full fast suite passes with no test edited.
- [x] **DT-1.3 Desktop mode keeps its own data folder,** so today's database is untouched. It reuses the search models
      already downloaded (4.9 GB).
      *Done: the folder is `LegalLens-desktop`. The Claude spend ledger is shared too, so the $5 stays one total.*
- [x] **DT-1.4 Unsafe settings stop the app from starting** in desktop mode: an address other than 127.0.0.1,
      `llm_provider=claude` (which would send passages), cross-origin access, dev sign-in, no malware scanner, or a
      local model address that isn't this Mac. Requests under another host name are refused. *Check:* one test each.
      *Done: `startup.py`; the model gateway refuses Claude too, for commands that never start the app. Also fixed, in
      every mode: a web proxy set on the computer would have received the text meant for Ollama, and an address such as
      `127.0.0.1.evil.example` counted as local.*

## DT-2: The document folder

- [x] **DT-2.1 Backend:** list the folder, and add a chosen file through the existing `accept_file` path, so the type
      check, size limits, duplicate check and malware scan all still apply.
- [x] **DT-2.2 Nothing outside the folder is readable.** Paths are resolved and checked; links that point outside,
      hidden files and anything that isn't a regular file are refused. The upload route answers 403 in desktop mode.
      *Check:* tests for `../`, absolute paths, a link to a file outside, a link to a folder outside, and a file swapped
      for a link between listing and reading.
      *Done: `services/folder.py`. Hidden files, hard links and disks mounted inside the folder are refused too.
      Subfolders are read, up to 8 deep. Start-up refuses a folder in Desktop, Documents, iCloud or another cloud drive.
      The folder is set with `LEGALLENS_DOCUMENTS_DIR` until DT-4.5.*
- [x] **DT-2.3 Frontend:** an *Add from folder* dialog replaces the upload dialog. All seven places that open it today
      go through one store, so they change together.
      *Done: the same dialog lists the folder in desktop mode. Dropped files aren't added, and the dialog says so.*
- [x] **DT-2.4 Honest deletion.** Deleting a document removes LegalLens's copy and everything made from it (DEC-58), but
      the lawyer's original stays in the folder. The dialog says so and offers to show it in Finder.
      *Done: it opens the folder, not the single file (`POST /document-folder/show` takes no input). The bulk delete and
      matter delete dialogs say originals stay, too.*

**Limit to know about:** LegalLens enforces this rule itself; macOS does not. The app's code never opens documents from
elsewhere, but the process still has the Mac user's own permissions. An OS-level sandbox is DT-7.3.

## DT-3: General questions to Claude

- [x] **DT-3.1 A separate path that can't carry document text.** Its one function takes the typed question and nothing
      else: no passages, history, file names or matter details. `get_llm` always returns the local model in desktop
      mode. The spend guard covers this path too.
      *Done: `models/general.py`, `orchestrator/general.py`. The server refuses a general question in the web app, without
      a key, or before the lawyer agrees. It goes straight to api.anthropic.com: a proxy, another address set on the Mac
      or a redirect is ignored. Also fixed, in every mode: an answer stopped or cut off midway was missing from the spend
      total, and is now counted at the most it could have cost.*
- [x] **DT-3.2 The proof.** Put marker words in test documents, run every feature, record everything sent toward
      Anthropic, and fail if a marker, file name or matter name appears. *Check:* the test also fails when a leak is
      added on purpose.
      *Done: `tests/security/test_desktop_outbound.py`. Beyond the markers, each request must equal the fixed
      instruction plus the question. It runs the whole app against a local model server that does receive the documents,
      so it can't pass by doing nothing. Three leaks on purpose are caught.*
- [x] **DT-3.3 *General* mode in the prompt bar.** Off until an API key is set. It shows "This question is sent to
      Anthropic exactly as you typed it. Leave out client names and details."
      *Done: choosing it the first time asks for the lawyer's agreement. Only the prompt bar can send one: "Ask again" and
      the suggested questions stay local while General is selected. It works with the local engine down.*
- [x] **DT-3.4 The answer is marked** "General answer from Claude, not from your documents". It has no citations, is
      never used as a source for an answer, summary or draft, and any case or statute it names is flagged as unchecked.
      *Done: the label also goes with a copied answer and into the matter export. Also fixed, in every mode: on the real
      server a new answer stayed blank until it was finished, and an error lost its reason.*
- [x] **DT-3.5 One real question** on Haiku, after a yes to the stated cost. *Check:* the recorded cost matches the
      console.
      *Asked 2026-12-18, 22:36 UTC: 338 tokens in, 544 out, recorded at $0.000306, done in 3 seconds. Eleven minutes later
      the console showed no usage yet. Confirmed by the owner 2026-12-19: the account's usage shows $0.0003.*

## DT-4: The window

- [x] **DT-4.1 `legallens desktop`** starts the server and worker on a free local port, opens the window, and stops both
      when it closes. A second launch brings the first window forward, because SQLite allows one writer.
      *Done: `desktop/`. The window shows LegalLens and refuses every other address, keeps cookies and cached pages in
      memory only, and gives the page no way into Python. Apple's Writing Tools are off in it, because they can send
      selected text to Apple. The worker is a process of its own: as part of the window's, it froze every screen for
      seconds while a document was read. It ends with the window, even if the window crashes, and a job it was doing
      starts again at the next launch. After a minute without work it is replaced, to give back over 3 GB of memory.
      The first-run guide shows again after each launch, because the window remembers nothing.*
- [x] **DT-4.2 Word export** opens the Mac's Save dialog (browser-style downloads don't work in this window by default).
      *Done: `POST /exports/save`, for all three exports. The app says "exported" only if the file was saved.*
- [x] **DT-4.3 Start-up checks in plain words:** Ollama not running, a model missing, ClamAV stopped, or the database
      needing an update, each with what to do. ClamAV is stopped on this Mac today, and documents are refused without it.
      *Done: `desktop/checks.py`, shown before the window. It also catches a missing account, screens that aren't built
      and missing search models. A new database is made by itself; an old one is never changed without asking.*
- [x] **DT-4.4 `LegalLens.app`** to double-click, with the icon, for this Mac. *Check:* the window opens, shows a PDF
      with a highlighted citation, and prints nothing to a terminal.
      *Done: `scripts/build_mac_app.sh` puts it in `~/Applications`. It runs the code in this folder, so it has to be
      built again only if the folder moves or Python is updated. Messages go to `logs/desktop.log` in the data folder. It
      reads the Claude key from the Keychain, because an app opened from Finder has no shell to export it from.*
- [x] **DT-4.5 Choose the folder in Settings** (DEC-114), with the Mac's own folder picker, which needs the window. The
      same location rules apply.
      *Done: `POST /document-folder/choose`. The page never names a path. If the chosen folder goes missing, the app still
      opens, so another can be chosen. A folder set with `LEGALLENS_DOCUMENTS_DIR` can't be changed in Settings.*
- [x] **DT-4.6 A faster first question.** The first question after opening took about 19 s before the local model
      started writing, because the search models loaded then.
      *Done: `models/warmup.py`. They load in the background from sign-in. It costs about 4.6 GB of memory from then on.
      Load-tested on the 16 GB Mac with the real local models and synthetic documents: a question asked while the 14B
      model was summarizing completed (45 s, cited), no health check failed, and nothing was logged as an error.
      Memory is tight at that point (5% free, swap up to about 11 GB), so other heavy apps will feel slow. The draft
      in that test needed no model call, so drafting with the 14B model was not load-tested.*

## DT-5: Words on screen

- [x] **DT-5.1** "Where your data goes", the agreement screen, the local-only badge and the first-run guide describe
      desktop mode correctly. The agreement wording gets a new version (DEC-105).
      *Done: also the sign-in page, "About", and the "upload" wording. The badge and "Where your data goes" now say
      when the data isn't encrypted yet, and that backups can't be made until it is; before, they said it was always
      encrypted. The desktop agreement's own wording (DT-3.3) didn't change, so it keeps its version.*

## DT-6: Before the first personal document

- [x] **DT-6.1** Real sign-in, database and file encryption on, and a backup restored successfully.
      *Built and rehearsed on a throwaway install: encrypted from the start (DEC-117), and backups now carry what sign-in
      needs after a restore. On the owner's install (2026-12-19): encrypted, real sign-in set up, a backup made and
      restore-tested. The owner signed in the same day and saw the badge say the data is encrypted.*
- [x] **DT-6.2** Golden sets on the local models in desktop mode, no lower than `golden_baseline.json`.
      *Run 2026-12-19 on the 7B answer model: 27/27 correct, right document and verified, 10/10 "not found", nothing
      invented; the gate passed. The test uses the web app's settings; desktop mode uses the same models and search.*
- [x] **DT-6.3** A security and privacy review (Opus), including `docs/ENGINEERING_REVIEW.md` from the engineering
      checklist.
      *Done 2026-12-19: seven findings fixed, one high one open (DT-6.5). Until it is built, only the owner's own
      documents.*
- [x] **DT-6.4** Amend DEC-73 and DEC-95 to say which real documents desktop mode may hold.
      *DEC-119 (2026-12-19): the owner's own matters, including the other side's letters; web and cloud unchanged.*
- [x] **DT-6.5 Read documents in a sandbox** that fails closed: the gap named in the engineering review.
      *Built 2026-12-19 (DEC-118), with the plan's recommendations: the Mac app only, one reader per document. Output is
      identical to reading without the sandbox on every sample; each document takes about 10 seconds longer (Docling
      loads each time); the reader peaked at 1.6 GB. The plan is kept below.*

- [ ] **DT-6.6 The Mac app updates its own database** (DEC-120). Found on 2026-12-21: a release that adds a database
      change stopped the app with "run this in Terminal". Now the start-up alert has an **Update Now** button. It makes
      a safety copy in `~/LegalLens Backups`, restores it into a throwaway folder to prove it works, updates, checks the
      version, and puts the old database back if anything fails. A database from a newer version is never touched.
      *Built and tested with a real encrypted database one version behind (backend/tests/desktop/test_update.py).
      Reviewed on Opus the same day: the restore test now runs in the app's own temporary folder (it writes the key
      there), a half-written copy is removed, an untested one is renamed `.unverified`, and the alert says not to quit.
      Still to do: rehearse in the window on a throwaway install (TC-48); a progress window (later).*
- [ ] **DT-6.7 Ask finds answers worded differently from the document.** Found on 2026-12-21: on the owner's own
      insurance policy, "What are the key dates and deadlines in the document?" said "Not found". Plan below, approved
      2026-12-22. **Part A built (2026-12-23); part B not built, see "What the trial found".**

### DT-6.7: the plan

**What we found (2026-12-22).** A made-up homeowners policy on a throwaway install, read by Docling and answered by
the local models (no Claude). The owner's document was not opened.

| Question | Top score | Result |
|---|---|---|
| What are the key dates and deadlines in the document? | 0.043 | Not found |
| What are the key dates and deadlines in this policy? | 0.317 | Found: all 10 dates, every citation verified |
| When does the policy period start and end? | 0.310 | Found |
| When is the premium due? | 0.468 | Found |
| What is the deadline to report a claim? | 0.041 | Not found; the policy says "notice of the loss" |
| How long do I have to sue the insurer? | 0.027 | Not found; it says "no action can be brought against us" |

The gate answers only when the reranker scores the best passage at 0.30 or more, or at 0.05 with a strong keyword
match. For both questions about claims, search put the right passage first, and the score was too low for the gate.
There are three causes:

- "the document" is read as part of what to look for, and no passage talks about a document.
- Everyday words score low against the policy's legal words.
- The rewrite step runs only for follow-up questions, so nothing rephrased these.

The gate was tuned on one contract ([GATE_BENCHMARK.md](GATE_BENCHMARK.md)). There, answerable questions scored 0.070
to 0.990 and unanswerable ones scored at most 0.163.

**Goal.** Questions like the three "Not found" ones above are answered with verified citations, and no question that
should be "Not found" starts being answered.

**Shape.** Two changes to Ask, shared by the web app and the Mac app (both orchestrators use the same `_retrieve`).
The 0.30 threshold stays.

- **A. Leave out words about the document itself when searching.** Phrases such as "in the document", "in this file",
  "in the attachment" and "according to the document" are taken out of the text used to search, rerank and gate.
  Nothing else is removed, so "Which document mentions the deposit?", "this policy" and "the agreement" are kept. The
  answer model still reads the question as typed. The trial decides one more thing. When exactly one document is in
  scope, its name may work better than removing the phrase: "in the specimen policy" instead of "in the document".
- **B. A second try with rewordings, only after the gate says no.** The local model writes up to three rewordings in
  the words a legal document would use ("notice of loss", "action against the insurer"). Each is searched and reranked
  as today. The best score decides the gate, and that rewording's passages go to the answer model with the lawyer's own
  question. Questions that pass the gate today never take this path, so their answers can't change. Only near-misses and
  true "Not found" questions wait longer, about 3 to 5 seconds.
  - A rewording that adds a number, date, amount or name the question doesn't have is dropped. That way a guessed answer
    is never searched as if it were a fact.
  - The rewordings are kept in the trace's `sub_queries`. That field already exists, so no migration is needed. They are
    never logged (DEC-68).
  - A new setting, `LEGALLENS_ASK_REWORDINGS`: 3 by default, 0 turns the second try off. The stub orchestrator uses no
    model and stays as it is.
  - **Mac app:** the rewordings come from Ollama, never from Claude, and `tests/security/test_desktop_outbound.py` must
    stay green. **Web app with Claude on:** the question alone goes to Claude for rewording, about $0.0002 a time,
    under the $5 cap.

| Step | What | Done when |
|---|---|---|
| 6.7.1 | **Trial first.** A scratch script on a throwaway install, with the made-up policy and the Smith samples. Local models only, no code change | Reranker scores for each of the six questions above and the 10 unanswerable golden questions, in four forms: without the document words, with the document's name, with hand-written legal rewordings, and with the model's own rewordings. Time per rewording on the 3B model and on the 7B model |
| 6.7.2 | The made-up policy goes into `samples/generate.py`, made in code like the other samples, so no document file enters Git. It gets its own golden set, `tests/slow/test_golden_policy.py`, which writes `GOLDEN_POLICY.md`. It reads the policy with Docling, as the Mac app does; the Smith golden set uses the fast converter | About 12 questions with an answer: the six above, plus more in everyday wording. About 6 that must stay "Not found", such as the flood deductible, the insurance agent, the owner's car, or arbitration. The policy sits in a matter of its own |
| 6.7.3 | A: the search text, in `search/`, with unit tests | Only the listed phrases are removed. Document names, clause numbers and quoted text are kept |
| 6.7.4 | B: the rewordings, the guard, the second try and the setting. `PROMPT_VERSION` becomes `ask-local-2` | Tests with a fake model show four things. The second try comes only after a "no". The best score decides. The guard drops added numbers and names. A model failure, or the setting at 0, behaves as today |
| 6.7.5 | The checks below, then a hand test in the Mac app with the made-up policy | Every pass mark below is met |

If the trial confirms the plan, the build goes ahead. If it doesn't, stop and decide again (see below).

**Pass marks.** Each one is measured, none assumed.

- `GOLDEN_SET.md`: no drop from `golden_baseline.json`. That means 27/27 correct, cited and verified, 10/10 "Not found"
  and nothing invented. `scripts/release_gate.sh` passes.
- `GOLDEN_POLICY.md`: the six questions above are answered with verified citations. Every "Not found" question stays
  "Not found", and nothing is invented.
- `GATE_BENCHMARK.md`, rerun with the second try: the highest score for a question with no answer stays well under 0.30.
  Today it is 0.163.
- `GOLDEN_REAL_IOWA.md` and `GOLDEN_REAL.md`: no drop.
- The average time per golden question rises by 5 seconds at most. Today it is 22.5 s; the new time is written down.

**Risks.**

- **More answers can mean more wrong answers.** A rewording can lift a question that should be "Not found" over the
  gate. Four things guard against that:
  - the guard on rewordings;
  - the "Not found" questions in both golden sets;
  - the answer model's own "Not found";
  - the check that every quote appears word for word in the passage.

  If the trial shows rewordings lifting those questions near 0.30, stop.
- **Speed and memory.** This Mac has 16 GB and was already swapping. Loading the 3B model alongside the 7B can push
  one of them out of memory. The trial times both. The 7B, which is already loaded to write the answer, may be the
  better choice.
- **A small model knows only common legal words.** Rewordings help only where the document uses common legal terms.
  "Key dates in the whole policy" is better served by reading the whole document (C, below).
- **Still few test documents:** one contract and one made-up policy.

**If rewordings don't lift the scores.** Stop and choose. One fallback covers a top score between 0.05 and 0.30:
let the answer model read the passages, and trust it when it says "Not found". That model reads the whole passage, so
it may do better than rewordings. But every such question then costs a full answer run of about 20 seconds.

**What the trial found (2026-12-22, `scratchpad` script, local models only).**

- **A needs a word that matches the text, not just a removed phrase.** Taking out "in the document" left the score at
  0.040. Saying "in the policy" gave 0.334, over the 0.30 gate.
- **B did not work with the small local models.** The 3B model lifted 2 of 7 weak questions and the 7B model 1 of 7;
  neither wrote the policy's own words ("notice of the loss", "action against us"). The 3B model also lifted a
  question that must stay "Not found" ("Is my car covered under this policy?") to 0.905. Hand-written legal wordings
  scored 0.94 to 0.99, so rewording could work with a better source. B is not built.
- **The owner's choice (2026-12-23):** build A only, and the system finds the kind itself; the lawyer never says what
  kind of document it is.

**What was built (A).** `search/doc_kind.py` reads each document's kind from its file name, then its first 400
characters (policy, agreement, lease, invoice, email, and so on). When every document in scope has the same kind,
"the document" or "this file" is searched, reranked and gated as "the policy" (or that kind). Mixed or unknown kinds,
and plural "documents", are left alone. The answer model and the saved question keep the lawyer's own words; the trace
records both in `sub_queries`. The made-up policy is generated in code (`samples/generate.py`), with its own golden set
(`tests/slow/test_golden_policy.py`, writes `GOLDEN_POLICY.md`). Results are in the build-history row for 23 Dec.

**Result.** `GOLDEN_POLICY.md` (Docling, 7B answer model): the 5 required questions answered with verified
citations, 6 of 6 "Not found" kept, 0 invented. The Smith golden set is unchanged: 27 of 27, 10 of 10, 0 invented, and
`scripts/release_gate.py` passes.

**Still open: five known gaps, written down in `GOLDEN_POLICY.md`.** Two causes, neither touched by A.
- Everyday wording that shares no words with the policy: "report a claim" (0.041), "sue the insurer" (0.027), "extra
  time if I pay late" (0.009).
- Short table cells that the reranker ranks first but scores under the 0.30 gate: "How much is the deductible?" scores
  0.23, and "important dates in this file" 0.09. A plain question the document answers is refused.

Next options, each needing its own trial and go-ahead: let the answer model read the top passages when the score is
between about 0.02 and 0.30 and trust its own "Not found" (risk: invented answers; the two golden sets would judge it),
or Claude-written rewordings in General mode only (the question would leave the Mac, so it is a decision for the owner).

**Later (C, not in this step).** Treat "key dates and deadlines" as a whole-document task: read every passage of a
short document, or add a "Key dates" section to summaries.

### DT-6.5: the plan

**Goal.** A file that breaks a parser gets nothing: no network, none of the owner's files, no database, no key.

**Shape.** A new *reader* process, one per document, under macOS's sandbox (`sandbox-exec`). The worker gives it a
plain copy of the one document in an empty work folder. It returns text blocks, page facts, the hidden-content report
and email attachments as data. The worker, which never parses the file, does the embedding and the database writes.

| Step | What | Done when |
|---|---|---|
| 6.5.1 | **Trial first.** A deny-everything-by-default profile under which Docling and Tesseract still work | A scanned and a text PDF, a Word file and an email are read inside it; time per document measured |
| 6.5.2 | Put all reading behind one call, `read(file) -> data`, with no database or settings secrets | Same output as today on the samples |
| 6.5.3 | The reader and its limits: no network; no Keychain; reads only Python, libraries, models and its work copy; writes only there; limits on time, memory and output size | No sandbox, or a broken limit, means the document fails with a reason; it is never read outside |
| 6.5.4 | Move the two reads that happen on arrival (PDF page count, Word file check) out of the app's process | No parser is imported by the server |
| 6.5.5 | Hostile probes as tests: network, the home folder, the database, the Keychain, writing outside, endless loop, huge output | Every probe fails inside the reader |
| 6.5.6 | Golden sets and a load check with Docling | No score drops; the slowdown is written down and accepted |

**Known from a first trial (2026-12-19).** `sandbox-exec` works on this Mac and blocks network and file access. A
profile that only denies some things still let a process look up the database key in the Keychain, hence deny by
default and its own probe.

**Risks.** Apple marks `sandbox-exec` as deprecated; it still works and other software relies on it, but a macOS
update could break it, and then reading stops (fail closed) until it is fixed. Docling may need more access than a
strict profile allows: if 6.5.1 cannot get it to work, stop and decide again. macOS does not enforce a memory limit
reliably, so the worker watches the reader's memory and ends it. Loading Docling for each document adds seconds.

**Choices for the owner.** (a) Mac app only *(recommended: the web app's Docker image would use a container instead,
with the Azure work)*, or the local web app too. (b) One reader per document *(recommended: nothing carries over)*, or
one kept running, which is faster.

## DT-7: Later, only if wanted

*Packaging (owner, 2026-12-19): once development and testing are done and the app is ready to deploy, decide together
how to package it and write out every step (DT-7.1 to DT-7.3).*

- [ ] **DT-7.1 Another Mac.** Needs Apple silicon, Ollama, ClamAV and about 20 GB for the models and libraries.
- [ ] **DT-7.2 A signed installer,** so another Mac opens it without a security warning. Needs the Apple Developer
      Program ($99 a year, DEC-98).
- [ ] **DT-7.3 The macOS sandbox,** so the system also enforces the one-folder rule.

## Risks

- **Speed.** A 10-page summary took about 11 minutes on the 14B model, and this Mac has 16 GB of memory. If that is too
  slow, use the 7B for short summaries too and let the golden set judge the quality.
- **Typed details.** LegalLens can keep documents from Claude, but not what a lawyer types into a general question. It
  warns; it can't reliably detect client details.
- **General answers can be wrong.** Claude may name a case that doesn't exist, hence DT-3.4. The first real answer
  (DT-3.5) was right about written contracts in Iowa (ten years) but gave sales of goods the usual four-year limit.
  Iowa's § 554.2725 sets no period and points to chapter 614. The statute was real; what Claude said about it was not.

## Which model for which step

Opus for DT-1.4, DT-2.2, DT-3.1, DT-3.2, DT-6.3 and the DT-6.7 plan. Sonnet for the rest, including the DT-6.7
trial and build.
