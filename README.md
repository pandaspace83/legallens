# LegalLens

A local-first assistant for lawyers: ask questions of a matter's documents with cited answers, summarize them, and draft replies the lawyer reviews and adopts. Everything runs on one computer; nothing leaves it (DEC-08).

> **The web app is for synthetic documents only (DEC-73).** Sign-in runs in dev mode by default, and answers come from local models through Ollama. Real documents belong only in the Mac app (desktop mode), under the conditions in DEC-119.

**Licence:** all rights reserved. You may read the code; you may not copy, reuse or train on it without written permission (see [LICENSE](LICENSE)).

**How it was built:** [BUILD_HISTORY.md](BUILD_HISTORY.md) has the dated timeline, from the first idea on 1 October 2026 to today.

| Folder | What it is |
| --- | --- |
| [`backend/`](backend/README.md) | FastAPI + SQLite: matters, documents, chat over SSE, summaries, drafts, exports |
| [`frontend/`](frontend/README.md) | React app: sign-in, chat, document viewer, summaries, drafts |
| [`scripts/`](scripts/) | `dev.sh` starts both for development |
| [`architecture/`](architecture/) | Technical architecture diagrams |

Plans and their status: [`BACKEND_TODO.md`](BACKEND_TODO.md), [`FRONTEND_TODO.md`](FRONTEND_TODO.md), [`INTEGRATION_TODO.md`](INTEGRATION_TODO.md). Decisions: [`IDEAS.md`](IDEAS.md).

## Where we are

*As of 2026-12-21. Each plan's own status line is the record; this table only points to them.*

| Part | State | Plan |
| --- | --- | --- |
| Web app (local models, synthetic documents) | Built and tested; unchanged by the Mac app work | [`CLOSEOUT_TODO.md`](CLOSEOUT_TODO.md) |
| Mac app | DT-0 to DT-6 done and checked. Open: hand tests TC-42 to TC-47, a scheduled backup. Later: another Mac, a signed installer (DT-7) | [`DESKTOP_TODO.md`](DESKTOP_TODO.md) |
| Claude behind a setting | CN-2.1 to CN-2.5 done; CN-2.6 and Phases C and D not started | [`PHASE2_TODO.md`](PHASE2_TODO.md) |
| iPhone app | Phone sign-in, iOS shell and Face ID done (AS-3, AS-4.1, AS-4.2); hosting and the store steps not started | [`APPSTORE_TODO.md`](APPSTORE_TODO.md) |
| Cloud (Azure) | A plan only; waiting for your go-ahead on AZ-0, nothing created | [`AZURE_TODO.md`](AZURE_TODO.md) |
| Hosted-launch review | Code fixes merged 2026-12-21; the rest needs decisions or setup | [`PRODUCTION_READINESS_AUDIT.md`](PRODUCTION_READINESS_AUDIT.md) |

The dated story is in [`BUILD_HISTORY.md`](BUILD_HISTORY.md).

## First-time setup

macOS on Apple silicon. Backend setup (Python, ClamAV, the Docling models, a seeded database) is in [`backend/README.md`](backend/README.md#first-time-setup-macos-apple-silicon). Frontend:

```bash
cd frontend && npm install
```

## Run it as one app

```bash
cd frontend && npm run build:app          # builds the app for the real backend into frontend/dist
cd ../backend && uv run legallens serve --worker
```

Open **http://127.0.0.1:8000**. The API serves the built app from the same origin, so there is no proxy and no CORS. `--worker` runs the background worker (ingestion, summaries, drafts, exports) inside the same process.

Sign in with `lawyer@legallens.local`, any password, then any six digits.

## Run it as a Mac app (desktop mode)

Its own window, its own data, real sign-in, and documents from one folder only (DEC-108 to DEC-115). Built and checked
through DT-6 (2026-12-19); see [`DESKTOP_TODO.md`](DESKTOP_TODO.md). It may hold real documents under the conditions in DEC-119.

```bash
scripts/build_mac_app.sh                  # puts LegalLens.app in ~/Applications; needs Xcode's command line tools
```

Open **LegalLens** from there. It checks what it needs first, and says what to do about anything missing, such as making
your account. To run it from a terminal instead: `cd backend && uv run legallens desktop`.

## Run it for development

```bash
scripts/dev.sh        # backend on :8000 (auto-reload + worker) and the app on http://localhost:5173
```

Or each side alone:

| Command | Does |
| --- | --- |
| `cd backend && uv run legallens dev` | API with auto-reload and an in-process worker |
| `cd frontend && npm run dev:http` | App against the backend, via Vite's proxy |
| `cd frontend && npm run dev` | App on the in-browser mock, with its dev panel (⌘⇧D). No backend needed |

## Tests

| Command | Runs |
| --- | --- |
| `cd backend && uv run pytest` | Backend unit, API, streaming and security tests |
| `cd frontend && npm test` | Frontend unit tests and the HTTP client's contract tests |
| `cd frontend && npm run test:e2e` | Browser tests on the mock |
| `cd frontend && npm run test:e2e:real` | The main flows against a throw-away real backend and the dev server |
| `cd frontend && npm run test:e2e:single` | The same flows against the single app (builds first) |

The real and single runs start their own backend on port 8100 in a temporary folder, use the machine's ClamAV if it is running, and stop it afterwards.

## After an API change

```bash
cd backend && uv run legallens openapi     # regenerate openapi.json
cd ../frontend && npm run api:types        # regenerate the typed wire schema
npm run api:fixtures                       # re-record contract fixtures (needs a seeded backend with a worker on :8000)
```

## Security and release commands (2026-10-15)

- Real sign-in: `LEGALLENS_AUTH_MODE=real`, then `legallens user create --email you@firm.com`.
- Encrypt the database and files: `legallens db encrypt`; store the key from `legallens key show` apart from backups.
- HTTPS on this computer: `legallens cert trust`, then `legallens serve --worker --https`.
- Backups: `legallens backup create --to <folder>`, `backup verify <file>`, `backup prune --folder <folder>`.
- Feedback to test cases: `legallens feedback export --to cases.jsonl`.
- Release gate: `scripts/release_gate.sh [model]` (suites, golden set, comparison with `golden_baseline.json`).
- What to do when something goes wrong: `INCIDENT_PLAN.md`.

## Continuous integration

`.github/workflows/ci.yml` runs on every push and pull request: ruff, mypy and pytest for the backend; types,
lint, format, unit tests, build and the mock-data browser tests for the frontend; and a check that `openapi.json`
matches the app. The real-model tests, the real-backend UAT and the golden-set gate need Ollama and run locally
with `scripts/release_gate.sh`.

## Secret scanning

LegalLens uses no API keys today (all models are local), and nothing in the repository is a secret. To keep it
that way if a cloud model is ever added:

- CI job `secrets` scans the full git history with gitleaks (`.gitleaks.toml`) on every push and fails on a finding.
- A local pre-commit hook blocks a commit that adds one (and any document or data file): `brew install gitleaks`, then
  `git config core.hooksPath scripts/githooks` (once per clone).
- Real keys belong in environment variables or the OS keychain, never in a file in this folder; `.gitignore`
  already excludes `.env*`, `*.key`, `*.pem` and similar.

## Supply chain and repository checks (DEC-116)

- `scripts/osv_scan.sh` fails on any known vulnerability in `uv.lock` or `package-lock.json`. It runs on every pull
  request and weekly (`.github/workflows/security.yml`), with zizmor over the workflows. An accepted issue goes in
  `osv-scanner.toml` with a reason and an end date.
- `scripts/check_no_real_docs.py` refuses documents, mail, databases and keys, in the pre-commit hook and in CI.
- Dependabot opens weekly update pull requests. Nothing merges by itself.
- [docs/ENGINEERING_REVIEW.md](docs/ENGINEERING_REVIEW.md): what is done, what is not yet, and when.

## The golden-set gate in CI

`.github/workflows/golden-gate.yml` runs the golden set against the real local models and fails on any drop from
`golden_baseline.json` or on any invented answer. It needs Ollama and the models, which GitHub's hosted runners do not
have, so it is manual-only. Run it on the Mac that has the models with `scripts/release_gate.sh`.

No self-hosted runner is registered. This repository is public, and a self-hosted runner would run whatever a
stranger's pull request put in a workflow. If the repository ever goes private again, register one (Settings →
Actions → Runners, macOS ARM64, label `ollama`), switch the workflow back to its `schedule` and `push` triggers, and
keep Ollama running with `qwen2.5:7b-instruct` and `llama3.2:3b` pulled.
