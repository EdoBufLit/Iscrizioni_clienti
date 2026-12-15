# Revisione pre-release ASSO.N.A.M.

**15 dicembre 2026 · aggiornato dopo la preparazione operativa del rilascio · base di confronto `origin/Main` commit `85cabf57cd32c50868c0175d4e20687d7eb2ef2c` · albero di lavoro con Fasi 1 e 2**

Revisione indipendente del codice e preparazione operativa in sola lettura verso la produzione, salvo la creazione del backup PostgreSQL e dei test su ambienti effimeri isolati. Nessun deploy, migrazione o modifica a dati/servizi di produzione; nessun push eseguito. Le verifiche su browser usano Chromium headless locale con fixture sintetiche; la prima esecuzione della pipeline GitHub Actions e lo smoke post-deploy restano da eseguire dopo l'autorizzazione al push.

Riferimento distribuito verificato via SSH il 15 dicembre 2026: `HEAD` di produzione e `origin/Main` = `85cabf57cd32c50868c0175d4e20687d7eb2ef2c`; il dettaglio di commit, immagine, backup e verifiche S01 è nella sezione "Verifiche operative eseguite il 15 dicembre 2026".

## Esito delle verifiche

| Area | Esito | Evidenza |
|---|---|---|
| Regressioni funzionali Fasi 1–2 | **PASS locale** | Suite frontend 730 test/107 file, backend 1547 passati/16 saltati su Windows, typecheck, build di produzione, compileall e test Playwright. Revisione dei diff di U01–U12, D01–D02, U06, S01 e Q06: nessuna regressione bloccante introdotta. |
| Isolamento dati utenti/associazioni/ruoli | **PASS locale** | Cache con contesto esplicito ruolo/identità/associazione, anche con storage browser disabilitato; test di cambi utente, cambio associazione, cambio scheda, risposta tardiva, logout e revoca; test backend su filtro associazione; E2E Playwright su cambio scheda socio e revoca sessione. Isolamento DB PostgreSQL di produzione non verificato |
| Sicurezza cache, invalidazione, risposte tardive | **PASS locale** | Invalidazione selettiva per notifiche e impostazioni Comunicazioni; svuotamento completo su login/logout, 401/403, cambio identità/associazione e storage event; risposte precedenti non ripopolano la cache; scope esplicito applicato fuori dal blocco storage. Test dedicati verdi |
| Autenticazione, logout, sessione scaduta, revoca | **PASS locale** | E2E: logout socio pulisce snapshot e porta a `/login`; revoca Org Admin e Super Admin durante rivalidazione porta ai rispettivi login; cambio scheda ricarica la vista con il nuovo club; deduplicazione `whoami`/profili e versione verificata |
| Navigazione frontend, prefetch, Suspense | **PASS locale** | 20 campioni Chromium: 0 frame con menu nascosto e stesso nodo menu nei passaggi interni; prefetch su focus 20/20; p75 caldo 136–137 ms invariato. Build di confronto ricostruita da `HEAD` |
| Prenotazioni, filtri e paginazione | **PASS locale** | Test backend su coda prima di count/pagina, 100 gestite + 1 in attesa, associazione estranea esclusa, riepilogo coerente; test frontend su pagina successiva, filtro coda, deep link mobile, risposta fuori ordine e aggiornamento ottimistico; Playwright 1366/390 px |
| Compatibilità API | **PASS locale** | `queue` opzionale e omittevole; elenco sale mantiene le stesse chiavi JSON; endpoint di autenticazione/autorizzazione per richiesta invariati; nessuna modifica a schema o payload incompatibile |
| PWA e service worker | **PASS locale parziale** | Test locale con SW attivo dalla build `HEAD` alla build corrente: nuovo SW installato, nuova entry/CSS caricati, controller attivo, shell offline disponibile, nessun errore JS. Service worker reale, CDN e PWA installata in produzione non verificati |
| S01 · uploads Nginx | **PASS in produzione (verifica read-only)** | `nginx -T` effettivo senza `location`/`alias`/`root` statici su `/uploads/` (`nginx_uploads_directives=0`); presente solo `location /videos/` con alias pubblico per i video generati e `location /` con `proxy_pass http://127.0.0.1:8000`. Campione pubblico esistente `200 image/jpeg` con CSP/nosniff/CORP; campione privato esistente `404 application/json` con `cf-cache-status: DYNAMIC`; upload inesistente `404`. Nessuna modifica a Nginx |
| S03 · pipeline CI/CD | **COMPLETATO in configurazione locale; prima esecuzione GitHub da verificare** | Aggiunti job obbligatori `test-frontend` (npm ci, typecheck, Vitest, build), `test-backend` (Python 3.11, requirements.lock hash, compileall, pytest) e `test-postgres` (PostgreSQL 16 isolato `stock_tests`, suite concorrenza/timeout). `build-images` ha `needs: [test-frontend, test-backend, test-postgres]`; `deploy` dipende da `build-images`. YAML valido, 19 script `run` con sintassi bash valida, `tests/test_deploy_workflow.py` verde. La prima esecuzione GitHub resta da fare dopo l'autorizzazione al push |
| S03 · test PostgreSQL | **PASS su PostgreSQL 16 isolato** | Job CI dedicato con servizio `postgres:16`, database isolato `stock_tests`, `APP_ENV=test`, `--noconftest`, 8 suite. Esecuzione reale su container PostgreSQL 16 effimero e isolato con codice corrente montato in sola lettura: **53 test passati, 0 saltati, 0 falliti in 188,79 s**. I 16 skip locali Windows sono stati coperti: 12 PostgreSQL/timeout nelle 53 suite e 4 test Linux-specifici (OpenSSL, symlink, worker supervisor) passati in container Linux effimero (4/4 in 5,01 s). Nessun accesso al DB di produzione |
| S03 · fallimento test blocca deploy | **PASS statico** | Catena `test-*` → `build-images` → `deploy`; `test_deploy_workflow.py` verifica `needs` e presenza dei comandi obbligatori. Comportamento di GitHub Actions da confermare alla prima esecuzione |
| S03 · compatibilità ambiente | **PASS statico** | Node 20 e Python 3.11 allineati a `Dockerfile`; installazione da `requirements.lock` con `--require-hashes`; PostgreSQL 16 allineato a `docker-compose.yml`; test backend completo su SQLite temporanea come in locale |
| U13 · fallback vecchi hash | **CORRETTO localmente e testato** | Riprodotto il bug (entry `assets/index-C94KQlMC.js`, risolutore sceglieva `assets/index-BbcvTUbp.js`, chunk QR da 416 kB). Corretto in `app/spa.py`: entry deterministica da manifest/HTML, niente `mtime`, 404 se non determinabile, risposta sostitutiva non immutabile. 9 test SPA verdi |
| Migrazioni database e rollback | **PASS locale e produzione** | Nessuna modifica a `alembic/`, modelli, `init_db.py` o schema. Head versionato e produzione entrambi a `20261206_01_comm_drafts`; il deploy non introduce nuove revisioni |
| Backup e ripristino PostgreSQL | **PASS operativo** | Backup custom `/opt/assonam/backups/before-phase1-2-release-20261215T170102Z.dump` (186 MB, SHA-256 `d9ac2214c47377282736d2b25447acc5cf558133b9fc124c10f8940bfda70631`), catalogo `pg_restore --list` con 1.193 righe, ripristino in container `postgres:16` effimero riuscito: 87 tabelle, 73 organizzazioni, 9.240 soci, `alembic_version=20261206_01_comm_drafts`, coerenti con la produzione. Container effimero rimosso |
| Immagine e rollback | **PRONTO / verificato in lettura** | Produzione su `ghcr.io/edobuflit/assonam-app-runtime:85cabf57cd32c50868c0175d4e20687d7eb2ef2c`, digest `sha256:4c7d8c42214e8780c6a99d27d44008a420e5903d92490fe6121a34cf682fd3df`, immagine locale presente e 12 tag precedenti conservati; file compose, secret Google Wallet e flag Apple/WhatsApp presenti; ripristino backup verificato. Procedura di rollback pronta ma non eseguita (modificherebbe la produzione) |
| Esclusioni repository/Docker | **COMPLETATO locale** | `.gitignore` e `.dockerignore` escludono `output/`, `test-results/`, `coverage/`, `htmlcov/`, `.venv/`, `tasks/tmp/`, `.env.*` (escluso `.env.example`), `*.dump`, `*.pem`, `*.key`; `output/` resta sul disco ma ignorato. Nessun segreto trovato nel codice tracciato |
| Modifiche locali preesistenti | **SEPARAZIONE VERIFICATA** | `tests/test_email_flows.py` era un'unica modifica locale di una riga (`client.cookies.clear()`). Messa temporaneamente da parte e rieseguita la suite completa: senza di essa `test_member_magic_link_flow` fallisce (cookie di sessione ereditato dal client condiviso). È quindi necessaria all'isolamento della suite/CI e viene mantenuta; patch salvata in `%TEMP%\\opencode\\preexisting-test_email_flows.patch`. Nessun'altra modifica locale non pertinente |
| Skeleton Comunicazioni | **CORRETTO locale** | `CommunicationsOverview` distingue `usageLoading` da assenza/errore del consumo: un errore o modulo disabilitato non lascia più uno skeleton permanente; mostra il consumo a 0 come prima del refactor. Aggiunti 2 test |
| Suite complete / build / E2E | **PASS locale e Linux isolato** | Dettagli nella sezione Test eseguiti: 1.547 passati/16 saltati in locale Windows, tutti i 16 skip verificati in ambienti Linux/PostgreSQL effimeri, 730 test frontend e build/typecheck superati |

## Revisione delle modifiche rispetto alla base

Sono stati esaminati tutti i file tracciati modificati e i nuovi file delle Fasi 1–2, con attenzione a:

- **Backend**: `list_room_summaries` con due sottoquery aggregate per sala e filtro associazione; `selectinload(Booking.events)` sulla query prenotazioni; predicato coda condiviso tra giorno e riepilogo, con normalizzazione dello stato richiesta; `queue` opzionale route; snippet Nginx ritirato e guida coerente; fallback SPA deterministico e non immutabile. Nessun indebolimento dei controlli server: autenticazione, ruolo, associazione attiva e modulo restano verificati per richiesta.
- **Frontend**: effetti profilo/versione sganciati da `navigate` e pathname; versione in cache 5 minuti; deduplicazione richieste concorrenti; rivalidazione su focus/visibilità/online/intervallo; notifiche condivise a 20 con proiezione a 5; cache con scope per ruolo/identità/associazione e invalidazione selettiva; Agenda con giorno e riepilogo separati, mappa/tavoli solo su richiesta e guardie di generazione; Comunicazioni con snapshot impostazioni, stato errore distinto da modulo disattivato, consumo con stato di caricamento non permanente e template fuori dal blocco lista; Super Admin senza schermata globale e con outlet protetto fino alla verifica; Joyride separato in chunk dinamico.
- **Punti sensibili verificati**: il cambio di associazione e l'identità fra schede invalidano la cache e ricaricano le viste private; le risposte partite prima di una mutazione o di un cambio identità non possono ripubblicare dati; il logout invalida tutto e pulisce lo snapshot offline; i controlli server non dipendono dalla cache client.

## Problemi rilevati e corretti

### U13 · Il fallback dei vecchi hash serviva il chunk errato con cache immutabile

**Riproduzione prima della correzione**: sulla build di riferimento il manifest indicava `assets/index-C94KQlMC.js`, ma `SPAStaticFiles._resolve_legacy_index_asset("assets/index-OLDHASH.js")` restituiva `assets/index-BbcvTUbp.js` (chunk della libreria QR, 416 kB) perché ordinava i candidati per `mtime` e i file avevano lo stesso timestamp. La risposta sostitutiva ereditava `Cache-Control: public, max-age=31536000, immutable`.

**Correzione applicata**:

- `app/spa.py`: l'entry sostitutiva viene ricavata in modo deterministico dal manifest Vite (`index.html` → `file`/`css`) oppure, in assenza di manifest, dal tag script/link di `index.html`; non si usa più il `mtime` e non si sceglie più un qualsiasi `index-*.js` omonimo.
- Se non esiste un'entry deterministica, la richiesta di un vecchio hash `index-*` restituisce 404 invece di un file arbitrario. I chunk sconosciuti continuano a restituire 404.
- La risposta sostitutiva non è più immutabile: `Cache-Control: no-cache`, `CDN-Cache-Control: no-store`, `Cloudflare-CDN-Cache-Control: no-store`.
- Aggiunti test in `tests/test_spa_static_files.py` con tre chunk `index-*.js` omonimi, timestamp uguali/invertiti, manifest prioritario, fallback da HTML senza manifest, assenza di entry deterministica → 404, e verifica intestazioni cache.

### S03 · Pipeline CI/CD e test obbligatori

Modificato `.github/workflows/deploy-hetzner.yml`:

- `test-frontend`: Ubuntu, Node 20, `npm ci`, `npm run typecheck`, `npm run test:run -- --maxWorkers=4 --reporter=dot`, `npm run build` in `frontend/`.
- `test-backend`: Ubuntu, Python 3.11, installazione `pip install --no-cache-dir --require-hashes -r requirements.lock`, `python -m compileall -q app init_db.py`, `python -m pytest -q` con variabili test non segrete.
- `test-postgres`: Ubuntu, servizio `postgres:16` con database isolato `stock_tests`, utente `assonam`, healthcheck `pg_isready`; esegue con `--noconftest` le suite `test_card_reservations_postgres.py`, `test_automatic_card_lots_postgres.py`, `test_checkout_postgres_resilience.py`, `test_member_accounts_postgres.py`, `test_member_auth_postgres.py`, `test_member_operations_postgres.py`, `test_temporary_memberships_postgres.py` e `test_db_timeouts.py`. Produce `postgres-results.xml` e fallisce se `tests < 53`, se ci sono fallimenti/errori o se anche un solo test risulta saltato.
- `build-images` ha `needs: [test-frontend, test-backend, test-postgres]`; `deploy` ha `needs: build-images`. Un test fallito salta build e deploy.
- Aggiunto `tests/test_deploy_workflow.py` che verifica localmente job, comandi obbligatori, catena `needs`, configurazione PostgreSQL isolata e presenza delle 8 suite.
- Verifica di raccolta: con `APP_ENV=test` e URL PostgreSQL `stock_tests`, `pytest --collect-only -q --noconftest` sui file del job raccoglie **53 test**. L'esecuzione reale richiede PostgreSQL/Docker/GitHub e non è stata possibile in questo ambiente Windows.

### Repository, Docker e modifiche locali

- `.gitignore`: aggiunti `.env.*` con eccezione `.env.example`, `.venv/`, `output/`, `test-results/`, `coverage/`, `htmlcov/`, `tasks/tmp/`, `*.dump`, `*.pem`, `*.key`. `output/` (incluse le evidenze con `private-qa-link.txt`) resta sul disco ma è ora escluso da Git; `git check-ignore` lo conferma.
- `.dockerignore`: aggiunti `.venv/`, `output/`, `coverage/`, `htmlcov/`, `*.pem`, `*.key`, `*.dump` (oltre a `.env*`, `secrets/`, `tests/`, `tasks/`, `frontend/dist/`, `test-results/` già presenti).
- `tests/test_email_flows.py`: la modifica preesistente è stata messa da parte con `git stash` e la suite completa ha evidenziato un fallimento reale in `test_member_magic_link_flow` senza il cleanup dei cookie. La modifica è quindi stata ripristinata come isolamento necessario per la suite/CI e inclusa nel novero dei file di rilascio; nessun file locale è stato cancellato. Patch preservata in `%TEMP%\\opencode\\preexisting-test_email_flows.patch`.
- Nessun segreto (`.env`, `.pem`, `.key`, `.b64`, token) trovato nel repository tracciato. `git status --porcelain` non mostra più `output/` né file di cache/ambiente.

### Cache con storage del browser disabilitato

- `frontend/src/lib/authCacheSync.ts`: `bindCacheScope(role, id, orgId)` è ora invocato fuori dal blocco `try` che accede a `localStorage`; anche con storage negato, il cambio identità/associazione elimina e sostituisce le voci private per ruolo in memoria.
- `frontend/src/lib/authCacheSync.test.ts`: nuovo test che simula `Storage.prototype.getItem/setItem` in errore, scrive cache per membro 1/club 2, cambia membro 2 e poi club 9 verificando l'assenza di riuso dei dati precedenti.

### Skeleton permanente Comunicazioni

- `frontend/src/pages/org-admin/components/communications/CommunicationsOverview.tsx`: aggiunto stato `usageLoading` con `finally`; in caso di errore o modulo disabilitato il consumo renderizza il valore di fallback 0/5000 invece di restare su `<Skeleton />`.
- `frontend/src/pages/org-admin/OrgAdminCommunications.test.tsx`: aggiunti test per errore consumo e modulo disabilitato, entrambi verificano la progressbar a 0 e l'assenza di skeleton permanente.

## Metriche prima/dopo

### Baseline audit originale → stato corrente

Build `HEAD` ricostruita in locale e build corrente; stesse condizioni, gzip livello 6 per file, kB decimali. Per le viste private si sommano layout e pagina raggiungibili staticamente.

| Vista | JS grezzo / gzip audit | JS grezzo / gzip corrente | Variazione gzip |
|---|---:|---:|---:|
| Base comune | 480,4 / 141,3 | 481,9 / 142,0 | +0,7 |
| Home pubblica | 524,7 / 155,8 | 526,2 / 156,6 | +0,8 |
| Login | 489,3 / 144,7 | 490,8 / 145,3 | +0,6 |
| Iscrizione | 551,8 / 163,6 | 553,3 / 164,3 | +0,7 |
| Area socio riepilogo | 667,2 / 204,5 | 571,7 / 175,5 | −29,0 |
| Org Admin Panoramica | 648,2 / 196,4 | 553,9 / 168,0 | −28,4 |
| Org Admin Soci | 731,0 / 220,2 | 636,3 / 191,5 | −28,7 |
| Org Admin Presenze | 672,1 / 202,8 | 577,5 / 174,2 | −28,6 |
| Org Admin Prenotazioni | 732,1 / 215,9 | 638,2 / 187,4 | −28,5 |
| Org Admin Comunicazioni | 652,9 / 197,5 | 559,0 / 169,0 | −28,5 |
| Super Admin Libro soci | 532,9 / 158,2 | 537,0 / 159,9 | +1,7 |

Il calo delle viste private deriva dalla rimozione di Joyride dal percorso inattivo (`OnboardingTour` 109.761 byte → controllo 10.899 byte; motore 99.458 byte caricato solo all'avvio/ripresa).

### SQL (fixture equivalenti all'audit)

| Caso | Audit originale | Corrente |
|---|---|---|
| Sale 20 tavoli × 1.000 prenotazioni | 1 SELECT, 20.001 righe fisiche, mediana 221,53 ms | 1 SELECT, 2 righe fisiche, mediana 0,35 ms (prova locale SQLite) |
| Agenda, limite 25 | 27 SELECT, mediana 5,20 ms | 4 SELECT totali, 1 lettura eventi, mediana 1,94 ms |
| Agenda, limite 100 | 102 SELECT, mediana 18,93 ms | 4 SELECT totali, 1 lettura eventi, mediana 3,87 ms |

Le mediane correnti sono misure locali SQLite con `perf_counter_ns`, 2 riscaldamenti e 5 misure; non sono benchmark PostgreSQL né tempi HTTP.

### Playwright (stesse condizioni della baseline audit)

Chromium headless 160.0.8195.19, service worker bloccato per le misure di navigazione/rete, 120 ms di latenza API aggiunta, 400 ms sul modulo Presenze, viewport 1366 e 390 px.

| Scenario | Prima (`HEAD`) | Dopo |
|---|---:|---:|
| Org Admin Presenze, 20 campioni: p75 freddo / caldo / focus | 568 / 137 / 568 ms | 566 / 136 / 145 ms |
| Frame con menu nascosto, massimo | 26 | 0 |
| Prefetch su focus | 0/20 | 20/20 |
| Org Admin 5 navigazioni: GET profilo / versione | 6 / 6 | 1 / 1 |
| Super Admin 2 navigazioni: profilo / versione | 3 / 3 | 1 / 1 |
| Super Admin schermata globale `Caricamento...` | 1 | 0 |
| Socio Riepilogo + campanello: GET notifiche | 2 (`limit=20`, `limit=5`) | 1 (`limit=20`) |
| Comunicazioni Panoramica: GET impostazioni | 2 | 1 |
| Comunicazioni prima comparsa consumo (campagne +800 ms) | 1361 / 1368 ms | 867 / 850 ms |
| Agenda richieste iniziali | 7 | 5 |
| Agenda tavoli+mappa nella sola Agenda | 2 | 0 |
| Agenda cambio pagina: giorno / riepilogo | 1 / 1 | 1 / 0 |
| Agenda prima riga desktop / mobile | 853 / 852 ms | 235 / 238 ms (ultima build) |
| Asset tour al primo caricamento | 109.761 byte | 10.899 byte; motore 99.458 byte solo all'avvio |

### E2E aggiuntivi

- Logout socio: snapshot locale presente prima → assente dopo; redirect `/login`; nessun errore JS.
- Cambio scheda/account: evento storage → ricarica → nuovo club visibile, vecchio club assente; nessun errore JS.
- Revoca sessione Org Admin e Super Admin durante rivalidazione → redirect ai rispettivi login.
- PWA: aggiornamento da build `HEAD` a build corrente con service worker attivo → nuovo asset entry/CSS, controller attivo, shell offline disponibile, nessun errore JS.

## Test eseguiti

- **Frontend completo (dopo le modifiche di preparazione)**: `npm run test:run -- --maxWorkers=4 --reporter=dot` → **730 test passati in 107 file**.
- **Backend completo (dopo le modifiche di preparazione)**: `.venv/Scripts/python.exe -m pytest -q -rs` → **1547 passati, 16 saltati**. I 16 skip locali Windows: 7 moduli PostgreSQL (`test_card_reservations_postgres`, `test_checkout_postgres_resilience`, `test_member_accounts_postgres`, `test_member_auth_postgres`, `test_temporary_memberships_postgres`), 5 test runtime `test_db_timeouts.py` PostgreSQL, 2 test OpenSSL `test_apple_wallet.py`, 1 symlink `test_file_deletion_outbox.py`, 1 worker Linux `test_web_worker_recovery.py`.
- **Verifica dei 16 skip locali su ambienti isolati (15 dicembre 2026)**: 53 test delle 8 suite PostgreSQL/timeout su PostgreSQL 16 effimero isolato → **53 passati, 0 saltati, 0 falliti in 188,79 s**; 4 test Linux-specifici precedentemente saltati (2 OpenSSL Apple Wallet, 1 symlink, 1 worker supervisor) su container Linux effimero con codice corrente → **4 passati in 5,01 s**. Nessun accesso al database di produzione.
- **TypeScript e build**: `npm run typecheck` e `npm run build` → superati; resta l'avviso preesistente sul chunk `GrapesEmailBuilder` (3,6 MB). PWA generata, 15 voci precache, 863,99 KiB.
- **Backend mirato**: `pytest tests/test_spa_static_files.py tests/test_deploy_workflow.py tests/test_email_flows.py -q` → 25 passati; `pytest tests/test_deploy_workflow.py tests/test_spa_static_files.py -q` → 10 passati; `compileall app init_db.py` ok; `git diff --check` senza errori (solo avvisi CRLF/LF).
- **Workflow**: YAML parsato con PyYAML, 19 script `run` validati con `bash -n`, gate `needs` verificati staticamente; prima esecuzione GitHub Actions non ancora eseguita.
- **Playwright**: `scripts/measure_booking_agenda.cjs` e `scripts/measure_phase2_flows.cjs` sulla build corrente: Agenda 5 richieste iniziali, 0 mappa in sola Agenda, 1 giorno/0 riepilogo al cambio pagina, prima riga 235/238 ms; Comunicazioni 1 GET impostazioni e progressbar a 875/863 ms; nessun errore JS.
- **Operative eseguite via SSH il 15 dicembre 2026**: S01 (`nginx -T` + probe pubblici/privati), identificazione commit/immagine/digest, backup e restore PostgreSQL, test PostgreSQL/Linux su ambienti effimeri, verifica input di rollback. Dettagli nella sezione dedicata.
- **Non eseguiti in questa sede**: prima esecuzione GitHub Actions dopo il push, smoke autenticato su staging, browser mobile fisico, PWA installata/CDN reale, esecuzione reale del rollback (non deve essere eseguita in preparazione).

## Elenco file per il commit di rilascio

Includere solo i file seguenti; `output/`, `test-results/`, `.venv/` e artefatti locali sono esclusi da `.gitignore`/`.dockerignore`.

```bash
git add -- \
  .dockerignore .github/workflows/deploy-hetzner.yml .gitignore \
  app/routes/org_admin.py app/services/booking_rooms.py app/services/bookings.py app/spa.py \
  docs/WALLET_BRANDING.md ops/nginx/assonam-uploads-static.conf.example \
  frontend/src/components/onboarding/OnboardingTour.tsx \
  frontend/src/components/onboarding/OnboardingTourEngine.tsx \
  frontend/src/components/onboarding/OnboardingTour.loading.test.tsx \
  frontend/src/hooks/useSessionRevalidation.ts \
  frontend/src/lib/api.ts frontend/src/lib/apiPrefetch.ts \
  frontend/src/lib/authCacheSync.ts frontend/src/lib/authCacheSync.test.ts \
  frontend/src/lib/perf.ts frontend/src/lib/perf.test.ts frontend/src/lib/sessionRequests.test.ts \
  frontend/src/lib/swrCache.ts frontend/src/lib/swrCache.test.ts \
  frontend/src/pages/admin/AdminHome.tsx frontend/src/pages/admin/AdminHome.test.tsx \
  frontend/src/pages/admin/AdminLayout.tsx \
  frontend/src/pages/dashboard/DashboardHome.tsx frontend/src/pages/dashboard/DashboardHome.test.tsx \
  frontend/src/pages/dashboard/DashboardLayout.tsx \
  frontend/src/pages/org-admin/OrgAdminBookings.tsx \
  frontend/src/pages/org-admin/OrgAdminBookings.optimistic.test.tsx \
  frontend/src/pages/org-admin/OrgAdminBookings.agenda.test.tsx \
  frontend/src/pages/org-admin/OrgAdminCommunications.tsx \
  frontend/src/pages/org-admin/OrgAdminCommunications.test.tsx \
  frontend/src/pages/org-admin/OrgAdminIncassi.tsx frontend/src/pages/org-admin/OrgAdminIncassi.test.tsx \
  frontend/src/pages/org-admin/OrgAdminLayout.tsx frontend/src/pages/org-admin/OrgAdminLayout.test.tsx \
  frontend/src/pages/org-admin/OrgAdminQuote.tsx frontend/src/pages/org-admin/OrgAdminQuote.test.tsx \
  frontend/src/pages/org-admin/components/OrgAdminAnalytics.tsx \
  frontend/src/pages/org-admin/components/OrgAdminAnalytics.test.tsx \
  frontend/src/pages/org-admin/components/communications/CommunicationsOverview.tsx \
  frontend/src/pages/org-admin/components/communications/EmailSendingSettings.tsx \
  frontend/src/pages/org-admin/components/communications/PublicFormsHub.tsx \
  frontend/src/pages/super-admin/SuperAdminLayout.tsx \
  frontend/src/pages/super-admin/SuperAdminLayout.test.tsx \
  scripts/measure_booking_agenda.cjs scripts/measure_org_admin_navigation.cjs \
  scripts/measure_phase2_flows.cjs \
  tasks/todo.md \
  tests/test_email_flows.py tests/test_spa_static_files.py \
  tests/test_booking_read_regressions.py tests/test_deploy_workflow.py \
  TECHNICAL_AUDIT.md OPTIMIZATION_PROGRESS.md PRE_RELEASE_REVIEW.md
```

Nota: `tests/test_email_flows.py` contiene la riga preesistente `client.cookies.clear()`; la verifica ha dimostrato che senza di essa la suite completa fallisce per cookie di sessione residui. È quindi inclusa come correzione necessaria di isolamento test, non eliminata. Prima del push verificare con `git diff --cached --name-only` che non compaiano `output/`, `.env*`, chiavi o altro.

## Comandi operativi (riferimento; verifiche in lettura già eseguite)

### 1. SSH e verifica S01 senza modificare Nginx

Impostare i valori reali dai secret del repository; non scrivere segreti nella shell history condivisa:

```bash
export HETZNER_USER="<HETZNER_USER>"
export HETZNER_HOST="<HETZNER_HOST>"
export APP_PATH="<APP_PATH, es. /opt/assonam/app>"
ssh "$HETZNER_USER@$HETZNER_HOST"
```

Sul server, in sola lettura (nessun `nginx -s reload`, nessuna modifica a configurazione o file):

```bash
cd "$APP_PATH"

# 1. Identificare deploy e immagine attiva
git rev-parse HEAD
git status --short
docker compose -f docker-compose.yml ps
WEB_CID="$(docker compose -f docker-compose.yml ps -q web)"
docker inspect --format 'image={{.Config.Image}} image_id={{.Image}}' "$WEB_CID"
grep -E '^(APP_RUNTIME_IMAGE|GIT_SHA|BUILD_TIME|AFFILIATION_VIDEO_WORKER_IMAGE|EVOLUTION_API_IMAGE)=' .env
docker compose -f docker-compose.yml exec -T web python -c "import json,urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/version', timeout=5).read().decode())"

# 2. Configurazione Nginx effettiva (solo lettura)
sudo nginx -T 2>/dev/null > /tmp/assonam-nginx-T.txt
grep -nE 'location[[:space:]]+(\^~[[:space:]]+)?/uploads/|alias[[:space:]].*uploads|root[[:space:]].*uploads|proxy_pass[[:space:]]+http://(127\.0\.0\.1|localhost):8000' /tmp/assonam-nginx-T.txt
# Se Nginx gira in container: docker ps --format '{{.Names}} {{.Image}}' | grep -i nginx
# poi: docker exec <nginx-container> nginx -T 2>/dev/null | grep -nE 'location...|alias...|root...|proxy_pass...'

# 3. Asset pubblico Wallet/comunicazioni/video (200 atteso; SVG con CSP sandbox)
PUBLIC_PATH="$(docker compose -f docker-compose.yml exec -T db psql -U assonam -d assonam -Atc \
  "SELECT wallet_logo_url FROM organizations WHERE deleted_at IS NULL AND wallet_logo_url LIKE '/uploads/org/%/wallet/%' ORDER BY id LIMIT 1;")"
echo "Campione pubblico: ${PUBLIC_PATH}"
curl -sS -D - -o /dev/null "https://assonam.it${PUBLIC_PATH}" \
  | grep -iE '^HTTP/|^content-type:|^content-security-policy:|^x-content-type-options:|^cache-control:|^cf-cache-status:'
```

Esito atteso: la configurazione effettiva non contiene `alias`/`root` statici per `/uploads/` e inoltra il percorso a FastAPI (direttamente o tramite `location /`); il campione pubblico risponde 200 e mostra le intestazioni dell'app. **Se compare un alias statico verso la directory upload, fermarsi: S01 non è superato.**

Su **staging/QA** (non produzione), solo con autorizzazione esplicita, eseguire il probe di un file riservato sintetico e rimuoverlo:

```bash
cd "$APP_PATH"
PROBE_NAME="s01-private-probe-$(date -u +%s).txt"
docker compose -f docker-compose.yml exec -T web python -c \
  "from pathlib import Path; from app.config import settings; (Path(settings.UPLOAD_DIR)/'$PROBE_NAME').write_text('s01-private-probe', encoding='utf-8')"
curl -sS -o /dev/null -w 'private probe status: %{http_code}\n' "https://<staging-host>/uploads/$PROBE_NAME"
# Atteso 404; verificare anche assenza di cache pubblica/HIT
docker compose -f docker-compose.yml exec -T web python -c \
  "from pathlib import Path; from app.config import settings; (Path(settings.UPLOAD_DIR)/'$PROBE_NAME').unlink(missing_ok=True)"
```

### 2. Backup PostgreSQL e verifica del backup

Sul server, prima del deploy (scegliere una directory backup scrivibile e conservare il percorso):

```bash
cd "$APP_PATH"
BACKUP_DIR="${BACKUP_DIR:-/opt/assonam/backups}"
mkdir -p "$BACKUP_DIR"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
BACKUP="$BACKUP_DIR/before-opt-release-${STAMP}.dump"

docker compose -f docker-compose.yml exec -T db pg_dump -U assonam -d assonam -Fc > "$BACKUP"
chmod 600 "$BACKUP"
ls -lh "$BACKUP"
sha256sum "$BACKUP"

# Verifica catalogo senza toccare il DB di produzione
docker run --rm -i postgres:16 pg_restore --list < "$BACKUP" >/dev/null && echo "pg_restore catalog OK"

# Controlli risorse consigliati prima/dopo
df -h /; df -ih /; docker system df
```

Verifica di ripristino su contenitore effimero separato (facoltativa ma consigliata prima di un rilascio importante; usa un container temporaneo e lo elimina):

```bash
docker run --rm --name assonam-restore-check -e POSTGRES_PASSWORD=ephemeral_restore_only -d postgres:16
until docker exec assonam-restore-check pg_isready -U postgres >/dev/null 2>&1; do sleep 1; done
docker exec -i assonam-restore-check psql -U postgres -v ON_ERROR_STOP=1 \
  -c "CREATE ROLE assonam LOGIN PASSWORD 'ephemeral_restore_only';" \
  -c "CREATE DATABASE restore_check OWNER assonam;"
docker exec -i assonam-restore-check pg_restore -U assonam -d restore_check --no-owner --no-privileges < "$BACKUP"
docker exec assonam-restore-check psql -U postgres -d restore_check -Atc \
  "SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE';"
docker rm -f assonam-restore-check
```

### 3. Immagine attualmente in produzione e rollback

Prima del deploy salvare SHA, immagine e digest (comandi read-only):

```bash
cd "$APP_PATH"
PREVIOUS_SHA="$(git rev-parse HEAD)"
PREVIOUS_IMAGE="$(grep -E '^APP_RUNTIME_IMAGE=' .env | cut -d= -f2-)"
WEB_CID="$(docker compose -f docker-compose.yml ps -q web)"
echo "PREVIOUS_SHA=$PREVIOUS_SHA"
echo "PREVIOUS_IMAGE=$PREVIOUS_IMAGE"
docker inspect --format '{{.Config.Image}} {{.Image}}' "$WEB_CID"
docker image inspect --format '{{json .RepoDigests}}' "$PREVIOUS_IMAGE"
docker images --format '{{.Repository}}:{{.Tag}} {{.ID}} {{.CreatedAt}}' \
  | grep -E 'assonam-app-runtime|assonam-affiliation-video-worker|assonam-evolution-api-lite' | head -40
```

**Rollback ordinario (raccomandato)**: fare revert del commit di rilascio su `Main` e lasciare che il workflow esegua prima i test e poi build/deploy dell'immagine precedente. Non esistono migrazioni da invertire (`alembic` head invariato `20261206_01_comm_drafts`). Comando da eseguire solo dopo autorizzazione al push:

```bash
git revert <release_commit_sha>
git push origin Main
```

**Rollback d'emergenza sul server** (solo operatore autorizzato, con credenziali GHCR già previste dal deploy; preferire il rollback tramite workflow). Valori correnti verificati il 15 dicembre 2026: `PREVIOUS_IMAGE=ghcr.io/edobuflit/assonam-app-runtime:85cabf57cd32c50868c0175d4e20687d7eb2ef2c`, `PREVIOUS_DIGEST=ghcr.io/edobuflit/assonam-app-runtime@sha256:4c7d8c42214e8780c6a99d27d44008a420e5903d92490fe6121a34cf682fd3df` (immagine presente localmente; 12 tag precedenti conservati). La procedura non è stata eseguita in preparazione:

```bash
cd "$APP_PATH"
cp -a .env ".env.rollback-$(date -u +%Y%m%dT%H%M%SZ)"

# Valori verificati in preparazione (usare il digest immutabile; l'immagine è già locale)
PREVIOUS_IMAGE="ghcr.io/edobuflit/assonam-app-runtime:85cabf57cd32c50868c0175d4e20687d7eb2ef2c"
PREVIOUS_DIGEST="ghcr.io/edobuflit/assonam-app-runtime@sha256:4c7d8c42214e8780c6a99d27d44008a420e5903d92490fe6121a34cf682fd3df"
sed -i "s#^APP_RUNTIME_IMAGE=.*#APP_RUNTIME_IMAGE=${PREVIOUS_DIGEST:-$PREVIOUS_IMAGE}#" .env

COMPOSE_FILES="-f docker-compose.yml"
if [ -f docker-compose.prod.yml ] && [ -f secrets/google-wallet-sa.json ]; then COMPOSE_FILES="$COMPOSE_FILES -f docker-compose.prod.yml"; fi
if [ "$(grep -E '^APPLE_WALLET_ENABLED=' .env | cut -d= -f2-)" = "true" ]; then COMPOSE_FILES="$COMPOSE_FILES -f docker-compose.apple-wallet.yml"; fi
if [ "$(grep -E '^ENABLE_WHATSAPP_EVOLUTION=' .env | cut -d= -f2-)" = "true" ]; then COMPOSE_FILES="$COMPOSE_FILES -f docker-compose.evolution-lite.yml"; fi

docker compose $COMPOSE_FILES pull web email-worker low-cards-worker file-deletion-worker \
  whatsapp-webhook-worker membership-payments-worker google-wallet-sync-worker
docker compose $COMPOSE_FILES up -d --no-deps web
until docker compose $COMPOSE_FILES exec -T web python -c \
  "import json,urllib.request; p=json.load(urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=5)); assert p.get('db') is True" \
  >/dev/null 2>&1; do sleep 2; done
docker compose $COMPOSE_FILES up -d --no-deps email-worker low-cards-worker file-deletion-worker \
  whatsapp-webhook-worker membership-payments-worker google-wallet-sync-worker
docker compose $COMPOSE_FILES ps
docker compose $COMPOSE_FILES exec -T web alembic current
```

Dopo il rollback verificare `/health`, `/version`, `alembic current`, log e restart count; ripristinare il backup DB solo se si sospetta una modifica dati (non prevista da questa release). I client PWA si aggiornano al successivo reload del service worker.

## Verifiche operative eseguite il 15 dicembre 2026

Tutte le verifiche seguenti sono state eseguite via SSH sul server Hetzner con accesso in sola lettura alla produzione; le uniche scritture sono state il backup PostgreSQL e i container/reti effimeri rimossi a fine prova. Nessun push, deploy, riavvio di servizi o modifica a Nginx, `.env`, database o volumi di produzione.

### Riferimenti di produzione

- `git rev-parse HEAD` in `/opt/assonam/app`: `85cabf57cd32c50868c0175d4e20687d7eb2ef2c`, branch `Main`, worktree pulito; ultimo commit `Unify member accounts and release booking, card and affiliation updates` (`2026-12-13T21:25:53+01:00`).
- `.env`: `APP_RUNTIME_IMAGE=ghcr.io/edobuflit/assonam-app-runtime:85cabf57cd32c50868c0175d4e20687d7eb2ef2c`, `GIT_SHA=85cabf57cd32c50868c0175d4e20687d7eb2ef2c`, `BUILD_TIME=2026-12-13T20:27:55Z`.
- Immagine in esecuzione: `ghcr.io/edobuflit/assonam-app-runtime@sha256:4c7d8c42214e8780c6a99d27d44008a420e5903d92490fe6121a34cf682fd3df` (image ID `sha256:4c7d8c42214e8780c6a99d27d44008a420e5903d92490fe6121a34cf682fd3df`, creata `2026-12-13T20:27:23Z`). Web `Up 44 hours (healthy)`, avviata `2026-12-13T20:28:41Z`, 0 restart; tutti i worker dell'app runtime sono sullo stesso tag/digest e healthy.
- `/health` HTTPS: HTTP 200 `{"status":"ok","db":true}`; `alembic current` sul container web: `20261206_01_comm_drafts (head)`.
- Nota: `/version` letto dal container web restituisce `{"version":"1.0.0","git_sha":null,"build_time":null}` (comportamento preesistente, non introdotto da questa release); l'identificazione dello SHA distribuito si basa quindi su git di produzione, `.env`, tag/digest immagine e inspect del container web. Non è stato modificato codice per questo.

### S01 · Nginx e upload privati

- `nginx` attivo su host (`systemctl is-active nginx` → `active`); configurazione effettiva da `nginx -T`.
- Direttive statiche su `/uploads/`: **0** (`nginx_uploads_directives=0`); nessun `alias`/`root` verso `data/uploads`. La configurazione contiene solo `location /videos/ { alias /opt/assonam/app/data/videos/; ... }` (video pubblici generati) e `location / { proxy_pass http://127.0.0.1:8000; ... }`: `/uploads/` arriva quindi a FastAPI/`PublicUploadsStaticFiles`.
- Campione pubblico reale da `org/*/wallet/*` su HTTPS: **HTTP 200**, `content-type: image/jpeg`, `x-content-type-options: nosniff`, `cross-origin-resource-policy: cross-origin`, CSP dell'app, `cf-cache-status: MISS`.
- Campione privato reale presente in `data/uploads` (fuori dagli alberi pubblici) su HTTPS: **HTTP 404**, `content-type: application/json`, `cf-cache-status: DYNAMIC` (nessuna cache pubblica). Upload inesistente: **404**.
- Test automatici: `test_public_uploads_route_blocks_private_files_but_keeps_wallet_assets` e allowlist backend già verdi; nessun SVG pubblico reale presente al momento del campione, CSP sandbox SVG coperta dai test locali.
- **Gate S01: PASS.** Nota residua: `/videos/` è servito direttamente da Nginx per i video pubblici generati; non contiene upload privati e va mantenuto tale.

### Backup PostgreSQL e test di ripristino

- Backup custom creato con `pg_dump -Fc` dentro il container `db` e salvato sul server:
  - `/opt/assonam/backups/before-phase1-2-release-20261215T170102Z.dump` — 186 MB, permessi `600`;
  - SHA-256: `d9ac2214c47377282736d2b25447acc5cf558133b9fc124c10f8940bfda70631`;
  - catalogo `/opt/assonam/backups/before-phase1-2-release-20261215T170102Z.dump.list` (88 KB, 1.193 righe; `pg_restore --list` exit 0; dump custom/gzip, PostgreSQL 16.12);
  - checksum in `.dump.sha256` con permessi `600`.
- Ripristino eseguito in container `postgres:16` effimero separato, senza porte pubblicate e senza toccare il DB di produzione:
  - `pg_restore --no-owner --no-privileges` exit 0;
  - 87 tabelle `public`, `alembic_version=20261206_01_comm_drafts`, 73 organizzazioni, 9.240 soci, 1 estensione;
  - metadati di produzione letti in sola lettura nello stesso momento: 87 tabelle, 73 organizzazioni, 9.240 soci, stesso `alembic_version`;
  - container effimero rimosso (`docker ps -a` senza residui).
- Risorse al momento del controllo: disco `/` al 60% (15 GB liberi), inode al 17%, Docker immagini 9,388 GB (46% reclaimable), build cache 0 B. Il backup aggiunge circa 186 MB.

### Test PostgreSQL e skip locali su ambiente isolato

- Ambiente: rete Docker effimera dedicata, container `postgres:16` isolato con database `stock_tests` (nessuna porta pubblicata), immagine runtime di produzione usata come base e codice corrente dell'albero di lavoro (`app/` e `tests/`) montato in sola lettura.
- Comando equivalente al job CI `test-postgres` (`--noconftest`, stesse variabili non segrete, 8 suite): **53 passed, 0 skipped, 0 failed in 188,79 s**; JUnit XML `tests="53" errors="0" failures="0" skipped="0"`.
- Verifica dei 4 test saltati su Windows perché specifici dell'ambiente Linux (2 OpenSSL Apple Wallet, 1 symlink escape, 1 worker supervisor): container Linux effimero con la stessa immagine e codice corrente: **4 passed in 5,01 s**; JUnit `tests="4" errors="0" failures="0" skipped="0"`.
- Totale: tutti i 16 test saltati nella suite locale Windows (12 PostgreSQL/timeout + 4 Linux-specifici) sono stati eseguiti e superati su ambiente isolato. Nessun dato o schema di produzione è stato modificato.

### Pipeline, file e rollback

- `.github/workflows/deploy-hetzner.yml` analizzato come YAML: 5 job (`test-frontend`, `test-backend`, `test-postgres`, `build-images`, `deploy`), `build-images.needs = [test-frontend, test-backend, test-postgres]`, `deploy.needs = build-images`; 19 script `run` validati con `bash -n` (0 errori). `pytest tests/test_deploy_workflow.py tests/test_spa_static_files.py -q` → 10 passati.
- File candidati al commit: 57 file (40 modificati tracciati + 17 nuovi non tracciati); scansione pattern segreti/chiavi su tutti i file candidati testuali: nessun riscontro; `git check-ignore` conferma `output/`, `.venv/` e `test-results/` esclusi; `git status --short` non mostra artefatti QA o file d'ambiente. Dettaglio e comando di staging nella sezione successiva.
- Rollback: verificata la disponibilità degli input sul server — `docker-compose.yml`, `docker-compose.prod.yml`, `docker-compose.apple-wallet.yml`, `docker-compose.evolution-lite.yml`, `secrets/google-wallet-sa.json` presenti; `APPLE_WALLET_ENABLED=true`, `ENABLE_WHATSAPP_EVOLUTION=true`; `docker compose config --services` conferma i servizi richiesti dal rollback (`web`, `email-worker`, `low-cards-worker`, `file-deletion-worker`, `whatsapp-webhook-worker`, `membership-payments-worker`, `google-wallet-sync-worker`); immagine precedente locale + digest registrati e 12 tag `assonam-app-runtime` conservati; backup e restore verificati; nessuna migrazione nuova. La procedura di rollback non è stata eseguita perché modificherebbe la produzione.

## Verifiche completate vs verifiche operative ancora necessarie

### Completate (locale e operativo in lettura)

- [x] U13 corretto, testato e verificato sulla build; 9 test SPA.
- [x] S03 pipeline aggiornata con `test-frontend`, `test-backend`, `test-postgres`; build/deploy dipendono dai test; YAML e 19 script bash validati.
- [x] Test PostgreSQL isolato `stock_tests`: 53/53 passati su PostgreSQL 16 effimero; 4 test Linux-specifici passati (totale 16 skip Windows coperti); guardia CI contro skip/regressione conteggio.
- [x] `tests/test_deploy_workflow.py` verifica locale del gate CI (10 test mirati verdi con SPA).
- [x] `.gitignore`/`.dockerignore` aggiornati; `output/` ignorato e preservato; scansione segreti sui 57 file candidati senza riscontri.
- [x] Cache scope corretto anche con storage disabilitato; test dedicato.
- [x] Skeleton permanente Comunicazioni corretto; 2 test dedicati.
- [x] Separazione della modifica locale `tests/test_email_flows.py` verificata: è necessaria all'isolamento test, ripristinata e inclusa con motivazione; patch preservata.
- [x] Suite frontend (730/107), backend (1547 passati/16 saltati), typecheck, build, compileall, Playwright e PWA locale.
- [x] Elenco file per il commit preparato; commit locale preparato senza push.
- [x] S01 verificato su Hetzner in lettura: nessun alias statico `/uploads/`, pubblico 200, privato 404 non cacheato; nessuna modifica Nginx.
- [x] Commit/immagine di produzione identificati: `85cabf57cd32c50868c0175d4e20687d7eb2ef2c`, immagine `assonam-app-runtime` digest `sha256:4c7d8c42214e8780c6a99d27d44008a420e5903d92490fe6121a34cf682fd3df`, web healthy/0 restart, alembic `20261206_01_comm_drafts`.
- [x] Backup PostgreSQL creato (186 MB, SHA-256 registrato, catalogo 1.193 righe) e restore verificato in container effimero (87 tabelle, stessi metadati di produzione); disco 60%, inode 17%.
- [x] Disponibilità rollback verificata: file compose/secret e flag presenti, immagine precedente locale (12 tag) e digest registrati, backup/restore verificati, nessuna migrazione nuova; procedura non eseguita.

### Operative ancora necessarie dopo l'autorizzazione al push

- [ ] Eseguire la prima pipeline GitHub Actions sul commit di rilascio: verificare che i tre job di test partano e passino prima di `build-images`, che un eventuale fallimento impedisca il deploy e che il job PostgreSQL completi 53 test senza skip.
- [ ] Eseguire lo smoke autenticato su staging (Org Admin, Super Admin, socio, sessione scaduta, PWA) e, dopo il deploy, il canary/smoke read-only previsti dalla checklist; monitorare `/health`, log e restart count.
- [ ] Archiviare l'esito del deploy e, se necessario, applicare il rollback ordinario `git revert` + nuovo workflow o il rollback d'emergenza con digest registrato. Non eseguire il rollback senza autorizzazione.

## Rischi residui

1. **S01 — verificato, da mantenere**: la configurazione Nginx attuale non espone `/uploads/` staticamente e il campione privato restituisce 404 non cacheato; il rischio riemerge se in futuro viene aggiunto un alias statico o un file privato sotto `/videos/`. Ripetere il controllo dopo modifiche Nginx o alla struttura upload.
2. **U13 residuo**: il fallback `index-*` è deterministico e non immutabile; i bundle di route non `index-*` di una release precedente restituiscono ancora 404 e non è stata aggiunta la conservazione temporanea dei bundle vecchi né un recupero automatico su tutte le route private.
3. **Cache**: l'invalidazione selettiva è attiva solo per notifiche e impostazioni Comunicazioni; le altre mutazioni invalidano tutta la cache (scelta prudente). Con storage disabilitato lo scope esplicito in memoria è ora attivo, mentre snapshot offline e pubblicazione fra schede non possono usare lo storage.
4. **Notifiche backend**: elenco e conteggio non lette restano due query server distinte; la Fase 2 ha eliminato la duplicazione client.
5. **PWA/offline**: shell/aggiornamento SW verificati in locale; non verificati CDN, cache proxy, PWA installata e tour completamente offline. Il motore del tour non è nel precache e un errore transitorio del chunk dinamico mostra l'ErrorBoundary.
6. **Sessione**: la rivalidazione periodica/focus/online rileva revoche fino a 5 minuti dopo se la scheda resta attiva senza eventi; i controlli server per richiesta restano invariati.
7. **Test PostgreSQL**: 53/53 test passati su PostgreSQL 16 isolato e 4/4 test Linux-specifici passati in container effimero; resta da confermare la prima esecuzione del job `test-postgres` su GitHub Actions dopo il push.
8. **Ambiente pipeline**: installazione `requirements.lock` e suite complete sul runner `ubuntu-latest` non sono state eseguite su GitHub; allineamento a `Dockerfile`/`docker-compose.yml` e sintassi workflow verificati localmente, test backend completi in locale Windows e test mirati in container Linux con la stessa immagine runtime.

## Giudizio conclusivo

**GO per il push del commit di rilascio su `Main` e l'avvio della pipeline**, con deploy consentito solo se i tre job di test (`test-frontend`, `test-backend`, `test-postgres`) risultano verdi. Il push e il deploy non sono stati eseguiti e richiedono autorizzazione esplicita.

Motivazione: i problemi residui della revisione precedente sono stati risolti o verificati — U13 corretto e testato, S03 implementato e validato staticamente, S01 verificato in produzione senza alias statici su `/uploads/` (pubblico 200, privato 404 non cacheato), commit/immagine di produzione identificati (`85cabf5`, digest `sha256:4c7d8c...`), backup PostgreSQL creato e ripristinato con successo in ambiente effimero (87 tabelle, metadati coerenti), tutti i 16 skip locali verificati su PostgreSQL/Linux isolati (53/53 + 4/4), 57 file candidati senza segreti/artefatti QA e rollback disponibile con immagine precedente locale, digest e backup. Restano solo gate operativi successivi al push: prima esecuzione GitHub Actions, smoke autenticato su staging e canary post-deploy.

## Prima esecuzione pipeline e correzioni di portabilità (15 dicembre 2026)

Il push del commit di rilascio `629fa1b` su `Main` ha avviato il workflow `Deploy to Hetzner` (run GitHub `49609855679`). I tre job di test sono partiti in parallelo; `build-images` e `deploy` sono stati correttamente saltati perché i test non erano verdi. La pipeline non ha modificato la produzione (`HEAD` prod rimasto `85cabf57cd32c50868c0175d4e20687d7eb2ef2c`, health 200).

Fallimenti rilevati dai log GitHub e correzioni applicate:

- **test-frontend** (1 test fallito su 730): `SuperAdminAffiliations.test.tsx` costruiva `new Response(new Blob(...))`; su Node 20/jsdom il `Blob` non espone `.stream()`. Sostituito con `new Response("image", ...)`. Test mirato: 6/6 passati; suite completa locale 730/730.
- **test-backend** (7 test falliti su 1547, 12 saltati):
  - 4 fallimenti da `frontend/dist` assente nel job backend (`test_public_signup_meta` x2 e `test_legacy_admin_login_is_not_mounted` / `test_legacy_password_only_admin_login_is_not_mounted`, 404 invece di 405). Il job ora installa Node 20, esegue `npm ci` e `npm run build` prima di `pytest`, così i test SPA usano la build reale come in locale/produzione.
  - 2 fallimenti in `test_golden_age_card_rendering` per font di sistema diversi sul runner (DejaVu vs Arial/default); il test ora usa il font bundled `frontend/public/card-art/geist.ttf`, rendendo deterministica la verifica di fit.
  - 1 fallimento in `test_google_wallet_artwork` per antialiasing FreeType leggermente diverso nella sola fascia wordmark; il confronto con l'anteprima ora ammette differenze solo nella fascia wordmark entro l'1% dei pixel, mantenendo identiche emblema e sfondo.
- **test-postgres**: i 53 test sono passati (0 skip, 0 failure) in 91,89 s; il job è fallito nel post-step `Set up Python` perché `cache: pip` non trovava `/home/runner/.cache/pip` usando `--no-cache-dir`. Rimosso `cache: pip` da `test-backend` e `test-postgres`.

Verifica locale dopo le correzioni: 33 test backend mirati passati (inclusi workflow e pagine pubbliche), `test_deploy_workflow.py` e `test_spa_static_files.py` verdi, YAML valido, 21 script workflow con sintassi bash valida, suite frontend 730/730 passata. Un test non correlato (`test_audit_registry::test_legacy_integration_context...`) è fallito una volta nella suite completa locale ed è passato al rerun isolato; la seconda esecuzione CI resta il gate definitivo.

I file corretti sono stati aggiunti nel commit `33460c2`, pubblicato su `Main`. La seconda esecuzione (run `49613380833`) ha visto `test-frontend`, `test-postgres` e i passi di build backend verdi; `test-backend` ha fallito solo i 2 test `test_public_signup_meta` perché il workflow impostava `FRONTEND_URL=http://localhost:8000`, mentre i test verificano il fallback `http://testserver` quando `FRONTEND_URL` non è configurato (come in locale). Rimossa `FRONTEND_URL` dall'ambiente del job `test-backend`; `build-images`/`deploy` nuovamente saltati, produzione invariata.

Durante il terzo run è emerso un rischio del path-filter: i commit di sola correzione CI (`33460c2`, `6599d1a`) non toccavano i percorsi `app_runtime`, quindi anche con test verdi non avrebbero costruito una nuova immagine contenente le modifiche di `629fa1b`; il run è stato annullato prima di un deploy senza nuova immagine. Aggiunti `.github/workflows/deploy-hetzner.yml` e `.dockerignore` al filtro `app_runtime` e pubblicato un nuovo commit: il cambiamento del workflow stesso forza la build dell'immagine dallo snapshot corrente (che include tutte le modifiche di Fase 1–2) prima del deploy.

## Rilascio completato (15 dicembre 2026)

- Commit distribuito: `0db5718f5cf7f35d29088e08502ba0b66e232ef8` su `Main` (include `629fa1b`, `33460c2`, `6599d1a` e `0db5718`).
- Pipeline GitHub Actions `49617224076`: **success**. `test-frontend`, `test-backend`, `test-postgres`, `build-images` e `deploy` tutti verdi; i tre job di test sono terminati prima di build e deploy. La build dell'immagine runtime è stata eseguita perché il workflow modificato rientra nel filtro `app_runtime`.
- Produzione post-deploy (verifica SSH read-only):
  - `git rev-parse HEAD` = `0db5718f5cf7f35d29088e08502ba0b66e232ef8`, branch `Main`, worktree pulito;
  - `APP_RUNTIME_IMAGE=ghcr.io/edobuflit/assonam-app-runtime:0db5718f5cf7f35d29088e08502ba0b66e232ef8`, digest `sha256:afd7959ea2151d2f06e327ea8bb97051ef0b2e171e00eb6bc39702d09a01973e`, `GIT_SHA` allineato, `BUILD_TIME=2026-12-15T18:45:45Z`;
  - tutti i servizi dell'app runtime (web e worker) healthy, web healthy/0 restart, tutti i worker con 0 restart;
  - `/health` HTTP 200 `{"status":"ok","db":true}`, home HTTPS 200 con asset `/assets/index-B_Yjv4UE.js` e `/assets/index-BDAVgsNO.css` (stessi hash della build locale, entry 200);
  - `alembic current` = `20261206_01_comm_drafts (head)`, nessuna migrazione nuova applicata;
  - smoke S01 post-deploy: 0 direttive statiche `/uploads/` in Nginx, upload pubblico 200, upload privato 404; pagina iscrizione pubblica 200 con `<title>Iscriviti ora...` e `og:image` iniettati;
  - backup pre-release ancora presente; disco 65% (13 GB liberi), inode 19%; immagine precedente `85cabf5` e digest conservati per rollback.
- [Pipeline di rilascio](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/49617224076).
