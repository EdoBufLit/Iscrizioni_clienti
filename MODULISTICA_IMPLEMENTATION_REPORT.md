# Modulistica V1–V4 · ASSO.N.A.M.

Implementazione locale su `Main` del 19 dicembre 2026. Nessuna pubblicazione, modifica ai dati di produzione o attivazione di servizi esterni.

## Percorsi operativi

L’Org Admin trova **Modulistica** in **Soci e tessere** e nel menu mobile. La panoramica riunisce conteggi, documenti recenti, modelli ordinati per utilizzo e collegamenti rapidi. Si può iniziare anche dalla scheda del socio. La sezione Documenti distingue i caricamenti, l’archivio generato e il collegamento agli incassi già filtrati.

1. **Modelli** consente di cercare per nome o descrizione, filtrare per categoria, disponibilità, proprietà e preferiti, duplicare un facsimile o creare un modello. La copia appartiene all’associazione. L’editor visuale offre titoli, paragrafi, allineamento, grassetto, corsivo, sottolineatura, elenchi, tabelle, logo, separatori, salti pagina, firme manuali, variabili, campi personalizzati e condizioni di presenza. I margini, l’intestazione, il piè di pagina e la numerazione si configurano in Proprietà. Si può controllare il PDF sintetico prima di salvare.
2. **Generazione documenti** adatta la selezione al soggetto. Per un’associazione o un altro soggetto bastano i campi del modello. Per i soci si può cercare per nome, filtrare per stato, anno, tessera annuale o temporanea e intervallo di iscrizione. La selezione si conserva tra pagine. Si possono selezionare tutti i risultati entro il limite. L’anteprima mostra i dati autorizzati, segnala le informazioni mancanti e precede la conferma.
3. **Lotti** produce un PDF per socio oppure un PDF collettivo con colonne configurabili, numerazione e spazio firma. L’anteprima individuale usa il primo socio. Le generazioni recenti riportano avanzamento, errori e file già disponibili. Il retry ripete solo le posizioni non riuscite. Si può salvare un PDF, uno ZIP o un PDF unito entro i limiti di memoria.
4. **Archivio** distingue bozze, definitivi e archiviati. Offre ricerca per titolo, numero e nominativo, filtro per socio o categoria storica, ordinamento, paginazione server, metadati, anteprima, download multiplo e copia come bozza. Il definitivo conserva file e valori originali. L’elenco dei soci collegati segue l’anagrafica corrente. Una bozza individuale viene sostituita al successo della transazione. Per i lotti la bozza inviata passa in Archiviati, da cui si può recuperare anche dopo un errore.
5. **Super Admin** crea modelli globali inizialmente non pubblicati, li organizza, modifica, pubblica, ritira, visualizza e ripristina. La piattaforma non ha una classificazione dell’associazione applicabile a questa disponibilità. I tipi di tessera riguardano i soci. Il catalogo globale non offre accesso ad archivi o anteprime con dati reali.

## Catalogo iniziale

Tutti i 24 testi sono facsimili modificabili tramite copia. L’associazione deve adattare contenuti e scelte al proprio statuto e alle proprie attività. In particolare, informative, liberatorie, autorizzazioni e ricevute richiedono revisione prima dell’utilizzo. Le righe per la firma sono spazi da compilare manualmente. La generazione non conferisce validità di sottoscrizione o conservazione digitale a norma.

| Soci e tesseramento · 8 | Assemblee e consiglio direttivo · 9 | Amministrazione · 7 |
| --- | --- | --- |
| Domanda di ammissione a socio | Convocazione assemblea ordinaria | Attestazione di pagamento della quota associativa |
| Attestazione di iscrizione | Convocazione assemblea straordinaria | Ricevuta di pagamento |
| Richiesta di rinnovo associativo | Delega per partecipazione all’assemblea | Richiesta di rimborso spese |
| Dichiarazione di recesso | Verbale di assemblea ordinaria | Dichiarazione di rimborso spese |
| Attestazione di appartenenza all’associazione | Verbale di assemblea straordinaria | Informativa privacy personalizzabile |
| Richiesta di aggiornamento dei dati anagrafici | Verbale del consiglio direttivo | Modello di dichiarazione generica |
| Autorizzazione genitoriale per soci minorenni | Verbale di ammissione nuovi soci | Carta intestata dell’associazione |
| Liberatoria per l’utilizzo di immagini e fotografie | Foglio presenze assemblea | |
| | Verbale di elezione delle cariche associative | |

## Architettura e dati

La [guida architetturale](docs/ARCHITECTURE.md) descrive gli ingressi FastAPI, i componenti React e i comandi di test. Il client usa la facciata TypeScript condivisa, richieste annullabili e invalidazioni selettive. La pagina, l’editor e il visualizzatore PDF sono importati in modo differito. Su schermi ampi la composizione affianca foglio e proprietà, la generazione affianca modulo e PDF. Sui display stretti si passa tra le viste e si usano finestre con azioni raggiungibili dal basso.

La migrazione additiva `20261219_02_modulistica` segue `20261219_01_member_status_text`. Il catalogo iniziale è condiviso con l’inizializzazione di database vuoti. Nessuna modifica alle colonne anagrafiche o contabili.

| Tabella | Responsabilità |
| --- | --- |
| `document_templates` | Associazione proprietaria, oppure ambito globale, disponibilità e revisione corrente |
| `document_template_versions` | Specifica strutturata, autore e data, unicità per modello e revisione |
| `document_favorites` | Preferenza condivisa nell’associazione per un modello |
| `document_generation_jobs` | Autore, versione, chiave univoca per associazione, impronta della richiesta, stato, posizioni pendenti, esiti e tentativi |
| `generated_documents` | Metadati, versione, soggetti tramite relazione, input e valori effettivamente usati, chiave del PDF, byte e stato di archiviazione. Unicità per job e posizione |
| `generated_document_subjects` | Ordine dei soggetti nel documento e riferimento indicizzato al socio |

Gli indici coprono disponibilità, coda, associazione, data, categoria, versione, job e socio. Il salvataggio di una modifica e il ripristino verificano la revisione attesa sotto lock e aggiungono una versione. Un conflitto restituisce HTTP 409. Cambiare il modello o l’anagrafica lascia intatto il PDF precedente. La duplicazione usa la versione corrente, recupera i campi compatibili e lascia da riconfermare data, numero e incasso.

### Contratti HTTP

Il prefisso organizzazione è `/api/org-admin/modulistica`. Il prefisso centrale è `/api/super-admin/modulistica`. Le risposte JSON sono definite in `app/services/modulistica/schemas.py` e i tipi client in `frontend/src/lib/api/modulistica.ts`. Gli endpoint binari dichiarano il tipo di contenuto in OpenAPI.

| Ambito | Metodi e percorsi relativi | Dati |
| --- | --- | --- |
| Entrambi | GET `/registry`, GET e POST `/templates`, PUT `/templates/{id}` | Registro, catalogo visibile, creazione con Spec, modifica con spec e revision |
| Entrambi | POST `/templates/{id}/copy`, PUT `/templates/{id}/availability` | Copia indipendente, disponibilità tramite enabled |
| Entrambi | GET `/templates/{id}/versions`, POST `/templates/{id}/restore/{revision}?expected=…`, POST `/sample` | Storico, ripristino, PDF sintetico |
| Org | PUT `/templates/{id}/favorite`, GET `/members`, GET `/members/{id}/payments` | Preferiti, ricerca paginata, allocazioni disponibili |
| Org | POST `/preview`, POST `/jobs` | template_id, revision, member_ids, values, title e allocation_id. La generazione aggiunge request_key e l’eventuale draft_id |
| Org | GET `/jobs`, GET `/jobs/{id}`, POST `/jobs/{id}/retry` | Ultimi dieci lavori, stato e retry dell’autore |
| Org | POST `/drafts?draft_id=…`, GET `/drafts/{id}`, POST `/documents/{id}/copy` | Creazione o modifica, apertura e duplicazione |
| Org | GET `/documents`, PUT `/documents/{id}/archive`, DELETE `/documents/{id}` | q, category, status, member_id, order, offset e limit. Archiviazione reversibile ed eliminazione |
| Org | GET `/documents/{id}/pdf`, POST `/bundle` | PDF singolo, oppure ids e format per ZIP o PDF unico |

### Variabili e dati contabili

Il registro espone descrizione, categoria, tipo, fonte e autorizzazione. Il server sostituisce una sola volta i token come `{{socio.nome_completo}}`. I blocchi condizionali controllano la presenza di un valore. Le colonne degli elenchi si scelgono esplicitamente, fino a sei.

| Prefisso | Nomi ammessi |
| --- | --- |
| `associazione` | denominazione, indirizzo, email, telefono, sito, logo come immagine |
| `socio` | nome, cognome, nome_completo, codice_fiscale, data_nascita, luogo_nascita, numero_tessera, data_iscrizione, stato_iscrizione, email |
| `pagamento` | importo, data, metodo, causale, numero_ricevuta come riferimento esistente |
| `quota` | anno dell’incasso o del pagamento, oppure ultima annualità se non sono richieste variabili di pagamento |
| `documento` | data, luogo, numero, oggetto |
| `campo` | Chiave definita dal modello, testo, data o importo in euro |

La generazione legge le imputazioni attive per socio, esclude gli storni e usa l’importo attribuito. Per un singolo socio si può scegliere l’incasso. In automatico prevale l’ultimo incasso valido, poi il pagamento completato non già gestito dalla contabilità. Il modulo non crea ricevute contabili o numerazioni fiscali. Il numero documento è facoltativo e non si riutilizza in un lotto individuale. Nessun valore assente viene inventato. Le date sono italiane e i dati dimostrativi sono separati dal percorso reale.

## Rendering, protezione e conservazione

ReportLab genera A4 compressi con margini da 12 a 35 mm, intestazione, piè di pagina, numerazione, tabelle con intestazioni ripetute, salti pagina e spazi firma. Il server normalizza il testo Unicode in NFC e usa Vera con i font locali Geist e Cormorant Garamond per i glifi mancanti. Un carattere non disponibile viene segnalato. I loghi provengono dagli upload dell’associazione, con soglie di 2 MiB e 12 megapixel, riduzione a 480 × 240 e sanitizzazione degli SVG. L’assenza di logo nel profilo è tollerata per l’intestazione. Un blocco logo esplicito richiede il file.

La specifica accetta al massimo 100 blocchi, 24 campi, 40.000 caratteri sorgente e 160 riferimenti. Pydantic rifiuta chiavi extra, HTML, espressioni e variabili estranee al soggetto. I valori vengono escapati prima di essere inviati a ReportLab. Non sono supportati codice, importazione HTML o indirizzi remoti per immagini. Il server ricava l’associazione dalla sessione esistente e verifica ruolo, stato, proprietà e destinatari. Il Super Admin usa la propria dipendenza di autenticazione. Gli eventi di audit registrano azione, autore, riferimenti e conteggi senza riportare il contenuto dei PDF.

I definitivi sono file privati nella sottodirectory `modulistica` dello storage upload, separati per associazione con chiavi casuali. Le chiavi non compaiono nelle risposte. L’accesso passa da endpoint autenticati con `private, no-store` e `nosniff`. Le anteprime non vengono archiviate. Il database conserva la specifica per revisione e lo snapshot dei dati necessari al documento. L’archiviazione è reversibile. L’eliminazione di un definitivo già archiviato passa dall’outbox esistente. La durata di conservazione è a discrezione del titolare nel rispetto degli obblighi applicabili. Non è previsto uno scarto automatico dei documenti.

## Generazione e limiti operativi

Una richiesta contiene l’intera selezione. Con più soci il lavoro viene accodato in PostgreSQL. Il worker web usa un lock transazionale consultivo e `SKIP LOCKED`. Ogni transazione registra l’avanzamento del lotto. Il worker ricontrolla ruolo, associazione attiva e soci prima di generare. Gli stati sono `queued`, `running`, `done`, `partial` e `failed`. La stessa chiave con lo stesso payload e autore restituisce il lavoro esistente. Un payload diverso con la stessa chiave restituisce 409. Sono consentiti tre retry delle posizioni fallite. A completamento positivo vengono azzerati gli input di lavoro.

| Impostazione | Predefinito | Intervallo |
| --- | ---: | ---: |
| `DOCUMENT_MAX_MEMBERS` | 500 soci | 1–2.000 |
| `DOCUMENT_BATCH` | 5 posizioni | 1–20 |
| `DOCUMENT_ACTIVE_JOBS` | 2 lavori attivi per associazione | 1–10 |
| `DOCUMENT_MERGE_MB` | 16 MiB in ingresso | 1–64 |

Il server produce un PDF alla volta. Lo ZIP legge blocchi da 64 KiB e non viene conservato. L’unione tramite pypdf è limitata anche a 250 file e usa un file temporaneo chiuso dopo lo streaming. La libreria mantiene in memoria le strutture del PDF unito. Per i volumi maggiori è disponibile lo ZIP. Un rollback ordinario rimuove i file appena scritti. Nessun nuovo container o servizio di rendering.

## Verifiche del 19 dicembre 2026

| Verifica locale | Esito |
| --- | --- |
| Backend mirato, inclusi i contratti dei router della Fase 5 | 12 superati |
| PostgreSQL mirato | 2 superati, nessun salto. Tre invii concorrenti della stessa richiesta producono un solo job, sette PDF e sette record. Controlli su due associazioni |
| Vitest mirato su modulo, scheda socio e facciata | 32 superati |
| `scripts/test_env.py validate` | Compileall, upgrade alla nuova head, typecheck e build superati |
| Backend completo | 1.629 superati, 19 saltati, 18 avvisi in 218,98 s |
| PostgreSQL completo su `stock_tests` | 59 superati, zero saltati, un avviso in 134,73 s |
| Frontend completo | 755 superati in 114 file, 48,17 s |
| Build dopo l’ultimo aggiustamento CSS | Typecheck superato, Vite 12,19 s. JS gzip del modulo 9,78 kB, editor 4,27 kB e visualizzatore condiviso 119,94 kB |
| Playwright su Chromium e PostgreSQL | 7 viste × 10 risoluzioni, 70 catture, ulteriori prove su editor mobile, Super Admin e touch. Nessun errore di pagina rilevato |

La suite ordinaria separa i test PostgreSQL, eseguiti poi sul database dedicato. I restanti salti riguardano OpenSSL non presente nel PATH, link simbolici e verifiche specifiche Linux. Restano avvisi di deprecazione Starlette/httpx, riflessione indici SQLite, ID operazione OpenAPI esistenti, React Router e aggiornamenti asincroni in test React. La build segnala dati Browserslist datati e alcuni bundle applicativi oltre 500 kB. Nessun filtro è stato aggiunto. Le suite includono tesseramento, iscrizioni, contabilità, comunicazioni e documenti. Non sono emerse regressioni nei casi eseguiti.

I test mirati coprono anche duplicazione, pubblicazione e ritiro, versioni e conflitti, PDF storico dopo modifiche, dati mancanti, validazione strutturata, isolamento, download privati, PDF unito, ZIP, errori parziali e recupero della bozza, storni, filtri storici, rollback dello storage, loghi da 24 × 18 a 1.600 × 300, testi lunghi e tabelle multipagina. Tutti i 24 facsimili sono stati generati e riaperti con pypdf.

### Tempi e spazio disco

Misurazioni locali su dati sintetici. `scripts/modulistica_metrics.py` include rendering e scrittura del PDF, esclude la rilettura per verifica, il database e la rete. I byte sono dimensioni logiche dei file. Le misure Playwright comprendono API e database locale. I risultati non rappresentano un test di carico su Hetzner.

| Scenario | Dimensione | Tempo misurato |
| --- | ---: | ---: |
| 24 facsimili con logo, 24 pagine | 1.058.958 byte | 121,5 ms totali |
| 100 attestazioni con logo | 4.357.016 byte | 476,6 ms, mediana 4,6 ms |
| ZIP delle 100 attestazioni, integrità verificata | 4.369.422 byte | Generato su richiesta |
| Foglio presenze da 500 soci, 22 pagine | 89.908 byte | 211,6 ms |
| Smoke con 36 attestazioni, un singolo e un collettivo | 1.599.703 byte per 38 PDF | 1,87 s per il lotto da 36, incluso il polling UI |

Con lo stesso formato delle attestazioni, 10.000 PDF richiederebbero circa **436 MB** prima di filesystem, database, indici, log e backup. La dimensione varia in base a immagini, font, pagine e contenuto. Lo smoke non ha lasciato schemi temporanei nel database di test.

### Verifica visiva

Risoluzioni controllate in pixel CSS, con dati sintetici e immagini ispezionate dopo la cattura. Sono state provate 360 × 800, 390 × 844, 430 × 932, 768 × 1024, 820 × 1180, 1024 × 768, 1180 × 820, 1366 × 768, 1440 × 900 e 1920 × 1080. Verificati overflow orizzontale, nomi lunghi, elenchi vuoti e paginati, focus con Tab, chiusura con Esc, azioni contestuali, filtri touch, zoom, rotazione con testo lungo e conferma della selezione. A 360 px è stato corretto lo spazio nello stato vuoto per lasciare visibile il pulsante sopra la barra mobile. Lo smoke verifica ora anche quel punto.

**Desktop · panoramica ed editor A4**

![Panoramica desktop](docs/modulistica/overview-1920.png)

![Editor con pannello delle variabili](docs/modulistica/editor-1440.png)

**Laptop · anteprima del lotto**

![Campione di un lotto individuale](docs/modulistica/preview-1366.png)

| Tablet · catalogo | Tablet · selezione soci |
| --- | --- |
| ![Catalogo](docs/modulistica/catalog-820.png) | ![Soci](docs/modulistica/picker-768.png) |

| Smartphone · primo accesso | Smartphone · composizione | Smartphone · archivio | Super Admin · anteprima |
| --- | --- | --- | --- |
| ![Primo accesso](docs/modulistica/empty-360.png) | ![Composizione](docs/modulistica/mobile-editor.png) | ![Archivio](docs/modulistica/archive-390.png) | ![Facsimile](docs/modulistica/super-catalog.png) |

## Limitazioni e rischi residui

- La formattazione si applica al blocco. L’editor usa un foglio adattivo e mostra le variabili come token. La paginazione definitiva si controlla nell’anteprima PDF. I caratteri fuori dal repertorio dei font richiedono una sostituzione o font aggiuntivi.
- Il catalogo visibile e lo storico di un singolo modello vengono caricati per intero. La paginazione del catalogo è locale. Ricerca soci e archivio usano paginazione server. Valutare la paginazione delle specifiche se il numero di modelli personalizzati cresce sensibilmente.
- Il PDF viene composto dai dati disponibili al momento della generazione. Fra anteprima e lavoro asincrono i dati possono cambiare. La versione del modello resta fissata. L’anteprima di un lotto non convalida la completezza anagrafica di ciascun partecipante.
- Il browser riceve il download come Blob. Su dispositivi con poca memoria conviene selezionare gruppi più piccoli. Gli input dei lavori parziali restano disponibili ai retry. Il server non impone una scadenza temporale. In caso di arresto improvviso fra scrittura e commit è possibile un file senza record. Riconciliare con il database prima di qualsiasi pulizia manuale.
- Le prove responsive sono emulazioni Chromium. Non sono state utilizzate tastiere virtuali o dispositivi iOS e Android fisici. Nessuna prova è stata effettuata sul server di produzione.

## Rilascio e rollback

1. Prima del rilascio autorizzato, verificare backup ripristinabili di database e upload, spazio disponibile, volume persistente condiviso dai processi web e funzionamento dell’outbox di eliminazione. Mantenere lo schema precedente come riferimento e conservare l’immagine precedente.
2. Costruire l’immagine con `requirements.lock` e gli asset della SPA. Verificare in staging la revisione di partenza, applicare `alembic upgrade head` una sola volta e confermare `20261219_02_modulistica`, le sei tabelle e i 24 modelli iniziali. Riutilizzare il flusso di rilascio esistente.
3. Avviare la nuova applicazione dopo la migrazione. Verificare catalogo di entrambi i ruoli, una generazione singola, un lotto sintetico, accesso privato, rimozione autorizzata, audit e consumo di disco. Monitorare coda, errori del worker, memoria e outbox.
4. Per il rollback applicativo sospendere nuove generazioni, attendere i lavori in corso se possibile e ripristinare l’immagine precedente lasciando le tabelle additive e gli upload al loro posto. Il worker della vecchia versione non processa la coda. Prima di riattivare le migrazioni usare una versione che riconosca la nuova head.
5. La migrazione rifiuta il downgrade distruttivo. Se è indispensabile ripristinare lo schema precedente, predisporre una finestra separata, salvare lo stato corrente e provare il recupero con database e file coerenti in ambiente isolato. Riconciliare le scritture successive al backup prima di un eventuale passaggio. Non cancellare gli archivi per effettuare il rollback.
