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

I PDF definitivi sono immutabili. Una copia usa la revisione corrente e rilegge le anagrafiche. Archiviare conserva il file. Per eliminare un definitivo occorre prima archiviarlo e confermare l’eliminazione. L’outbox elimina il file dopo il commit. Non esporre la directory degli upload tramite un server statico fuori dalla lista consentita in `app/public_uploads.py`. Nei backup includere database e upload coerenti.

### Verifica locale

Usare l’ambiente esistente dalla radice del progetto. Playwright e il Chromium corrispondente devono essere disponibili a Node, anche tramite `NODE_PATH`. Lo smoke usa la build locale, lo schema temporaneo su `stock_tests`, un server loopback sulla porta 18470 e dati sintetici. Rimuove schema e file temporanei alla fine. Le immagini restano in `test-results/modulistica/` fuori dal controllo versione.

```powershell
.\.venv\Scripts\python.exe scripts/test_env.py backend tests/test_modulistica.py tests/test_phase5_route_contract.py
.\.venv\Scripts\python.exe scripts/test_env.py postgres tests/test_modulistica_postgres.py
.\.venv\Scripts\python.exe scripts/test_env.py frontend src/pages/modulistica/Modulistica.test.tsx src/pages/org-admin/OrgAdminMemberDetail.test.tsx src/lib/api.facade.test.ts
.\.venv\Scripts\python.exe scripts/test_env.py validate
.\.venv\Scripts\python.exe scripts/modulistica_smoke.py
.\.venv\Scripts\python.exe scripts/modulistica_metrics.py
```

I contratti, le metriche, le limitazioni e la procedura operativa sono nel [rapporto di implementazione](../MODULISTICA_IMPLEMENTATION_REPORT.md).
