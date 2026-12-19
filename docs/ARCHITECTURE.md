# Architettura ASSO.N.A.M.

## Integrazione di Modulistica V1–V4

FastAPI registra i router in `app/main.py` dopo i moduli Org Admin esistenti. La composizione e le riesportazioni della Fase 5 restano invariate. La SPA React carica le due pagine da `frontend/src/App.tsx`. I layout dei due ruoli gestiscono sidebar e navigazione mobile.

| Ambito | Ingresso | Compito |
| --- | --- | --- |
| Associazione | `/org-admin/modulistica` | Panoramica, modelli, generazione e archivio |
| Catalogo centrale | `/super-admin/modulistica` | Modelli globali e anteprima sintetica |
| Cataloghi HTTP | `app/routes/modulistica_catalog.py` | Router condiviso, dipendenza distinta per ruolo, preferiti solo Org Admin |
| Documenti HTTP | `app/routes/modulistica.py` | Ricerca soci e incassi, anteprima reale, job, bozze, archivio e download solo Org Admin |
| Dati | `app/models_modulistica.py` | Sei tabelle registrate da `app/models.py`, migrazione `20261219_02_modulistica` |
| Client | `frontend/src/lib/api/modulistica.ts` | Tipi e funzioni tramite `api.ts` e `apiFetch`. Risposte private, invalidazione limitata al prefisso del modulo |

### Servizi

I file seguenti sono in `app/services/modulistica/`.

- `scope.py` ricava il perimetro dalla sessione, controlla l’associazione attiva e invia gli eventi ad `app.audit`. `templates.py` applica il controllo della revisione corrente. In `catalog_v1.py` il catalogo iniziale serve sia Alembic sia i database nuovi creati con metadata. Le modifiche successive passano dal versionamento.
- `schemas.py` definisce il contratto Pydantic. `registry.py` contiene variabili, tipi, origini e colonne. `selection.py` filtra i soci in SQL. `variables.py` carica i dati per lotto e applica le regole di obbligatorietà. Le date di calendario usano Europe/Rome, le colonne temporali mantengono UTC.
- `render.py` compone PDF A4 con ReportLab. Accetta blocchi strutturati, testo e logo locale. `storage.py` risolve le chiavi private con il servizio di eliminazione esistente. `archive.py` collega versioni, documenti e soggetti, gestisce copie, bozze e outbox.
- `jobs.py` registra le richieste idempotenti. Il ciclo di vita FastAPI avvia un thread per processo fuori dai test. Un lock transazionale PostgreSQL limita il lavoro asincrono a un lotto per volta sul database. Il worker rilegge ruolo, associazione e soci. La richiesta singola è sincrona. Al riavvio i lotti ancora in coda o in corso riprendono dalle posizioni pendenti.

### Interfaccia e confini

`frontend/src/pages/modulistica/` contiene il contenitore e le viste `Catalog`, `Generate`, `People`, `Archive`, `Editor` e `Properties`. `shared.tsx` riusa skeleton, finestre modali e visualizzatore PDF. Editor e visualizzatore sono caricati su richiesta. La scheda socio apre `?tab=genera&member_id=…` oppure `?tab=archivio&member_id=…`. Gli upload e gli incassi restano nei domini originari. La generazione non registra nuovi pagamenti.

I PDF definitivi sono immutabili. Una copia usa la revisione corrente e rilegge le anagrafiche. Archiviare conserva il file e revoca l’eventuale pubblicazione. Il ripristino lascia il documento privato. Si possono eliminare i definitivi mai pubblicati dopo averli archiviati e aver confermato l’eliminazione. L’outbox elimina il file dopo il commit. Non esporre la directory degli upload tramite un server statico fuori dalla lista consentita in `app/public_uploads.py`. Nei backup includere database e upload coerenti.

## Release 4

Applicare con Alembic, in ordine, `20261219_03_document_delivery` e `20261219_04_help`. Entrambe le migrazioni preservano i dati esistenti. Per tornare allo schema precedente occorre un backup coerente di database e upload. I downgrade distruttivi sono disabilitati. Restano in uso il worker Modulistica, lo storage privato e le notifiche e code email esistenti.

### Deploy Hetzner

GitHub Actions misura i layer delle immagini pubblicate per Linux amd64. Prima del checkout, sotto il lock di deploy, la guardia somma solo quanto deve ancora essere scritto sul VPS. Include i dump dei due database, un archivio delle immagini distinte se manca (dimensione compressa più 5%), i blob mancanti e le nuove catene di layer estratti. Conta le scritture sui blocchi da 4 KiB e riserva per Alembic fino a una riscrittura del database applicativo e relativo WAL. Aggiunge 128 MiB per file temporanei e metadati e mantiene 3 GB liberi per il servizio. I dump e l’archivio restano su disco. Restic legge direttamente gli upload. Dopo il backup e durante il rollout si ricalcolano le sole fasi residue. Il monitor senza immagini candidate stima prudentemente la sostituzione delle immagini in uso.

Sul VPS il comando fisso `/usr/bin/python3 -I -B /usr/local/lib/assonam/release_guard.py` e la sua variante `--estimate` sono eseguibili da deploy tramite sudo. Codice e dipendenze sono di root e separati dal checkout. Il comando associa ID e tag dei servizi applicativi, verifica archivio, manifest e layer, crea lo snapshot Restic di release e rilegge da remoto archivio, digest e tag. Solo dopo la verifica registra atomicamente in `/run/assonam-rollback.json` gli ID, il digest, la data e i riferimenti al set locale e allo snapshot. Il deploy ricontrolla la corrispondenza con le immagini in uso. Un errore interrompe il rilascio. Nessuna cancellazione automatica degli archivi protetti.

### Ricevute e consegna

- In Incassi ogni abbinamento valido apre il modello globale di ricevuta. La prima revisione lo identifica anche dopo una modifica del nome. Anteprima e generazione verificano associazione, socio, abbinamento e versione dell’incasso. La cifra è quella attribuita al singolo socio. Il definitivo conserva `allocation_id` e l’eventuale annualità. I PDF antecedenti privi del riferimento certo restano nel fascicolo e in archivio, senza ricostruzioni per importo o data.
- `app/routes/document_publications.py` e `app/services/modulistica/publications.py` consentono la pubblicazione esplicita solo di un PDF individuale definitivo con un unico destinatario valido. Il socio usa `/dashboard/documenti`. Ogni richiesta a `/api/member/publications` verifica l’iscrizione della sessione e l’associazione attiva. Il download rilegge il PDF privato. I messaggi contengono un collegamento all’area autenticata.
- La pubblicazione registra documento, versione e impronta SHA-256. Apertura e download hanno orari separati. La conferma richiede una delle due azioni, verifica nuovamente l’impronta e registra identità e ora UTC lato server. Vale per quella pubblicazione e documenta soltanto la presa visione. Revoca e nuova pubblicazione preservano lo storico. Le copie già scaricate restano sul dispositivo.
- Per un lotto il server pagina i destinatari, verifica alla conferma l’impronta delle coppie documento e iscrizione e accoda solo i PDF mai pubblicati. Il worker ricontrolla permessi e destinatari per ciascun lotto. Gli esiti mostrano pubblicati, esclusi e conferme richieste e ricevute. Una pubblicazione revocata si riattiva solo con una nuova azione individuale.

### Prenotazioni e assistenza

- `POST /api/member/bookings/{booking_id}/cancel` verifica socio attivo, associazione, conferma e revisione. Sono disdicibili gli stati new, pending e confirmed prima dell’inizio calcolato come nei promemoria. Senza orario valido la funzione esistente usa le 09:00 locali. Senza data occorre contattare l’associazione. La transazione serializza le richieste con i promemoria, aggiorna lo stato e la disponibilità, registra l’evento, avvisa gli amministratori e disattiva i precedenti link di conferma e disdetta. Nessun rimborso automatico.
- `/org-admin/assistenza` offre ricerca e guide visibili per i moduli abilitati. `/super-admin/assistenza` gestisce categorie, ordine, testi, evidenza, anteprima e visibilità. `app/routes/help_center.py` ammette solo destinazioni interne predefinite. Il testo è reso senza HTML. Il caricamento iniziale da `app/services/help_seed_v1.py` aggiunge solo gli identificativi mancanti, con 50 contenuti in 13 categorie per un database nuovo.

### Verifica locale

Usare l’ambiente esistente dalla radice del progetto. Playwright e il Chromium corrispondente devono essere disponibili a Node, anche tramite `NODE_PATH`. Lo smoke usa la build locale, lo schema temporaneo su `stock_tests`, un server loopback sulla porta 18470 e dati sintetici. Rimuove schema e file temporanei alla fine. Le immagini restano in `test-results/modulistica/` fuori dal controllo versione.

```powershell
.\.venv\Scripts\python.exe scripts/test_env.py backend tests/test_modulistica.py tests/test_phase5_route_contract.py
.\.venv\Scripts\python.exe scripts/test_env.py postgres tests/test_modulistica_postgres.py
.\.venv\Scripts\python.exe scripts/test_env.py frontend src/pages/modulistica/Modulistica.test.tsx src/pages/org-admin/OrgAdminMemberDetail.test.tsx src/lib/api.facade.test.ts
.\.venv\Scripts\python.exe scripts/test_env.py validate
.\.venv\Scripts\python.exe scripts/modulistica_smoke.py
.\.venv\Scripts\python.exe scripts/test_env.py backend tests/test_document_delivery.py tests/test_member_cancellation.py tests/test_help_center.py tests/test_member_accounting.py tests/test_booking_action_token_atomic.py
.\.venv\Scripts\python.exe scripts/test_env.py frontend src/pages/dashboard/DashboardDocuments.test.tsx src/pages/org-admin/OrgAdminIncassi.test.tsx
.\.venv\Scripts\python.exe scripts/modulistica_smoke.py --release4
.\.venv\Scripts\python.exe scripts/modulistica_metrics.py
```

Lo smoke della Release 4 salva le schermate sintetiche in `test-results/release4/`. Il [rapporto di implementazione](../MODULISTICA_IMPLEMENTATION_REPORT.md) descrive la prima versione della Modulistica.
