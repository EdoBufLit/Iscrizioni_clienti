# ASSO.N.A.M. · Release 3 · 19 dicembre 2026

**Piano approvato.** Il registro in fondo riporta l'esecuzione effettiva. Il push su Main attiva anche il deploy. Nessuna finestra di approvazione tra build e deploy è garantita.

## Stato e prove

Verifiche SSH in sola lettura dalle 03:23 alle 03:34 UTC. Produzione pulita su `7fdd7c4861c207118edd0f8dcacccab7f9449b9e`, Alembic `20261206_01_comm_drafts`. Main locale e remoto su `07e0ea983c8dcd4ca5ec42e617396fc1a2d56e5a`. La release è ancora nel worktree. Il [workflow precedente](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/49787593743) ha superato test-frontend, test-backend, test-postgres, build-images e deploy. Nessuna esecuzione CI del candidato.

| Fase | Riscontro | Limite |
|---|---|---|
| 1 | Navigazione, richieste tardive, KPI, agenda, conteggi e isolamento sale coperti dai test e dalle misure in OPTIMIZATION_PROGRESS | Misure browser storiche |
| 2 | Cache per identità e associazione, invalidazioni, deduplicazione, logout, caricamento differito e flussi ottimistici coperti | Nessuna nuova misura su rete mobile |
| 3 | Letture, stock, pagamenti, centesimi, concorrenza, idempotenza e import/export coperti | XLSX in memoria, ORM e Stripe sincroni in alcuni percorsi, worker seriale e indici rinviati |
| 4 | Build con lock, test di sicurezza, UTC, rimozioni documentate di codice inattivo e controlli di distribuzione | Restano prove Linux sulla build candidata |
| 5 | Composizione dei router, compatibilità degli import, contratti, ORM, workspace e assenza di cicli statici Python coperti | Rimangono moduli grandi, dipendenze dinamiche e integrazioni live fuori dalle prove |

Confronto diretto con il codice del commit in produzione in due processi isolati, stessa configurazione test e mount SPA. Identiche 471 registrazioni incluse 466 HTTP, con ordine, percorsi, metodi, nomi, endpoint e albero Depends con cache. Stessi 384 percorsi OpenAPI. Nove GET acquisiscono schemi espliciti di risposta, 26 nuovi schemi, nessuno precedente rimosso o cambiato. Gli operationId di tre route multimetodo variano tra processi (artwork annuale, Wallet, fallback API). Le dieci sequenze dei router e i contratti TypeScript hanno test dedicati. Identici 86 mapping per colonne, tipi, nullabilità, PK, default server, target FK e relazioni. Listener Wallet before_flush, revisioni, revoca e rollback coperti dai test. Nessuna perdita funzionale osservata nel perimetro verificato. L'equivalenza completa dei flussi live resta da provare.

La prima validazione completa è passata con 1.593 test Python, 53 PostgreSQL e 749 frontend. La correzione della migrazione durante quella verifica ha richiesto una nuova esecuzione sul codice finale. Su Windows con OpenSSL di Git nel PATH, `.venv\Scripts\python.exe scripts/test_env.py validate` ha concluso con exit code 0, senza interruzioni.

| Controllo finale | Esito |
|---|---|
| compileall, typecheck e build Vite/PWA | Superati, 15 voci precache. GrapesEmailBuilder circa 3,6 MB minificato |
| Backend | 1.596 superati, 14 saltati. Dodici richiedono PostgreSQL, due restano per Linux (symlink e supervisore Uvicorn). Entrambe le prove OpenSSL superate |
| PostgreSQL | 55 superati, zero skip o errori nel JUnit |
| Frontend | 749 superati in 113 file |
| Warning | Backend 18 fra reflection SQLite di indici espressione, operationId duplicati e TestClient. PostgreSQL un TestClient. Frontend con avvisi React Router, act, input controllato e dimensioni bundle |

Le cinque sezioni Bash sono state verificate con bash -n, senza eseguirne le operazioni live. Nessun test contro provider reali, nessuna transazione reale o comunicazione di prova.

## Migrazioni e compatibilità

- Dieci revisioni storiche modificate, tra cui backfill anno con EXTRACT o strftime, booleani portabili per soci e lotti, timestamp UTC e introspezione SQLite degli indici. Le revisioni già applicate non vengono rieseguite.
- Blocco riprodotto e corretto nella sola nuova revisione `20261207_01_manual_bool`. DROP DEFAULT produceva NULL con la colonna nullable di produzione, violava l'inserimento implicito su installazioni NOT NULL e falliva su SQLite. Ora ripara solo un default assente su PostgreSQL, conserva false e non modifica SQLite. Il downgrade mantiene il default compatibile. Tre regressioni prima rosse e poi verdi. Nessuna nuova revisione aggiunta durante questa verifica.
- PostgreSQL 16.2 temporaneo su 127.0.0.1:55439/stock_tests, binari del test_env persistente. Database vuoto, 123 upgrade Alembic reali, nessuno stamp o create_all, 87 tabelle inclusa alembic_version, default false. Downgrade di un passo riuscito. L'ambiente persistente su 55432 era già a head e da solo non prova questa migrazione.
- Seconda prova da 122 revisioni fino alla versione live, due organizzazioni e 9.317 soci sintetici, flag nullable e 40 timestamp adattati allo schema live. Dump custom, pg_restore con arresto su errore in DB vuoto, upgrade, downgrade e nuovo upgrade. Identici conteggio e impronta delle righe, PK e FK invariati, inserimento implicito false, lettura ORM UTC al cambio ora e conteggio per organizzazione corretti. Anche la prova sui due cambi d'ora ha conservato i dati. Cluster usa e getta rimossi. Nessun dato personale copiato.
- Confronto di soli metadati con PostgreSQL 16.12 live, Etc/UTC. Uguali 1.171 nomi colonna su 86 tabelle applicative. Differenze preesistenti rispetto a una nuova installazione in 157 tipi (64 text, 48 bigint, 40 timestamptz, tre enum rappresentati da text, due jsonb), 30 nullabilità e 22 differenze di presenza o valore booleano del default dopo la correzione. Il flag live è nullable, default false, zero NULL. Sessioni admin con scadenze naive UTC, token storici con timezone e confronti SQL. Nessuna conversione massiva prevista.
- Tutte le 175 FK e i 525 indici live risultano validi. Mancano due FK verso admin_users su members.decision_by_admin_id e organizations.created_by_admin_id rispetto a un'installazione nuova. Esiste in più la FK operation_logs.actor_member_id verso members. Zero riferimenti orfani nei due campi e in members.org_id. Non correggere lo schema storico durante questo rilascio. Verificare anche sul ripristino reale prima del push.

## Disco e servizi prima del rilascio

| Misura | Prima | Dopo pulizia | Dopo deploy |
|---|---:|---:|---:|
| Root ext4, 39.973.924.864 byte | 59%, 15.850.061.824 disponibili | 59%, 16.002.322.432 disponibili | in attesa |
| Inode | 369.995 / 2.427.136, 16% | 369.970, 16% | in attesa |
| Eliminazioni e recupero attribuibile | nessuna, 0 byte | solo APT, 152.260.608 byte | in attesa |

Il 77% era una misura storica. Nessun recupero precedente è attribuito a questo intervento. Ultima lettura 15.850.283.008 byte liberi. EFI 1%. /var 10.388 MiB, /opt 9.314 MiB, /usr 1.502 MiB. Le misure annidate non si sommano.

| Categoria | Evidenza | Decisione e recupero |
|---|---|---|
| Cache pacchetti | /var/cache/apt 146 MiB di cui archivi 32 MiB, indici /var/lib/apt/lists 206 MiB | Sicura solo dopo approvazione, facoltativa. Circa 32 MiB di archivi, al massimo 146 MiB incluse cache binarie. Conservare indici |
| Docker | /var/lib/docker 5.111 MiB, containerd 4.300 MiB. Quattro immagini attive 4,457 GB, dieci container attivi, 37,33 MB scrivibili, zero fermi, zero build cache riportata | 0. Tutte le immagini servono, anche se Docker indica 100% reclaimable. Nessun prune |
| Volumi | 16, di cui app_pgdata e app_evolution_instances montati. Gli altri 14 hanno PG_VERSION, 4,439 GB totali senza link | Protetti integralmente. Nessuna rimozione neppure dopo approvazione del piano |
| Dati e release | App 4.420 MiB di cui uploads 4.232 MiB, 2.203 file, massimo 9.833.168 byte, video 5 MiB, Git 151 MiB. Nessuna vecchia release autonoma, deploy-backups 7 MiB, staging vuoto, /tmp e /var/tmp circa 1 MiB ciascuno | 0. Conservare documenti, video, credenziali, Git e archivi. Nessun file temporaneo abbandonato verificato |
| PostgreSQL | assonam 483 MB, evolution 49 MB, WAL attivo 80 MiB stabile, max_wal_size 1 GiB, zero slot, archive_mode off. File dati massimo 295 MB. Email outbox 307 MB, eventi WhatsApp 96 MB. Log stderr Docker 37 MB | 0. Nessuna manutenzione distruttiva. Monitorare WAL e crescita. PITR non dimostrato |
| Backup | /opt/assonam/backups 3.233 MiB (18 dump, quattro liste, due checksum, uno SQLite). /opt/backups/postgres 1.662 MiB, nove gzip e script. Directory root 0700, alcuni file 0644. Cron 03:15 CET, gzip con mtime +7. Ultimo 19/12 circa 194 MB | 0. Protetti. Nuovi file 0600. Proporre copia cifrata fuori host, test mensile e revisione separata della retention |
| Log | /var/log 576 MiB inclusi journal 197,3 MiB secondo journalctl, btmp.1 191 MiB, btmp 82 MiB, Nginx 4 MiB. Logrotate attivo. Docker json-file 109 MiB senza limiti, webhook 50 MB | 0 immediato. Conservare anche i log di sicurezza. Cambi separati proposti per Docker 10 MiB × 5 per servizio e journal 256 MiB / 14 giorni secondo policy |
| Redis e oggetti | Nessun container o servizio Redis/MinIO attivo, nessun RDB, AOF o .minio.sys nei percorsi esaminati. Configurazioni REDIS_URL, S3_BUCKET, MINIO_ENDPOINT assenti dal web | Nessun intervento. Servizi esterni e loro persistenza non certificati |

**Pulizia proposta** — nessuna necessaria. Se approvata la sola cache APT, eseguire da root senza package manager attivi, confrontando i byte prima e dopo. Nessun comando di cancellazione per volumi, immagini, log, backup o file applicativi.

```bash
df -B1 /; df -i /; du -sb /var/cache/apt; du -sb /var/cache/apt/archives
apt-get clean
df -B1 /; df -i /; du -sb /var/cache/apt; du -sb /var/cache/apt/archives
docker ps --format '{{.Names}} {{.Status}}'
curl -fsS https://assonam.it/health
```

Stima prudenziale in GB decimali per build su runner, pull e rollout sul server. Riservare 0,7 ai dump e configurazione, 4,5 all'archivio immagini, 5 a pull e unpack, 1,5 a WAL e temporanei, 3 di margine. Soglia proposta 14,7 GB liberi prima di iniziare, 9,5 GB dopo l'archiviazione e prima del push. Fermarsi se le misure effettive superano il budget. Il ripristino di prova usa RAM isolata, 12.394 MiB disponibili alla misura. Nessuna build sul server. Il 60–65% dopo il deploy non è garantito.

## Infrastruttura verificata

- Nginx -T valido. Porte 80 e 443, limite 12 MiB, /videos/ con alias dedicato e cache 1 h, / verso 127.0.0.1:8000. Nessun alias per /uploads/. L'app ammette solo file pubblici Wallet, comunicazioni e video affiliativi. Origine HTTPS con CSP, nosniff, DENY, Referrer-Policy e Permissions-Policy. HSTS non osservato nelle risposte campionate. Home no-cache, service worker must-revalidate, bundle con hash immutable per un anno.
- Smoke sulla **versione precedente**. Health 200 con status ok e db true, pagine pubbliche e manifest 200. Via CDN sette GET riservate 401 no-store. PNG Wallet pubblico 200 con nosniff e CORP cross-origin. Percorso upload fittizio 404, CDN max-age 14400 anche sull'errore. Nessun documento privato scaricato. Verificare su fixture controllata l'assenza di cache condivisa per i download autorizzati.
- Nove servizi Docker healthy senza restart e DB running senza healthcheck Docker, pg_isready positivo. Web, sei worker applicativi, video, Evolution e PostgreSQL. Nessun processo zombie all'osservazione. Cron e timer logrotate e certbot attivi. Snapshot di 24 ore con 42 webhook processed e 45 email sent, nessun invio avviato da questa verifica. Evolution root interno 200, 17 righe PreKeyError nelle 24 ore, zero nell'ultima ora. Il conteggio non prova la consegna di ogni messaggio. Nessun traceback o errore critico corrispondente al filtro sui restanti nove container. Controllare scostamenti rispetto a questa base.
- Config Compose reale valida con override Apple Wallet ed Evolution Lite e profili ops/video-worker, avvisi version obsoleta. Runtime production, .env e file Evolution 0600, secrets 0700. Chiavi richieste verificate per presenza, nessun valore riportato. Nessuna prova di validità globale dei segreti o dei provider. Build e configurazioni di produzione invariate rispetto a Main. Docker e WSL non disponibili localmente. Il runner deve costruire le immagini del candidato.
- .dockerignore esclude directory nascoste di root, ambiente di test, cache, segreti, log, dati locali e test Python. COPY selettivi, frontend finale da dist, app live priva di .test-env e .serena. Escludere .serena/ e gli artefatti dallo staging Git. Il Compose di test è uno strumento locale, non fa parte degli override di produzione.

## Sequenza autorizzabile

**Procedura di riferimento.** Procedere solo con approvazione esplicita, in finestra a traffico ridotto, lontano dai cron 03:15 e 03:30 locali. Per questa release il titolare ha autorizzato esplicitamente le prove autenticate in ambiente isolato con MFA e due organizzazioni sintetiche, accettando il rischio residuo e riservandosi la verifica funzionale live. Nessun account QA o credenziale reale da usare in produzione. Interrompere se la baseline cambia, il ripristino fallisce o manca il margine. Prima e dopo ogni fase registrare df, inode, head e salute.

### 1. Preparazione Git

Mantenere Main. Un commit atomico per runtime, frontend, revisioni e test associati, un secondo per strumenti e documentazione selezionata. Un solo push alla fine. Non includere impostazioni personali, modifiche alle istruzioni degli agenti o altri file estranei. Includere scripts/check_read_contracts.py con i test che lo importano. Controllare tutta la lista anche per i nuovi moduli. Il worktree iniziale aveva 203 file tracciati modificati e numerosi file nuovi. Il solo diff dei tracciati sottostima il perimetro. Rivedere anche cinque righe con spazi finali preesistenti nei nuovi org_admin_bookings.py e FormDesignTab.tsx prima di preparare l'indice.

```powershell
rtk git status -sb
rtk git ls-remote origin refs/heads/Main
rtk git add -- app alembic/versions frontend/src tests scripts/check_read_contracts.py
rtk git diff --cached --stat
rtk git diff --cached --check
# Solo dopo revisione dell'indice e risoluzione di eventuali segnalazioni
rtk git commit -m "Preserve application contracts across Phase 5 and fix PostgreSQL migration compatibility"
rtk git add -- .gitignore scripts/test_env.py scripts/audit_architecture_metrics.py scripts/bench_phase3.py scripts/bench_phase3_io.py scripts/diagnose_phase3_postgres.py docker-compose.test.yml FINAL_ARCHITECTURE_AUDIT.md OPTIMIZATION_PROGRESS.md RELEASE_3_READINESS.md PHASE_5_ARCHITECTURE_PLAN.md PHASE_5_PARTIAL_REPORT.md
rtk git diff --cached --stat
rtk git diff --cached --check
rtk git commit -m "Record Phase 5 validation, release controls and local QA tooling"
rtk git diff --stat origin/Main...HEAD
rtk git rev-parse HEAD
```

### 2. Pulizia approvata, backup e ripristino

Applicare solo l'opzione di pulizia approvata sopra. Sul server da root, Bash, niente tracing. Il cron esistente esegue un prune delle immagini inutilizzate più vecchie di 72 ore. Tag e digest da soli non proteggono il rollback. Conservare una copia indipendente delle tre immagini applicative, della configurazione e dei due database. Il volume Evolution e tutti i bind mount restano in sede. Questa procedura non costituisce un backup completo dei documenti o una copia fuori host.

```bash
set -euo pipefail
umask 077
cd /opt/assonam/app
old=7fdd7c4861c207118edd0f8dcacccab7f9449b9e
test "$(git rev-parse HEAD)" = "$old"
test -z "$(git status --porcelain)"
test "$(df -B1 --output=avail / | tail -1)" -ge 14700000000
B=/opt/assonam/backups/phase5-$(date -u +%Y%m%dT%H%M%SZ)
mkdir -m 700 "$B"
echo "$B"
test "$(docker exec app-db-1 psql -XAt -U assonam -d assonam -c 'select version_num from alembic_version')" = 20261206_01_comm_drafts
cp .env "$B/app.env"
cp secrets/evolution-api-lite.env "$B/evolution.env"
repo=ghcr.io/edobuflit/assonam
docker image save "$repo-app-runtime:$old" "$repo-affiliation-video-worker:$old" "$repo-evolution-api-lite:$old" | gzip -1 > "$B/rollback.tar.gz"
gzip -t "$B/rollback.tar.gz"
tar -tzf "$B/rollback.tar.gz" > "$B/image-contents.list"
grep -q 'manifest.json' "$B/image-contents.list"
for db in assonam evolution; do
  docker exec app-db-1 pg_dump -U assonam -d "$db" -Fc --lock-wait-timeout=5s > "$B/$db.dump"
  docker exec -i app-db-1 pg_restore -l < "$B/$db.dump" > "$B/$db.list"
done
(cd "$B" && sha256sum *.dump *.env rollback.tar.gz > SHA256SUMS && sha256sum -c SHA256SUMS)
df -B1 /; df -i /
test "$(df -B1 --output=avail / | tail -1)" -ge 9500000000
```

Ripristino esclusivamente nel container temporaneo, senza porte, rete esterna, credenziali reali o volume persistente. Verificare preventivamente RAM disponibile almeno 6 GiB. La chiusura del container elimina solo il relativo tmpfs. Non avviare app né worker contro la copia.

```bash
(
  set -euo pipefail
  test "$(awk '/MemAvailable/{print $2}' /proc/meminfo)" -ge 6291456
  qa=$(docker run -d --rm --network none --memory 4g \
    --tmpfs /var/lib/postgresql/data:rw,size=3g \
    -e POSTGRES_USER=assonam -e POSTGRES_DB=assonam -e POSTGRES_HOST_AUTH_METHOD=trust \
    postgres:16 -c listen_addresses='')
  trap 'docker stop "$qa" >/dev/null' EXIT
  for i in {1..60}; do
    if docker exec "$qa" sh -c 'test "$(cat /proc/1/comm)" = postgres && pg_isready -U assonam -d assonam' >/dev/null 2>&1; then break; fi
    sleep 1
  done
  docker exec "$qa" sh -c 'test "$(cat /proc/1/comm)" = postgres && pg_isready -U assonam -d assonam'
  docker exec "$qa" createdb -U assonam evolution
  for db in assonam evolution; do
    docker exec -i "$qa" pg_restore -U assonam -d "$db" --exit-on-error --no-owner --no-privileges < "$B/$db.dump"
    for host in app-db-1 "$qa"; do
      docker exec "$host" psql -XAt -v ON_ERROR_STOP=1 -U assonam -d "$db" -c "select count(*) from pg_tables where schemaname='public'"
    done
  done
  test "$(docker exec "$qa" psql -XAt -U assonam -d assonam -c 'select version_num from alembic_version')" = 20261206_01_comm_drafts
  for host in app-db-1 "$qa"; do
    docker exec -i "$host" psql -XAt -v ON_ERROR_STOP=1 -U assonam -d assonam <<'SQL'
SELECT (SELECT count(*) FROM organizations), (SELECT count(*) FROM members),
 (SELECT count(*) FROM members WHERE is_manual IS NULL),
 (SELECT count(*) FROM member_documents), (SELECT count(*) FROM bookings),
 (SELECT count(*) FROM forms), (SELECT count(*) FROM accounting_receipts),
 (SELECT count(*) FROM accounting_allocations);
SELECT count(*) FROM pg_constraint WHERE contype='f' AND NOT convalidated;
SELECT data_type,is_nullable,column_default FROM information_schema.columns
 WHERE table_schema='public' AND table_name='members' AND column_name='is_manual';
SQL
  done
)
```

Confrontare i risultati per entrambe le basi, 87 e 31 tabelle alla baseline, zero FK non validate, booleano false. Fermarsi per qualsiasi differenza non spiegata da scritture confermate successive allo snapshot. Registrare percorso e checksum senza pubblicare configurazioni. Il ripristino di emergenza richiede una nuova destinazione isolata, mantenimento di proprietari e permessi appropriati, riconciliazione delle scritture e autorizzazione separata al passaggio. Mai sovrascrivere il DB live con questi dump.

### 3. Push, migrazione e canary

Con tutti i controlli precedenti positivi e autorizzazione al rilascio, ricontrollare che origin/Main sia ancora 07e0ea9 e che il candidato contenga i due commit previsti. Un solo `rtk git push origin Main` dal repository locale. Nessun force push, nessun workflow manuale con MIGRATE=true. Quel flag importa SQLite e deve rimanere false. Richiedere i tre test verdi sullo SHA esatto e verificare nei log Linux symlink, OpenSSL e recupero supervisor. L'attuale pipeline impone zero skip a PostgreSQL, non a tutta la suite Python. Monitorare il run fin dall'avvio. Se una prova necessaria viene saltata, interrompere prima del deploy.

I filtri su app/** attivano runtime e video. Non è previsto il rebuild Evolution. GitHub Actions costruisce e pubblica su GHCR, poi trasferisce il bundle protetto e aggiorna il checkout al commit esatto. Il deploy remoto include reset e clean, quindi verificare lo stato pulito e i file ignorati prima del push. Nessuna modifica alle configurazioni di produzione proposta. Il servizio migrate usa la nuova immagine ed esegue **una sola volta** `alembic upgrade head` prima del web. Transizione attesa da 20261206_01_comm_drafts a 20261207_01_manual_bool, senza ALTER per il default false già presente. Niente stamp né init_db manuale.

Web a istanza singola ricreato prima dei sei worker, poi video. Stimare secondi o decine di secondi di indisponibilità e possibili 502 durante la ricreazione, con readiness web fino a 120 s. Possibile ritardo delle code. DB senza interruzione pianificata. Canary dello script con attese 60 + 120 s, verifica credenziali Evolution interna, disponibilità Apple Wallet, restart, /health e corrispondenza Alembic. Confermare anche manualmente digest app/video rispetto alla build. Non stampare .env, docker inspect integrale, log grezzi o credenziali.

```bash
cd /opt/assonam/app
dc=(docker compose -p app -f docker-compose.yml -f docker-compose.apple-wallet.yml -f docker-compose.evolution-lite.yml --profile ops --profile video-worker)
"${dc[@]}" config -q
git rev-parse HEAD
docker ps --format '{{.Names}} {{.Image}} {{.Status}}'
docker inspect -f '{{.Name}} {{.RestartCount}}' $(docker ps -q)
docker exec app-db-1 pg_isready -U assonam -d assonam
docker exec app-web-1 alembic current
docker exec app-web-1 alembic heads
curl -fsS https://assonam.it/health | python3 -c 'import json,sys; p=json.load(sys.stdin); assert p["status"]=="ok" and p["db"] is True'
for path in / /login /iscriviti /organizzazioni /demo /sw.js /manifest.webmanifest; do
  test "$(curl -sS --max-time 10 -o /dev/null -w '%{http_code}' "https://assonam.it$path")" = 200
done
for path in org-admin/auth/me org-admin/metrics org-admin/members org-admin/communications/campaigns org-admin/bookings/agenda/day org-admin/accounting/receipts super-admin/organizations; do
  curl -sS --max-time 10 -D - -o /dev/null "https://assonam.it/api/$path" | grep -Ei '^(HTTP|cache-control|cf-cache-status)'
done
curl -sS --max-time 10 -D - -o /dev/null https://assonam.it/uploads/release-check-missing.pdf | grep -Ei '^(HTTP|cache-control)'
for c in $(docker ps --filter label=com.docker.compose.project=app -q); do
  docker inspect -f '{{.Name}}' "$c"
  docker logs --since 15m "$c" 2>&1 | awk 'tolower($0) ~ /traceback|critical|fatal|deadlock|pool timeout|prekeyerror|error: / {n++} END{print n+0}'
done
df -B1 /; df -i /; docker system df
```

Verificare 401 no-store sulle sette API e 404 sul file inesistente. Ripetere confronto degli header all'origine con `curl --resolve assonam.it:443:127.0.0.1` dal server. Ricontrollare immagine Wallet pubblica e bundle hash. Con sessioni QA autorizzate verificare MFA e logout, elenco e dettaglio associazioni, profilo e filtri soci, somme e ricevute di riferimento, agenda e sale, catalogo e risposte form, download di un documento sintetico, rifiuto cross-tenant e scadenza sessioni. Nessun pagamento, messaggio, emissione, upload o mutazione di dati reali. Confermare che non ci siano effetti collaterali automatici prima di usare una fixture. Senza sessioni di prova registrare il limite, senza dichiarare verificati questi flussi.

Tenere sotto osservazione per almeno altri 15 minuti 5xx, restart, tempi pool e lock, arretrati, errori Wallet e WhatsApp, spazio e WAL. Fermare il rollout per health non valido oltre il timeout, head diverso, restart in canary, ripetuti 5xx nuovi, accesso illegittimo, discrepanza contabile o di stock, worker bloccati, errori critici o meno di 3 GB liberi. Su incidente di integrità isolare le scritture, conservare evidenze e non riaprire fino alla riconciliazione.

### 4. Rollback applicativo

Fermare prima il workflow se attivo, verificare che lo script remoto sia terminato e che il checkout sia pulito. Se non è cambiato nulla in produzione non intervenire. In caso di rollout parziale, usare il percorso B registrato e la stessa definizione dc del paragrafo precedente. Verificare che Compose e Dockerfile siano rimasti invariati. Effettuare il downgrade **con l'immagine candidata** solo se il DB è alla nuova revisione. Il vecchio controllo di startup richiede il vecchio head. Su revisione inattesa fermarsi, mai forzare la versione. Non toccare PostgreSQL o Evolution con down o prune.

```bash
set -euo pipefail
cd /opt/assonam/app
: "${B:?Impostare il percorso verificato del backup}"
old=7fdd7c4861c207118edd0f8dcacccab7f9449b9e
(cd "$B" && sha256sum -c SHA256SUMS)
test -z "$(git status --porcelain)"
test "${dc[0]}" = docker
git diff --exit-code "$old" HEAD -- docker-compose.yml docker-compose.apple-wallet.yml docker-compose.evolution-lite.yml
repo=ghcr.io/edobuflit/assonam
if ! docker image inspect "$repo-app-runtime:$old" "$repo-affiliation-video-worker:$old" "$repo-evolution-api-lite:$old" >/dev/null 2>&1; then
  # Se manca spazio per decomprimere, mantenere il servizio in sicurezza e aggiungere capacità.
  test "$(df -B1 --output=avail / | tail -1)" -ge 7500000000
  docker image load -i "$B/rollback.tar.gz"
fi
test "$(docker image inspect -f '{{.Id}}' "$repo-app-runtime:$old")" = sha256:4ddc24e5659d4e25d9ab9a871f051ab811b55fe05c5d2fecf19e68c5cad6f3b4
test "$(docker image inspect -f '{{.Id}}' "$repo-affiliation-video-worker:$old")" = sha256:90fe9b23df7851dcd47321fb16fd1e841c45f386e91a881b1b22607d6c6f74eb
test "$(docker image inspect -f '{{.Id}}' "$repo-evolution-api-lite:$old")" = sha256:c0c62faf1cdc0e87c34983653a1e39bc2eaa352e8aef3d422376600e96dae501
revision() { docker exec app-db-1 psql -XAt -U assonam -d assonam -c 'select version_num from alembic_version'; }
rev=$(revision)
case "$rev" in
  20261207_01_manual_bool|20261206_01_comm_drafts) ;;
  *) exit 1 ;;
esac
services=(web email-worker low-cards-worker file-deletion-worker whatsapp-webhook-worker membership-payments-worker google-wallet-sync-worker affiliation-video-worker)
"${dc[@]}" stop "${services[@]}"
if test "$rev" = 20261207_01_manual_bool; then
  "${dc[@]}" run -T --rm --no-deps migrate alembic downgrade 20261206_01_comm_drafts </dev/null
fi
test "$(revision)" = 20261206_01_comm_drafts
install -m 600 -o deploy -g deploy "$B/app.env" .env
install -m 600 -o deploy -g deploy "$B/evolution.env" secrets/evolution-api-lite.env
sudo -u deploy git switch --detach "$old"
"${dc[@]}" config -q
"${dc[@]}" up -d --no-deps --pull never --wait --wait-timeout 120 web
"${dc[@]}" up -d --no-deps --pull never "${services[@]:1}"
```

Verificare subito il canary precedente con SHA e revisione vecchi. Non fare push automatici di revert. Documentare il checkout temporaneo in detached HEAD e riallinearlo al prossimo deploy verificato. Il DB applicativo non viene sostituito, evitando di perdere operazioni intervenute nel frattempo.

## Registro di esecuzione

Avvio alle 03:41:07 UTC del 19 dicembre 2026. Approvati soltanto pulizia APT, backup, prova di ripristino, verifica della migrazione sulla copia e deploy ufficiale con monitoraggio. Nessuna modifica alle differenze storiche.

- Alle 03:41:48 UTC, prima e dopo apt-get clean, spazio disponibile 15.850.061.824 → 16.002.322.432 byte (59% in entrambi i casi), recuperati 152.260.608 byte. Inode 16%. Nessun volume, immagine, backup, log, documento o upload rimosso.
- Backup root-only in `/opt/assonam/backups/phase5-20261219T034156Z`. ASSO.N.A.M. 194.319.986 byte, Evolution 4.541.756 byte, configurazioni protette e archivio di rollback 891.941.565 byte. Verificati SHA256SUMS, gzip, manifest, tutti i 59 blob e tre ID immagine attivi. Disponibili 14.911.320.064 byte, 62% occupato.
- Ripristino effettivo in PostgreSQL 16 su tmpfs, rete esterna assente, accesso solo loopback nel namespace isolato per Alembic. 87 e 31 tabelle, zero FK non validate e zero indici invalidi. Corrispondenza con live per 73 organizzazioni, 9.317 soci, 2.108 documenti, 24 prenotazioni, 7 form, 107 ricevute e 106 allocazioni. Applicata alla copia la sola nuova revisione candidata con Alembic. Impronte di soci, allocazioni, ricevute e FK invariate. Default false e zero NULL. Alle 03:44:10 UTC la produzione era ancora alla revisione precedente. Ambiente temporaneo chiuso, tutti i 16 volumi presenti.

### Candidato e QA

- Commit applicativo `8099266` e commit strumenti e documentazione `1f337b06b487db9b501669157567a0eb8718d74d` distribuiti con un solo push iniziato alle 03:45:43 UTC su Main. Controllo dell'indice superato dopo normalizzazione dei soli spazi finali e righe vuote terminali. Esclusi file personali, istruzioni locali, cache e stato di sviluppo. Workflow e file Compose live invariati.
- [GitHub Actions 50439434844](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/50439434844). Frontend 749 test in 113 file, build e precache 15 voci. PostgreSQL 55 test, zero skip e zero fallimenti. Avvisi TestClient e deprecazione crypt in passlib.
- Eccezione autorizzata per gli smoke autenticati. Prova locale sul candidato con SQLite temporaneo e TestClient senza disattivare MFA o rate limit. Super Admin con TOTP, due associazioni sintetiche, due amministratori con verifica email da outbox isolata e TOTP, accesso soci con password, elenco e dettaglio, documenti sintetici, rifiuto tra tenant, agenda, form e risposte, ricevute idempotenti, logout e sessione scaduta. L'agenda ha rifiutato il modulo non abilitato con 403. Raggiunto 429 per richieste ravvicinate, rispettata la finestra di 60 secondi e prova completa superata. Nessun account o invio aggiunto in produzione. Resta a cura del titolare la prova funzionale autenticata live.
- Ubuntu sullo SHA candidato, job 155631880719, 1.598 superati, 12 salti legati al DB dedicato e 19 avvisi. Riscontro sul log pytest in modalità quiet con la raccolta dei 1.603 casi in ordine. Posizioni a base zero 107 e 108 per OpenSSL, 470 per symlink e 1.566 per recupero supervisor tutte superate. I cinque salti durante l'esecuzione occupano le posizioni 389–393 dei timeout PostgreSQL. Gli altri sette avvengono in raccolta.
- Tutti i cinque job verdi. Immagini GHCR verificate rispetto agli ID attivi. Runtime `sha256:aa660216eaba42e5808cd8f34abb51fce3d7d554f93ff758182389d238ab66be`, video `sha256:347b646690e68d5bd5d18c1cb04ddd65f5f29216eb1b198cb7a0ab483aa1ee52`. Evolution invariato a `c0c62faf1cdc`, PostgreSQL a `23af655ba1dd`.
- Upgrade ufficiale alle 03:55:41 UTC da `20261206_01_comm_drafts` a `20261207_01_manual_bool`, flag import SQLite false. Nessuno stamp, riallineamento o downgrade. Alembic current e heads concordi. Nessun NULL nel flag is_manual.
- Durante la ricreazione del web Nginx ha registrato quattro 502 su /health tra 03:55:49 e 03:55:57 UTC, ritorno 200 osservato entro le 03:56:01. Interruzione stimata di circa 10 secondi. Nessun altro percorso con 5xx nei log durante la sostituzione. Avvio dei due processi web completato. Video healthy alle 03:57:54. Canary finale superato alle 04:01:14 UTC, circa 15 min 31 s dall'inizio del push.
- Verificati via CDN home, iscrizione, login, demo, organizzazioni, versioni, health, manifest, service worker e contenuto precache. JS index-Cpk4Gwfh.js e CSS index-CYji1gIG.css corrispondono alla build e all'HTML del container. Nove endpoint riservati restituiscono 401 no-store, file inesistente 404, PNG Wallet 200 con nosniff. Verifiche dirette sull'origine coerenti. Una richiesta Python urllib alla home via CDN ha ricevuto 403. I controlli curl standard usati nella baseline e quelli all'origine hanno dato 200, senza modifiche alle protezioni. Verificare eventuali restrizioni per client automatizzati.
- Apple Wallet pronto al controllo interno, 575 job Google Wallet completed alla prima misura. Evolution invariato, root e verifica interna 200. Nessuna transazione reale o messaggio di prova. Restano i warning Compose version obsoleta, la necessità di retention dei log Docker, le differenze storiche di schema e l'assenza di verifica autenticata sul servizio live.
