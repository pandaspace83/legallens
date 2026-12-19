# Engineering review against the owner's 111-topic checklist

2026-12-18 · written for the owner · LegalLens at the start of the desktop mode work (DEC-108).

**How it was done.** One pass over the code, tests and docs, checking the claims below by search and by running the
suites and scanners. It was not a security review: that is DT-6.3 (Opus), before any personal document.

**The project's shape.** One lawyer, one app on one computer (FastAPI, SQLite, local models), plus an iPhone demo and a
cloud plan that are not deployed. Most large-system topics do not apply.

## The short version

*Updated 2026-12-19 with the DT-6.3 security and privacy review (below).*

- **The Mac app reads documents in a sandbox** (DT-6.5, DEC-118). The web app does not.
- **The Mac app is encrypted** from the start, with its key in the Keychain (DEC-117), and a restore was rehearsed.
- **Backups are manual.** Nothing schedules one or warns that the last is old.
- **The web app on this Mac still accepts any password.** Its data is encrypted on disk, but any program on this Mac can
  sign in and read it.

## DT-6.3: security and privacy review (2026-12-19)

**How.** A reading of the desktop mode's code paths (network, sign-in, files, parsing, models, logs, backups, screens)
with tests for what was changed. Not done: penetration testing, a network capture of the running app, a memory soak, a
review of the dependencies' own code, and an outside agent audit.

### Fixed in this review

| Severity | Finding | Fix |
|---|---|---|
| High | The whole-matter export was kept as a plain zip of every document, even with encryption on | Sealed on disk; unsealed when downloaded |
| Medium | Ollama runs "cloud" models on its own servers through the same local address, so one setting could send document text off the Mac | Desktop mode refuses a cloud model name |
| Medium | The Mac app opened an unencrypted database | It now refuses and says how to encrypt |
| Medium | The web app on this Mac did not check the Host header, so a web page could reach it under another name (DNS rebinding) | Checked in development when it listens on this computer only |
| Low | A file flagged by the malware scan was kept unencrypted | Sealed |
| Low | A crash could leave a readable copy of a document in the temporary folder | Cleared when the app starts |
| Low | The Mac app served the API's docs page, which loads scripts from a CDN | Off in desktop mode |

### Open

| Severity | Finding | What to do |
|---|---|---|
| High, web app only | PDF, Word, email and OCR reading is not sandboxed there: a file that breaks a parser gets your files and the network | Use the Mac app for documents from anyone else; a container with the cloud work |
| Low | The sandbox lets the reader see names and sizes of files (not contents), and the sandbox's own tests run on a Mac only, not in CI | Run the tests on the Mac before a release |
| Medium | Web app: dev sign-in accepts any password | Real sign-in for the local web app (owner's choice) |
| Medium | Encryption does not stop a program running as you: it can ask the Keychain for the key without a prompt | Accepted in DEC-117; the sandbox narrows it |
| Medium | No scheduled backup and no "last backup is old" notice | Build before relying on the app |
| Low | Downloaded models are not pinned to a version; one set of weights is in PyTorch's pickle format | Pin revisions and tags |
| Low | A cloud model renamed locally would pass the name check | Turn cloud features off in Ollama as well |
| Low | A password change leaves open sessions signed in; an authenticator code can be reused while it is still valid | Small changes, later |
| Low | The app runs the code in the project folder: whatever can edit that folder gets the app's access | Ends with a packaged, signed app (DT-7) |
| Low | No command to change the database key, and no recovery passphrase | Owner's choice |

### Checked and found sound

The Mac app listens on 127.0.0.1 only, on a random port, and checks the Host header. Writes need a header another site
cannot add. Passwords are Argon2id with a code and a lockout. The only outside address is Anthropic's, for a question
typed in General mode, and proxies are ignored. Logs hold IDs and error types, not text. Files are opened from the
document folder without following links. The screens never render document or model text as HTML. The window shows no
other address, gives the page no way into Python, and keeps cookies and cache in memory.

## Verdicts by theme

| Topics | Verdict | Why, for LegalLens |
|---|---|---|
| **1. Traffic and edge** | | |
| CORS | Done | One allowed origin, the iPhone app; none in desktop mode (DT-1.4). |
| Rate limiting | Needed later (Azure, AZ) | Today only account lockout; a public address needs a sign-in limit. |
| Reverse proxies, TCP vs UDP, HTTP/2 and HTTP/3, DNS | Needed later (Azure) | The hosting platform provides them; nothing to build for one computer. |
| Load balancing, API gateways, CDN, edge caching, WAF, DDoS protection, gRPC | Not applicable | One user, one process, no public port. |
| **2. Caching and data access** | | |
| Database indexing | Done | Foreign keys and the thread, sidebar and chunk queries are indexed. |
| Query optimization, N+1 queries | Needed later (large matters) | Not measured; check at 200 documents in a matter (DEC-14). |
| Connection pooling, build caching | Done | SQLite in WAL mode; CI caches uv and npm; Docker layers follow the lock file. |
| Caching, cache invalidation | Needed later (CN-3.2) | Only Claude prompt caching would pay off, and it must not serve another matter. |
| Replication | Not applicable | Backups cover one computer. |
| Read replicas, sharding, partitioning | Not applicable | One local database file. |
| **3. Deployment and delivery** | | |
| CI/CD | Done (CI); CD later (Azure) | Tests, types, lint, image builds, secret and vulnerability scans on every pull request. |
| Docker | Done | Non-root images, built in CI. Read-only root and dropped capabilities are not set yet (Azure). |
| Feature flags | Done | `app_mode` (DT-1.2) and the provider settings. |
| Rollbacks | Needed later (Azure) | Tag `pre-desktop-mode` exists. The Mac app asks for a copy of the data before a database update (DT-4.3); a downgrade path is untested. |
| Infrastructure as code, Terraform, cost optimization, cold starts, serverless limits | Needed later (Azure, AZ-0) | Nothing is deployed. Claude cost is capped already (DEC-96). |
| Kubernetes, Helm, service discovery, autoscaling, horizontal and vertical scaling, blue-green, canary, rolling | Not applicable | SQLite allows one writer, so there is one instance. |
| **4. Resilience** | | |
| Timeouts, retries, exponential backoff | Done | Model time-outs; jobs retry with doubling delays; a refused model connection retries once. |
| Idempotency | Done | `Idempotency-Key` on chat turns; duplicate uploads refused by hash. |
| Health checks | Done | `/health` reports the database, models, scanner and worker; a banner shows problems. |
| Liveness and readiness probes | Needed later (Azure) | The Docker health check exists. |
| Backpressure | Done | One worker takes jobs from a queue one at a time. In the desktop app it is a separate process, so reading a document can't freeze the window. |
| Circuit breakers, chaos engineering, network partitions, leader election, failover, multi-region | Not applicable | One machine; a restart is the failover. |
| **5. Messaging and async** | | |
| Message queues | Done | The jobs table, with heartbeats and recovery of stale jobs. |
| Dead letter queues | Done | A job that runs out of attempts stays as failed, with its reason. |
| Server-sent events, long polling | Done | Answers and job progress stream over SSE. |
| Cron jobs | Needed later (DT-6) | Nightly backup is not scheduled. |
| Pub/sub, event-driven architecture, distributed transactions, saga, WebSockets, webhooks | Not applicable | One database and one process. |
| **6. Concurrency and consistency** | | |
| Pessimistic locking, race conditions, deadlocks, thread safety | Done | Writes start with `BEGIN IMMEDIATE`; a busy time-out; one writer. |
| Optimistic locking | Needed later | Not checked in this review: two tabs editing one draft. |
| Memory leaks, garbage collection | Needed later (before DT-6) | A window left open for days with models loaded needs a soak test on a 16 GB Mac. |
| Clock skew | Not applicable | One computer stamps every time. |
| CAP theorem, eventual consistency, distributed locks | Not applicable | Nothing is distributed. |
| **7. Observability and operations** | | |
| Logging | Done | JSON lines with request IDs; no document text, tested (DEC-68). |
| Monitoring, observability, alerts | Done for one user | The health banner; no outside tools (DEC-56). |
| Metrics, latency, throughput, P99, tail latency | Needed later (CN-2.6) | Token and cost counts are stored; time per answer is not reported. |
| Production incidents, postmortems | Done | `INCIDENT_PLAN.md`. |
| SLOs, SLIs, error budgets, distributed tracing, on-call | Not applicable | No service promised to anyone (DEC-97). |
| **8. Security** | | |
| SQL injection, XSS, CSRF | Done | Bound queries, React escaping, a content security policy, SameSite cookie and a required header. |
| SSRF | Done | Nothing fetches an address taken from a document; the only outside host is tested. Local model calls ignore any web proxy (fixed 2026-12-18). |
| Secrets management | Done | Keys from the environment or Keychain; gitleaks in the hook, CI and over the whole history (clean, 113 commits). |
| IAM, OAuth, JWT rotation | Not applicable | One account, password and authenticator code, server-side sessions. |
| TLS, encryption in transit | Done | Local by default; `serve --https`; the Claude SDK uses TLS. |
| Encryption at rest | Done on this Mac (DT-6.1) | SQLCipher and AES-GCM; on by default in the Mac app (DEC-117). FileVault is on. |
| **9. Data lifecycle and versioning** | | |
| Database migrations, schema versioning | Done | Alembic; the app refuses an outdated schema. |
| Backups, disaster recovery | Needed now for real data (DT-6.1) | Built and tested; nothing schedules it or copies it off this Mac. |
| API versioning, semantic versioning | Done | `/api/v1`, a checked-in `openapi.json`, version tags. |
| Dependency hell | Done | Lock files, a lock check in CI, weekly scans and Dependabot. |

## Standard practices (themes 10 to 14)

| Practice | State | Proof or trigger |
|---|---|---|
| CI on every push, lock file checked | Done | `.github/workflows/ci.yml` (`uv lock --check`, `npm ci`) |
| Actions pinned by commit; Dependabot | Done | `ci.yml`, `security.yml`, `.github/dependabot.yml` (7-day cooldown) |
| Downloaded tools pinned and checksummed | Done | gitleaks in `ci.yml`, `scripts/osv_scan.sh` |
| Gitleaks, zizmor, OSV-Scanner, on push and weekly | Done; image scan not yet (Azure) | `security.yml`, `osv-scanner.toml` |
| GitHub secret scanning, push protection, branch protection | Done | Checked through the GitHub API, 2026-12-18 |
| Dependabot security updates | **Your decision** | Off; it opens a pull request when a dependency gets an advisory |
| Workflows read-only, no token left on disk | Done | `permissions`, `persist-credentials: false` |
| Real documents and secrets never in Git | Done | `.gitignore`, `scripts/check_no_real_docs.py` in the hook and CI |
| Outside files read in a sandbox that fails closed | Done in the Mac app; web app not yet (Azure) | `ingestion/reader/`, `tests/security/test_reader_sandbox.py` |
| Document text fenced; code checks claims; a person accepts | Done | `orchestrator/local/prompts.py`, `text.py`, draft review |
| One model gateway, spending cap, record per call | Done | `models/llm.py`, `models/spend.py` |
| Prompts versioned and scored on a golden set | Done | `GOLDEN_*.md`, `golden_baseline.json` |
| Containers: non-root | Done; read-only root, limits, secrets as files not yet (Azure) | Dockerfiles |
| Settings checked at start by profile | Done for desktop mode; the cloud profile not yet (Azure) | `startup.py`, `tests/security/test_desktop_startup.py` |
| Releases from a tag with green CI, pinned images, rollback | Not yet (Azure) | |
| Nightly off-machine backup, restore drill | Restore rehearsed; nightly not yet | `backup verify`, TC-47 |
| Support bundle, support access, pre-deployment checklist | Not applicable until another person runs it (DT-7.1) | |
| Test record with defect log | Partly | `test-evidence/HUMAN_TEST_CHECKLIST.md`; no numbered defect log |
| Automated accessibility check | Done | axe in the browser tests |
| Security review on the strongest model at milestones | Done 2026-12-19; agent audit not run | The section above |
