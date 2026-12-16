# Ottimizzazione ASSO.N.A.M. · Fase 4 — pulizia, consolidamento e qualità

**15 dicembre 2026 · base: albero di lavoro con Fasi 1–3 preservate · nessun commit, push o deploy eseguito**

La Fase 4 riduce debito tecnico e file/residui obsoleti senza modificare API, comportamento funzionale, grafica, schema o dipendenze di framework. Non sono state avviate la Fase 5, la modularizzazione di router/componenti React o nuove migrazioni. Le modifiche delle Fasi 3 e 4 restano locali e non distribuite; la produzione non è stata modificata.

## Sintesi per rilievo

| Rilievo | Esito | Intervento | Evidenza chiave |
|---|---|---|---|
| Q02 · Codice morto | **Completato** | Ricostruito il grafo import frontend/backend; eliminati solo moduli senza percorso o legacy non montati | 24 file sorgente rimossi, **5.197 righe** di codice morte; test copertura preview attiva preservato |
| Q03 · Dipendenze | **Completato** | Rimosse `three`, `@react-three/fiber`, `@react-three/drei`, `gsap` e regola Vite `vendor-gsap` | Dirette 32 → 28; lock 676 → 610 voci; `node_modules` pulito 426,1 → 267,1 MB (−37,3%) |
| Q05 · Date/warning | **Completato con seguito progressivo** | Parser WhatsApp unico in `app/time_utils.py`, contratto UTC/offset/naive/Roma, test DST/anno/scadenze, sostituzioni mirate di `datetime.utcnow()` | Suite backend warning 32.683 → 11.420 (−65,1%); 14 nuovi test temporali; nessun filtro warning |
| Q07 · Build/CI | **Completato** | Worker video su `requirements.lock`; Evolution `npm ci`; filtri immagini completati; copie runtime ristrette | Build remote pulite riuscite; app 122,1 MB, worker 592,9 MB, Evolution 184,8 MB; smoke `/health` 200 e render sintetico riuscito |
| Q08 · Asset/renderer | **Completato** | Rimossi `.tmp`, font vuoti e asset orfani; sorgenti canoniche in `assets/`; copie generate da `sync-assets.cjs` in build/preview; ignore aggiornati | 6 copie con SHA-256 identico; video sintetico 12,05 s h264/aac 2.570.538 byte; test dedicato |
| Documentazione | **Completato** | `AGENTS.md` aggiornato con domini, entry point, comandi, sicurezza e canonicità; README renderer e `QA_CHECKLIST.md` allineati | Nessuna documentazione duplicata o nuovo documento operativo ridondante |

## Metodologia e baseline

- Baseline acquisita prima delle modifiche: `git status`, `git diff`, file non tracciati e stato Fasi 1–3 verificati; working tree iniziale 1.205 file (1.198 tracciati + 7 non tracciati Phase 3).
- Analisi import frontend con AST TypeScript su 354 moduli TS/TSX, includendo import statici, re-export, type import, import dinamici letterali, entry point, test, configurazioni e service worker; analisi backend su 524 file Python, entry point Docker/worker/Alembic/script/test e riferimenti dinamici.
- Baseline misurata: frontend 19 dipendenze + 13 dev, 676 voci lock, `node_modules` pulito 426.112.173 byte, `dist` 13.045.810 byte (133 file JS, 6.745.663 byte; CSS 719.188 byte), build 29,23 s, `npm ci` a cache fredda 11,78 s, test 730/107. Backend 27 requisiti diretti, 69 pacchetti lock, 70 nel venv, suite 1558 passati/16 saltati, 32.683 warning. Docker: immagini di produzione esistenti app 134.515.086 byte, video worker 601.478.314 byte, Evolution 184.744.148 byte.
- Ogni gruppo è stato verificato con test mirati prima del gruppo successivo; le suite complete, PostgreSQL e Linux sono state rieseguite alla fine. Le misure Docker remote usano container/immagini temporanei rimossi e non modificano configurazione o dati di produzione.

## Q02 · Codice morto

### Frontend eliminato (9 moduli di produzione, 3.961 righe)

| File | Righe | Motivazione |
|---|---:|---|
| `frontend/src/pages/org-admin/components/communications/MessagesHub.tsx` | 3.040 | Vecchio compositore, nessun import; l'export attivo è `MessagesComposerHub.tsx` |
| `frontend/src/lib/apiClient.ts` | 254 | Wrapper parallelo non importato; l'unico client è `lib/api.ts` |
| `frontend/src/pages/Register.tsx` | 239 | Nessuna route `/registrati`; l'iscrizione attiva è `Iscrizione.tsx`/`join` |
| `frontend/src/hooks/useAuth.tsx` | 155 | Vecchio sottografo auth, referenziato solo dal sottografo morto |
| `frontend/src/hooks/useSuperAdminOrganizationsQueryState.ts` | 116 | Hook non importato; la pagina Super Admin usa stato locale |
| `frontend/src/components/auth/ProtectedRoute.tsx` | 71 | Guardia del vecchio sottografo auth; sostituita dai layout protetti attuali |
| `frontend/src/components/SceneBackground.tsx` | 62 | Componente non importato |
| `frontend/src/pages/org-admin/components/communications/SandboxedEmailPreview.tsx` | 21 | Usato solo dal vecchio `MessagesHub.tsx`; la preview attiva è in `MessagesComposerHub.tsx` |
| `frontend/src/components/auth/index.ts` | 3 | Barrel del solo sottografo auth morto |

- Eliminato anche `SandboxedEmailPreview.test.tsx` (18 righe); la copertura di sicurezza è stata conservata aggiungendo `MessagesComposerHub.preview.test.tsx` che verifica l'iframe della preview attiva (`sandbox="allow-same-origin"`, assenza di `allow-scripts`, srcdoc, stato vuoto). `components/auth/AnnualAuthLayout.tsx` e il relativo CSS sono raggiungibili e sono stati preservati.
- Verificati import dinamici, stringhe, configurazioni, `index.html`, service worker, test frontend/Python e manifest Vite: nessun altro modulo di produzione è irraggiungibile. Restano solo `test/setup.ts`, `vite-env.d.ts` e `types/grapesjs-extra.d.ts` come file di supporto legittimi.

### Backend e script eliminati (15 file Python, 1.236 righe)

| File | Righe | Motivazione |
|---|---:|---|
| `app/routes/admin.py` | 301 | Router HTML legacy importato in `app/main.py` ma mai montato; rimosso anche l'import. Test `legacy_admin_login_is_not_mounted` e MFA restano verdi |
| `app/scripts/repair_sqlite.py` | 263 | Script manuale SQLite senza invocazioni, documentazione o test |
| `app/services/card.py` | 18 | Wrapper di compatibilità senza alcun import; `allocate_next_card` è il percorso attivo |
| `create_tables.py` | 38 | Deprecato nel docstring, sostituito da Alembic/`init_db.py`, zero riferimenti |
| `migrate_v2.py`, `migrate_v3.py`, `migrate_v4.py`, `migrate_v5.py` | 135 | Script SQLite pre-Alembic senza riferimenti; migrazioni attive in `alembic/versions/` |
| `verify_admin.py`, `verify_admin_fixes.py`, `verify_flow.py`, `verify_frontend_decision.py`, `verify_login_org.py`, `verify_org_detail.py`, `verify_public.py` | 481 | Script QA manuali obsoleti, Playwright/Requests non dichiarati e nessun riferimento nel repository |

- Non eliminati perché ancora supportati o da confermare con il proprietario: `app/services/paper_card_exceptions.py` (capacità operatore testata), `app/maintenance.py` e `app/workers/low_cards_alerts.py` (CLI documentate), coppia `app/scripts/migrate_assonam_shared_scope.py` + `app/services/shared_scope_migration.py` (migrazione una tantum testata) e `scripts/build_golden_age_wallet_assets.py` (generatore una tantum non richiamato).
- `QA_CHECKLIST.md` aggiornato rimuovendo il `py_compile` del router admin eliminato. `app/main.py` mantiene il commento aggiornato sul demo `/admin` e sull'unico ingresso MFA.

## Q03 · Dipendenze frontend

- Rimossi da `frontend/package.json` e rigenerato `frontend/package-lock.json` con npm: `@react-three/drei`, `@react-three/fiber`, `gsap`, `three`. Rimossa da `frontend/vite.config.ts` la regola manuale `vendor-gsap`; nessun chunk `vendor-gsap`/Three risultava o risulta nel manifest.
- Verificati sorgenti, test, script, configurazioni e import dinamici: nessun import applicativo dei quattro pacchetti; il falso positivo CSS `builder-workbench--three` non è la libreria `three`. Lockfile v3 preservato, nessun aggiornamento generalizzato di versione.

| Metrica | Prima | Dopo | Variazione |
|---|---:|---:|---:|
| Dipendenze dirette frontend | 32 (19 + 13 dev) | 28 (15 + 13 dev) | −4 |
| Voci pacchetto nel lockfile | 676 | 610 | −66 |
| `node_modules` dopo `npm ci` pulito (byte) | 426.112.173 | 267.051.956 | −159.060.217 (−37,3%) |
| `npm ci` pulito a cache fredda | 11,78 s | 9,33 s | −2,45 s (−20,8%, stessa macchina; rete variabile) |
| Build produzione (`npm run build`) | 29,23 s (Vite 14,11 s) | 32,53 s (Vite 14,99 s) | +3,30 s (rumore locale; nessun miglioramento rivendicato) |
| `dist` totale | 13.045.810 byte | 13.038.991 byte | −6.819 byte |
| JS `dist/assets` | 6.745.663 byte / 133 file | 6.745.679 byte / 133 file | +16 byte (sostanzialmente invariato) |
| CSS `dist/assets` | 719.188 byte | 712.353 byte | −6.835 byte |
| Precache PWA | 15 voci, 864,20 KiB | 15 voci, 857,53 KiB | −6,67 KiB |

Il beneficio misurato è nel grafo dipendenze/installazione; il bundle JS non cambia perché i pacchetti non erano importati. Il tempo di build non è peggiorato in modo attribuibile alla modifica (Vite varia tra esecuzioni) e non viene presentato come miglioramento.

## Q05 · Utility temporali e warning

### Contratto esplicito

Creato `app/time_utils.py` con `utcnow_aware()`, `utcnow_naive()`, `as_naive_utc()`, `parse_iso_datetime_utc()` e `parse_timestamp_utc()`:

- Le colonne `DateTime` naive esistenti rappresentano **UTC**.
- ISO-8601 con `Z`/offset o `datetime` aware vengono convertiti in UTC e poi resi naive; il vecchio parser rimuoveva l'offset senza conversione.
- ISO-8601 senza offset e `datetime` naive vengono interpretati come UTC (convenzione legacy già usata da `utcnow`/`_as_naive_utc`); i dati naive già memorizzati restano compatibili.
- Timestamp numerici Unix sono secondi, oppure millisecondi se > 10.000.000.000; convertiti in UTC naive.
- Europe/Rome si applica solo ai confini di calendario/visualizzazione (esistente `as_rome_datetime`, scadenze annuali), non alla persistenza.

I parser duplicati `_parse_datetime`/`_parse_timestamp_value` di `whatsapp_evolution.py` e `_parse_datetime`/`_timestamp_to_datetime` di `whatsapp_sync.py` sono stati rimossi e sostituiti da alias importati da `app/time_utils.py`. `utcnow_naive()` sostituisce `datetime.utcnow()`/`utcfromtimestamp` nei moduli WhatsApp e `app/models.py` (115 riferimenti ORM/default), più chiamate runtime mirate in bootstrap, sicurezza, sessioni, rate limit, email template, filtri/attività/import soci, video affiliazione, `init_db.py`.

### Test e compatibilità

Nuovo `tests/test_whatsapp_time.py` (14 casi): Z/UTC, offset +02:00 e −05:00, naive, `datetime` aware/naive, valori invalidi, epoch secondi/ms/stringhe, ora legale primaverile (salto 02:00→03:00) e autunnale (due occorrenze distinte di 02:30 con offset +02:00/+01:00), cambio anno UTC/Roma (31/12 23:30 UTC → 01/01 00:30 Roma), scadenza annuale 2026 e deadline di retry outbound confrontata con offset diversi. I test esistenti WhatsApp/Green API/Phase 3 restano verdi.

Nessun filtro warning aggiunto. Warning complessivi suite backend: **32.683 → 11.420** (−21.263, −65,1%); gruppi warning: 659 → 627 righe `DeprecationWarning` (di cui 653 → 621 gruppi `datetime.utcnow()`), 5 `SAWarning`, 1 `PytestWarning`, 1 `StarletteDeprecationWarning`. Nel codice `app/` restano 247 riferimenti `datetime.utcnow` in 45 file (soprattutto `org_admin.py` 51, `super_admin.py` 24, `join.py` 14, `member.py` 11); i test ne contengono 479. Sono debito residuo dichiarato, non nascosto.

## Q07 · Build riproducibili, Docker e CI

- `Dockerfile.affiliation-video-worker`: copia `requirements.txt` e `requirements.lock`, installa con `pip install --no-cache-dir --require-hashes -r requirements.lock`, rimuove `pip install --upgrade pip` non riproducibile. La base `node:20-bookworm-slim` fornisce Python 3.11, coerente con il lock generato per 3.11.
- `Dockerfile`: la copia finale usa solo `app`, `alembic`, `alembic.ini`, `init_db.py` e `frontend/dist` dalla build frontend, evitando di trascinare sorgenti/docs/renderer nel runtime web.
- `Dockerfile.affiliation-video-worker`: copia runtime ristretta ad `app` e `video-renderer`, dopo `npm ci` del renderer.
- `docker/evolution-lite/Dockerfile`: `RUN npm ci --no-audit --no-fund` con commit upstream fisso `d6131d7` e lockfile v3; aggiunto `git` e rewrite di `ssh://git@github.com/` e `git@github.com:` verso HTTPS per la dipendenza Baileys pubblica. Patch `scripts/patch_evolution_lite.js` continua a essere applicata e controllata in fase di build.
- `.github/workflows/deploy-hetzner.yml`: filtri aggiornati e sanity check esteso a `scripts/patch_evolution_lite.js`; gate `test-frontend`, `test-backend`, `test-postgres` → `build-images` → `deploy` invariati.

| File modificato | Immagine/i da ricostruire |
|---|---|
| `Dockerfile`, `.dockerignore`, workflow, `requirements.txt/.lock`, `alembic.ini`, `init_db.py`, `alembic/**`, `app/**`, `frontend/**` | `app_runtime` |
| `Dockerfile.affiliation-video-worker`, `.dockerignore`, `docker-compose.yml`, `requirements.txt/.lock`, `app/**`, `video-renderer/**` | `video_worker` |
| `.dockerignore`, `docker/evolution-lite/**`, `docker-compose.evolution-lite.yml`, `scripts/patch_evolution_lite.js` | `evolution` |
| `docker-compose.yml`, `docker-compose.prod.yml`, `docker-compose.apple-wallet.yml` | `runtime_config` (nessuna immagine, attiva il rollout) |

Aggiunti test in `tests/test_deploy_workflow.py` per filtri, `npm ci` Evolution e `requirements.lock` del worker.

### Build e inventari

Build remote pulite su contesto caricato da 23.232.121 byte compressi (base image disponibili sull'host, cache di build rimossa dopo le prove):

| Immagine | Baseline produzione (byte/layer) | Nuova build pulita (byte/layer) | Tempo build remoto | Inventario dipendenze |
|---|---:|---:|---:|---|
| `app-runtime` | 134.515.086 / 9 | **122.055.211** / 11 | 196,08 s | `pip freeze`: 72/72 righe identiche alla produzione |
| `affiliation-video-worker` | 601.478.314 / 15 | **592.855.137** / 16 | 253,66 s | 69 pacchetti lock + tool base (71 righe freeze); prima 70 righe con versioni non fissate (es. `fastapi 0.139`→`0.165`) |
| `evolution-api-lite` | 184.744.148 / 16 | **184.763.765** / 16 | 227,77 s | 989 voci lock, 64 top-level, Node v20.20.2, dist presente, uguali a produzione |

- Smoke app runtime: container con SQLite temporaneo, `GET /health` **200** `{"status":"ok","db":true}` e `GET /version` **200**.
- Smoke video worker: render sintetico `--mode review --template personalized` riuscito con `status=done`, durata **12,054 s**, h264 + aac, file **2.570.538 byte**, `audioStrategy=local-cached`, `logoStrategy=static-fallback`; hash degli asset generati uguali ai canonici.
- Contesto Docker: stima raw dalle regole `.dockerignore` ~30,65 MB/957 file → ~30,72 MB/952 file; il contesto caricato è ~23,2 MB compresso. L'aumento di ~70 KB deriva dall'eccezione PNG per il logo canonico del renderer, compensata dalla rimozione di orfani e `.tmp`. Le immagini finali si riducono per la copia runtime ristretta.
- Artefatti remoti (immagini test, contesti e rete/container PostgreSQL effimeri) rimossi; build cache Docker rimossa al termine (disco server riportato al 70% di utilizzo, ~11 GB liberi). Nessun push, deploy o modifica a compose/secret/configurazione di produzione.

## Q08 · Asset e artefatti del renderer

- Eliminati i 7 file tracciati in `.tmp/hudtest_duration/` (1 byte ciascuno, non audio reali), i 4 font `assets/fonts/Inter-*.woff2` vuoti (0 byte, non nella posizione letta da Remotion), gli asset orfani `assets/UIBeep-Create_a_clean,_cine-Elevenlabs.mp3` e `assets/sfx/success.mp3` (nessun consumatore nei sorgenti/config/test), e `assets/logo-transparent.png` (duplicato non consumato).
- Sorgenti canoniche: `assets/audio/welcome_hud_audio.wav`, `assets/logo.png` (usato anche da `LogoReveal`), `assets/sfx/rise/rise.mp3`, `assets/sfx/impact/DSGNBoom-High-quality_FM_radi-Elevenlabs.mp3`, `assets/sfx/whoosh/logo_whoosh.mp3`, `assets/sfx/sparkle/sparkle.mp3`.
- `video-renderer/services/welcome-video/scripts/sync-assets.cjs` genera in modo idempotente le copie usate dai contratti pubblici/compatibilità: `public/welcome_hud_audio.wav`, `public/logo-transparent.png`, `rise1.mp3`, `impact ... (1).mp3`, `whoosh1.mp3`, `sparkle1.mp3`. I nomi duplicati restano nella scansione SFX, quindi la selezione deterministica per seed non cambia. `npm run preview` e `npm run build` eseguono prima `npm run sync-assets`; Docker esegue `npm run build` nel worker.
- Aggiornati `.gitignore` (ignora `.tmp`, `.cache`, `out`, `node_modules`, `dist` e le copie generate) e `.dockerignore` (esclude `node_modules`/`dist` del renderer e include l'eccezione per i PNG canonici `assets/**`). Le copie generate restano sul disco locale ma sono ignorate; le sei copie prima tracciate sono state rimosse dall'indice Git senza riscrivere la cronologia.
- Nuovo `tests/test_renderer_asset_sync.py` verifica la generazione e l'identità SHA-256 di tutte le copie. README renderer aggiornato a `npm ci` e alla sorgente canonica.
- Verifica container: il video sintetico ha prodotto un MP4 valido con logo statico e audio locale; hashes nella build: audio `b7817e...`, logo `2a001e...`, `rise`/`rise1` `5cd559...`.

## Metriche complessive prima/dopo

| Metrica | Prima | Dopo | Note |
|---|---:|---:|---|
| File di lavoro | 1.205 | 1.165 | −40 (45 file rimossi, 5 nuovi file sorgente/test/script) |
| File frontend TS/TSX | 354 | 345 | −9 produzione, test vecchio sostituito |
| File CSS frontend | 48 | 48 | invariati |
| File Python in `app/` | 194 | 192 | +`time_utils.py`, rimossi 3 file legacy |
| File Python totali backend | 524 | 512 | include test e script |
| File di test Python | 184 | 186 | +`test_whatsapp_time.py`, +`test_renderer_asset_sync.py` |
| File renderer | 76 | 57 | rimozione duplicati/orfani/.tmp, +script sync |
| Righe codice morto eliminate | — | **5.197** | 3.961 frontend + 1.236 backend, 24 file sorgente; più 18 righe test vecchio e 7 segnaposto `.tmp` |
| Dipendenze dirette frontend | 32 | 28 | −4 |
| Voci lockfile frontend | 676 | 610 | −66 |
| `node_modules` frontend pulito | 426.112.173 B | 267.051.956 B | −37,3% |
| `npm ci` frontend (cache fredda) | 11,78 s | 9,33 s | stessa macchina; rete variabile |
| Bundle frontend `dist` | 13.045.810 B | 13.038.991 B | JS invariato, CSS −6.835 B |
| Build frontend | 29,23 s | 32,53 s | rumore locale; nessun miglioramento dichiarato |
| Immagine app runtime | 134.515.086 B | 122.055.211 B | −9,3%; baseline produzione vs nuova build pulita |
| Immagine video worker | 601.478.314 B | 592.855.137 B | −1,4% |
| Immagine Evolution | 184.744.148 B | 184.763.765 B | +0,01% (lock invariato) |
| Contesto Docker stimato raw | ~30,65 MB / 957 file | ~30,72 MB / 952 file | +70 KB per eccezione PNG canonica; tar compresso caricato 23,27 MB |
| Warning suite backend (Python 3.12) | 32.683 | 11.420 | −65,1%; nessun filtro |
| Warning frontend | 102 Router + 43 act + 148 righe Warning | invariati | nessuna modifica ai test frontend oltre sostituzione preview |
| Test frontend | 730/107 | **731/107** | typecheck e build verdi |
| Test backend | 1.558 passati/16 saltati | **1.575 passati/16 saltati** | +17 nuovi casi; 0 falliti |
| PostgreSQL dedicato | 53/53 (Fase 3) | **53/53** (191,07 s) | container effimero, 0 skip |
| Linux-specifici | 4/4 (Fase 3) | **4/4** (4,64 s) | container effimero, 0 skip |

## File modificati e nuovi

- **Configurazione/Docker/CI**: `.dockerignore`, `.github/workflows/deploy-hetzner.yml`, `.gitignore`, `Dockerfile`, `Dockerfile.affiliation-video-worker`, `docker/evolution-lite/Dockerfile`.
- **Backend**: `app/main.py`, `app/models.py`, `app/time_utils.py` (nuovo), `app/bootstrap.py`, `app/security.py`, `init_db.py`, `app/services/whatsapp_evolution.py`, `app/services/whatsapp_provider.py`, `app/services/whatsapp_sync.py`, `app/services/affiliation_video.py`, `app/services/db_rate_limit.py`, `app/services/email_templates.py`, `app/services/member_activity.py`, `app/services/member_filters.py`, `app/services/member_imports.py`, `app/services/member_sessions.py`, `app/services/org_admin_sessions.py`, `app/services/privacy_notice.py`, `app/services/super_admin_auth.py`; restano le modifiche Phase 3 in `app/routes/org_admin.py`, `app/routes/membership_payments.py`, `app/services/member_accounting.py`, `app/services/member_exports.py`, `app/services/member_search.py`, `app/workers/email_sender.py`.
- **Frontend**: `frontend/package.json`, `frontend/package-lock.json`, `frontend/vite.config.ts`, `frontend/src/pages/org-admin/components/communications/MessagesComposerHub.tsx` (export testabile di `PreviewFrame`), `frontend/src/pages/org-admin/components/communications/MessagesComposerHub.preview.test.tsx` (nuovo); restano le modifiche Phase 3 in `frontend/src/lib/api.ts` e `CommunicationsOverview.tsx`.
- **Renderer**: `video-renderer/services/welcome-video/package.json`, `README.md`, `scripts/sync-assets.cjs` (nuovo); rimozioni e copie generate descritte in Q08.
- **Test**: `tests/test_whatsapp_time.py`, `tests/test_renderer_asset_sync.py`, `tests/test_deploy_workflow.py` esteso; restano i test Phase 3.
- **Documentazione**: `AGENTS.md`, `OPTIMIZATION_PROGRESS.md`, `PHASE_4_REPORT.md` (nuovo), `tasks/todo.md`, `QA_CHECKLIST.md`.
- Eliminazioni: 9 moduli frontend + 1 test, 15 file Python backend/script, 7 `.tmp`, 4 font vuoti, 2 asset orfani, 1 logo duplicato e 6 copie derivate rimosse dal tracking (rigenerate dalla build).

## Verifiche finali

- Frontend: `npm run typecheck` superato; `npm run test:run -- --maxWorkers=4 --reporter=dot` → **731 passati in 107 file**; `npm run build` superato (unico avviso chunk `GrapesEmailBuilder` 3,6 MB, preesistente).
- Backend: `.venv/Scripts/python.exe -m pytest -q -rs` → **1.575 passati, 16 saltati, 0 falliti** in 229,94 s; `compileall -q app init_db.py scripts` superato.
- PostgreSQL: **53 passati, 0 saltati, 0 falliti** in 191,07 s su PostgreSQL 16 effimero con codice corrente e `--noconftest`; 4 test Linux-specifici **4 passati** in 4,64 s su container effimero; environment rimossi.
- Test mirati aggiuntivi: `test_whatsapp_time.py` (14), `test_renderer_asset_sync.py` (1), `test_deploy_workflow.py` (3 totali, 2 nuovi), `test_phase3_*` (11) e suite WhatsApp/deploy/video/sicurezza verdi; `git diff --check` senza errori whitespace; scansione mirata dei file nuovi/modificati senza segreti o artefatti; nessun `git` history rewrite.
- Non eseguiti: push, deploy, pipeline GitHub Actions reale, build Docker su runner GitHub, configurazione server di produzione, migrazioni DB, Fase 5.

## Rischi residui e interventi rinviati

1. **Q05 warning residui**: restano 247 `datetime.utcnow` in `app/` (45 file, soprattutto router Org Admin/Super Admin/join/member/public) e 479 nei test; la conversione richiede revisione per dominio (soprattutto `.year`/confini calendario Roma) e non è stata fatta meccanicamente. I warning non sono nascosti con filtri.
2. **Q05 dati storici**: i dati naive già salvati sono interpretati come UTC come prima; eventuali timestamp con offset non UTC ricevuti dal vecchio parser e già persistiti senza conversione non sono stati migrati. I provider attualmente usano `Z`/epoch e i test coprono i nuovi offset; nessuna migrazione DDL o backfill.
3. **Q02 compatibilità**: `paper_card_exceptions.py`, `maintenance.py`, `low_cards_alerts.py`, la coppia shared-scope migration/service e `build_golden_age_wallet_assets.py` sono mantenuti per compatibilità/runbook; richiedono conferma proprietario prima di una futura rimozione.
4. **Q07**: `npm ci` Evolution dipende dal commit upstream fisso e dal rewrite HTTPS di Baileys; le build sono state verificate su Docker remoto con base image disponibili in cache, non ancora sul runner GitHub Actions. Il contesto Docker unico contiene ancora documenti/script non usati dalle singole immagini; una ulteriore riduzione richiederebbe contesti separati e test dedicati.
5. **Q08**: `FontLoader` continua a usare il fallback di sistema perché i font Inter tracciati erano vuoti e non è stato aggiunto un font nuovo (nessun cambio grafico); il renderer scarica Chrome Headless al primo render nel container (comportamento preesistente, non affrontato). Gli asset generati da `sync-assets.cjs` devono essere rigenerati dopo un clone pulito tramite `npm run build`/`preview` o Docker.
6. **Ambiente**: build Docker e smoke renderer sono stati eseguiti in container effimeri, non in produzione; le metriche di tempo dipendono da rete/host e non sono benchmark di produzione. Le immagini baseline di produzione avevano commit/contesto precedenti, quindi i confronti di dimensione descrivono l'esito misurato, non un risparmio garantito in ogni ambiente.

## Valutazione di preparazione delle Fasi 3 e 4 alla revisione pre-release

**PRONTE per la revisione pre-release indipendente; nessun blocco tecnico rilevato nel perimetro Fasi 3–4.** Le modifiche Phase 3 sono preservate integralmente e tutte le suite rilevanti sono verdi: frontend 731/107 con typecheck/build, backend 1575 passati/16 saltati, PostgreSQL 53/53, Linux 4/4, smoke Docker app/renderer e inventari dipendenze. Non ci sono nuove migrazioni, modifiche a API/payload incompatibili, design/framework o configurazione di produzione; i residui sono documentati e non impediscono la revisione.

Prima del rilascio resta necessario: revisione indipendente del diff combinato Fase 3+Fase 4 (in particolare contratto temporale UTC/Roma, filtri immagini e warning residui), esecuzione della pipeline GitHub reale dopo autorizzazione (i gate test-frontend/test-backend/test-postgres restano invariati), verifica build immagini sul runner CI, backup e procedura di rollback già previsti. Push, commit e deploy non sono stati eseguiti e richiedono autorizzazione separata.
