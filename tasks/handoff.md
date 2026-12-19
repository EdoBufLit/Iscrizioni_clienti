# Remediation Hetzner · 19 dicembre 2026

## Objective
Remediation Hetzner conclusa. Pronti a passare alla Modulistica.

## Completed work
Commit fe8b116 pubblicato su Main. GitHub Actions 50485114182 completata con successo. Canary positivo e head 20261219_01_member_status_text. Otto servizi applicativi con log 10m × 5. Evolution e DB invariati. Al termine 17.513.672.704 byte disponibili, sei volumi.
Restic v2 su Storage Box attivo, repository relativo restic. Snapshot history 176390a7 e release db4b7273. Verifica indipendente integrale e restore PG 16.12 riusciti. Rimossi solo i 22 archivi autorizzati, recuperati 4.161.740.800 byte. Rimossa la copia PC. Timer giornaliero attivo e vecchio cron sospeso. Retention locale tre giornalieri, esterna 14/8/12 solo daily. Protette le immagini precedenti e correnti. Attestazione root valida, 18,073 GB disponibili. Video worker healthy con log limitati.

## Modified files
Workflow, deploy, migrazione MemberStatus, benchmark, guardie, backup, monitor, override Compose, test, istruzioni e documenti accumulati. Vedi INFRASTRUCTURE_REMEDIATION_REPORT.md.

## Key decisions
Titolare ha interrotto le prove individuali storiche. Per la rimozione valgono SHA-256 dei 22 file e ripristino del set corrente. Conservare storia esterna, due set di rollback e copie di riconciliazione del 15. Non attivare log DB o Evolution in questa finestra. Nessun riallineamento globale.

## Remaining tasks
Nessun deploy residuo. Titolare da confermare per custodia offline della password Restic. Conservare i set protetti fino alla chiusura della finestra di rollback. Il primo giornaliero automatico è previsto il 20 dicembre alle 05:30 CET.

## Test results
482 pack e 2.321 file verificati. 87 e 31 tabelle, zero indici invalidi o vincoli non convalidati. Prove mirate di retention, configurazione e deploy superate. Nessun dato di produzione nel progetto.

## Blockers
Nessun blocco per la Modulistica. Consuntivo post-deploy solo locale in questo file e nel rapporto per evitare un ulteriore rollout.

# Modulistica V1–V4 · 19 dicembre 2026

## Objective
Implementare il ciclo di vita dei documenti amministrativi e associativi su Main.

## Completed work
Completati i quattro incrementi e il catalogo Super Admin. Verificati i 24 facsimili, le viste responsive e il recupero delle bozze massive. Report, screenshot sintetici e piano nella repository. Deploy autorizzato di 53cbfc2 su Main concluso alle 16:17 UTC. GitHub Actions 50506983057 riuscita al secondo tentativo.

## Modified files
Modelli, migrazione 20261219_02_modulistica, servizi e router Modulistica, configurazione e dipendenze, SPA e facciata API, scheda socio, test e workflow PostgreSQL, script smoke e metriche, AGENTS.md, docs/ARCHITECTURE.md, docs/modulistica e MODULISTICA_IMPLEMENTATION_{PLAN,REPORT}.md.

## Key decisions
Specifica a blocchi, ReportLab, pypdf per unioni limitate, storage privato e outbox esistente, coda PostgreSQL nel processo web. Nessun downgrade distruttivo. Conservare le modifiche locali Hetzner.

## Remaining tasks
Prima dell’utilizzo revisionare i facsimili secondo le esigenze dell’associazione. Per il prossimo rollout preparare l’archivio e l’attestazione della release 53cbfc2. Preservare il rollback fe8b116 e i set precedenti. Le modifiche locali successive al commit, inclusa la migrazione 20261219_03_document_delivery, non sono nel rilascio.

## Test results
1.629 backend superati, 19 salti e 18 avvisi. 59 PostgreSQL senza salti, 755 frontend, typecheck, build, Playwright su dieci risoluzioni e benchmark sintetico superati. Vedi MODULISTICA_IMPLEMENTATION_REPORT.md.

## Blockers
Primo tentativo fermato prima del checkout per attestazione non corrispondente alle immagini attive. Risolto con archivio rollback-fe8b116-20261219, verifica del guard e backup Restic release e2a158f4. Canary superato, salute HTTP 200, DB attivo, head 20261219_02_modulistica, sei tabelle e 24 modelli in tre categorie. Il commit è verificato tramite immagine e bundle pubblico, i campi git_sha e build_time di /api/version restano nulli.

# Release 4 · 19 dicembre 2026

## Objective
Integrare Incassi, Modulistica, area socio, disdette e assistenza su Main e pubblicare la Release 4 su Hetzner con protezione automatica del rollback.

## Completed work
Completate V1–V5 in locale. Ricevute per abbinamento con anteprima e recupero, consegna singola e massiva dei PDF, notifiche, presa visione ed esiti, disdetta autonoma e Centro assistenza modificabile dalla sede. Caricati 50 contenuti in 13 categorie, di cui 20 guide a passaggi numerati.

## Modified files
Migrazioni 20261219_03_document_delivery e 20261219_04_help, modelli e router FastAPI, servizi Modulistica, Incassi e prenotazioni, facciata API e viste dei tre ruoli, test e smoke Release 4, docs/ARCHITECTURE.md e tasks/handoff.md. Preservati il rapporto Hetzner e PRODUCT_DISCOVERY.md preesistenti.

## Key decisions
Collegamento contabile certo per i nuovi PDF. Nessuna attribuzione presunta per lo storico. Pubblicazione esplicita per iscrizione, senza copie. Revoca anche all’archiviazione, conservazione dei PDF con storico. Conferma separata per versione e pubblicazione. Disdetta prima dell’inizio con il calendario dei promemoria, senza rimborsi. Seed delle guide solo per ID mancanti.

Guardie di deploy aggiornate nel workflow, negli script di backup e monitoraggio e nei test. Installato il comando protetto release_guard.py. Soglie fisse sostituite dal calcolo delle scritture residue, con 3 GB di riserva. Acquisito e verificato l’archivio delle tre immagini distinte di 53cbfc2 (894.655.621 byte).

## Remaining tasks
Controllare l’esito del workflow Main, la ricevuta Restic, la revisione Alembic e il canary.

## Test results
52 casi backend mirati distinti superati, 4 PostgreSQL senza salti su stock_tests, 37 Vitest, typecheck e build riusciti. Alembic aggiornato da 20261219_02_modulistica a 20261219_04_help in locale. Playwright Chromium con SPA compilata e schema isolato ha verificato sei schermate su cinque dimensioni da 360 a 1440 px, con un solo PDF persistito. Schermate in test-results/release4. Avvisi su TestClient, React Router, Browserslist e dimensione del bundle GrapesEmailBuilder.

Guardie e workflow in locale, 87 superati e 2 riservati a Linux. Sul VPS, dopo l’archiviazione, stima prudenziale 8.618.229.372 byte su 13.109.010.432 disponibili prima della misura dei layer candidati.

## Blockers
Nessun blocco locale. Il deploy verifica automaticamente spazio residuo e recuperabilità della copia remota prima di modificare il checkout.
