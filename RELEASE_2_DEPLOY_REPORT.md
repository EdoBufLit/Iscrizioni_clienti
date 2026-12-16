# RELEASE 2 — Rapporto di rilascio delle Fasi 3 e 4

**16 dicembre 2026 · ASSO.N.A.M. · seconda release del programma di ottimizzazione**

---

## 1. Esito del rilascio

### **RILASCIO COMPLETATO CON SUCCESSO**

| Voce | Valore |
|---|---|
| **Commit distribuito** | `7fdd7c4861c207118edd0f8dcacccab7f9449b9e` — `Ship phase 3-4 backend scale and repository quality release` |
| **Commit precedente (rollback)** | `0db5718f5cf7f35d29088e08502ba0b66e232ef8` |
| **Pipeline GitHub Actions** | run [`49787593743`](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/49787593743) — `Deploy to Hetzner` |
| **Esito pipeline** | **success** |
| **Immagine app runtime** | `ghcr.io/edobuflit/assonam-app-runtime:7fdd7c4…`, digest `sha256:4ddc24e5659d4e25d9ab9a871f051ab811b55fe05c5d2fecf19e68c5cad6f3b4` |
| **BUILD_TIME** | `2026-12-16T11:48:11Z` |
| **Alembic** | `20261206_01_comm_drafts (head)` — invariato, nessuna migrazione applicata |
| **Giudizio pre-release** | **GO** (vedi `PRE_RELEASE_REVIEW_PHASE_3_4.md`) |

### Job della pipeline

| Job | Esito |
|---|---|
| `test-frontend` | **success** |
| `test-backend` | **success** |
| `test-postgres` | **success** |
| `build-images` | **success** |
| `deploy` | **success** |

I tre job di test hanno completato **prima** di `build-images`; `build-images` ha completato prima di `deploy`. Nessun gate aggirato, nessun force push.

---

## 2. Verifiche post-deploy

### 2.1 · Versione effettivamente distribuita

- `git rev-parse HEAD` in `/opt/assonam/app`: `7fdd7c4861c207118edd0f8dcacccab7f9449b9e`, branch `Main`, worktree pulito.
- `.env`: `GIT_SHA` e `APP_RUNTIME_IMAGE` allineati al commit; `AFFILIATION_VIDEO_WORKER_IMAGE` ed `EVOLUTION_API_IMAGE` aggiornati allo stesso SHA.
- Container web: `image_id=sha256:4ddc24e5659d4e25d9ab9a871f051ab811b55fe05c5d2fecf19e68c5cad6f3b4`, avviato `2026-12-16T11:48:59Z`, **0 restart**, `healthy`.
- Nota preesistente: `/version` restituisce `{"version":"1.0.0","git_sha":null,"build_time":null}`; l'identificazione dello SHA distribuito si basa su git di produzione, `.env`, tag e digest dell'immagine.

### 2.2 · Salute e connettività PostgreSQL

| Verifica | Esito |
|---|---|
| `/health` locale (container) | `200 {"status":"ok","db":true}` |
| `/health` pubblico HTTPS | `200 {"status":"ok","db":true}` |
| `/version` | `200` |
| `alembic current` | `20261206_01_comm_drafts (head)` |

### 2.3 · Stato dei container e riavvii

Tutti i **10 container healthy**, **0 restart** su tutti i servizi.

| Servizio | Immagine | Stato | Restart |
|---|---|---|---|
| `web` | `assonam-app-runtime:7fdd7c4…` | Up 9 min (healthy) | 0 |
| `email-worker` | `assonam-app-runtime:7fdd7c4…` | Up 8 min (healthy) | 0 |
| `low-cards-worker` | `assonam-app-runtime:7fdd7c4…` | Up 8 min (healthy) | 0 |
| `file-deletion-worker` | `assonam-app-runtime:7fdd7c4…` | Up 8 min (healthy) | 0 |
| `whatsapp-webhook-worker` | `assonam-app-runtime:7fdd7c4…` | Up 8 min (healthy) | 0 |
| `membership-payments-worker` | `assonam-app-runtime:7fdd7c4…` | Up 8 min (healthy) | 0 |
| `google-wallet-sync-worker` | `assonam-app-runtime:7fdd7c4…` | Up 8 min (healthy) | 0 |
| `affiliation-video-worker` | `assonam-affiliation-video-worker:7fdd7c4…` | Up 7 min (healthy) | 0 |
| `evolution-api` | `assonam-evolution-api-lite:7fdd7c4…` | Up 6 min (healthy) | 0 |
| `db` | `postgres:16` | Up 8 mesi | 0 |

Il worker video e Evolution sono stati **ricostruiti e ridistribuiti**, come previsto dal rischio R2/R3 della revisione pre-release. Nessun riavvio anomalo.

### 2.4 · Log applicativi

- Log del container `web` negli ultimi 30 minuti: **nessuna riga** corrispondente a `error`, `traceback`, `exception` o `critical`.
- Tutti gli 8 worker: **0 righe critiche** negli ultimi 30 minuti.

### 2.5 · Superficie pubblica e asset

| Percorso | Stato |
|---|---|
| `/` | 200 |
| `/iscriviti` | 200 |
| `/login` | 200 |
| `/demo` | 200 |
| `/organizzazioni` | 200 |
| `/assets/index-DPZ3OMXt.js` | 200 |
| `/assets/index-CYji1gIG.css` | 200 |
| `/sw.js` | 200 |
| `/manifest.webmanifest` | 200 |

L'hash dell'entry JS distribuito (`index-DPZ3OMXt.js`) **coincide con quello della build locale verificata**, a conferma che il bundle servito è quello costruito e revisionato.

### 2.6 · Protezione degli asset privati (S01)

- Direttive statiche Nginx su `/uploads/`: **0** (invariato rispetto alla verifica pre-deploy).
- Campione pubblico reale `/uploads/org/2/wallet/…png`: **HTTP 200**, `content-type: image/png`, `x-content-type-options: nosniff`, `cross-origin-resource-policy: cross-origin`, `cf-cache-status: MISS`.
- Upload inesistente: **404**.

Nessun file privato esposto, nessuna cache pubblica su contenuti riservati.

### 2.7 · Confine di autenticazione

| Endpoint | Stato |
|---|---|
| `GET /api/org-admin/auth/me` | 401 |
| `GET /api/org-admin/metrics` | 401 |
| `GET /api/org-admin/members` | 401 |
| `GET /api/org-admin/communications/campaigns` | 401 |
| `GET /api/org-admin/bookings/agenda/day` | 401 |
| `GET /api/org-admin/accounting/receipts` | 401 |
| `GET /api/super-admin/organizations` | 401 |
| `POST /api/super-admin/auth/login` | 422 (validazione, non 500) |

Il confine di autorizzazione è **attivo e invariato**: nessuna risorsa protetta è accessibile senza sessione.

### 2.8 · Evolution e sessione WhatsApp

- `GET http://evolution-api:8080/` dal container web: **200**.
- `POST /verify-creds` con la chiave configurata: **200**.
- Connessioni WhatsApp (sola lettura): istanza **9 `connected`**, nessun errore; istanza 10 `qr_required` (stato preesistente dal 19 maggio 2026).

**La sessione WhatsApp è sopravvissuta alla ridistribuzione del container Evolution**, come previsto: lo stato è persistito nel volume nominato `evolution_instances`.

### 2.9 · Worker

Tutti i worker dell'app runtime sono sullo stesso digest dell'immagine web e riportano 0 restart. Il worker video è healthy sulla nuova immagine. Non sono stati inviati job video reali durante la verifica: l'ultimo job in coda risale al 12 dicembre 2026 (`done`).

### 2.10 · Risorse

| Risorsa | Valore |
|---|---|
| Disco `/` | 77% utilizzato, **8,5 GB liberi** |
| Inode | 27% |
| Memoria | 13,2 GB disponibili su 15,6 GB |
| Immagini Docker | 17 totali, 11,36 GB, 3,83 GB recuperabili |
| Build cache | 0 B |

Il backup pre-rilascio è ancora presente: `/opt/assonam/backups/before-phase3-4-release-20261215T221417Z.dump` (186 MB).

---

## 3. Anomalie

**Nessuna anomalia bloccante rilevata.**

Osservazioni non bloccanti:

1. **Occupazione del disco in crescita**: 71% prima del backup, 74% dopo il backup, 77% dopo il deploy. La crescita è attribuibile alle nuove immagini (app runtime, worker video, Evolution) e al backup. Restano 8,5 GB liberi. Si raccomanda una pulizia periodica delle immagini obsolete (`docker image prune`) e dei backup storici in `/opt/assonam/backups` (9 dump per circa 1,6 GB).
2. **Volume Docker `evolution_instances` e immagini**: 16 volumi locali per 5,1 GB, di cui 4,4 GB recuperabili. Non modificato.
3. **`/version` continua a restituire `git_sha: null`**: comportamento preesistente, non introdotto da questa release.

---

## 4. Verifiche non eseguite

Per onestà e completezza, le seguenti verifiche **non sono state eseguite**:

| Verifica | Motivo | Impatto |
|---|---|---|
| **Login e logout autenticati per tutti i ruoli** | nessuna credenziale disponibile; eseguire login reali avrebbe richiesto account reali | Il confine di autenticazione è stato verificato (401 su tutte le risorse protette, 422 sulla validazione del login Super Admin). Il flusso autenticato completo non è stato esercitato |
| **Dashboard, Soci, Agenda, Comunicazioni, Contabilità come utente autenticato** | stessa ragione | Verificate solo la disponibilità delle pagine pubbliche e l'integrità del bundle distribuito |
| **Job video reale dopo il deploy** | non sono stati creati job per non alterare dati reali | Il worker video è healthy; la correzione del loop di rebuild è stata verificata con smoke sintetico in container e con test di regressione |
| **Aggiornamento PWA su client reale con service worker precedente** | richiede un browser con profilo persistito e una release precedente installata | Verificati `sw.js` e `manifest.webmanifest` (200) e l'hash del bundle distribuito |
| **Cache CDN reale oltre l'intestazione `cf-cache-status`** | nessun accesso alla configurazione Cloudflare | `cf-cache-status: MISS` sul campione pubblico; nessuna cache su contenuti privati |
| **4 test Linux-specifici** | non rieseguiti in questa revisione | Erano stati superati in container Linux nella release Fasi 1–2 |

---

## 5. Stato conclusivo della produzione

**Produzione stabile sulla seconda release.**

- SHA distribuito: `7fdd7c4861c207118edd0f8dcacccab7f9449b9e`
- Tutti i servizi healthy, nessun riavvio anomalo
- Nessuna migrazione applicata; schema invariato
- Nessun errore applicativo nei log
- Sessione WhatsApp preservata
- Protezione degli upload privati invariata
- Backup pre-rilascio disponibile e verificato in ripristino
- Immagini di rollback disponibili (13 tag `assonam-app-runtime`, inclusi `0db5718f` e `85cabf5`)

**Nessun rollback necessario.**

### Procedura di rollback (qualora emergessero regressioni)

```bash
git revert 7fdd7c4861c207118edd0f8dcacccab7f9449b9e
git push origin Main
```

Oppure, in emergenza sul server, ripristinare il digest precedente:

```text
PREVIOUS_IMAGE=ghcr.io/edobuflit/assonam-app-runtime:0db5718f5cf7f35d29088e08502ba0b66e232ef8
PREVIOUS_DIGEST=ghcr.io/edobuflit/assonam-app-runtime@sha256:afd7959ea2151d2f06e327ea8bb97051ef0b2e171e00eb6bc39702d09a01973e
```

Non ripristinare il database: la release non ha introdotto modifiche di schema né migrazioni, e un ripristino perderebbe le operazioni legittime effettuate dopo il deploy.

---

## 6. Raccomandazioni successive (non in perimetro)

1. **Pulizia delle risorse del server**: rimuovere le immagini Docker obsolete e valutare una politica di conservazione dei backup in `/opt/assonam/backups` (9 dump, ~1,6 GB, più il nuovo da 186 MB).
2. **Test intermittente**: `test_legacy_integration_context_is_resolved_without_changing_the_tenant_boundary` resta un difetto di isolamento del test in un'area non modificata. Il gate `test-backend` ha superato questa esecuzione; il difetto resta latente e può ripresentarsi.
3. **Verifica autenticata su staging**: eseguire uno smoke autenticato completo (tutti i ruoli, logout, revoca, cambio associazione) su un ambiente non di produzione.
4. **Fase 5**: non avviata, come da incarico.
