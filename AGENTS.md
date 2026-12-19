# AI Agent Operating Rules

## Working branch
- Work on `Main` (tracking `origin/Main`); "main" means `Main`. Do not use `feat/redesign-landing-wizard` or create branches unless requested.
- Do not push, deploy, commit, or create branches unless explicitly requested.

## Token-efficient workflow
- Plan non-trivial tasks before editing; stop and re-plan if something goes sideways.
- Read only task-relevant files; prefer Serena symbol tools and targeted searches. Do not read historical reports or `tasks/todo.md`/`tasks/lessons.md` in full — use grep/targeted ranges.
- RTK syntax: `rtk git status`, `rtk git diff`, `rtk rg`. Never default to `rtk bypass` after a syntax error.
- Never load unrestricted repository-wide raw diffs. Start with diff statistics/changed-file lists (`git diff --stat`/`--numstat`/`--name-only`), then scoped inspection (`rtk git diff -- <paths>`, scoped `rtk rg`).
- In PowerShell scripts/wrappers where automatic hook rewriting is unsupported, call explicit `rtk git ...`/`rtk rg ...`; prefer Serena symbol retrieval over full-file reads. Preserve complete scoped diagnostics when required for correctness, security reviews or debugging.
- Verify with targeted tests first; run broader suites when justified. Never mark work done without proof. Never weaken/delete tests or hide deprecations.
- Fix bugs autonomously from logs/errors/tests. Keep scope minimal, avoid unrelated refactors, avoid unnecessary subagents.
- After user corrections, append a concise pattern to `tasks/lessons.md` (do not rewrite the file).
- Session handoff: read/update `tasks/handoff.md` using only objective, completed work, modified files, key decisions, remaining tasks, test results, blockers.

## Repository Orientation
- Backend: FastAPI `app/main.py`; routers `app/routes/`, services `app/services/`, models `app/models*.py`, workers `app/workers/`, bootstrap `init_db.py`/`alembic/`.
  - Phase 5 extraction order must stay intact: `org_admin.py` composes `org_admin_communications.py`, `org_admin_referrals.py`, `org_admin_forms.py`, `org_admin_bookings.py` + `org_admin_shared.py`; `super_admin.py` composes `super_admin_organizations.py`, `super_admin_documents.py`, `super_admin_cards.py` (both routers) + `super_admin_shared.py`; `join.py` composes `join_renewal.py`, `join_signup.py` + `join_shared.py`. Parent modules re-export moved names. Validate with `tests/test_phase5_route_contract.py`.
- Frontend: React + TypeScript + Vite `frontend/src/main.tsx`, `App.tsx`. Single API facade `frontend/src/lib/api.ts` re-exports `frontend/src/lib/api/`; shared HTTP/cache/auth/invalidation only in `api/http.ts`, `lib/swrCache.ts`, `lib/authCacheSync.ts`. Pages in `pages/`, shared UI in `components/`; org-admin booking/form utilities in `pages/org-admin/components/{bookings,forms}/`.
- Tests: Python `tests/`; Vitest `*.test.ts(x)` beside sources. PostgreSQL tests need `APP_ENV=test`, disposable `stock_tests` DB, `--noconftest`; see `PRE_RELEASE_REVIEW.md` only if needed. Characterization snapshots: `tests/test_phase5_route_contract.py`, `frontend/src/lib/api.facade.test.ts`, `pages/org-admin/components/{bookings/bookingUtils,forms/formWorkspaceUtils}.test.ts`.
- Deploy/build: `Dockerfile`, `Dockerfile.affiliation-video-worker`, `docker/evolution-lite/Dockerfile`, `.github/workflows/deploy-hetzner.yml`, `scripts/`. CI gates: `test-frontend`, `test-backend`, `test-postgres`.
- Video renderer: `video-renderer/services/welcome-video/` (Remotion + ffmpeg); canonical assets in `assets/`, generated `public/` copies ignored; worker `app/services/affiliation_video.py`.
- Historical docs (`TECHNICAL_AUDIT.md`, `OPTIMIZATION_PROGRESS.md`, `PHASE_*.md`, `PRE_RELEASE_REVIEW*.md`, `RELEASE_*_REPORT.md`, `DEPLOY.md`): do not auto-load; verify findings against current code.

## Canonical Implementations and Compatibility
- Modulistica V1–V4 uses `app/models_modulistica.py`, `app/routes/modulistica{,_catalog}.py`, and `app/services/modulistica/`. Keep the frozen seed in `catalog_v1.py` reproducible for Alembic and create_all. Add variables to the explicit registry and resolver only. Never evaluate template expressions, expose uploads or give Super Admin access to tenant documents.
- SPA entry points are `frontend/src/pages/modulistica/Modulistica.tsx` and `frontend/src/lib/api/modulistica.ts` via the shared facade. See `docs/ARCHITECTURE.md` for worker, retention and test instructions. Test `tests/test_modulistica.py`, `tests/test_modulistica_postgres.py`, `Modulistica.test.tsx`, member detail and API facade. Run `scripts/modulistica_smoke.py` with the built SPA and isolated PostgreSQL.
- Active communications UI: `pages/org-admin/components/communications/MessagesComposerHub.tsx` (`MessagesHub`). Removed dead code: old `MessagesHub.tsx`, `apiClient.ts`, `SceneBackground.tsx`, `Register.tsx`, old auth subgraph.
- No parallel frontend API wrapper; no direct `fetch` in domain modules for backend requests — use shared HTTP client.
- Never change route URL paths, methods, FastAPI dependencies, authorization, tenant isolation, transaction boundaries, or route registration order during extraction. Keep parent re-exports; update snapshots only for intentional contract changes.
- Extracted React presentation must preserve DOM, CSS classes, navigation, cache keys, optimistic updates; hooks/state rewrites need equivalence tests.
- Shared UTC helpers: `app/time_utils.py`; naive `DateTime` columns store UTC. Use Europe/Rome only at calendar/display boundaries (e.g. `as_rome_datetime` in `app/services/annual_memberships.py`).
- Reproducible Python installs: `requirements.lock` (web + video worker). Evolution Lite: pinned `npm ci` + `scripts/patch_evolution_lite.js` (keep in image path filters).
- Keep operator/security modules unless owner/runbook confirms: `app/services/paper_card_exceptions.py`, `app/maintenance.py`, `app/workers/low_cards_alerts.py`, shared-scope migration script/service pair.
- `app/routes/admin.py` removed; `/admin` is SPA demo, privileged access via MFA-protected routes. No new migrations in Phases 3–5. Phase 5 is partial: auth routers, forms workspace state, remaining monolithic routes deferred; do not start Phase 6 unless explicitly requested.

## Commands
Run from repo root. Windows: `.venv\Scripts\python.exe scripts\test_env.py`; Linux/CI: `python scripts/test_env.py`.

```powershell
python scripts/test_env.py up          # start/reuse isolated PG (127.0.0.1:55432/stock_tests) + migrations
python scripts/test_env.py status      # provider, state, URL, schema revision
python scripts/test_env.py down        # stop PG (keep .test-env data)
python scripts/test_env.py reset       # drop/recreate stock_tests + migrations
python scripts/test_env.py backend [tests...]    # targeted SQLite tests (default route contract)
python scripts/test_env.py postgres [tests...]   # PG integration suites, auto-start, 0 skips
python scripts/test_env.py frontend [files...]   # typecheck + targeted Vitest (`--all` for full)
python scripts/test_env.py validate    # compileall + full backend + PG + frontend tests/build
python scripts/test_env.py --verbose validate    # full output; failures always print diagnostics
```

- Frontend manual: `cd frontend; npm ci; npm run typecheck; npm run test:run -- --maxWorkers=4 --reporter=dot; npm run build` (update `frontend/package-lock.json` with `package.json`; output `frontend/dist`).
- Backend manual: `.\.venv\Scripts\python.exe -m pytest -q -rs`; `.\.venv\Scripts\python.exe -m compileall -q app init_db.py scripts`.
- PostgreSQL env is loopback-only `stock_tests`; never point tests at production. Persistent binaries/data/logs live in ignored `.test-env/`.
- Video smoke (ffmpeg required), from `video-renderer/services/welcome-video`: `AUDIO_SOURCE=local node dist/renderHud.cjs --orgId smoke --orgName "ASSONAM SMOKE" --mode review --template personalized --output out/smoke.mp4`.

## Security and Correctness Rules
- Derive tenant/organization scope from server-side authenticated sessions; never trust client `org_id` for authorization. Preserve role, active-org, session-revocation and MFA checks.
- Preserve idempotency, payment state monotonicity, card allocation locks, transactional integrity, append-only audit/accounting.
- Preserve cache scope by role/identity/organization, selective invalidation, logout/401/403 cleanup, stale-response blocking.
- Never weaken/delete tests for a green suite; add regression tests. No warning filters to hide deprecations.
- Never commit secrets, `.env.*`, `output/`, `secrets/`, generated uploads, caches, `test-results/`, temporary renderer artifacts. Use fixtures/placeholders.
- Schema changes via Alembic only; no migrations unless necessary and in scope.
- No production config changes, destructive production commands, or push/deploy without explicit authorization. Ephemeral isolated containers/DBs OK if cleaned up.

## Core Principles
- **Simplicity First** — minimal impact, root-cause fixes, senior standards.
