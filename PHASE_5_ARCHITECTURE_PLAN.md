# ASSO.N.A.M. · Fase 5 — Piano architetturale (primo incremento)

**16 dicembre 2026 · base `Main` `07e0ea9` (release Fasi 3–4 `7fdd7c4`) · nessun commit, push o deploy**

Questo documento descrive la fotografia architetturale della repository e il perimetro del primo incremento di modularizzazione della Fase 5. Le ottimizzazioni delle Fasi 1–4 sono considerate acquisite e da preservare: confini Suspense, sessione/cache condivisa, invalidazioni selettive, filtri coda, indici logici e proiezioni leggere, streaming import/export, build riproducibili e protezioni di sicurezza non vengono modificati.

## 1. Metodo e misure di base

- Analisi statica AST su Python (`app/**`, 192 moduli, 77.537 righe) e TypeScript (`frontend/src/**`, 238 file di produzione TS/TSX, 71.910 righe; 108 test).
- Conteggio righe fisiche e decoratori HTTP; grafo degli import Python con individuazione delle componenti fortemente connesse (SCC).
- Snapshot delle route FastAPI (percorso, metodo, endpoint, dipendenze) acquisito **prima** di ogni estrazione per verificare l'equivalenza dell'ordine di registrazione.
- Snapshot degli export runtime di `frontend/src/lib/api.ts` acquisito prima della suddivisione in moduli per verificare la facade.

### File principali (righe fisiche)

| File | Righe | Responsabilità attuali | Decoratori/export |
|---|---:|---|---:|
| `frontend/src/lib/api.ts` | 7.734 | tipi, helper HTTP, cache, tutte le API per ruolo/dominio | 515 export (321 runtime) |
| `app/routes/org_admin.py` | 9.782 | 135 route Org Admin + helper/serializer/Pydantic + `auth_router` | 149 route |
| `app/routes/super_admin.py` | 5.222 | 72 route Super Admin, 7 route alias `/api/admin`, 11 auth | 90 route |
| `app/routes/join.py` | 1.471 | pagine e API iscrizione, rinnovi pubblici, submit multipart (532 righe) | 9 route |
| `frontend/src/pages/org-admin/OrgAdminBookings.tsx` | 3.274 | agenda, serate, sale/tavoli/mappa, dettaglio e modali | 1 export |
| `frontend/src/pages/org-admin/OrgAdminForms.tsx` | 3.569 | workspace form/sondaggi, builder, design, impostazioni, risposte | 2 export |
| `frontend/src/pages/org-admin/components/communications/MessagesComposerHub.tsx` | — | editor email lazy, già separato | — |

### Domini e confini naturali

| Area | Domini naturali | Moduli/entry point esistenti | Confine consigliato |
|---|---|---|---|
| Pubblico e iscrizione | organizzazioni pubbliche, municipalities, ingest, join e rinnovi pubblici | `app/routes/public.py`, `join.py`, `renewals.py`, `app/services/join*`, `frontend/src/lib/api.ts`, `pages/Iscrizione.tsx` | route pubbliche separate dai helper di validazione e dal submit |
| Area socio | account, documenti, onboarding, contatti, prenotazioni, notifiche, rinnovo | `app/routes/member.py`, `member_onboarding.py`, `renewals.py`, `membership_payments.py`, `services/member_*` | client API separato da auth e da org-admin |
| Org Admin | auth/MFA, organizzazione, comunicazioni, form, prenotazioni/sale, soci, tessere, incassi, referral, metriche, quote | `org_admin.py`, `org_admin_accounting.py`, `org_admin_analytics.py`, `org_admin_member_bulk.py`, `org_admin_attendance.py`, `services/booking*`, `forms.py`, `email_campaigns.py`, `member_*`, `card_*` | route per dominio con helper condivisi; client API per dominio; UI prenotazioni/form scomposta in utility, tipi e presentazione |
| Super Admin | auth/MFA, organizzazioni, documenti/contabilità, tessere/lotti/crediti, soci, amministratori | `super_admin.py`, `affiliation.py`, `affiliate_communications.py`, `services/super_admin_*`, `card_lot_*` | route per dominio, alias `/api/admin` registrati nello stesso ordine |
| Affiliazione | wizard pubblico, documenti, pagamento, video, gestione Super Admin | `affiliation.py`, `super_admin_affiliation_notifications.py`, `services/affiliation_video.py`, `frontend/pages/Affiliazione.tsx` | API client dedicato; route già separate |

### Accoppiamenti e dipendenze rilevate

1. **Rotte monolitiche**: `org_admin.py` contiene 45 helper/serializer oltre alle route; comunicazioni, referral, form e prenotazioni/sale sono blocchi contigui ma condividono autenticazione, serializzatori e modelli Pydantic. `super_admin.py` mescola due router (`/api/super-admin` e `/api/admin`) e registra `auth_router` a metà file: ogni estrazione deve preservare l'ordine relativo di registrazione.
2. **Client API unico**: `api.ts` concentra 309 funzioni async e 194 tipi; 321 export runtime. Gli helper condivisi sono `apiFetch` (invalidazione cache/auth), `parseApiErrorDetail`, `shareAuthRequest`, `downloadAuthenticatedFile`, `resolveClientVersion`. Diverse funzioni usano direttamente `fetch` (alias di `apiFetch`) e `withSwrCache`/`invalidateSwrCache`.
3. **Stato React concentrato**: `OrgAdminBookings.tsx` ha 60 dichiarazioni top-level (una sola componente principale, 47 `useState` storici nel file e 44 in Form) e oltre 1.100 righe di componenti di presentazione dopo la componente principale. `OrgAdminForms.tsx` contiene ~500 righe di utility pure e tipi prima del workspace; il workspace intreccia stato di lista, editor, builder, design, risposte e chiamate API.
4. **Cicli esistenti nel backend (non introdotti in Fase 5)**: il grafo Python ha 5 componenti cicliche nei servizi (`card_allocation`/`card_availability`/`card_lot_lifecycle`; `email_templates`/`managed_renewal_email`; `booking_rooms`/`bookings`/`org_capacity`; `membership_payments`/`renewals`/`temporary_memberships`/`member_accounts`/`email_campaigns`/`email_outbox`/`member_accounting`/`member_bulk`/`member_card_delivery`/`member_deferred_access`/`member_sessions`; catena DB/models/annual_memberships/card/...). Nessun ciclo coinvolge i moduli `app.routes` estratti; la risoluzione dei cicli nei servizi è rinviata perché richiede cambi di contratto e test di concorrenza.
5. **Cache e sessione**: `swrCache.ts` mantiene scope per ruolo/identità/associazione; `authCacheSync.ts` pubblica invalidazioni; `apiFetch` invalida in modo selettivo per notifiche/impostazioni comunicazioni e globalmente ai confini auth. Questi meccanismi restano centralizzati in un solo modulo HTTP.

## 2. Perimetro del primo incremento

### 2.1 Client API frontend

Creare `frontend/src/lib/api/` con moduli per dominio e lasciare `frontend/src/lib/api.ts` come facade compatibile:

- `http.ts`: client HTTP unico (`apiFetch`), alias interno `fetch`, invalidazione cache selettiva/globale, `parseApiErrorDetail`, `shareAuthRequest`, `downloadAuthenticatedFile`, `resolveClientVersion`, `AuthError`.
- `public.ts`, `memberAuth.ts`, `member.ts`, `membership.ts`, `orgAdminAuth.ts`, `orgAdminOrganization.ts`, `communications.ts`, `forms.ts`, `bookings.ts`, `metrics.ts`, `referrals.ts`, `attendance.ts`, `members.ts`, `cards.ts`, `superAdminAuth.ts`, `superAdminOrganizations.ts`, `superAdminAccounting.ts`, `superAdminCards.ts`, `affiliation.ts`, `sharedDocuments.ts`, `onboarding.ts`, `system.ts`.
- Nessuna modifica a URL, metodi, body, header, gestione errori, chiavi cache o invalidazioni: solo spostamento di dichiarazioni e import.
- `api.ts` riesporta tutti gli export pubblici (tipi inclusi) con gli stessi nomi; gli helper interni non pubblici restano interni ai moduli.

### 2.2 Backend

Estrarre blocchi di route contigui in subrouter inclusi nella stessa posizione, con helper/serializer/modelli Pydantic spostati nel modulo di dominio o in un modulo condiviso quando usati da più blocchi:

- `org_admin.py`: comunicazioni, referral, form, prenotazioni/sale/mappa (`org_admin_communications.py`, `org_admin_referrals.py`, `org_admin_forms.py`, `org_admin_bookings.py`) e helper condivisi in `org_admin_shared.py`.
- `super_admin.py`: autenticazione, organizzazioni/impostazioni, documenti/contabilità condivisa, tessere/lotti/crediti (`super_admin_auth.py`, `super_admin_organizations.py`, `super_admin_documents.py`, `super_admin_cards.py`) e helper condivisi in `super_admin_shared.py`. I router alias `/api/admin` vengono inclusi nello stesso punto per mantenere l'ordine.
- `join.py`: helper di validazione/continuazione in `join_shared.py`, route di iscrizione in `join_signup.py`, rinnovi pubblici in `join_renewal.py`; pagine e include restano in `join.py` nell'ordine originale.

Vincoli: stessi URL/metodi/ordine, stesse dipendenze FastAPI e autorizzazioni, stesse transazioni/lock/idempotenza, nessun cambiamento di logica applicativa. Verifica automatica con snapshot della tabella route prima/dopo.

### 2.3 UI Org Admin

- `OrgAdminBookings.tsx`: estrarre tipi, costanti, utility pure di formattazione/data/occupancy/draft, primitives (`Field`, `Toggle`, `EmptyState`, `ActionRow`, `ReminderResponseIndicator`) e componenti di sezione indipendenti (`AgendaSection`, `BookingEventSeriesPanel`, `BookingQuickEdit`, `BookingServiceStatusControls`, `BookingAssignmentPicker`, `BookingDetailPanel`, `DayBookingRow`), mantenendo la componente principale come composizione e lasciando lo stato/caricamento nella pagina.
- `OrgAdminForms.tsx`: estrarre tipi e utility pure (draft form, serializzazione builder, preview values, slug/formatting, booking series formatting) in moduli dedicati; rimandare l'estrazione del workspace/editor a un intervento successivo perché richiede la riprogettazione delle dipendenze di stato (~40 handler e oltre 40 `useState`).
- Nessuna modifica a classi CSS, gerarchia DOM visibile, navigazione, cache, aggiornamenti ottimistici o comportamento mobile.

### 2.4 Interventi rinviati (espliciti)

1. Riprogettazione dello stato React di `OrgAdminFormsWorkspace` e `OrgAdminBookings` (hook di dominio con carico giornata/filtri) e separazione dei tab del workspace.
2. Modifiche ai contratti API/payload o introduzione di `response_model` (Q04) e conversioni di massa dei contratti TypeScript.
3. Cambiamenti ai confini transazionali/lock (S04–S06, D10) e spostamento degli ORM sincroni fuori dalle route async (D11).
4. Riorganizzazione dell'autenticazione/MFA e deduplicazione sessione fra dipendenze (S06).
5. Risoluzione dei cicli nei servizi (`booking_rooms`/`bookings`/`org_capacity`, `email_templates`/`managed_renewal_email`, pagamenti/account, allocazione/availability) senza test di concorrenza dedicati.
6. Split CSS per ruolo, service worker/PWA legacy, cache distributed, indici DDL e ogni Fase 6.
7. Estrazione dei restanti blocchi di `org_admin.py`/`super_admin.py` che dipendono da stato globale o da helper condivisi con molti domini (es. anagrafica soci, incassi, quote/rinnovi, storage upload) fino a test di caratterizzazione dedicati per dominio.

## 3. Strategia di verifica

Per ogni estrazione:

1. Test di caratterizzazione prima della modifica: snapshot route backend (ordine/metodo/path/endpoint/dipendenze), snapshot export runtime client API, test esistenti su agenda/form/comunicazioni/referral/join/auth.
2. Esecuzione test mirati del dominio e typecheck frontend.
3. Confronto automatico dello snapshot (route/export) dopo la modifica.
4. Al termine: suite backend completa, suite frontend completa, typecheck, build, PostgreSQL dedicata se disponibile, `git diff --check`, `compileall`.

## 4. Decisioni architetturali adottate

- **Un solo client HTTP**: nessun secondo wrapper; cache, autenticazione e invalidazione restano in `lib/swrCache.ts`, `lib/authCacheSync.ts` e `lib/api/http.ts`.
- **Facade stabile**: `lib/api.ts` continua a essere l'unico entry point per i chiamanti; nessun import dei consumatori cambiato.
- **Subrouter FastAPI**: le route estratte vengono incluse nel router padre nella posizione originale, così l'ordine di matching (route statiche vs parametriche) e le dipendenze restano identici.
- **Helper per dominio + shared**: i helper usati da un solo blocco restano nel modulo di dominio; quelli usati da più blocchi vanno in un modulo condiviso.
- **Nessuna modifica funzionale contestuale**: correzioni di logica, design o contratti saranno oggetti separati.

## 5. Stato di attuazione del primo incremento

Il primo incremento ? stato eseguito il 16 dicembre 2026 sulla base `07e0ea9`; dettagli completi, metriche e verifiche sono in `PHASE_5_PARTIAL_REPORT.md`.

- **Completati**: `api.ts` ? facade + 25 moduli (`frontend/src/lib/api/`); `org_admin.py` ? `org_admin_communications.py`, `org_admin_referrals.py`, `org_admin_forms.py`, `org_admin_bookings.py`, `org_admin_shared.py`; `super_admin.py` ? `super_admin_organizations.py`, `super_admin_documents.py`, `super_admin_cards.py`, `super_admin_shared.py`; `join.py` ? `join_renewal.py`, `join_signup.py`, `join_shared.py`; `OrgAdminBookings.tsx` ? `components/bookings/*`; `OrgAdminForms.tsx` ? `components/forms/{types,utils,presentation}`.
- **Rinviati rispetto al piano**: estrazione dei router auth/MFA (lasciati nei parent), workspace React `OrgAdminFormsWorkspace`, hook/stato di dominio di `OrgAdminBookings`, restanti blocchi route di soci/incassi/upload/quote, risoluzione cicli servizi, contratti Q04, confini transazionali/lock, split CSS e Fase 6.
- **Verifiche**: snapshot route effettivo (`tests/test_phase5_route_contract.py`), export runtime API (324), AST equivalence backend/frontend, test backend completi 1.580 passati/16 saltati, frontend 742/111, typecheck, build e compileall. PostgreSQL dedicata non disponibile su questa macchina.
