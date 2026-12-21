# LegalLens backend

The local FastAPI backend for LegalLens. It covers matters, documents, chat over Server-Sent Events, summaries, drafts and exports, all in one SQLite file with hybrid search (FTS5 + sqlite-vec).

The plan and its status are in [`../BACKEND_TODO.md`](../BACKEND_TODO.md). The API contract is [`openapi.json`](openapi.json). Browse it at http://127.0.0.1:8000/docs while the server runs.

> **Synthetic documents only in the web app (DEC-73).** It runs in dev mode by default, and encryption there is switched on by hand. The Mac app (desktop mode) may hold real documents under the conditions in DEC-119.

## What's real and what's a stand-in

| Part | Status |
| --- | --- |
| API (43 endpoints), SSE streams, matter scoping, audit log, deletion, exports | Real |
| Ingestion: byte sniffing, ClamAV, hidden content, Docling + Tesseract OCR, legal structure, chunking, FTS5 + sqlite-vec | Real |
| Sign-in | Dev mode: any password, any 6-digit code. Sessions and cookies are real |
| Embeddings | Deterministic hashing embedder until the model is chosen (DEF-01). Ollama is optional |
| Chat answers, summary text, draft text | **Stub orchestrator.** It runs the real search, quotes passages with real citations and leaves `[PLACEHOLDER]`s. LangChain replaces it behind the same interface |

## First-time setup (macOS, Apple silicon)

```bash
cd LegalLens/backend
uv sync                                   # Python 3.13 + dependencies (about 1.2 GB with PyTorch)
brew install clamav                       # once; then configure it as below
brew services start clamav                # local malware scanner, Unix socket only
uv run legallens models download          # Docling layout + table models, once (the only download)
uv run legallens db upgrade               # create the database
uv run legallens seed --with-documents    # dev user + 3 demo matters + synthetic documents
```

ClamAV config: `/opt/homebrew/etc/clamav/clamd.conf` needs `LocalSocket /opt/homebrew/var/run/clamav/clamd.sock` and no TCP socket. `freshclam.conf` needs a `DatabaseDirectory`. Then run `freshclam` once to download the virus definitions.

## Run

```bash
uv run legallens dev          # API on http://127.0.0.1:8000 with auto-reload + an in-process worker
# or, as two processes:
uv run legallens serve
uv run legallens worker
```

Sign in from Swagger UI (`/docs`) with `POST /api/v1/auth/dev-session` (body `{}`). This dev-only shortcut does both sign-in steps at once. Or use the real two steps: `POST /auth/login`, then `POST /auth/mfa/verify` with any 6 digits.

A chat turn over curl:

```bash
B=http://127.0.0.1:8000/api/v1
curl -c jar -X POST $B/auth/dev-session -H 'content-type: application/json' -d '{}'
curl -b jar $B/matters                                                   # pick a matter id
curl -b jar -X POST $B/matters/<matter_id>/conversations -H 'content-type: application/json' -d '{}'
curl -b jar -X POST $B/conversations/<conversation_id>/messages \
     -H 'content-type: application/json' -H 'Idempotency-Key: 1' \
     -d '{"content": "How must a termination notice be delivered?"}'
curl -N -b jar http://127.0.0.1:8000/api/v1/runs/<run_id>/stream     # SSE: tokens, citations, done
```

## Claude as the model (off by default)

`LEGALLENS_LLM_PROVIDER=claude` sends prompts to Anthropic instead of Ollama (DEC-94). Only public or synthetic
documents may reach it (DEC-95). Keep the key in the macOS Keychain, not in a file, and export it for one shell:

```bash
security add-generic-password -U -a "$USER" -s legallens-anthropic -w   # prompts for the key; -U replaces an old one
export LEGALLENS_ANTHROPIC_API_KEY=$(security find-generic-password -a "$USER" -s legallens-anthropic -w)
LEGALLENS_LLM_PROVIDER=claude uv run legallens dev
```

Create the key with its scope set to one workspace: a key for the whole organization needs a header LegalLens doesn't
send. A key's expiry is fixed when it is created, and an expired one is refused with HTTP 401.

**Spend guard (DEC-96, DEC-103).** Every Claude call is priced from the token counts the API reports and added to a
running total in `claude_spend.db`, next to the main database in the data folder. `legallens db reset` does not touch
it. At 80% of `LEGALLENS_CLAUDE_SPEND_CAP_USD` (default 5) a warning is logged; at the cap no call is sent. One call
can cross the cap, because its cost is known afterwards, so the spend limit in the Anthropic console stays the hard
stop. `/health` shows the total. A model with no price in `models/spend.py` is refused.

An answer that is stopped or breaks off reports no token count, so it is recorded at the most it could have cost. The
total can therefore run above the console's, never below it.

**General questions in desktop mode (DEC-112, DEC-115).** There the provider stays `local`, and Claude answers only a
question asked in *General* mode, sent as typed with one fixed instruction (`models/general.py`). Setting
`LEGALLENS_ANTHROPIC_API_KEY` turns the mode on; each lawyer agrees once before the first question.
`tests/security/test_desktop_outbound.py` proves nothing else is sent.

A job whose model setting is still an Ollama name is answered by `LEGALLENS_CLAUDE_MODEL` (default
`claude-haiku-5-5`); set a job's setting to a `claude-...` name to pick another model for that job.

## Other commands

| Command | Does |
| --- | --- |
| `uv run legallens desktop` | Open the Mac app in its own window (desktop mode) |
| `uv run legallens search "notice to terminate" --matter <id>` | Print both search legs and the fused ranking |
| `uv run legallens jobs run` | Run every queued job now, then exit |
| `uv run legallens audit verify` | Check the audit log's hash chain |
| `uv run legallens db reset --yes` | Dev only: delete the database and stored files, then recreate |
| `uv run legallens openapi` | Regenerate `openapi.json` after an API change |

## Tests

```bash
uv run pytest                 # 109 tests, about 45 s: unit, API, streaming, security
uv run pytest -m slow         # real Docling and ClamAV (needs the models and clamd)
uv run pytest --cov=legallens # coverage (90%)
uv run ruff check src tests && uv run mypy src
```

The security suite checks:
- cross-matter leaks
- a second lawyer getting 403 on every endpoint
- the scope guard and its statement cache
- the audit chain and audit coverage of every write
- client text never reaching the logs
- no outbound connections
- clean `.docx` exports
- real deletion

## Where data lives

Data goes in the OS app-data folder, never the project folder:

- **macOS:** `~/Library/Application Support/LegalLens`
- **Windows:** `%LOCALAPPDATA%\LegalLens`
- **Linux:** `~/.local/share/legallens`

That folder holds:
- `legallens.db` (SQLite, WAL)
- `files/<matter_id>/`, the original uploads
- `quarantine/`
- `exports/`
- `models/docling/`

Override it with `LEGALLENS_DATA_DIR`. **Don't point it at a cloud-synced folder.** On this Mac, the Desktop syncs to iCloud.

**Desktop mode** (`LEGALLENS_APP_MODE=desktop`, DEC-108, still being built: [DESKTOP_TODO.md](../DESKTOP_TODO.md)) uses its own data folder, `LegalLens-desktop`, and shares the downloaded models and the Claude spend ledger with the web app. Sign-in is real by default there, and the app refuses to start with a setting that would expose it or send document text off this Mac. It reads documents only from `~/LegalLens Documents`, or another folder chosen in Settings; the upload route is off.

`uv run legallens desktop` opens it in its own window, and `scripts/build_mac_app.sh` makes a LegalLens.app that does the same. Both read the Claude key from the Keychain item above when the environment has none. Other commands need the mode, or they act on the web app's data:

```bash
LEGALLENS_APP_MODE=desktop uv run legallens user create --email you@example.com
```

**Encryption (DEC-117).** A new desktop database is encrypted, with its key in the login Keychain (entry
`legallens-desktop-db`). Do these once, with `LEGALLENS_APP_MODE=desktop` set for each command:

```bash
uv run legallens key show                                  # save this in a password manager, not on this Mac only
uv run legallens backup create --to /Volumes/<drive>       # the backup never contains the key
uv run legallens backup verify /Volumes/<drive>/<file>     # restores into a temporary folder and checks it
```

**Updates (DEC-120).** When a new version changes the database, the Mac app offers **Update Now** at start-up: a safety
copy goes to `~/LegalLens Backups` (`LEGALLENS_BACKUP_DIR`), is restored into a throwaway folder to prove it works, and
only then is the database updated; a failed update is rolled back. A database from a newer version is refused. The old
command still works: `LEGALLENS_APP_MODE=desktop uv run legallens db upgrade`, but it makes no copy.

Settings are `LEGALLENS_*` environment variables, or a `.env` file; see [`.env.example`](.env.example).

## macOS notes

- **iCloud and the virtual environment.** The project sits under an iCloud-synced Desktop, so the virtual environment lives in `.venv.nosync`, which iCloud skips, with `.venv` as a link to it. If `import legallens` ever fails after `uv sync`, iCloud has re-marked the `.pth` files as hidden. Python 3.13 skips hidden `.pth` files. Fix it with `chflags nohidden .venv/lib/python3.13/site-packages/*.pth`. The tests don't depend on this (`pythonpath = ["src"]`).
- **SQLite extensions.** The python.org Python 3.14 build can't load SQLite extensions. uv's managed Python 3.13 can, and it's pinned in `.python-version`.
- **ClamAV after a reboot.** `brew services start clamav` registers a login agent. If uploads return `503 scanner_unavailable`, run `brew services restart clamav`. Uploads fail closed, so nothing is accepted unscanned. For development without ClamAV, set `LEGALLENS_SCANNER=none`.

## Layout

```
src/legallens/
  api/v1/          routes, grouped A–H as in the API reference, plus Ops
  services/        business logic: matters, chat turns, documents, deletion, drafts, summaries, audit, events
  db/              models, engine (WAL, sqlite-vec), matter-scope guard, migrations helper
  migrations/      Alembic (FTS5, vec0 and the audit triggers are raw SQL)
  ingestion/       sniff, scanner, hidden content, email, triage, OCR, converters, legal structure, chunker;
                   reader/ opens outside files, sandboxed in the Mac app (DEC-118)
  search/          FTS query builder, hybrid search with RRF, scope labels, pinpoints, sentence choice
  orchestrator/    the Orchestrator interface and the stub
  drafting/        placeholders, authority detection, checks, templates, .docx export
  desktop/         the Mac app: start-up checks, one window at a time, the server on a free port, the worker, the window
  jobs/            queue, worker, handlers (ingest, summarize, draft, regenerate, export)
  streaming/       chat runs: buffered, replayable, cancellable
  samples/         synthetic documents and the dev seed
```
