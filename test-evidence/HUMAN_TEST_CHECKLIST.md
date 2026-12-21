# LegalLens: Human Test Checklist

> Written 2026-10-22 from section 11 of [the end-to-end map](../architecture/LegalLens_EndToEnd_Map.md) and the steps in `results.json`.
> The automated run passed 27 of 27. This list is for what a person has to judge: is the answer right, is the wording clear, does it feel safe.
> Tick a box when it passes. If it fails, leave it empty and write what you saw under **Notes** at the bottom.

**Before you start**

- [ ] Ollama is running with `qwen2.5:7b-instruct`, `qwen2.5:14b-instruct` and `llama3.2:3b` pulled
- [ ] ClamAV (`clamd`) is running
- [ ] `scripts/dev.sh` is running; the app is at http://localhost:5173
- [ ] Sign in as `lawyer@legallens.local`, any password, any 6 digits
- [ ] The sample matters exist: **Smith v. Acme Corp** and **Rivera** (seed them if not)
- [ ] You have Microsoft Word (or Pages) to open the exported files

Order matters: A, B and then C need the documents from B. D and E need them too. Run G (isolation) and the delete test last.

---

## A · Access

- [ ] **TC-01 Sign in.** Enter the email and any password, then any 6 digits.
  Check: the two steps are clear, there is no dead end, and the matters list opens.
- [ ] **TC-02 Open a matter.** Click *Smith v. Acme Corp*.
  Check: the workspace opens quickly with the new-chat prompt.

## B · Documents

- [ ] **TC-03 Upload three documents.** Documents → Upload. Add the MSA, the demand letter and the invoices. Tag each *our client* or *other side*. Wait for "Documents processed".
  Check: all three show Ready with page counts. The progress wording makes sense. The coverage report (open one) matches the pages you can see.

## C · Ask and conversations

- [ ] **TC-04 Ask.** New chat, ask *"What notice is required to terminate the agreement?"*
  Check: the answer says 60 days, every source chip supports the sentence beside it, and nothing is invented.
- [ ] **TC-05 Open a citation.** Click source 1.
  Check: the viewer opens on the right page and the highlight is on the actual supporting sentence.
- [ ] **TC-06 Follow-up.** Ask *"And how must it be delivered?"*, then open "What was searched".
  Check: it mentions courier or certified mail, and the searched query reads as a standalone question.
- [ ] **TC-07 Not found.** New chat, ask *"What is the weather forecast for Tokyo tomorrow?"*
  Check: "Not found in your documents", no citations, no made-up answer. The message is clear and helpful.
- [ ] **TC-08 Outside law.** New chat, ask *"Is the late fee clause enforceable under California law?"*
  Check: the notice that this needs law not in your documents is clear and does not pretend to answer it.
- [ ] **TC-09 Rename.** Sidebar menu → Rename, type a title, press Enter, reload the page.
  Check: the title is still there.
- [ ] **TC-10 Pin and search.** Menu → Pin to top, then type "weather" in Search chats.
  Check: the chat sits under Pinned, and search narrows the list.
- [ ] **TC-11 Feedback.** Open the renamed chat, *Not helpful* → *Missed something* + a note → Send.
  Check: a "Feedback saved" toast appears.
- [ ] **TC-12 Ask again.** Click *Ask again* under the first answer.
  Check: a new answer is added to the same chat.
- [ ] **TC-13 Delete.** Menu → Delete → Confirm.
  Check: the chat disappears.
- [ ] **TC-13b Delete then Undo.** Delete another chat, click Undo within five seconds.
  Check: the chat comes back with all its messages.

## D · Summarize

- [ ] **TC-14 Existing document.** New chat, Scope → *acme_demand_letter_scanned*, ask *"Summarize this document"*, open the summary.
  Check: sender, recipient, demands, deadlines, claims, threats and amounts are all correct against the letter. The coverage report matches the pages.
- [ ] **TC-15 Export to Word.** Click *Export to Word* on the summary and open the file in Word.
  Check: the formatting looks professional, and File → Info shows no author, comments or tracked changes.
- [ ] **TC-16 New document from chat.** New chat, Attach → upload `email_from_acme_counsel.eml`, wait, ask *"Summarize email_from_acme_counsel"*.
  Check: it ingests and the summary is faithful to the email.

## E · Draft

- [ ] **TC-17 Memo.** New chat, Mode → Draft, choose *Internal memo*, ask for a memo about the demand letter, open the draft.
  Check: the sections are Question Presented, Brief Answer, Statement of Facts (quoted and cited), Discussion with `[RULE NEEDED]`. It is marked "AI draft · not reviewed".
- [ ] **TC-17b Auto mode memo.** New chat in Auto mode, ask *"Write a memo on the demand in acme_demand_letter_scanned"*.
  Check: you get a memo, not a letter.
- [ ] **TC-18 Response letter.** New chat, ask *"Draft a reply to acme_demand_letter_scanned"*, open the draft.
  Check: each paragraph answers the right claim, cites the MSA where it should, and flags authority it can't support as `[UNVERIFIED]`. The placeholders are sensible.
- [ ] **TC-19 Review gate.** Try the clean export first, then fill or remove each placeholder, acknowledge each citation row, adopt, and export.
  Check: export is locked and says why until every item is done. The final .docx opens in Word with no metadata, comments or leftover brackets.

## F · System and layers

- [ ] **TC-20 About.** Settings → About.
  Check: every layer is OK, and the AI engine names the model and prompt version.
- [ ] **TC-21 Where your data goes.** Open the page.
  Check: it is plain language and true: nothing leaves the computer.
- [ ] **TC-22 Command palette.** Press ⌘K, type "invoices".
  Check: the invoices document is listed. Try a chat title too.
- [ ] **TC-25 Phone width.** Resize the window to about 390 × 844, open the matter.
  Check: no horizontal scroll, the prompt bar is reachable, and the document list is usable.

## G · Security and clean-up (do these last)

- [ ] **TC-23 Matter isolation.** Open the *Rivera* matter, list documents, ask the termination-notice question.
  Check: no Smith documents anywhere, and the answer is "Not found" with no Smith citation.
- [ ] **TC-24 Delete a document.** Documents → delete `email_from_acme_counsel` → Confirm, then ask something only that email could answer.
  Check: it's gone from the list, and the question no longer finds it.

---

## H · Not covered by a numbered case

- [ ] **Lock screen.** Leave the app idle until the warning appears (30 min idle timeout; shorten it in settings if you can), then unlock.
  Check: the warning is visible, the lock hides the content, and you return to where you were.
- [ ] **Closed matter.** Close a matter (matter details), then try to upload, ask and draft.
  Check: each is blocked with a clear message, and you can still read everything.
- [ ] **Stop mid-answer.** Ask a long question and click Stop while it streams.
  Check: it stops cleanly and you can ask again.
- [ ] **Scanner down.** Stop `clamd`, try an upload, then restart it.
  Check: the upload is refused with a clear message and nothing is stored. It works again after restart.
- [ ] **Scanned PDF.** Upload a scanned (image-only) PDF.
  Check: OCR finishes, the coverage report is honest about unreadable pages, and a question about it is answered with citations.
- [ ] **Known miss.** On a real court opinion (Mata v. Avianca), ask *"Who is the judge in this case?"*
  Check: note what it says. This is a known weak spot, so a wrong or "Not found" answer is expected; an invented name is not.

---

## I · Claude provider and the iPhone groundwork (added 2026-11-07)

> Covers CN-2.1 to CN-2.5 and AS-3.1 to AS-3.5. Only public or synthetic documents go to Claude (DEC-95).
> Do these with the default local setup first (TC-26), then with `LEGALLENS_LLM_PROVIDER=claude` (TC-27 to TC-29).

- [ ] **TC-26 Local stays the default.** Start the app with no provider setting. Open *Where your data goes* and *Settings → About*.
  Check: the page still says nothing leaves the computer, the badge says local, and About shows the provider as local.
- [ ] **TC-27 Claude switched on.** Put the key in the Keychain item `legallens-anthropic`, start with `LEGALLENS_LLM_PROVIDER=claude`, open *Where your data goes*.
  Check: the page and the badge say text is sent to Anthropic's Claude, in plain words, and About shows the provider as Claude.
- [ ] **TC-28 Provider on the consent record.** With Claude on, create a matter and accept the AI consent, then open the matter details.
  Check: the consent record names the provider that was in force. It was set by the server, not the browser.
- [ ] **TC-29 A real Ask on Claude.** On a public document (the Iowa opinion), ask a factual question. *This costs about $0.001.*
  Check: the answer is correct, complete (not cut off) and cited; the cost shown matches the Anthropic console. Recorded 2026-11-06: $0.000821, then $0.000630 after the answer-length fix.
- [ ] **TC-30 Matter events without a reload.** Upload a document and stay on the page.
  Check: progress and "Ready" appear without reloading (events now stream over fetch, AS-3.3). Turn Wi-Fi off for a few seconds and on again: updates resume.

- [ ] **TC-31 Agreement before Claude.** With Claude on and a new account (or `ai_consent_version` cleared in the database), sign in.
  Check: a full-screen "Where your data goes" appears before anything else; it names Anthropic and says what is sent and what stays. Agree is disabled until the box is ticked. Press Escape and click outside: it does not close. Tick, Agree: you reach the matters list and it does not return on reload.
- [ ] **TC-32 Declining sends nothing.** On the same screen press Sign out, sign in again.
  Check: the screen comes back. Ask nothing; in a terminal, `curl` a message send with your session and see 403 `ai_consent_required` (the automated test does this for all five routes).
- [ ] **TC-33 Sign out ends the session.** Sign out from the account menu, then press the browser Back button.
  Check: you are at the sign-in page and the matters do not load without signing in again. (Before 2026-11-07 the menu did not end the session on the server.)
- [ ] **TC-34 "Check the output" on answers.** Ask a question and wait for the answer to finish.
  Check: under the answer and its sources, a line reads "Generated by AI. Check it against the cited passages before you rely on it. Not legal advice." It is not shown while the answer is still streaming, nor on a failed answer.
- [ ] **TC-35 The same notice on summaries and drafts.** Open a finished summary, then a draft.
  Check: the summary shows the line above its sections; the draft's "AI draft · not reviewed" band says to check every statement against its source and that it is not legal advice. Export the draft: the exported file does not contain the notice.
- [ ] **TC-36 First-run guide.** Open a matter with no documents.
  Check: "Getting started" says you are the lawyer and should check every answer against its sources, and no longer says everything stays on this computer.
- [x] **TC-37 The app opens in the iPhone simulator.** *(Passed 2026-11-11.)* In `frontend/`: `VITE_API_BASE=http://127.0.0.1:8001 npm run ios:sync`, then `npx cap open ios`, pick an iPhone simulator and press Run (with the backend running).
  Check: the LegalLens sign-in screen appears. (Known, fixed in AS-4.2: the top text sits under the status bar, and the keyboard covers the screen.)
- [ ] **TC-38 Stay signed in after quitting, behind Face ID (simulator).** In the simulator menu turn on Face ID enrolment (Features, Face ID, Enrolled). Sign in, swipe the app away, open it again. *(Recorded as passed for AS-4.2a on 2026-11-11, but that build never reached the Keychain: the plugin was not registered, found and fixed in AS-4.2b. Test again.)* Approve or refuse the prompt from a terminal: `xcrun simctl spawn booted notifyutil -p com.apple.BiometricKit_Sim.pearl.match` (or `.nomatch`).
  Check: the Face ID prompt appears before anything loads; approve it: the app opens on Your matters, no password asked. This holds within the server's session limits (30 minutes idle, 12 hours); after them Face ID leads to the sign-in screen. Sign out, quit, reopen: the sign-in screen shows and Face ID is not asked. *(Claude ran this flow end to end on the simulator on 2026-11-12, signing in through the app's own client: Face ID, then Your matters.)*
- [ ] **TC-40 Face ID cancelled or not matched (simulator).** Signed in, quit and reopen; at the prompt choose Non-matching Face (then Cancel).
  Check: the sign-in screen shows. Quit and reopen again: Face ID is asked again, and a match signs you straight in.
- [ ] **TC-41 No passcode, nothing saved (real iPhone, at AS-4.6).** On a test iPhone with no passcode, sign in, quit, reopen.
  Check: the sign-in screen shows every time and no Face ID is asked.
- [x] **TC-39 Safe areas and keyboard (simulator).** *(Passed 2026-11-11.)* On the sign-in screen and a matter's chat.
  Check: nothing sits under the status bar or the home indicator when the keyboard is closed; with it open, the field or the composer you are typing in stays visible above it.

**Waiting for the iPhone build (AS-4):** an Ask streams on cellular; the app stays signed in after quitting; sign-in with the token on a real device.

**Automated evidence (no human step needed)**

| Step | What is checked | Where |
|---|---|---|
| CN-2.4 | Claude calls reach only api.anthropic.com; provider on the consent record; fake client checked against the real SDK signature | `tests/security/test_hygiene.py`, `tests/llm/test_claude_chat.py`, `tests/api/test_provider_record.py` |
| AS-3.1 | The API address comes from `VITE_API_BASE`; unset changes nothing | `frontend/src/api/http/request.test.ts` |
| AS-3.2 | Token only after password; useless before the code; header is the only credential; no `?token=`; logout, idle limit, CSRF and lockout hold; `no-store` on the token reply; a dead token is forgotten safely | `tests/security/test_bearer_auth.py`, `frontend/src/api/http/token.test.ts` |
| AS-3.3 | Matter events carry the bearer header, resume with Last-Event-ID, and stop on unsubscribe | `frontend/src/api/http/HttpApiClient.test.ts` |
| AS-3.4 | Only `capacitor://localhost` is allowed; other origins, headers and methods are refused; no credentials | `tests/security/test_cors.py` |
| AS-4.2b | A cancelled Face ID starts signed out and keeps the saved token; a restored sign-in opens the matters list, none opens sign-in, the web always opens sign-in | `frontend/src/native/keychainTokenStore.test.ts`, `frontend/src/app/StartRoute.test.tsx` |
| AS-4.2a | The saved token loads at startup on a device only, writes through to the Keychain, clears on sign-out, and a Keychain failure only means signing in again | `frontend/src/native/keychainTokenStore.test.ts` |
| AS-3.8 | The notice text says to check the output and that it is not legal advice (where it appears is TC-34 to TC-36) | `frontend/src/components/common/CheckOutputNote.test.tsx` |
| AS-3.5 | The five routes that reach Claude refuse until the lawyer agrees; agreeing is audited; old wording is refused; local mode asks nothing; the screen needs the box ticked and sends the version it showed | `tests/security/test_ai_consent.py`, `frontend/src/features/auth/AiConsentGate.test.tsx` |

Last full run 2026-11-07: backend 306 passed, frontend 124 passed.

---

## J · The Mac app (added 2026-12-18)

> Covers DT-4. Build it with `scripts/build_mac_app.sh`, then open **LegalLens** from the Applications folder in your home
> folder. Use made-up documents for these cases. Make your account when it asks (it gives the command).

- [x] **TC-42 Open it.** *Done 2026-12-21 by the owner: one window, nothing in Terminal or a browser, the same window came back, and the badge shows the new General-mode wording.* Double-click LegalLens, sign in, then double-click it again.
  Check: one window, named LegalLens in the Dock and the menu bar. Nothing opens in Terminal or a browser. Opened again while minimized, the same window comes back.
- [ ] **TC-43 Save an export.** Export a draft or a summary: save it, export again under the same name, then export and press Cancel.
  Check: the Mac's Save dialog opens each time; the file opens in Word; replacing asks first; after Cancel nothing says it was exported.
- [ ] **TC-44 Choose another folder.** Settings → Documents folder → *Choose another folder…*. Pick a new folder in your home folder, then try Documents.
  Check: the new folder's files show under *Add from folder*, also after quitting and opening again; Documents is refused, with the reason.
- [ ] **TC-45 Something is missing.** Stop ClamAV (`brew services stop clamav`) and open LegalLens; start it again and press *Check Again*.
  Check: it says what is missing and how to fix it, and goes on once it is fixed.
- [ ] **TC-47 Encryption and backup.** After creating your account: run `legallens key show` and save the key; run
      `legallens backup create` and then `backup verify` (commands in `backend/README.md`, "Encryption"). *Expected:*
      "Restore test passed", and the badge in the app says the data is encrypted.
- [ ] **TC-48 Update the database.** Needs a throwaway install one version behind (Claude prepares it; never your own
  data). Open LegalLens on it. *Check:* the alert says LegalLens needs to update its database and shows **Update Now**;
  after pressing it, a safety copy `legallens-before-update-….llbackup` is in the backup folder and the app opens to
  the sign-in. Then repeat with a read-only backup folder: it says it couldn't make the copy and changed nothing.
- [ ] **TC-46 Quit.** Press ⌘Q during a summary, open LegalLens again, and sign in.
  Check: it asks for the full sign-in; the summary starts again by itself.

---

## Result

| | Count |
|---|---|
| Passed | __ / 54 |
| Failed | __ |
| Blocked | __ |

Tester: __________ Date: __________ Build / commit: __________

## Notes

| Case | What I saw | Severity (blocker / annoying / cosmetic) |
|---|---|---|
| | | |
