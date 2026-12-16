# AI Agent Operating Rules

## Working branch
- From September 11, 2026, work on `Main` (capital M), the remote default branch, tracking `origin/Main`.
- The user's reference to "main" means `Main`; do not use `feat/redesign-landing-wizard` as the working/default branch or create another branch unless requested.
- Do not push, deploy, commit, or create branches unless explicitly requested.

All AI agents (Codex, Jules, Copilot, etc.) must follow these rules. Failure to comply is considered a failed task.

## Workflow Orchestration

### 1. Plan Mode Default
- Enter plan mode for ANY non-trivial task (3+ steps or architectural decisions).
- If something goes sideways, STOP and re-plan immediately — don't keep pushing.
- Use plan mode for verification steps, not just building.
- Write detailed specs upfront to reduce ambiguity.

### 2. Subagent Strategy
- Use subagents liberally to keep main context window clean.
- Offload research, exploration, and parallel analysis to subagents.
- For complex problems, throw more compute at it via subagents.
- One task per subagent for focused execution.

### 3. Self-Improvement Loop
- After ANY correction from the user: update `tasks/lessons.md` with the pattern.
- Write rules for yourself that prevent the same mistake.
- Review lessons at session start for relevant project.

### 4. Verification Before Done
- Never mark a task complete without proving it works.
- Diff behavior between baseline and your changes when relevant.
- Ask yourself: "Would a staff engineer approve this?"
- Run tests, check logs, demonstrate correctness.

### 5. Demand Elegance (Balanced)
- For non-trivial changes: pause and ask "is there a more elegant way?"
- If a fix feels hacky: implement the elegant solution.
- Skip this for simple, obvious fixes — don't over-engineer.
- Challenge your own work before presenting it.

### 6. Autonomous Bug Fixing
- When given a bug report: fix it without hand-holding.
- Point at logs, errors, failing tests, then resolve them.
- Fix failing CI tests without being told how.

## Task Management
1. **Plan First**: write the plan to `tasks/todo.md` with checkable items.
2. **Track Progress**: mark items complete as you go.
3. **Explain Changes**: high-level summary at each step.
4. **Document Results**: add a review section to `tasks/todo.md` and update `OPTIMIZATION_PROGRESS.md` for optimization work.
5. **Capture Lessons**: update `tasks/lessons.md` after user corrections.

## Repository Orientation

- **Backend**: FastAPI entry point `app/main.py`; HTTP routers in `app/routes/`, domain logic in `app/services/`, SQLAlchemy models in `app/models*.py`, background entry points in `app/workers/`, deployment/bootstrap in `init_db.py` and `alembic/`.
- **Frontend**: React + TypeScript + Vite entry point `frontend/src/main.tsx` and `frontend/src/App.tsx`; API client in `frontend/src/lib/api.ts`; domain pages under `frontend/src/pages/`; shared UI under `frontend/src/components/`.
- **Tests**: Python in `tests/`; frontend Vitest tests alongside sources as `*.test.ts(x)`. PostgreSQL concurrency/timeout tests self-skip unless `APP_ENV=test`, a disposable `stock_tests` PostgreSQL database and `--noconftest` are used; see `PRE_RELEASE_REVIEW.md`.
- **Deploy/build**: `Dockerfile` (web runtime), `Dockerfile.affiliation-video-worker`, `docker/evolution-lite/Dockerfile`, `.github/workflows/deploy-hetzner.yml`, deploy helpers in `scripts/`. CI jobs `test-frontend`, `test-backend`, `test-postgres` are mandatory gates before image builds/deploy.
- **Video renderer**: `video-renderer/services/welcome-video/` (Remotion + ffmpeg). `npm run build` and `npm run preview` run `scripts/sync-assets.cjs` first; canonical assets live in `assets/`, while public/duplicate copies are generated and ignored. Worker service code is `app/services/affiliation_video.py`.
- **Historical reference docs**: `TECHNICAL_AUDIT.md`, `OPTIMIZATION_PROGRESS.md`, `PHASE_3_REPORT.md`, `PRE_RELEASE_REVIEW.md`; do not treat audit findings as current without checking the code.

## Canonical Implementations and Compatibility

- Active communications UI is `pages/org-admin/components/communications/MessagesComposerHub.tsx` (exported as `MessagesHub`). The old `MessagesHub.tsx`, `apiClient.ts`, `SceneBackground.tsx`, `Register.tsx` and the old `useAuth`/`ProtectedRoute` auth subgraph were removed as dead code in Phase 4.
- The only frontend API wrapper is `frontend/src/lib/api.ts`; do not reintroduce a parallel `apiClient`.
- Shared UTC/timestamp helpers live in `app/time_utils.py`; existing naive `DateTime` columns store UTC. Use Europe/Rome only at calendar/display boundaries (e.g. `as_rome_datetime` in `app/services/annual_memberships.py`).
- Reproducible Python installs use `requirements.lock` with hashes (web and video worker). Evolution Lite uses `npm ci` against its pinned upstream lockfile plus `scripts/patch_evolution_lite.js`; keep that script in the image path filters.
- Security-sensitive and operator-only modules kept for compatibility: `app/services/paper_card_exceptions.py` (no public route, tested operator capability), `app/maintenance.py` and `app/workers/low_cards_alerts.py` (documented CLI), and the one-off shared-scope migration script/service pair. Do not delete without confirming the runbook/owner.
- `app/routes/admin.py` (unmounted legacy admin HTML router) was removed; `/admin` remains the SPA demo and privileged backend access uses the MFA-protected routes. There are no new database migrations in Phases 3–4.

## Commands

Run from repository root unless noted. On Windows use `.venv\Scripts\python.exe`; equivalent `python` works in Linux/CI.

```powershell
# Frontend
cd frontend; npm ci; npm run typecheck; npm run test:run -- --maxWorkers=4 --reporter=dot; npm run build

# Backend full suite and syntax
.\.venv\Scripts\python.exe -m pytest -q -rs
.\.venv\Scripts\python.exe -m compileall -q app init_db.py scripts

# PostgreSQL suite: disposable database only, never production
$env:APP_ENV="test"; $env:DATABASE_URL="postgresql+psycopg2://assonam:...@HOST:5432/stock_tests"
python -m pytest -q --noconftest tests/test_card_reservations_postgres.py tests/test_automatic_card_lots_postgres.py tests/test_checkout_postgres_resilience.py tests/test_member_accounts_postgres.py tests/test_member_auth_postgres.py tests/test_member_operations_postgres.py tests/test_temporary_memberships_postgres.py tests/test_db_timeouts.py
```

- Frontend build output: `frontend/dist`; Vite manifest `frontend/dist/.vite/manifest.json`.
- Keep `npm ci` reproducible by updating `frontend/package-lock.json` whenever `frontend/package.json` changes.
- For video renderer smoke test use a synthetic render (ffmpeg required), e.g. from `video-renderer/services/welcome-video`: `AUDIO_SOURCE=local node dist/renderHud.cjs --orgId smoke --orgName "ASSONAM SMOKE" --mode review --template personalized --output out/smoke.mp4`.

## Security and Correctness Rules

- Derive tenant/organization scope from server-side authenticated sessions; never trust client-supplied `org_id` for authorization. Preserve checks for role, active organization, session revocation and MFA.
- Preserve idempotency, payment state monotonicity, card allocation locks, transactional integrity and append-only audit/accounting behavior.
- Preserve cache scope by role/identity/organization, selective invalidation, logout/401/403 cleanup and block stale responses.
- Never weaken or delete tests to obtain a green suite; add regression tests for fixes. Do not add warning filters to hide deprecations.
- Do not commit secrets, `.env.*`, `output/`, `secrets/`, generated uploads, caches, `test-results/` or temporary renderer artifacts. Use placeholders/fixtures in tests.
- Database schema changes must go through Alembic; do not add migrations unless necessary and explicitly in scope.
- Do not modify production server configuration, run destructive commands on production, or push/deploy without explicit authorization. Ephemeral isolated containers/databases are acceptable when cleaned up.

## Core Principles
- **Simplicity First**
- **No Laziness**
- **Minimal Impact**
