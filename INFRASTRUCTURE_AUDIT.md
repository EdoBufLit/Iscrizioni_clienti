# ASSO.N.A.M. | Audit infrastrutturale dopo la Release 3

**19 dicembre 2026 · rilevamenti SSH 04:05–04:14 e 08:36–08:38 UTC · Main 1f337b0**
[Azioni e rollback](INFRASTRUCTURE_ACTION_PLAN.md) · [Colonne](#a-registro-delle-colonne) · [Vincoli](#b-registro-strutturale) · [Tabelle e indici](#c-spazio-e-statistiche-per-relazione)

## 1. Sintesi per la decisione

**Servizi disponibili, tre rischi da affrontare prima della prossima release importante.** La priorità è rendere verificabile il recupero fuori host, provare la compatibilità dello stato socio su PostgreSQL vuoto e chiarire la copertura WhatsApp. Non emerge un motivo per acquistare subito altro disco primario.

| Riscontro verificato | Conseguenza | Decisione proposta |
|---|---|---|
| 68% root, 12,447 GB liberi, 19% inode | Circa 960 MB prima del 70% reale sullo spazio utilizzabile. Un altro deploy simile può avvicinare l’80% | Mancano 2,253 GB rispetto alla soglia pre-deploy di 14,7 GB del runbook. Allarme al 70% |
| 6,223 GB tra due directory di backup sullo stesso disco | Guasto dell’host potenzialmente comune a originali e copie. Copertura esterna ignota | Verificare copia cifrata indipendente e ripristino comprensivo di file e sessioni |
| Tutti i 9.317 stati socio incompatibili con i letterali ENUM di una nuova installazione | Pericolo concreto nei caricamenti dati e nelle scritture su schema pulito | Prima prova su clone e CI, nessun cast live |
| 45 ID distinti in errori di decifratura, 8 con fromMe falso | Possibili lacune in ricezione. Nessuna evidenza di fermo globale | Osservazione mirata, verifica delle istanze e prova sintetica segregata |
| 14 cluster anonimi scollegati, 4,440 GB allocati | Recuperabilità possibile, unicità dei dati indeterminata | Conservare tutti. Nessuna copia o cancellazione in questa sessione |

**Recupero stabile garantito oggi pari a 0 byte.** Il solo piccolo intervento reversibile valutabile è la cache binaria APT, circa 119 MB e già rigenerata. Dopo verifica esterna, ridurre gli archivi locali potrebbe liberare 4,16 GB, prima di considerare immagini o volumi.

### Perimetro e metodo

- Registro finale di RELEASE_3_READINESS.md (righe 259–277), tasks/handoff.md precedente al deploy, FINAL_ARCHITECTURE_AUDIT.md, OPTIMIZATION_PROGRESS.md e AGENTS.md letti nelle parti pertinenti. **docs/ARCHITECTURE.md assente** dal checkout e dai file tracciati. Usati codice, Dockerfile, Compose, workflow e script correnti. Il registro finale supera l’handoff per le operazioni effettivamente svolte.
- Produzione verificata con SSH senza scritture operative. Cataloghi e conteggi sotto default_transaction_read_only, timeout delle query 12 s e attesa lock 1,5 s. Nessuna estrazione di righe di business nel report. Correlazioni di identificativi solo in memoria sull’host, esposte come conteggi. Letture distinte, possibili variazioni tra campioni. I controlli stessi possono incrementare le statistiche. Nessuna prova di invio, pairing, avvio dei volumi, modifica del servizio o pulizia.
- Profilo iniziale e riscontro dopo circa 4 ore e mezza. I dati del 15 e del pre-release sono documentali. Nelle sezioni seguenti i conteggi sono osservazioni salvo indicazione, le cause sono ipotesi e le stime non sono impegni di recupero.
- SHA verificato sul server. Upgrade alle 03:55:41 UTC e canary alle 04:01:14 secondo registro. Host acceso da 266 giorni, 12.812 MiB RAM disponibili su 15.613 al primo controllo, swap assente. Docker 29.2.0, dieci container in esecuzione, nove healthy e DB senza healthcheck Docker ma interrogabile, zero restart dei container attuali. Nessun traceback, critical o out of memory nella finestra di 25 minuti controllata alle 04:13. Quattro 502 su health durante la sostituzione web secondo registro. Nessuna nuova prova autenticata live.

## 2. PostgreSQL e compatibilità

### Riproduzione e differenze verificate

PostgreSQL 16.12 live, Etc/UTC. Con scripts/test_env.py verificato prima il cluster embedded preesistente, lasciato intatto. Per il riferimento usate le funzioni del medesimo script in directory temporanea autorizzata, porta loopback distinta, APP_ENV=test e stock_tests vuoto. PostgreSQL embedded 16.2, **zero tabelle → 123 upgrade Alembic → 20261207_01_manual_bool**, identico head live. Due esecuzioni temporanee concluse e rimosse, la seconda per ricostruire gli allegati dopo il cambio di sessione strumenti. La minor locale differisce, per il collaudo definitivo usare anche 16.12. Nessun reset del DB persistente, import di dati o test di scrittura live. Modelli importati come in alembic/env.py, confronto delle 1.171 colonne mappate su 86 tabelle e dei riferimenti. Nessuna equivalenza implicita dalla sola revisione.

| Verifica | Produzione rispetto al pulito | Interpretazione |
|---|---|---|
| Colonne | Stessi nomi, **157 tipi applicativi** diversi. 184 colonne fisiche diverse per almeno un attributo, inclusa alembic_version | 64 TEXT contro VARCHAR, 48 BIGINT contro INTEGER, 40 timestamp con fuso contro senza, 3 TEXT contro ENUM, 2 JSONB contro JSON. La versione tecnica aggiunge TEXT contro VARCHAR(32) |
| Limiti | 62 dei 64 VARCHAR senza limite. members.payment_method 16 e affiliation_applications.idempotency_key 64 | Zero violazioni correnti di questi limiti o del dominio CASH/BONIFICO. Nessuna differenza NUMERIC o di precisione fra i due DB |
| Nullabilità | 30 colonne live nullable contro NOT NULL. **Zero NULL** nei 30 controlli | Inclusi members.is_manual, admin_users.is_active, integration_api_keys.is_active e organizations.wallet_is_test_prefix |
| Default | 22 assenti live, 2 ulteriori espressioni con solo cast diverso | **Zero scarti booleani**. 63 colonne, 20 true, 41 false, 2 senza default su entrambi. is_manual false dopo il rilascio |
| PK, UNIQUE, CHECK | 87/87 PK incl. Alembic, 35/48 UNIQUE, 19/20 CHECK | Le 13 UNIQUE mancanti hanno indice univoco corrispondente. Manca ck_members_payment_method |
| FK | 175/175 vincoli fisici, 174/175 relazioni distinte | Due relazioni mancanti, una aggiuntiva e una doppia definizione live. Tutte validate |
| Indici | 525/524, tutti live validi e pronti | 42 abbinamenti con nome diverso, 19 sole copie live e 18 sole copie pulite prima di normalizzare il cast su email. Alcune sono copie equivalenti di indici già presenti |
| Sequenze e trigger | 76/76 sequenze, 13 più ampie live. Zero trigger utente su entrambi | Nessuna differenza di proprietà, identità o colonne generate. Trigger interni FK esclusi. Massimo last_value osservato 24.558, nessuna sequenza oltre int32 |

**Rettifica della baseline.** Anche i file pre-release locali fresh-cols.txt e prod-cols.txt di .test-env mostrano 22 differenze di presenza generica del default. Sono 20 now(), organizations.country con Italy e whatsapp_sessions.data con oggetto vuoto JSONB. I due cast equivalenti riguardano ingest_rate_limits.request_count e members.signup_source. Il dato storico etichettato come booleano era impreciso. Non c’è evidenza che l’ultima migrazione abbia corretto 22 booleani. I valori applicativi dei 22 campi sono presenti nell’ORM. Un inserimento SQL che li omette può fallire su NOT NULL o produrre NULL.

**Integrità.** Anti-join con conteggi e chiave figlia non nulla in snapshot ripetibile su tutte le 175 FK semplici e sui due percorsi mancanti. Zero orfani, incluso members.org_id. Anche le due relazioni presenti solo nei modelli, verificate a parte, danno zero. I conteggi non dimostrano correttezza semantica del tenant. Gli scarti strutturali richiedono queste decisioni.

- members.decision_by_admin_id e organizations.created_by_admin_id verso admin_users.id sono in ORM e schema pulito. Confermare la regola di cancellazione NO ACTION e verificare l’intero ciclo di vita amministratore prima di aggiungerle.
- operation_logs.actor_member_id → members.id esiste live e nel modello. Protegge lo storico e può bloccare la cancellazione di un socio. Riprodurre la protezione nei nuovi ambienti dopo test di anonimizzazione. numbering_scopes.owner_org_id → organizations.id è duplicata con due nomi, entrambe valide. Possibile costo di verifica doppio, beneficio di rimozione minimo.
- whatsapp_messages.fallback_email_outbox_id → email_outbox.id e referrals.wheel_spun_by_org_admin_id → admin_users.id sono dichiarate nell’ORM e assenti in entrambi i database. Verificare in particolare la dipendenza dalla retention della posta. 178 FK mappate. Nessuna aggiunta indiscriminata.
- **Stato socio.** dc0dd11f634f_initial_baseline.py limita memberstatus a PENDING_VERIFICATION, PENDING_DOCS, PENDING_CARDS e ACTIVE. app/models_types.py, SafeMemberStatusType, scrive stringhe minuscole e normalizza in lettura. 9.317 valori minuscoli, 9.121 active. Soltanto 9.315 corrisponderebbero anche dopo maiuscolizzazione, due sono expired o rejected. I tre tipi ENUM sono assenti live. adminrole (SUPER_ADMIN, ORG_ADMIN) e tokentype (SIGNUP_CONTINUE, LOGIN_MAGIC_LINK, PASSWORD_RESET, REGISTRATION_CONTINUATION) non hanno valori live fuori elenco. Un restore completo del vecchio schema conserva TEXT e può riuscire dove un caricamento solo dati sul nuovo fallirebbe. Il rischio di scrittura è dedotto dal contratto, non è stato provocato su produzione.
- Il confronto ORM/pulito normalizzato individua 19 colonne con tipo o nullabilità differente. Tra queste 10 JSONB mappati come JSON fisico, email_campaigns.recipient_mode senza limite e obbligatorio per ORM contro VARCHAR(40) nullable (zero NULL e zero oltre limite), due created_at nullable in ORM ma obbligatori nel pulito e attributi Wallet TEXT. Verificare operatori JSONB, insert senza default, serializzazione e timezone anche dove i due DB concordano.

### Profili di rischio per le appendici A e B

L’origine indicata è plausibile. Nomi sqlite_autoindex e idx_17…, insieme al percorso pgloader storico, sostengono l’ipotesi di una conversione SQLite e di DDL successivi eterogenei. Non è disponibile la cronologia DDL per singola colonna. Le sigle in appendice rinviano a tutte le valutazioni applicabili alla singola riga. AX indica ACCESS EXCLUSIVE, con possibile blocco anche delle letture. Per le modalità di lock vedere [ALTER TABLE PostgreSQL 16](https://www.postgresql.org/docs/16/sql-altertable.html).

| Profilo e possibile origine | Compatibilità e rischio oggi → futuro | Intervento, complessità, lock e dati |
|---|---|---|
| T · affinità testo da import | Alta, basso → basso salvo DDL che confronta il nome | Nessuna conversione. Bassa logica, AX e possibile ricostruzione indici inutili |
| L · limite perso in import | Dati nei limiti, basso → medio per nuovi valori | Controllo applicativo e CHECK prima di cambiare. Media, AX e scansione o riscrittura. Vietare troncamenti |
| B · interi e serial più ampi | Compatibile, nessun fuori range, basso → alto se ridotto | Preferire mantenere ampiezza, coordinare PK/FK e sequenze. Alta, AX, rebuild, WAL, downtime e overflow |
| Z · import con fuso | Medio già oggi per confronti Python aware/naive → alto per scadenze e consensi | Definire istante UTC, test round trip, ora legale e token. Alta, colonna parallela o AX e possibile riscrittura. Conversione implicita può spostare l’ora |
| E · ENUM serializzato testo | Valori attuali ammessi, basso → medio per nuovi valori e operatori tipizzati | Verificare scritture, preferire validazione esplicita. Media/alta, cast AX e rischio rigetto |
| S · modello evoluto rispetto alla baseline | Funziona su TEXT, alta incompatibilità su schema nuovo | Priorità alta sul pulito. Mantenere dominio testuale e sei stati. Alta, possibile AX e riscrittura solo dove esiste ENUM, nessun cast live |
| J · JSONB da DDL successivo | Medio per operatori, ordine, chiavi duplicate e numeri fuori range | Conservare JSONB funzionante. Provare la semantica sui due formati. Alta, conversione AX con TOAST/WAL e possibile perdita della rappresentazione |
| N · NOT NULL perso o modello permissivo | Zero NULL ora, medio → alto su nuovi insert | Vincolo graduale dopo controllo client. Media, scansione di validazione, AX breve finale se prova valida, rischio rifiuto scritture |
| D · default solo applicativo o migrazione disomogenea | Basso via ORM, medio/alto via SQL diretto | Se necessario esplicitare il server default, UTC coerente. Bassa, AX breve, non aggiorna righe esistenti |
| C · cast dovuto al tipo | Valore equivalente, basso → basso, attenzione ai piani per lower(email) | Nessuna correzione cosmetica. Bassa, evitare lock o rebuild |
| O · divergenza del modello | Medio → alto per vincoli, dimensioni e operatori, basso per testo libero | Prima correggere contratto e test. Bassa senza DDL, altrimenti valgono L/N/J/S/T con relativi rischi |
| R · nome generato diverso | Alta, basso → medio se migrazione usa nomi fissi | Introspezione prima di DDL. Nessun rename ora, lock su oggetto e rischio script rotti |
| F · migrazione selettiva o import | Oggi zero orfani, medio → alto per nuovi orfani o cancellazioni bloccate | Media, NOT VALID prende SHARE ROW EXCLUSIVE sulle due tabelle e può bloccare scritture. Validare separatamente, nessun fermo previsto se lock breve |
| F2 · doppia aggiunta | Compatibile, basso → basso | Nessuna urgenza. Rimozione richiede verifica dipendenze e lock DDL |
| U · indice invece del vincolo | Unicità presente, basso → medio con ON CONFLICT ON CONSTRAINT o migrazioni per nome | Non duplicare. Eventuale riuso di indice idoneo, media, AX breve e rischio rinomina o dipendenze |
| K · CHECK saltato | Dati conformi, medio → alto per valori futuri | Media, aggiunta CHECK NOT VALID con AX breve e convalida separata dopo prova delle scritture |
| I · indici da percorsi DDL diversi | Funzioni disponibili, basso → medio per piani e costo scritture | Nessuna creazione/rimozione sulla sola statistica. Media, DDL concorrente comunque usa I/O, spazio e attese |


## 3. Volumi Docker e provenienza

**Verificato.** Sedici volumi. app_pgdata (25 febbraio, app-db-1, circa 667 MB inclusi WAL) e app_evolution_instances (18 marzo, app-evolution-api-1, 16 KiB, nessun file regolare osservato) sono **ATTIVO O NECESSARIO**, progetto app. Tutti gli altri hanno solo etichetta anonima, nessun progetto Compose dichiarato, zero riferimenti anche includendo container fermi, PG_VERSION 16, quattro directory numeriche sotto base e postmaster.pid presente. Questo file può essere residuo di arresto non pulito. Nessun avvio, mount o copia. Misurati blocchi allocati con du e somma delle lunghezze dei file regolari, rispettivamente **4.439.588.864** e **4.438.635.924 byte**. Differenze possibili per file sparsi e blocchi di directory.

Tutti gli orari della tabella sono **15 dicembre 2026 UTC**. Fine è il massimo mtime dei file regolari, non un’ultima transazione certificata. Il numero di riga identifica il confronto con un’altra prova. L’ultima colonna è una classificazione prudenziale. Per ciascuno, container storico e progetto non ricostruibili, dati potenzialmente unici, conservazione obbligata fino a prova contraria.

| N | ID completo | Creazione | Fine | Byte allocati | Byte logici | File | Ipotesi | Classe |
|---|---|---|---|---|---|---|---|---|
| 1 | `7900ec976d48105bedbc9afe9d09606068d53200d7767c5555e2edba8f835a5c` | 17:02:06 | 17:02:09 | 42409984 | 47762166 | 1269 | inizializzazione di 3 s presso primo dump | NON IDENTIFICATO |
| 2 | `788d6e7696479b9d4293599a2cd3b71c32667ef4f1265e45bb1a3bf025f0ad1d` | 17:02:49 | 17:03:18 | 863195136 | 862954750 | 2174 | restore presso primo dump | STORICO DA CONSERVARE |
| 3 | `174d73beb37ed318af70841d70d1501295b91d9685958e8c327fc965c838576f` | 17:04:52 | 17:07:59 | 293675008 | 292601606 | 36284 | test intensivo, 36.284 file | POTENZIALMENTE RIDONDANTE |
| 4 | `cc080e0534ad5eb7b8d4d15f7f18293e34e9c5d45cf5ec1e00233ae2be91aba4` | 19:27:02 | 19:27:08 | 48209920 | 48024310 | 1334 | avvio breve, seconda serie | NON IDENTIFICATO |
| 5 | `6c61c823ee4288515a41773b51dd0ed7f76641c540a5e1e9eb2d2fb26ce8f23e` | 19:27:58 | 19:28:17 | 56393728 | 56183542 | 2128 | test, stesso profilo del 6 | POTENZIALMENTE RIDONDANTE |
| 6 | `228cbc1e506b7ac96331811368ff6bfefc421e57a0757ea8f08d3e1e62891e4a` | 19:28:45 | 19:29:02 | 56393728 | 56183542 | 2128 | test, stesso profilo del 5 | POTENZIALMENTE RIDONDANTE |
| 7 | `2106e73c728f0130c8272077e90b3c24fff946c43ad4fa2d22256e1b2ae2571c` | 19:29:36 | 19:30:39 | 330547200 | 330342634 | 2148 | test, stesso profilo dell’8 | POTENZIALMENTE RIDONDANTE |
| 8 | `511e862a26d23cb49c0a51cdfcdc109ec5600362b6eda39e98fbe5a5d7f5290c` | 19:31:05 | 19:32:06 | 330547200 | 330342634 | 2148 | test, stesso profilo del 7 | POTENZIALMENTE RIDONDANTE |
| 9 | `105a6677978ba2970a524a52aa7078ad6b2d69cc02b8e27ae87c713064717d1a` | 19:33:17 | 19:34:22 | 349483008 | 349274346 | 2153 | prova di circa 65 s | POTENZIALMENTE RIDONDANTE |
| 10 | `19991c1e9d7b5ffc5378574eee1b7115f901d49f0450b083a5e4def7505e294b` | 19:37:42 | 19:38:45 | 349679616 | 349465334 | 2155 | prova simile al 9 | POTENZIALMENTE RIDONDANTE |
| 11 | `067b0b79632a60d9120ee736684cc094c901a33fc66172b89ff0e4f7226fc083` | 19:47:20 | 19:50:24 | 292986880 | 291913478 | 36284 | test intensivo, 36.284 file | POTENZIALMENTE RIDONDANTE |
| 12 | `745eeda66d26a8c4f458464e3fb3e50a0f8bebf54c627f4741447ebf8c3a125a` | 20:48:46 | 20:52:19 | 271585280 | 270497018 | 36284 | test intensivo, 36.284 file | POTENZIALMENTE RIDONDANTE |
| 13 | `35f07332d6817aabe362608d42960b764456644b84fd97aee64e56c5adfd3d50` | 21:42:18 | 21:46:21 | 291246080 | 290103046 | 36284 | test intensivo, 36.284 file | POTENZIALMENTE RIDONDANTE |
| 14 | `7a520b30a4f50287b3525c3f4352eceb22e77a045869cdf6e065002eba3401f3` | 22:14:37 | 22:15:06 | 863236096 | 862987518 | 2175 | restore 2 s dopo secondo dump | STORICO DA CONSERVARE |

**Ricostruzione.** I dump del 15 alle 17:01:20 e 22:14:35 e le prove documentate nei report di rilascio delle fasi 1–2 e 3–4 coincidono con i gruppi 1–2 e 14. I due cluster grandi hanno 2.174/2.175 file e circa 863 MB ciascuno, coerenti con ripristini completi. I quattro gruppi da 36.284 file durano 187–243 s, compatibili con suite PostgreSQL ripetute (una prova storica durò 188,79 s). Gli altri gruppi hanno dimensioni e durate compatibili con inizializzazioni, prove parziali e tentativi ravvicinati. Un’installazione autonoma precedente è meno plausibile per tutti, senza poterla escludere. Né byte uguali né numero di file provano identità. Il buffer docker events conserva solo 256 eventi recenti e nel journal Docker dell’intervallo non compaiono ID dei volumi o riferimenti PostgreSQL utili.

**Meccanismo plausibile e prevenzione.** L’immagine installata postgres:16 dichiara VOLUME /var/lib/postgresql/data. Un run senza destinazione esplicita può creare uno spazio anonimo che sopravvive al container. [Ciclo di vita dei volumi Docker](https://docs.docker.com/engine/storage/volumes/). Nessun nuovo volume superstite dopo il 15, anche dopo restore e deploy del 19. Non è possibile escludere creazioni e rimozioni transitorie.

- docker-compose.yml usa pgdata, docker-compose.test.yml usa assonam_test_pgdata, override Evolution usa evolution_instances. Dockerfile runtime, video ed Evolution non introducono un PGDATA. Il workflow deploy-hetzner usa postgres:16 sul runner Ubuntu gestito. Il runner non è il daemon Hetzner.
- scripts/deploy_remote.sh esegue pgloader opzionale e migrate/web temporanei, nessun nuovo server PostgreSQL individuato. Il cron usa compose exec sul DB esistente. scripts/test_env.py usa embedded o volume nominato. Il restore del 19 documenta tmpfs sul percorso esatto, rete disabilitata e rimozione automatica del container. Rendere questo schema obbligatorio per i test temporanei con controllo prima/dopo.
- **Nessun candidato alla rimozione previa verifica già qualificato.** I 10 potenzialmente ridondanti sommano 2,623 GB. La soglia teorica di 4,440 GB richiederebbe dimostrare la ridondanza anche dei due restore e dei due ignoti. Per procedura e spazio di copia vedere il piano. Autorizzazione separata prima di qualsiasi copia di originale.

## 4. Evolution Lite e WhatsApp

**Diagnosi.** Gli errori sono ricorrenti e antecedenti al deploy. La connessione principale mostrava traffico entrante fino alla sera precedente. Non è dimostrata continuità end-to-end dopo il deploy. Gli errori interessano soprattutto eventi marcati come propri, ma anche eventi di terzi e gruppi. Non classificarli come semplice rumore. Nessun riscontro sufficiente per attribuire invii falliti alla Release 3 o quantificare messaggi persi.

### Installazione e stato persistente

- Immagine GHCR assonam-evolution-api-lite tag 7fdd7c4…, ID c0c62faf1cdc invariato. Avvio 16/12 11:51:38 UTC, healthy, zero restart. Package in esecuzione 2.2.1, baileys 6.7.9, libsignal 2.0.1 e Prisma Client 6.2.1. Dockerfile locale Node 20 Alpine, default sorgente d6131d7 e patch interne per fetch, chat e inizializzazione Baileys. Il default del Dockerfile non certifica il commit incorporato. Non è una build standard intercambiabile.
- Il [repository ufficiale Lite](https://github.com/evolution-foundation/evolution-api-lite) risulta archiviato dal 6 maggio 2026. Consultati [changelog Lite](https://github.com/evolution-foundation/evolution-api-lite/blob/main/CHANGELOG.md) e [issue 1182 del progetto principale 2.2.1](https://github.com/evolution-foundation/evolution-api/issues/1182). L’issue documenta sintomi analoghi, senza provare la stessa causa nel fork. Nessuna correzione certificata per questa build ricavata da issue o documentazione. La pagina del commit puntuale e la guida webhook v2 non erano consultabili. Priorità alla prova di compatibilità con una linea mantenuta.
- PostgreSQL Evolution 49.347.607 byte, 31 tabelle, 49/49 migrazioni Prisma terminate, zero rollback, 65 indici pronti e validi, nessun vincolo non convalidato. Tre record Session con campo credenziali valorizzato. Montaggio persistente /evolution/instances privo di file regolari, configurazione montata read-only. Il DB è essenziale per il recupero. Non provata la sufficienza del solo DB per riprendere la sessione.
- Tre istanze WHATSAPP-BAILEYS. L’incrocio per nome in memoria mostra una open ↔ connected, una connecting ↔ qr_required, una connecting senza corrispondenza nell’app. Due aggiornamenti connecting fermi al 16. Ultimo aggiornamento open alle 01:12 UTC del 19. Ultimo healthcheck registrato nell’app per la connected a luglio. La telemetria applicativa non basta a confermare lo stato corrente. Identificare titolarità e necessità prima di qualsiasi intervento.
- Tre webhook abilitati. Open e una connecting con cinque eventi (connessione, QR, upsert, update e invio), l’altra con soli connessione e QR. Base64 e suddivisione per evento disattivati. Sincronizzazione storica, always-online, lettura automatica e ignora-gruppi falsi sulle tre impostazioni. Nessuna integrazione abilitata nelle tabelle Pusher, Proxy, Chatwoot, RabbitMQ, SQS, Websocket, Typebot, Dify e OpenaiBot. I flag file disattivano salvataggio contatti, chat e storico. Nessuna verifica esterna di destinazioni o credenziali.

### Finestre e impatto

Richieste 168 ore di log, disponibili soltanto quelle del container dal 16. Conteggio di **righe**, non ricorrenze della parola nella stessa riga. PreKeyError e failed to decrypt si sovrappongono. Retry è una corrispondenza testuale, non un numero di reinvii. Eventi applicativi per data UTC.

| Dicembre | PreKeyError | Decrypt | Retry | Webhook processed | Connection update | QR aggiornati | Upsert / update | Inbound app |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 12 | n.d. | n.d. | n.d. | 38 | 38 | 0 | 0 / 0 | 0 |
| 13 | n.d. | n.d. | n.d. | 75 | 50 | 0 | 13 / 12 | 12 |
| 14 | n.d. | n.d. | n.d. | 63 | 58 | 0 | 3 / 2 | 3 |
| 15 | n.d. | n.d. | n.d. | 53 | 50 | 0 | 2 / 1 | 1 |
| 16, log parziale | 3 | 3 | 6 | 148 | 80 | 62 | 3 / 3 | 3 |
| 17 | 24 | 25 | 30 | 56 | 46 | 0 | 6 / 4 | 6 |
| 18 | 17 | 17 | 30 | 48 | 26 | 0 | 11 / 11 | 11 |
| 19 fino alle 08:36 | 1 | 1 | 2 | 2 | 2 | 0 | 0 / 0 | 0 |

- 45 righe PreKeyError/Invalid PreKey ID su 46 errori di decifratura, picco 12 righe nell’ora delle 12 UTC del 17. Un P2002 il 18, nessun nesso dimostrato. Zero righe corrispondenti a bad MAC, timeout, ECONN, logged out, connection closed o reconnect. Gli aggiornamenti di stato non equivalgono a riconnessioni. Il 16 concentra i 62 aggiornamenti QR, nello stesso giorno di avvio, senza causalità provata. Errori già presenti il 16–18 e uno alle 07 UTC del 19, fuori dalla finestra del deploy. Il dato storico 17 in 24 ore è compatibile con le 17 righe del 18.
- **Correlazione senza contenuti.** 46 righe, 45 ID distinti. Di questi 37 fromMe e 8 non propri. Due righe di gruppo. Nessuna corrispondenza per gli ID in Message o whatsapp_messages tramite confronto effimero sul server. Controllo positivo dal 12 dicembre, 36/36 ID recenti dell’app presenti fra i 38 di Evolution. L’assenza può dipendere anche da eventi non persistibili, dispositivi collegati, filtri o identità diverse. Nessuna prova che 45 messaggi utente siano persi, né che tutti siano stati recuperati.
- Ultime 24 ore al secondo rilievo, 29 webhook processed. Dal 12 tutti processed, massimo un tentativo e zero errori registrati. Storico 70.586 processed e 13.360 skipped con ultimo scarto il 7 luglio. Nessun webhook registrato dopo le 03:55:41 del 19 fino alle 08:36. Un errore a monte può impedire il webhook. Dati di recapito HTTP precedenti al redeploy non disponibili integralmente.
- Nessun outbound applicativo recente dal 7 dicembre. Storico 4.782 sent, 1.468 read, 11 failed (ultimo 4 giugno), nessuno con più di un tentativo registrato. Inbound 4.411 sent, 261 read, 1.540 failed (ultimo 9 agosto). Anche 332 inbound sent/read hanno failed_at, quindi timestamp e stato finale non sono intercambiabili. Evolution conserva 24 PENDING fino a maggio e 371 ERROR fino ad agosto. Un invio affiliati accepted a novembre, un tentativo. Zero dedupe_key ripetute fra chiavi valorizzate per messaggi ed eventi. Due occorrenze eccedenti di stessa coppia connessione/ID esterno su quattro righe outbound sent tra marzo e maggio. Possibile duplicazione storica di registrazione, non prova di doppio recapito.
- **Ipotesi** da separare con telemetria: sincronizzazione multi-dispositivo e stato persistito, notifiche ripetute di istanze incomplete, incompatibilità della versione con il protocollo corrente. Non c’è base per resettare sessioni, ripetere invii o effettuare upgrade diretto.


## 5. Spazio fisico e log

**Fotografie ext4 /dev/sda1**. GB = 10⁹ byte, GiB = 2³⁰, MiB = 2²⁰. Capacità 39.973.924.864 byte (37,229 GiB). Al secondo campione 25.842.589.696 usati, **12.447.141.888 disponibili** e 1.684.193.280 di differenza non compresi nel disponibile ordinario. La percentuale df usa usato / (usato + disponibile) arrotondata per eccesso. EFI separata a 1% al primo rilievo.

| Momento UTC | Disponibili GB | GiB | df | Inode |
|---|---:|---:|---:|---:|
| Prima del deploy, storico | 15,850 | 14,762 | 59% | 16% |
| Dopo APT, storico | 16,002 | 14,903 | 59% | 16% |
| Dopo archivi, storico | 14,911 | 13,887 | 62% | n.d. |
| 04:05 live | 12,583 | 11,719 | 68% | 439.320 / 2.427.136 |
| 08:36 live | 12,447 | 11,592 | 68% | 439.323 / 2.427.136 |

Dopo la preparazione degli archivi il delta fino alle 04:05 è 2,328 GB. La coesistenza di due generazioni d’immagini è la principale spiegazione compatibile con le misure. Tra i due rilievi live si perdono 136 MB, di cui circa 119 MB spiegabili con cache APT ricostruita. Evitare estrapolazioni lineari da questa finestra.

### Ripartizione senza sommare viste logiche e fisiche

Valori du -x in blocchi allocati, secondo rilievo con dettagli invariati o piccoli del primo. Le quattro colonne di destinazione sono in GiB. “Da tenere” è il residuo prudenziale nello scenario massimo, non una prova che ogni byte sia necessario. Le quote condizionate sono protette oggi. Per le immagini la quota è indicativa, non un limite fisico garantito. Righe piccole arrotondate a zero.

| Categoria | GB | GiB | Da tenere | Rischio minimo | Previa verifica | Strutturale | Motivo |
|---|---|---|---|---|---|---|---|
| containerd | 6,9091 | 6,4346 | 4,0913 | 0,0000 | 2,3433 | 0,0000 | Stima da quote uniche delle due immagini precedenti. Delta reale da misurare |
| Volumi anonimi | 4,4396 | 4,1347 | 0,0000 | 0,0000 | 4,1347 | 0,0000 | Intero massimo condizionato. Oggi conservare tutto |
| app_pgdata | 0,6667 | 0,6209 | 0,6209 | 0,0000 | 0,0000 | 0,0000 | Include WAL, DB e cataloghi |
| app_evolution_instances | 0,0000 | 0,0000 | 0,0000 | 0,0000 | 0,0000 | 0,0000 | Montaggio attivo |
| Docker containers | 0,0447 | 0,0417 | 0,0417 | 0,0000 | 0,0000 | 0,0000 | Log e metadati attivi |
| Docker residuo | 0,1390 | 0,1295 | 0,1295 | 0,0000 | 0,0000 | 0,0000 | BuildKit, metadati volumi e rete |
| Upload | 4,4365 | 4,1318 | 4,1318 | 0,0000 | 0,0000 | 0,0000 | Documenti in uso, nessun risparmio attribuito a migrazione storage |
| Video | 0,0052 | 0,0048 | 0,0048 | 0,0000 | 0,0000 | 0,0000 | Due file MP4 |
| App restante | 0,1945 | 0,1811 | 0,1811 | 0,0000 | 0,0000 | 0,0000 | Git, codice e altri dati |
| Backup applicativi escluso rollback | 3,5889 | 3,3424 | 0,5480 | 0,0000 | 0,0000 | 2,7944 | Esternalizzare 16 vecchi dump mantenendo gli ultimi due del 15 e il set del 19 |
| Rollback gzip | 0,8919 | 0,8307 | 0,8307 | 0,0000 | 0,0000 | 0,0000 | Protezione release |
| Backup giornalieri e script | 1,7422 | 1,6226 | 0,5410 | 0,0000 | 0,0000 | 1,0815 | Scenario tre giornalieri locali dopo verifica remota |
| /var/log | 0,6146 | 0,5724 | 0,5724 | 0,0000 | 0,0000 | 0,0000 | Inclusi journal e sicurezza |
| APT cache | 0,1194 | 0,1112 | 0,0000 | 0,1112 | 0,0000 | 0,0000 | Solo i due .bin ricostruibili, non stabile |
| APT liste | 0,2157 | 0,2009 | 0,2009 | 0,0000 | 0,0000 | 0,0000 | Mantenere indici |
| /tmp e /var/tmp | 0,0004 | 0,0004 | 0,0004 | 0,0000 | 0,0000 | 0,0000 | Nessun file accertato abbandonato |
| deploy-backups | 0,0065 | 0,0060 | 0,0060 | 0,0000 | 0,0000 | 0,0000 | Preservare durante verifica configurazioni |
| Resto e quadratura | 1,8275 | 1,7020 | 1,7020 | 0,0000 | 0,0000 | 0,0000 | Sistema, altri percorsi, differenza df/du e sfasamenti temporali |
| Totale | 25,8426 | 24,0678 | 13,6027 | 0,1112 | 6,4780 | 3,8759 | Scenario massimo, non disponibilità certa |

- Directory di controllo, **non additive**: /var 13,203 GB, /opt 10,859 GB, /usr 1,575 GB, /boot 122 MB, /home 11,6 MB. du root 25.777.958.912, circa 65 MB meno di df. Un file regolare cancellato ma aperto, 4 KiB al primo campione. Nessun recupero tramite riavvio giustificato. Nessun grande albero di vecchie release separato rilevato. Due alberi deploy-backups da 16 e 4 file.
- Docker 5,290 GB fisici, volumi compresi. containerd 6,909 GB distinti, inclusi snapshot overlay 5,201 GB, content 1,676 GB e metadati 31,9 MB. Docker riporta 37,81 MB scrivibili e cache build 0, sebbene la directory BuildKit occupi 139 MB. Non sommare questi dati al totale. Nessun container fermo.
- Sei immagini, quattro attive, dimensione aggregata Docker 6,857 GB. **Ignorare i 4,341 GB marcati recuperabili come previsione**. Le immagini correnti video 347b646690e6 (2,31 GB, 218,8 MB condivisi), runtime aa660216eaba (567 MB, 141,5 MB condivisi), Evolution c0c62faf1cdc (901 MB) e postgres 23af655ba1dd (641 MB) sono in uso. Precedenti video 90fe9b23df78 e runtime 4ddc24e5659d hanno rispettivamente 2,091 GB e 425,1 MB unici dichiarati. Non sommare i layer condivisi, non liberare prima di rollback validato. Il cron delle 03:30 locali con filtro 72 h può farle sparire senza un intervento manuale.
- App 4,636 GB inclusi Git 159,6 MB e dati 4,442 GB. Upload 2.203 file, 1.189 JPG, 483 JPEG, 451 PDF (576,3 MB), 78 PNG e 2 altri. Due MP4 separati. Metadati DB documenti soci 2.108 / 4.321.074.402 byte, affiliazione 54 / 50.466.715, condivisi 5 / 9.292.404, contabili 4 / 9.396.774. Percorsi, versioni e categorie possono sovrapporsi. Nessuna deduzione di file orfani per sottrazione. Nessun .pkpass osservato negli upload, impossibile attribuire separatamente lo spazio di tessere eventualmente incorporate in PDF, immagini o email. 2.201 file 0644 e due 0664 in directory 0775, verificare accesso locale effettivo, ACL e account di servizio senza cambiare permessi alla cieca.
- Log Docker json-file sui dieci container, nessun max-size o max-file esplicito. Da 39,15 a 44,27 MB circa. DB 36,78 MB, worker webhook 3,70 MB (132 KiB circa al primo controllo), Evolution 2,03 MB. La ricreazione ha accorciato lo storico rispetto ai 109 MiB pre-release. [Politica json-file ufficiale](https://docs.docker.com/engine/logging/drivers/json-file/). Proporre 10 MiB × 5 per servizio, fino a circa 500 MiB aggregati più overhead. Non implica risparmio immediato.
- /var/log 615 MB, di cui journal 224 MB allocati al secondo controllo. journalctl iniziale 197,3 MiB. btmp e btmp.1 circa 85 e 200 MB, nginx 4,2 MB, sysstat 12,3 MB. Timer logrotate presente. Conservare tracce di sicurezza. Riesaminare 256 MiB e 14 giorni per journal solo dopo politica e copia esterna. Nessun archivio APT sostanziale (16 KiB). I due file binari di cache valgono 119.349.248 byte.

## 6. Backup, prove di recupero e retention

**Spazio locale osservato 6.223.065.088 byte, 5,796 GiB** contro circa 4,78 GiB precedenti. Tutti i file delle due directory appartengono a root, directory 0700. Nessuna duplicazione byte-identica rilevata tra i file di pari lunghezza (verifica SHA-256 sui soli gruppi uguali). La sovrapposizione temporale non rende le copie equivalenti.

| Sede | Inventario | Frequenza, protezione e prova |
|---|---|---|
| /opt/assonam/backups | 4.480.860.160 byte. 20 PGDMP custom, di cui 18 storici da 186–194 MB tra 15 luglio e 15 dicembre, due del 19. Un SQLite 549 kB, archivio immagini gzip e file accessori | Manuale/pre-release, nessuna scadenza osservata. Tutti i custom 0600. SQLite e un accessorio 0644. Algoritmo di compressione dei singoli custom non verificato |
| /opt/backups/postgres | 1.742.204.928 byte inclusi script 0755 e nove gzip 0644, 193,34–193,66 MB ciascuno, 11–19 dicembre | Cron 03:15 CET, compose exec -T, pg_dump del solo assonam, gzip e pipefail. Header SQL verificato a campione. mtime +7 opera per giorni completi e può lasciare nove copie. Nessuna prova autonoma di restore dei gzip |
| phase5-20261219T034156Z, già incluso nella prima riga | Dump app 194.319.986 e Evolution 4.541.756 byte, rollback 891.941.565 byte logici, configurazioni e controlli | 0600, sottodirectory 0700. Checksum, gzip, manifest e 59 blob verificati nel registro. Rischio comune se si perde il disco |

**Ultima prova documentata**, 19 dicembre prima delle 03:44:10 UTC. Restore effettivo di entrambi i dump su PG16 temporaneo in tmpfs senza rete esterna. 87 e 31 tabelle, 73 organizzazioni, 9.317 soci e 2.108 documenti per metadati, FK e indici validi, upgrade sulla copia. Non copre recupero dei binari upload, nuova sessione WhatsApp, effettivo avvio da immagini salvate o ripristino completo da un altro host. Nessuna prova ripetuta su dati reali in questo audit.

**Copertura.** .env e cinque file sotto secrets 0600, directory 0700. Gli archivi deploy secondari includono 0644 e 0664, con directory 0755/0775. Nessuna prova che contengano segreti, vanno inventariati prima di distribuirli. I backup 0644 sono schermati dalle directory, ma una copia altrove può esporli. Verificare cifratura e accessi. Nessun trasferimento off-site identificato nei cron e timer esaminati. Il timer dpkg-db-backup non è un backup di PostgreSQL. Snapshot provider, console, altri agenti e backup esterni indipendenti **non verificati**. Nessuna copertura giornaliera dimostrata per Evolution, upload e file di configurazione. Il solo cron osservato implica potenzialmente circa 24 h di perdita app se funziona e il disco sopravvive. RPO/RTO reali non certificati.

**Politica proposta**, da applicare solo dopo recupero riuscito. Tre giornalieri locali, ultimi due set pre-release completi e rollback corrente e precedente fino a fine finestra. Fuori host 14 giornalieri, 8 settimanali, 12 mensili e pre-release per 90 giorni o fine supporto se successiva. Promuovere lo stesso snapshot quando più classi coincidono. Includere entrambi i DB, contenuti persistenti, metadati e configurazioni protette, con coerenza DB/file. Verifica giornaliera degli esiti e mensile di recupero, prova integrale trimestrale e prima di DDL critico. Stabilire esclusioni per conservazione obbligatoria e cancellazioni dovute. Mai scadere l’ultima copia verificata.

Valutare [Hetzner Storage Box](https://www.hetzner.com/storage/storage-box/) via SFTP con client di backup cifrato e deduplicante, oppure object storage con immutabilità e amministrazione separata. A 4,64 GB circa per copia dati più dump, 34 punti interamente indipendenti richiederebbero circa 158 GB prima di immagini, crescita e margine. Preventivare almeno 250 GB iniziali o il taglio economico disponibile, verificare prezzo IVA, regione, ripristino ed egress prima di acquistare. Chiavi offline separate e difesa contro cancellazione da parte del server. Stesso provider non copre ogni evento comune.


## 7. Database, code e crescita

Alle 08:36 PostgreSQL app 483.056.663 byte e Evolution 49.347.607. Le relazioni utente ammontano a 470.687.744 e 40.452.096 byte, di cui rispettivamente 79.355.904 e 9.166.848 di indici. **Terzo database non di sistema da 24.878.103 byte**, nessuna connessione osservata e nome compatibile con ambiente ausiliario. Scopo e contenuto ignoti, nessuna ispezione interna. Identificare proprietario e copertura di backup. Tutti inclusi nel volume attivo. [Appendice C](#c-spazio-e-statistiche-per-relazione) per ogni singola tabella e indice dei due DB applicativi.

| Area | Misura | Interpretazione e proposta |
|---|---|---|
| email_outbox | 307,01 MB totali, 4,10 MB indici. 9.605 sent, 7 failed. 46 invii in 24 h, 1.707 righe in 30 giorni al primo controllo | 5.258 inviate create oltre 90 giorni fa. 260,33 dei 260,54 MB di payload sent misurati da pg_column_size sono associati a invii più vecchi di 90 giorni. Valutare archiviazione cifrata del payload concluso a 90 giorni separata da ricevute, dedupe e stato. Non attribuire 260 MB a spazio disco liberabile |
| whatsapp_webhook_events | 96,31 MB di cui 46,17 indici. 83.946 eventi, 36.552 oltre 90 giorni, 43.096 in 30 giorni | Payload 26,07 MB di cui 25,08 MB oltre 90 giorni. 1/12 e 6/12 rispettivamente 14.781/14.879 e 23.798/23.810 connection.update. Questi due giorni spiegano circa il 90% del mese. Indagare ripetizioni, proporre 30 giorni di payload elaborato e almeno 90 di metadata/dedupe o più della finestra di replay. Non toccare scarti irrisolti |
| operation_logs | 17,87 MB, 24.526 vive stimate, 4.800 nuove in 30 giorni | Append-only. Conservare. Valutare export verificabile per anno con accesso controllato secondo obblighi del titolare |
| whatsapp_messages, notifiche e comunicazioni | 8,81 MB, 591 messaggi recenti in 30 giorni. Notifiche socio e admin circa 303 kB insieme. Campagne e destinatari circa 483 kB | Distinguere storico utente e prove di consegna dai payload tecnici. Nessuna scadenza automatica dello storico in assenza di policy |
| Token, code e job | tokens 3,83 MB. file_deletion_outbox 52 completati, 115 kB. video_jobs 98 kB | Considerare 30–90 giorni per completati tecnici dopo verifica di dipendenze, replay e audit. Mai eliminare pendenti, errori aperti o informazioni necessarie per revoche |
| Evolution | Message 34,80 MB e MessageUpdate 3,15 MB | Applicare solo procedure supportate dalla versione e collaudate. Escludere sessioni e materiale di autenticazione dalla retention applicativa |

Nessuna retention sistematica per outbox email ed eventi WhatsApp individuata nelle ricerche mirate su servizi, worker e cron. Accumulo plausibile, non dimostrato illimitato. La riduzione logica delle righe lascia normalmente spazio riutilizzabile internamente e non garantisce aumento di df. Archiviare altrove e verificare la recuperabilità prima di qualsiasi proposta di riduzione.

**Autovacuum.** Attivo, soglia 50 più 20% per aggiornamenti/cancellazioni, nessun override osservato sulle due tabelle principali. 7.023 tuple morte stimate app, 319 Evolution. Outbox 455 su 9.612 vive, ultimo autovacuum 12/12, 11 passaggi. Webhook 3.892 su 83.946, ultimo 6/12, 54 passaggi. Sotto le soglie indicative di 1.972 e 16.839. Questo non misura il bloat, né esclude ritardi su altre relazioni. Controllare tendenza e durata prima di regolare i parametri. Nessun intervento invasivo motivato.

**Indici.** track_counts attivo. stats_reset di entrambi i database NULL, avvio postmaster 27 marzo, data di creazione o reset di ogni indice ignota. Alle 04:10 200 indici non unici senza scansioni per 8,20 MB, alle 08:36 195 per 7,92 MB. Anche le verifiche di integrità possono aver mosso i contatori. Tra i principali candidati da osservare instance_name, event_name e priority sugli eventi. Il risparmio è limitato. Conservare indici di unicità, FK, emergenza e report periodici. Osservare almeno un ciclo operativo di 30–90 giorni con piani e carico rappresentativo prima di decidere. [Statistiche cumulative PostgreSQL 16](https://www.postgresql.org/docs/16/monitoring-stats.html).

**WAL.** 80 MiB su entrambi i campioni, min 80 MiB, max 1 GiB (obiettivo, non tetto rigido), wal_keep_size 0, zero slot, archive_mode off. Generati 10.004.188.789 byte dal reset del 29 aprile alle 04:10 del rilievo, 10.006.914.936 alle 08:36, delta 2,73 MB. Circa 43 MB/giorno storici di flusso, non crescita netta sul disco. Nessun PITR dimostrato. Riesaminare archiviazione WAL solo se il RPO richiesto rende insufficienti i dump.

## 8. Capacità, scenari e priorità

### Recupero stimato dalla seconda fotografia

| Scenario cumulativo | Recupero GB | Liberi GB | Liberi GiB | Condizione |
|---|---:|---:|---:|---|
| Conservativo stabile | 0 | 12,447 | 11,592 | Nessuna eliminazione |
| Prudente temporaneo | 0,119 | 12,566 | 11,703 | Solo cache binaria APT, si rigenera |
| Retention esterna verificata più cache | 4,281 | 16,728 | 15,579 | 16 vecchi dump da 3.000.483.840 byte e sei gzip da 1.161.256.960 byte già ripristinabili altrove |
| Approfondito senza volumi | ~6,797 | ~19,244 | ~17,923 | Anche le due immagini precedenti dopo fine rollback. Quota Docker incerta |
| Massimo teorico con tutti i volumi | ~11,237 | ~23,684 | ~22,057 | Ipotesi estrema, non raccomandata e non dimostrata |

La stima retention è una fotografia, non prevede i nuovi set futuri. Se le immagini risultano già rimosse dal cron nella sessione successiva non riattribuire i relativi byte. Per un budget stabile sottrarre 0,119 GB ai tre scenari che includono la cache oltre la pulizia prudente. Nessuna somma con lo spazio logico dei database.

**Budget di deploy e soglia di autorizzazione.** Il runbook RELEASE_3_READINESS.md, righe 71, 116 e 134, prevede 14,7 GB prima di iniziare e 9,5 GB dopo l’archiviazione. Con 12,447 GB oggi quel controllo iniziale fallirebbe. Mancano 2,253 GB. La sola retention verificata dei dump porterebbe a 16,609 GB senza cache o immagini. Non abbassare il controllo sulla base di un solo rilascio.

**Simulazione con dimensioni osservate.** Il passaggio precedente da 16,002 a 12,583 GB disponibili ha consumato circa 3,42 GB netti, inclusi 1,091 GB di preparazione e 2,328 GB durante il rollout. Picco effettivo non campionato. Per un altro ciclo analogo riservare 1,10 GB per backup e rollback, 2,52 per nuove quote immagine, 1,50 per download, estrazione e staging, 1,10 per WAL e lavoro DB, 0,20 per giornaliero sovrapposto e 1,58 per sistema e imprevisti. Totale modellato **8 GB inclusa riserva**, inferiore al margine prudenziale del runbook, da ricalcolare se cambiano Evolution, base immagini o DDL. Non include una copia dei 4,44 GB di upload sullo stesso disco. Un consumo netto analogo lascerebbe circa 9,03 GB, quasi il 77% occupato. Un picco di lavoro di 6,42 GB porterebbe all’84% circa. Richiedere finestra dedicata se supera 80% previsto, interrompere prima di iniziare in caso di margine insufficiente. Evitare sovrapposizioni e spool locale.

### Quando si raggiungono le soglie

La serie pre/post include backup, cache e sostituzioni di immagini. Non consente una regressione mensile affidabile. I file upload e video con mtime negli ultimi 30 giorni occupano 534 MB, non necessariamente tutti nuovi. La serie dei nove dump aumenta di 322 kB in otto giorni. Non usare il rapporto fra dump compressi come previsione del DB. Le soglie sono calcolate su 38,290 GB utilizzabili, usando (soglia × utilizzabile − usato) / crescita. Le allerte che leggono il valore intero df possono scattare prima.

| Crescita netta ipotetica | 70%, altri 0,960 GB | 80%, altri 4,789 GB | 90%, altri 8,618 GB |
|---|---:|---:|---:|
| 0,5 GB/mese, retention efficace | 1,92 mesi | 9,58 | 17,24 |
| 1 GB/mese, ordinario con PDF | 0,96 | 4,79 | 8,62 |
| 2,5 GB/mese, PDF intensivi e archivi | 0,38 | 1,92 | 3,45 |

**Modulistica.** 1.000 PDF/mese × 300 kB = 0,30 GB/mese, 5.000 × 400 kB = 2 GB/mese, prima di revisioni, allegati e copie. Con due versioni medie raddoppia. Evitare copie integrali in outbox, tracciare byte per associazione, documento e versione, hash, scadenze, deduplicazione nel corretto ambito e restore coerente. Valutare storage documentale separato solo con controllo accessi e ciclo di vita collaudati.

**Ordine consigliato per beneficio, costo e rischio.** Primo, monitoraggio e verifiche di ripristino (alto, basso/medio, basso). Secondo, test dello schema e osservazione WhatsApp (alto, medio, basso in isolamento). Terzo, cifratura off-site e limiti log (alto, medio, rischio operativo durante ricreazione). Quarto, retention locale con prove (alto, medio, rischio dati alto se anticipata). Quinto, eventuale classificazione su copie dei volumi (potenziale alto, costo e rischio elevati). Ultimi gli indici inutilizzati e la cache. Rivalutare espansione se, applicata la retention, il margine previsto a 90 giorni scende sotto il budget di rilascio di 14,7 GB o il trend porta oltre 80% prima della prossima finestra. Per ora dare priorità alla copia esterna rispetto all’aumento della root.


## A. Registro delle colonne

Definizioni da catalogo, in forma breve. NN indica NOT NULL, ? indica nullable, seq indica nextval della sequenza proprietaria, — indica assenza. Dopo il punto medio si legge il default SQL nelle colonne fisiche e quello Python nella colonna ORM. La colonna profilo applica a ciascuna riga tutte le valutazioni di origine, compatibilità, rischio, necessità e lock della sezione 2. Inclusa la tabella di versione separatamente dalle 86 applicative.

| Tabella.colonna | Produzione | Alembic pulito | ORM e default client | Profili |
|---|---|---|---|---|
| accounting_categories.created_at | timestamp NN · — | timestamp NN · now() | timestamp NN · utcnow_naive() | D |
| accounting_categories.updated_at | timestamp NN · — | timestamp NN · now() | timestamp NN · utcnow_naive() | D |
| accounting_documents.created_at | timestamp NN · — | timestamp NN · now() | timestamp NN · utcnow_naive() | D |
| accounting_documents.updated_at | timestamp NN · — | timestamp NN · now() | timestamp NN · utcnow_naive() | D |
| accounting_folders.created_at | timestamp NN · — | timestamp NN · now() | timestamp NN · utcnow_naive() | D |
| accounting_folders.updated_at | timestamp NN · — | timestamp NN · now() | timestamp NN · utcnow_naive() | D |
| accounting_share_links.created_at | timestamp NN · — | timestamp NN · now() | timestamp NN · utcnow_naive() | D |
| admin_users.created_at | timestamptz ? · — | timestamp ? · — | timestamp ? · utcnow_naive() | Z |
| admin_users.deleted_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| admin_users.email | text ? · — | varchar ? · — | varchar ? · — | T |
| admin_users.id | bigint NN · seq | integer NN · seq | integer NN · — | B |
| admin_users.is_active | boolean ? · true | boolean NN · true | boolean NN · True | N |
| admin_users.org_id | bigint ? · — | integer ? · — | integer ? · — | B |
| admin_users.password_hash | text ? · — | varchar ? · — | varchar ? · — | T |
| admin_users.role | text ? · — | adminrole ? · — | adminrole ? · AdminRole.ORG_ADMIN | E |
| affiliation_applications.idempotency_key | text ? · — | varchar(64) ? · — | varchar(64) ? · — | L |
| affiliation_applications.normalized_applicant_email | text ? · — | varchar ? · — | varchar ? · — | T |
| affiliation_applications.normalized_org_name | text ? · — | varchar ? · — | varchar ? · — | T |
| alembic_version.version_num | text NN · — | varchar(32) NN · — | — | L |
| booking_events.payload_json | json ? · — | json ? · — | jsonb ? · — | O |
| card_batches.created_at | timestamptz ? · — | timestamp ? · — | timestamp ? · utcnow_naive() | Z |
| card_batches.end_no | bigint ? · — | integer ? · — | integer ? · — | B |
| card_batches.id | bigint NN · seq | integer NN · seq | integer NN · — | B |
| card_batches.next_no | bigint ? · — | integer ? · — | integer ? · — | B |
| card_batches.org_id | bigint ? · — | integer ? · — | integer ? · — | B |
| card_batches.released_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| card_batches.start_no | bigint ? · — | integer ? · — | integer ? · — | B |
| card_batches.year | bigint ? · — | integer NN · — | integer NN · <lambda>() | B N |
| card_movements.admin_id | bigint ? · — | integer ? · — | integer ? · — | B |
| card_movements.card_no | bigint ? · — | integer ? · — | integer ? · — | B |
| card_movements.created_at | timestamptz ? · — | timestamp ? · — | timestamp ? · utcnow_naive() | Z |
| card_movements.delta | bigint ? · — | integer NN · — | integer NN · — | B N |
| card_movements.id | bigint NN · seq | integer NN · seq | integer NN · — | B |
| card_movements.member_id | bigint ? · — | integer ? · — | integer ? · — | B |
| card_movements.org_id | bigint ? · — | integer NN · — | integer NN · — | B N |
| card_movements.paid_ref | text ? · — | varchar ? · — | varchar ? · — | T |
| card_movements.reason | text ? · — | varchar NN · — | varchar NN · — | T N |
| email_campaign_recipients.created_at | timestamp NN · — | timestamp NN · now() | timestamp NN · utcnow_naive() | D |
| email_campaigns.created_at | timestamp NN · — | timestamp NN · now() | timestamp NN · utcnow_naive() | D |
| email_campaigns.design_json | json ? · — | json ? · — | jsonb ? · — | O |
| email_campaigns.grapesjs_project_json | json ? · — | json ? · — | jsonb ? · — | O |
| email_campaigns.recipient_mode | varchar(40) ? · 'all_members'::character varying | varchar(40) ? · 'all_members'::character varying | varchar NN · all_members | O |
| email_templates.created_at | timestamp NN · — | timestamp NN · now() | timestamp NN · utcnow_naive() | D |
| email_templates.design_json | json ? · — | json ? · — | jsonb ? · — | O |
| email_templates.grapesjs_project_json | json ? · — | json ? · — | jsonb ? · — | O |
| email_templates.updated_at | timestamp NN · — | timestamp NN · now() | timestamp NN · utcnow_naive() | D |
| form_fields.options_json | jsonb ? · — | json ? · — | jsonb ? · — | J O |
| form_submissions.payload_json | jsonb NN · — | json NN · — | jsonb NN · dict() | J O |
| form_submissions.submitted_at | timestamp NN · — | timestamp NN · now() | timestamp NN · utcnow_naive() | D |
| forms.booking_event_series_ids | json ? · — | json ? · — | jsonb ? · — | O |
| forms.booking_field_mapping | json ? · — | json ? · — | jsonb ? · — | O |
| forms.created_at | timestamp NN · — | timestamp NN · now() | timestamp NN · utcnow_naive() | D |
| forms.updated_at | timestamp NN · — | timestamp NN · now() | timestamp NN · utcnow_naive() | D |
| ingest_rate_limits.client_ip | text ? · — | varchar NN · — | varchar NN · — | T N |
| ingest_rate_limits.created_at | timestamptz ? · — | timestamp NN · — | timestamp NN · utcnow_naive() | Z N |
| ingest_rate_limits.id | bigint NN · seq | integer NN · seq | integer NN · — | B |
| ingest_rate_limits.org_slug | text ? · — | varchar NN · — | varchar NN · — | T N |
| ingest_rate_limits.request_count | bigint ? · '1'::bigint | integer NN · 1 | integer NN · 1 | B N C |
| ingest_rate_limits.updated_at | timestamptz ? · — | timestamp NN · — | timestamp NN · utcnow_naive() | Z N |
| ingest_rate_limits.window_started_at | timestamptz ? · — | timestamp NN · — | timestamp NN · — | Z N |
| integration_api_keys.created_at | timestamptz ? · — | timestamp NN · — | timestamp NN · utcnow_naive() | Z N |
| integration_api_keys.id | bigint NN · seq | integer NN · seq | integer NN · — | B |
| integration_api_keys.is_active | boolean ? · true | boolean NN · true | boolean NN · True | N |
| integration_api_keys.key_hash | text ? · — | varchar NN · — | varchar NN · — | T N |
| integration_api_keys.last_used_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| integration_api_keys.last_used_ip | text ? · — | varchar ? · — | varchar ? · — | T |
| integration_api_keys.last_used_user_agent | text ? · — | varchar ? · — | varchar ? · — | T |
| integration_api_keys.name | text ? · — | varchar NN · — | varchar NN · — | T N |
| integration_api_keys.org_id | bigint ? · — | integer NN · — | integer NN · — | B N |
| integration_api_keys.scopes | json ? · — | json NN · — | json NN · list() | N |
| member_documents.doc_type | text ? · — | varchar ? · — | varchar ? · — | T |
| member_documents.id | bigint NN · seq | integer NN · seq | integer NN · — | B |
| member_documents.member_id | bigint ? · — | integer ? · — | integer ? · — | B |
| member_documents.mime_type | text ? · — | varchar ? · — | varchar ? · — | T |
| member_documents.original_filename | text ? · — | varchar ? · — | varchar ? · — | T |
| member_documents.rel_path | text ? · — | varchar ? · — | varchar ? · — | T |
| member_documents.replaces_document_id | bigint ? · — | integer ? · — | integer ? · — | B |
| member_documents.review_notes | text ? · — | varchar ? · — | varchar ? · — | T |
| member_documents.reviewed_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| member_documents.reviewed_by | bigint ? · — | integer ? · — | integer ? · — | B |
| member_documents.reviewed_by_admin_id | bigint ? · — | integer ? · — | integer ? · — | B |
| member_documents.sha256 | text ? · — | varchar ? · — | varchar ? · — | T |
| member_documents.size_bytes | bigint ? · — | integer ? · — | integer ? · — | B |
| member_documents.status | text ? · — | varchar ? · — | varchar ? · pending | T |
| member_documents.uploaded_at | timestamptz ? · — | timestamp ? · — | timestamp ? · utcnow_naive() | Z |
| member_payments.admin_id | bigint ? · — | integer ? · — | integer ? · — | B |
| member_payments.amount_cents | bigint ? · — | integer NN · — | integer NN · — | B N |
| member_payments.created_at | timestamptz ? · — | timestamp NN · — | timestamp ? · utcnow_naive() | Z N O |
| member_payments.id | bigint NN · seq | integer NN · seq | integer NN · — | B |
| member_payments.member_id | bigint ? · — | integer NN · — | integer NN · — | B N |
| member_payments.method | text ? · — | varchar NN · — | varchar NN · — | T N |
| member_payments.org_id | bigint ? · — | integer NN · — | integer NN · — | B N |
| member_payments.paid_at | timestamptz ? · — | timestamp NN · — | timestamp NN · — | Z N |
| members.accepted_privacy_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| members.accepted_privacy_version | text ? · — | varchar ? · — | varchar ? · — | T |
| members.accepted_statute_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| members.accepted_statute_version | text ? · — | varchar ? · — | varchar ? · — | T |
| members.batch_id | bigint ? · — | integer ? · — | integer ? · — | B |
| members.card_delivered_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| members.card_email_sent_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| members.card_no | bigint ? · — | integer ? · — | integer ? · — | B |
| members.card_year | bigint ? · — | integer ? · — | integer ? · — | B |
| members.decision_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| members.decision_by_admin_id | bigint ? · — | integer ? · — | integer ? · — | B |
| members.deleted_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| members.deleted_by_admin_id | bigint ? · — | integer ? · — | integer ? · — | B |
| members.email | text ? · — | varchar ? · — | varchar ? · — | T |
| members.expired_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| members.external_customer_id | text ? · — | varchar ? · — | varchar ? · — | T |
| members.first_name | text ? · — | varchar ? · — | varchar ? · — | T |
| members.fiscal_code | text ? · — | varchar ? · — | varchar ? · — | T |
| members.google_wallet_added_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| members.google_wallet_class_id | text ? · — | text ? · — | varchar ? · — | O |
| members.google_wallet_last_synced_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| members.google_wallet_object_id | text ? · — | text ? · — | varchar ? · — | O |
| members.id | bigint NN · seq | integer NN · seq | integer NN · — | B |
| members.is_manual | boolean ? · false | boolean NN · false | boolean NN · False | N |
| members.joined_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| members.last_name | text ? · — | varchar ? · — | varchar ? · — | T |
| members.member_type | text ? · — | varchar ? · — | varchar ? · — | T |
| members.org_id | bigint ? · — | integer ? · — | integer ? · — | B |
| members.password_hash | text ? · — | varchar ? · — | varchar ? · — | T |
| members.payment_method | text ? · — | varchar(16) ? · — | varchar ? · — | L O |
| members.phone | text ? · — | varchar ? · — | varchar ? · — | T |
| members.purged_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| members.signup_ip | text ? · — | varchar ? · — | varchar ? · — | T |
| members.signup_source | text ? · 'assonam_form'::text | varchar ? · 'assonam_form'::character varying | varchar ? · — | T C |
| members.signup_user_agent | text ? · — | varchar ? · — | varchar ? · — | T |
| members.status | text ? · — | memberstatus ? · — | varchar ? · pending_docs | S O |
| numbering_scopes.created_at | timestamp NN · — | timestamp NN · now() | timestamp NN · utcnow_naive() | D |
| numbering_scopes.updated_at | timestamp NN · — | timestamp NN · now() | timestamp NN · utcnow_naive() | D |
| onboarding_tours.completed_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| onboarding_tours.created_at | timestamptz ? · — | timestamp NN · — | timestamp ? · utcnow_naive() | Z N O |
| onboarding_tours.id | bigint NN · seq | integer NN · seq | integer NN · — | B |
| onboarding_tours.role | text ? · — | varchar NN · — | varchar NN · — | T N |
| onboarding_tours.skipped_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| onboarding_tours.started_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| onboarding_tours.tour_key | text ? · — | varchar NN · — | varchar NN · — | T N |
| onboarding_tours.user_id | bigint ? · — | integer NN · — | integer NN · — | B N |
| operation_logs.action | text ? · — | varchar ? · — | varchar ? · — | T |
| operation_logs.actor_admin_id | bigint ? · — | integer ? · — | integer ? · — | B |
| operation_logs.actor_member_id | bigint ? · — | integer ? · — | integer ? · — | B |
| operation_logs.actor_role | text ? · — | varchar ? · — | varchar ? · — | T |
| operation_logs.created_at | timestamptz ? · — | timestamp ? · — | timestamp ? · utcnow_naive() | Z |
| operation_logs.entity_id | bigint ? · — | integer ? · — | integer ? · — | B |
| operation_logs.entity_type | text ? · — | varchar ? · — | varchar ? · — | T |
| operation_logs.id | bigint NN · seq | integer NN · seq | integer NN · — | B |
| operation_logs.ip | text ? · — | varchar ? · — | varchar ? · — | T |
| operation_logs.user_agent | text ? · — | varchar ? · — | varchar ? · — | T |
| org_admin_tokens.admin_id | bigint ? · — | integer NN · — | integer NN · — | B N |
| org_admin_tokens.created_at | timestamptz ? · — | timestamp ? · — | timestamp ? · utcnow_naive() | Z |
| org_admin_tokens.expires_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| org_admin_tokens.id | bigint NN · seq | integer NN · seq | integer NN · — | B |
| org_admin_tokens.token_hash | text ? · — | varchar ? · — | varchar ? · — | T |
| org_admin_tokens.used_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| organization_shared_document_assignments.created_at | timestamp NN · — | timestamp NN · now() | timestamp NN · utcnow_naive() | D |
| organization_shared_documents.created_at | timestamp NN · — | timestamp NN · now() | timestamp NN · utcnow_naive() | D |
| organizations.address_line1 | text ? · — | varchar ? · — | varchar ? · — | T |
| organizations.address_line2 | text ? · — | varchar ? · — | varchar ? · — | T |
| organizations.card_email_subject | text ? · — | varchar ? · — | varchar ? · — | T |
| organizations.card_logo_url | text ? · — | varchar ? · — | varchar ? · — | T |
| organizations.city | text ? · — | varchar ? · — | varchar ? · — | T |
| organizations.club_display_name | text ? · — | varchar ? · — | varchar ? · — | T |
| organizations.country | text ? · — | varchar ? · 'Italy'::character varying | varchar ? · Italy | T D |
| organizations.created_at | timestamptz ? · — | timestamp ? · — | timestamp ? · utcnow_naive() | Z |
| organizations.created_by_admin_id | bigint ? · — | integer ? · — | integer ? · — | B |
| organizations.deleted_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| organizations.email | text ? · — | varchar ? · — | varchar ? · — | T |
| organizations.id | bigint NN · seq | integer NN · seq | integer NN · — | B |
| organizations.logo_path | text ? · — | varchar ? · — | varchar ? · — | T |
| organizations.name | text ? · — | varchar ? · — | varchar ? · — | T |
| organizations.phone | text ? · — | varchar ? · — | varchar ? · — | T |
| organizations.postal_code | text ? · — | varchar ? · — | varchar ? · — | T |
| organizations.privacy_version | text ? · — | varchar ? · — | varchar ? · — | T |
| organizations.province | text ? · — | varchar ? · — | varchar ? · — | T |
| organizations.slug | text ? · — | varchar ? · — | varchar ? · — | T |
| organizations.statute_pdf_path | text ? · — | varchar ? · — | varchar ? · — | T |
| organizations.statute_updated_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| organizations.statute_version | text ? · — | varchar ? · — | varchar ? · — | T |
| organizations.updated_at | timestamptz ? · — | timestamp ? · — | timestamp ? · utcnow_naive() | Z |
| organizations.wallet_bg_color | text ? · — | varchar ? · — | varchar ? · — | T |
| organizations.wallet_hero_image_url | text ? · — | text ? · — | varchar ? · — | O |
| organizations.wallet_is_test_prefix | boolean ? · false | boolean NN · false | boolean NN · False | N |
| organizations.wallet_logo_url | text ? · — | text ? · — | varchar ? · — | O |
| organizations.wallet_title_override | text ? · — | varchar ? · — | varchar ? · — | T |
| organizations.website | text ? · — | varchar ? · — | varchar ? · — | T |
| recharge_request_accounting_events.changes_json | json NN · — | json NN · — | jsonb NN · dict() | O |
| recharge_requests.created_at | timestamp NN · — | timestamp NN · now() | timestamp NN · utcnow_naive() | D |
| tokens.created_at | timestamptz ? · — | timestamp ? · — | timestamp ? · utcnow_naive() | Z |
| tokens.expires_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| tokens.id | bigint NN · seq | integer NN · seq | integer NN · — | B |
| tokens.member_id | bigint ? · — | integer ? · — | integer ? · — | B |
| tokens.purpose | text ? · — | tokentype ? · — | tokentype ? · — | E |
| tokens.token_hash | text ? · — | varchar ? · — | varchar ? · — | T |
| tokens.used_at | timestamptz ? · — | timestamp ? · — | timestamp ? · — | Z |
| whatsapp_sessions.data | jsonb NN · — | jsonb NN · '{}'::jsonb | jsonb NN · dict() | D |
| whatsapp_sessions.updated_at | timestamp NN · — | timestamp NN · now() | timestamp NN · utcnow_naive() | D |

### Default lato server e applicazione

Tutti i booleani, le divergenze tra database e le asimmetrie di presenza ORM server/DDL pulito, escluse le sequenze implicite. ORM server è la dichiarazione per il DDL, non un valore inserito dal client. 0/1 sui booleani va verificato come rappresentazione di falso/vero nel dialetto. La presenza di un valore Python copre le scritture ORM che lo usano, non SQL diretto o NULL espliciti. Per ogni assenza di default fisico vale D, per soli cast o sintassi equivalente C. Le righe coincidenti sono controlli.

| Tabella.colonna | Python | ORM server | SQL live | SQL pulito |
|---|---|---|---|---|
| accounting_allocations.created_at | _now() | — | now() | now() |
| accounting_categories.created_at | utcnow_naive() | — | — | now() |
| accounting_categories.is_active | True | true | true | true |
| accounting_categories.is_system | False | false | false | false |
| accounting_categories.updated_at | utcnow_naive() | — | — | now() |
| accounting_documents.created_at | utcnow_naive() | — | — | now() |
| accounting_documents.is_share_enabled | False | false | false | false |
| accounting_documents.preview_enabled | True | true | true | true |
| accounting_documents.updated_at | utcnow_naive() | — | — | now() |
| accounting_events.created_at | _now() | — | now() | now() |
| accounting_folders.created_at | utcnow_naive() | — | — | now() |
| accounting_folders.is_active | True | true | true | true |
| accounting_folders.is_default | False | false | false | false |
| accounting_folders.updated_at | utcnow_naive() | — | — | now() |
| accounting_mutations.created_at | _now() | — | now() | now() |
| accounting_receipts.created_at | _now() | — | now() | now() |
| accounting_receipts.updated_at | _now() | — | now() | now() |
| accounting_receipts.voided | False | 0 | false | false |
| accounting_share_links.created_at | utcnow_naive() | — | — | now() |
| admin_auth_challenges.created_at | utcnow_naive() | — | now() | now() |
| admin_mfa_factors.created_at | utcnow_naive() | — | now() | now() |
| admin_mfa_factors.updated_at | utcnow_naive() | — | now() | now() |
| admin_recovery_codes.created_at | utcnow_naive() | — | now() | now() |
| admin_users.is_active | True | 1 | true | true |
| affiliation_applications.created_at | utcnow_naive() | — | now() | now() |
| affiliation_applications.updated_at | utcnow_naive() | — | now() | now() |
| affiliation_documents.uploaded_at | utcnow_naive() | — | now() | now() |
| affiliation_events.created_at | utcnow_naive() | — | now() | now() |
| affiliation_events.payload_json | dict() | — | '{}'::jsonb | '{}'::jsonb |
| affiliation_people.created_at | utcnow_naive() | — | now() | now() |
| affiliation_people.updated_at | utcnow_naive() | — | now() | now() |
| annual_card_deactivation_runs.term_ids_json | list() | — | '[]'::jsonb | '[]'::jsonb |
| annual_membership_terms.rolling_validity | False | false | false | false |
| booking_event_series.is_active | True | true | true | true |
| booking_event_series.is_closed | False | false | false | false |
| booking_event_series.is_default | False | false | false | false |
| booking_event_time_slots.is_active | True | true | true | true |
| booking_events.created_at | utcnow_naive() | — | now() | now() |
| bookings.created_at | utcnow_naive() | — | now() | now() |
| bookings.updated_at | utcnow_naive() | — | now() | now() |
| card_batches.is_enabled | True | true | true | true |
| email_campaign_recipients.created_at | utcnow_naive() | — | — | now() |
| email_campaigns.created_at | utcnow_naive() | — | — | now() |
| email_campaigns.editor_status | draft | draft | — | — |
| email_templates.created_at | utcnow_naive() | — | — | now() |
| email_templates.editor_status | draft | draft | — | — |
| email_templates.is_active | True | true | true | true |
| email_templates.is_system | False | false | false | false |
| email_templates.template_type | generic_notice | generic_notice | — | — |
| email_templates.updated_at | utcnow_naive() | — | — | now() |
| form_fields.is_required | False | false | false | false |
| form_submissions.submitted_at | utcnow_naive() | — | — | now() |
| forms.allow_multiple_submissions | True | true | true | true |
| forms.booking_admin_confirmation_email_enabled | True | true | true | true |
| forms.booking_auto_assign_enabled | False | false | false | false |
| forms.booking_dynamic_events_enabled | False | false | false | false |
| forms.booking_enabled | False | false | false | false |
| forms.booking_notification_enabled | True | true | true | true |
| forms.booking_requires_manual_confirmation | True | true | true | true |
| forms.create_booking | False | false | false | false |
| forms.create_internal_request | False | false | false | false |
| forms.created_at | utcnow_naive() | — | — | now() |
| forms.is_active | False | false | false | false |
| forms.notify_admin_on_submit | True | true | true | true |
| forms.send_user_confirmation | True | true | true | true |
| forms.show_logo | True | true | true | true |
| forms.survey_post_event_enabled | False | false | false | false |
| forms.updated_at | utcnow_naive() | — | — | now() |
| forms.whatsapp_auto_reply_enabled | False | false | false | false |
| google_wallet_passes.created_at | utcnow_naive() | — | now() | now() |
| google_wallet_passes.next_check_at | utcnow_naive() | — | now() | now() |
| google_wallet_passes.provisioning | False | 0 | false | false |
| google_wallet_passes.revoked | False | 0 | false | false |
| google_wallet_sync_jobs.available_at | utcnow_naive() | — | now() | now() |
| ingest_rate_limits.request_count | 1 | — | '1'::bigint | 1 |
| integration_api_keys.is_active | True | 1 | true | true |
| member_accounts.created_at | utcnow_naive() | — | now() | now() |
| member_bulk_items.preview_eligible | — | — | — | — |
| member_contact_changes.created_at | utcnow_naive() | — | now() | now() |
| member_contact_changes.updated_at | utcnow_naive() | — | now() | now() |
| member_import_batches.created_at | utcnow_naive() | — | now() | now() |
| member_import_rows.created_at | utcnow_naive() | — | now() | now() |
| member_notifications.is_read | False | false | false | false |
| members.access_email_requested | False | false | false | false |
| members.card_is_paid | False | 0 | false | false |
| members.is_manual | False | 0 | false | false |
| members.marketing_email_consent | False | false | false | false |
| members.payment_required | False | 0 | false | false |
| members.signup_source | — | assonam_form | 'assonam_form'::text | 'assonam_form'::character varying |
| numbering_scopes.created_at | utcnow_naive() | — | — | now() |
| numbering_scopes.is_system | False | false | false | false |
| numbering_scopes.updated_at | utcnow_naive() | — | — | now() |
| org_admin_notifications.created_at | utcnow_naive() | — | now() | now() |
| org_admin_notifications.is_read | False | false | false | false |
| org_admin_sessions.last_seen_at | utcnow_naive() | — | now() | now() |
| org_capacity_alerts.full_notified | — | — | — | — |
| organization_shared_document_assignments.created_at | utcnow_naive() | — | — | now() |
| organization_shared_documents.created_at | utcnow_naive() | — | — | now() |
| organizations.accounting_enabled | False | false | false | false |
| organizations.adults_only_banner_enabled | False | false | false | false |
| organizations.annual_card_rolling_validity | False | false | false | false |
| organizations.auto_approve_signup | False | false | false | false |
| organizations.booking_whatsapp_reminder_enabled | False | false | false | false |
| organizations.cash_only_signup_payment | False | false | false | false |
| organizations.communications_enabled | False | false | false | false |
| organizations.country | Italy | — | — | 'Italy'::character varying |
| organizations.custom_membership_types_enabled | False | false | false | false |
| organizations.is_active | True | — | true | true |
| organizations.payment_required_before_card | False | false | false | false |
| organizations.require_membership_document | False | false | false | false |
| organizations.sumup_enabled | False | false | false | false |
| organizations.wallet_is_test_prefix | False | false | false | false |
| recharge_requests.created_at | utcnow_naive() | — | — | now() |
| referrals.created_at | utcnow_naive() | — | now() | now() |
| room_tables.created_at | utcnow_naive() | — | now() | now() |
| room_tables.is_active | True | true | true | true |
| room_tables.is_out_of_service | False | false | false | false |
| room_tables.updated_at | utcnow_naive() | — | now() | now() |
| rooms.created_at | utcnow_naive() | — | now() | now() |
| rooms.is_active | True | true | true | true |
| rooms.updated_at | utcnow_naive() | — | now() | now() |
| stripe_webhook_events.livemode | False | false | false | false |
| super_admin_sessions.created_at | utcnow_naive() | — | now() | now() |
| super_admin_sessions.last_seen_at | utcnow_naive() | — | now() | now() |
| temporary_membership_purchases.created_at | utcnow_aware() | — | now() | now() |
| temporary_membership_purchases.currency | EUR | — | 'EUR'::character varying | 'EUR'::character varying |
| temporary_membership_purchases.source | member_area | — | 'member_area'::character varying | 'member_area'::character varying |
| temporary_membership_purchases.updated_at | utcnow_aware() | — | now() | now() |
| video_jobs.created_at | utcnow_naive() | — | now() | now() |
| video_jobs.payload_json | dict() | — | '{}'::jsonb | '{}'::jsonb |
| video_jobs.requested_at | utcnow_naive() | — | now() | now() |
| whatsapp_automations.created_at | utcnow_naive() | — | now() | now() |
| whatsapp_automations.is_active | True | true | true | true |
| whatsapp_automations.updated_at | utcnow_naive() | — | now() | now() |
| whatsapp_sessions.data | dict() | — | — | '{}'::jsonb |
| whatsapp_sessions.updated_at | utcnow_naive() | — | — | now() |


## B. Registro strutturale

Confronto per tabella e definizione, inclusa la molteplicità. Si consumano prima le corrispondenze esatte di nome e definizione. Un trattino indica assenza di una copia equivalente ancora da abbinare. Le coppie con nomi diversi condividono la definizione riportata. I profili sono descritti nella sezione 2.

### Vincoli

| Produzione | Atteso | Definizione ed eventuale indice live | Profilo |
|---|---|---|---|
| — | accounting_categories.uq_accounting_categories_code | UNIQUE (code) ↔ ix_accounting_categories_code | U |
| — | accounting_folders.uq_accounting_folders_slug | UNIQUE (slug) ↔ ix_accounting_folders_slug | U |
| — | accounting_share_links.uq_accounting_share_links_token | UNIQUE (token) ↔ ix_accounting_share_links_token | U |
| — | forms.uq_forms_public_slug | UNIQUE (public_slug) ↔ ix_forms_public_slug | U |
| — | ingest_rate_limits.uix_ingest_rate_limits_org_ip | UNIQUE (org_slug, client_ip) ↔ idx_17234_sqlite_autoindex_ingest_rate_limits_1 | U |
| — | integration_api_keys.uq_integration_api_keys_key_hash | UNIQUE (key_hash) ↔ idx_17228_sqlite_autoindex_integration_api_keys_1 | U |
| — | members.ck_members_payment_method | CHECK ((((payment_method)::text = ANY ((ARRAY['CASH'::character varying, 'BONIFICO'::character varying])::text[])) OR (payment_method IS NULL))) | K |
| — | members.fk_members_decision_by | FOREIGN KEY (decision_by_admin_id) REFERENCES admin_users(id) | F |
| — | members.uix_member_external_source | UNIQUE (org_id, signup_source, external_customer_id) ↔ idx_17243_sqlite_autoindex_members_2 | U |
| — | numbering_scopes.uq_numbering_scopes_name | UNIQUE (name) ↔ ix_numbering_scopes_name | U |
| — | onboarding_tours.uix_user_role_tour | UNIQUE (user_id, role, tour_key) ↔ idx_17223_sqlite_autoindex_onboarding_tours_1 | U |
| — | organizations.fk_organizations_created_by | FOREIGN KEY (created_by_admin_id) REFERENCES admin_users(id) | F |
| — | whatsapp_connections.whatsapp_connections_instance_name_key | UNIQUE (instance_name) ↔ ix_whatsapp_connections_instance_name | U |
| — | whatsapp_connections.whatsapp_connections_org_id_key | UNIQUE (org_id) ↔ ix_whatsapp_connections_org_id | U |
| — | whatsapp_messages.whatsapp_messages_dedupe_key_key | UNIQUE (dedupe_key) ↔ ix_whatsapp_messages_dedupe_key | U |
| — | whatsapp_sessions.uq_whatsapp_sessions_wa_from | UNIQUE (wa_from) ↔ ix_whatsapp_sessions_wa_from | U |
| admin_users.idx_17202_ix_admin_users_id | admin_users.admin_users_pkey | PRIMARY KEY (id) | R |
| alembic_version.idx_17197_sqlite_autoindex_alembic_version_1 | alembic_version.alembic_version_pkc | PRIMARY KEY (version_num) | R |
| card_batches.idx_17240_ix_card_batches_id | card_batches.card_batches_pkey | PRIMARY KEY (id) | R |
| card_movements.idx_17208_ix_card_movements_id | card_movements.card_movements_pkey | PRIMARY KEY (id) | R |
| forms.forms_admin_notification_template_id_fkey | forms.fk_forms_admin_notification_template_id | FOREIGN KEY (admin_notification_template_id) REFERENCES email_templates(id) | R |
| forms.forms_user_confirmation_template_id_fkey | forms.fk_forms_user_confirmation_template_id | FOREIGN KEY (user_confirmation_template_id) REFERENCES email_templates(id) | R |
| ingest_rate_limits.idx_17234_ingest_rate_limits_pkey | ingest_rate_limits.ingest_rate_limits_pkey | PRIMARY KEY (id) | R |
| integration_api_keys.idx_17228_integration_api_keys_pkey | integration_api_keys.integration_api_keys_pkey | PRIMARY KEY (id) | R |
| member_documents.idx_17182_ix_member_documents_id | member_documents.member_documents_pkey | PRIMARY KEY (id) | R |
| member_documents.member_documents_replaces_document_id_fkey | member_documents.fk_member_documents_replaces_document | FOREIGN KEY (replaces_document_id) REFERENCES member_documents(id) | R |
| member_documents.member_documents_reviewed_by_admin_id_fkey | member_documents.fk_member_documents_reviewed_by_admin | FOREIGN KEY (reviewed_by_admin_id) REFERENCES admin_users(id) | R |
| member_payments.idx_17218_ix_member_payments_id | member_payments.member_payments_pkey | PRIMARY KEY (id) | R |
| members.idx_17243_ix_members_id | members.members_pkey | PRIMARY KEY (id) | R |
| members.members_deleted_by_admin_id_fkey | members.fk_members_deleted_by_admin_id_admin_users | FOREIGN KEY (deleted_by_admin_id) REFERENCES admin_users(id) | R |
| numbering_scopes.numbering_scopes_owner_org_id_fkey | — | FOREIGN KEY (owner_org_id) REFERENCES organizations(id) | F2 |
| onboarding_tours.idx_17223_ix_onboarding_tours_id | onboarding_tours.onboarding_tours_pkey | PRIMARY KEY (id) | R |
| operation_logs.idx_17213_ix_operation_logs_id | operation_logs.operation_logs_pkey | PRIMARY KEY (id) | R |
| operation_logs.operation_logs_actor_member_id_fkey | — | FOREIGN KEY (actor_member_id) REFERENCES members(id) | F |
| org_admin_tokens.idx_17192_ix_org_admin_tokens_id | org_admin_tokens.org_admin_tokens_pkey | PRIMARY KEY (id) | R |
| organizations.idx_17175_ix_organizations_id | organizations.organizations_pkey | PRIMARY KEY (id) | R |
| tokens.idx_17187_ix_tokens_id | tokens.tokens_pkey | PRIMARY KEY (id) | R |

### Indici

| Produzione | Atteso | Definizione senza nome | Profilo |
|---|---|---|---|
| — | ix_admin_users_id | public.admin_users USING btree (id) | I |
| — | ix_card_batches_id | public.card_batches USING btree (id) | I |
| — | ix_card_movements_id | public.card_movements USING btree (id) | I |
| — | ix_forms_public_slug | public.forms USING btree (public_slug) | I |
| — | ix_member_documents_id | public.member_documents USING btree (id) | I |
| — | ix_members_id | public.members USING btree (id) | I |
| — | uq_numbering_scopes_name | UNIQUE public.numbering_scopes USING btree (name) | U |
| — | ix_onboarding_tours_user_role | public.onboarding_tours USING btree (user_id, role) | I |
| — | ix_operation_logs_id | public.operation_logs USING btree (id) | I |
| — | ix_org_admin_tokens_id | public.org_admin_tokens USING btree (id) | I |
| — | ix_organizations_city | public.organizations USING btree (city) | I |
| — | ix_organizations_id | public.organizations USING btree (id) | I |
| — | ix_tokens_id | public.tokens USING btree (id) | I |
| — | whatsapp_connections_instance_name_key | UNIQUE public.whatsapp_connections USING btree (instance_name) | U |
| — | whatsapp_connections_org_id_key | UNIQUE public.whatsapp_connections USING btree (org_id) | U |
| — | whatsapp_messages_dedupe_key_key | UNIQUE public.whatsapp_messages USING btree (dedupe_key) | U |
| — | uq_whatsapp_sessions_wa_from | UNIQUE public.whatsapp_sessions USING btree (wa_from) | U |
| — | uq_members_org_year_lower_email_active | UNIQUE public.members USING btree (org_id, card_year, lower((email)::text)) WHERE ((deleted_at IS NULL) AND (email IS NOT NULL) AND (card_year IS NOT NULL)) | C |
| idx_17175_ix_organizations_id | organizations_pkey | UNIQUE public.organizations USING btree (id) | R |
| idx_17175_ix_organizations_name | ix_organizations_name | public.organizations USING btree (name) | R |
| idx_17175_ix_organizations_slug | ix_organizations_slug | UNIQUE public.organizations USING btree (slug) | R |
| idx_17182_ix_member_documents_id | member_documents_pkey | UNIQUE public.member_documents USING btree (id) | R |
| idx_17182_ix_member_documents_member_status | ix_member_documents_member_status | public.member_documents USING btree (member_id, status) | R |
| idx_17187_ix_tokens_id | tokens_pkey | UNIQUE public.tokens USING btree (id) | R |
| idx_17187_ix_tokens_token_hash | ix_tokens_token_hash | public.tokens USING btree (token_hash) | R |
| idx_17192_ix_org_admin_tokens_id | org_admin_tokens_pkey | UNIQUE public.org_admin_tokens USING btree (id) | R |
| idx_17192_ix_org_admin_tokens_token_hash | ix_org_admin_tokens_token_hash | public.org_admin_tokens USING btree (token_hash) | R |
| idx_17197_sqlite_autoindex_alembic_version_1 | alembic_version_pkc | UNIQUE public.alembic_version USING btree (version_num) | R |
| idx_17202_ix_admin_users_email | ix_admin_users_email | UNIQUE public.admin_users USING btree (email) | R |
| idx_17202_ix_admin_users_id | admin_users_pkey | UNIQUE public.admin_users USING btree (id) | R |
| idx_17208_ix_card_movements_id | card_movements_pkey | UNIQUE public.card_movements USING btree (id) | R |
| idx_17213_ix_operation_logs_action | ix_operation_logs_action | public.operation_logs USING btree (action) | R |
| idx_17213_ix_operation_logs_actor_member_id | ix_operation_logs_actor_member_id | public.operation_logs USING btree (actor_member_id) | R |
| idx_17213_ix_operation_logs_entity_type | ix_operation_logs_entity_type | public.operation_logs USING btree (entity_type) | R |
| idx_17213_ix_operation_logs_id | operation_logs_pkey | UNIQUE public.operation_logs USING btree (id) | R |
| idx_17218_ix_member_payments_id | member_payments_pkey | UNIQUE public.member_payments USING btree (id) | R |
| idx_17218_ix_member_payments_member_id | ix_member_payments_member_id | public.member_payments USING btree (member_id) | R |
| idx_17218_ix_member_payments_org_id | ix_member_payments_org_id | public.member_payments USING btree (org_id) | R |
| idx_17223_ix_onboarding_tours_id | onboarding_tours_pkey | UNIQUE public.onboarding_tours USING btree (id) | R |
| idx_17223_sqlite_autoindex_onboarding_tours_1 | uix_user_role_tour | UNIQUE public.onboarding_tours USING btree (user_id, role, tour_key) | R |
| idx_17228_integration_api_keys_pkey | integration_api_keys_pkey | UNIQUE public.integration_api_keys USING btree (id) | R |
| idx_17228_ix_integration_api_keys_key_hash | ix_integration_api_keys_key_hash | public.integration_api_keys USING btree (key_hash) | R |
| idx_17228_ix_integration_api_keys_org_id | ix_integration_api_keys_org_id | public.integration_api_keys USING btree (org_id) | R |
| idx_17228_sqlite_autoindex_integration_api_keys_1 | uq_integration_api_keys_key_hash | UNIQUE public.integration_api_keys USING btree (key_hash) | R |
| idx_17234_ingest_rate_limits_pkey | ingest_rate_limits_pkey | UNIQUE public.ingest_rate_limits USING btree (id) | R |
| idx_17234_ix_ingest_rate_limits_client_ip | ix_ingest_rate_limits_client_ip | public.ingest_rate_limits USING btree (client_ip) | R |
| idx_17234_ix_ingest_rate_limits_org_slug | ix_ingest_rate_limits_org_slug | public.ingest_rate_limits USING btree (org_slug) | R |
| idx_17234_sqlite_autoindex_ingest_rate_limits_1 | uix_ingest_rate_limits_org_ip | UNIQUE public.ingest_rate_limits USING btree (org_slug, client_ip) | R |
| idx_17240_ix_card_batches_id | card_batches_pkey | UNIQUE public.card_batches USING btree (id) | R |
| idx_17240_ix_card_batches_org | ix_card_batches_org | public.card_batches USING btree (org_id) | R |
| idx_17240_ix_card_batches_org_year_released | ix_card_batches_org_year_released | public.card_batches USING btree (org_id, year, released_at) | R |
| idx_17243_ix_members_card_year_deleted | ix_members_card_year_deleted | public.members USING btree (card_year, deleted_at) | R |
| idx_17243_ix_members_email | ix_members_email | public.members USING btree (email) | R |
| idx_17243_ix_members_id | members_pkey | UNIQUE public.members USING btree (id) | R |
| idx_17243_ix_members_org_deleted | — | public.members USING btree (org_id, deleted_at) | I |
| idx_17243_ix_members_org_status | ix_members_org_status | public.members USING btree (org_id, status) | R |
| idx_17243_sqlite_autoindex_members_2 | uix_member_external_source | UNIQUE public.members USING btree (org_id, signup_source, external_customer_id) | R |
| ix_accounting_categories_code | uq_accounting_categories_code | UNIQUE public.accounting_categories USING btree (code) | R |
| ix_accounting_categories_id | — | public.accounting_categories USING btree (id) | I |
| ix_accounting_documents_created_at | — | public.accounting_documents USING btree (created_at) | I |
| ix_accounting_documents_id | — | public.accounting_documents USING btree (id) | I |
| ix_accounting_folders_id | — | public.accounting_folders USING btree (id) | I |
| ix_accounting_folders_slug | uq_accounting_folders_slug | UNIQUE public.accounting_folders USING btree (slug) | R |
| ix_accounting_share_links_id | — | public.accounting_share_links USING btree (id) | I |
| ix_accounting_share_links_token | uq_accounting_share_links_token | UNIQUE public.accounting_share_links USING btree (token) | R |
| ix_email_campaign_recipients_id | — | public.email_campaign_recipients USING btree (id) | I |
| ix_email_campaigns_id | — | public.email_campaigns USING btree (id) | I |
| ix_email_templates_id | — | public.email_templates USING btree (id) | I |
| ix_form_fields_id | — | public.form_fields USING btree (id) | I |
| ix_form_submissions_id | — | public.form_submissions USING btree (id) | I |
| ix_forms_id | — | public.forms USING btree (id) | I |
| ix_forms_public_slug | uq_forms_public_slug | UNIQUE public.forms USING btree (public_slug) | R |
| ix_numbering_scopes_id | — | public.numbering_scopes USING btree (id) | I |
| ix_organization_shared_document_assignments_id | — | public.organization_shared_document_assignments USING btree (id) | I |
| ix_organization_shared_documents_id | — | public.organization_shared_documents USING btree (id) | I |
| ix_recharge_requests_id | — | public.recharge_requests USING btree (id) | I |
| ix_stripe_webhook_events_id | — | public.stripe_webhook_events USING btree (id) | I |
| ix_whatsapp_sessions_id | — | public.whatsapp_sessions USING btree (id) | I |
| uq_members_org_year_lower_email_active | — | UNIQUE public.members USING btree (org_id, card_year, lower(email)) WHERE ((deleted_at IS NULL) AND (email IS NOT NULL) AND (card_year IS NOT NULL)) | C |

### Sequenze con scarto B

Tutte quelle elencate partono da 1 con minimo 1, passo 1, cache 1 e senza ciclo. Nessuna variazione di proprietà. Il valore corrente è dato operativo e non va allineato al cluster vuoto.

| Sequenza | Proprietà | Tipo e massimo live | Tipo e massimo pulito |
|---|---|---|---|
| admin_users_id_seq | admin_users.id | bigint 9223372036854775807 | integer 2147483647 |
| card_batches_id_seq | card_batches.id | bigint 9223372036854775807 | integer 2147483647 |
| card_movements_id_seq | card_movements.id | bigint 9223372036854775807 | integer 2147483647 |
| ingest_rate_limits_id_seq | ingest_rate_limits.id | bigint 9223372036854775807 | integer 2147483647 |
| integration_api_keys_id_seq | integration_api_keys.id | bigint 9223372036854775807 | integer 2147483647 |
| member_documents_id_seq | member_documents.id | bigint 9223372036854775807 | integer 2147483647 |
| member_payments_id_seq | member_payments.id | bigint 9223372036854775807 | integer 2147483647 |
| members_id_seq | members.id | bigint 9223372036854775807 | integer 2147483647 |
| onboarding_tours_id_seq | onboarding_tours.id | bigint 9223372036854775807 | integer 2147483647 |
| operation_logs_id_seq | operation_logs.id | bigint 9223372036854775807 | integer 2147483647 |
| org_admin_tokens_id_seq | org_admin_tokens.id | bigint 9223372036854775807 | integer 2147483647 |
| organizations_id_seq | organizations.id | bigint 9223372036854775807 | integer 2147483647 |
| tokens_id_seq | tokens.id | bigint 9223372036854775807 | integer 2147483647 |

### Nomi di indice dichiarati dall’ORM senza corrispondenza letterale

Controllo supplementare dei 425 nomi SQLAlchemy. I nomi sono assenti in almeno uno dei cataloghi, anche quando coperti da PK, vincolo o indice equivalente. Valgono R e I. Non è un elenco di indici da creare.

| Nome ORM | Live | Pulito | DDL compilato ORM |
|---|---|---|---|
| ix_accounting_categories_code | sì | — | CREATE UNIQUE INDEX ix_accounting_categories_code ON accounting_categories (code) |
| ix_accounting_categories_id | sì | — | CREATE INDEX ix_accounting_categories_id ON accounting_categories (id) |
| ix_accounting_documents_created_at | sì | — | CREATE INDEX ix_accounting_documents_created_at ON accounting_documents (created_at) |
| ix_accounting_documents_id | sì | — | CREATE INDEX ix_accounting_documents_id ON accounting_documents (id) |
| ix_accounting_folders_id | sì | — | CREATE INDEX ix_accounting_folders_id ON accounting_folders (id) |
| ix_accounting_folders_slug | sì | — | CREATE UNIQUE INDEX ix_accounting_folders_slug ON accounting_folders (slug) |
| ix_accounting_share_links_id | sì | — | CREATE INDEX ix_accounting_share_links_id ON accounting_share_links (id) |
| ix_accounting_share_links_token | sì | — | CREATE UNIQUE INDEX ix_accounting_share_links_token ON accounting_share_links (token) |
| ix_admin_auth_challenges_id | — | — | CREATE INDEX ix_admin_auth_challenges_id ON admin_auth_challenges (id) |
| ix_admin_mfa_factors_id | — | — | CREATE INDEX ix_admin_mfa_factors_id ON admin_mfa_factors (id) |
| ix_admin_recovery_codes_id | — | — | CREATE INDEX ix_admin_recovery_codes_id ON admin_recovery_codes (id) |
| ix_admin_users_email | — | sì | CREATE UNIQUE INDEX ix_admin_users_email ON admin_users (email) |
| ix_admin_users_id | — | sì | CREATE INDEX ix_admin_users_id ON admin_users (id) |
| ix_affiliation_applications_id | — | — | CREATE INDEX ix_affiliation_applications_id ON affiliation_applications (id) |
| ix_affiliation_documents_id | — | — | CREATE INDEX ix_affiliation_documents_id ON affiliation_documents (id) |
| ix_affiliation_events_id | — | — | CREATE INDEX ix_affiliation_events_id ON affiliation_events (id) |
| ix_affiliation_people_id | — | — | CREATE INDEX ix_affiliation_people_id ON affiliation_people (id) |
| ix_annual_card_deactivation_runs_id | — | — | CREATE INDEX ix_annual_card_deactivation_runs_id ON annual_card_deactivation_runs (id) |
| ix_annual_membership_terms_id | — | — | CREATE INDEX ix_annual_membership_terms_id ON annual_membership_terms (id) |
| ix_attendance_stations_id | — | — | CREATE INDEX ix_attendance_stations_id ON attendance_stations (id) |
| ix_booking_events_id | — | — | CREATE INDEX ix_booking_events_id ON booking_events (id) |
| ix_bookings_id | — | — | CREATE INDEX ix_bookings_id ON bookings (id) |
| ix_card_batches_id | — | sì | CREATE INDEX ix_card_batches_id ON card_batches (id) |
| ix_card_movements_id | — | sì | CREATE INDEX ix_card_movements_id ON card_movements (id) |
| ix_email_campaign_recipients_id | sì | — | CREATE INDEX ix_email_campaign_recipients_id ON email_campaign_recipients (id) |
| ix_email_campaigns_id | sì | — | CREATE INDEX ix_email_campaigns_id ON email_campaigns (id) |
| ix_email_campaigns_recipient_mode | — | — | CREATE INDEX ix_email_campaigns_recipient_mode ON email_campaigns (recipient_mode) |
| ix_email_templates_id | sì | — | CREATE INDEX ix_email_templates_id ON email_templates (id) |
| ix_form_fields_id | sì | — | CREATE INDEX ix_form_fields_id ON form_fields (id) |
| ix_form_submissions_id | sì | — | CREATE INDEX ix_form_submissions_id ON form_submissions (id) |
| ix_forms_id | sì | — | CREATE INDEX ix_forms_id ON forms (id) |
| ix_ingest_rate_limits_client_ip | — | sì | CREATE INDEX ix_ingest_rate_limits_client_ip ON ingest_rate_limits (client_ip) |
| ix_ingest_rate_limits_id | — | — | CREATE INDEX ix_ingest_rate_limits_id ON ingest_rate_limits (id) |
| ix_ingest_rate_limits_org_slug | — | sì | CREATE INDEX ix_ingest_rate_limits_org_slug ON ingest_rate_limits (org_slug) |
| ix_integration_api_keys_id | — | — | CREATE INDEX ix_integration_api_keys_id ON integration_api_keys (id) |
| ix_integration_api_keys_key_hash | — | sì | CREATE INDEX ix_integration_api_keys_key_hash ON integration_api_keys (key_hash) |
| ix_integration_api_keys_org_id | — | sì | CREATE INDEX ix_integration_api_keys_org_id ON integration_api_keys (org_id) |
| ix_member_attendances_id | — | — | CREATE INDEX ix_member_attendances_id ON member_attendances (id) |
| ix_member_contact_changes_id | — | — | CREATE INDEX ix_member_contact_changes_id ON member_contact_changes (id) |
| ix_member_documents_id | — | sì | CREATE INDEX ix_member_documents_id ON member_documents (id) |
| ix_member_import_batches_id | — | — | CREATE INDEX ix_member_import_batches_id ON member_import_batches (id) |
| ix_member_import_rows_id | — | — | CREATE INDEX ix_member_import_rows_id ON member_import_rows (id) |
| ix_member_notifications_id | — | — | CREATE INDEX ix_member_notifications_id ON member_notifications (id) |
| ix_member_payments_id | — | — | CREATE INDEX ix_member_payments_id ON member_payments (id) |
| ix_members_card_year_deleted | — | sì | CREATE INDEX ix_members_card_year_deleted ON members (card_year, deleted_at) |
| ix_members_email | — | sì | CREATE INDEX ix_members_email ON members (email) |
| ix_members_id | — | sì | CREATE INDEX ix_members_id ON members (id) |
| ix_membership_payments_id | — | — | CREATE INDEX ix_membership_payments_id ON membership_payments (id) |
| ix_numbering_scopes_id | sì | — | CREATE INDEX ix_numbering_scopes_id ON numbering_scopes (id) |
| ix_onboarding_tours_id | — | — | CREATE INDEX ix_onboarding_tours_id ON onboarding_tours (id) |
| ix_operation_logs_action | — | sì | CREATE INDEX ix_operation_logs_action ON operation_logs (action) |
| ix_operation_logs_entity_type | — | sì | CREATE INDEX ix_operation_logs_entity_type ON operation_logs (entity_type) |
| ix_operation_logs_id | — | sì | CREATE INDEX ix_operation_logs_id ON operation_logs (id) |
| ix_org_admin_notifications_id | — | — | CREATE INDEX ix_org_admin_notifications_id ON org_admin_notifications (id) |
| ix_org_admin_tokens_id | — | sì | CREATE INDEX ix_org_admin_tokens_id ON org_admin_tokens (id) |
| ix_org_admin_tokens_token_hash | — | sì | CREATE INDEX ix_org_admin_tokens_token_hash ON org_admin_tokens (token_hash) |
| ix_organization_shared_document_assignments_id | sì | — | CREATE INDEX ix_organization_shared_document_assignments_id ON organization_shared_document_assignments (id) |
| ix_organization_shared_documents_id | sì | — | CREATE INDEX ix_organization_shared_documents_id ON organization_shared_documents (id) |
| ix_organizations_city | — | sì | CREATE INDEX ix_organizations_city ON organizations (city) |
| ix_organizations_id | — | sì | CREATE INDEX ix_organizations_id ON organizations (id) |
| ix_organizations_name | — | sì | CREATE INDEX ix_organizations_name ON organizations (name) |
| ix_organizations_slug | — | sì | CREATE UNIQUE INDEX ix_organizations_slug ON organizations (slug) |
| ix_recharge_request_accounting_events_recharge_request_id | — | — | CREATE INDEX ix_recharge_request_accounting_events_recharge_request_id ON recharge_request_accounting_events (recharge_request_id) |
| ix_recharge_requests_id | sì | — | CREATE INDEX ix_recharge_requests_id ON recharge_requests (id) |
| ix_referrals_id | — | — | CREATE INDEX ix_referrals_id ON referrals (id) |
| ix_room_tables_id | — | — | CREATE INDEX ix_room_tables_id ON room_tables (id) |
| ix_rooms_id | — | — | CREATE INDEX ix_rooms_id ON rooms (id) |
| ix_stripe_webhook_events_id | sì | — | CREATE INDEX ix_stripe_webhook_events_id ON stripe_webhook_events (id) |
| ix_super_admin_sessions_id | — | — | CREATE INDEX ix_super_admin_sessions_id ON super_admin_sessions (id) |
| ix_tokens_id | — | sì | CREATE INDEX ix_tokens_id ON tokens (id) |
| ix_tokens_token_hash | — | sì | CREATE INDEX ix_tokens_token_hash ON tokens (token_hash) |
| ix_video_jobs_id | — | — | CREATE INDEX ix_video_jobs_id ON video_jobs (id) |
| ix_whatsapp_automations_id | — | — | CREATE INDEX ix_whatsapp_automations_id ON whatsapp_automations (id) |
| ix_whatsapp_sessions_id | sì | — | CREATE INDEX ix_whatsapp_sessions_id ON whatsapp_sessions (id) |

## C. Spazio e statistiche per relazione

Rilievo delle 08:36 UTC. Dimensioni in KiB da pg_total_relation_size, pg_indexes_size e pg_relation_size. Il totale tabella include TOAST e indici. Le righe di indice ne spiegano una quota. Vive e morte sono stime. AV è il numero di autovacuum, le ultime due date indicano autovacuum e autoanalyze. Scansioni cumulative, U indica unicità incluse le PK. Le statistiche cambiano durante le letture.

### assonam · tabelle

| Relazione | Totale | Indici | Vive | Morte | AV | Ultimo AV | Ultimo AA |
|---|---|---|---|---|---|---|---|
| email_outbox | 299816 | 4000 | 9612 | 455 | 11 | 2026-12-12 | 2026-12-13 |
| whatsapp_webhook_events | 94056 | 45088 | 83946 | 3892 | 54 | 2026-12-06 | 2026-12-11 |
| operation_logs | 17448 | 3912 | 24526 | 0 | 4 | 2026-11-28 | 2026-12-11 |
| members | 9744 | 4560 | 9317 | 815 | 83 | 2026-12-12 | 2026-12-12 |
| whatsapp_messages | 8600 | 5392 | 12473 | 0 | 4 | 2026-11-24 | 2026-12-02 |
| membership_payments | 3928 | 1072 | 1121 | 80 | 23 | 2026-11-01 | 2026-12-19 |
| tokens | 3736 | 1760 | 10980 | 267 | 3 | 2026-11-28 | 2026-12-12 |
| annual_membership_terms | 3264 | 1800 | 9121 | 0 | 2 | 2026-11-07 | 2026-11-29 |
| google_wallet_passes | 1912 | 272 | 575 | 88 | 170 | 2026-12-18 | 2026-12-19 |
| whatsapp_chats | 1744 | 1280 | 2429 | 302 | 26 | 2026-12-01 | 2026-12-16 |
| member_documents | 1448 | 160 | 2108 | 166 | 0 | — | 2026-11-29 |
| marketing_consent_events | 1264 | 472 | 877 | 0 | 0 | — | 2026-12-11 |
| ingest_rate_limits | 1160 | 672 | 4101 | 37 | 83 | 2026-11-20 | 2026-12-19 |
| member_accounts | 848 | 136 | 1227 | 6 | 1 | 2026-12-13 | 2026-12-12 |
| affiliation_events | 840 | 192 | 152 | 68 | 0 | — | 2026-12-04 |
| member_payments | 688 | 208 | 1304 | 106 | 0 | — | 2026-11-06 |
| email_campaigns | 328 | 176 | 1 | 5 | 0 | — | — |
| whatsapp_connections | 312 | 112 | 2 | 30 | 75 | 2026-12-17 | 2026-12-18 |
| email_templates | 304 | 192 | 3 | 5 | 0 | — | — |
| bookings | 272 | 208 | 24 | 40 | 5 | 2026-05-28 | 2026-07-07 |
| org_admin_tokens | 272 | 136 | 622 | 48 | 0 | — | 2026-11-13 |
| affiliation_applications | 240 | 192 | 8 | 13 | 0 | — | — |
| org_admin_sessions | 232 | 160 | 102 | 44 | 1 | 2026-09-04 | 2026-12-15 |
| google_wallet_sync_jobs | 232 | 144 | 575 | 9 | 41 | 2026-12-17 | 2026-12-17 |
| accounting_events | 224 | 48 | 107 | 0 | 0 | — | 2026-11-06 |
| forms | 224 | 208 | 3 | 16 | 0 | — | — |
| booking_event_series | 208 | 192 | 6 | 6 | 0 | — | — |
| recharge_requests | 200 | 144 | 41 | 52 | 1 | 2026-07-20 | 2026-11-14 |
| admin_auth_challenges | 192 | 144 | 57 | 56 | 0 | — | 2026-12-12 |
| form_submissions | 192 | 144 | 21 | 25 | 0 | — | — |
| member_contact_changes | 192 | 176 | 5 | 4 | 0 | — | — |
| onboarding_tours | 192 | 80 | 436 | 50 | 0 | — | 2026-11-28 |
| super_admin_sessions | 184 | 128 | 49 | 12 | 2 | 2026-12-12 | 2026-12-12 |
| member_attendances | 176 | 160 | 53 | 0 | 0 | — | 2026-12-18 |
| org_admin_notifications | 168 | 112 | 82 | 52 | 0 | — | 2026-11-27 |
| booking_action_tokens | 160 | 144 | 36 | 3 | 0 | — | — |
| attendance_stations | 160 | 144 | 1 | 2 | 0 | — | — |
| form_fields | 160 | 112 | 38 | 1 | 3 | 2026-05-28 | 2026-05-28 |
| organizations | 152 | 80 | 73 | 19 | 0 | — | 2026-06-21 |
| accounting_allocations | 152 | 112 | 106 | 0 | 0 | — | 2026-11-06 |
| email_campaign_recipients | 144 | 128 | 1 | 4 | 0 | — | — |
| temporary_membership_purchases | 144 | 136 | 2 | 0 | 0 | — | — |
| accounting_documents | 144 | 128 | 0 | 0 | 0 | — | — |
| booking_events | 144 | 80 | 137 | 0 | 0 | — | 2026-05-28 |
| affiliation_documents | 136 | 80 | 18 | 13 | 0 | — | — |
| accounting_receipts | 136 | 80 | 107 | 0 | 0 | — | 2026-11-06 |
| accounting_folders | 128 | 80 | 0 | 0 | 0 | — | — |
| booking_event_time_slots | 128 | 112 | 28 | 13 | 0 | — | 2026-05-27 |
| referrals | 128 | 112 | 0 | 1 | 0 | — | — |
| room_tables | 128 | 112 | 20 | 23 | 0 | — | — |
| member_notifications | 128 | 112 | 2 | 0 | 0 | — | — |
| recharge_request_accounting_events | 128 | 80 | 30 | 0 | 0 | — | — |
| card_batches | 120 | 64 | 81 | 44 | 4 | 2026-10-25 | 2026-12-18 |
| whatsapp_automations | 112 | 96 | 5 | 4 | 0 | — | — |
| numbering_scopes | 112 | 96 | 0 | 0 | 0 | — | — |
| file_deletion_outbox | 112 | 64 | 52 | 48 | 1 | 2026-11-28 | 2026-11-28 |
| affiliate_communication_whatsapp | 96 | 80 | 1 | 2 | 0 | — | — |
| affiliation_people | 96 | 48 | 9 | 3 | 0 | — | — |
| video_jobs | 96 | 80 | 2 | 4 | 0 | — | — |
| admin_recovery_codes | 88 | 80 | 10 | 0 | 0 | — | — |
| organization_shared_document_assignments | 88 | 80 | 0 | 0 | 0 | — | — |
| member_bulk_runs | 88 | 80 | 4 | 3 | 0 | — | — |
| integration_api_keys | 80 | 64 | 4 | 14 | 0 | — | 2026-12-18 |
| admin_mfa_factors | 80 | 64 | 1 | 20 | 0 | — | 2026-12-13 |
| member_bulk_items | 80 | 64 | 4 | 2 | 0 | — | — |
| rooms | 80 | 64 | 7 | 5 | 0 | — | — |
| organization_shared_documents | 80 | 64 | 0 | 0 | 0 | — | — |
| stripe_webhook_events | 80 | 64 | 3 | 0 | 0 | — | — |
| accounting_categories | 80 | 64 | 0 | 0 | 0 | — | — |
| accounting_share_links | 64 | 56 | 0 | 0 | 0 | — | — |
| alembic_version | 64 | 16 | 1 | 1 | 1 | 2026-12-06 | 2026-12-06 |
| accounting_mutations | 64 | 48 | 8 | 0 | 0 | — | — |
| affiliate_communication_recipients | 64 | 48 | 1 | 0 | 0 | — | — |
| whatsapp_sessions | 64 | 48 | 4 | 37 | 0 | — | 2026-10-24 |
| affiliate_communications | 64 | 48 | 2 | 1 | 0 | — | — |
| member_bulk_requests | 56 | 48 | 1 | 0 | 0 | — | — |
| affiliate_communication_drafts | 48 | 32 | 1 | 3 | 0 | — | — |
| admin_users | 48 | 32 | 3 | 2 | 0 | — | — |
| affiliation_telegram_outbox | 48 | 32 | 1 | 2 | 0 | — | — |
| email_builder_assets | 48 | 40 | 0 | 0 | 0 | — | — |
| member_import_rows | 48 | 40 | 0 | 0 | 0 | — | — |
| annual_card_deactivation_runs | 40 | 32 | 0 | 0 | 0 | — | — |
| member_import_batches | 40 | 40 | 0 | 0 | 0 | — | — |
| card_movements | 32 | 16 | 6 | 0 | 0 | — | — |
| affiliate_communication_reads | 24 | 16 | 1 | 0 | 0 | — | — |
| super_admin_affiliation_notice_reads | 24 | 16 | 1 | 0 | 0 | — | — |
| org_capacity_alerts | 8 | 8 | 0 | 0 | 0 | — | — |

### assonam · indici

| Tabella | Indice | KiB | Scansioni | U |
|---|---|---|---|---|
| whatsapp_webhook_events | ix_whatsapp_webhook_events_dedupe_key | 10552 | 167128 | — |
| whatsapp_webhook_events | uq_whatsapp_webhook_events_dedupe_key | 10384 | 84614 | sì |
| whatsapp_webhook_events | ix_whatsapp_webhook_events_dispatch | 9328 | 258016 | — |
| whatsapp_webhook_events | whatsapp_webhook_events_pkey | 6368 | 335592 | sì |
| whatsapp_webhook_events | ix_whatsapp_webhook_events_next_retry_at | 4064 | 9181553 | — |
| tokens | idx_17187_ix_tokens_token_hash | 1360 | 2962 | — |
| whatsapp_messages | ix_whatsapp_messages_dedupe_key | 1240 | 9134 | sì |
| whatsapp_webhook_events | ix_whatsapp_webhook_events_instance_name | 1200 | 0 | — |
| whatsapp_webhook_events | ix_whatsapp_webhook_events_event_name | 1136 | 0 | — |
| whatsapp_webhook_events | ix_whatsapp_webhook_events_priority | 1120 | 0 | — |
| email_outbox | ix_email_outbox_dedupe_key | 1088 | 6434365 | — |
| operation_logs | idx_17213_ix_operation_logs_id | 1040 | 27 | sì |
| whatsapp_webhook_events | ix_whatsapp_webhook_events_status | 888 | 27285317 | — |
| members | idx_17243_sqlite_autoindex_members_2 | 880 | 89634 | sì |
| whatsapp_messages | ix_whatsapp_messages_connection_external_message | 832 | 1 | — |
| members | uq_members_org_year_lower_email_active | 768 | 5536 | sì |
| email_outbox | email_outbox_pkey | 752 | 26199 | sì |
| whatsapp_messages | ix_whatsapp_messages_external_message_id | 736 | 25247 | — |
| email_outbox | ix_email_outbox_dispatch | 704 | 5670583 | — |
| whatsapp_messages | ix_whatsapp_messages_chat_created_at | 640 | 1359 | — |
| email_outbox | ix_email_outbox_to_email | 592 | 23 | — |
| members | idx_17243_ix_members_email | 576 | 7 | — |
| members | uix_org_card | 512 | 4257 | sì |
| operation_logs | idx_17213_ix_operation_logs_entity_type | 456 | 108 | — |
| annual_membership_terms | uq_annual_membership_terms_active_org_year_card | 448 | 25 | sì |
| operation_logs | ix_operation_logs_org_id | 416 | 39 | — |
| email_outbox | ix_email_outbox_next_retry_at | 416 | 6565247 | — |
| operation_logs | idx_17213_ix_operation_logs_action | 408 | 118 | — |
| tokens | idx_17187_ix_tokens_id | 400 | 1575 | sì |
| operation_logs | ix_operation_logs_category | 384 | 1 | — |
| operation_logs | idx_17213_ix_operation_logs_actor_member_id | 360 | 189 | — |
| members | idx_17243_ix_members_id | 352 | 1458487 | sì |
| operation_logs | ix_operation_logs_request_id | 344 | 2 | — |
| whatsapp_messages | ix_whatsapp_messages_created_at | 344 | 9 | — |
| operation_logs | ix_operation_logs_outcome | 336 | 0 | — |
| whatsapp_messages | ix_whatsapp_messages_id | 336 | 1834 | — |
| whatsapp_messages | whatsapp_messages_pkey | 320 | 1 | sì |
| ingest_rate_limits | idx_17234_sqlite_autoindex_ingest_rate_limits_1 | 320 | 25214 | sì |
| whatsapp_chats | ix_whatsapp_chats_connection_last_message_at | 296 | 22 | — |
| annual_membership_terms | annual_membership_terms_pkey | 216 | 8508 | sì |
| annual_membership_terms | ix_annual_membership_terms_member_id | 216 | 135782 | — |
| annual_membership_terms | uq_annual_membership_terms_member_year | 216 | 3642934 | sì |
| whatsapp_chats | uq_whatsapp_chats_connection_external_chat | 200 | 189 | sì |
| whatsapp_chats | ix_whatsapp_chats_last_message_at | 192 | 0 | — |
| members | idx_17243_ix_members_org_deleted | 176 | 18053 | — |
| members | idx_17243_ix_members_org_status | 176 | 50059 | — |
| whatsapp_chats | ix_whatsapp_chats_external_chat_id | 176 | 2173 | — |
| members | ix_members_account_id | 168 | 385 | — |
| ingest_rate_limits | idx_17234_ix_ingest_rate_limits_client_ip | 168 | 161 | — |
| whatsapp_messages | ix_whatsapp_messages_chat_id | 160 | 11592871 | — |
| members | ix_members_numbering_scope_id | 160 | 5 | — |
| whatsapp_messages | ix_whatsapp_messages_status | 152 | 5808093 | — |
| members | ix_members_payment_status | 152 | 6 | — |
| email_outbox | ix_email_outbox_email_type | 152 | 9 | — |
| members | ix_members_valid_until | 144 | 30597 | — |
| members | idx_17243_ix_members_card_year_deleted | 136 | 2563 | — |
| email_outbox | ix_email_outbox_priority | 136 | 0 | — |
| members | ix_members_import_batch_id | 136 | 1 | — |
| whatsapp_messages | ix_whatsapp_messages_org_id | 128 | 3 | — |
| marketing_consent_events | ix_marketing_consent_events_subject_ref_hash | 128 | 0 | — |
| annual_membership_terms | ix_annual_membership_terms_org_id | 128 | 1037 | — |
| members | ix_members_marketing_email_consent | 128 | 0 | — |
| whatsapp_messages | ix_whatsapp_messages_direction | 128 | 1 | — |
| whatsapp_messages | ix_whatsapp_messages_connection_id | 128 | 125 | — |
| annual_membership_terms | ix_annual_membership_terms_org_year_status | 120 | 505226 | — |
| email_outbox | ix_email_outbox_status | 112 | 14025196 | — |
| whatsapp_messages | ix_whatsapp_messages_fallback_email_outbox_id | 112 | 2 | — |
| whatsapp_messages | ix_whatsapp_messages_next_retry_at | 112 | 0 | — |
| marketing_consent_events | ix_marketing_consent_events_email_hash | 112 | 0 | — |
| whatsapp_chats | ix_whatsapp_chats_id | 112 | 11640958 | — |
| whatsapp_chats | whatsapp_chats_pkey | 112 | 3 | sì |
| ingest_rate_limits | idx_17234_ingest_rate_limits_pkey | 112 | 20815 | sì |
| annual_membership_terms | ix_annual_membership_terms_batch_id | 104 | 74934 | — |
| membership_payments | ix_membership_payments_status_token_hash | 104 | 0 | — |
| membership_payments | membership_payments_checkout_reference_key | 104 | 2 | sì |
| membership_payments | ix_membership_payments_org_member_status | 104 | 890 | — |
| org_admin_tokens | idx_17192_ix_org_admin_tokens_token_hash | 104 | 151 | — |
| membership_payments | ix_membership_payments_sumup_checkout_id | 88 | 904 | — |
| member_accounts | ix_member_accounts_email | 88 | 4 | — |
| annual_membership_terms | ix_annual_membership_terms_membership_year | 88 | 1172090 | — |
| member_documents | idx_17182_ix_member_documents_member_status | 88 | 613953 | — |
| annual_membership_terms | ix_annual_membership_terms_valid_through | 88 | 47449 | — |
| annual_membership_terms | ix_annual_membership_terms_status | 88 | 131208 | — |
| google_wallet_passes | google_wallet_passes_object_id_key | 88 | 580 | sì |
| annual_membership_terms | ix_annual_membership_terms_numbering_scope_id | 88 | 1 | — |
| membership_payments | ix_membership_payments_term_status | 88 | 882 | — |
| marketing_consent_events | ix_marketing_consent_events_org_action_time | 80 | 0 | — |
| membership_payments | ix_membership_payments_reservation_reconcile | 80 | 146081 | — |
| member_documents | idx_17182_ix_member_documents_id | 72 | 362 | sì |
| membership_payments | ix_membership_payments_term_created_id | 72 | 3902 | — |
| ingest_rate_limits | idx_17234_ix_ingest_rate_limits_org_slug | 72 | 509 | — |
| affiliation_events | affiliation_events_pkey | 64 | 24 | sì |
| membership_payments | ix_membership_payments_annual_term_id | 64 | 12 | — |
| affiliation_events | ix_affiliation_events_created_at | 64 | 0 | — |
| membership_payments | ix_membership_payments_socio_id | 64 | 320625 | — |
| member_payments | uq_member_payments_membership_payment_id | 56 | 242 | sì |
| member_payments | idx_17218_ix_member_payments_org_id | 56 | 13 | — |
| membership_payments | membership_payments_pkey | 56 | 2735618 | sì |
| google_wallet_sync_jobs | ix_wallet_sync_dispatch | 56 | 382020 | — |
| whatsapp_chats | ix_whatsapp_chats_org_id | 48 | 2 | — |
| member_payments | idx_17218_ix_member_payments_member_id | 48 | 320241 | — |
| whatsapp_chats | ix_whatsapp_chats_connection_id | 48 | 56009 | — |
| member_accounts | member_accounts_pkey | 48 | 4665 | sì |
| member_payments | idx_17218_ix_member_payments_id | 48 | 643 | sì |
| onboarding_tours | idx_17223_sqlite_autoindex_onboarding_tours_1 | 48 | 886 | sì |
| google_wallet_passes | ix_google_wallet_passes_next_check_at | 48 | 1000084 | — |
| marketing_consent_events | ix_marketing_consent_events_occurred_at | 40 | 0 | — |
| google_wallet_passes | ix_google_wallet_passes_member_id | 40 | 418381 | — |
| marketing_consent_events | marketing_consent_events_pkey | 40 | 0 | sì |
| membership_payments | ix_membership_payments_status | 40 | 5 | — |
| google_wallet_passes | google_wallet_passes_pkey | 40 | 35774 | sì |
| marketing_consent_events | ix_marketing_consent_events_id | 40 | 0 | — |
| membership_payments | ix_membership_payments_source | 32 | 2 | — |
| membership_payments | ix_membership_payments_application_id | 32 | 0 | — |
| onboarding_tours | idx_17223_ix_onboarding_tours_id | 32 | 235 | sì |
| membership_payments | ix_membership_payments_org_id | 32 | 2506 | — |
| membership_payments | ix_membership_payments_payment_kind | 32 | 0 | — |
| org_admin_tokens | idx_17192_ix_org_admin_tokens_id | 32 | 93 | sì |
| membership_payments | ix_membership_payments_membership_year | 32 | 1 | — |
| google_wallet_sync_jobs | google_wallet_sync_jobs_pkey | 32 | 4641 | sì |
| org_admin_sessions | ix_org_admin_sessions_token_hash | 32 | 82690 | sì |
| google_wallet_sync_jobs | google_wallet_sync_jobs_pass_id_key | 32 | 2630 | sì |
| admin_auth_challenges | ix_admin_auth_challenges_token_hash | 32 | 21 | sì |
| affiliation_events | ix_affiliation_events_event_type | 32 | 1497 | — |
| affiliation_events | ix_affiliation_events_application_id | 32 | 121 | — |
| admin_auth_challenges | admin_auth_challenges_token_hash_key | 32 | 0 | sì |
| org_admin_sessions | org_admin_sessions_token_hash_key | 32 | 63 | sì |
| bookings | ix_bookings_table_id | 16 | 14 | — |
| bookings | ix_bookings_created_at | 16 | 0 | — |
| booking_events | ix_booking_events_booking_id | 16 | 1703888 | — |
| booking_events | ix_booking_events_event_type | 16 | 61 | — |
| booking_events | ix_booking_events_created_at | 16 | 0 | — |
| booking_events | ix_booking_events_created_by_user_id | 16 | 0 | — |
| rooms | rooms_pkey | 16 | 3768 | sì |
| room_tables | room_tables_pkey | 16 | 1531 | sì |
| room_tables | uq_room_tables_room_name | 16 | 0 | sì |
| rooms | ix_rooms_association_id | 16 | 215 | — |
| rooms | ix_rooms_is_active | 16 | 0 | — |
| rooms | ix_rooms_created_at | 16 | 0 | — |
| room_tables | ix_room_tables_association_id | 16 | 2 | — |
| room_tables | ix_room_tables_room_id | 16 | 1394 | — |
| room_tables | ix_room_tables_is_active | 16 | 0 | — |
| room_tables | ix_room_tables_is_out_of_service | 16 | 0 | — |
| room_tables | ix_room_tables_created_at | 16 | 0 | — |
| stripe_webhook_events | stripe_webhook_events_pkey | 16 | 0 | sì |
| stripe_webhook_events | ix_stripe_webhook_events_event_type | 16 | 0 | — |
| stripe_webhook_events | ix_stripe_webhook_events_id | 16 | 0 | — |
| stripe_webhook_events | ix_stripe_webhook_events_event_id | 16 | 3 | sì |
| organizations | uq_organizations_stripe_connected_account_id | 16 | 0 | sì |
| accounting_folders | accounting_folders_pkey | 16 | 0 | sì |
| accounting_folders | ix_accounting_folders_year | 16 | 0 | — |
| accounting_folders | ix_accounting_folders_org_id | 16 | 0 | — |
| accounting_folders | ix_accounting_folders_id | 16 | 0 | — |
| accounting_folders | ix_accounting_folders_slug | 16 | 0 | sì |
| accounting_categories | accounting_categories_pkey | 16 | 0 | sì |
| accounting_categories | ix_accounting_categories_id | 16 | 300 | — |
| accounting_categories | ix_accounting_categories_org_id | 16 | 52 | — |
| accounting_categories | ix_accounting_categories_code | 16 | 3177 | sì |
| accounting_documents | accounting_documents_pkey | 16 | 0 | sì |
| accounting_documents | uq_accounting_documents_legacy_shared_org | 16 | 0 | sì |
| accounting_documents | ix_accounting_documents_org_id | 16 | 52 | — |
| accounting_documents | ix_accounting_documents_folder_id | 16 | 0 | — |
| accounting_documents | ix_accounting_documents_created_at | 16 | 0 | — |
| accounting_documents | ix_accounting_documents_category_id | 16 | 0 | — |
| accounting_documents | ix_accounting_documents_id | 16 | 0 | — |
| accounting_documents | ix_accounting_documents_legacy_shared_document_id | 16 | 0 | — |
| email_templates | ix_email_templates_linked_form_id | 16 | 0 | — |
| email_campaigns | ix_email_campaigns_linked_form_id | 16 | 0 | — |
| numbering_scopes | numbering_scopes_pkey | 16 | 0 | sì |
| numbering_scopes | ix_numbering_scopes_is_system | 16 | 0 | — |
| numbering_scopes | ix_numbering_scopes_owner_org_id | 16 | 4 | — |
| numbering_scopes | ix_numbering_scopes_id | 16 | 171997 | — |
| numbering_scopes | ix_numbering_scopes_scope_type | 16 | 1 | — |
| numbering_scopes | ix_numbering_scopes_name | 16 | 474 | sì |
| organizations | ix_organizations_numbering_scope_id | 16 | 0 | — |
| card_batches | ix_card_batches_numbering_scope_id | 16 | 0 | — |
| whatsapp_connections | whatsapp_connections_pkey | 16 | 0 | sì |
| whatsapp_connections | ix_whatsapp_connections_org_id | 16 | 12 | sì |
| whatsapp_connections | ix_whatsapp_connections_instance_name | 16 | 0 | sì |
| whatsapp_connections | ix_whatsapp_connections_id | 16 | 23232412 | — |
| whatsapp_connections | ix_whatsapp_connections_status | 16 | 0 | — |
| whatsapp_automations | whatsapp_automations_pkey | 16 | 17 | sì |
| whatsapp_automations | ix_whatsapp_automations_association_id | 16 | 56 | — |
| whatsapp_automations | ix_whatsapp_automations_created_at | 16 | 0 | — |
| whatsapp_automations | ix_whatsapp_automations_created_by_user_id | 16 | 0 | — |
| whatsapp_automations | ix_whatsapp_automations_form_id | 16 | 2979 | — |
| whatsapp_automations | ix_whatsapp_automations_is_active | 16 | 0 | — |
| form_submissions | ix_form_submissions_reviewed_by_admin_id | 16 | 0 | — |
| email_templates | ix_email_templates_template_type | 16 | 0 | — |
| email_templates | ix_email_templates_editor_status | 16 | 0 | — |
| email_campaigns | ix_email_campaigns_source_template_id | 16 | 0 | — |
| email_campaigns | ix_email_campaigns_editor_status | 16 | 0 | — |
| recharge_requests | ix_recharge_requests_card_batch_id | 16 | 1406 | — |
| forms | ix_forms_survey_post_event_enabled | 16 | 0 | — |
| org_admin_sessions | org_admin_sessions_pkey | 16 | 0 | sì |
| org_admin_sessions | ix_org_admin_sessions_admin_id | 16 | 0 | — |
| org_admin_sessions | ix_org_admin_sessions_expires_at | 16 | 0 | — |
| org_admin_sessions | ix_org_admin_sessions_id | 16 | 49 | — |
| org_admin_sessions | ix_org_admin_sessions_revoked_at | 16 | 0 | — |
| booking_action_tokens | booking_action_tokens_pkey | 16 | 0 | sì |
| booking_action_tokens | booking_action_tokens_token_hash_key | 16 | 0 | sì |
| booking_action_tokens | ix_booking_action_tokens_id | 16 | 5 | — |
| booking_action_tokens | ix_booking_action_tokens_booking_id | 16 | 0 | — |
| booking_action_tokens | ix_booking_action_tokens_action | 16 | 0 | — |
| booking_action_tokens | ix_booking_action_tokens_token_hash | 16 | 34 | — |
| booking_action_tokens | ix_booking_action_tokens_expires_at | 16 | 0 | — |
| booking_action_tokens | ix_booking_action_tokens_used_at | 16 | 0 | — |
| booking_action_tokens | ix_booking_action_tokens_created_at | 16 | 0 | — |
| booking_event_series | booking_event_series_pkey | 16 | 0 | sì |
| booking_event_series | ix_booking_event_series_id | 16 | 7 | — |
| booking_event_series | ix_booking_event_series_association_id | 16 | 0 | — |
| booking_event_series | ix_booking_event_series_recurrence_type | 16 | 0 | — |
| booking_event_series | ix_booking_event_series_weekday | 16 | 0 | — |
| booking_event_series | ix_booking_event_series_event_date | 16 | 0 | — |
| booking_event_series | ix_booking_event_series_is_active | 16 | 0 | — |
| booking_event_series | ix_booking_event_series_created_at | 16 | 0 | — |
| booking_event_series | ix_booking_event_series_org_active_weekday | 16 | 0 | — |
| booking_event_series | ix_booking_event_series_org_active_date | 16 | 8 | — |
| booking_event_time_slots | booking_event_time_slots_pkey | 16 | 0 | sì |
| booking_event_time_slots | ix_booking_event_time_slots_id | 16 | 13 | — |
| booking_event_time_slots | ix_booking_event_time_slots_series_id | 16 | 147 | — |
| booking_event_time_slots | ix_booking_event_time_slots_start_time | 16 | 0 | — |
| booking_event_time_slots | ix_booking_event_time_slots_is_active | 16 | 0 | — |
| booking_event_time_slots | ix_booking_event_time_slots_sort_order | 16 | 0 | — |
| booking_event_time_slots | ix_booking_event_time_slots_created_at | 16 | 0 | — |
| booking_event_series | ix_booking_event_series_is_default | 16 | 0 | — |
| bookings | ix_bookings_member_id | 16 | 0 | — |
| booking_event_series | ix_booking_event_series_is_closed | 16 | 0 | — |
| whatsapp_connections | ix_whatsapp_connections_provider | 16 | 0 | — |
| whatsapp_connections | ix_whatsapp_connections_provider_instance_id | 16 | 0 | — |
| affiliation_applications | ix_affiliation_applications_public_token_hash | 16 | 0 | sì |
| marketing_consent_events | ix_marketing_consent_events_association_id | 16 | 0 | — |
| marketing_consent_events | ix_marketing_consent_events_event_action | 16 | 0 | — |
| file_deletion_outbox | file_deletion_outbox_pkey | 16 | 68 | sì |
| file_deletion_outbox | ix_file_deletion_outbox_status | 16 | 0 | — |
| file_deletion_outbox | ix_file_deletion_outbox_next_retry_at | 16 | 355543 | — |
| file_deletion_outbox | ix_file_deletion_outbox_dispatch | 16 | 7032795 | — |
| email_campaigns | ix_email_campaigns_template_type | 16 | 0 | — |
| admin_mfa_factors | admin_mfa_factors_pkey | 16 | 50 | sì |
| admin_mfa_factors | admin_mfa_factors_admin_id_key | 16 | 0 | sì |
| admin_mfa_factors | ix_admin_mfa_factors_admin_id | 16 | 5119 | sì |
| admin_mfa_factors | ix_admin_mfa_factors_status | 16 | 28433 | — |
| admin_recovery_codes | admin_recovery_codes_pkey | 16 | 0 | sì |
| admin_recovery_codes | uq_admin_recovery_code_hash | 16 | 2 | sì |
| admin_recovery_codes | ix_admin_recovery_codes_admin_id | 16 | 0 | — |
| admin_recovery_codes | ix_admin_recovery_codes_code_hash | 16 | 0 | — |
| admin_recovery_codes | ix_admin_recovery_codes_used_at | 16 | 501 | — |
| super_admin_sessions | super_admin_sessions_pkey | 16 | 26 | sì |
| super_admin_sessions | super_admin_sessions_token_hash_key | 16 | 0 | sì |
| super_admin_sessions | ix_super_admin_sessions_admin_id | 16 | 11 | — |
| super_admin_sessions | ix_super_admin_sessions_token_hash | 16 | 751 | sì |
| super_admin_sessions | ix_super_admin_sessions_idle_expires_at | 16 | 21 | — |
| super_admin_sessions | ix_super_admin_sessions_absolute_expires_at | 16 | 18 | — |
| super_admin_sessions | ix_super_admin_sessions_revoked_at | 16 | 0 | — |
| super_admin_sessions | ix_super_admin_sessions_mfa_verified_at | 16 | 0 | — |
| admin_auth_challenges | admin_auth_challenges_pkey | 16 | 21 | sì |
| admin_auth_challenges | ix_admin_auth_challenges_admin_id | 16 | 0 | — |
| admin_auth_challenges | ix_admin_auth_challenges_purpose | 16 | 0 | — |
| admin_auth_challenges | ix_admin_auth_challenges_expires_at | 16 | 0 | — |
| admin_auth_challenges | ix_admin_auth_challenges_consumed_at | 16 | 25 | — |
| member_notifications | member_notifications_pkey | 16 | 0 | sì |
| member_notifications | ix_member_notifications_member_id | 16 | 4 | — |
| member_notifications | ix_member_notifications_org_id | 16 | 1918 | — |
| member_notifications | ix_member_notifications_type | 16 | 0 | — |
| member_notifications | ix_member_notifications_is_read | 16 | 0 | — |
| member_notifications | ix_member_notifications_dedupe_key | 16 | 3 | sì |
| member_notifications | ix_member_notifications_created_at | 16 | 0 | — |
| recharge_requests | uq_recharge_requests_org_idempotency_key | 16 | 96 | sì |
| recharge_requests | ix_recharge_requests_source | 16 | 0 | — |
| recharge_requests | ix_recharge_requests_requested_by_admin_id | 16 | 0 | — |
| recharge_requests | ix_recharge_requests_billing_status | 16 | 0 | — |
| recharge_request_accounting_events | recharge_request_accounting_events_pkey | 16 | 0 | sì |
| recharge_request_accounting_events | ix_recharge_request_accounting_events_id | 16 | 0 | — |
| recharge_request_accounting_events | ix_recharge_request_accounting_events_request_id | 16 | 32 | — |
| recharge_request_accounting_events | ix_recharge_request_accounting_events_actor_admin_id | 16 | 0 | — |
| recharge_request_accounting_events | ix_recharge_request_accounting_events_created_at | 16 | 0 | — |
| org_admin_sessions | ix_org_admin_sessions_mfa_verified_at | 16 | 0 | — |
| member_contact_changes | member_contact_changes_pkey | 16 | 7 | sì |
| member_contact_changes | member_contact_changes_token_hash_key | 16 | 0 | sì |
| member_contact_changes | member_contact_changes_authorization_token_hash_key | 16 | 0 | sì |
| member_contact_changes | ix_member_contact_changes_member_id | 16 | 0 | — |
| member_contact_changes | ix_member_contact_changes_org_id | 16 | 2 | — |
| member_contact_changes | ix_member_contact_changes_field | 16 | 0 | — |
| member_contact_changes | ix_member_contact_changes_token_hash | 16 | 0 | sì |
| member_contact_changes | ix_member_contact_changes_authorization_token_hash | 16 | 0 | sì |
| member_contact_changes | ix_member_contact_changes_status | 16 | 4 | — |
| member_contact_changes | ix_member_contact_changes_expires_at | 16 | 0 | — |
| member_contact_changes | ix_member_contact_changes_member_field_status | 16 | 310 | — |
| affiliate_communication_drafts | ix_affiliate_communication_drafts_owner_updated | 16 | 31 | — |
| organizations | idx_17175_ix_organizations_name | 16 | 0 | — |
| organizations | idx_17175_ix_organizations_slug | 16 | 0 | sì |
| card_batches | idx_17240_ix_card_batches_org | 16 | 156125 | — |
| integration_api_keys | idx_17228_ix_integration_api_keys_org_id | 16 | 4 | — |
| video_jobs | ix_video_jobs_status_requested_at | 16 | 4032946 | — |
| organization_shared_documents | ix_organization_shared_documents_created_at | 16 | 31 | — |
| organization_shared_documents | ix_organization_shared_documents_id | 16 | 722 | — |
| organization_shared_documents | ix_organization_shared_documents_kind | 16 | 275 | — |
| organization_shared_document_assignments | organization_shared_document_assignments_pkey | 16 | 0 | sì |
| organization_shared_document_assignments | uq_org_shared_document_assignment | 16 | 1 | sì |
| organization_shared_document_assignments | ix_organization_shared_document_assignments_document_id | 16 | 875 | — |
| organization_shared_document_assignments | ix_organization_shared_document_assignments_association_id | 16 | 67 | — |
| organization_shared_document_assignments | ix_organization_shared_document_assignments_id | 16 | 0 | — |
| email_campaigns | email_campaigns_pkey | 16 | 0 | sì |
| email_campaigns | ix_email_campaigns_created_at | 16 | 0 | — |
| email_campaigns | ix_email_campaigns_status | 16 | 0 | — |
| email_campaigns | ix_email_campaigns_association_id | 16 | 0 | — |
| email_campaigns | ix_email_campaigns_created_by_user_id | 16 | 0 | — |
| email_campaigns | ix_email_campaigns_audience_type | 16 | 0 | — |
| email_campaigns | ix_email_campaigns_id | 16 | 0 | — |
| email_campaign_recipients | email_campaign_recipients_pkey | 16 | 0 | sì |
| email_campaign_recipients | ix_email_campaign_recipients_user_id | 16 | 77 | — |
| email_campaign_recipients | ix_email_campaign_recipients_association_id | 16 | 127 | — |
| email_campaign_recipients | ix_email_campaign_recipients_campaign_id | 16 | 766 | — |
| email_campaign_recipients | ix_email_campaign_recipients_id | 16 | 4 | — |
| email_campaign_recipients | ix_email_campaign_recipients_delivery_status | 16 | 0 | — |
| email_campaign_recipients | ix_email_campaign_recipients_created_at | 16 | 0 | — |
| integration_api_keys | idx_17228_ix_integration_api_keys_key_hash | 16 | 0 | — |
| organizations | idx_17175_ix_organizations_id | 16 | 29146877 | sì |
| admin_users | idx_17202_ix_admin_users_id | 16 | 96 | sì |
| card_batches | idx_17240_ix_card_batches_id | 16 | 59453 | sì |
| whatsapp_sessions | whatsapp_sessions_pkey | 16 | 0 | sì |
| whatsapp_sessions | ix_whatsapp_sessions_wa_from | 16 | 54 | sì |
| whatsapp_sessions | ix_whatsapp_sessions_id | 16 | 50 | — |
| recharge_requests | recharge_requests_pkey | 16 | 0 | sì |
| recharge_requests | ix_recharge_requests_id | 16 | 0 | — |
| referrals | ix_referrals_wheel_spun_by_org_admin_id | 16 | 0 | — |
| email_campaign_recipients | ix_email_campaign_recipients_recipient_email | 16 | 0 | — |
| email_templates | email_templates_pkey | 16 | 0 | sì |
| email_templates | ix_email_templates_channel | 16 | 0 | — |
| email_templates | ix_email_templates_id | 16 | 0 | — |
| email_templates | ix_email_templates_category | 16 | 0 | — |
| email_templates | ix_email_templates_created_at | 16 | 0 | — |
| email_templates | ix_email_templates_is_active | 16 | 0 | — |
| email_templates | ix_email_templates_is_system | 16 | 0 | — |
| email_templates | ix_email_templates_association_id | 16 | 0 | — |
| email_templates | ix_email_templates_created_by_user_id | 16 | 0 | — |
| forms | forms_pkey | 16 | 0 | sì |
| forms | ix_forms_is_active | 16 | 0 | — |
| forms | ix_forms_created_by_user_id | 16 | 0 | — |
| forms | ix_forms_visibility | 16 | 0 | — |
| forms | ix_forms_created_at | 16 | 0 | — |
| forms | ix_forms_public_slug | 16 | 0 | sì |
| forms | ix_forms_id | 16 | 16 | — |
| forms | ix_forms_association_id | 16 | 0 | — |
| card_batches | idx_17240_ix_card_batches_org_year_released | 16 | 0 | — |
| integration_api_keys | idx_17228_sqlite_autoindex_integration_api_keys_1 | 16 | 0 | sì |
| alembic_version | idx_17197_sqlite_autoindex_alembic_version_1 | 16 | 0 | sì |
| card_movements | idx_17208_ix_card_movements_id | 16 | 0 | sì |
| recharge_requests | ix_recharge_requests_association_id | 16 | 0 | — |
| recharge_requests | ix_recharge_requests_status | 16 | 0 | — |
| affiliation_applications | ix_affiliation_applications_normalized_applicant_email | 16 | 0 | — |
| affiliation_applications | ix_affiliation_applications_normalized_org_name | 16 | 0 | — |
| affiliation_applications | uq_affiliation_applications_active_idempotency_key | 16 | 0 | sì |
| org_admin_notifications | org_admin_notifications_pkey | 16 | 65 | sì |
| org_admin_notifications | ix_org_admin_notifications_admin_user_id | 16 | 2160 | — |
| org_admin_notifications | ix_org_admin_notifications_org_id | 16 | 2 | — |
| org_admin_notifications | ix_org_admin_notifications_type | 16 | 0 | — |
| org_admin_notifications | ix_org_admin_notifications_is_read | 16 | 0 | — |
| org_admin_notifications | ix_org_admin_notifications_created_at | 16 | 0 | — |
| form_fields | form_fields_pkey | 16 | 0 | sì |
| form_fields | uq_form_fields_form_key | 16 | 0 | sì |
| form_fields | ix_form_fields_field_type | 16 | 0 | — |
| form_fields | ix_form_fields_id | 16 | 0 | — |
| form_fields | ix_form_fields_form_id | 16 | 0 | — |
| form_fields | ix_form_fields_form_sort | 16 | 0 | — |
| form_fields | ix_form_fields_sort_order | 16 | 0 | — |
| form_submissions | form_submissions_pkey | 16 | 0 | sì |
| form_submissions | ix_form_submissions_id | 16 | 36 | — |
| form_submissions | ix_form_submissions_submitted_by_user_id | 16 | 0 | — |
| form_submissions | ix_form_submissions_form_id | 16 | 0 | — |
| form_submissions | ix_form_submissions_association_id | 16 | 0 | — |
| form_submissions | ix_form_submissions_status | 16 | 0 | — |
| form_submissions | ix_form_submissions_submitted_at | 16 | 0 | — |
| affiliation_applications | affiliation_applications_pkey | 16 | 2998 | sì |
| integration_api_keys | idx_17228_integration_api_keys_pkey | 16 | 2 | sì |
| affiliation_applications | uq_affiliation_applications_public_token | 16 | 0 | sì |
| affiliation_people | affiliation_people_pkey | 16 | 0 | sì |
| affiliation_people | uix_affiliation_people_application_role | 16 | 0 | sì |
| affiliation_documents | affiliation_documents_pkey | 16 | 0 | sì |
| video_jobs | video_jobs_pkey | 16 | 11 | sì |
| affiliation_applications | ix_affiliation_applications_public_token | 16 | 0 | sì |
| affiliation_applications | ix_affiliation_applications_status | 16 | 0 | — |
| affiliation_applications | ix_affiliation_applications_docs_status | 16 | 0 | — |
| affiliation_applications | ix_affiliation_applications_payment_status | 16 | 0 | — |
| affiliation_applications | ix_affiliation_applications_applicant_email | 16 | 0 | — |
| affiliation_applications | ix_affiliation_applications_stripe_checkout_session_id | 16 | 0 | — |
| affiliation_people | ix_affiliation_people_application_id | 16 | 0 | — |
| affiliation_documents | ix_affiliation_documents_application_id | 16 | 0 | — |
| affiliation_documents | ix_affiliation_documents_doc_type | 16 | 0 | — |
| affiliation_documents | ix_affiliation_documents_status | 16 | 0 | — |
| affiliation_documents | ix_affiliation_documents_application_doc_type_uploaded | 16 | 0 | — |
| video_jobs | ix_video_jobs_application_id | 16 | 222 | — |
| video_jobs | ix_video_jobs_mode | 16 | 0 | — |
| video_jobs | ix_video_jobs_status | 16 | 0 | — |
| referrals | referrals_pkey | 16 | 0 | sì |
| referrals | uq_referrals_application_id | 16 | 0 | sì |
| referrals | ix_referrals_referrer_org_id | 16 | 0 | — |
| referrals | ix_referrals_application_id | 16 | 0 | sì |
| referrals | ix_referrals_status | 16 | 0 | — |
| referrals | ix_referrals_created_at | 16 | 0 | — |
| organization_shared_documents | organization_shared_documents_pkey | 16 | 0 | sì |
| forms | ix_forms_admin_notification_template_id | 16 | 0 | — |
| forms | ix_forms_user_confirmation_template_id | 16 | 0 | — |
| forms | ix_forms_form_type | 16 | 0 | — |
| forms | ix_forms_booking_enabled | 16 | 0 | — |
| bookings | bookings_pkey | 16 | 573 | sì |
| booking_events | booking_events_pkey | 16 | 2 | sì |
| bookings | ix_bookings_association_id | 16 | 13742 | — |
| bookings | ix_bookings_form_id | 16 | 3847 | — |
| bookings | ix_bookings_submission_id | 16 | 314 | — |
| bookings | ix_bookings_status | 16 | 757158 | — |
| bookings | ix_bookings_customer_email | 16 | 0 | — |
| bookings | ix_bookings_booking_date | 16 | 78 | — |
| bookings | ix_bookings_booking_time | 16 | 0 | — |
| bookings | ix_bookings_room_id | 16 | 291 | — |
| accounting_events | accounting_events_pkey | 16 | 0 | sì |
| accounting_events | ix_accounting_events_org_id | 16 | 70 | — |
| accounting_events | ix_accounting_events_receipt_id | 16 | 263 | — |
| accounting_mutations | accounting_mutations_pkey | 16 | 0 | sì |
| accounting_mutations | uq_accounting_mutation_org_key | 16 | 0 | sì |
| accounting_mutations | ix_accounting_mutations_org_id | 16 | 10 | — |
| member_bulk_runs | member_bulk_runs_pkey | 16 | 14 | sì |
| member_bulk_runs | uq_member_bulk_runs_actor_request | 16 | 0 | sì |
| member_bulk_runs | ix_member_bulk_runs_org_id | 16 | 0 | — |
| member_bulk_runs | ix_member_bulk_runs_created_by_admin_id | 16 | 0 | — |
| member_bulk_runs | ix_member_bulk_runs_org_created | 16 | 23 | — |
| member_bulk_items | member_bulk_items_pkey | 16 | 4 | sì |
| member_bulk_items | uq_member_bulk_items_run_member | 16 | 0 | sì |
| member_bulk_items | ix_member_bulk_items_run_id | 16 | 0 | — |
| member_bulk_items | ix_member_bulk_items_run_status_id | 16 | 25 | — |
| member_bulk_requests | member_bulk_requests_pkey | 16 | 0 | sì |
| member_bulk_requests | uq_member_bulk_requests_run_key | 16 | 0 | sì |
| member_bulk_requests | ix_member_bulk_requests_run_id | 16 | 1 | — |
| affiliate_communication_whatsapp | affiliate_communication_whatsapp_pkey | 16 | 3 | sì |
| affiliate_communication_whatsapp | uq_central_whatsapp_recipient | 16 | 0 | sì |
| affiliate_communication_whatsapp | ix_affiliate_communication_whatsapp_communication_id | 16 | 29 | — |
| affiliate_communication_whatsapp | ix_affiliate_communication_whatsapp_organization_id | 16 | 3 | — |
| affiliate_communication_whatsapp | ix_central_whatsapp_dispatch | 16 | 1516001 | — |
| affiliation_telegram_outbox | affiliation_telegram_outbox_pkey | 16 | 3 | sì |
| affiliation_telegram_outbox | ix_affiliation_telegram_outbox_available_at | 16 | 405814 | — |
| super_admin_affiliation_notice_reads | super_admin_affiliation_notice_reads_pkey | 16 | 393 | sì |
| affiliate_communication_drafts | affiliate_communication_drafts_pkey | 16 | 7 | sì |
| admin_users | idx_17202_ix_admin_users_email | 16 | 0 | sì |
| member_attendances | member_attendances_pkey | 16 | 10 | sì |
| member_attendances | uq_member_attendance_org_member_day | 16 | 47 | sì |
| member_attendances | ix_member_attendances_org_id | 16 | 0 | — |
| member_attendances | ix_member_attendances_member_id | 16 | 54 | — |
| member_attendances | ix_member_attendances_checked_in_by_admin_id | 16 | 0 | — |
| member_attendances | ix_member_attendances_checked_in_at | 16 | 0 | — |
| member_attendances | ix_member_attendances_attendance_date | 16 | 0 | — |
| member_attendances | ix_member_attendances_org_checked_in | 16 | 47 | — |
| member_attendances | ix_member_attendances_org_member_checked_in | 16 | 5 | — |
| attendance_stations | attendance_stations_pkey | 16 | 70 | sì |
| attendance_stations | ix_attendance_stations_org_id | 16 | 368 | — |
| attendance_stations | ix_attendance_stations_credential_hash | 16 | 1 | sì |
| attendance_stations | ix_attendance_stations_pairing_token_hash | 16 | 5 | sì |
| attendance_stations | ix_attendance_stations_pairing_expires_at | 16 | 0 | — |
| attendance_stations | ix_attendance_stations_created_by_admin_id | 16 | 0 | — |
| attendance_stations | ix_attendance_stations_last_used_at | 16 | 0 | — |
| attendance_stations | ix_attendance_stations_revoked_at | 16 | 0 | — |
| attendance_stations | ix_attendance_stations_org_revoked | 16 | 51 | — |
| member_attendances | ix_member_attendances_scanner_station_id | 16 | 0 | — |
| membership_payments | uq_membership_payments_held_org_card | 16 | 37455 | sì |
| membership_payments | uq_membership_payments_held_scope_card | 16 | 0 | sì |
| affiliate_communications | affiliate_communications_pkey | 16 | 18 | sì |
| affiliate_communications | affiliate_communications_idempotency_key_key | 16 | 5 | sì |
| affiliate_communications | ix_affiliate_communications_created_at | 16 | 8 | — |
| affiliate_communication_recipients | affiliate_communication_recipients_pkey | 16 | 0 | sì |
| affiliate_communication_recipients | uq_affiliate_communication_recipient | 16 | 14 | sì |
| affiliate_communication_recipients | ix_affiliate_communication_recipients_organization_id | 16 | 35 | — |
| affiliate_communication_reads | affiliate_communication_reads_pkey | 16 | 28 | sì |
| org_admin_notifications | ix_org_admin_notifications_communication_id | 16 | 0 | — |
| temporary_membership_purchases | temporary_membership_purchases_pkey | 16 | 0 | sì |
| temporary_membership_purchases | ix_temporary_membership_purchases_member_id | 16 | 364 | — |
| temporary_membership_purchases | ix_temporary_membership_purchases_org_id | 16 | 89 | — |
| temporary_membership_purchases | ix_temporary_membership_purchases_status | 16 | 15137 | — |
| temporary_membership_purchases | ix_temporary_membership_purchases_batch_id | 16 | 12 | — |
| temporary_membership_purchases | ix_temporary_membership_purchases_numbering_scope_id | 16 | 0 | — |
| temporary_membership_purchases | ix_temporary_membership_purchases_valid_until | 16 | 0 | — |
| temporary_membership_purchases | ix_temporary_purchase_card | 16 | 9730 | — |
| membership_payments | ix_membership_payments_temporary_purchase_id | 16 | 1 | — |
| form_submissions | ix_form_submissions_form_date_id | 16 | 0 | — |
| bookings | ix_bookings_org_date_id | 16 | 28 | — |
| google_wallet_passes | ix_google_wallet_passes_org_id | 16 | 4 | — |
| google_wallet_passes | ix_google_wallet_passes_temporary_purchase_id | 16 | 0 | — |
| accounting_receipts | accounting_receipts_pkey | 16 | 3592 | sì |
| accounting_receipts | uq_accounting_receipt_org_source | 16 | 0 | sì |
| accounting_receipts | accounting_receipts_legacy_payment_id_key | 16 | 8 | sì |
| accounting_receipts | ix_accounting_receipts_org_id | 16 | 73 | — |
| accounting_receipts | ix_accounting_receipt_org_date | 16 | 81 | — |
| accounting_allocations | accounting_allocations_pkey | 16 | 0 | sì |
| accounting_allocations | ix_accounting_allocations_org_id | 16 | 2 | — |
| accounting_allocations | ix_accounting_allocations_receipt_id | 16 | 3784 | — |
| accounting_allocations | ix_accounting_allocations_target_key | 16 | 0 | — |
| accounting_allocations | ix_accounting_allocations_member_id | 16 | 147 | — |
| accounting_allocations | ix_accounting_allocations_payment_id | 16 | 69918 | — |
| accounting_allocations | ix_accounting_allocation_target_active | 16 | 183 | — |
| member_import_batches | member_import_batches_pkey | 8 | 0 | sì |
| member_import_batches | ix_member_import_batches_org_id | 8 | 2 | — |
| member_import_batches | ix_member_import_batches_created_by_admin_id | 8 | 0 | — |
| member_import_batches | ix_member_import_batches_file_sha256 | 8 | 0 | — |
| member_import_batches | ix_member_import_batches_status | 8 | 0 | — |
| annual_card_deactivation_runs | ix_annual_card_deactivation_runs_actor_admin_id | 8 | 0 | — |
| member_import_rows | member_import_rows_pkey | 8 | 0 | sì |
| member_import_rows | uq_member_import_rows_batch_row | 8 | 0 | sì |
| member_import_rows | ix_member_import_rows_batch_id | 8 | 0 | — |
| member_import_rows | ix_member_import_rows_status | 8 | 0 | — |
| member_import_rows | ix_member_import_rows_member_id | 8 | 4 | — |
| email_builder_assets | ix_email_builder_assets_id | 8 | 0 | — |
| email_builder_assets | email_builder_assets_pkey | 8 | 0 | sì |
| accounting_share_links | ix_accounting_share_links_expires_at | 8 | 0 | — |
| org_capacity_alerts | org_capacity_alerts_pkey | 8 | 2 | sì |
| annual_card_deactivation_runs | ix_annual_card_deactivation_runs_preview_hash | 8 | 0 | sì |
| temporary_membership_purchases | uq_temporary_purchase_open_member | 8 | 257 | sì |
| accounting_share_links | ix_accounting_share_links_revoked_at | 8 | 0 | — |
| annual_card_deactivation_runs | ix_annual_card_deactivation_runs_membership_year | 8 | 0 | — |
| accounting_share_links | ix_accounting_share_links_document_id | 8 | 200 | — |
| accounting_share_links | ix_accounting_share_links_token | 8 | 0 | sì |
| annual_card_deactivation_runs | annual_card_deactivation_runs_pkey | 8 | 0 | sì |
| accounting_share_links | ix_accounting_share_links_token_hash | 8 | 0 | sì |
| email_builder_assets | ix_email_builder_assets_created_at | 8 | 0 | — |
| email_builder_assets | ix_email_builder_assets_created_by_user_id | 8 | 0 | — |
| accounting_share_links | ix_accounting_share_links_id | 8 | 0 | — |
| accounting_share_links | accounting_share_links_pkey | 8 | 0 | sì |
| email_builder_assets | ix_email_builder_assets_association_id | 8 | 173 | — |

### evolution · tabelle

| Relazione | Totale | Indici | Vive | Morte | AV | Ultimo AV | Ultimo AA |
|---|---|---|---|---|---|---|---|
| Message | 33984 | 6120 | 7753 | 267 | 9 | 2026-11-26 | 2026-12-02 |
| MessageUpdate | 3072 | 1240 | 7548 | 0 | 7 | 2026-12-02 | 2026-11-27 |
| Contact | 904 | 712 | 259 | 7 | 3 | 2026-07-07 | 2026-12-13 |
| IsOnWhatsapp | 496 | 192 | 875 | 9 | 3 | 2026-05-22 | 2026-05-22 |
| Chat | 216 | 192 | 0 | 0 | 2 | 2026-07-07 | 2026-07-07 |
| Session | 104 | 32 | 3 | 12 | 187 | 2026-12-19 | 2026-12-19 |
| Webhook | 64 | 48 | 1 | 11 | 0 | — | — |
| Setting | 64 | 48 | 1 | 4 | 0 | — | — |
| _prisma_migrations | 64 | 16 | 0 | 0 | 0 | — | — |
| Instance | 48 | 32 | 3 | 9 | 0 | — | 2026-12-17 |
| OpenaiCreds | 32 | 24 | 0 | 0 | 0 | — | — |
| Template | 32 | 24 | 0 | 0 | 0 | — | — |
| OpenaiSetting | 32 | 24 | 0 | 0 | 0 | — | — |
| Media | 32 | 24 | 0 | 0 | 0 | — | — |
| Pusher | 24 | 16 | 0 | 0 | 0 | — | — |
| Sqs | 24 | 16 | 0 | 0 | 0 | — | — |
| Websocket | 24 | 16 | 0 | 0 | 0 | — | — |
| Label | 24 | 16 | 0 | 0 | 0 | — | — |
| Chatwoot | 24 | 16 | 0 | 0 | 0 | — | — |
| TypebotSetting | 24 | 16 | 0 | 0 | 0 | — | — |
| EvolutionBotSetting | 24 | 16 | 0 | 0 | 0 | — | — |
| DifySetting | 24 | 16 | 0 | 0 | 0 | — | — |
| FlowiseSetting | 24 | 16 | 0 | 0 | 0 | — | — |
| Rabbitmq | 24 | 16 | 0 | 0 | 0 | — | — |
| Proxy | 24 | 16 | 0 | 0 | 0 | — | — |
| Dify | 16 | 8 | 0 | 0 | 0 | — | — |
| EvolutionBot | 16 | 8 | 0 | 0 | 0 | — | — |
| IntegrationSession | 16 | 8 | 0 | 0 | 0 | — | — |
| Flowise | 16 | 8 | 0 | 0 | 0 | — | — |
| Typebot | 16 | 8 | 0 | 0 | 0 | — | — |
| OpenaiBot | 16 | 8 | 0 | 0 | 0 | — | — |

### evolution · indici

| Tabella | Indice | KiB | Scansioni | U |
|---|---|---|---|---|
| Message | Message_pkey | 5040 | 102385 | sì |
| Message | Message_instanceId_idx | 1032 | 15089 | — |
| MessageUpdate | MessageUpdate_pkey | 576 | 0 | sì |
| MessageUpdate | MessageUpdate_messageId_idx | 440 | 98230 | — |
| Contact | Contact_remoteJid_instanceId_key | 296 | 25745 | sì |
| Contact | Contact_pkey | 152 | 3622 | sì |
| MessageUpdate | MessageUpdate_instanceId_idx | 152 | 2 | — |
| Contact | Contact_remoteJid_idx | 144 | 17007 | — |
| IsOnWhatsapp | IsOnWhatsapp_pkey | 104 | 0 | sì |
| IsOnWhatsapp | IsOnWhatsapp_remoteJid_key | 88 | 3190 | sì |
| Chat | Chat_pkey | 80 | 4150 | sì |
| Chat | Chat_remoteJid_idx | 72 | 16914 | — |
| Contact | Contact_instanceId_idx | 48 | 1485 | — |
| Webhook | Webhook_instanceId_idx | 16 | 203069 | — |
| Instance | Instance_pkey | 16 | 0 | sì |
| Instance | Instance_name_key | 16 | 0 | sì |
| Session | Session_sessionId_key | 16 | 28616 | sì |
| Webhook | Webhook_instanceId_key | 16 | 14 | sì |
| Session | Session_pkey | 16 | 0 | sì |
| Setting | Setting_instanceId_key | 16 | 4 | sì |
| Setting | Setting_pkey | 16 | 0 | sì |
| Webhook | Webhook_pkey | 16 | 0 | sì |
| Chat | Chat_instanceId_idx | 16 | 9213 | — |
| Setting | Setting_instanceId_idx | 16 | 641878 | — |
| _prisma_migrations | _prisma_migrations_pkey | 16 | 0 | sì |
| Template | Template_pkey | 8 | 0 | sì |
| Template | Template_templateId_key | 8 | 0 | sì |
| Template | Template_name_key | 8 | 0 | sì |
| DifySetting | DifySetting_pkey | 8 | 0 | sì |
| DifySetting | DifySetting_instanceId_key | 8 | 2 | sì |
| Label | Label_labelId_instanceId_key | 8 | 26 | sì |
| IntegrationSession | IntegrationSession_pkey | 8 | 0 | sì |
| Flowise | Flowise_pkey | 8 | 0 | sì |
| FlowiseSetting | FlowiseSetting_pkey | 8 | 0 | sì |
| FlowiseSetting | FlowiseSetting_instanceId_key | 8 | 2 | sì |
| EvolutionBot | EvolutionBot_pkey | 8 | 0 | sì |
| EvolutionBotSetting | EvolutionBotSetting_pkey | 8 | 0 | sì |
| EvolutionBotSetting | EvolutionBotSetting_instanceId_key | 8 | 2 | sì |
| Pusher | Pusher_pkey | 8 | 0 | sì |
| Pusher | Pusher_instanceId_key | 8 | 2 | sì |
| Dify | Dify_pkey | 8 | 0 | sì |
| Chatwoot | Chatwoot_pkey | 8 | 0 | sì |
| Label | Label_pkey | 8 | 0 | sì |
| Proxy | Proxy_pkey | 8 | 0 | sì |
| Rabbitmq | Rabbitmq_pkey | 8 | 0 | sì |
| Sqs | Sqs_pkey | 8 | 0 | sì |
| Websocket | Websocket_pkey | 8 | 0 | sì |
| Typebot | Typebot_pkey | 8 | 0 | sì |
| TypebotSetting | TypebotSetting_pkey | 8 | 0 | sì |
| Chatwoot | Chatwoot_instanceId_key | 8 | 4 | sì |
| Proxy | Proxy_instanceId_key | 8 | 45532 | sì |
| Rabbitmq | Rabbitmq_instanceId_key | 8 | 37 | sì |
| Sqs | Sqs_instanceId_key | 8 | 37 | sì |
| Websocket | Websocket_instanceId_key | 8 | 37 | sì |
| TypebotSetting | TypebotSetting_instanceId_key | 8 | 2 | sì |
| Media | Media_pkey | 8 | 0 | sì |
| Media | Media_fileName_key | 8 | 0 | sì |
| Media | Media_messageId_key | 8 | 95230 | sì |
| OpenaiCreds | OpenaiCreds_pkey | 8 | 0 | sì |
| OpenaiBot | OpenaiBot_pkey | 8 | 0 | sì |
| OpenaiSetting | OpenaiSetting_pkey | 8 | 0 | sì |
| OpenaiCreds | OpenaiCreds_apiKey_key | 8 | 0 | sì |
| OpenaiSetting | OpenaiSetting_instanceId_key | 8 | 2 | sì |
| OpenaiCreds | OpenaiCreds_name_key | 8 | 0 | sì |
| OpenaiSetting | OpenaiSetting_openaiCredsId_key | 8 | 0 | sì |
