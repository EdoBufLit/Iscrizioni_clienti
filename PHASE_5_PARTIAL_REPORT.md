# ASSO.N.A.M. · Fase 5 — Report parziale del primo incremento di modularizzazione

**16 dicembre 2026 · base `Main` `07e0ea9` (release Fasi 3–4 `7fdd7c4`) · modifiche locali non committate, nessun push/deploy, Fase 6 non avviata**

Questo incremento realizza le estrazioni architetturali a rischio basso/medio descritte in [`PHASE_5_ARCHITECTURE_PLAN.md`](PHASE_5_ARCHITECTURE_PLAN.md). Tutte le ottimizzazioni delle Fasi 1–4 sono preservate: confini Suspense, sessione e cache condivisa, invalidazioni selettive, filtri coda, proiezioni leggere, indici logici, import/export streaming, build riproducibili e controlli di sicurezza non sono stati modificati. Non sono stati cambiati URL, payload, schema DB, design, dipendenze o configurazione di produzione.

## 1. Interventi completati

| Intervento | Esito | Sintesi |
|---|---|---|
| Analisi architetturale | **Completato** | Mappa domini/dipendenze/responsabilità, metriche file principali, cicli Python esistenti, confini naturali e perimetro in `PHASE_5_ARCHITECTURE_PLAN.md` |
| Test di caratterizzazione | **Completato** | Snapshot route FastAPI effettivo (inclusi router annidati), snapshot export runtime client API, test utility estratte pre/post |
| Modularizzazione client API | **Completato** | `frontend/src/lib/api.ts` ridotto a facade (51 righe) con 25 moduli di dominio; client HTTP unico, cache/auth/invalidazione condivisi invariati; 324 export runtime preservati |
| Modularizzazione backend — `org_admin.py` | **Completato** | 80 route handler estratti in 4 subrouter (comunicazioni, referral, form, prenotazioni/sale/mappa) + helper condivisi; ordine registration e snapshot invariati |
| Modularizzazione backend — `super_admin.py` | **Completato** | 54 route handler (58 registrazioni, inclusi alias `/api/admin`) estratti in 3 subrouter (organizzazioni, documenti/contabilità, tessere/lotti/crediti) + helper condivisi; auth lasciata nel parent |
| Modularizzazione backend — `join.py` | **Completato** | Pagine in `join.py`; rinnovi pubblici in `join_renewal.py`; iscrizione start/continue/submit in `join_signup.py`; helper/log in `join_shared.py` |
| Modularizzazione frontend — `OrgAdminBookings.tsx` | **Completato** | Estratti tipi, utility pure, primitive e 6 componenti di presentazione/sezione; componente principale ridotta da 3.274 a 1.727 righe senza cambiare DOM/CSS/stato/cache |
| Modularizzazione frontend — `OrgAdminForms.tsx` | **Parziale/intenzionale** | Estratti tipi, utility pure e icona tab (3 moduli, 521 righe); workspace React lasciato intatto e dichiarato come rinvio |
| Documentazione | **Completato** | `PHASE_5_ARCHITECTURE_PLAN.md`, questo report, aggiornamento `OPTIMIZATION_PROGRESS.md`, `AGENTS.md`, `tasks/todo.md` |

### Verifiche di equivalenza automatiche

- **AST backend**: tutti i 265 def top-level di `org_admin.py`, i 168 di `super_admin.py` e i 34 di `join.py` sono presenti dopo l'estrazione con AST identico; l'unica differenza intenzionale è `logger`, ricreato nei moduli `_shared` con lo stesso nome logger (`app.routes.*`) per preservare log e caplog esistenti.
- **AST frontend**: tutti i 533 statement top-level di `api.ts`, i 60 di `OrgAdminBookings.tsx` e i 45 di `OrgAdminForms.tsx` sono presenti; `api.ts` ha 0 differenze di contenuto, Bookings/Forms differiscono solo per `export` aggiunto/commento di testata (nessuna modifica di corpo).
- **Route contract**: `tests/test_phase5_route_contract.py` confronta numero e SHA-256 di path/metodi/endpoint/dipendenze FastAPI in ordine effettivo, inclusi i router inclusi annidati; superato prima e dopo ogni estrazione. Verificati anche gli ordini static-before-dynamic (`forms/summary` prima di `forms/{form_id}`, `members/imports` prima di `members/{member_id}`, `bookings/agenda/day` prima di `bookings/{booking_id}`, `join/continue` prima di `join/{org_slug}`).
- **Facade API**: `frontend/src/lib/api.facade.test.ts` congela i 324 export runtime e verifica `apiFetch`; typecheck e test completi verdi.

## 2. Mappa dei moduli estratti

### 2.1 Client API (`frontend/src/lib/api/`)

`frontend/src/lib/api.ts` è ora una facade di 51 righe che riesporta gli stessi nomi (tipi inclusi) e mantiene `export { invalidateSwrCache, readCachedApi, subscribeApiCache } from "./swrCache"`.

| Modulo | Righe | Responsabilità |
|---|---:|---|
| `http.ts` | 135 | unico client HTTP (`apiFetch`), alias interno `fetch`, invalidazione cache selettiva/globale, `AuthError`, `parseApiErrorDetail`, `shareAuthRequest`, `downloadAuthenticatedFile`, `resolveClientVersion` |
| `public.ts` | 206 | organizzazioni pubbliche, capability, municipality, ingest Pienissimo |
| `memberAuth.ts` | 220 | login/registrazione socio, magic link, join, `whoami`, logout |
| `member.ts` | 471 | profilo, documenti, onboarding, contatti, prenotazioni e notifiche socio |
| `membership.ts` | 280 | checkout/status pagamenti, rinnovi annuali, quote center |
| `orgAdminAuth.ts` | 222 | autenticazione/MFA/sessioni Org Admin |
| `orgAdminOrganization.ts` | 426 | organizzazione, impostazioni tessera, Stripe demo, upload asset/statuto |
| `communications.ts` | 989 | impostazioni comunicazioni, WhatsApp, campagne, template, asset, automazioni |
| `forms.ts` | 614 | form/sondaggi, campi, risposte, export, form pubblici |
| `bookings.ts` | 731 | prenotazioni, agenda, sale, tavoli, mappa, serate |
| `metrics.ts` | 72 | metriche Org Admin e analytics |
| `referrals.ts` | 137 | referral e ruota premi |
| `members.ts` | 433 | elenco/dettaglio soci, pagamenti manuali, import, correzione tipo tessera |
| `attendance.ts` | 202 | presenze, check-in, postazioni |
| `cards.ts` | 194 | stock/movimenti tessere e rifornimenti |
| `superAdminAuth.ts` | 140 | login/MFA/sessioni Super Admin |
| `superAdminMembers.ts` | 102 | libro soci Super Admin |
| `superAdminOrganizations.ts` | 583 | organizzazioni, admin, chiavi integrazione, numerazione, provider WhatsApp, SumUp |
| `superAdminAccounting.ts` | 416 | documenti condivisi e contabilità Super Admin |
| `superAdminCards.ts` | 428 | lotti/tessere/crediti/rinnovo annuale |
| `affiliation.ts` | 453 | bozze, documenti, checkout e revisione affiliazioni |
| `sharedDocuments.ts` | 235 | documenti condivisi, archivio contabilità e notifiche Org Admin |
| `audit.ts` | 80 | registro attività e export CSV |
| `system.ts` | 20 | versione applicativa |
| `onboarding.ts` | 48 | stato e azioni tour guidato |

Nessun modulo importa `fetch` globale per chiamate applicative: usa il client condiviso `http.ts`. Le uniche dipendenze runtime tra moduli sono `forms -> bookings` (normalizzazione serie) e `superAdminMembers -> members` (helper correzione tipo tessera); nessun ciclo runtime.

### 2.2 Backend (`app/routes/`)

| File parent | Moduli estratti | Route handler | Righe dopo |
|---|---|---:|---:|
| `org_admin.py` | `org_admin_communications.py` (1.679 righe, 31 route), `org_admin_referrals.py` (614, 4), `org_admin_forms.py` (805, 17), `org_admin_bookings.py` (1.103, 28), `org_admin_shared.py` (77) | 80 | **5.850** (da 9.782) |
| `super_admin.py` | `super_admin_organizations.py` (1.071, 17 funzioni/20 registrazioni), `super_admin_documents.py` (1.301, 23), `super_admin_cards.py` (963, 15/15 con alias `/api/admin`), `super_admin_shared.py` (79) | 54 funzioni | **2.142** (da 5.222) |
| `join.py` | `join_renewal.py` (110, 4), `join_signup.py` (1.280, 3), `join_shared.py` (5) | 7 | **209** (da 1.471) |

I router estratti vengono inclusi nel parent nella posizione originale della prima route del blocco. `super_admin.py` include sia `sub.router` sia `sub.associations_router` per preservare l'ordine dei due prefissi. I parent importano e riesportano tutti i nomi spostati per compatibilità (`from app.routes.org_admin import ...`, test, monkeypatch sui moduli parent). Gli `auth_router` sono stati lasciati nel parent: l'estrazione dell'autenticazione è rinviata per vincolo di perimetro.

### 2.3 UI Org Admin (`frontend/src/pages/org-admin/`)

| File | Moduli estratti | Righe |
|---|---|---:|
| `OrgAdminBookings.tsx` | `components/bookings/bookingTypes.ts` (28), `bookingUtils.ts` (383), `bookingPrimitives.tsx` (71), `BookingEventSeriesPanel.tsx` (54), `AgendaSection.tsx` (340), `BookingRow.tsx` (54), `BookingQuickEdit.tsx` (131), `BookingControls.tsx` (114), `BookingDetailPanel.tsx` (395) | principale **1.727** (da 3.274); moduli 1.570 |
| `OrgAdminForms.tsx` | `components/forms/formWorkspaceTypes.ts` (39), `formWorkspaceUtils.ts` (446), `formWorkspacePresentation.tsx` (36) | principale **3.031** (da 3.569); moduli 521 |

`OrgAdminBookings.tsx` mantiene stato, caricamenti, effetti, chiamate API, navigazione URL e montaggio delle sezioni. I componenti estratti ricevono gli stessi callback/props e conservano identiche classi CSS, `data-booking-id`, struttura DOM, `BottomSheet`, gestione mobile e testi. `OrgAdminForms.tsx` mantiene intatto il workspace React (stato lista/editor/builder/design/risposte) e sposta solo utility, tipi e icona tab.

## 3. Metriche prima/dopo

| File/area | Prima (righe) | Dopo (righe) | Variazione |
|---|---:|---:|---:|
| `frontend/src/lib/api.ts` | 7.734 | 51 (facade) + 25 moduli = 7.888 | +154 righe totali (+2,0%) per import/export espliciti; 0 logica modificata |
| `app/routes/org_admin.py` | 9.782 | 5.850 + 4 moduli dominio/helper = 10.128 | file principale −40,2%; totale +3,5% per import per modulo |
| `app/routes/super_admin.py` | 5.222 | 2.142 + 4 moduli = 5.556 | file principale −59,0%; totale +6,4% |
| `app/routes/join.py` | 1.471 | 209 + 3 moduli = 1.604 | file principale −85,8%; totale +9,0% |
| `OrgAdminBookings.tsx` | 3.274 | 1.727 + 9 moduli = 3.297 | file principale −47,2%; totale +0,7% |
| `OrgAdminForms.tsx` | 3.569 | 3.031 + 3 moduli = 3.552 | file principale −15,1%; totale −0,5% |
| Export runtime `api.ts` | 324 | 324 | invariati |
| Route registrate snapshot | 149 / 14 / 83 / 7 / 11 / 9 (rolute) | identiche | hash invariati |

**Build frontend**: build produzione superata; `dist` 13.057.668 byte (prima 13.038.991, +18.677 B / +0,14%), JS `dist/assets` 6.755.207 B in 148 file (prima 6.745.679 B in 133 file, +9.528 B / +0,14%), CSS 712.353 B invariato. I 15 file JS aggiuntivi derivano dalla separazione in moduli condivisi tra route lazy; PWA generata (15 voci, 767,33 KiB misurati). Nessuna regressione funzionale o di configurazione PWA; il lieve aumento totale è il costo misurato della separazione dei moduli.

## 4. Test ed evidenze

### Suite complete (eseguite dopo tutte le estrazioni)

- **Backend**: `.venv\Scripts\python.exe -m pytest -q -rs` → **1.580 passati, 16 saltati, 0 falliti** in 221,63 s; warning 11.420 invariati. I 16 skip sono i test PostgreSQL/ambientali che si autoescludono su questa macchina (vedi sotto).
- **Frontend**: `npm run test:run -- --maxWorkers=4 --reporter=dot` → **742 passati in 111 file** (prima 734 in 108); 0 falliti.
- **Typecheck**: `npm run typecheck` superato.
- **Build**: `npm run build` superato (unico avviso preesistente chunk `GrapesEmailBuilder` 3,6 MB).
- **Compilazione Python e diff**: `python -m compileall -q app init_db.py scripts` e `git diff --check` superati.
- **PostgreSQL dedicata**: **non eseguita in questo ambiente**: non sono disponibili Docker, `psql`/`postgres` né distribuzioni WSL utilizzabili; i test PostgreSQL restano auto-esclusi nella suite completa (16 skip) e vanno eseguiti su un database `stock_tests` effimero in CI/ambiente autorizzato con il comando in `AGENTS.md`.

### Nuovi test di caratterizzazione (10 casi)

| Test | Casi | Copertura |
|---|---:|---|
| `tests/test_phase5_route_contract.py` | 2 | snapshot hash delle route effettive (path/metodi/endpoint/dipendenze/ordine) per i 6 router + ordine statico/parametrico |
| `frontend/src/lib/api.facade.test.ts` | 2 | 324 export runtime e presenza `apiFetch` |
| `frontend/src/pages/org-admin/components/bookings/bookingUtils.test.ts` | 3 | normalizzazione sezioni, date rail, slot, filtri/stati, fallback nomi/tavoli, draft dettagli e riepilogo serate |
| `frontend/src/pages/org-admin/components/forms/formWorkspaceUtils.test.ts` | 3 | slug/stati, draft e serializzazione, preview values e field draft, formattazione serate e email conferma |

### Test esistenti aggiornati (solo path di monkeypatch, asserzioni invariate)

- `tests/test_booking_read_regressions.py`: 2 patch `app.routes.org_admin._get_current_org_admin` → `app.routes.org_admin_bookings._get_current_org_admin`.
- `tests/test_join_auto_issue.py`: patch `app.routes.join_signup.issue_member_from_integration` (la route vive ora in `join_signup.py`; il vecchio import `join_routes.issue_member_from_integration` resta disponibile via re-export).
- `tests/test_membership_payments_sumup.py`: patch `app.routes.super_admin.verify_sumup_api_key` → `app.routes.super_admin_organizations.verify_sumup_api_key`.

Nessuna asserzione, fixture o copertura è stata rimossa o indebolita.

## 5. Decisioni architetturali adottate

1. **Facade unica per il client API**: i consumatori continuano a importare da `lib/api`; i moduli di dominio ricevono solo ciò che usano. `apiFetch` resta l'unico punto di invalidazione/cache/auth (`http.ts` importa `swrCache`, `authCacheSync`, `memberSnapshot`).
2. **Subrouter con inclusione posizionale**: in FastAPI 0.139 `include_router` registra un `_IncludedRouter` annidato; l'ordine effettivo è stato congelato con l'espansione ricorsiva dei router inclusi. Le route di dominio vengono incluse dove erano originariamente registrate, senza spostare `auth_router` né gli alias `/api/admin`.
3. **Helper per dominio + shared per consumer multipli**: i helper/serializer/modelli Pydantic usati da un solo blocco sono stati spostati nel modulo di dominio; quelli usati da più blocchi (autenticazione corrente, normalizzatori, serializer condivisi, logger) in `*_shared.py`. `org_admin.py`/`super_admin.py`/`join.py` riesportano tutti i nomi spostati per compatibilità esterna e test.
4. **Logger con nome preservato**: i moduli condivisi creano `logging.getLogger("app.routes.org_admin" | "app.routes.super_admin" | "app.routes.join")` invece di `__name__`, così caplog e nomi log restano identici.
5. **Nessuna modifica di stato React nel workspace Form**: le utility pure e i tipi sono estratti; il workspace (oltre 40 `useState` e handler intrecciati) resta nella pagina per evitare riprogettazioni non verificate.
6. **Componenti Bookings senza riscrittura**: i componenti di sezione sono spostati con props identiche; lo stato di pagina, gli effetti, l'abort/out-of-order, gli aggiornamenti ottimistici e la navigazione restano in `OrgAdminBookings.tsx`.

## 6. Rischi residui

1. **Test PostgreSQL non rieseguiti** in questo ambiente: la parità transazionale/concorrenza è coperta dalla suite SQLite e dai 1.580 test backend, ma il gate `test-postgres` va confermato in CI o su database effimero.
2. **Monkeypatch di nomi interni**: i test e eventuali script che patchano attributi interni del modulo parent (`app.routes.org_admin._get_current_org_admin`, `app.routes.join.issue_member_from_integration`, `app.routes.super_admin.verify_sumup_api_key`) devono ora puntare al modulo di dominio dove vive la funzione; i parent continuano a riesportare i nomi per gli import diretti. I test interni sono stati aggiornati; nessuna garanzia per patch esterni non tracciati.
3. **Chunk JS aggiuntivi**: la separazione del client API in moduli condivisi ha aumentato i file JS da 133 a 148 e il totale di +0,14% non compresso; monitorare il numero di richieste sulle route pubbliche/private prima di considerare un raggruppamento manuale in Vite.
4. **Moduli estratti ancora grandi**: `org_admin_communications.py` (1.679 righe), `super_admin_documents.py` (1.301), `join_signup.py` (1.280, con handler multipart ancora 532 righe), `org_admin_bookings.py` (1.103), `super_admin_organizations.py` (1.071). Sono domini separati ma contengono più responsabilità da scomporre in seguito con test dedicati.
5. **Cicli preesistenti nei servizi**: restano i 5 SCC Python (`booking_rooms`/`bookings`/`org_capacity`, `email_templates`/`managed_renewal_email`, `card_allocation`/`card_availability`/`card_lot_lifecycle`, il gruppo pagamenti/account/outbox, e la catena modelli/annual_memberships/card) — non toccati e da non risolvere senza test di concorrenza/contratto.
6. **CSS Bookings**: i moduli componenti non importano direttamente `OrgAdminBookings.css`; lo importa ancora `OrgAdminBookings.tsx` (unico entry della vista). Test/import diretti dei singoli componenti fuori dalla pagina non caricano quello stile, come già avveniva prima dell'estrazione.
7. **Nessuna verifica live/PostgreSQL**: come nelle fasi precedenti, nessun deploy, accesso live o misura di produzione; le metriche bundle sono locali.

## 7. Interventi ancora da completare (rinviati)

1. **Workspace React `OrgAdminFormsWorkspace`**: estrarre tab/sezioni (builder, design, impostazioni, risposte) e hook di dominio solo dopo aver definito un contratto di stato/props e test di equivalenza dedicati.
2. **Stato e caricamento `OrgAdminBookings`**: estrarre hook di dominio per giornata/filtri/out-of-order e separare editor/mappa, preservando i test esistenti su richieste iniziali, paginazione e aggiornamenti ottimistici.
3. **Restanti route monolitiche di `org_admin.py`**: soci/anagrafica, incassi/quote, upload e documenti condivisi (dipendono da helper condivisi e test di sicurezza/transazione); `super_admin.py`: auth, audit, integrazioni, manutenzione/annuale; `join.py`: ulteriore scomposizione dell'handler multipart in helper testati.
4. **Autenticazione/MFA**: estrazione dei router auth rimandata (perimetro esplicito) e deduplicazione sessione fra dipendenze S06.
5. **Contratti API Q04**: modelli di risposta/`response_model` per soci, agenda, errori; adattatori TypeScript verificati.
6. **Confini transazionali/lock S04–S06/D10/D11** e risoluzione cicli servizi con test PostgreSQL/concorrenza.
7. **Performance/cache**: eventuale riorganizzazione XLSX/job (D09), separazione consumatore worker (D12), indicatori/indici PostgreSQL D08 con workload reale.
8. **Frontend**: split CSS per ruolo e bonifica PWA legacy (U14) restano fuori perimetro; nessuna Fase 6 avviata.

## 8. File e dipendenze da analizzare per proseguire

| Area | File/entry point da leggere prima del prossimo incremento |
|---|---|
| Router Org Admin residui | `app/routes/org_admin.py`, `org_admin_shared.py`, `org_admin_accounting.py`, `org_admin_member_bulk.py`, `services/member_filters.py`, `services/booking_rooms.py`, `services/bookings.py`, `services/member_imports.py`, `services/member_exports.py` |
| Router Super Admin residui | `app/routes/super_admin.py`, `super_admin_shared.py`, `services/super_admin_auth.py`, `services/annual_memberships.py`, `services/card_lot_registry.py`, `services/numbering_scopes.py` |
| Join | `app/routes/join.py`, `join_shared.py`, `join_signup.py`, `join_renewal.py`, `app/routes/membership_payments.py`, `services/public_renewals.py`, `services/join*` |
| Client API | `frontend/src/lib/api.ts`, `frontend/src/lib/api/http.ts`, `swrCache.ts`, `authCacheSync.ts`, `dashboardCacheKeys.ts`; verificare dipendenze runtime `forms.ts -> bookings.ts`, `superAdminMembers.ts -> members.ts` prima di ampliare i domini |
| UI Bookings/Forms | `OrgAdminBookings.tsx` (stato 47 `useState` storici), `OrgAdminForms.tsx` (workspace ~40 `useState`), `components/bookings/*`, `components/forms/*`, test `OrgAdminBookings.agenda.test.tsx`, `OrgAdminBookings.optimistic.test.tsx`, `OrgAdminForms.test.tsx` |
| Caratterizzazione | `tests/test_phase5_route_contract.py`, `frontend/src/lib/api.facade.test.ts`, `pages/org-admin/components/bookings/bookingUtils.test.ts`, `pages/org-admin/components/forms/formWorkspaceUtils.test.ts` |

## 9. Raccomandazioni per il prossimo agente

1. Eseguire i test PostgreSQL dedicati su un ambiente effimero autorizzato (`APP_ENV=test`, DB `stock_tests`, `--noconftest`) prima di toccare transazioni, lock, pagamenti o allocazioni.
2. Per ogni nuovo blocco di route, aggiungere prima l'equivalenza allo snapshot `test_phase5_route_contract.py` o un test dedicato di ordine/metodo/dipendenze; non modificare gli hash esistenti se non per un cambio di contratto intenzionale.
3. Preferire un intervento per dominio: estrarre un blocco, eseguire test mirati + snapshot, poi aggiornare `OPTIMIZATION_PROGRESS.md`. Evitare di mischiare estrazione e cambi di logica.
4. Per `OrgAdminFormsWorkspace`, partire da uno stato/props esplicito e test di interazione esistenti; non spostare handler senza un test di equivalenza su salvataggio, pubblicazione, risposte e mobile.
5. Mantenere `frontend/src/lib/api.ts` come unica facade e `api/http.ts` come unico punto HTTP/cache/auth; non aggiungere chiamate `fetch` nei nuovi moduli.
6. Non avviare la Fase 6, non aggiungere migrazioni e non modificare configurazione di produzione senza richiesta esplicita.
