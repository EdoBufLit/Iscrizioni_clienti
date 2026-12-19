# ASSO.N.A.M. · Secondo audit infrastrutturale e preparazione delle correzioni

19 dicembre 2026 · produzione Hetzner · Release 3 · riferimento locale Main · orari UTC salvo indicazione. Le misure sono fotografie, le scadenze e le soglie aggiuntive sono proposte. Per l'inventario iniziale e le definizioni delle singole colonne vedere [audit](INFRASTRUCTURE_AUDIT.md) e [piano precedente](INFRASTRUCTURE_ACTION_PLAN.md).

## Decisione raccomandata

**Remediation del 19 dicembre 2026, ore 12:03 UTC.** Ripristino indipendente del backup corrente riuscito, storico trasferito, pulizia nominativa autorizzata ed eseguita, automazione attiva. Le fotografie precedenti più sotto documentano lo stato prima dell'attivazione.

### Backup e ripristino conclusi

- Restic 0.16.4 sul VPS, repository cifrato v2 `sftp:storagebox:restic`. La base del sottoaccount è già assonam. SSH porta 23, chiave dedicata, [impronta ED25519 Hetzner](https://docs.hetzner.com/storage/storage-box/general/) verificata prima della connessione e controllo host rigoroso. Chiave e password private root 0600. Copia offline della password a cura del titolare, da confermare.
- Snapshot storico `176390a7`, 7.114.843.674 byte. Snapshot di rilascio `db4b7273`, 11.742.768.273 byte. Eseguiti con scrittori attivi, due dump logici e acquisizione file separata. Il set non rappresenta una fotografia transazionale simultanea di tutti i servizi.
- Copia cifrata recuperata dallo Storage Box sul PC via SFTP attraverso il VPS. Restic 0.20.0 sul PC ha letto 482 pack senza errori su due snapshot. Estratto per intero lo snapshot corrente in streaming, 2.321 file incluse configurazioni, certificati, segreti e 4.428.918.372 byte di dati persistenti. Verificate le due immagini archiviate come set tramite SHA-256. Directory persistente Evolution inclusa, vuota. Nessuna sessione avviata.
- Su PostgreSQL 16.12 isolato, in VM senza rete, ripristinati i dump correnti di ASSO.N.A.M. ed Evolution, rispettivamente 87 e 31 tabelle, zero indici invalidi e zero vincoli non convalidati. Nessun avvio dei servizi reali sul PC. VM spenta, cartella di recupero temporanea rimossa e assenza verificata.
- I 22 archivi indicati nella sezione 3 corrispondono per SHA-256 ai file recuperati. Su istruzione del titolare interrotti i ripristini storici e adottato il ripristino corrente come condizione di rimozione. Alle 11:57:13 UTC, dopo conferma degli snapshot e confronto finale dei file, eliminati 16 custom e 6 gzip con i rispettivi collegamenti locali. Recuperati esattamente **4.161.740.800 byte**. Spazio passato da 13.911.248.896 a 18.072.989.696 byte. Storico esterno conservato.
- Sostituito il cron delle 03:15 CET con il timer systemd giornaliero delle 04:30 UTC, ritardo massimo cinque minuti. Conservati i tre giornalieri del 17–19 dicembre in hold-daily-20261219. Un nuovo set valido sostituisce un giornaliero precedente, previa corrispondenza con la copia remota. Dal quarto set nuovo rotazione locale a tre con verifica dei file e restore PostgreSQL. Retention esterna solo daily, 14 giorni, 8 settimane e 12 mesi. Nessuna scadenza automatica per history o release. Conservati i due set di rollback del 19 e le due copie del 15 destinate alla riconciliazione dei volumi R, fuori dai 22 autorizzati. Le prove programmate su host separato richiedono un host permanente.
- Attestazione root del rollback ottenuta usando SHA256SUMS recuperato dal backup remoto e convalidata come utente deploy. Controllo iniziale su 9.318 soci, 9.121 active, 195 pending_verification, 2 rejected. Stato TEXT, head 20261207_01_manual_bool. Override log separati per DB ed Evolution per mantenerli invariati. Video worker ricreato singolarmente con immagine invariata, healthy e rotazione 10m × 5.

### Stato precedente alla connessione dello Storage Box

| Intervento | Esito verificato |
|---|---|
| Protezione prima del cron del 20 dicembre, 03:30 CET | Quattro riferimenti Docker `assonam-rollback-20261219-{prev,current}-{app,video}` con etichetta `purpose=assonam-rollback-20261219`. Stato Created, rete disabilitata, nessun volume, filesystem di sola lettura, nessun avvio. Il cron attuale elimina immagini prive di riferimenti e cache di build. Nessuna modifica al cron. Non rimuovere i riferimenti con pulizie dei container fino alla chiusura del rollback |
| Immagini | Precedenti `4ddc24e5659d` e `90fe9b23df78`, correnti `aa660216eaba` e `347b646690e6`. Evolution `c0c62faf1cdc` comune, già protetta dal container in esecuzione e inclusa in entrambi gli archivi. Dieci container applicativi in esecuzione e sei volumi invariati |
| Archivio corrente | `/opt/assonam/backups/rollback-1f337b0-20261219`, cartella 0700, archivio 0600 di 891.999.321 byte. SHA256SUMS, images e restore-tags privati. Confrontati ID completi prima e dopo, checksum, configurazioni, manifest e layer. In caso di import ripristinare i tag dal file restore-tags dopo aver confrontato gli ID. Nessuna prova di avvio delle immagini reali su altro host, nessuna attestazione temporanea emessa in anticipo |
| Spazio | 15.043.969.024 byte prima della protezione, 14.150.934.528 alle 11:08:44. Nessun recupero aggiuntivo, circa 893 MB netti impegnati. Già recuperati circa 2,600 GB da V e S. Soglia iniziale superata prima dell'archiviazione, disponibilità attuale inferiore di 549 MB a 14,7 GB e maggiore di 4,651 GB rispetto ai 9,5 GB post-archiviazione. Per un nuovo ciclo non riutilizzare la vecchia misura |
| Retention | Nove gzip dall'11 al 19 preservati anche in `/opt/assonam/backups/hold-daily-20261219` con hard link agli stessi inode, fuori dalla scadenza del vecchio cron. Nessuna copia indipendente. Il vecchio cron resta attivo per i file originali e per i futuri backup. Anteprima sui sei gzip e sedici custom individuati nella sezione 3, 4.161.740.800 byte allocati. Liberabili solo dopo verifica, autorizzazione e rimozione dell'ultimo riferimento. Nessuna cancellazione |
| Monitoraggio | Attivi `assonam-monitor@sample.timer` ogni 15 minuti e `assonam-monitor@watch.timer` ogni 5 minuti. Primo campione valido, allarme release-headroom registrato con priorità 3 nel journal. Il primo controllo di freschezza simultaneo ha preceduto il campione, poi ha superato sia il riavvio sia la prima esecuzione programmata |
| Rotazione | Configurazione inattiva in `/etc/assonam-backup/docker-compose.logging.yml`, 10 MiB × 5. Convalidata da Compose sui dieci servizi principali, avviso relativo alla chiave version obsoleta nella base. Per applicarla serve ricreare i servizi in manutenzione, con il DB per ultimo. Nessuna attivazione dei flag. Evolution esclusa e separata anche dal filtro di build |
| Rilascio | Patch locale `output/assonam-remediation-1f337b0.patch` di 25 file, SHA-256 `98b9a8952a422e160351747d6fcb1f89464b7f8ddc2c95f7ce7e3f31f44e125e`. Verificata applicabilità alla base 1f337b0 con indice temporaneo. Modifiche già presenti nella working tree su Main. Non applicare due volte. Nessun commit, push o deploy |

Test strettamente aggiuntivi via scripts/test_env.py, 2 sul monitor, 7 su backup e retention con risposte simulate, 2 su workflow e ordine dei controlli. Tutti superati, avviso Starlette/httpx già noto. Convalidati systemd, sintassi Bash e filtri YAML. Nessuna connessione alla Storage Box. Nessuna ripetizione delle suite precedenti.

### Fotografia precedente del 19 dicembre, 10:40–10:47 UTC


| Verifica | Risultato | Decisione |
|---|---|---|
| Spazio e volumi | Alle 09:12 erano liberi 12,446 GB. La sessione precedente indica 15,046 GB subito dopo la rimozione dei dieci volumi V e S. Inventario ricontrollato su Hetzner con i soli 2, 5, 6, 14 e i due volumi nominati | Conservare i sei rimasti. I 2,600 GB recuperati sono già inclusi nello spazio disponibile |
| Esercizio | Docker 29.2.0, nove container healthy e DB in esecuzione. Dieci contatori di riavvio a zero. PostgreSQL 16.12, head `20261207_01_manual_bool`, 9.318 soci, zero stati NULL o con maiuscole | Nessuna migrazione live. Tutti i driver json-file senza opzioni per container. Rotazione ancora da programmare |
| Rollback | `phase5-20261219T034156Z/rollback.tar.gz`, 891.941.565 byte, 0600. SHA-256 coerente con SHA256SUMS locale. Verificati i blob e la sequenza dei layer per `90fe9b23df78`, `4ddc24e5659d` e `c0c62faf1cdc`. Solo Evolution coincide con la release corrente | Conservare l'archivio. Prima del prossimo rollout creare e provare in isolamento un set contenente anche `aa660216eaba` e `347b646690e6`. Verificare gli ID completi al momento dell'acquisizione |
| Cron | Confermata la pulizia immagini delle 03:30 CET con soglia di 72 ore. Le due immagini precedenti create il 16 dicembre sono ancora in cache e senza container associati | Dal 20 dicembre alle 03:30 CET la cache può perderle. Se serve rollback immediato, decidere prima di tale orario come proteggerle. Nessun cambiamento al cron |
| WhatsApp | Fra le 09:12:18 e le 10:46:35 UTC nessun nuovo webhook registrato. Nessuna riga nel campione di log Evolution a partire dalle 09:12:18 | Finestra senza traffico osservato. Continuità ancora indeterminata. Nessun invio o pairing |

L'inventario e la misura finale provengono da letture dirette. La rimozione e il valore immediatamente successivo provengono dal resoconto della sessione precedente. Le sezioni 2 e 6 conservano la classificazione e gli scenari della fotografia iniziale.

### Esito delle verifiche locali e limiti

- **Versioni applicative.** Il log recuperato del laboratorio PG 16.12 documenta il passaggio da `20261206_01_comm_drafts` a `20261207_01_manual_bool` e al candidato, il rifiuto dell'head incompatibile, il downgrade logico e il nuovo upgrade. Sei stati verificati con ORM, filtri e scritture sintetiche. La ricostruzione di `7fdd7c4` fallisce da zero per `is_manual BOOLEAN DEFAULT 0` e funziona su schema già inizializzato. Si tratta di immagini ricostruite e controlli mirati. Il ripristino completo delle immagini applicative archiviate rimane da provare.
- **Suite precedenti.** Dai log di scripts/test_env.py risultano 1.600 test backend superati e 18 saltati, 57 PostgreSQL superati e 749 frontend superati. Il resoconto precedente documenta anche il ciclo su 9.322 righe sintetiche e il benchmark da 287.125 righe. Queste prove precedono gli ultimi interventi sulle protezioni.
- **Nuove prove.** Con scripts/test_env.py, 26 test mirati superati su Windows, due saltati per specificità Linux e un avviso di deprecazione Starlette/httpx. In Linux isolato 15 test delle due protezioni superati, inclusi i due saltati su Windows. I conteggi si sovrappongono. Sintassi dei due script Bash valida.
- **Restore.** Docker in VM Alpine senza rete né swap, PostgreSQL 16.12, dump custom sintetici minimi ASSO.N.A.M. ed Evolution con due tabelle ciascuno. Entrambi ripristinati, zero indici invalidi e zero vincoli non convalidati. Respinti database errato, numero di tabelle errato e checksum errato. Docker ha segnalato che il kernel non supporta il limite swap. Nessuno swap attivo. Dopo l'attesa esplicita di autorimozione, zero container e zero volumi residui nella prova. Le soglie di memoria hanno anche impedito una prova con risorse insufficienti, poi completata in una VM più capiente.
- **Immagini.** Export, rimozione della sola immagine di prova, reimport e avvio di `postgres --version` nel laboratorio. Stesso ID e versione 16.12. Provati archivi Docker save con ID di configurazione e con ID di manifest containerd. Verificati layer grezzi e gzip, ordine dei diff ID e collegamento dei descrittori OCI. Nessun dump o archivio di produzione trasferito. Il checksum locale permette di verificare la coerenza con il manifest conservato sullo stesso host. Una copia indipendente resta da dimostrare.

- **PostgreSQL** · Errore di scrittura riprodotto su installazione pulita. Revisione correttiva locale collaudata. Produzione ancora alla revisione precedente, con dati testuali già conformi. Evitare DDL generalizzati.
- **Volumi** · V e S rimossi nella sessione precedente. Restano due inizializzazioni, due restore popolati e due volumi attivi.
- **Recuperabilità** · Nessuna copia indipendente dimostrata. Il giornaliero copre solo il DB principale. Prima di ridurre la retention serve una prova di recupero esterno.
- **WhatsApp** · Servizi raggiungibili. Due errori di decifratura dopo il rilascio e zero eventi applicativi nuovi nella finestra osservata. Continuità dei messaggi ancora indeterminata.
- **Perimetro** · In questa ripresa solo letture su Hetzner. Nessun push, deploy, intervento sui servizi, rimozione di dati o attivazione di nuove destinazioni. Modifiche al progetto locali su Main.

## 1. Compatibilità dello stato socio

### Causa e contratto

La baseline `dc0dd11f634f` crea `memberstatus` con le sole etichette maiuscole delle prime quattro righe. [SafeMemberStatusType](app/models_types.py) scrive il valore minuscolo per un oggetto MemberStatus. Una stringa fornita direttamente passa senza conversione. In lettura riconosce le etichette legacy maiuscole e i valori canonici, conserva NULL e restituisce una stringa sconosciuta senza scartarla. Un filtro SQL viene applicato prima della normalizzazione in lettura. Il tipo iniziale quindi rifiuta perfino la scrittura canonica di uno stato già previsto.

| Etichetta applicativa | Persistenza attesa | ENUM iniziale | Soci live alle 09:13 circa |
|---|---|---|---:|
| PENDING_VERIFICATION | pending_verification | Sì | 195 |
| PENDING_DOCS | pending_docs | Sì | 0 |
| PENDING_CARDS | pending_cards | Sì | 0 |
| ACTIVE | active | Sì | 9.121 |
| REJECTED | rejected | Assente | 2 |
| EXPIRED | expired | Assente | 0 |

La nuova lettura dà 9.318 soci, zero NULL e zero valori fuori dal dominio minuscolo, uno in più rispetto ai 9.317 del primo audit. Le prove hanno usato dati generati separatamente.

### Modifica preparata

[Revisione 20261219_01_member_status_text](alembic/versions/20261219_01_member_status_text.py) dopo `20261207_01_manual_bool`, senza cambiare revisioni storiche o ORM.

1. Su PostgreSQL con ENUM `memberstatus` conosciuto, senza default server, converte in TEXT con una sola espressione CASE. Mantiene i NULL, normalizza le etichette previste e conserva il tipo nominato per eventuali altre dipendenze. Attesi ACCESS EXCLUSIVE, riscrittura e WAL su una tabella già popolata di questo tipo. Interrompere se etichette, default ENUM o tipo inattesi.
2. Su TEXT o VARCHAR verifica la presenza delle sei etichette maiuscole e aggiorna solo quelle. Valori testuali sconosciuti intatti. Sullo schema effettivo si prevede una lettura senza UPDATE dei soci, oltre all'avanzamento della versione Alembic. La presenza di maiuscole comporterebbe invece lock di riga e possibili effetti di trigger. Ricontrollare prima del rilascio. Un VARCHAR troppo corto non è la configurazione riscontrata e richiede una verifica separata.
3. Altri dialetti invariati. Downgrade solo logico. Tornare fisicamente all'ENUM a quattro stati non conserverebbe il dominio. La vecchia applicazione controlla anche la revisione all'avvio. Per rollback fermare gli scrittori, usare l'immagine nuova per il downgrade di un solo passo, verificare revisione e conteggi e solo dopo avviare l'immagine precedente. Se serve la rappresentazione fisica originale, ripristinare il backup in ambiente separato e riconciliare le scritture successive prima dello scambio.

### Collaudo iniziale, prima delle prove aggiuntive su 16.12

| Prova | Evidenza | Limite |
|---|---|---|
| Installazione pulita | Cluster temporaneo loopback PG 16.2, zero tabelle, 124 upgrade a head, colonna TEXT. 12 test PostgreSQL superati, zero salti | Live è 16.12. Ripetere sullo stesso build prima del rilascio |
| Riproduzione e conversione | Secondo cluster, 123 upgrade all'head precedente. Scrittura canonica fallita con SQLSTATE 22P02. Quattro etichette e NULL conservati semanticamente dopo upgrade | La conversione modifica intenzionalmente la grafia delle etichette ENUM |
| Storico equivalente per i campi coinvolti | TEXT, is_manual nullable, 9.317 record sintetici con tutte le classi di interesse più cinque sentinelle. Su 9.322 righe confronto di tutte le colonne e relfilenode invariati dopo upgrade, downgrade e nuovo upgrade | Inserimento SQL sintetico. Nessuna copia di produzione e nessuna replica delle differenze estranee alla prova |
| ORM e percorsi applicativi | Sei stati scritti, riletti e filtrati, default pending_docs, pending aggregato, rejected, elenco completo, riepilogo dashboard e ricerca del rinnovo annuale per active ed expired. Verificati anche alias maiuscoli e valore legacy sconosciuto | PostgreSQL per query e servizi. Percorsi HTTP di iscrizione e rinnovo con fixture SQLite |
| Compatibilità precedente | Contratto ORM precedente invariato. Controllo di avvio simulato con head precedente respinge il nuovo head e torna positivo dopo downgrade | Immagine precedente completa non avviata |
| Test locali mirati | 120 superati su gate, filtri, dashboard documenti, iscrizione, rinnovi, webhook, retry e comunicazioni. Altri 56 superati su deploy, ambiente e guardia. Dopo l'aggiunta del calcolo crescita, 6 superati sulla sola guardia, inclusi test già contati | Due test Linux saltati su Windows, avviso di deprecazione Starlette TestClient/httpx. Nessuna esecuzione completa della CI |

Usate le funzioni di [scripts/test_env.py](scripts/test_env.py) con porte e directory temporanee distinte, APP_ENV=test e stock_tests isolato. Entrambi i cluster temporanei rimossi, stock_tests locale preesistente intatto. Il [test di regressione](tests/test_member_operations_postgres.py) resta nel progetto. Per ripeterlo usare `python scripts/test_env.py postgres tests/test_member_operations_postgres.py` in un laboratorio dedicato. L'intero ciclo a due cluster è una prova separata.

### Roadmap tecnica minima

| Priorità | Decisione e condizione per intervenire |
|---|---|
| 1 | Rilasciare solo la correzione di status dopo prova di restore e rollback a versione identica. È il guasto riprodotto. Sul pulito post-correzione ci si attende uno scarto di tipo in meno rispetto ai 157 storici, a parità di ogni altro elemento. Nessun nuovo censimento integrale live dopo DDL |
| 2 | Prima di un import o di un nuovo ambiente, provare gli istanti UTC e i passaggi ora legale/solare sulle 40 coppie TIMESTAMP/TIMESTAMPTZ, i due ulteriori ENUM, gli operatori JSONB e i limiti 16/64. Esplicitare UTC e cast nell'import se necessario. Nessuna conversione massiva del live |
| 3 | Verificare cancellazione e anonimizzazione amministratori e soci. Se confermati i vincoli, aggiungere separatamente le FK mancanti su members.decision_by_admin_id e organizations.created_by_admin_id e riprodurre sul pulito operation_logs.actor_member_id. Prima anti-join, poi NOT VALID e convalida separata in finestra controllata. Verificare il CHECK sul metodo di pagamento prima di imporlo |
| Condizionata | Prima dei flussi SQL fuori ORM verificare i 22 default server assenti, nessuno booleano, e i 30 nullable senza NULL al primo audit. Correggere solo i campi con requisito dimostrato. Due riferimenti solo ORM a email_outbox e admin_users dipendono anche dalla retention |
| Nessun intervento attuale | Evitare restringimenti BIGINT, sequenze o TEXT, rinomina di indici equivalenti, cancellazione della FK doppia e sostituzione delle UNIQUE già coperte senza prova di necessità. Il primo audit dava zero orfani anche sui percorsi mancanti |

## 2. Analisi individuale dei volumi prima della rimozione di V e S

### Isolamento e verifiche finali

A ogni apertura controllati riferimenti Docker anche da container fermi, mount e descrittori, spazio, memoria, assenza di swap, versione 16 e struttura del percorso sorgente. Disponibili circa 12,45 GB su disco e oltre 13 GB di memoria nelle letture, contro minimi operativi di 9,5 GB e 6 GiB. Un solo originale per volta, mai avviato o montato nel laboratorio. Copia tramite flusso locale al server con conservazione degli accessi mediante `--atime-preserve=system`. Esclusi PID, opzioni di avvio e configurazione automatica della sorgente.

Container temporaneo da immagine PG16 già presente, ID breve `23af655ba1dd`, rete assente, solo socket Unix, root filesystem in sola lettura, utente non privilegiato, capacità rimosse, niente incremento privilegi o log Docker. Limiti di 1 CPU e 3 GiB, dati in tmpfs da 2.200 MiB, temporanei da 16 MiB. Configurazione di laboratorio, autovacuum disattivato e sessioni SQL in sola lettura. Lo stato di controllo «in production» segnala un arresto non pulito dei cluster esaminati. Il recovery ha riguardato soltanto le copie. Alcuni passaggi sono stati ripetuti per completare confronti e letture con il ruolo corretto della copia.

Stop mirato e autorimozione verificati dopo ogni laboratorio. A fine verifica stessi 16 nomi di volume, 14 scollegati, più `app_pgdata` e `app_evolution_instances`, dieci container ordinari. Verifiche strutturali di dimensioni e inventario, senza attestazione bit per bit delle sorgenti. Nessuna esportazione di righe, identificativi utente, chiavi o impronte individuali.

### Lista nominativa e classificazione

Ogni cluster include anche `postgres` senza tabelle utente. Esclusi template e cataloghi di sistema. I conteggi comprendono la tabella di versione ove presente. «Vuoto» riguarda gli oggetti applicativi visibili dopo recovery, senza escludere residui fisici in WAL e pagine libere. Numerazione dell'inventario del primo audit, tutti creati il 15 dicembre.

| N. | Identificativo Docker | Byte allocati | Database oltre postgres | Tabelle / non vuote | Righe | Schema e revisione | Esito |
|---|---|---|---|---|---|---|---|
| 1 | `7900ec976d48105bedbc9afe9d09606068d53200d7767c5555e2edba8f835a5c` | 42409984 | restore_check | 0 / 0 | 0 | nessuna tabella · senza Alembic | V |
| 2 | `788d6e7696479b9d4293599a2cd3b71c32667ef4f1265e45bb1a3bf025f0ad1d` | 863195136 | restore_check | 87 / 80 | 176129 | public · 20261206_01_comm_drafts | R |
| 3 | `174d73beb37ed318af70841d70d1501295b91d9685958e8c327fc965c838576f` | 293675008 | stock_tests | 0 / 0 | 0 | nessuna tabella · senza Alembic | V |
| 4 | `cc080e0534ad5eb7b8d4d15f7f18293e34e9c5d45cf5ec1e00233ae2be91aba4` | 48209920 | assonam_phase3_test | 0 / 0 | 0 | nessuna tabella · senza Alembic | V |
| 5 | `6c61c823ee4288515a41773b51dd0ed7f76641c540a5e1e9eb2d2fb26ce8f23e` | 56393728 | assonam_phase3_test | 86 / 6 | 21 | public · senza Alembic | B |
| 6 | `228cbc1e506b7ac96331811368ff6bfefc421e57a0757ea8f08d3e1e62891e4a` | 56393728 | assonam_phase3_test | 86 / 6 | 21 | public · senza Alembic | B |
| 7 | `2106e73c728f0130c8272077e90b3c24fff946c43ad4fa2d22256e1b2ae2571c` | 330547200 | assonam_phase3_test | 86 / 16 | 287125 | public · senza Alembic | S |
| 8 | `511e862a26d23cb49c0a51cdfcdc109ec5600362b6eda39e98fbe5a5d7f5290c` | 330547200 | assonam_phase3_test | 86 / 16 | 287125 | public · senza Alembic | S |
| 9 | `105a6677978ba2970a524a52aa7078ad6b2d69cc02b8e27ae87c713064717d1a` | 349483008 | assonam_phase3_test | 86 / 16 | 287125 | public · senza Alembic | S |
| 10 | `19991c1e9d7b5ffc5378574eee1b7115f901d49f0450b083a5e4def7505e294b` | 349679616 | assonam_phase3_test | 86 / 16 | 287125 | public · senza Alembic | S |
| 11 | `067b0b79632a60d9120ee736684cc094c901a33fc66172b89ff0e4f7226fc083` | 292986880 | stock_tests | 0 / 0 | 0 | nessuna tabella · senza Alembic | V |
| 12 | `745eeda66d26a8c4f458464e3fb3e50a0f8bebf54c627f4741447ebf8c3a125a` | 271585280 | stock_tests | 0 / 0 | 0 | nessuna tabella · senza Alembic | V |
| 13 | `35f07332d6817aabe362608d42960b764456644b84fd97aee64e56c5adfd3d50` | 291246080 | stock_tests | 0 / 0 | 0 | nessuna tabella · senza Alembic | V |
| 14 | `7a520b30a4f50287b3525c3f4352eceb22e77a045869cdf6e065002eba3401f3` | 863236096 | restore_check | 87 / 80 | 176145 | public · 20261206_01_comm_drafts | R |

- **V · candidati vuoti** — 1, 3, 4, 11, 12, 13. Totale 1.240.113.152 byte. Il primo appare un controllo restore incompleto, il quarto un avvio di test. Gli altri quattro sono compatibili con test stock a schemi temporanei poi rimossi. Nessuna riga applicativa da confrontare. Verificare assenza di vincoli di conservazione e riferimenti prima della rimozione nominativa.
- **S · candidati sintetici** — 7, 8, 9, 10. Totale 1.360.257.024 byte. In ciascuno 55.000 soci, tutti conformi al formato di test di [diagnose_phase3_postgres.py](scripts/diagnose_phase3_postgres.py), quattro organizzazioni, 100.000 documenti, 50.000 prenotazioni, 3.001 ricevute, nessun amministratore, messaggio WhatsApp o elemento outbox. Stesso insieme di indirizzi sintetici nei quattro ambienti. Le righe complete possono differire tra esecuzioni. Origine molto probabilmente benchmark Phase 3, schema VARCHAR senza Alembic. Confermare riproducibilità e cessazione del benchmark.
- **B · potenzialmente ridondanti** — 5 e 6. Totale 112.787.456 byte. Schema VARCHAR analogo al benchmark, una organizzazione per volume, 21 righe in sei tabelle, nessun socio, amministratore, documento o messaggio. Impronte complete distinte anche a parità di conteggio. Probabili dati iniziali. Sospendere la rimozione finché il responsabile non conferma che siano rigenerabili.
- **R · storici da conservare** — 2 e 14. Totale 1.726.431.232 byte. Entrambi con stato socio TEXT, 9.240 soci, zero corrispondenze al formato sintetico, 73 organizzazioni, 2.108 documenti, 9.534 email, 12.453 messaggi, 30 amministratori, 24.365 log operativi. Trattare come dati reali. Orari e nomi coerenti con restore dei dump pre-release del 15 alle 17:01:02 e 22:14:17. Associazione probabile, non dimostrata dai metadati Docker.

**Unicità.** Confronto effimero per tabella con SHA-256 della rappresentazione JSONB di riga, esclusa alembic_version. Nei due restore 175.701 righe identiche, 427 presenti solo nel 2 e 443 solo nel 14. Una variazione di timestamp o stato basta a cambiare l'impronta. L'unicità rispetto al live e ai dump non è dimostrata. Per decidere sui due storici servirebbe ripristinare separatamente i dump corrispondenti e confrontare aggregati e righe nello stesso perimetro protetto. Nessuna delle due copie è conteggiata fra i recuperi.

**Origine probabile.** Sequenza di restore e test su container effimeri privi di destinazione esplicita per PGDATA. La rimozione dei container può lasciare il volume anonimo. Nessun legame diretto ricostruibile con container storici rimossi. Nessun nuovo volume scollegato osservato rispetto al primo audit. Deploy ordinario e ambiente test Compose usano volumi nominati. Il workflow CI gira su runner separato.

## 3. Copertura dei backup e strategia fuori host

### Tre database sul cluster attivo

| Database | Byte osservati | Funzione e copertura dimostrata |
|---|---:|---|
| assonam | 483.073.047 | Applicazione, giornalieri SQL compressi e dump pre-release |
| evolution | 49.347.607 | Istanze, sessioni e messaggi. Dump pre-release del 19, nessun giornaliero individuato |
| stock_tests | 24.878.103 | Probabile residuo di test. Zero connessioni osservate, solo schema utente public, zero tabelle, indici utente, viste materializzate, tabelle esterne, large object o funzioni public. Statistiche storiche 220.952 commit e 448 rollback. Nessun backup dedicato individuato |

Il nome e lo schema concordano con il database di prova, senza evidenza sufficiente per attribuire proprietario operativo, data di ultimo uso o dipendenze esterne. Non impiegarlo per ulteriori test. Confermare con il responsabile e osservare le connessioni per un ciclo operativo prima di qualunque dismissione. Non contabilizzato come recupero.

### Evidenze e lacune

`/opt/assonam/backups` contiene 4.480.860.160 byte, 20 dump PGDMP, archivio immagini gzip, configurazioni e altri file. `/opt/backups/postgres` contiene 1.742.204.928 byte inclusi script e nove SQL gzip dall'11 al 19 dicembre. Totale 6.223.065.088 byte, 5,796 GiB. Cron alle 03:15 CET, criterio mtime +7. Directory root 0700, custom 0600, giornalieri 0644. Proporre umask 077 e file 0600 per ogni set. Nessun duplicato byte-identico dimostrato nei gruppi di pari lunghezza del primo audit.

Ultima prova documentata prima delle 03:44:10 del 19 dicembre, ripristino locale isolato dei due custom pre-release su PG16 con 87 e 31 tabelle e controlli strutturali positivi. Nessuna prova analoga per i giornalieri SQL, ripartenza su altro host, upload binari, uso delle immagini ripristinate o recupero di sessione. Nei cron, timer, servizi, mount e programmi esaminati non emerge un canale indipendente attivo. Console provider, snapshot esterni e copie gestite da terzi non verificabili da queste evidenze. **Copertura esterna da considerare non dimostrata.**

### Configurazione Storage Box prima dell'attivazione

[Produttore](scripts/storagebox_backup.py), [unità systemd](infra/systemd/assonam-backup@.service), [configurazione SSH](infra/storagebox/ssh_config.example) e [selezione storica](infra/storagebox/retention-candidates.txt). Sul server sono installati lo script sotto `/usr/local/lib/assonam`, il modello e la lista sotto `/etc/assonam-backup`, il servizio e il timer giornaliero. Timer disabled e inactive, file di abilitazione assente. I due timer di verifica sono destinati a un host indipendente. Il programma non inizializza repository, non lancia prune e non scade archivi.

1. Predisporre Restic sui due host. Sull'host di recupero inizializzare il repository cifrato nella cartella relativa `assonam` dell'account SFTP dedicato, con password custodita anche offline e protezione indipendente dalla cancellazione. Servono hostname, sottoaccount, chiave SSH autorizzata, chiave host verificata indipendentemente, password Restic e ID completo del repository. Nessuna credenziale nella chat o nel progetto.
2. Sui rispettivi host usare `/etc/assonam-backup` root 0700, file root 0600. Da ssh_config.example preparare ssh_config, porta 23. Fornire identity, known_hosts, password e repository-id. Solo dopo autorizzazione creare enabled contenente approved. Configurare il verificatore su un sistema indipendente con accesso dedicato. Il controllo si ferma prima dei dump se l'identità del repository non coincide.
3. Il servizio `assonam-backup@history` copre le cartelle di backup storiche sotto /opt/assonam/backups inclusi i nove link e gli archivi immagini. Il servizio `@daily` acquisisce dump custom di assonam ed evolution con verifica del catalogo, ruoli, versioni, conteggi, checksum, inventario immagini, data, .env, secrets, file Compose, persistenza Evolution, nginx e certificati. `@release` comprende anche gli archivi e gli strumenti installati. Esclusi PGDATA e il DB stock_tests. Il lock coincide con quello di deploy. I set SQL restano privati in /var/lib/assonam-backup. File persistenti inviati direttamente a Restic senza seconda copia completa locale. Snapshot registrato solo dopo controllo di ID, tag e percorsi.
4. Le acquisizioni di database e file sono distinte. Per il primo set di rilascio scegliere una finestra di scritture sospese autorizzata o punti di cattura coerenti e riconciliare il ripristino. Il timer giornaliero è predisposto per le 04:30 UTC con ritardo massimo di cinque minuti, separato dal cron delle 03:15 CET. Attivarlo dopo il primo recupero indipendente. Sull'host separato usare i timer `@check` e `@full` alle 08:15 UTC per un settimo dei dati a rotazione e lettura completa il primo del mese. Provare anche un restore mensile e l'avvio applicativo trimestrale.
5. Il comando `python3 -I -B /usr/local/lib/assonam/storagebox_backup.py local` è una simulazione. Con `--restored` confronta anche i checksum degli archivi ripristinati in una radice separata. Il comando `retention` usa solo `restic forget --dry-run` sul tag daily e sull'host dedicato, raggruppando per host e tag perché il percorso dei dump è datato. Tenere release e history fuori da questa scadenza. Nessun taglio automatico dei set locali. Prima di rimuovere un archivio provare proprio quel dump in ambiente isolato e ottenere l'approvazione nominativa. Per i gzip usare psql con ON_ERROR_STOP e per i custom l'helper della sezione 5. Riconciliare i link ancora presenti nel percorso originario.

| Classe | Locale | Fuori host |
|---|---|---|
| Giornaliera | Tre ultimi set integri | 14 punti |
| Settimanale e mensile | Nessuna duplicazione dedicata | 8 settimane e 12 mesi, promuovendo gli stessi snapshot |
| Pre-release | Ultimi due set completi, incluse immagini, fino a chiusura rollback | Tag separato, almeno 90 giorni o fine supporto se successiva |
| Archivi storici | Solo dopo doppia verifica e approvazione nominativa | Conservazione secondo vincoli applicabili e obblighi di cancellazione. Mai scadere l'ultimo punto verificato |

Le due copie del 15 sono dump applicativi utili per riconciliare i volumi 2 e 14. Tenerle al di fuori della prima selezione. Il nuovo giornaliero di Evolution e i futuri set completi ridurranno il guadagno netto a regime.

### Candidati locali dopo la prova esterna

- Sei gzip `assonam_2026-12-DD_03-15-01.sql.gz` con DD da 11 a 16 inclusi, 1.161.256.960 byte allocati. Mantenere 17–19 alla data della misura. Verificare nuovamente prima di contare file eventualmente già scaduti col cron.
- Sedici custom di luglio, settembre e ottobre, 3.000.483.840 byte allocati. Selezione per età e copertura esterna futura, nessuna presunzione di identità. Elenco nominativo completo qui sotto.

`assonam-pre-c1d2e3f4a5b6-20260715T200656Z.dump`, `assonam-pre-f1a2b3c4d5e6-20260720T094600Z.dump`, `before-auto-lots-20260908.dump`, `before-card-reservations-20260907.dump`, `before-card-reservations-20260908-083916.dump`, `before-communications-20260911.dump`, `before-communications-release-20260911.dump`, `before-complete-release-20261026-180331.dump`, `before-complete-release-20261027-183121.dump`, `before-golden-age-logo-20260921-1637.dump`, `before-golden-age-wallet-20260921.dump`, `before-member-search-20260920.dump`, `before-members-mobile-20261028-170107.dump`, `before-members-toolbar-20261027-203346.dump`, `before-outage-prevention-20261004-075056.dump`, `before-unified-credits-20260912.dump`.

### Immagini

Le immagini precedenti `90fe9b23df78` e `4ddc24e5659d` erano ancora presenti, senza riferimenti nell'inventario iniziale. Create il 16 dicembre verso le 12:46 e le 12:45 CET. Quote uniche Docker rispettivamente circa 2,091 e 0,425 GB. La regola esistente a 72 ore delle 03:30 CET potrebbe intercettarle dal 20 dicembre. L'età tecnica non dimostra che la finestra di rollback sia chiusa. Verificare subito il rapporto tra cron e finestra concordata. Prima di autorizzare il recupero, verificare digest completo, riferimenti inclusi container fermi e dipendenze di rollback, import e avvio isolato dell'archivio immagini del 19. Conservare immagini attive e archivio. Nessun recupero attribuito ai layer condivisi.

## 4. Evolution Lite e WhatsApp

**Evidenze.** Nove container healthy e PostgreSQL in esecuzione senza healthcheck Docker. Evolution usa immagine personalizzata `c0c62faf1cdc`, Lite 2.2.1, Baileys 6.7.9, libsignal 2.0.1 e Prisma Client 6.2.1. Avviato il 16 dicembre alle 11:51:38, zero riavvii, nessuna sostituzione al deploy del 19. Il DB ha 31 tabelle e 49 migrazioni Prisma completate. Tre record di sessione con materiale persistito. Il volume `/evolution/instances` era privo di file regolari al primo audit. Il solo volume è insufficiente come piano di ripristino.

| Verifica | Risultato e interpretazione |
|---|---|
| Istanze | Una open associata a connected, ultimo aggiornamento 01:12 del 19. Due connecting ferme al 16, una associata a qr_required e una senza corrispondenza. Stato persistito potenzialmente obsoleto |
| Raggiungibilità | Tre webhook abilitati sul percorso interno atteso `/api/internal/whatsapp/evolution`, intestazione prevista presente. Due sottoscrivono anche eventi messaggi, una solo connessione e QR. Health web 200 con DB positivo dall'interno di Evolution e root Evolution 200. Autenticazione reale dei POST non provata |
| Prima del deploy | 3, 24 e 17 righe PreKeyError il 16, 17 e 18, con copertura parziale del 16. Eventi e inbound presenti anche durante i giorni con errori. Dal 12 alla prima fotografia tutti i nuovi webhook osservati elaborati con al massimo un tentativo |
| 19 dicembre, dalle 03:55:41 alle 09:13 circa | Due episodi failed to decrypt con PreKeyError, alle 07:41 e 08:38, uno non proprio e uno proprio, entrambi fuori gruppo. Il primo era già nel rapporto iniziale. Quattro marcatori di retry, zero timeout ed ECONN rilevati, nessuna correlazione temporale stretta col rollout |
| Persistenza | Per i due identificativi confronto effimero negativo in entrambi i database. Zero nuovi Message per timestamp Evolution, zero nuovi messaggi e webhook per creazione applicativa. La prima lettura del worker mostrava 18.506 cicli senza elementi presi in carico, retry o fallimenti. Sono cicli di polling |
| Duplicati e recapiti | Nessun nuovo campione post-release. Nel primo audit chiavi dedupe valorizzate senza ripetizioni, due eccedenze storiche su coppie connessione/ID esterno. Nessun outbound applicativo recente dal 7 dicembre. Nessuna prova di doppio recapito o di perdita quantificabile |

**Diagnosi.** Anomalia ricorrente già presente prima della release, con possibile impatto selettivo prima della generazione del webhook. Mancano evidenze sufficienti per classificarla come innocua o come guasto generalizzato. Una risposta HTTP positiva non prova la consegna di un messaggio. Ipotesi aperte di sincronizzazione tra dispositivi, stato delle sessioni e compatibilità protocollo. Il [progetto Lite](https://github.com/evolution-foundation/evolution-api-lite) risulta archiviato. La [segnalazione 1182](https://github.com/evolution-foundation/evolution-api/issues/1182) del progetto principale ha sintomi simili, senza identificare la causa nella build personalizzata.

**Collaudo sintetico.** Test applicativi in ambiente locale con provider simulato su ricezione, persistenza, deduplicazione, retry per conflitto DB, scarto eventi ad alto volume, associazione delle chat, sincronizzazione sicura, limiti retry e coda. Nessuna riproduzione di una sessione reale o del guasto di decifratura. Nessuna chiave di produzione utilizzata.

**Correzioni proposte in ordine di rischio.** Raccogliere soltanto contatori per intervallo di errori, webhook HTTP per classe di risposta, eventi accodati, elaborati e falliti, ritardo massimo e ultimo esito di recapito. Ridurre i log dei cicli vuoti a un riepilogo periodico. Validare la titolarità delle istanze incomplete. Osservare il prossimo traffico spontaneo per 24–72 ore e correlare in memoria le fasi. Se manca traffico, il risultato resta indeterminato. Escalation se un messaggio atteso manca o gli errori crescono mentre gli eventi si arrestano. Solo su ambiente separato confrontare versione mantenuta, patch, schema Prisma, formati sessione, sottoscrizioni e deduplicazione. Nessun reset, reinvio alla cieca o aggiornamento diretto.

## 5. Prevenzione della crescita e controlli locali

| File | Comportamento preparato | Verifica e attivazione |
|---|---|---|
| [Override principale](docker-compose.logging.yml) e [Evolution](docker-compose.evolution-logging.yml) | [json-file](https://docs.docker.com/engine/logging/drivers/json-file/) con max-size 10m e max-file 5. Ordine di grandezza di 50 MiB per container e 500 MiB sui dieci attuali | YAML validato. Compose 5.0.2 config in sola lettura ha risolto le policy previste per 10 servizi di base compreso migrate e 11 includendo Evolution. Avvisi su dichiarazioni obsolete dei file di base. Nessun servizio ricreato |
| [Workflow](.github/workflows/deploy-hetzner.yml) | PG16 CI con destinazione PGDATA esplicita [tmpfs](https://docs.docker.com/engine/storage/tmpfs/) da 3 GiB. La guardia viaggia nel bundle protetto | YAML e contratto verificati. Runner GitHub non eseguito. Per un cambio major rivalutare il percorso VOLUME |
| [Helper di restore](scripts/verify_pg_dump.sh) | Dump custom fidati, checksum e numero di tabelle attesi, database e immagine PG16 identificati. Rete assente, tmpfs, attesa della rimozione e confronto dei volumi | Prove sintetiche superate. Non certifica righe, autorizzazioni, completezza del set o recupero applicativo |
| [Procedura deploy](scripts/deploy_remote.sh) | 9,5 GB prima del checkout e di nuovo prima della sostituzione di .env. Pavimento 3 GB dopo i pull, prima di migrare o ricreare i relativi servizi e al controllo finale | Sintassi Bash e test contrattuali positivi. Il controllo dopo pull non garantisce spazio durante il pull. Un errore dopo modifiche può lasciare un rollout parziale e richiede verifica dello stato e rollback |
| [Guardia infrastrutturale](scripts/infrastructure_guard.py) | Modalità pre-release a 14,7 GB **prima** di produrre backup e immagini, da chiamare esplicitamente. Modalità sample per filesystem e inode, DB, outbox, webhook, audit e WAL. Opzione --previous per variazioni in byte e durata, generazione WAL non confrontata se cambia l'epoca statistica | Letture live tramite stdin in sola lettura. Exit 0 normale, 1 da 70%, 2 da 80% in sample. Trattare assenza di JSON valido come errore di raccolta |
| Staging di deploy | Sostituito il vecchio criterio ricorsivo per run.* con riconoscimento di directory private dirette, suffisso di sei caratteri, file noti di stesso proprietario, senza link, tutti più vecchi di un'ora. Lock esclusivo condiviso con deploy e protezione dello stage corrente | [Test](tests/test_infrastructure_guard.py) superati su Linux, inclusi permessi, link e flock ereditato. Nessuna scadenza eseguita sul server |
| [Protezione del rollback](scripts/rollback_guard.py) | Per variazioni di runtime, configurazione, video, Evolution, import o avvio manuale controlla prima del checkout l'attestazione root e gli ID delle immagini del progetto app, inclusi worker e container fermi, escluso il DB | [Test](tests/test_rollback_guard.py) e controllo archivio storico positivi. Protezione ancora locale. Nessuna attestazione emessa su Hetzner |

**Configurazione di riferimento.** Campionamento ogni 15 minuti come utente di deploy autorizzato, con un campione precedente sullo stesso host e scrittura atomica del nuovo solo se valido. Conservare serie aggregate per 90 giorni su monitor indipendente. Avviso per dati assenti da 30 minuti, soglie su byte o inode, margine release insufficiente, WAL trattenuto in crescita per tre letture consecutive e proiezione a 30 giorni sotto 9,5 GB. Escludere salti di deploy ed effetti di reset nel calcolo della tendenza. [Monitor locale](scripts/infra_monitor.py) attivo. Serie locali in /var/lib/assonam-monitor per 90 giorni, controllo del backup dopo abilitazione. Destinazione esterna degli allarmi ancora da scegliere.

Comandi di verifica previsti dopo installazione controllata del codice. Il primo è manuale e precede la creazione di un nuovo set di release.

~~~bash
python3 -I -B scripts/infrastructure_guard.py pre-release
python3 -I -B scripts/infrastructure_guard.py sample
python3 -I -B scripts/infrastructure_guard.py sample --previous "$PREVIOUS_VALID_SAMPLE"
# Solo nel laboratorio Docker separato
bash scripts/verify_pg_dump.sh "$TRUSTED_CUSTOM_DUMP" "$LOCAL_PG16_IMAGE_ID" "$DATABASE" "$EXPECTED_SHA256" "$PUBLIC_TABLE_COUNT"
~~~

Per il restore usare `assonam` o `evolution` e ottenere checksum e numero di tabelle pubbliche dal manifest fidato del singolo dump. I conteggi delle prove sintetiche valgono solo per quelle fixture.

**Prima di adottare il workflow modificato**, un operatore root deve disporre di un archivio nuovo e privato delle immagini correnti e di un checksum indipendente. Eseguire da una copia del verificatore revisionata e protetta da root. Per il rilascio autorizzato pubblicare l'attestazione in modo atomico solo dopo il successo della verifica.

~~~bash
set -euo pipefail
umask 077
proof="$(mktemp /run/assonam-rollback.XXXXXX)"
trap 'rm -f -- "$proof"' EXIT
python3 -I -B scripts/rollback_guard.py --archive "$CURRENT_ARCHIVE" --sha256 "$EXPECTED_SHA256" > "$proof"
chmod 0644 "$proof"
mv -f -- "$proof" /run/assonam-rollback.json
python3 -I -B scripts/rollback_guard.py
~~~

Il file contiene orario, digest e ID immagine. Il deploy controlla proprietario, permessi, età massima di 24 ore e corrispondenza esatta delle immagini. Una prova mancante, scaduta o relativa a immagini diverse blocca il rollout. La verifica in deploy non rilegge l'archivio. Conservarlo immutato e ripetere la verifica dopo riavvio, sostituzione o spostamento. Questa misura non modifica il cron e non sostituisce la prova di import, avvio e recupero del database.

Per i log procedere prima sui worker singolarmente, poi web, infine DB in manutenzione, preservando mount, immagini e configurazione. Verificare driver e opzioni con inspect mirato, salute e code dopo ogni ricreazione. Solo dopo l'allineamento adottare il flag privato `~/.assonam-deploy/logging.enabled` per mantenere gli override principali nei deploy successivi. Non attivare evolution-logging.enabled. In caso di problemi rimuovere l'override dal piano di avvio e ricreare solo il servizio interessato con la definizione precedente. I log locali già ruotati non sono recuperabili senza copia. Non attivare il flag su una flotta parzialmente aggiornata.

### Campione e tendenza

Alle 09:12:18 e alle 09:15:50 i byte dei DB e delle relazioni monitorate erano invariati. Totale DB del cluster 580.138.106 byte, comprese basi di sistema. Email outbox 307.019.776, webhook WhatsApp 96.313.344 e operation_logs 17.866.752 byte, già compresi in assonam. WAL trattenuto 83.886.080 byte. Generati 36.944 byte fra i campioni senza reset delle statistiche. Nello stesso intervallo il filesystem ha perso 81.920 byte disponibili. **Intervallo insufficiente per dedurre crescita mensile.**

Attendere 30 giorni di serie separando carico ordinario e release. Per Modulistica uno scenario di 1.000 PDF al mese da 0,5 MB e una copia persistente aggiunge 0,5 GB al mese prima di versioni, allegati e backup. Misurare dimensioni medie e percentili prima di acquistare spazio. Nessuna cancellazione automatica di comunicazioni, documenti o audit proposta.

## 6. Scenari di capacità calcolati prima della rimozione di V e S

Base alle 09:12:18, root da 39.973.924.864 byte, usati 25.843.564.544, disponibili 12.446.167.040, differenza riservata 1.684.193.280. Inode 18,10%. Percentuale utile calcolata come usati diviso usati più disponibili, prima dell'arrotondamento di df. GB decimali, GiB binari. I blocchi dei volumi e dei file sono disgiunti. Le quote uniche Docker sono stime, mai sommate alle dimensioni totali delle immagini.

| Categoria | Recupero potenziale GB | Condizione |
|---|---:|---|
| Sei volumi vuoti | 1,240 | Conferma dismissione e nuovo controllo riferimenti |
| Quattro benchmark sintetici | 1,360 | Conferma riproducibilità e autorizzazione sugli ID |
| Due inizializzazioni | 0,113 | Solo dopo attribuzione dei record |
| Due restore reali | 0 | Conservare 1,726 GB |
| Sei giornalieri precedenti | 1,161 | Prova di recupero esterno di ciascuno |
| Sedici custom storici | 3,000 | Stessa condizione e assenza di obblighi di conservazione locali |
| Due immagini precedenti | ~2,516 | Fine rollback e verifica di quota unica ancora presente |
| Cache, log, DB e altri file | 0 a budget | Nessun guadagno strutturale già provato. Rotazione preventiva |

| Situazione ipotetica | Recupero GB | Disponibili GB | Disponibili GiB | Usati GB | Occupazione utile |
|---|---|---|---|---|---|
| Misura | 0,000 | 12,446 | 11,591 | 25,844 | 67,49% |
| Solo V | 1,240 | 13,686 | 12,746 | 24,603 | 64,26% |
| V + S | 2,600 | 15,047 | 14,013 | 23,243 | 60,70% |
| V + S + B | 2,713 | 15,159 | 14,118 | 23,130 | 60,41% |
| Solo retention dopo verifica esterna | 4,162 | 16,608 | 15,467 | 21,682 | 56,63% |
| V + S + B e retention | 6,875 | 19,321 | 17,994 | 18,969 | 49,54% |
| Anche due vecchie immagini, stima | 9,391 | 21,837 | 20,337 | 16,453 | 42,97% |

**Consuntivo prima della protezione delle immagini.** Il recupero V + S è già realizzato. La disponibilità finale di 15,044 GB lascia circa 344 MB sopra il minimo. I valori in tabella sono scenari storici. Rivalutare spazio e crescita prima di preparare un nuovo set di backup e dopo ogni fase.

## 7. Rilascio

Autorizzati commit, push e deploy su Main tramite GitHub Actions con MIGRATE=false. Applicare solo la revisione 20261219_01_member_status_text e controllare il canary. Il flag logging.enabled è attivo per i servizi applicativi. I flag db-logging.enabled ed evolution-logging.enabled restano assenti. Non ricreare il database condiviso o Evolution.
