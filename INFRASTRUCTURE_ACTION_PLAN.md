# ASSO.N.A.M. | Piano operativo dopo la Release 3

**Proposta del 19 dicembre 2026 · nessuna autorizzazione operativa implicita**
[Misure e inventari completi](INFRASTRUCTURE_AUDIT.md)

Le procedure seguenti sono proposte per sessioni successive. I blocchi operativi non sono stati eseguiti. Le letture diagnostiche equivalenti già effettuate sono descritte nell’audit. Comandi Bash Linux salvo indicazione. Sostituire variabili e percorsi solo dopo controllo. Niente tracing, segreti in riga di comando, log grezzi, pairing, invii, operazioni distruttive o manutenzioni automatiche.

## 1. Decisioni da autorizzare

| Ordine | Ambito proposto | Beneficio | Costo / rischio | Condizione di chiusura |
|---|---|---|---|---|
| P0.1 | Inventario delle copie fuori host, del terzo DB e della titolarità delle istanze | Molto alto | Basso / basso, sola lettura | Proprietario, dipendenze, copertura e RPO documentati |
| P0.2 | Campionamento aggregato per 14 giorni e controllo prima di ogni deploy | Alto | Basso / basso | Serie di byte, picchi, stato dei job e allarmi verificati |
| P0.3 | Test isolati PostgreSQL e WhatsApp con dati sintetici | Alto | Medio / basso | Scritture su schema vuoto e migrazione verificate, replay ed errori misurabili |
| P1.1 | Progettare backup cifrato di DB, file, configurazioni e rollback. Prova di recupero esterno | Molto alto | Medio / medio | Recupero da host indipendente con chiavi separate e tempi registrati |
| P1.2 | Protezione dei nuovi backup e rotazione log configurata in staging | Alto | Basso / medio | Nessuna perdita di copertura, test di ricreazione superato |
| P2 | Manutenzioni live separate per log, vincoli convalidati e versione WhatsApp | Variabile | Medio/alto | Via libera per ciascun rilascio, dopo prove, backup e finestra |
| P3 | Valutazione copie isolate dei volumi e retention locale | Fino a 4,44 GB sui volumi e 4,16 GB sui dump | Alto / alto | Identità dei dati e recuperabilità documentate per singolo oggetto, decisione distinta sullo smaltimento |

**Autorizzazione consigliata per la prossima sessione:** P0.1–P0.3 e progettazione P1.1–P1.2 in ambiente isolato. Se è disponibile una destinazione già approvata, chiedere esplicitamente autorizzazione al trasferimento cifrato e al restore protetto. Se manca, presentare preventivo senza acquisto. Cambio cron, scritture live, copia di volumi, upgrade, retention effettiva e rimozioni richiedono decisioni ulteriori.

## 2. Interventi immediati e a basso rischio

### 2.1 Misurare capacità e deploy

Una lettura al giorno alla stessa ora per 14 giorni, poi almeno 30 per calibrare la crescita. Durante il prossimo deploy già autorizzato altrove, campionare df ogni 30 secondi e usare docker system df solo ai confini delle fasi. Mai registrare ambiente, destinazioni dei webhook o contenuti.

```bash
date -u
df -B1 / /boot/efi
df -i /
docker system df
docker ps -a --format '{{.Names}} {{.Status}} {{.ID}}'
docker volume ls --format '{{.Name}} {{.Driver}}'
journalctl --disk-usage
du -sxB1 /var/lib/docker /var/lib/containerd /var/log /var/cache/apt \
  /opt/assonam/backups /opt/backups/postgres /opt/assonam/app/data
```

Allarme al 70%, revisione del carico all’80%, sospensione dei lavori non essenziali al 90%. Mantenere le soglie del runbook di Release 3, 14.700.000.000 byte prima di iniziare e 9.500.000.000 dopo aver salvato gli archivi, prima del push. Oggi il primo controllo fallirebbe per 2,253 GB. La simulazione di 6,42 GB di lavoro più 1,58 GB di margine si basa su un solo deploy e non giustifica di abbassare la soglia. Rispettare anche lo stop sotto 3 GB durante il rollout e i 7,5 GB previsti prima del rollback. Se l’occupazione prevista con il picco supera l’80%, concordare la finestra e ridurre la contemporaneità prima del via. Se i liberi sono sotto la soglia, fermarsi prima del pull. Misurare dopo dump, archivio immagini, pull, migrazione, canary e fine rollback. Eseguire il conteggio fisico una sola volta per albero. Evitare di sommare le quote logiche di Docker.

**Verifica e ritorno.** Raccogliere solo numeri fuori host. Confrontare con 12,447 GB liberi e 439.323 inode usati. Fermare il campionamento se provoca I/O o pressione. Nessun rollback di stato per le sole letture. Se la proiezione a 90 giorni scende sotto 14,7 GB dopo la retention, riesaminare capacità prima di introdurre PDF ad alto volume.

### 2.2 Stato dei DB, code ed errori

Sessioni psql senza file di avvio e con default read-only. Nessuna correzione automatica. Per consultare il terzo database limitarsi prima a proprietà e conteggi di catalogo con il responsabile. L’assenza di connessioni non ne dimostra la dismissione.

```bash
docker exec -i -e 'PGOPTIONS=-c default_transaction_read_only=on -c statement_timeout=12000 -c lock_timeout=1500' \
  app-db-1 psql -X -v ON_ERROR_STOP=1 -U assonam -d assonam <<'SQL'
BEGIN READ ONLY;
SELECT now(), version_num FROM alembic_version;
SELECT count(*), sum(pg_database_size(datname)) FROM pg_database
 WHERE NOT datistemplate AND datname NOT IN ('postgres','assonam','evolution');
SELECT wal_bytes, stats_reset, (SELECT sum(size) FROM pg_ls_waldir()) AS retained
 FROM pg_stat_wal;
SELECT relname, pg_total_relation_size(relid), pg_indexes_size(relid),
       n_live_tup, n_dead_tup, last_autovacuum, last_autoanalyze
 FROM pg_stat_user_tables ORDER BY 2 DESC LIMIT 15;
SELECT status, count(*), max(attempts), count(last_error)
 FROM email_outbox WHERE created_at > now() - interval '24 hours' GROUP BY 1;
SELECT date_trunc('hour', created_at), status, count(*),
       count(*) FILTER (WHERE event_name='connection.update') AS state_updates,
       count(*) FILTER (WHERE attempts>1) AS retried, count(last_error)
 FROM whatsapp_webhook_events WHERE created_at > now() - interval '24 hours'
 GROUP BY 1,2 ORDER BY 1;
SELECT direction,status,count(*),count(*) FILTER (WHERE send_attempts>1)
 FROM whatsapp_messages WHERE created_at > now() - interval '7 days' GROUP BY 1,2;
SELECT count(*) FROM (SELECT 1 FROM whatsapp_messages
 WHERE external_message_id IS NOT NULL GROUP BY connection_id,external_message_id
 HAVING count(*)>1) AS repeated;
ROLLBACK;
SQL
```

**WhatsApp.** Verificare chi deve usare le due istanze connecting e perché una non trova un nome applicativo corrispondente. Non intervenire su account, QR o sessioni. Verificare differenza fra errore di ricezione, evento proprio, duplicato e consegna, senza dedurre il recapito da processed. Tenere separati flusso affiliati e flusso Evolution.

```bash
docker inspect -f '{{.State.Status}} {{.State.Health.Status}} {{.RestartCount}} {{.Image}}' app-evolution-api-1
docker exec -i -e 'PGOPTIONS=-c default_transaction_read_only=on -c statement_timeout=10000' \
  app-db-1 psql -X -v ON_ERROR_STOP=1 -U assonam -d evolution <<'SQL'
SELECT i."connectionStatus", w.enabled, count(*)
 FROM "Instance" i LEFT JOIN "Webhook" w ON w."instanceId"=i.id GROUP BY 1,2;
SELECT count(*), count(creds) FROM "Session";
SELECT count(*), count(finished_at), count(rolled_back_at) FROM _prisma_migrations;
SQL
set -o pipefail
docker logs --timestamps --since 24h app-evolution-api-1 2>&1 |
  awk '/^[0-9][0-9][0-9][0-9]-/ {
    h=substr($1,1,13); n[h]++
    if (/PreKeyError/) p[h]++
    if (tolower($0) ~ /failed to decrypt/) d[h]++
    if (tolower($0) ~ /retry/) r[h]++
  } END {for(h in n) print h,n[h],p[h]+0,d[h]+0,r[h]+0}' | sort
```

Valori di allarme iniziali proposti, da tarare entro due settimane. Indagare ogni errore inbound senza riscontro, istanza attesa non open in due letture distanti 5 minuti, più di 100 connection.update/ora, code in ritardo oltre 15 minuti o crescita continua di failed. Verificare il calendario del traffico prima di interpretare il silenzio. Rilevare numero di ID distinti e intersezioni solo in memoria, senza salvare ID o pseudonimi. Controllare i codici HTTP aggregati dal proxy se il traffico lo attraversa, separando gli errori precedenti alla registrazione. Sospendere la raccolta se espone dati.

**Prova isolata.** Fixture sintetiche di webhook validi, duplicati, fuori ordine, timeout ed eventi non processabili. Provider simulato, rete esterna chiusa, nessuna sessione reale. Verificare unico effetto per dedupe_key, isolamento tenant, avanzamento monotono degli stati e ritentativi limitati. Un simulatore non convalida la decifratura su un dispositivo effettivo. Il progetto Lite è archiviato. Confrontare una versione mantenuta in laboratorio con patch locali, Node, Baileys, Prisma, schema, autenticazione, eventi, ID e persistenza. Nessun passaggio live finché non è dimostrata compatibilità o definito un percorso di migrazione con ripristino.

## 3. Interventi che richiedono backup preventivo

### 3.1 Chiudere il rischio di perdita dell’host

1. Confermare in console e con il titolare perimetro, regione, account indipendente, cifratura, scadenze, log dell’ultimo job e titolarità delle chiavi. Includere il database aggiuntivo solo dopo identificazione e autorizzazione. Definire RPO/RTO per servizio. Se RPO inferiore a 24 ore, valutare frequenza o PITR su destinazione separata e misurare il costo WAL.
2. Verificare l’ultimo set completo su host di recupero segregato. Includere dump app ed Evolution, ruoli e permessi necessari, configurazioni, secrets, file, eventuali montaggi e digest immagini. Tenere le chiavi di recupero fuori dall’host primario. Usare archivio cifrato con credenziale dedicata, privilegi minimi e protezione dalla cancellazione indipendente. Non inviare direttamente alcun file a una destinazione non approvata.
3. Produrre backup con umask 077, directory 0700, file 0600, scrittura parziale e pubblicazione atomica dopo verifica. Introdurre lock per job sovrapposti, allarme su mancato successo o anomalie di dimensione e checksum autenticati. Coprire entrambi i database. Coordinare dump e upload con snapshot coerente o finestra di scrittura controllata. Un singolo pg_dump non sincronizza più database e filesystem.
4. Prima di cambiare il job conservare configurazione attuale protetta, controllare esecuzione e restore del nuovo percorso in parallelo su destinazione separata. Il nuovo job non deve applicare scadenze alle vecchie copie. Solo dopo più successi e restore, programmare il passaggio. In caso di errore mantenere il job precedente, bloccare scadenze e conservare gli artefatti per diagnosi.

Esempio per **host di recupero già autorizzato**, con copia verificata a disposizione, tool PG16 e ambiente senza rete verso servizi o provider. Non usare il DB operativo per test. Nessun file sensibile deve finire in output.

```bash
set -euo pipefail
umask 077
: "${SET_VERIFICATO:?directory protetta richiesta}"
cd -- "$SET_VERIFICATO"
sha256sum --check --quiet SHA256SUMS
pg_restore --list assonam.dump >/dev/null
pg_restore --list evolution.dump >/dev/null
gzip -t -- "${ARCHIVIO_ROLLBACK:?archivio locale richiesto}"
```

Controllare preventivamente i nomi del manifest contro la directory approvata. Il catalogo leggibile non sostituisce un restore. Per i giornalieri SQL gzip, validare anche gzip -t e ripristinare con psql -X -v ON_ERROR_STOP=1 su DB isolato vuoto. Confrontare conteggi al timestamp di backup, schema, sequenze, vincoli, oggetti file e hash campionati. Misurare tempo di acquisizione, recupero e riapertura. Nessun worker o webhook attivo sul clone.

### 3.2 Fermare la creazione di volumi anonimi

Per i prossimi test, utilizzare esclusivamente un host di laboratorio senza dati di produzione o un runner dedicato. Il seguente esempio usa solo un cluster temporaneo vuoto con immagine PG16 già presente, nessuna porta, rete esterna assente e tmpfs sul percorso dichiarato. Verificare memoria libera di almeno 6 GiB e spazio tmpfs adeguato. Variabile immagine impostata con digest controllato. Identificativo ottenuto direttamente dal nuovo container. Arresto finale solo di quel container effimero, mai dell’istanza attiva.

```bash
set -euo pipefail
: "${PG16_LAB_DIGEST:?richiesta immagine verificata}"
before=$(docker volume ls -q | sort)
lab=$(docker run --pull=never --rm -d --network none --memory 4g \
  --label purpose=assonam-isolated-check \
  --tmpfs /var/lib/postgresql/data:rw,size=3g \
  -e POSTGRES_HOST_AUTH_METHOD=trust -e POSTGRES_DB=stock_tests "$PG16_LAB_DIGEST")
trap 'docker stop --time 60 "$lab" >/dev/null' EXIT
docker inspect -f '{{range .Mounts}}{{.Type}} {{.Destination}}{{println}}{{end}}' "$lab"
for n in {1..60}; do
  if docker exec "$lab" pg_isready -U postgres -d stock_tests >/dev/null; then break; fi
  sleep 1
done
docker exec "$lab" pg_isready -U postgres -d stock_tests
test "$before" = "$(docker volume ls -q | sort)"
# Inserire qui solo la prova sintetica autorizzata.
docker stop --time 60 "$lab" >/dev/null
trap - EXIT
test "$before" = "$(docker volume ls -q | sort)"
```

Se il mount non è tmpfs o l’inventario varia, arrestare la prova e segnalare l’ID generato. Nessuna pulizia generalizzata. Non impostare solo PGDATA su un’altra directory lasciando scoperto il VOLUME dell’immagine. Per test persistenti usare nome e progetto distinti con proprietario e scadenza. Aggiornare in futuro la procedura di test e restore, non il volume del servizio db.

### 3.3 Eventuali copie dei 14 originali

**Non autorizzate da questo piano.** Per ciascun ID chiedere esplicitamente origine, destinazione protetta, durata e autorizzazione a copia e analisi. Non spostare mai il mount originale. Prima rileggere ID completo, driver, percorso, assenza di riferimenti anche da container fermi e stato di utilizzo del filesystem. Se cambia qualsiasi riferimento, fermarsi.

- Prevedere almeno 0,87 GB per la copia base più grande, altrettanto per copia di lavoro, più WAL, temporanei ed eventuale export. Allocare **5 GB liberi per volta** su laboratorio esterno cifrato. Se si conservano tutte le basi e i cloni, minimo 8,88 GB solo per due serie, obiettivo almeno 15 GB con una sola prova alla volta. Se un restore produce più WAL o dump, ridimensionare prima. Non usare i 12,45 GB liberi della root per una doppia serie.
- Acquisizione fisica coerente da fonte esclusivamente in lettura, preservando UID, modi, link e file sparsi. Inventariare separatamente tablespace esterni e collegamenti. Verificare hash e completezza prima di aprire la copia. Una base immutabile e una copia di lavoro indipendente. In caso di postmaster.pid residuo, demandare la verifica al DBA sul clone di lavoro.
- Solo sulla copia di lavoro usare binari PG16 compatibili, prima pg_controldata, poi eventuale crash recovery senza rete, porte pubbliche, app o worker, verificando link e percorsi esterni. Mai avviare l’originale. Confrontare cataloghi, revisioni, contatori e impronte aggregate protette con i dump corrispondenti del 15, distinguendo dati di test e reali. Confrontare contenuti anche nei casi di dimensioni uguali.
- Conservare se esistono dati non altrimenti recuperabili, divergenze, obblighi, dubbi o copia non avviabile. Una prova fallita non dimostra inutilità. Solo dopo due riscontri indipendenti e conferma del proprietario, predisporre una lista nominativa per nuova decisione. Nessun comando di rimozione in questo piano.

## 4. Manutenzioni da programmare separatamente

### 4.1 Rotazione Docker e sicurezza dei backup

Partire in staging dai servizi applicativi più rumorosi. Per il file Compose proporre, all’interno di ciascun servizio interessato, la seguente configurazione.

```yaml
logging:
  driver: json-file
  options:
    max-size: "10m"
    max-file: "5"
```

Conservare evidenze necessarie prima della ricreazione. Verificare che cinque segmenti coprano il tempo di risposta agli incidenti anche ai picchi. Non modificare direttamente i file gestiti da Docker. Non riavviare il daemon per applicare globalmente la policy. I container esistenti richiedono ricreazione. Programmare web in finestra con possibile 502, poi worker per gruppi, Evolution e PostgreSQL solo in finestre dedicate con backup e dipendenze verificate. Per PG non interrompere transazioni o lavorazioni. Validare gli stessi override e profili in uso, senza stampare la configurazione risolta.

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml \
  -f docker-compose.apple-wallet.yml -f docker-compose.evolution-lite.yml \
  --profile ops --profile video-worker config --quiet
docker inspect -f '{{.Name}} {{.HostConfig.LogConfig.Type}} {{index .HostConfig.LogConfig.Config "max-size"}} {{index .HostConfig.LogConfig.Config "max-file"}}' \
  app-whatsapp-webhook-worker-1 app-web-1
```

**Verifica e rollback.** Testare la rotazione in staging con output sintetico. In produzione confrontare health, restart, età delle code, 5xx, accessi e volume dei log per almeno 15 minuti. Reintrodurre la versione Compose precedente con gli stessi digest se degradano. La ricreazione non restituisce lo storico perso. Per journal e log di sicurezza decidere separatamente dopo export e verifica di accesso. Per backup operare prima sui nuovi file, accertando che il restore funzioni con i permessi più restrittivi e che i lettori autorizzati conservino accesso. Non applicare modifiche ricorsive agli upload.

### 4.2 Migrazioni incrementali Alembic

Preparare revisioni distinte, senza riscrivere la catena storica e senza stamp. Confrontare lo schema prodotto da zero con un clone della storia reale solo dopo autorizzazione del trattamento dati. Usare PostgreSQL 16.12 anche nel collaudo finale. Il database di prova deve essere nuovo e su loopback, mai riutilizzare stock_tests dell’utente per una prova distruttiva. Esempio Windows da una copia di lavoro di laboratorio con ambiente dedicato già predisposto.

```powershell
$env:APP_ENV = 'test'
$env:ASSONAM_TEST_PG_PROVIDER = 'embedded'
$env:ASSONAM_TEST_PG_PORT = '55439'
.\.venv\Scripts\python.exe -B scripts\test_env.py up
if ($LASTEXITCODE -ne 0) { throw 'Avvio ambiente isolato fallito' }
.\.venv\Scripts\python.exe -B scripts\test_env.py postgres tests/test_member_operations_postgres.py
if ($LASTEXITCODE -ne 0) { throw 'Test PostgreSQL fallito' }
```

La porta da sola non separa PGDATA. Prima verificare che la directory .test-env del laboratorio sia indipendente, priva di cluster preesistenti e senza collegamenti ai percorsi reali. Proteggere l’output locale del tool che può mostrare l’URL del database di test. Non lanciare le suite su un ripristino contenente dati personali. Integrare la suite con casi specifici, poiché il test esistente non copre tutte le divergenze.

| Passo | Cosa provare in isolamento | Criteri e ritorno |
|---|---|---|
| A · stato socio | Dimostrare su vuoto il comportamento dei sei stati con scritture ORM e SQL. Nuova revisione che riconosce schema esistente, converte solo l’ENUM se presente in dominio testuale e normalizza solo valori noti | Nessuna modifica a TEXT live già conforme. Stato, conteggi, confronti, indici e storico preservati. Fermarsi davanti a valori ignoti. Non riconvertire a ENUM a quattro stati dopo nuove scritture |
| B · vincoli | Test di cancellazione admin e socio, audit log, wheel e fallback email. Introdurre separatamente due FK mancanti se confermate e CHECK sul metodo di pagamento | Controllare definizione, non solo nome. Zero orfani prima e dopo, zero valori incompatibili. Su conflitti interrompere, non sostituire i valori |
| C · null e default | Prima rendere compatibili client e job. Provare omitted e NULL espliciti. Vincolo CHECK per una sola colonna alla volta, poi convalida e solo dopo NOT NULL se previsto | Attenzione ai due created_at nullable nei modelli. Il server default non corregge NULL espliciti. Ritorno applicativo alla versione compatibile e revisione mirata solo se non cambia il significato |
| D · forme e tempo | Provare JSON/JSONB, operatori, numeri, chiavi duplicate e timestamp UTC su scadenze, cambio ora Europe/Rome e round trip. Mantenere BIGINT e sequenze ampie | Nessuna riduzione massiva. Se serve conversione usare colonna parallela, confronto e passaggio controllato. Conservare la fonte fino a fine finestra |
| E · nomi, UNIQUE e indici | Simulare migrazioni successive su entrambi gli schemi, incluse clausole ON CONFLICT e vincoli con nomi storici | Non duplicare indici. Nessuna rimozione sulla sola assenza di scansioni. Validare con almeno 30–90 giorni di statistiche |

Esempio SQL **solo per un clone che manca di entrambe le definizioni**, da trasformare dopo revisione in migrazione Alembic condizionata. Eseguire i due passaggi in transazioni distinte. Soglie da tarare sul clone. NOT VALID controlla comunque i nuovi inserimenti. Validare fuori dal picco, con controllo di pg_locks e delle attese.

```sql
BEGIN;
SET LOCAL lock_timeout = '1s';
SET LOCAL statement_timeout = '10s';
ALTER TABLE members ADD CONSTRAINT fk_members_decision_by
  FOREIGN KEY (decision_by_admin_id) REFERENCES admin_users(id) NOT VALID;
COMMIT;

BEGIN;
SET LOCAL lock_timeout = '1s';
SET LOCAL statement_timeout = '60s';
ALTER TABLE members VALIDATE CONSTRAINT fk_members_decision_by;
COMMIT;
```

Ripetere in finestra separata per fk_organizations_created_by solo dopo esito positivo. La prima fase può bloccare scritture su entrambe le tabelle, la seconda usa SHARE UPDATE EXCLUSIVE sulla figlia e ROW SHARE sulla referenziata. Una validazione fallita lascia il vincolo già aggiunto nel primo commit. Sospendere la serie, identificare la causa e decidere una revisione compensativa. In caso di timeout prima del commit annullare la transazione. Non forzare sessioni, riscritture o downgrade. Nessun ripristino da dump sopra un DB che abbia ricevuto nuove scritture senza riconciliazione.

**Prima della promozione.** Provare upgrade, compatibilità del codice precedente, eventuale downgrade senza perdita solo se realmente reversibile, upgrade successivo, cataloghi, controlli per colonna e anti-join, vincoli e indici validi, tempi di lock e picco WAL. Per un rollback applicativo controllare il vincolo di startup sull’head Alembic. Se il vecchio binario rifiuta il nuovo head, predisporre prima un percorso compatibile. Preservare immagini e archivi indipendentemente dal cron di 72 ore. In caso di dati incoerenti fermare la promozione, proteggere lo stato corrente e ripristinare inizialmente su host separato.

### 4.3 Retention e capacità dopo il collaudo

- Conservare tre giornalieri locali e due set completi di release più le copie ancora protette. Il calcolo di 4,16 GB riguarda 16 PGDMP più vecchi e sei gzip con le dimensioni odierne. È una simulazione. Al momento del cambio ricostruire manifest e verificare ogni file fuori host. Nessuna scadenza per gli oggetti senza altra copia, i backup richiesti o i dati in contestazione.
- Fuori host 14 giornalieri, 8 settimanali, 12 mensili e pre-release almeno 90 giorni. Perimetro e termini da approvare. Primo mese in modalità solo inventario, poi autorizzazione nominativa. Arrestare la retention se un job, un checksum o un restore fallisce. Recuperare su percorso alternativo e confrontare prima di riattivare.
- Logiche applicative da valutare in una modifica distinta. Separare payload tecnici conclusi, stato, ricevute, storico e chiavi di deduplicazione. Prima misurare quanti dati sarebbero interessati, poi provare su clone una ricostruzione e un replay tardivo. Escludere sessioni, audit, contabilità, documenti, revoche e code aperte. Prevedere soglie di volume PDF e prezzi per versioni e allegati prima di scalare Modulistica.
- Prima di considerare immagini precedenti verificare archivio, checksum, ripristino su daemon isolato senza credenziali reali, digest, manifest e compatibilità col DB. Se sono già scadute dal daemon per effetto del cron, aggiornare df. Non conteggiare due volte il recupero. Nessuna cancellazione in questo piano.

## 5. Interventi sconsigliati e criteri di arresto

Non usare prune, pulizie indiscriminate, rimozioni basate su dangling, azzeramento log attivi, reset di sessioni, cancellazione di chiavi, pairing, replay reale o upgrade simultaneo di applicazione, database ed Evolution. Evitare riallineamento globale dei tipi, conversione di stato a quattro valori, ricostruzione massiva di indici o tabelle e modifiche ai parametri WAL basate su una sola misura. La cache APT si rigenera. Non acquistare storage primario sulla sola percentuale odierna.

Fermarsi su divergenza di identità o digest, riferimenti inattesi, segreti in output, spazio insufficiente, mancata prova di restore, lock oltre soglia, errori di autorizzazione, incoerenze in pagamenti o tessere, restart e 5xx ripetuti. Registrare soltanto metriche, ID tecnici necessari e decisioni. Per una sessione successiva portare al titolare una scheda con risultato della prova, margine effettivo, cambi proposti per singolo servizio e autorizzazioni ancora necessarie.
