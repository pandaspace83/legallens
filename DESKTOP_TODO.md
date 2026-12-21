# LegalLens desktop mode: step by step

> **Status:** Approved 2026-12-18. DT-0 to DT-6 done; the two native dialogs still need a try by hand (test checklist, section J).
> DT-7 is for later.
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

Opus for DT-1.4, DT-2.2, DT-3.1, DT-3.2 and DT-6.3. Sonnet for the rest.
