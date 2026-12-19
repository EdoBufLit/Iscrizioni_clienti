# ASSO.N.A.M. Final Architecture and Production Readiness Audit

The [release readiness report](RELEASE_3_READINESS.md) supersedes this audit's validation and deployment status. It covers the live read-only inventory, comparison with the deployed commit and the corrected migration.

19 December 2026 · `Main` at `07e0ea983c8dcd4ca5ec42e617396fc1a2d56e5a` plus uncommitted changes

## Decision

**Phase 5 implementation complete for the requested boundaries. Release remains conditional.** Both admin entry modules compose routers and preserve legacy imports. The booking and forms pages delegate state, requests, mutations and navigation to workspace hooks and actions. None of the three remaining backend import cycles appear in the final static graph. The measured reduction concerns concentrated responsibilities. Total source lines grew as explicit interfaces, hooks and domain modules were added.

The earlier audit corrected the PostgreSQL migration chain and proved a direct empty-database upgrade through `20261207_01_manual_bool`. This pass preserved those fixes and reused the existing isolated database. No production access, infrastructure change or deployment was performed.

## Three-point comparison

`scripts/audit_architecture_metrics.py` counts physical lines of production Python, TypeScript and JavaScript under the two source roots. It excludes test/spec files, dependency and build directories. The baseline is Git revision `85cabf57cd32c50868c0175d4e20687d7eb2ef2c`. The previous audit is the saved three-cycle worktree snapshot (`.test-env/architecture-metrics.json`, 01:50 local time). The last column measures the completed working tree. Local snapshots and logs are ignored by Git. The middle column is recorded here because the previous worktree was never committed.

| Measure | Original | Previous audit | Final |
|---|---:|---:|---:|
| Backend files / lines | 195 / 77,800 | 218 / 78,434 | 248 / 79,348 |
| Backend files over 500 / 1,000 / 2,000 lines | 38 / 14 / 4 | 47 / 19 / 3 | 47 / 19 / 1 |
| Frontend files / lines | 245 / 75,469 | 286 / 72,721 | 317 / 74,547 |
| Frontend files over 500 / 1,000 / 2,000 lines | 32 / 15 / 7 | 34 / 13 / 3 | 32 / 11 / 1 |
| Python modules / import edges | 194 / 1,060 | unavailable | 247 / 1,475 |
| Cyclic strongly connected components | 5 | 3 | 0 |

The backend root also contains one TSX file. It contributes to source sizes only. The Python graph includes local imports in function bodies. Dynamic imports, database dependencies and frontend cycles are outside this measure. The regression test in `tests/test_phase5_dependencies.py` rebuilds the application graph.

### Selected module sizes

| Module | Original | Previous audit | Final |
|---|---:|---:|---:|
| `app/routes/org_admin.py` | 9,633 | 2,257 | 349 |
| `app/routes/super_admin.py` | 5,222 | 1,284 | 218 |
| `app/routes/affiliation.py` | 2,797 | 2,797 | 1,516 |
| `app/models.py` | 3,564 | 3,565 | 2,258 |
| `app/services/membership_payments.py` | 983 | 983 | 555 |
| `app/services/renewals.py` | 1,442 | 1,442 | 1,171 |
| `frontend/src/lib/api.ts` | 7,673 | 51 | 51 |
| `OrgAdminBookings.tsx` | 3,216 | 1,607 | 219 |
| `OrgAdminForms.tsx` | 3,569 | 1,930 | 44 |
| `Iscrizione.tsx` | 2,185 | 2,185 | 1,692 |
| `MessagesComposerHub.tsx` | 2,077 | 2,077 | 1,878 |
| `OrganizationManageModal.tsx` | 2,530 | 2,530 | 2,388 |

The booking directory now contains 24 production modules totaling 4,200 lines and forms has 25 totaling 4,552. The API facade delegates to 25 modules totaling 7,839 lines. Page size alone overstates the reduction in overall code.

### Complexity and function span

Each cell gives the AST branch score and physical span. The score starts at one and adds one per conditional, loop, exception handler, conditional expression or match, including nested definitions. Class scores aggregate methods. The previous size snapshot did not store AST scores. The intermediate column comes from the later two-cycle checkpoint (`metrics-final-impl.json`, 03:09), before these functions were decomposed. That checkpoint had 223 backend files / 78,790 lines, 288 frontend files / 72,904 lines and 222 Python modules / 1,370 edges. Exact three-cycle complexity cannot be reconstructed from line counts.

| Python definition | Original | Intermediate | Final |
|---|---:|---:|---:|
| `run_shared_scope_migration` | 52 / 397 | 52 / 397 | 36 / 295 |
| `api_join_submit_multipart` | 40 / 532 | 35 / 506 | 24 / 448 |
| `decorate_rendered_email` | 31 / 271 | 31 / 271 | 21 / 245 |
| `EvolutionLiteClient` (class) | 41 / 340 | 41 / 340 | 41 / 340 |

The email score uses the same AST rule directly because it fell below the top 20. Conflict classification, overlap and projection checks now have their own functions. Signup isolates payment terms and fiscal-code validation. Email rendering isolates action selection. The remaining signup handler keeps its ordered persistence and rollback flow together. The largest function score is now 36. The highest class score belongs to one provider client.

## Phase 5 acceptance

| Area | Result and evidence |
|---|---|
| Frontend API and read contracts | Complete for the plan. The shared client, cache and authentication entry points remain in place. The facade test freezes the runtime exports. Read-contract tests compare generated TypeScript and selected OpenAPI schemas. |
| Org Admin | Complete. Authentication and MFA, member operations, documents, uploads, imports, exports, settings, metrics, cards, accounting archive, audit and notifications have domain routers alongside communications, referrals, forms and bookings. The ledger retains its independent mount. The quote router is included through `renewals.py` to preserve its original position. |
| Super Admin | Complete. The parent composes authentication, members, administrators, integrations, maintenance, registration, organizations, documents, cards, email and audit. The association aliases remain in place. `affiliation.py` re-exports the review and association routers from `super_admin_affiliations.py`. |
| Route compatibility | Verified for the characterized surfaces. `test_phase5_route_contract.py` freezes ten router sequences, including paths, methods, endpoint names and dependencies. It also checks static routes before parameterized ones, accounting mounts and administrator re-exports. Signup and renewal retain the join entry point. |
| Bookings | Complete. `useBookingWorkspace` composes state, agenda, filtering and navigation, assignments, requests and room-map behavior. Separate actions manage events, rooms and manual bookings. Agenda, detail, room sections and dialogs render through typed props. Tests exercise lazy loading, room and table editing, optimistic updates and recovery. |
| Forms | Complete. `useFormWorkspace` composes state, navigation, editor, builder, booking mapping, submissions, saving and card actions. Catalog, editor, dialogs, builder, design, settings and response views have separate boundaries. Tests cover stale responses, reuse of saved field IDs, pagination, visibility rules and card actions. |
| Persistence and workflow safety | Verified within test coverage. A registry fingerprint covers mapped classes, columns, keys and relationships. Renewal access and email rendering have characterization tests. The PostgreSQL suite exercises the existing transaction and concurrency behavior. No new schema revision, authorization policy or lock protocol was introduced for this completion. |
| Other large modules | Reviewed. Organization settings drafts, message drafts, signup fields and form helpers are separate. Model, affiliation, payment, renewal and migration responsibilities are narrowed as described above. Further splits require a distinct domain boundary. |
| Dependency cycles | Complete for the Python graph. The regression test requires zero cyclic components. |
| Warnings | Investigated with no filters added. Remaining categories and limitations are recorded below. |

### Dependency direction

- The original email-template / managed-renewal and room / booking / capacity loops were already gone at the previous audit. Shared booking event writes take the caller's session.
- The allocation / availability / lifecycle cluster now depends on `card_allocation_lock.py` for shared locking. Callers retain control of transaction scope.
- The database / models / wallet cluster uses one declarative registry in `model_base.py`. Shared types and organization, member, payment and booking mappings are independent of the facade. Wallet change tracking and the session flush listener stay with the mapped records. The sync service handles delivery.
- The member / payment / renewal / accounting cluster now shares access rules, member action locking, payment policy, balances, card holds and provider operations. Fulfillment delegates to renewal and temporary issuance. Campaign state changes also have a shared module. These dependencies remove the need for reciprocal service imports.

## Warning investigation

The previous audit reported **11,435** backend warnings. The final full backend invocation emitted **18**, a reduction of 11,417 (99.84%). The runner overwrites its log. The exact per-family distribution of the 11,435 run is unavailable. A retained adjacent pytest log (`phase5backendfinal.log`, 11,430 warnings) and the intermediate 74-warning run allow the following attribution. Counts from different runs are kept separate.

| Family | Adjacent run | Intermediate | Final | Action or reason retained |
|---|---:|---:|---:|---|
| Deprecated UTC creation | 11,379 | 47 | 0 | The adjacent log had 6,381 in application code, 4,944 in tests, 7 in migrations and 47 in SQLAlchemy default invocation. Shared UTC helpers preserve naive UTC in database columns. Wallet column defaults were the source of the last 47. |
| SQLite expression-index reflection | 20 | 14 | 14 | The paper-card migration inspects ordinary SQLite indexes with PRAGMA. SQLAlchemy constraint inspection, Alembic batch reflection and test inspection still report the expression index. The migration preserves its SQL and the tests compare the index before and after. Replacing table reflection or removing the index would put compatibility at risk. |
| Duplicate OpenAPI operation IDs | 9 | 9 | 3 | The member bulk fixture re-mounted six already nested routes. Removing its extra registration exercises the actual app. Two GET/HEAD artwork handlers and the multi-method API fallback still share one ID per handler. Changing these IDs or splitting methods affects the public schema or route order. |
| Starlette TestClient / httpx | 1 | 1 | 1 | The installed integration warns during import. Changing the test transport requires separate dependency and compatibility validation. |
| Pillow pixel API / httpx raw bodies | 19 | 2 | 0 | Artwork tests use supported color inspection. Webhook tests send raw data through `content=`. |
| SQLAlchemy identity map | 1 | 1 | 0 | After deletion in a separate session the fixture expunges the old organization before SQLite can reuse its primary key. |
| Empty pytest match | 1 | 0 | 0 | The redundant empty pattern no longer appears. |
| **Total** | **11,430** | **74** | **18** | No warning suppression was added. |

## Validation and limitations

The completion pass invoked `.venv\Scripts\python.exe scripts/test_env.py validate` once. It stopped at a randomized audit fixture. The remaining stages ran individually with the existing environment. These results do not constitute a second green end-to-end run.

| Check | Observed result |
|---|---|
| Focused checks before final validation | 238 backend tests, 33 PostgreSQL tests and 58 frontend tests passed in the recorded targeted runs. |
| Python compileall | Passed. |
| Backend pytest | 1,591 passed, 16 skipped, 1 failed, 18 warnings. The failed ingest audit test generated a ten-digit suffix that matched the phone-number redactor. |
| Focused correction | 7/7 audit registry tests passed after giving ordinary fixture suffixes a letter prefix and adding a case requiring a phone-like label to stay hidden while preserving the organization ID. Production redaction and existing assertions are unchanged. |
| PostgreSQL | `scripts/test_env.py postgres` reused loopback `stock_tests` at `20261207_01_manual_bool`. 53 passed, zero skipped, one TestClient warning. |
| Frontend | `scripts/test_env.py frontend --all` passed typecheck and 749 tests in 113 files. React Router future flags, React test synchronization and a controlled-input warning remain visible. |
| Production build | `npm --prefix frontend run build` passed. Vite reports the large GrapesEmailBuilder chunk. The PWA precache contains 15 entries. |
| Whitespace | `git diff --check` passed. |

Of the 16 default-suite skips, 12 require the separate PostgreSQL environment, two require the OpenSSL CLI, one requires symlinks and one requires Linux supervisor process cleanup. The database suite had no skips. The other four cases remain unverified here.

## PostgreSQL corrections preserved

- The manual-member boolean default uses a dialect-compatible expression. Release testing showed that removing it allowed implicit inserts to produce NULL in the legacy schema. The unreleased revision `20261207_01_manual_bool` now preserves the false default, repairs a missing default on PostgreSQL and leaves SQLite unchanged.
- Member card year backfill selects SQLite `strftime` or PostgreSQL `EXTRACT`. The card batch flag and repair migrations preserve the corrected boolean defaults and backfill.
- The prior clean installation proof used Alembic directly on an empty disposable database without initialization or stamping. This pass reused the migrated service as requested. A head check on that service provides separate evidence from the earlier clean installation.

## Scope and release checks

- The public API, database schema, session and tenant rules, transaction boundaries, lock acquisition and idempotency semantics were constraints. No global session-policy merger, transaction redesign, sync-to-async conversion or new response contract rollout was attempted. These would require separate behavioral changes. CSS, PWA and Phase 6 work remain outside this request.
- The remaining model facade combines mappings still consumed together. Organization management coordinates shared editing and submission state across sections. Public and member endpoints, WhatsApp synchronization and the provider client retain their current workflow boundaries. No evidence here warrants splitting them by size alone.
- Earlier Phase 1–4 evidence for loading and read performance, reproducible builds, runtime cleanup and security work remains in `OPTIMIZATION_PROGRESS.md`. Browser benchmarks, container builds, live providers and distributed Redis behavior were not repeated.
- Release requires staging verification of upload locations and response headers through the real proxy, Linux process-tree cleanup, and confirmation of the frontend, backend and PostgreSQL CI gates. Also verify the OpenSSL and symlink cases in a capable environment.
- During rollout, confirm the migration head, startup health, lock waits and pool timeouts. Watch authentication and authorization failures, tenant-level API errors, booking and form requests, worker retries, resource use and upload visibility.

## Appendix · Twenty largest production modules per source root

Each column is ranked independently by physical lines. Paths are relative to the source root.

### `app/`

| Original | Lines | Previous audit | Lines | Final | Lines |
|---|---:|---|---:|---|---:|
| `routes/org_admin.py` | 9,633 | `models.py` | 3,565 | `models.py` | 2,258 |
| `routes/super_admin.py` | 5,222 | `routes/affiliation.py` | 2,797 | `routes/public.py` | 1,864 |
| `models.py` | 3,564 | `routes/org_admin.py` | 2,257 | `routes/org_admin_members.py` | 1,850 |
| `routes/affiliation.py` | 2,797 | `routes/public.py` | 1,863 | `services/whatsapp_sync.py` | 1,812 |
| `routes/public.py` | 1,863 | `routes/org_admin_members.py` | 1,849 | `routes/member.py` | 1,750 |
| `services/whatsapp_sync.py` | 1,850 | `services/whatsapp_sync.py` | 1,812 | `routes/org_admin_communications.py` | 1,681 |
| `routes/member.py` | 1,749 | `routes/member.py` | 1,749 | `services/forms.py` | 1,532 |
| `services/forms.py` | 1,532 | `routes/org_admin_communications.py` | 1,680 | `routes/affiliation.py` | 1,516 |
| `routes/join.py` | 1,471 | `services/forms.py` | 1,532 | `routes/super_admin_documents.py` | 1,302 |
| `services/renewals.py` | 1,442 | `services/renewals.py` | 1,442 | `routes/join_signup.py` | 1,301 |
| `services/bookings.py` | 1,269 | `routes/super_admin_documents.py` | 1,301 | `services/bookings.py` | 1,269 |
| `services/whatsapp_automation.py` | 1,140 | `routes/join_signup.py` | 1,286 | `services/renewals.py` | 1,171 |
| `utils.py` | 1,138 | `routes/super_admin.py` | 1,284 | `services/whatsapp_automation.py` | 1,140 |
| `services/email_templates.py` | 1,080 | `services/bookings.py` | 1,268 | `utils.py` | 1,138 |
| `services/membership_payments.py` | 983 | `services/whatsapp_automation.py` | 1,140 | `routes/org_admin_bookings.py` | 1,106 |
| `services/shared_scope_migration.py` | 950 | `utils.py` | 1,138 | `services/email_templates.py` | 1,077 |
| `services/email_campaigns.py` | 927 | `routes/org_admin_bookings.py` | 1,105 | `routes/super_admin_organizations.py` | 1,072 |
| `routes/membership_payments.py` | 819 | `routes/super_admin_organizations.py` | 1,071 | `routes/super_admin_affiliations.py` | 1,060 |
| `services/whatsapp_evolution.py` | 806 | `services/email_templates.py` | 1,070 | `routes/org_admin_auth.py` | 1,004 |
| `services/member_accounting.py` | 803 | `services/membership_payments.py` | 983 | `services/shared_scope_migration.py` | 980 |

### `frontend/src/`

| Original | Lines | Previous audit | Lines | Final | Lines |
|---|---:|---|---:|---|---:|
| `lib/api.ts` | 7,673 | `pages/super-admin/components/OrganizationManageModal.tsx` | 2,530 | `pages/super-admin/components/OrganizationManageModal.tsx` | 2,388 |
| `pages/org-admin/OrgAdminForms.tsx` | 3,569 | `pages/Iscrizione.tsx` | 2,185 | `pages/org-admin/components/communications/MessagesComposerHub.tsx` | 1,878 |
| `pages/org-admin/OrgAdminBookings.tsx` | 3,216 | `pages/org-admin/components/communications/MessagesComposerHub.tsx` | 2,077 | `pages/org-admin/OrgAdminSettings.tsx` | 1,824 |
| `pages/org-admin/components/communications/MessagesHub.tsx` | 3,040 | `pages/org-admin/OrgAdminForms.tsx` | 1,930 | `pages/Iscrizione.tsx` | 1,692 |
| `pages/super-admin/components/OrganizationManageModal.tsx` | 2,530 | `pages/org-admin/OrgAdminSettings.tsx` | 1,824 | `pages/Affiliazione.tsx` | 1,608 |
| `pages/Iscrizione.tsx` | 2,185 | `pages/Affiliazione.tsx` | 1,608 | `pages/super-admin/SuperAdminAffiliations.tsx` | 1,345 |
| `pages/org-admin/components/communications/MessagesComposerHub.tsx` | 2,077 | `pages/org-admin/OrgAdminBookings.tsx` | 1,607 | `pages/super-admin/components/SuperAdminAccountingWorkspace.tsx` | 1,262 |
| `pages/org-admin/OrgAdminSettings.tsx` | 1,824 | `pages/super-admin/SuperAdminAffiliations.tsx` | 1,345 | `pages/org-admin/OrgAdminMemberDetail.tsx` | 1,097 |
| `pages/Affiliazione.tsx` | 1,608 | `pages/super-admin/components/SuperAdminAccountingWorkspace.tsx` | 1,262 | `pages/org-admin/components/communications/GrapesEmailBuilder.tsx` | 1,069 |
| `pages/super-admin/SuperAdminAffiliations.tsx` | 1,345 | `pages/org-admin/OrgAdminMemberDetail.tsx` | 1,097 | `pages/super-admin/SuperAdminOrganizations.tsx` | 1,016 |
| `pages/super-admin/components/SuperAdminAccountingWorkspace.tsx` | 1,262 | `pages/org-admin/components/communications/GrapesEmailBuilder.tsx` | 1,069 | `pages/org-admin/components/communications/WhatsAppAutomationsHub.tsx` | 1,012 |
| `pages/org-admin/OrgAdminMemberDetail.tsx` | 1,097 | `pages/super-admin/SuperAdminOrganizations.tsx` | 1,016 | `lib/api/communications.ts` | 989 |
| `pages/org-admin/components/communications/GrapesEmailBuilder.tsx` | 1,069 | `pages/org-admin/components/communications/WhatsAppAutomationsHub.tsx` | 1,012 | `pages/org-admin/components/communications/WhatsAppHub.tsx` | 974 |
| `pages/super-admin/SuperAdminOrganizations.tsx` | 1,016 | `lib/api/communications.ts` | 989 | `pages/org-admin/OrgAdminMembers.tsx` | 953 |
| `pages/org-admin/components/communications/WhatsAppAutomationsHub.tsx` | 1,012 | `pages/org-admin/components/communications/WhatsAppHub.tsx` | 974 | `components/forms/FormPublicCanvas.tsx` | 873 |
| `pages/org-admin/components/communications/WhatsAppHub.tsx` | 974 | `pages/org-admin/OrgAdminMembers.tsx` | 953 | `pages/org-admin/OrgAdminAttendance.tsx` | 740 |
| `pages/org-admin/OrgAdminMembers.tsx` | 953 | `components/forms/FormPublicCanvas.tsx` | 873 | `lib/api/bookings.ts` | 731 |
| `components/forms/FormPublicCanvas.tsx` | 873 | `pages/org-admin/OrgAdminAttendance.tsx` | 740 | `components/onboarding/OnboardingTour.tsx` | 730 |
| `components/onboarding/OnboardingTour.tsx` | 794 | `lib/api/bookings.ts` | 731 | `components/forms/builder/FormBuilder.tsx` | 671 |
| `pages/org-admin/OrgAdminAttendance.tsx` | 740 | `components/onboarding/OnboardingTour.tsx` | 730 | `pages/super-admin/SuperAdminDocuments.tsx` | 671 |
