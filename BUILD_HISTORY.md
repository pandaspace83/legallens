# How LegalLens was built

The real order and dates of the work, from the first idea on 1 October 2026 to today.

**Why this page exists.** This repository was created on 15 October 2026. Everything built before that, from the
first idea to a tested app, was developed on one computer and arrived in a single first commit
([`687ae97`](https://github.com/pandaspace83/legallens/commit/687ae97), 541 files). Git can't show that period, so
this page does. Every date comes from one of three records:

- the dated status line at the top of each plan (`FRONTEND_TODO.md`, `BACKEND_TODO.md`, `INTEGRATION_TODO.md` and the
  others);
- the Claude Code session logs from that period, summarised here (no raw transcripts);
- the git history and pull requests from 15 October onward.

## How I worked

- **Direction.** I wrote the prompts that drove every phase, from the first idea to the Claude-native phase, and
  guided the work: I answered the design questions, decided or approved the choices recorded in [IDEAS.md](IDEAS.md)
  (119 numbered decisions so far), and reviewed and tested each phase.
- **Method.** Spec first: ideas, then a BRD, then the architecture, then a TODO plan for each layer that I approved
  before any code was written, then tests at every layer and an audit of what was built against the BRD.
- **AI pair.** The code was written with Claude Code, and every commit credits it as co-author. From 23 October the
  working rule changed: in the Claude-native phase I write the code and Claude guides and reviews
  ([PHASE2_TODO.md](PHASE2_TODO.md)).

## Timeline

```mermaid
gantt
    title LegalLens build timeline, 2026
    dateFormat YYYY-MM-DD
    axisFormat %d %b
    section Plan
    Ideas and first decisions              :done, 2026-10-01, 2026-10-03
    BRD v0.1                               :done, 2026-10-05, 1d
    Architecture diagram and technical doc :done, 2026-10-05, 2026-10-07
    section Build
    Frontend on mock data                  :done, 2026-10-06, 2026-10-11
    Backend, FastAPI and SQLite            :done, 2026-10-06, 2026-10-08
    Frontend and backend integration       :done, 2026-10-10, 2026-10-12
    Embeddings, hybrid search, reranking   :done, 2026-10-13, 1d
    Ask, Summarize, Draft on local models  :done, 2026-10-13, 2026-10-15
    section Verify and ship
    Close-out, security, BRD audit         :done, 2026-10-14, 2026-10-16
    GitHub repo, CI, secret scanning, golden-set gate :done, 2026-10-15, 1d
    End-to-end map, human test checklist   :done, 2026-10-21, 2026-10-23
    Real court opinions, defects fixed     :done, 2026-10-22, 2026-10-24
    section Claude-native phase
    Decisions, plan, CLAUDE.md, journal    :done, 2026-10-23, 2026-10-29
    Claude behind a setting, cost guard, consent (CN-2) :done, 2026-11-04, 2026-11-06
    section iPhone app
    App Store plan, phone sign-in, CORS (AS-0 to AS-3) :done, 2026-11-01, 2026-11-10
    iOS shell, Keychain, Face ID (AS-4.1, AS-4.2) :done, 2026-11-11, 2026-11-12
    section Mac app
    Decisions and plan (DT-0)              :done, 2026-12-18, 1d
    Switch, one folder, General questions (DT-1 to DT-3) :done, 2026-12-18, 1d
    Window, encryption, review, sandbox (DT-4 to DT-6) :done, 2026-12-19, 1d
    Hosted-launch hardening, branch cleanup :done, 2026-12-21, 1d
```

## Day by day

| Date | What happened | Evidence |
|---|---|---|
| 1 Oct | Wrote the first prompt for LegalLens: an assistant that can Ask, Summarize and Draft, for one US lawyer working in one workspace. Answered the first design questions (who the user is, which courts, which documents). | [IDEAS.md](IDEAS.md) |
| 2 Oct | Decided that no data goes to an outside AI: all models run locally. Tightened the drafting rules: a draft may not add law from the model's own knowledge (`[CITE NEEDED]`, `[RULE NEEDED]`), and citations from the other side are not trusted. | DEC-08 in [IDEAS.md](IDEAS.md); snapshot [IDEAS.v0-2026-10-02.md](IDEAS.v0-2026-10-02.md) |
| 5 Oct | Agreed to sort the ideas into Decided, Suggested, Open and Deferred, each numbered, before any coding. Wrote the BRD (5 pages). Drew the first architecture diagram: seven Excalidraw frames from browser to model. | [LegalLens_BRD_v0.1.pdf](LegalLens_BRD_v0.1.pdf), [architecture/](architecture/) |
| 6 Oct | Wrote the technical architecture. Planned the frontend and built it on mock data (Tailwind and Radix, a warm neutral and ink-navy palette); I rejected the first version as looking low-grade, and it was rebuilt. Planned the backend and started it. | [Technical Architecture](architecture/LegalLens_Technical_Architecture_v0.1.md), [FRONTEND_TODO.md](FRONTEND_TODO.md) ("Approved 2026-10-06"), [BACKEND_TODO.md](BACKEND_TODO.md) |
| 7 Oct | Approved the rebuilt UI. Finished the backend with API, security and streaming tests. Wrote the integration plan and held it until every frontend phase was done. | BACKEND_TODO ("Built 2026-10-07"), [INTEGRATION_TODO.md](INTEGRATION_TODO.md) |
| 10 Oct | Approved the ten integration decisions. The real HTTP client now talks to the backend. Finished the last frontend phases: phone to desktop layouts and large-matter performance. 99 frontend unit tests and 127 backend tests passing. | INTEGRATION_TODO ("Approved 2026-10-10") |
| 11 Oct | The API now serves the built app from one address (no proxy, no CORS). Prototyped an intent classifier on Claude Haiku through LangChain; it was dropped later for keyword rules (DEC-85), because nothing may leave the machine. | INTEGRATION_TODO phase 5 |
| 13 Oct | Embeddings, hybrid search and reranking; I proposed the bge-m3 and bge-reranker-v2-m3 pair. A review of the first Ask, Summarize and Draft code found it not worth patching (it pointed at retired model names and crashed mid-answer), so I approved a rebuild plan on local models. | [EMBEDDINGS_TODO.md](EMBEDDINGS_TODO.md) ("built 2026-10-13"), [WORKFLOWS_TODO.v0-haiku.md](WORKFLOWS_TODO.v0-haiku.md) → [WORKFLOWS_TODO.md](WORKFLOWS_TODO.md) |
| 14 Oct | Ask, Summarize and Draft rebuilt on local models; a review found eight real problems (one: drafts held the database write lock) and all were fixed. Compared the 7B and 14B models. Closed every pending item: 224 backend tests, 108 frontend unit tests, 56 browser tests, and 27 of 27 UI cases on the real backend. Audited the build against the BRD. | [MODEL_COMPARISON.md](MODEL_COMPARISON.md), [GATE_BENCHMARK.md](GATE_BENCHMARK.md), [CLOSEOUT_TODO.md](CLOSEOUT_TODO.md), [AUDIT_BRD_vs_BUILT.md](AUDIT_BRD_vs_BUILT.md) |
| 15 Oct | Created this repository (private) with CI: lint, types, tests, an API contract check. Fixed the first CI failure. Added secret scanning over the full history. Golden set: 27 of 27 correct and verified, 0 invented. Added the golden-set gate and an incident plan. | Git history from [`687ae97`](https://github.com/pandaspace83/legallens/commit/687ae97), [GOLDEN_SET.md](GOLDEN_SET.md), [INCIDENT_PLAN.md](INCIDENT_PLAN.md) |
| 16 Oct | Confirmed that no Claude model is called, and marked the old intent prompt as a design note. Planned the next phase. | [`e31619b`](https://github.com/pandaspace83/legallens/commit/e31619b) |
| 21 Oct | An end-to-end map: mind map, layers, data model and sequence diagrams. | [LegalLens_EndToEnd_Map.md](architecture/LegalLens_EndToEnd_Map.md) |
| 22 Oct | A human test checklist and end-to-end UI testing. I asked why no defect had been found, then ran a real published court opinion through the app, which exposed real defects. | [HUMAN_TEST_CHECKLIST.md](test-evidence/HUMAN_TEST_CHECKLIST.md) |
| 23 Oct | Fixed the defects from a second real opinion (In re E.S., Iowa 2026). Built a summary golden test and tuned it. Started the Claude-native phase: decisions DEC-94 to DEC-96 (Claude behind a setting, public or synthetic documents only, a $5 spending cap), a step-by-step plan, `CLAUDE.md` and a learning journal. From here, each change is its own pull request. | [`6c8ddaf`](https://github.com/pandaspace83/legallens/commit/6c8ddaf), PRs [#1](https://github.com/pandaspace83/legallens/pull/1), [#2](https://github.com/pandaspace83/legallens/pull/2), [#3](https://github.com/pandaspace83/legallens/pull/3) |
| 28 to 29 Oct | Split CLAUDE.md by folder and wrote down why LegalLens goes Claude-native. Wrote the Azure plan. CI now makes HTML test reports and checks that the Docker images build. | [#1](https://github.com/pandaspace83/legallens/pull/1), [#2](https://github.com/pandaspace83/legallens/pull/2), [#3](https://github.com/pandaspace83/legallens/pull/3) |
| 4 Nov | Claude can now answer behind a setting (CN-2.2); local models stay the default. Wrote the App Store plan. Changed the spend rule: the $5 cap covers Claude calls only (DEC-103). | [#4](https://github.com/pandaspace83/legallens/pull/4) |
| 6 Nov | Added the Claude spend guard (CN-2.3), a no-outside-connection test that knows which provider is on (CN-2.4), and ticked CN-2.1 to CN-2.5. The app's API address became configurable for a phone client (AS-3.1). | [#5](https://github.com/pandaspace83/legallens/pull/5), [#6](https://github.com/pandaspace83/legallens/pull/6), [#7](https://github.com/pandaspace83/legallens/pull/7), [#8](https://github.com/pandaspace83/legallens/pull/8) |
| 7 Nov | Phone sign-in with a bearer token while the browser keeps its cookie (DEC-104); matter events over fetch; CORS for the iOS app's origin only. | [#9](https://github.com/pandaspace83/legallens/pull/9), [#10](https://github.com/pandaspace83/legallens/pull/10), [#11](https://github.com/pandaspace83/legallens/pull/11) |
| 10 to 12 Nov | Agreement before anything reaches Claude (DEC-105); a reminder to check AI output. Added Capacitor and the iOS project, safe areas and a Keychain session token, then Face ID guarding the saved sign-in (DEC-107). A production-readiness review of 111 topics was written on 11 Nov and kept on a branch. | [#12](https://github.com/pandaspace83/legallens/pull/12), [#13](https://github.com/pandaspace83/legallens/pull/13), [#14](https://github.com/pandaspace83/legallens/pull/14), [#15](https://github.com/pandaspace83/legallens/pull/15), [#16](https://github.com/pandaspace83/legallens/pull/16) |
| 13 Nov to 17 Dec | No commits in this repository. | `git log` on `main` |
| 18 Dec | Decided the Mac app: one codebase with a web/desktop switch, one document folder, document text stays on the Mac (DEC-108 to DEC-115). Built the switch, the unsafe-settings checks, folder-only reading and its screens, and General questions to Claude. Added supply-chain checks (DEC-116) and fixed the 18 tar alerts. One real Claude question cost $0.0003 (checked on the account). | [#17](https://github.com/pandaspace83/legallens/pull/17), [#18](https://github.com/pandaspace83/legallens/pull/18), [#19](https://github.com/pandaspace83/legallens/pull/19), [#36](https://github.com/pandaspace83/legallens/pull/36), [#37](https://github.com/pandaspace83/legallens/pull/37), [#38](https://github.com/pandaspace83/legallens/pull/38), [#39](https://github.com/pandaspace83/legallens/pull/39), [#40](https://github.com/pandaspace83/legallens/pull/40), [#41](https://github.com/pandaspace83/legallens/pull/41), [#43](https://github.com/pandaspace83/legallens/pull/43) |
| 19 Dec | The Mac app in its own window, with a faster first question and Mac wording. The database and files are encrypted from the start (DEC-117). Golden set on the local model: 27 of 27, 10 of 10 "not found". A security and privacy review found seven problems, all fixed. Documents are now read in a sandbox (DEC-118). Decided that the Mac app may hold the owner's own matters (DEC-119). | [#44](https://github.com/pandaspace83/legallens/pull/44), [#45](https://github.com/pandaspace83/legallens/pull/45), [#46](https://github.com/pandaspace83/legallens/pull/46), [#47](https://github.com/pandaspace83/legallens/pull/47), [#48](https://github.com/pandaspace83/legallens/pull/48), [#49](https://github.com/pandaspace83/legallens/pull/49), [#50](https://github.com/pandaspace83/legallens/pull/50), [#51](https://github.com/pandaspace83/legallens/pull/51) |
| 21 Dec | Said plainly what leaves the Mac in General mode; gave the slowest tests more time on a busy machine. Added an after-a-merge cleanup rule and removed about 50 merged branches. Merged the hosted-launch hardening from the 11 Nov review (probes, startup guards, session reset) with the Mac app's settings. | [#52](https://github.com/pandaspace83/legallens/pull/52), [#53](https://github.com/pandaspace83/legallens/pull/53), [#54](https://github.com/pandaspace83/legallens/pull/54), [#55](https://github.com/pandaspace83/legallens/pull/55) |
| 22 to 23 Dec | Tried the owner's insurance question on a made-up policy: "key dates and deadlines in the document" said "Not found" because the search read "the document" as part of the topic. The app now works out the kind of document itself and searches "in the policy"; the score went from 0.043 to 0.328 and the answer lists all 9 deadlines with verified citations. Rewording questions with the small local models was tried and rejected (it lifted a question that must stay "Not found"). Smith golden set unchanged: 27 of 27, 10 of 10 "not found", 0 invented. New policy golden set: 5 of 5 required, 6 of 6 "not found", 5 known gaps written down (short table cells and everyday wording). | PR for DT-6.7 ([DESKTOP_TODO.md](DESKTOP_TODO.md)) |
| 23 Dec | The weekly vulnerability scan started failing on three new advisories. Upgraded transformers (5.19 to 5.25, which also moves the search models' library) and parse5 (dev only); accepted the Pillow one with a reason and an end date (23 Jan 2027) because no fixed version exists and LegalLens never uses the affected part. Golden set unchanged: 27 of 27, 10 of 10 "not found", 0 invented. | PR for the security upgrades |
| Next | Hand tests of the Mac app (TC-42 to TC-47), then a scheduled backup. See [Where we are](README.md#where-we-are). | [DESKTOP_TODO.md](DESKTOP_TODO.md) |

## Milestones

Tags mark the state of the project on the day it was reached. They were added on 26 October to commits that already
existed; nothing was rewritten.

- **v0.1.0: local-first MVP** (16 Oct, [`e31619b`](https://github.com/pandaspace83/legallens/commit/e31619b)). 26 of 26
  BRD requirements met, 27 of 27 UI cases, golden set 27 of 27 verified, CI green.
- **v0.1.1: tested on real opinions** (23 Oct, [`95bf95e`](https://github.com/pandaspace83/legallens/commit/95bf95e)).
  Defects from real published opinions fixed; a summary golden test.
- **pre-desktop-mode** (18 Dec, [`1230518`](https://github.com/pandaspace83/legallens/commit/1230518)). `main` as it was
  before any desktop-mode code; the web app can be restored to exactly this state.
