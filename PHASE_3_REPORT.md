# Ottimizzazione ASSO.N.A.M. · Fase 3 — scalabilità, backend e database

**15 dicembre 2026 · base distribuita `0db5718f5cf7f35d29088e08502ba0b66e232ef8` · nessun push/deploy eseguito**

La Fase 3 parte dalla release delle Fasi 1–2 distribuita in produzione. Le modifiche sono locali e reversibili: nessun design, framework, riscrittura generalizzata, migrazione DDL o Fase 4. D03–D07 sono completati e verificati; D08 contiene la diagnosi PostgreSQL su database isolato; D09 copre import mirati e streaming CSV, con XLSX in memoria dichiarato come limite; D10 è corretto e testato con provider simulato; D11 ottimizza il percorso immagini e rinvia i restanti percorsi sincroni dopo analisi; D12 introduce misure per fase senza cambiare l’ordine dei consumatori.

## Sintesi per rilievo

| Rilievo | Stato | Intervento principale | Evidenza chiave |
|---|---|---|---|
| D03 · Comunicazioni | **Completato** | Proiezione leggera, aggregazione SQL dei destinatari, paginazione opzionale; contenuti e destinatari restano nel dettaglio | 5.000 destinatari: 785,081 → 4,536 ms; picco 265,7 MB → 0,20 MB; stessi conteggi e byte di risposta |
| D04 · Incassi | **Completato** | Due mappe per pagina per allocazioni e pagamenti temporanei, con ricevute caricate in blocco | 25 righe: 59 → 7 SELECT; 5.000 acquisti: 17,594 → 8,983 ms; parità al centesimo su storni, annullamenti e pagamenti coperti |
| D05 · Soci | **Completato** | Aggregato documenti in una query con flag di precedenza e riepilogo omettibile | Fixture diretta: 7 → 6 SELECT (5 senza riepilogo); HTTP: 10 → 9 (7 senza riepilogo); stati documenti e totali invariati |
| D06 · Metriche | **Completato** | KPI soci in un’unica aggregazione condizionale; documento e stock restano aggregati separati | HTTP 10 → 5 SELECT; 5.000 soci: 107,448 → 8,978 ms; test PostgreSQL 50k soci: 151,19 ms sull’aggregato soci |
| D07 · Ricerca | **Completato** | Streaming dei suggerimenti con conteggio e raccolta dei soli ID della pagina; normalizzazione ricerca condivisa | 50k soci: memoria 2,53 MB → 0,52 MB; 3 SELECT invariati; ordine, totale e similarità preservati |
| D08 · PostgreSQL | **Diagnosi completata** | Catalogo indici, 9 indici migration-only ripristinati sul DB isolato, ANALYZE, EXPLAIN (ANALYZE, BUFFERS) su dati sintetici | 99 indici analizzati; 7 indici `ix_*_id` ridondanti rispetto alla PK; nessuna migrazione DDL aggiunta |
| D09 · Import/export | **Completato con limite XLSX** | Ricerca duplicati solo per valori del file a blocchi, flush unico del lotto, CSV in streaming con sessione dedicata; XLSX filtrato senza doppio conteggio | 5.000 righe: commit 10.000 SELECT teorici → 13; CSV 50k: primo byte 2,68 ms, picco ~3,84 MB |
| D10 · Connessioni provider | **Completato** | La sessione rilascia la connessione prima della verifica provider; lo stato viene ricaricato sotto lock | Test provider simulato 30 ms: 0 connessioni attive durante l’attesa; idempotenza e stato pagamento preservati |
| D11 · Operazioni sincrone | **Parziale** | Rimozione sfondo logo con maschera Pillow ed esecuzione in threadpool | 800×800: 139,33 → 21,25 ms (6,56×), pixel identici; restano ORM sincroni in route async e webhook Stripe, rinviati |
| D12 · Worker email | **Misure introdotte; separazione rinviata** | Ciclo condiviso tra `--once` e continuo, log durata per fase e test di ordine | Fase lenta simulata di 30 ms ritarda l’avvio della fase email; nessun cambio a retry/deduplicazione/claim |

## Metodo e riproducibilità

- **SQLite**: `scripts/bench_phase3.py` isola un database temporaneo con `init_db()`, usa dati sintetici per organizzazione, nuova sessione per misura, contatore SQLAlchemy `before_cursor_execute`, 1 riscaldamento e mediana di 3 misure, `tracemalloc` per il picco. I numeri includono l’autenticazione HTTP per D03/D05/D06; D04/D07 chiamano direttamente il servizio. I tempi SQLite non sono tempi PostgreSQL.
- **Import/export**: `scripts/bench_phase3_io.py` usa SQLite temporaneo, CSV sintetici e organizzazioni separate per ogni dimensione di export.
- **PostgreSQL**: `scripts/diagnose_phase3_postgres.py` rifiuta di partire se `APP_ENV` non è `test` o il database non è `assonam_phase3_test`/`stock_tests`. È stato eseguito su un container PostgreSQL 16 effimero sul server, con database sintetico e senza dati o modifiche di produzione. Lo schema è stato creato con `init_db()`; sono stati aggiunti i 9 indici presenti nelle migrazioni ma non nei metadati ORM, poi `ANALYZE` e piani `EXPLAIN (ANALYZE, BUFFERS)`.
- **Dati PostgreSQL**: 4 organizzazioni, 55.000 soci (50.000 principali + 5.000 altre), 100.000 documenti, 50.000 prenotazioni, 20.000 eventi, 100 campagne, 50.000 destinatari, 3.000 acquisti temporanei, 3.000 pagamenti, 3.000 allocazioni e 3.001 ricevute.
- **Test**: suite locali complete, 53 test PostgreSQL dedicati su container effimero, 4 test Linux-specifici su container effimero, test mirati di regressione e di concorrenza, typecheck e build frontend.

## D03 · Comunicazioni

**Prima**: `/communications/campaigns` caricava tutte le campagne con `joinedload(recipients)`, includendo corpi e tutte le righe destinatario; `include_body=False` li ometteva solo dopo la query.

**Dopo**: la query di lista differisce i campi pesanti della campagna e del template, carica i metadati leggeri e aggrega i destinatari con `GROUP BY campaign_id, delivery_status`. Il serializzatore accetta conteggi già aggregati; il dettaglio e `/recipients` continuano a restituire contenuti e righe complete. Aggiunti `limit`/`offset` opzionali (default invariato); la panoramica frontend richiede `limit=3`. I conteggi includono stati sconosciuti nel totale, mantenendo la semantica precedente dei conteggi per stato.

| Destinatari | SELECT prima | Mediana prima | Picco prima | SELECT dopo | Mediana dopo | Picco dopo | Byte risposta |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 | 3 | 17,439 ms | 5,50 MB | 4 | 3,573 ms | 0,20 MB | 1.314 |
| 1.000 | 3 | 160,336 ms | 53,28 MB | 4 | 3,845 ms | 0,20 MB | 1.319 |
| 5.000 | 3 | 785,081 ms | 265,65 MB | 4 | 4,536 ms | 0,20 MB | 1.321 |

Test: `tests/test_phase3_optimizations.py::test_d03_campaign_list_projects_lightweight_rows_and_aggregates_recipients`; suite Comunicazioni esistente.

## D04 · Contabilità e incassi

**Prima**: `suggestions()` chiamava `_temporary_target` per ogni acquisto temporaneo della pagina, con due SELECT per riga e possibili letture lazy della ricevuta.

**Dopo**: le allocazioni (con ricevuta in `joinedload`) e i pagamenti dei soli acquisti della pagina sono caricati in due query e indicizzati per `(org_id, member_id, target_key)` e `(org_id, temporary_purchase_id)`. Il contesto annuale viene richiesto solo se la pagina contiene righe annuali. La formula di copertura, esclusione delle ricevute annullate, storni e pagamenti già coperti resta invariata.

| Acquisti temporanei | SELECT prima | Mediana prima | SELECT dopo | Mediana dopo |
|---:|---:|---:|---:|---:|
| 100 | 59 | 13,407 ms | 7 | 4,347 ms |
| 1.000 | 59 | 13,899 ms | 7 | 4,458 ms |
| 5.000 | 59 | 17,594 ms | 7 | 8,983 ms |

La fixture di regressione confronta i centesimi di quattro casi misti: nessun pagamento, allocazione con pagamento coperto, allocazione annullata con pagamento scoperto, allocazione stornata più attiva. Verifica query costante ≤10 e parità di `expected_cents`, `paid_cents` e `outstanding_cents`. Test: `test_d04_accounting_suggestions_batch_queries_and_preserve_cents` e suite `test_member_accounting.py` (130 test correlati verdi nella selezione).

## D05 · Soci

**Prima**: due query documenti (conteggio e tutti gli stati) e riepilogo globale sempre calcolato (7 SELECT nella fixture diretta dell’audit).

**Dopo**: una query aggregata per socio calcola conteggio, flag rigettato/in attesa/approvato e stato di assenza documenti, preservando la precedenza rigettato > in attesa/uploaded > approvato > in attesa legacy. `include_summary` è opzionale, default `True` per compatibilità; il client frontend lo omette quando non usa il riepilogo. Il riepilogo è ancora disponibile con totali e quote teoriche identici.

Fixture diretta: 6 SELECT con riepilogo, 5 senza; endpoint HTTP: 10 → 9 con riepilogo, 7 senza. Tempi SQLite HTTP (100/1.000/5.000 soci): prima 7,018/7,045/9,382 ms; dopo 6,850/7,822/11,390 ms (default), 5,561/5,973/8,099 ms senza riepilogo; il caso HTTP include l’autenticazione e il rumore è entro la variabilità della fixture. Test: `test_d05_member_list_single_document_aggregate_and_optional_summary`, più test esistenti su filtri, paginazione e riepilogo.

## D06 · Metriche

**Prima**: sei count separati sui soci, uno sui documenti e uno sui lotti (8 SELECT dirette, 10 con autenticazione HTTP).

**Dopo**: un’unica aggregazione condizionale calcola soci attivi, in attesa, in scadenza, da revisionare, con documenti in attesa e scaduti, con un left join su un sottoinsieme aggregato di `member_documents` per evitare subplan correlati; una query documenti e lo stock restano separati. Senza lotti: 3 SELECT dirette (5 HTTP); con lotti fino a 5 dirette. Correttezza verificata su stati, scadenze, documenti rigettati/in attesa e corrispondenza con i filtri.

| Soci | SELECT prima | Mediana prima | SELECT dopo | Mediana dopo |
|---:|---:|---:|---:|---:|
| 100 | 10 | 8,103 ms | 5 | 5,413 ms |
| 1.000 | 10 | 24,463 ms | 5 | 6,829 ms |
| 5.000 | 10 | 107,448 ms | 5 | 8,978 ms |

Test: `test_d06_metrics_kpi_counts_are_aggregated` e `test_performance_reads.py::test_member_metrics_count_expiring_members_across_all_pages`. La prima variante aggregata con `EXISTS` correlato è stata scartata dopo il piano PostgreSQL (1.300 ms su 50k soci); la versione finale con hash join misura 151 ms.

## D07 · Soci: ricerca e suggerimenti

**Prima**: `search_member_page()` materializzava l’intera lista degli ID simili con `list(_iter_similar_member_ids(...))` per contare il totale.

**Dopo**: lo stream viene consumato una sola volta, contando i candidati e trattenendo solo gli ID della finestra `offset/limit`; la ricerca normalizzata e i termini vengono calcolati una volta per flusso. Restano 3 SELECT (conteggio esatti, stream similar, caricamento pagina) e l’ordine esatto/simile, il totale e i filtri sono invariati. Il selettore massivo continua a usare l’iteratore in streaming.

| Soci | SELECT prima/dopo | Mediana prima | Mediana dopo | Picco prima | Picco dopo |
|---:|---:|---:|---:|---:|---:|
| 100 | 3 / 3 | 2,679 ms | 2,646 ms | 0,21 MB | 0,21 MB |
| 1.000 | 3 / 3 | 8,993 ms | 9,216 ms | 0,48 MB | 0,48 MB |
| 5.000 | 3 / 3 | 38,145 ms | 42,095 ms | 0,67 MB | 0,50 MB |
| 50.000 | 3 / 3 | 357,236 ms | 366,473 ms | 2,53 MB | 0,52 MB |

La CPU resta proporzionale ai candidati (la ricerca a similarità è intenzionalmente conservativa); il beneficio misurato è la memoria limitata. Test: `test_d07_search_page_streams_suggestions_without_materializing_all_ids`, con stream sintetico di 100.000 ID e picco inferiore a 2 MB, più `test_member_bulk.py` per selezione massiva ed export.

## D08 · PostgreSQL: indici e piani

Database isolato PostgreSQL 16, schema, indici migration-only e `ANALYZE` come descritto nel metodo. Sono stati letti i piani delle query reali generate dai servizi D03–D07.

- Catalogo: **99 indici** nelle tabelle analizzate. Sono emersi **7 indici `ix_*_id` ridondanti** rispetto alla chiave primaria (`members`, `member_documents`, `bookings`, `booking_events`, `email_campaigns`, `email_campaign_recipients`, `membership_payments`). Un ulteriore gruppo segnalato su `temporary_membership_purchases` è l’indice unico parziale `uq_temporary_purchase_open_member`, non equivalente all’indice semplice: non va rimosso automaticamente. Nessun indice è stato eliminato e nessuna migrazione è stata aggiunta in questa fase.
- Indici effettivamente usati nei piani: `ix_email_campaigns_created_at` e `ix_email_campaign_recipients_campaign_id` (D03), `ix_member_documents_member_status` (D05 aggregato documenti, 0,40 ms), `ix_membership_payments_socio_id`, `ix_accounting_allocations_member_id`, `ix_membership_payments_temporary_purchase_id`, `ix_members_id` e chiavi primarie (D04/D07 caricamento pagine).
- Costi dominanti rimasti: scansione sequenziale con ordinamento per la lista soci (47.464 righe dell’associazione, top-N sort: 173,66 ms; conteggio 51,90 ms) e per la ricerca `ILIKE`/similarità (D07: 284,43 ms per l’esattezza e 532,92 ms per i suggerimenti). In D04 le due query candidate costano 75,86 e 178,32 ms e mostrano scansione di `members` con ordinamento e un ciclo di 4.460 letture della tabella vuota `annual_membership_terms` (piano da tenere presente per un eventuale seguito). Gli altri passi D04 sono sotto 0,3 ms.
- D06 sul DB PostgreSQL (50.000 soci principali): aggregazione soci 151,19 ms (parallel seq scan + hash join), aggregazione documenti 173,63 ms, stock 0,05 ms. La prima variante con `EXISTS` correlato era 1.300 ms ed è stata sostituita prima di chiudere la fase.
- **Decisione indici**: non sono stati proposti nuovi indici in questa fase perché i percorsi di lookup e join sono coperti; gli eventuali candidati (indice composito per l’ordinamento dei soci e indice trigramma per `ILIKE`) richiedono una migrazione e una misurazione rappresentativa anche in scrittura, oltre a `pg_trgm`, e restano proposte da valutare fuori Fase 3. Nessun indice ridondante è stato rimosso senza una migrazione dedicata.

Script: `scripts/diagnose_phase3_postgres.py`; report macchina temporaneo locale `d08-report.json` (non tracciato).

## D09 · Import ed export

**Prima**: l’anteprima leggeva in memoria l’intera associazione per email e codici fiscali esistenti; la conferma eseguiva 2 SELECT per ogni riga valida; il CSV costruiva tutto in `StringIO` dopo `.all()`; l’XLSX filtrato eseguiva un `count()` extra.

**Dopo**:

- Anteprima: normalizzazione in un unico passaggio del reader CSV, senza lista `source_rows`; le query di esistenza usano solo i valori del file, in blocchi `IN` da 500 righe. Deduplica interna e precedenza `duplicate_file` / `duplicate_existing` sono preservate.
- Conferma: identificativi esistenti caricati in blocchi per i soli valori del lotto, controllo in memoria con aggiornamento degli insiemi (stessa semantica del flush per riga), inserimento dell’intero lotto valido in un solo `flush()`. Claim atomico, transazione unica, rollback e idempotenza invariati.
- CSV: generatore `iter_members_csv()` con sessione dedicata, `yield_per`, blocchi di circa 64 KB, BOM/separatore/intestazioni/ordine/date/formule neutralizzate invariati.
- XLSX: eliminato il doppio conteggio nel ramo filtrato; la generazione resta in memoria con `BytesIO` (limite residuo).

Misure SQLite (`scripts/bench_phase3_io.py`):

| Operazione | 100 | 1.000 | 5.000 | 50.000 |
|---|---:|---:|---:|---:|
| Anteprima SELECT | 3 | 4 | 12 | — |
| Anteprima ms | 24,11 | 94,92 | 592,13 | — |
| Commit SELECT | 4 | 5 | 13 | — |
| Commit ms | 28,54 | 159,18 | 1.034,48 | — |
| Limite SELECT vecchio commit (2N) | 200 | 2.000 | 10.000 | — |
| CSV primo byte ms | 2,39 | 2,70 | 2,94 | 2,68 |
| CSV blocchi | 2 | 3 | 8 | 68 |
| CSV byte totali | 8.267 | 83.967 | 423.967 | 4.338.967 |
| CSV picco memoria | 0,72 MB | 3,62 MB | 3,80 MB | 3,84 MB |

Test: `tests/test_phase3_import_export.py` (commit di 300 righe: 600 SELECT del caso precedente → ≤10, verifica anche precedenza duplicati; export 1.200 soci con primo chunk/header prima del caricamento righe), `test_member_csv_import.py`, `test_csv_formula_hardening.py`, `test_member_mobile_filters.py`. XLSX temporaneo/job con download autorizzato e scadenza resta un intervento rinviato per volumi molto grandi.

## D10 · Connessioni durante chiamate ai provider

Il webhook SumUp sincrono leggeva pagamento e organizzazione e chiamava `verify_sumup_checkout` prima del commit, mantenendo aperta la transazione e la connessione del pool per l’attesa del provider (timeout predefinito 20 s). La modifica espunge gli oggetti caricati, esegue `rollback()` prima della chiamata provider e lascia a `update_payment_state_from_sumup` la rilettura e i lock di dominio; lo stato aggiornato viene riletto per log e risposta. L’ordine provider → lock, l’idempotenza, la monotonia dello stato pagato e tutti i controlli del provider restano invariati.

Verifica: `tests/test_phase3_worker_concurrency.py::test_d10_sumup_webhook_releases_db_connection_before_provider_io` con provider finto che attende 30 ms e listener checkout/checkin del pool: **0 connessioni attive durante l’attesa**; una seconda chiamata dello stesso webhook resta idempotente. I 53 test PostgreSQL dedicati, inclusi i test di concorrenza su pagamenti e ultima tessera, sono verdi. Non sono stati modificati altri rami critici di pagamento né il dimensionamento del pool.

## D11 · Operazioni sincrone ed event loop

- `_remove_light_logo_background_from_disk` è passata dal ciclo Python per pixel a una maschera Pillow (`point` + `ImageChops.darker/subtract`) con risultato RGBA identico; la route async di upload card asset la esegue con `run_in_threadpool` dopo il salvataggio asincrono. Misura locale su immagine sintetica 800×800: **139,33 → 21,25 ms** (6,56×), pixel identici nei test sui valori limite 0/17/232/233/255.
- Restano sincroni: autenticazione/ORM/commit nelle route async di upload e `FOR UPDATE` nel webhook Stripe dell’affiliazione. Non sono stati spostati in un thread con sessione dedicata perché il percorso è critico e la parità transazionale/concorrenza richiede una prova dedicata; restano interventi rinviati.
- Test: `test_d11_card_logo_background_removal_matches_legacy_pixels` (confronto pixel con la versione precedente, inclusi i valori 232/233 e alpha 0/17) e `test_d11_card_asset_route_removes_background_in_worker_thread`, più `tests/test_upload_execution.py` esistente.

## D12 · Worker email e comunicazioni asincrone

- Estratto `run_email_worker_cycle(limit)` condiviso tra `--once` e ciclo continuo; ogni fase registra `email_worker_phase_timings` con durata in millisecondi. L’ordine attuale delle sei fasi è invariato, così come claim, deduplicazione, retry e scrub del payload.
- Test con fasi simulate: tutte le fasi vengono eseguite nell’ordine atteso, i tempi sono loggati e una fase lenta di 30 ms ritarda l’avvio della fase email. La misura conferma un possibile ritardo ma non misura il p95 reale di produzione; per questo non sono stati introdotti un consumatore dedicato o un budget di priorità senza dati produttivi.
- Test: `test_d12_worker_cycle_measures_phase_durations_and_keeps_order`, `test_email_worker_low_cards_isolation.py`.

## File modificati e nuovi

- Backend: `app/routes/org_admin.py`, `app/routes/membership_payments.py`, `app/services/member_accounting.py`, `app/services/member_exports.py`, `app/services/member_imports.py`, `app/services/member_search.py`, `app/workers/email_sender.py`.
- Frontend: `frontend/src/lib/api.ts`, `frontend/src/pages/org-admin/components/communications/CommunicationsOverview.tsx`.
- Test: `tests/test_phase3_optimizations.py`, `tests/test_phase3_import_export.py`, `tests/test_phase3_worker_concurrency.py`.
- Strumenti: `scripts/bench_phase3.py`, `scripts/bench_phase3_io.py`, `scripts/diagnose_phase3_postgres.py`.
- Documentazione: `PHASE_3_REPORT.md`, `OPTIMIZATION_PROGRESS.md`, `tasks/todo.md`.
- Nessuna modifica a migrazioni, modelli, schema, design o dipendenze; nessun `output/` o segreto toccato.

## Test eseguiti

- Frontend completo: **730 test passati in 107 file**; `npm run typecheck` e `npm run build` superati (avviso preesistente GrapesEmailBuilder 3,6 MB).
- Backend completo: **1558 passati, 16 saltati**. Include i nuovi test Phase 3 (5 D03–D07, 2 D09, 4 D10–D12) e le suite esistenti.
- PostgreSQL dedicato: **53 passati, 0 saltati, 0 falliti** su container PostgreSQL 16 effimero con codice corrente montato in sola lettura (185,05 s); una precedente esecuzione completa locale aveva mostrato un test di audit intermittente, poi passato al rerun e nella esecuzione completa finale.
- Linux-specifici già saltati su Windows: **4 passati** (OpenSSL Apple Wallet, symlink, worker supervisor) su container Linux effimero (5,15 s).
- Test mirati: `test_phase3_optimizations.py`, `test_phase3_import_export.py`, `test_phase3_worker_concurrency.py`, `test_member_accounting.py`, `test_member_bulk.py`, `test_performance_reads.py`, `test_member_csv_import.py`, `test_csv_formula_hardening.py`, `test_member_mobile_filters.py`, `test_org_admin_communications.py`, `test_member_accounts.py`, `test_member_account_consolidation.py`, `test_membership_payments_sumup.py`, `test_email_worker_low_cards_isolation.py`, fra i quali **130 test correlati** superati nella selezione D03–D07.
- `python -m compileall -q app init_db.py scripts` e `git diff --check`: superati.
- Non eseguiti: push/deploy, carico reale di produzione, misura provider reale o p95 produttivo, benchmark su hardware/staging di produzione, migrazioni su PostgreSQL di produzione.

## Rischi residui e interventi rinviati

1. **D08**: nessun nuovo indice o migrazione; restano da valutare con dati e workload rappresentativi un indice composito per l’ordinamento di `/members` e un indice trigramma per la ricerca testuale. Gli indici `ix_*_id` ridondanti richiedono una migrazione dedicata e non sono stati rimossi in questa fase.
2. **D09 XLSX**: il CSV è realmente in streaming; l’XLSX resta costruito in memoria e per volumi molto grandi è rinviata la generazione su file temporaneo/job con download autorizzato e scadenza.
3. **D10**: la riduzione del possesso della connessione è dimostrata con provider simulato e test SQLite/PostgreSQL; non è stata eseguita una prova di saturazione con provider reale né modificato il pool.
4. **D11**: restano sincroni ORM/commit in route async e il webhook Stripe con `FOR UPDATE`; la loro migrazione a thread/sessione dedicata richiede ulteriori test di concorrenza e sicurezza.
5. **D12**: il ciclo resta seriale; le misure mostrano il possibile ritardo di una fase lenta, ma la separazione di un consumatore prioritario è rinviata a metriche produttive reali.
6. **D07**: la CPU dei suggerimenti cresce con i candidati; la memoria è ora limitata alla pagina, ma la ricerca a sottostringa su nomi molto comuni può restare costosa senza un indice testuale dedicato.
7. **Ambiente**: le misure SQLite e PostgreSQL sono sintetiche e locali/effimere; non attestano il comportamento di produzione sotto traffico reale. Nessuna modifica o verifica di deployment è stata eseguita in questa fase.
