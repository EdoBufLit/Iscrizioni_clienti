# Revisione pre-release indipendente · Fasi 3 e 4

**16 dicembre 2026 · revisione indipendente · base di produzione `0db5718f5cf7f35d29088e08502ba0b66e232ef8` · albero di lavoro con Fasi 3 e 4**

Revisione tecnica indipendente del diff combinato Fase 3 + Fase 4, correzione delle regressioni introdotte, esecuzione dei test obbligatori e preparazione operativa del rilascio. Le verifiche su produzione sono in sola lettura; le uniche scritture sono il backup PostgreSQL e gli ambienti effimeri isolati, rimossi al termine. Nessun deploy eseguito prima del giudizio.

---

## 1. Commit di riferimento e candidato

| Voce | Valore |
|---|---|
| **Commit di riferimento (baseline)** | `0db5718f5cf7f35d29088e08502ba0b66e232ef8` — release Fasi 1–2, verificato in produzione via SSH (`git rev-parse HEAD` in `/opt/assonam/app`, branch `Main`, worktree pulito) |
| **HEAD locale** | `2c42b91` — `Record phase 1-2 release deployment [skip ci]`, sola documentazione, non distribuito |
| **Commit candidato** | albero di lavoro su `2c42b91`: 82 file modificati/eliminati + 14 file nuovi non tracciati. Lo SHA del commit di rilascio è registrato in `RELEASE_2_DEPLOY_REPORT.md` |
| **Immagine in esercizio** | `ghcr.io/edobuflit/assonam-app-runtime:0db5718f…`, digest `sha256:afd7959ea2151d2f06e327ea8bb97051ef0b2e171e00eb6bc39702d09a01973e`, creata `2026-12-15T18:45:45Z` |
| **Alembic** | produzione `20261206_01_comm_drafts (head)`; nessuna revisione nuova nel candidato |

Il candidato **non introduce migrazioni, modifiche di schema o DDL**. Le modifiche a `app/models.py` sono esclusivamente sostituzioni di default Python (`datetime.utcnow` → `utcnow_naive`), senza variazione di colonne, tipi o vincoli.

---

## 2. Riepilogo degli interventi revisionati

| Area | File principali | Esito della revisione |
|---|---|---|
| D03 campagne | `app/routes/org_admin.py`, `frontend/src/lib/api.ts`, `CommunicationsOverview.tsx` | Corretto. Proiezione leggera, aggregazione SQL dei destinatari, paginazione opzionale con default invariato |
| D04 incassi | `app/services/member_accounting.py` | Corretto. Equivalenza semantica verificata riga per riga |
| D05 soci | `app/routes/org_admin.py`, `frontend/src/lib/api.ts` | Corretto. Precedenza degli stati documentali equivalente; `include_summary` omettibile con default compatibile |
| D06 metriche | `app/routes/org_admin.py` | Corretto. I KPI sono equivalenti ai filtri della lista (verificato analiticamente) |
| D07 ricerca | `app/services/member_search.py` | Corretto. Streaming con conteggio, ordine e totale invariati |
| D08 PostgreSQL | `scripts/diagnose_phase3_postgres.py` | Diagnosi soltanto, nessuna modifica al repository |
| D09 import/export | `app/services/member_imports.py`, `member_exports.py`, `app/routes/org_admin.py` | Corretto. Semantica dei duplicati e ordine dei lock preservati |
| D10 connessioni | `app/routes/membership_payments.py` | Corretto. Ordine provider → lock e idempotenza preservati |
| D11 operazioni sincrone | `app/routes/org_admin.py` | Parziale dichiarato. Maschera Pillow pixel-identica verificata |
| D12 worker | `app/workers/email_sender.py` | Misure introdotte, ordine invariato |
| Q02 codice morto | 23 file eliminati | Corretto, nessun consumatore residuo |
| Q03 dipendenze | `frontend/package.json`, `package-lock.json`, `vite.config.ts` | Corretto, lockfile coerente |
| Q05 date | `app/time_utils.py` (nuovo) + 16 moduli | Corretto, con rischio dati documentato |
| Q07 build/CI | `Dockerfile*`, `docker/evolution-lite/Dockerfile`, `.dockerignore`, workflow | Corretto |
| Q08 renderer | `scripts/sync-assets.cjs` (nuovo), rimozioni asset | **Regressione individuata e corretta** (vedi §4) |

---

## 3. Stato di ogni rilievo dell'audit

### Fase 3 — backend e scalabilità

| Rilievo | Stato dichiarato | Stato verificato | Note |
|---|---|---|---|
| D03 · Panoramica Comunicazioni | Completato | **Confermato** | 4 SELECT costanti; 5.000 destinatari 4,6 ms, picco 0,20 MB, 1.321 byte di risposta |
| D04 · Incassi | Completato | **Confermato** | 7 SELECT costanti su 100/1.000/5.000; parità al centesimo coperta dai test |
| D05 · Soci | Completato | **Confermato** | 9 SELECT con riepilogo, 7 senza; stati e totali invariati |
| D06 · Metriche | Completato | **Confermato** | 5 SELECT HTTP; 5.000 soci 9,6 ms |
| D07 · Ricerca soci | Completato | **Confermato** | 3 SELECT; memoria limitata alla pagina |
| D08 · Indici PostgreSQL | Diagnosi | **Confermato** | Nessuna migrazione, nessun indice rimosso |
| D09 · Import/export | Completato con limite XLSX | **Confermato** | Commit 5.000 righe: 13 SELECT; CSV in streaming |
| D10 · Connessioni provider | Completato | **Confermato** | Connessione rilasciata prima dell'I/O provider |
| D11 · Operazioni sincrone | Parziale | **Confermato parziale** | Solo il percorso immagini; ORM/Stripe rinviati |
| D12 · Coda email | Misure introdotte | **Confermato** | Ciclo condiviso, ordine invariato, separazione rinviata |

### Fase 4 — qualità della repository

| Rilievo | Stato dichiarato | Stato verificato | Note |
|---|---|---|---|
| Q02 · Codice morto | Completato | **Confermato** | 23 file eliminati, nessun riferimento residuo in codice, config, CI, Docker o test |
| Q03 · Dipendenze 3D/GSAP | Completato | **Confermato** | 4 pacchetti rimossi, nessun import, lockfile coerente, nessun bump di versione |
| Q05 · Date e warning | Completato con seguito | **Confermato con riserva** | Parser unico corretto; 247 `datetime.utcnow` residui in `app/` |
| Q07 · Build e immagini | Completato | **Confermato** | Tre immagini costruite da contesto pulito |
| Q08 · Asset renderer | Completato | **Corretto in questa revisione** | Regressione funzionale individuata e risolta |

### Rilievi non in perimetro (Fasi 1–2, verificati per non-regressione)

U01, U02, U03, U04, U05, U06, U07, U08, U09, U10, U11, U12, U13, D01, D02, S01, Q06 — **nessuna regressione rilevata** (vedi §7).

---

## 4. Problemi individuati e corretti

### 4.1 · Regressione bloccante — il worker video ricostruisce il renderer a ogni job e la cache bundle Remotion cresce senza limite

**Introduzione**: Fase 4, Q08 (asset del renderer).

**Causa radice (due difetti combinati).**

1. `video-renderer/services/welcome-video/scripts/sync-assets.cjs` riscriveva **senza condizioni** le copie derivate con `fs.copyFileSync`, modificandone l'mtime a ogni esecuzione. Le copie generate sono input di fingerprint: `public/` compare sia in `_renderer_fingerprint_targets` (`app/services/affiliation_video.py:172-181`) sia in `buildBundleFingerprint` (`video-renderer/services/welcome-video/src/renderHud.ts:163-195`). Entrambi i fingerprint includono l'mtime (`int(st_mtime)` / `Math.floor(mtimeMs)`).
2. `_ensure_renderer_build` (`app/services/affiliation_video.py:276-338`) calcolava il fingerprint **prima** della build e lo persisteva tale e quale. Poiché la build rigenera input fingerprinted, il valore salvato non poteva mai corrispondere allo stato successivo.

**Effetto in produzione (worker video Linux).**

- Ogni job video eseguiva un `npm run build` completo (`rebuild_reason=source_fingerprint_changed`).
- Ogni render produceva un fingerprint bundle diverso, quindi `resolveServeUrl` creava una **nuova directory** `CACHE_ROOT/bundles/<fingerprint>` senza alcuna potatura (`renderHud.ts:197-233`) → **crescita illimitata del disco** nel container del worker, su un host già al 70–74% di utilizzo.
- Nessun hit della cache bundle: costo completo di webpack a ogni render.

Prima della Fase 4 `public/` era tracciato e `npm run build` non lo toccava, quindi entrambe le cache erano stabili.

**Correzione.**

- `scripts/sync-assets.cjs`: la copia viene saltata quando la destinazione esiste già con contenuto identico (confronto dimensione + byte). Il risultato è idempotente e **mtime-stabile**.
- `app/services/affiliation_video.py`: il meta di build viene scritto con il fingerprint **ricalcolato dopo la build**, così descrive lo stato reale dell'albero.

**Test di regressione aggiunti (riprodotti in rosso prima della correzione).**

- `tests/test_affiliation_video_service.py::test_ensure_renderer_build_persists_post_build_fingerprint` — falliva con `assert '3b62331f…' == '88cd6ec1…'` prima della correzione; verifica inoltre che la chiamata successiva **non** riesegua la build.
- `tests/test_renderer_asset_sync.py::test_sync_assets_is_idempotent_and_preserves_mtimes` — falliva prima della correzione; rende la destinazione di sola lettura per provare che la copia viene saltata (comportamentale, valido su ogni piattaforma; su Windows `copyFileSync` preserva l'mtime e un test basato solo su mtime non avrebbe riprodotto il difetto).
- `tests/test_renderer_asset_sync.py::test_sync_assets_rewrites_a_diverging_copy` — garantisce che una copia divergente venga comunque rigenerata.

**Verifica end-to-end nel container costruito** (due render consecutivi con lo stesso seed):

| Run | `status` | `bundleCacheHit` | `bundleFingerprint` | Directory bundle |
|---|---|---|---|---|
| 1 | `done` | `false` | `51a0e85e414f7644e4f3402826396657498b2f4d` | 1 |
| 2 | `done` | **`true`** | `51a0e85e414f7644e4f3402826396657498b2f4d` | **1** |

### 4.2 · Difetto latente — `membersCacheKey` non include `include_summary`

**Introduzione**: Fase 3, D05. `fetchOrgAdminMembers` espone il parametro `include_summary`, ma `membersCacheKey` (`frontend/src/lib/dashboardCacheKeys.ts`) non lo considerava: due chiamate con gli stessi filtri di lista ma `include_summary` diverso avrebbero condiviso la stessa voce di cache SWR, restituendo dati errati.

**Impatto attuale**: nessuno, perché nessun chiamante passa `include_summary: true` e nessun consumatore legge `summary` (`OrgAdminMembersResponse.summary` è opzionale). È un difetto latente che diventa un errore di dati al primo utilizzo.

**Correzione**: la chiave include `include_summary=true` solo quando richiesto. La chiave di default resta **identica** a prima, quindi prefetch e cache delle Fasi 1–2 non cambiano.

**Test di regressione**: `frontend/src/lib/dashboardCacheKeys.test.ts` (3 casi) — stabilità della chiave di default, separazione con `include_summary: true`, forma della chiave quote invariata.

### 4.3 · Osservazioni non corrette (fuori perimetro)

- **Copertura della preview email**: il test rimosso `SandboxedEmailPreview.test.tsx` verificava `sandbox=""` e `referrerpolicy="no-referrer"` su un componente **morto**. La superficie attiva `PreviewFrame` (`MessagesComposerHub.tsx:595`) usa `sandbox="allow-same-origin"` e non imposta `referrerPolicy`: è lo stato preesistente della superficie attiva, non una regressione delle Fasi 3–4. Il nuovo `MessagesComposerHub.preview.test.tsx` verifica la superficie reale (assenza di `allow-scripts`, srcdoc, stato vuoto). **Nessuna modifica applicata**; annotato come residuo.
- **Endpoint `POST /affiliations/video-jobs/run` nel container web**: con `COPY . .` → `COPY app ./app`, `/app/video-renderer` non esiste più nell'immagine web. L'endpoint fallisce ora con «Renderer directory not found» invece che all'assenza di `npm`/`ffmpeg`. L'immagine web (`python:3.11-slim`) non ha node né ffmpeg: l'endpoint era **già non funzionante** in produzione. Il percorso attivo è il container `affiliation-video-worker`. **Nessuna regressione funzionale.**
- **`.dockerignore`**: i pattern `*.png`/`*.mp4`/`*.pem` usano la semantica `filepath.Match` di Docker (`*` non attraversa `/`) e quindi si applicano solo alla radice del contesto; le negazioni `!…/assets/**/*.png` sono difensive e di fatto ininfluenti. L'esito è corretto (gli asset canonici sono inclusi, `data/` e `secrets/` sono esclusi esplicitamente).

---

## 5. Metriche prima/dopo

### 5.1 · Query e tempi SQL (SQLite, fixture equivalenti all'audit, `scripts/bench_phase3.py`)

Misure ripetute in questa revisione con lo stesso script e le stesse fixture del report di Fase 3. **Sono misure SQLite di funzione, non temi PostgreSQL né tempi HTTP di produzione.**

| Caso | Dimensione | SELECT prima | SELECT dopo | Mediana prima | Mediana dopo |
|---|---:|---:|---:|---:|---:|
| D03 campagne | 100 destinatari | 3 | 4 | 17,44 ms | **3,64 ms** |
| D03 campagne | 1.000 | 3 | 4 | 160,34 ms | **3,57 ms** |
| D03 campagne | 5.000 | 3 | 4 | 785,08 ms | **4,63 ms** |
| D04 incassi | 100 acquisti | 59 | **7** | 13,41 ms | **4,23 ms** |
| D04 incassi | 1.000 | 59 | **7** | 13,90 ms | **4,55 ms** |
| D04 incassi | 5.000 | 59 | **7** | 17,59 ms | **8,70 ms** |
| D05 soci (HTTP) | 5.000 soci | 10 | **9** / **7** senza riepilogo | 9,38 ms | **8,75** / **7,78 ms** |
| D06 metriche (HTTP) | 100 / 1.000 / 5.000 | 10 | **5** | 8,10 / 24,46 / 107,45 ms | **5,13 / 6,09 / 9,65 ms** |
| D07 ricerca | 100 / 1.000 / 5.000 | 3 | 3 | 2,68 / 8,99 / 38,15 ms | 2,45 / 9,16 / 39,15 ms |

Picco di memoria D03: 265,7 MB → **0,20 MB** con 5.000 destinatari; byte di risposta 1.321 (invariati). D07: la memoria resta limitata alla pagina (0,50 MB su 5.000 soci) mentre la CPU resta proporzionale ai candidati, come dichiarato.

### 5.2 · Import/export (SQLite, `scripts/bench_phase3_io.py`)

| Operazione | 100 | 1.000 | 5.000 | 50.000 |
|---|---:|---:|---:|---:|
| Anteprima SELECT | 3 | 4 | 12 | — |
| Commit SELECT | 4 | 5 | **13** | — |
| Limite teorico del commit precedente (2N) | 200 | 2.000 | 10.000 | — |
| CSV primo byte | 2,37 ms | 2,28 ms | 2,82 ms | 2,28 ms |
| CSV blocchi | 2 | 3 | 8 | 68 |
| CSV byte totali | 8.267 | 83.967 | 423.967 | 4.338.967 |
| CSV picco memoria | 0,72 MB | 3,62 MB | 3,80 MB | 3,84 MB |

### 5.3 · Build e dipendenze

| Metrica | Prima | Dopo | Variazione |
|---|---:|---:|---:|
| Dipendenze dirette frontend | 32 | 28 | −4 |
| Voci pacchetto nel lockfile | 676 | 610 | −66 |
| Build frontend (`npm run build`) | — | 13,80 s | nessun miglioramento rivendicato |
| Precache PWA | 15 voci / 864,20 KiB | 15 voci / 857,58 KiB | −6,62 KiB |
| Immagine app runtime | 134.515.086 B (9 layer) | **122.147.097 B (11 layer)** | −9,2% |
| Immagine video worker | 601.478.314 B (15 layer) | **590.288.185 B (16 layer)** | −1,9% |
| Immagine Evolution | 184.744.148 B (16 layer) | **184.763.755 B (16 layer)** | +0,01% |
| Warning suite backend (Python 3.12) | 32.683 | **11.420** | −65,1% |

Le tre immagini sono state costruite in questa revisione su contesto pulito (copie generate del renderer rimosse per simulare un clone nuovo). Il bundle JS non cambia con la rimozione di `three`/`gsap` perché non erano importati: il beneficio è nel grafo delle dipendenze e nell'installazione, non nel trasferimento al browser.

### 5.4 · Navigazione (Playwright, Chromium 160.0.8195.19, stesse condizioni della baseline)

| Scenario | Metrica | Fase 1–2 documentata | Misurata ora |
|---|---|---:|---:|
| Freddo, click senza intenzione | p75 / p95 | 566 / 576 ms | **567 / 569 ms** |
| Caldo, seconda visita | p75 / p95 | 136–148 / 147–152 ms | **149 / 151 ms** |
| Freddo, focus 500 ms prima | p75 / p95 | 145–160 / 155–166 ms | **145 / 155 ms** |
| Frame con menu nascosto (massimo) | — | 0 | **0** |
| Prefetch su focus | — | 20/20 | **20/20** |

---

## 6. Test eseguiti, superati, falliti e saltati

### 6.1 · Riepilogo

| Suite | Esito | Dettaglio |
|---|---|---|
| **Frontend completa** | **734 superati, 0 falliti** | 108 file, `npm run test:run -- --maxWorkers=4 --reporter=dot`, 46,98 s |
| **Type checking TypeScript** | **superato** | `tsc -b --noEmit`, exit 0 |
| **Build frontend di produzione** | **superata** | exit 0, PWA generata, 15 voci in precache |
| **Backend completa** | **1.578 superati, 16 saltati, 0 falliti** | 229,00 s; 11.420 warning; nessun filtro warning |
| **PostgreSQL dedicata (isolata)** | **53 superati, 0 saltati, 0 falliti** | PostgreSQL 16 effimero, `--noconftest`, 8 suite, 191,53 s |
| **Test di concorrenza** | **inclusi e verdi** | ultima tessera, pagamenti, account, timeout, nelle 53 suite PostgreSQL |
| **Build immagini Docker** | **3/3 riuscite** | app, video worker, Evolution, da contesto pulito |
| **Installazioni pulite da lockfile** | **riuscite** | `npm ci` (frontend, renderer, Evolution) e `pip install --require-hashes -r requirements.lock` (CI PostgreSQL e build web) |
| **Smoke worker** | **superato** | `python -m app.workers.email_sender --once`, exit 0, tutte le fasi eseguite |
| **Smoke renderer video** | **superato** | 2 render consecutivi `status=done`, 12,05 s, h264/aac, 2.565.829 byte, cache bundle hit al secondo run |
| **Smoke app runtime** | **superato** | `/health` 200 `{"status":"ok","db":true}`, `/version` 200, home 200, 0 restart |
| **Playwright desktop e mobile** | **superati** | 1366 e 390 px, nessun errore JS |
| **Isolamento multi-tenant** | **verificato** | D03 con due associazioni; D04–D07 per ispezione del codice e suite esistenti |
| **Pipeline CI/CD** | **verificata staticamente** | YAML valido, catena `test-* → build-images → deploy`, guardia `tests < 53` |
| **`git diff --check`** | **superato** | exit 0 |
| **`compileall`** | **superato** | `app init_db.py scripts`, exit 0 |

### 6.2 · Test saltati (16, tutti coperti)

| Modulo | Motivo | Copertura |
|---|---|---|
| 5 moduli PostgreSQL + 5 test `test_db_timeouts` | richiedono `APP_ENV=test`, database `stock_tests` e `--noconftest` | **eseguiti e superati** nelle 53 suite PostgreSQL isolate |
| 2 test OpenSSL Apple Wallet | `openssl` assente su Windows | non eseguiti in questa revisione (eseguiti e superati in container Linux nella release Fasi 1–2) |
| 1 test symlink | symlink non disponibili su Windows | non eseguito in questa revisione |
| 1 test worker supervisor Linux | specifico Linux | non eseguito in questa revisione |

**Nota di onestà**: i 4 test Linux-specifici **non sono stati rieseguiti** in questa revisione. Erano stati eseguiti e superati in container Linux effimero durante la revisione della release Fasi 1–2 e durante la Fase 3/4. Non sono stati ri-verificati ora.

### 6.3 · Fallimento intermittente osservato

`tests/test_audit_registry.py::test_legacy_integration_context_is_resolved_without_changing_the_tenant_boundary`

- **Osservazione**: 2 fallimenti su 10 esecuzioni complete della suite backend in questa revisione (run 1 e run 5); 8 esecuzioni completamente verdi.
- **Isolamento**: il test passa sempre in esecuzione isolata (6/6, tre volte) e in sottoinsieme (3/3).
- **Causa per costruzione**: il test chiama `list_audit_events(db, limit=2)` **senza alcun filtro**, che restituisce i **due eventi di audit globali con id più alto** (`order_by(OperationLog.id.desc()).limit(...)`). Il test assume che quei due eventi siano esattamente quelli che ha appena creato: dipende quindi dallo stato globale della tabella `operation_logs` prodotto dagli altri test della sessione. Con un evento estraneo a id superiore, `items[row.id]` solleva `KeyError`.
- **Natura**: difetto di **isolamento del test**, non del prodotto. Il file di test e `app/services/audit_registry.py` **non sono modificati** dalle Fasi 3–4. Il confine tenant è verificato da `list_audit_events(db, org_id=…)["items"] == []`, che non può fallire per questo meccanismo.
- **Confronto con la baseline**: 0 fallimenti su 3 esecuzioni complete della baseline `2c42b91` (campione non conclusivo: con un tasso del 20% la probabilità di 3 esecuzioni pulite è ≈ 51%).
- **Decisione**: **non modificato**. La correzione richiederebbe di alterare un test esistente non introdotto dalle Fasi 3–4, contro il vincolo esplicito di non indebolire i test e di non ampliare il perimetro. È registrato come rischio residuo con contromisura operativa (§9, R1).

---

## 7. Protezione delle ottimizzazioni precedenti (Fasi 1–2)

| Area | Verifica | Esito |
|---|---|---|
| Persistenza del layout durante la navigazione | Playwright, 20 campioni per scenario | **0 frame con menu nascosto**, stesso nodo DOM |
| Prefetch delle route | Playwright, focus 500 ms prima del click | **20/20** |
| Deduplicazione profilo e versione | 5 navigazioni interne Org Admin, 1366 e 390 px | **1 GET `/auth/me` e 1 `/version`** per larghezza |
| Isolamento e invalidazione della cache | Suite `swrCache`, `authCacheSync`, `sessionRequests` | verdi; chiave di default `membersCacheKey` invariata |
| Sessioni, autenticazione, logout, revoca | Suite dedicate + E2E della release precedente | verdi |
| Caricamento progressivo dell'Agenda | Playwright 1366 e 390 px | **5 richieste iniziali**, 0 tavoli/mappa in sola agenda, **1 giorno / 0 riepilogo** al cambio pagina, prima riga 267 / 253 ms |
| Correttezza dei filtri delle prenotazioni | Suite `test_booking_read_regressions` | verdi |
| Aggiornamento dei KPI | Suite `OrgAdminAnalytics` e `test_performance_reads` | verdi |
| Comunicazioni e notifiche | Playwright + suite | **1 GET impostazioni**, progressbar a 859 / 871 ms; **1 feed notifiche** `?limit=20` con 5 elementi proiettati |
| Caricamento differito dell'onboarding | Playwright | 10.899 byte prima dell'avvio, motore da 99.458 byte solo dopo «Rivedi guida» |
| Aggiornamenti PWA e service worker | Build di produzione | PWA generata, 15 voci in precache |
| Recupero degli asset con hash di release precedenti | `tests/test_spa_static_files.py` (9 test) | verdi, fallback deterministico e non immutabile |

Nessuna regressione delle Fasi 1–2 rilevata.

---

## 8. Compatibilità API e database

### API

| Endpoint | Modifica | Compatibilità |
|---|---|---|
| `GET /api/org-admin/communications/campaigns` | nuovi `limit` (1–200) e `offset` opzionali | **retrocompatibile**: senza parametri il comportamento è identico (tutte le campagne, `total = len(items)`) |
| `GET /api/org-admin/members` | nuovo `include_summary` con default `true` | **retrocompatibile**: il client invia `include_summary=false`; il campo `summary` è opzionale nel tipo e nessun consumatore lo legge |
| `GET /api/org-admin/members/export/csv` | corpo in streaming con sessione dedicata | **byte-identico**: BOM, separatore, terminatore, intestazioni, ordine, date e neutralizzazione delle formule invariati |
| `GET /api/org-admin/members/export/xlsx` | rimosso il doppio conteggio | insieme di righe invariato (il limite precedente era già ≥ del risultato) |
| Webhook SumUp | `expunge` + `rollback` prima dell'I/O provider, rilettura sotto lock | **invariato**: ordine provider → lock, idempotenza, monotonia dello stato |
| `GET /api/org-admin/metrics` | KPI in un'unica aggregazione | **stesse chiavi e stessi valori** |

Nessuna chiave JSON rimossa o rinominata. Nessun `response_model` introdotto o rimosso.

### Database

- **Nessuna migrazione nuova**: `alembic/` non modificato; head `20261206_01_comm_drafts` in produzione e nel candidato.
- **Nessuna modifica di schema**: `app/models.py` cambia solo i default Python; colonne, tipi, nullability, indici e vincoli sono invariati.
- **Contratto temporale** (`app/time_utils.py`): le colonne `DateTime` naive esistenti continuano a rappresentare UTC. I valori ISO senza offset e i `datetime` naive sono interpretati come UTC come prima. **Cambia** il trattamento dei valori con offset non UTC: ora vengono convertiti in UTC invece di avere l'offset rimosso. I provider attualmente in uso (Evolution, Green API) inviano epoch o `Z`, quindi i dati esistenti non sono interessati. Non è stato eseguito alcun backfill.

---

## 9. Rischi residui

| # | Rischio | Gravità | Contromisura |
|---|---|---|---|
| R1 | `test_legacy_integration_context_is_resolved_without_changing_the_tenant_boundary` fallisce in modo intermittente (~20% delle esecuzioni complete), bloccando il gate `test-backend` | Media (operativa) | Se il job fallisce **solo** su questo test, rilanciare il workflow e verificare che non vi siano altri fallimenti. Il test è in un'area non modificata; il difetto è di isolamento del test, non del prodotto |
| R2 | Il rilascio ricostruisce e ridistribuisce **anche** il container Evolution e il worker video | Media | La sessione WhatsApp è persistita nel volume nominato `evolution_instances` e nel database `evolution`: il recreate del container non richiede una nuova scansione del QR. Il deploy verifica `/verify-creds` e `RestartCount == 0` |
| R3 | Il worker video in esercizio gira su un'immagine di 11 giorni; la nuova immagine è verificata solo da smoke sintetico | Media | Smoke con due render consecutivi e cache bundle verificata; canary post-deploy con controllo di restart e log |
| R4 | Il parser temporale cambia il significato degli istanti per i valori con offset non UTC | Bassa | I provider attuali usano epoch/`Z`; nessun backfill eseguito; da rivalutare se cambia il provider |
| R5 | 247 riferimenti `datetime.utcnow` restano in `app/` (45 file) | Bassa | Debito dichiarato, non nascosto; nessun filtro warning aggiunto |
| R6 | XLSX ancora costruito in memoria | Bassa | Limite dichiarato; CSV realmente in streaming |
| R7 | D08: nessun nuovo indice; scansione sequenziale con ordinamento per la lista soci e `ILIKE` per la ricerca | Bassa | Proposte fuori Fase 3, richiedono migrazione e misure rappresentative |
| R8 | D11: ORM sincroni in route async e webhook Stripe con `FOR UPDATE` | Bassa | Rinviato; richiede prove di concorrenza dedicate |
| R9 | D12: il ciclo del worker resta seriale | Bassa | Misure per fase introdotte; separazione rinviata a metriche produttive |
| R10 | La preview email attiva non imposta `referrerpolicy` e usa `sandbox="allow-same-origin"` | Bassa | Stato preesistente della superficie attiva; `allow-scripts` assente, nessuna esecuzione di script |
| R11 | 4 test Linux-specifici non rieseguiti in questa revisione | Bassa | Superati in container Linux nella release precedente; da ripetere in CI |
| R12 | Il job `test-postgres` su GitHub Actions non è mai stato eseguito con il candidato | Media | È il gate obbligatorio; il deploy avviene solo se verde |

---

## 10. Interventi rinviati

- **D08**: indice composito per l'ordinamento di `/members` e indice trigramma per la ricerca testuale; rimozione dei 7 indici `ix_*_id` ridondanti (richiede migrazione dedicata).
- **D09**: generazione XLSX su file temporaneo o job con download autorizzato e scadenza.
- **D10**: prova di saturazione con provider reale e dimensionamento del pool.
- **D11**: offload completo delle route async e del webhook Stripe.
- **D12**: consumatore prioritario dedicato per le mail di accesso.
- **Q05**: conversione dei restanti 247 `datetime.utcnow` per dominio.
- **Q02**: rimozione di `paper_card_exceptions.py`, `maintenance.py`, `low_cards_alerts.py`, coppia shared-scope e `build_golden_age_wallet_assets.py` (richiede conferma del proprietario).
- **Q07**: contesti Docker separati per immagine; build sul runner GitHub Actions (verificata solo su host con cache).
- **Fase 5**: non avviata.

---

## 11. Procedura di rollback

**Nessuna migrazione da invertire**: `alembic` head invariato a `20261206_01_comm_drafts`. Il rollback non richiede ripristino del database.

**Rollback ordinario (raccomandato).**

```bash
git revert <release_commit_sha>
git push origin Main
```

Il workflow riesegue i tre job di test e ricostruisce l'immagine precedente.

**Rollback d'emergenza sul server** (solo operatore autorizzato). Valori verificati in preparazione:

- `PREVIOUS_SHA=0db5718f5cf7f35d29088e08502ba0b66e232ef8`
- `PREVIOUS_IMAGE=ghcr.io/edobuflit/assonam-app-runtime:0db5718f5cf7f35d29088e08502ba0b66e232ef8`
- `PREVIOUS_DIGEST=ghcr.io/edobuflit/assonam-app-runtime@sha256:afd7959ea2151d2f06e327ea8bb97051ef0b2e171e00eb6bc39702d09a01973e`

L'immagine è presente localmente sull'host; **13 tag** `assonam-app-runtime` sono conservati, incluso `85cabf5` (release precedente).

```bash
cd /opt/assonam/app
cp -a .env ".env.rollback-$(date -u +%Y%m%dT%H%M%SZ)"
sed -i "s#^APP_RUNTIME_IMAGE=.*#APP_RUNTIME_IMAGE=${PREVIOUS_DIGEST}#" .env
docker compose -f docker-compose.yml pull web
docker compose -f docker-compose.yml up -d --no-deps web
until docker compose -f docker-compose.yml exec -T web python -c \
  "import json,urllib.request; p=json.load(urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=5)); assert p.get('db') is True" >/dev/null 2>&1; do sleep 2; done
docker compose -f docker-compose.yml up -d --no-deps email-worker low-cards-worker file-deletion-worker \
  whatsapp-webhook-worker membership-payments-worker google-wallet-sync-worker
docker compose -f docker-compose.yml exec -T web alembic current
```

Per il worker video e Evolution, ripristinare i tag precedenti in `.env` (`AFFILIATION_VIDEO_WORKER_IMAGE`, `EVOLUTION_API_IMAGE`) ed eseguire `pull` + `up -d --no-deps` dei rispettivi servizi.

**Backup**: `/opt/assonam/backups/before-phase3-4-release-20261215T221417Z.dump`, 186 MB, SHA-256 `b2fbee944d34cf7a43033369da92ea3714751d5e9bb1d716831096f0ab0fa6fb`, catalogo 1.193 righe. Ripristino verificato in container `postgres:16` effimero: 87 tabelle, 73 organizzazioni, 9.240 soci, `alembic_version=20261206_01_comm_drafts`, identici ai metadati di produzione letti nello stesso momento.

**Non ripristinare il database** se non si sospetta una modifica dati: la release non ne introduce e il ripristino perderebbe le operazioni legittime successive al deploy.

---

## 12. Checklist operativa

### Pre-deploy (completata)

- [x] Commit e immagine di produzione identificati: `0db5718f`, digest `sha256:afd7959e…`
- [x] Stato dei container: 10/10 healthy, **0 restart**
- [x] `/health` 200 `{"status":"ok","db":true}`; `alembic current` = `20261206_01_comm_drafts (head)`
- [x] Nginx effettivo (`nginx -T`): **0 direttive statiche su `/uploads/`**; solo `location /videos/` e `location /` con proxy all'applicazione
- [x] Risorse: disco 71% (11 GB liberi) prima del backup, 74% dopo; inode 24%; 12,4 GB di RAM disponibile
- [x] Backup PostgreSQL creato e ripristino verificato in ambiente isolato
- [x] Immagini di rollback disponibili: 13 tag `assonam-app-runtime`, immagine corrente presente localmente
- [x] Nessuna migrazione nuova; compatibilità del rollback verificata
- [x] Pipeline GitHub Actions: YAML valido, catena `test-frontend` / `test-backend` / `test-postgres` → `build-images` → `deploy`, guardia `tests < 53 or skipped or failures`
- [x] Nessun segreto nei 14 file nuovi e nel diff; `output/`, `.venv/`, `data/uploads/`, `test-results/` esclusi da Git
- [x] `git diff --check` e `compileall` superati
- [x] Suite locale frontend, backend, PostgreSQL isolata, Docker, smoke worker e renderer superati

### Deploy (da eseguire dopo l'autorizzazione)

- [ ] Commit di rilascio pulito su `Main` (esclusi artefatti temporanei e modifiche estranee)
- [ ] Push su `origin/Main` senza force push
- [ ] Pipeline GitHub Actions: `test-frontend`, `test-backend`, `test-postgres` verdi prima di `build-images`
- [ ] `build-images` e `deploy` verdi

### Post-deploy

- [ ] SHA della versione effettivamente distribuita
- [ ] `/health`, `/version`, connettività PostgreSQL
- [ ] Stato dei container e assenza di riavvii anomali (inclusi worker video ed Evolution)
- [ ] Stato delle migrazioni
- [ ] Errori applicativi nei log
- [ ] Login e logout per tutti i ruoli
- [ ] Dashboard, Soci, Agenda, Comunicazioni, Contabilità
- [ ] Disponibilità degli asset pubblici e protezione degli asset privati
- [ ] Stato dei worker
- [ ] Aggiornamento PWA e service worker
- [ ] Assenza di regressioni evidenti nella navigazione

---

## 13. Giudizio conclusivo

### **GO**

Il giudizio è supportato da evidenze concrete raccolte in questa revisione:

1. **Le metriche dichiarate dalle Fasi 3 e 4 sono riproducibili.** Tutti i benchmark D03–D07 e D09 sono stati ripetuti con gli stessi script e le stesse fixture, e i valori coincidono con il report di Fase 3 entro la variabilità della misura.
2. **Le modifiche sono semanticamente equivalenti.** D04, D05, D06, D07, D09, D10 e Q05 sono stati verificati riga per riga: nessuna perdita di dati, nessun cambio di semantica contabile, nessuna variazione di confine tenant. In due punti la Fase 3 ha **rafforzato** l'isolamento (`TemporaryMembershipPurchase.org_id == receipt.org_id` in `suggestions`; `EmailCampaignRecipient.association_id` nell'aggregato campagne).
3. **Una regressione bloccante introdotta dalla Fase 4 è stata individuata e corretta** con test di regressione riprodotti in rosso e verifica end-to-end nel container costruito (§4.1).
4. **Tutte le suite obbligatorie sono verdi**: frontend 734/734, backend 1.578/1.578, PostgreSQL isolata 53/53, tre immagini Docker costruite, smoke worker, renderer e app runtime superati.
5. **Le ottimizzazioni delle Fasi 1–2 sono preservate**: 0 frame con menu nascosto, prefetch 20/20, 1 GET profilo/versione, 5 richieste iniziali in Agenda, 1 GET impostazioni, motore del tour differito.
6. **La preparazione operativa è completa**: produzione pulita a `0db5718f`, backup PostgreSQL creato e ripristinato con successo, immagini di rollback disponibili, Nginx verificato, nessuna migrazione da invertire.

**Condizioni vincolanti per il deploy.**

- Il deploy è consentito **solo se** i tre job `test-frontend`, `test-backend` e `test-postgres` risultano verdi. Non aggirare i gate.
- Se `test-backend` fallisce **esclusivamente** su `test_legacy_integration_context_is_resolved_without_changing_the_tenant_boundary`, rilanciare il workflow una volta e verificare che non vi siano altri fallimenti (R1). Se il fallimento riguarda altri test, **interrompere**.
- Dopo il deploy, verificare con priorità il worker video (R3) e il container Evolution (R2): controllare `RestartCount`, log e, per Evolution, la risposta di `/verify-creds`.

**Non è stato dichiarato superato nulla che non sia stato realmente eseguito.** I 4 test Linux-specifici non sono stati rieseguiti in questa revisione e sono indicati come tali (§6.2). La prima esecuzione della pipeline GitHub Actions con il candidato resta da effettuare.
