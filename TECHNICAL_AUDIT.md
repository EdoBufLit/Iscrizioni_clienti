# Audit tecnico ASSO.N.A.M.

**14 dicembre 2026 · Main · commit `85cabf57cd32c50868c0175d4e20687d7eb2ef2c`**

Analisi del repository e prove locali isolate. Nessun accesso alla piattaforma live, nessuna migrazione o pubblicazione. Le varianti misurate sono esperimenti separati dal codice applicativo.

**40 schede** con 14 rilievi sulla navigazione e sul bundle, 12 sul backend, 8 sulla qualità e 6 sulla sicurezza e affidabilità. Build riuscita, 699 test frontend e 144 test backend selezionati superati. Le schede distinguono prove, osservazioni sul codice e ipotesi.

[Decisioni](#decisioni) · [Metodo](#metodo) · [Navigazione](#navigazione) · [Bundle](#bundle) · [Backend e database](#backend-e-database) · [Qualità](#qualità) · [Sicurezza e affidabilità](#sicurezza-e-affidabilità) · [Roadmap](#roadmap) · [Verifica](#verifica)

## Decisioni

**Partire dall'agenda e dalla continuità del layout.** Prima di chiedere le prenotazioni del giorno, l'agenda aspetta che il server elabori lo storico delle sale. Poi legge gli eventi una volta per prenotazione. Il filtro finale può nascondere la sola richiesta da gestire. Questi tre problemi si sommano nello stesso percorso e si possono correggere indipendentemente.

| Evidenza più utile | Risultato osservato | Prima decisione |
|---|---|---|
| Apertura Presenze da Panoramica | Con 400 ms di ritardo artificiale sul modulo, navigazione nascosta per 436 ms. Stesso nodo DOM al ritorno | Delimitare Suspense al contenuto e anticipare il modulo su intenzione, [U01](#u01) |
| Cinque viste consecutive Org Admin | 5 letture profilo e 5 versione nella stessa sessione | Separare verifica sessione e cambio pagina, [U02](#u02) |
| Agenda su telefono | 100 confermate seguite da 1 in attesa. «Richieste 0» e «Nessuna richiesta da confermare» nella prima pagina | Filtrare prima della paginazione, [U06](#u06) |
| Una sala, 20 tavoli, 1.000 prenotazioni | Una sola SELECT restituisce 20.000 righe fisiche. La variante aggregata ne restituisce 1 con lo stesso risultato | Separare i conteggi delle due collezioni, [D01](#d01) |
| Agenda da 100 elementi | 102 SELECT contro 3 nella variante in blocco, stesso payload sintetico | Precaricare gli eventi della pagina, [D02](#d02) |
| Suggerimenti incassi | 58 SELECT per 25 temporanee, 208 per 100 | Caricare in blocco allocazioni e pagamenti, [D04](#d04) |
| Cache scaduta | Il server simulato risponde con 22 soci attivi, la Panoramica continua a mostrarne 11 | Sottoscrivere il valore aggiornato, [U07](#u07) |

**Verifica consigliata prima del prossimo rilascio.** Controllare l'allineamento fra lo snippet Nginx per gli upload e la politica di pubblicazione FastAPI (S01). È una divergenza nel repository. La configurazione effettiva del server è ignota. Verificare anche la scelta del JS di recupero per i vecchi hash (U13), che su questa build ha restituito la libreria QR al posto dell'entry point.

La struttura attuale consente correzioni incrementali. Conviene mantenere React Router, la cache in memoria, FastAPI e SQLAlchemy. I dati raccolti non giustificano una riscrittura, l'introduzione di una cache distribuita o l'aumento preventivo del pool.

## Metodo

### Perimetro e attendibilità

- Inventario dei **1.181 file tracciati**. Analisi automatica di 194 file Python in `app/` (77.660 righe), 179 in `tests/`, 122 revisioni Python in `alembic/versions/`, 244 file TS/TSX applicativi in `frontend/src/` (75.468 righe, incluse dichiarazioni) e 48 CSS. Righe fisiche incluse quelle vuote. Ispezione mirata di servizi, worker, renderer video, dipendenze, Docker, script, workflow, esempi operativi e documenti. Le componenti di maggior traffico presunto sono state esaminate in profondità. Frequenza reale e copertura di ogni singolo ramo non sono note.
- Il conteggio AST trova **473 decoratori HTTP**, 18 su funzioni asincrone. Include alias, demo, router condizionali e codice non montato. Non rappresenta il numero di endpoint pubblicati. Registrazioni effettive in `app/main.py:285-341`. Esclusi segreti, database, upload, artefatti locali e servizi esterni. Snapshot Git per le misure, senza la modifica locale preesistente in `tests/test_email_flows.py` e senza `output/`.
- **M** indica una prova eseguita sullo snapshot, **C** un percorso confermato nel codice, **I** un effetto plausibile da validare. **Gap** indica un caso di test non individuato nella ricerca specificata. I numeri M descrivono le fixture. Tempi live, frequenza di incidenti e risparmio economico restano ignoti.
- Ogni scheda riporta **gravità**, **costo** e **rischio di regressione**. Costo S indica un intervento locale, orientativamente fino a 2 giornate con test, M da 3 a 5, L oltre 5 o più rilasci coordinati. Stime da affinare. Il rischio riguarda la modifica proposta. La gravità considera il danno possibile e l'ampiezza del percorso. Le soglie introdotte qui sono obiettivi proposti.
- I riferimenti usano percorsi del repository e righe **inclusive** sul commit indicato. Dove manca il prefisso, i percorsi `pages/`, `components/`, `hooks/`, `lib/` e `themes/` partono da `frontend/src/`.

### Prove eseguite

| Prova | Condizioni | Esito |
|---|---|---|
| Build di produzione | Windows, Node 24.19.0, TypeScript 5.9.3, Vite 7.3.6. Copia dei moduli locali, `npm ls --depth=0`, `npm run build` | `tsc -b` e Vite riusciti. Fase Vite 13,40 s. Avviso chunk oltre 500 kB. PWA generata |
| Vitest | `npm run test:run -- --maxWorkers=4 --reporter=dot`, jsdom | **699/699** su 100 file, 47,90 s. Avvisi sui flag futuri di React Router |
| Chromium headless | 160.0.8195.19, Playwright 1.66.0. Build locale con tutte le richieste intercettate, dati fittizi, 120 ms aggiunti per risposta API, SW bloccato. 1366×840 e 390×840 | Tracce di richieste e visibilità, nessuna eccezione JS non gestita nelle navigazioni campionate. Esiti e limiti nelle schede |
| Backend selettivo | Python 3.12.14, FastAPI 0.139.0, SQLAlchemy 2.0.51. SQLite nuovo, 86 tabelle dai metadati ORM. Fixture di isolamento esterna, senza startup applicativo | **144 superati**, 1 escluso esplicitamente, 5.435 warning in 43,85 s. Dettagli in Verifica |
| Microbenchmark | Sessione ORM nuova per ogni prova. Contatore SQLAlchemy `before_cursor_execute`, tempo della funzione con `perf_counter_ns`. 2 riscaldamenti e mediana di 5 misure | Confronti ripetibili su forma delle query e dati restituiti. Nessun percentile PostgreSQL deducibile |

L'immagine web usa Node 20 e Python 3.11 (`Dockerfile:1-14`). Le misure locali usano versioni diverse. L'ambiente di test non replica CDN, proxy, SW attivo, radio mobile, multiworker o la concorrenza PostgreSQL. Il prelievo dei dati è simulato nel browser. I tempi SQL sono misurati separatamente e non vanno sommati ai tempi del browser.

## Navigazione

### Da dove arriva «Caricamento…»

Nei 177 TSX applicativi, 75 occorrenze esatte di `Caricamento` in 44 file comprendono pulsanti, etichette accessibili e messaggi di sezione. In questa applicazione `lazy` e Suspense governano il caricamento del codice. Le letture in `useEffect` hanno stati separati. Migliorare il primo passaggio non elimina automaticamente le attese del secondo.

L'avvio anticipa già il modulo pubblico corrispondente al percorso (`frontend/src/App.tsx:10-39`, `frontend/src/main.tsx:17-20`). Le capacità della piattaforma usano una richiesta condivisa, tre tentativi al massimo e un limite di 6 s (`hooks/useStatePlatformCapabilities.ts:10-42`). Anche la verifica dell'edizione annuale è condivisa (`themes/usePublicAnnualEdition.ts:4-39`). Nelle tracce normali sono partite insieme al profilo. Le richieste duplicate descritte sotto sono rimaste visibili in build di produzione.

| Percorso | Sequenza osservabile | Che cosa vede l'utente |
|---|---|---|
| Primo ingresso privato | JS iniziale → modulo layout → figlio lazy quando il relativo outlet è disponibile → effetti dati | Il fallback comune può coprire l'intero pannello. Seguono skeleton o stati locali |
| Panoramica → Presenze | Modulo Presenze → effetto giorno con timer 0 a ricerca vuota → GET fino a 250 righe | Prima fallback globale, poi stato lista indipendente. Al secondo accesso il modulo è già valutato |
| Super Admin → Libro soci | Modulo layout → profilo, versione in parallelo → modulo figlio → organizzazioni e registro in parallelo → eventuale dettaglio | «Caricamento…» globale seguito da «Caricamento...» del layout e attesa del registro |
| Area socio | Profilo e modulo pagina → dati specifici e campanello | Tessera in skeleton durante il profilo online. Esiste una modalità offline dedicata |
| Pubblico | Preload della sola entry iniziale abbinata, poi transizione della pagina con placeholder locale | Attesa più circoscritta. Possibile tempo aggiunto dall'animazione di uscita |
| `/admin` storico | Dati dimostrativi e timer di 1.200 ms | Attesa deliberata senza fetch corrispondente. Non attribuirla a Org Admin o Super Admin |

<a id="u01"></a>

### U01 · La pagina privata sospende anche la navigazione

**M · Alta · Costo S · Rischio medio.** `frontend/src/App.tsx:53-112,135-181`, `components/Layout.tsx:147-154,239-255`, `pages/org-admin/OrgAdminLayout.tsx:478-485,578`, `pages/dashboard/DashboardLayout.tsx:267-269,315`, `pages/super-admin/SuperAdminLayout.tsx:95-101,161`, `lib/apiPrefetch.ts:5-21`, `pages/org-admin/OrgAdminAttendance.tsx:87-114,650`.

Il confine Suspense esterno avvolge tutte le route. I tre layout privati rendono gli outlet senza un confine più vicino. Sul primo click verso Presenze, ritardando il solo JS di 400 ms, fra i campioni a 1.169 e 1.605 ms la sidebar passa a larghezza zero e appare il fallback globale. Il nodo DOM prima e dopo è identico. Nella stessa sessione, senza prefetch da hover, primo accesso a Soci con fallback di circa 24 ms, ritorno a Panoramica e secondo accesso a Presenze senza fallback osservato. Sono intervalli fra frame, non medie.

**Intervento e verifica.** Collocare un confine nel contenuto di ogni layout, mantenere menu, intestazione e focus disponibili. Usare un segnaposto che occupi lo spazio della vista. Estendere l'attuale prefetch su focus, puntatore e tocco al solo codice di Presenze e alle destinazioni frequenti mancanti. Mantenere i limiti offline, 2G e risparmio dati. Anticipare dati privati solo dopo la verifica di ruolo, associazione e modulo. Ripetere la traccia con e senza prefetch. Obiettivo di zero frame con menu nascosto nei passaggi interni e diminuzione del p75 click → contenuto utile.

<a id="u02"></a>

### U02 · Il cambio di percorso ricarica profilo e versione

**M per Org Admin, C per gli altri layout · Alta · Costo M · Rischio medio-alto.** `frontend/src/main.tsx:14-20,83-91`, `frontend/src/App.tsx:109-118`, `pages/org-admin/OrgAdminLayout.tsx:307-318`, `pages/super-admin/SuperAdminLayout.tsx:32-43`, `pages/dashboard/DashboardLayout.tsx:106-157`, `lib/api.ts:456-463,1115-1122,5099-5104,7169-7173`.

Il router esterno espone una wildcard e il sottoalbero usa `Routes`. Gli effetti di caricamento dipendono da `navigate`, direttamente o tramite callback. Nella configurazione corrente cambiare pathname li riattiva. Con build di produzione, identità invariata e stessa sidebar, Panoramica → Presenze → Soci → Panoramica → Presenze produce **5 GET di `/api/org-admin/auth/me` e 5 di `/version`**. Sono 8 richieste oltre la prima coppia. Le chiamate che partono in parallelo non aggiungono necessariamente altrettanti tempi di rete. Sulla Panoramica anche andamento e classifica vengono riletti al ritorno, per scelta `no-store` in `lib/api.ts:4011-4028`.

**Intervento e verifica.** Separare l'effetto di acquisizione della sessione dal redirect e dal pathname, gestire risposte fuori ordine e condividere la versione per ciclo di vita della SPA. Rivalidare la sessione su scadenza, ritorno in primo piano secondo una soglia, riconnessione, cambio club, revoca e cambio identità fra schede. Lasciare intatti i controlli server per richiesta. Ripetere il percorso entro una finestra di validità, mirando a una lettura iniziale per risorsa e zero dati del profilo precedente dopo cambio utente. Misurare separatamente il costo sul database.

<a id="u03"></a>

### U03 · Profilo indisponibile e attesa senza via d'uscita

**M · Alta · Costo S · Rischio medio.** `pages/org-admin/OrgAdminLayout.tsx:263-278,307-318,578`, `pages/org-admin/OrgAdminMembers.tsx:121-132,175-185,216-229,301`, `pages/org-admin/components/MembersTable.tsx:120-145,287-302`, `lib/api.ts:1115-1122`.

Una 503 simulata su `/auth/me` lascia `admin=null`. Il layout gestisce il redirect per 401 e conclude il caricamento anche per altri errori. La lista a freddo parte con `loading=true`, esce prima di chiamare l'API e resta senza un percorso di recupero locale. Dopo 1,5 s si osservano righe skeleton, KPI a zero e nessuna richiesta soci.

**Intervento e verifica.** Distinguere profilo in verifica, autorizzato, negato e temporaneamente indisponibile. Mostrare errore con riferimento, comando Riprova e gestione di `Retry-After` per letture idempotenti. Non mostrare zeri come dato reale. Testare 401, 403, 503 → 200, offline e richiesta lenta. Obiettivo di zero skeleton permanenti e recupero senza ricaricare il sito.

<a id="u04"></a>

### U04 · Login e area socio duplicano letture sovrapposte

**M · Media · Costo S · Rischio medio.** `components/Layout.tsx:98-115`, `pages/Login.tsx:32-43`, `lib/api.ts:867-875,7496-7509`, `pages/dashboard/DashboardHome.tsx:147-194`, `pages/dashboard/DashboardLayout.tsx:240`, `pages/dashboard/MemberNotificationBell.tsx:23-50`, `app/routes/renewals.py:174-203`.

Su `/login` layout e pagina chiamano `whoami` a 97 e 109 ms, prima della conclusione della prima richiesta. Con `?personal=1` parte solo quella del layout. Su `/dashboard` dopo il profilo, il campanello legge 20 notifiche e la home 5, a 212 e 213 ms. Chiavi diverse impediscono la deduplicazione. Il backend ripete elenco e conteggio non lette.

**Intervento e verifica.** Condividere la Promise in corso di `whoami`, conservando l'eccezione al redirect personale. Sottoscrivere lo stesso feed da 20 e proiettare le prime 5 nella home. Mantenere aggiornamento su lettura, focus e polling visibile. Attesi un GET per flusso iniziale, conteggi coerenti e nessun riuso fra club o account. Provare cambio scheda, login e logout.

<a id="u05"></a>

### U05 · Prenotazioni attende dati indipendenti e anticipa la mappa

**M · Alta · Costo M · Rischio medio.** `pages/org-admin/OrgAdminBookings.tsx:489-503,653-671,785-858,1443-1450,2378-2387`, `pages/org-admin/OrgAdminLayout.tsx:578`, `lib/api.ts:3433-3466,3493-3504,3545-3560,3621-3639`.

Con una sala, modulo abilitato e senza prenotazione preselezionata, la traccia a freddo mostra tre fasi.

| Avvio dal principio della prova | Richieste | Dipendenza |
|---|---|---|
| 55 ms | Profilo, versione e configurazione generale | Il profilo determina i moduli abilitati |
| 203 ms | Form, sale e serie di serate | `loadInitial` aspetta tutte e tre prima di `ready` |
| 361 ms | Giornata, riepilogo, tavoli, mappa | Giornata e riepilogo condividono un secondo `Promise.all`. Tavoli e mappa partono per la prima sala anche nella vista Agenda |

La giornata ha già la data e i filtri. La lista rimane legata alla lettura storica di D01 e alla risposta del riepilogo. Lo skeleton iniziale si chiude mentre la giornata può ancora essere vuota. Passare alla seconda pagina ripete lo stesso riepilogo, come osservato nella prova mobile.

**Intervento e verifica.** Dopo l'autorizzazione, avviare subito il giorno e rendere indipendente il riepilogo. Riservare la mappa all'apertura della sezione o al flusso di assegnazione. Riutilizzare il riepilogo per associazione, periodo e filtri fino a una mutazione pertinente. Tenere separati caricamento, assenza di risultati ed errore, conservando aborto e controllo delle risposte tardive. Obiettivo di 5 richieste di dominio iniziali al massimo contro 7, zero mappa in sola agenda e un solo GET del giorno per cambio pagina. Provare cambio data rapido, deep link e sala inattiva.

<a id="u06"></a>

### U06 · Il filtro «Richieste» opera sulla pagina già tagliata

**M · Alta · Costo M · Rischio medio.** `pages/org-admin/OrgAdminBookings.tsx:219-233,474-476,829-836,2170-2179,2333-2387`, `app/routes/org_admin.py:9078-9101`, `app/services/bookings.py:1189-1202,1211-1224`.

Il server pagina fino a 100 elementi quando il client richiede quel limite. L'interfaccia applica poi un altro filtro. A 390 px con 100 confermate seguite da 1 in attesa, il riepilogo conta una richiesta, la prima pagina mostra zero e «Nessuna richiesta da confermare». Premendo Successiva compare la richiesta. Inoltre `pending` usa solo lo stato della prenotazione, mentre il conteggio e il complemento `managed` considerano anche la richiesta collegata. Un operatore può lasciare inevasa una prenotazione.

**Intervento e verifica.** Esporre un filtro di coda con la stessa semantica del conteggio, applicarlo prima di count, offset e limit e azzerare la pagina al cambio filtro. Conservare il riepilogo generale e distinguere il totale filtrato. Testare 0, 1, 100, 101 e 201 elementi, stati discordanti, aggiornamenti ottimistici e passaggio desktop/mobile. La prima richiesta in attesa deve apparire a pagina 1 del filtro, una volta sola. Il test esistente `pages/org-admin/OrgAdminBookings.optimistic.test.tsx:12-21,62-73` copre un caso più piccolo.

<a id="u07"></a>

### U07 · Panoramica conserva il KPI scaduto dopo il refresh

**M · Alta · Costo S · Rischio basso.** `lib/swrCache.ts:21-53`, `lib/api.ts:3978-3985`, `hooks/useApiCache.ts:5-9`, `pages/org-admin/components/OrgAdminAnalytics.tsx:25-45,57-70`, `pages/org-admin/OrgAdminMembers.tsx:121-132`, `lib/swrCache.test.ts:14-33`.

La cache restituisce immediatamente il dato scaduto e notifica gli iscritti quando arriva il nuovo. La Panoramica salva il primo risultato della Promise senza iscriversi. Prova con 11 attivi → Presenze → orologio JS avanzato di 36 s → Panoramica. Il secondo GET risponde con 22 oltre il TTL di 30 s. Dopo il completamento la pagina mostra ancora **11**. La lista Soci usa già la sottoscrizione corretta.

**Intervento e verifica.** Leggere il valore corrente con `useApiCache`, distinguere primo caricamento da aggiornamento in corso e rendere visibile un errore persistente. Test con timer finti e cache vera attraverso il componente. Verificare che compaia 22 senza rimontaggio, con un solo refresh, anche dopo più lettori simultanei.

<a id="u08"></a>

### U08 · Invalidazione globale anche per modifiche locali

**C e test eseguito · Media · Costo M · Rischio alto.** `lib/api.ts:8-27`, `lib/swrCache.ts:14-39`, `lib/dashboardCacheKeys.ts:1-17`, `lib/authCacheSync.ts:6-35`, `lib/swrCache.test.ts:47-69`.

La cache in memoria ha un massimo di 128 voci, deduplica le letture in corso e protegge da risposte obsolete dopo invalidazione. Il wrapper svuota tutte le chiavi per ogni metodo diverso da GET/HEAD, prima della chiamata e in `finally`, anche su errore. Il test esistente conferma che marcare una notifica letta forza un nuovo GET delle metriche. La rimozione non avvisa da sola i sottoscrittori. Le chiavi di elenco usano ruolo e parametri, mentre la separazione fra identità si affida anche allo svuotamento.

**Intervento e verifica.** Prima rendere esplicito il contesto di sessione, ruolo e club nelle chiavi o nell'istanza della cache. Poi circoscrivere le invalidazioni partendo dalle notifiche. Conservare svuotamento completo ai confini di autenticazione, cambio associazione, 401/403 e sincronizzazione fra schede. Prevedere le mutazioni dall'esito incerto e impedire che richieste precedenti ripubblichino dati. Misurare GET evitati dopo una notifica, correttezza dopo pagamento e cambio club in due finestre. Nessuna cache condivisa dei dati privati.

<a id="u09"></a>

### U09 · Comunicazioni carica due volte le impostazioni

**M per Panoramica, C per Moduli · Alta · Costo S per la duplicazione, M per la sequenza · Rischio medio.** `pages/org-admin/OrgAdminCommunications.tsx:7-12,76-100,170-177,277-305,347-353`, `pages/org-admin/components/communications/CommunicationsOverview.tsx:66-118`, `lib/api.ts:2219-2224,2449-2457`, `pages/org-admin/components/communications/PublicFormsHub.tsx:17-49`, `pages/org-admin/OrgAdminForms.tsx:659-673,1035-1048`.

In Panoramica il componente principale chiede le impostazioni a 204 ms, riceve risposta a 332 ms e monta il tab lazy. A 352 ms parte di nuovo lo stesso GET con consumo, campagne e form. Il tab attende tutti. Una mancata risposta del componente principale viene presentata come modulo bloccato. Nel ramo Moduli si attende anche l'elenco completo dei template prima di montare il workspace che chiederà i form.

**Intervento e verifica.** Passare lo snapshot di configurazione ai tab, aggiornarlo dopo salvataggio, distinguere stato sconosciuto e disabilitazione. Anticipare il codice del tab scelto e avviare i dati indipendenti appena consentiti. Caricare i template fuori dal percorso della lista. Atteso 2 → 1 GET impostazioni e tempo al primo dato indipendente dalla campagna più lenta. Simulare errore, modulo spento e salvataggio che modifica il mittente. D03 tratta il costo server indipendente.

<a id="u10"></a>

### U10 · Ritardi fissi, transizione pubblica e demo

**C · Media per Quote e Incassi, bassa per pubblico e demo · Costo S · Rischio basso.** `pages/org-admin/OrgAdminQuote.tsx:93-124`, `pages/org-admin/OrgAdminIncassi.tsx:93-135`, `components/Layout.tsx:239-255`, `components/motion/MotionProvider.tsx:6-8`, `components/motion/motionPresets.ts:3-12`, `pages/admin/AdminHome.tsx:5-32`, `app/main.py:316-319`.

I timer di 250 e 200 ms comprendono mount e paginazione oltre alla digitazione. Su Quote il prefetch può aver già riempito la cache. Sul pubblico `mode="wait"` e uscita di 0,2 s possono rinviare la nuova pagina, con eccezioni per autenticazione e percorso. I 1.200 ms di `/admin` sono artificiali.

**Intervento e verifica.** Ritardare solo la ricerca digitata, mantenere cancellazione e generazione della richiesta. Su pubblico misurare uscita e caricamento separatamente, abbreviare la transizione dove ritarda il contenuto e rispettare il movimento ridotto. Eliminare l'attesa simulata se la demo deve apparire immediata. Verificare avvio del GET al primo ciclo utile su cambio pagina, una singola ricerca a fine digitazione e comportamento con cronologia indietro.

<a id="u11"></a>

### U11 · Super Admin ha un secondo blocco a tutto schermo

**M per ingresso, C per dettaglio · Media · Costo M · Rischio medio.** `pages/super-admin/SuperAdminLayout.tsx:32-43,95-101,160-162`, `pages/super-admin/SuperAdminMemberDetail.tsx:24,93,135-215`, `frontend/src/App.tsx:64-77,145-159`.

In Libro soci la prova con registro vuoto mostra il fallback con ellissi tipografica a 34 ms, il testo con tre punti a 59 ms e la fine del secondo stato a 215 ms. Il profilo termina a 173 ms. Organizzazioni (pagina da 200) e registro partono insieme a 185–186 ms. Con righe e viewport da 1.280 px in su il codice seleziona poi il primo socio e richiede il dettaglio. Le due liste dipendono anche dall'oggetto profilo.

**Intervento e verifica.** Rendere subito la struttura neutra, precaricare il codice della destinazione durante la verifica, sbloccare dati e comandi solo a verifica completata. Rendere progressivamente registro, filtro e dettaglio. Usare un'identità stabile come dipendenza. Verificare zero schermate globali successive, nessuna duplicazione del registro e nessun dato riservato su sessione scaduta. Misurare prima riga e dettaglio separatamente.

## Bundle

### Peso della build e caricamento differito

Somma dei file unici raggiunti seguendo solo `imports` e `css` nel manifest Vite a partire dall'entry, dal layout e dalla pagina indicati. Unità **kB decimali**, gzip livello 6 per file. Le cifre comprendono la base su ogni riga. Non sommare le righe. Sono stime di trasferimento a freddo, senza immagini, font, worker, HTML, chiamate dati o ulteriori import attivati dall'utente.

| Vista | JS grezzo | JS gzip | CSS gzip | JS + CSS gzip |
|---|---:|---:|---:|---:|
| Base comune | 480,4 | 141,3 | 57,2 | 198,5 |
| Home pubblica | 524,7 | 155,8 | 60,6 | 216,4 |
| Login | 489,3 | 144,7 | 57,2 | 201,8 |
| Iscrizione | 551,8 | 163,6 | 59,0 | 222,6 |
| Area socio, riepilogo | 667,2 | 204,5 | 61,3 | 265,7 |
| Org Admin, Panoramica | 648,2 | 196,4 | 61,3 | 257,6 |
| Org Admin, Soci | 731,0 | 220,2 | 61,4 | 281,6 |
| Org Admin, Presenze | 672,1 | 202,8 | 58,3 | 261,1 |
| Org Admin, Prenotazioni | 732,1 | 215,9 | 65,6 | 281,5 |
| Org Admin, Comunicazioni e Panoramica | 652,9 | 197,5 | 58,3 | 255,8 |
| Super Admin, Libro soci | 532,9 | 158,2 | 63,1 | 221,3 |

Il totale di `dist/assets/*.js` è 132 file, 6.738.183 byte grezzi, 1.943.981 gzip. Il plugin PWA riporta 15 voci e 862,58 KiB in precache. Il manifest segue già gli import statici, evitando di scaricare tutte le route all'installazione (`frontend/vite.config.ts:9-34,85-93`). Gli asset con hash hanno cache lunga, l'HTML viene rivalidato e le API hanno normalmente `no-store` (`app/spa.py:53-71`, `app/middleware.py:135-138`).

**Separazioni efficaci da preservare.** Il JS di GrapesEmailBuilder pesa 3.604.936 byte da solo, circa 1,04 MB gzip secondo Vite, ma è lazy dentro il compositore (`pages/org-admin/components/communications/MessagesComposerHub.tsx:45-46,1558-1565,1835-1842`). La pagina di panoramica non lo importa staticamente. PDF.js ha 404.700 byte JS più worker separato di 1.078.612 byte (`components/ui/PdfDocumentPreview.tsx:1-5`). Lo scanner usa import dinamici (`lib/qrScanner.ts:1-6`). Misurare l'apertura reale di editor, PDF e fotocamera prima di dividerli ulteriormente. Nessuna evidenza che l'avviso Vite dell'editor causi il fallback di Presenze.

<a id="u12"></a>

### U12 · Guida e risorse globali sul percorso iniziale

**M sul peso, I sui tempi · Media · Costo M · Rischio medio.** `pages/org-admin/OrgAdminLayout.tsx:15-20,594`, `pages/dashboard/DashboardLayout.tsx:7,315-322`, `components/onboarding/index.ts:1-3`, `components/onboarding/OnboardingTour.tsx:1-23,763-776`, `frontend/src/main.tsx:6-10`, `components/Layout.tsx:3-16`, `frontend/vite.config.ts:141-153`.

Il tour importa Joyride staticamente. Il suo chunk da 109.761 byte, 34.571 gzip, compare nei due layout anche quando la guida non parte. La base include CSS da 399.341 byte e vendor-motion da 115.294 byte grezzi. La dimensione di un chunk non dimostra che tutto il suo contenuto sia eliminabile.

**Intervento e verifica.** Separare il controllo leggero di stato e il pulsante dal motore del tour, caricare il motore solo per avvio o ripresa. Esaminare la copertura CSS per ruolo e spostare soltanto stili realmente specifici. Registrare byte in meno, tempo di valutazione JS e primo paint su dispositivo lento, con obiettivo di eliminare il chunk del tour dal percorso inattivo. Verificare primo accesso, «Rivedi guida», deep link, tema, artwork e assenza di salti visivi.

<a id="u13"></a>

### U13 · Il recupero dei vecchi hash può scegliere il modulo QR

**M · Alta condizionata al cambio release · Costo S/M · Rischio medio.** `app/spa.py:19-51,64-89`, `tests/test_spa_static_files.py:14-33,80-97`, `frontend/vite.config.ts:139-149`, `lib/qrScanner.ts:1-6`, `lib/publicRouteRecovery.ts:5-36`.

Il fallback per un vecchio `index-*.js` ordina tutti i candidati per mtime. La build contiene tre file con quel prefisso e lo stesso timestamp. Il manifest indica `index-lINKK9f0.js` come entry, mentre il risolutore ha scelto `index-BbcvTUbp.js`, associato a `@zxing/library`. Su due file sintetici con scanner più recente la risposta al vecchio hash è 200 con corpo dello scanner e cache `immutable` di un anno. L'attuale test costruisce una sola variante JS. Rischio di avvio fallito persistente per HTML vecchio. Incidenza live ignota.

**Intervento e verifica.** Preferire la conservazione dei bundle della release precedente per una finestra definita. Per compatibilità transitoria usare l'entry identificata dal manifest o dall'HTML e mai la sola data. Evitare cache immutabile per una risposta sostitutiva. Per un chunk sconosciuto preferire errore gestito e recupero singolo compatibile con dati non salvati. Test con tre hash omonimi, timestamp uguali/invertiti, HTML precedente, SW vecchio e aggiornamento interrotto. Verificare identità dei byte, avvio dell'app e assenza di loop.

<a id="u14"></a>

### U14 · I form pubblici possono azzerare la cache dell'intera applicazione

**C, impatto I · Media · Costo M · Rischio alto.** `frontend/src/main.tsx:15-48,57-84`, `components/ErrorBoundary.tsx:28-52`, `frontend/vite.config.ts:92-136`, `lib/memberSnapshot.ts:5-35`.

All'ingresso diretto su `/forms/*`, in presenza di registrazione o controller, il bootstrap può deregistrare tutti i worker dell'origine, eliminare cache ASSONAM/Workbox e ricaricare una volta per sessione. Il comando di retry replica parte della procedura. Questo rimedio ai vecchi worker può rallentare accessi successivi e togliere risorse offline. Non equivale alla rimozione dello snapshot della tessera in localStorage.

**Intervento e verifica.** Conservare l'esclusione dei form dal fallback e circoscrivere l'eventuale bonifica a scope e versioni legacy dimostrati. Ripetere su browser con profilo nuovo, SW precedente, SW corrente e app installata, riaprendo la tessera offline. Misurare reload, byte riscaricati e successo del deep link. Obiettivo di zero reload forzati con SW corrente. Questi scenari richiedono un test separato con service worker attivo.

## Backend e database

### Risultati di laboratorio

Misure della funzione Python compresa la lettura ORM e la costruzione del risultato. Esclusi bootstrap, autenticazione, preparazione dei dati e codifica HTTP. Nessuna chiamata a provider. I due confronti A/B sono query ricostruite nel banco di prova con gli stessi filtri e serializzatori, senza modificare i file dell'applicazione. Uguaglianza dei dizionari verificata per ogni variante.

| Servizio e dimensione | SELECT attuali | Mediana attuale | Variante sperimentale | Mediana variante |
|---|---:|---:|---|---:|
| Sale, 20 tavoli × 1 prenotazione | 1 | 0,66 ms | 20 → 1 riga SQL | 0,70 ms |
| Sale, 20 × 100 | 1 | 17,83 ms | 2.000 → 1 riga | 0,53 ms |
| Sale, 20 × 1.000 | 1 | 221,53 ms | 20.000 → 1 riga | 0,85 ms |
| Agenda, limite 1 | 3 | 1,07 ms | 3 SELECT | 1,22 ms |
| Agenda, limite 25 | 27 | 5,20 ms | 3 SELECT | 1,85 ms |
| Agenda, limite 100 | 102 | 18,93 ms | 3 SELECT | 3,54 ms |
| Incassi, 1 temporanea | 10 | 3,03 ms | Da validare | — |
| Incassi, 25 temporanee | 58 | 11,35 ms | Da validare | — |
| Incassi, 100 temporanee | 208 | 37,58 ms | Da validare | — |
| Campagna con 1 / 100 / 1.000 destinatari | 1 | 0,54 / 3,19 / 48,83 ms | Da validare | — |

Con volumi minimi le varianti non sono più rapide in tutte le prove. Il risultato robusto è il cambiamento della crescita in righe o query. In PostgreSQL contano anche latenza di rete, piani, cardinalità, lock e cache del server.

<a id="d01"></a>

### D01 · Sale moltiplica tavoli per prenotazioni storiche

**M · Alta · Costo S · Rischio basso-medio.** `app/routes/org_admin.py:8637-8652`, `app/services/booking_rooms.py:74-86,172-180,407-424`, `app/models.py:2135-2145`.

La lista effettua due `joinedload` di collezioni sorelle. Una sala con T tavoli e P prenotazioni genera fino a T × P combinazioni quando entrambe sono popolate. L'ORM ricostruisce le entità per usarne solo le lunghezze. Non c'è filtro temporale. L'agenda aspetta questa chiamata anche per giorni senza prenotazioni.

**Intervento e verifica.** Per la lista calcolare due conteggi separati raggruppati per sala e associazione, poi due outer join verso le sale. Passare i conteggi espliciti, incluso zero, a `serialize_room`. Il percorso di assegnazione automatica riusa lo stesso helper e necessita dei tavoli reali. Dargli una lettura distinta e limitata al necessario. Obiettivo di una riga SQL per sala. Confrontare risultati con sale vuote, inattive, più organizzazioni e storia lunga. Registrare righe fisiche, memoria e p95 dell'apertura di Agenda.

<a id="d02"></a>

### D02 · N+1 sugli eventi dell'agenda

**M · Alta · Costo S · Rischio basso-medio.** `app/services/bookings.py:105-134,136-173,1139-1149,1189-1202,1237-1256`, `app/models.py:2011-2016,2024-2032`, `app/routes/org_admin.py:9078-9124`, `tests/test_performance_reads.py:99-104,116-120`.

Il serializzatore legge `booking.events` per ricavare la risposta al promemoria anche con `include_events=False`. La query anticipa altre relazioni ma omette gli eventi. Si osservano un conteggio, una lettura della pagina e N letture eventi anche senza storico. Il test esistente ritira il listener SQL prima della chiamata all'agenda. Il limite giornaliero è facoltativo sul server, la settimana carica tutto l'intervallo.

**Intervento e verifica.** La variante provata aggiunge `selectinload(Booking.events)` alla pagina. Per storici grandi proiettare solo campi utili o ultima risposta pertinente con ordinamento deterministico. Mantenere la precedenza delle note non revisionate. Testare 1/25/100 righe, promemoria misti e form con campi. Attesa al massimo una SELECT eventi per pagina da 100, ammettendo le query separate per i form. Applicare limiti espliciti ai consumatori senza limite dopo verifica di compatibilità.

<a id="d03"></a>

### D03 · Panoramica Comunicazioni materializza tutte le campagne e i destinatari

**M · Alta su associazioni con storico · Costo M · Rischio medio.** `app/routes/org_admin.py:1136-1209,4870-4895`, `app/models.py:1602-1625,1647-1660`, `pages/org-admin/components/communications/CommunicationsOverview.tsx:49-55,70-115`.

La lista esegue `.all()` con destinatari in join e carica anche i corpi della campagna. `include_body=False` li omette dal JSON soltanto dopo la query. Il componente ordina localmente e mostra fino a cinque attività, calcolando inoltre statistiche salvate in uno stato non letto. Con una campagna da 16 KiB HTML e 1.000 destinatari la SELECT include il corpo per riga e il JSON finale è di soli 1.302 byte. La SELECT unica è costosa anche senza N+1.

**Intervento e verifica.** Introdurre una proiezione leggera delle ultime attività per la panoramica. Per il catalogo completo paginare e aggregare conteggi per stato sulle campagne della pagina, riservando contenuto e destinatari al dettaglio. Preservare destinatari pianificati e filtri. Misurare numero di entità ORM, byte DB → app e p95 con 1/100/1.000 destinatari. Obiettivo di zero entità destinatario caricate dalla panoramica.

<a id="d04"></a>

### D04 · Incassi ripete due query per acquisto temporaneo

**M · Alta per lotti di temporanee · Costo M · Rischio alto.** `app/routes/org_admin_accounting.py:158-164`, `app/services/member_accounting.py:79-101,156-168,327-354`, `app/models_accounting.py:46-64`, `tests/test_member_accounting.py:244-270,385-405`.

Il percorso annuale costruisce mappe per pagina. Il percorso temporaneo richiama `_temporary_target` per riga, interrogando allocazioni e pagamenti. Nella fixture senza allocazioni il costo è 8 + 2N. In presenza di allocazioni, l'accesso a `a.receipt.voided` può richiedere ulteriori letture perché il join da solo non popola la relazione.

**Intervento e verifica.** Costruire due mappe per pagina con chiavi comprensive di associazione, socio e acquisto, includendo lo stato della ricevuta. Conservare il calcolo di storni, ricevute annullate e pagamenti già coperti. Limitare la prima modifica alle letture dei suggerimenti. Atteso numero costante di query, indicativamente ≤10 nella stessa fixture. Confrontare i centesimi riga per riga anche con dati misti, pagamenti parziali e ID riutilizzati.

<a id="d05"></a>

### D05 · Soci trasferisce due volte i dati documentali e ricalcola il riepilogo globale

**M · Media · Costo S/M · Rischio medio.** `app/routes/org_admin.py:1619-1631,6163-6220,6244-6275,6340-6344`, `pages/org-admin/OrgAdminMembers.tsx:175-206,518`, `lib/api.ts:7175-7201`.

La lista è già paginata e i documenti vengono letti per blocchi. Una query conta i documenti, una seconda ne trasferisce tutti gli stati. L'aggregato sulle tessere emesse di tutta l'associazione è ripetuto a ogni pagina e ricerca anche quando servono solo ID e totale. Misurati 7 SELECT per una pagina non vuota da 25 senza ricerca, con organizzazione precaricata. A 100/1.000/5.000 soci, mediane 2,26/2,71/4,70 ms senza documenti.

**Intervento e verifica.** Combinare conteggio e flag per socio in una query con aggregazione condizionale. Conservare la precedenza di rigettato, in attesa, approvato e stati mancanti o legacy. Consentire ai client interessati di omettere il riepilogo mantenendo il default compatibile. Atteso 7 → 5 SELECT nella fixture. Misurare anche 0/5/20 documenti per socio, byte trasferiti e parità degli stati e dei totali.

<a id="d06"></a>

### D06 · Le metriche eseguono più conteggi di quanto documentato

**M · Media · Costo M · Rischio medio.** `app/routes/org_admin.py:5395-5403,5415-5480`, `app/services/member_filters.py:39-47,80-95`, `app/services/card_inventory.py:18-40`, `app/services/card_availability.py:112-128,143-175`, `tests/test_performance_reads.py:145-159`.

Il commento indica tre query. Si contano sei letture di aggregati soci, una sui documenti e una sui lotti anche senza stock. Misurate 8 SELECT e 3,05/3,92/8,49 ms su 100/1.000/5.000 soci senza lotti. Con lotti si aggiungono occupazioni e attivi digitali. Il costo in presenza di molti intervalli è da misurare.

**Intervento e verifica.** Accorpare in `CASE` o `FILTER` i conteggi con la stessa base e derivare separatamente i flag documentali per socio. Aggiornare la docstring e aggiungere un budget SQL. Obiettivo iniziale ≤5 SELECT senza stock, verificando corrispondenza tra ogni KPI e la lista filtrata, scadenze a Roma, proroghe, lotti e numerazioni condivise. Mai usare un KPI in cache per decidere l'assegnazione di una tessera.

<a id="d07"></a>

### D07 · I suggerimenti di ricerca scalano con tutti i candidati

**M su dati volutamente ripetitivi · Media · Costo M · Rischio medio.** `app/services/member_search.py:26-49,153-189,201-216`, `app/services/member_filters.py:111-124`, `app/routes/org_admin.py:6189-6195`, `tests/test_member_bulk.py:121-140`.

Con termini idonei vengono esaminati anche i candidati simili prima di restituire la prima pagina di esatti. `yield_per(500)` limita i blocchi di lettura, poi `list(...)` conserva tutti gli ID simili. Frammenti brevi e ricerche a sottostringa possono ampliare la selezione. Sul solo `search_member_page` con cognome Rossi per tutti, limite 25 e ordine ID si osserva il seguente comportamento.

| Ricerca | SELECT | 100 soci | 1.000 soci | 5.000 soci |
|---|---:|---:|---:|---:|
| Nessun termine | 2 | 0,79 ms | 0,90 ms | 1,04 ms |
| `rossi` | 3 | 1,54 ms | 2,56 ms | 7,11 ms |
| `rossa` | 3 | 2,05 ms | 8,35 ms | 35,74 ms |

**Intervento e verifica.** Contare in streaming e trattenere solo gli ID necessari alla pagina, preservando il totale. Questo limita la memoria, mentre la CPU resta proporzionale ai candidati. Se il p95 resta alto separare i suggerimenti dal primo rendering senza cambiare selezione massiva, ordine o export. Misurare candidati, RAM e tempo per nomi comuni, email, numeri e refusi, con distribuzione rappresentativa e fino a 100.000 soci su ambiente dedicato.

<a id="d08"></a>

### D08 · Gli indici del banco locale non provano il piano PostgreSQL

**C sulla differenza di schema, I sui colli di bottiglia · Media · Costo S per diagnosi · Rischio basso per diagnosi.** `alembic/versions/d3e4f5g6h7i8_add_performance_indexes.py:69-96`, `alembic/versions/20261017_03_performance_indexes.py:10-22`, `app/models.py:2249-2259,2405-2427,2730-2745`, `init_db.py:204-212,1417-1433`, `app/services/bookings.py:1189-1199`.

Sono già dichiarati fra gli altri indici su soci per organizzazione/stato e organizzazione/cancellazione, documenti per socio/stato, prenotazioni per associazione/data/ID, pagamenti per termine/data/ID e risposte form per modulo/data/ID. Alcuni compositi di Alembic non sono riprodotti dai soli metadati ORM. L'ordine della giornata include anche ora e creazione. Un sort residuo è possibile, la sua rilevanza non è misurata.

**Intervento e verifica.** Su una copia PostgreSQL già predisposta confrontare il catalogo degli indici con le revisioni attese. Raccogliere piani di sole SELECT rappresentative con `EXPLAIN (ANALYZE, BUFFERS)`, distinguendo stime e righe reali, sort, blocchi letti e selettività per associazione. Valutare indici per ordinamento o trigrammi solo se resta un costo dominante, tenendo conto di spazio e scritture. Beneficio immediato della diagnosi è evitare indici ridondanti. Nessuna modifica DDL proposta alla cieca.

<a id="d09"></a>

### D09 · Import e download trattengono lavoro e dati per l'intero lotto

**C · Media · Costo M per CSV, L per l'insieme · Rischio medio-alto.** `app/services/member_imports.py:52-53,242-268,442-503`, `app/routes/org_admin.py:6066-6124,7613-7640,7671-7699`, `app/services/member_exports.py:72-83,117-132,175-178`, `app/services/member_search.py:192-216`.

L'anteprima importa in memoria email e codici fiscali dell'intera associazione. La conferma ricontrolla per riga e fa flush. Con 5.000 righe complete sono possibili 10.000 SELECT di sola ricerca duplicati, limite teorico. In uscita il CSV viene costruito in StringIO dopo `.all()` e l'XLSX crea tutte le celle prima della risposta. Il ramo XLSX filtrato usa `query.count()` come limite e il servizio riconta. `StreamingResponse` non anticipa la preparazione.

**Intervento e verifica.** Limitare la ricerca duplicati ai valori del file, in blocchi, preservando controllo transazionale, doppioni interni e ordine dei lock. Generare CSV a blocchi con sessione ben delimitata e sole colonne richieste. Per XLSX grandi valutare file temporaneo o job con download autorizzato e scadenza. Confrontare RAM massima, tempo al primo byte, query e durata dei lock su 100/1.000/5.000 import e 1.000/10.000/50.000 export. Controllare formule neutralizzate, stili, ordine e interruzione cliente.

<a id="d10"></a>

### D10 · Il servizio pagamenti può occupare connessioni durante l'attesa del provider

**C sul flusso, I sulla saturazione · Alta potenziale · Costo M · Rischio alto.** `app/db.py:27-47,51-71,94-99`, `Dockerfile:31`, `docker-compose.yml:125-148,159-270`, `app/routes/membership_payments.py:789-813`, `app/services/membership_payments.py:198-212,313-321`, `app/config.py:406-407`.

Il webhook SumUp legge pagamento e organizzazione e chiama il provider prima del commit. La rete precede correttamente i lock di dominio, ma la sessione ORM ha già aperto la transazione. Timeout configurato per la richiesta esterna di 20 s di default. PostgreSQL ha 5 connessioni per processo, 5 di overflow, attesa 5 s, pre-ping e ripristino dei timeout al checkout. Con il comando web di default e 2 worker il tetto teorico è 20 connessioni web per istanza, oltre agli altri processi. Non indica il consumo reale.

**Intervento e verifica.** Prima misurare attesa di acquisizione, intervallo checkout → checkin, connessioni attive e 503. Con provider finto lento, verificare che una lettura minima seguita dal rilascio della connessione e da rilettura sotto lock riduca la durata di possesso. Preservare idempotenza, verifiche del provider e monotonia del pagamento. Misurare anche p95 di richieste indipendenti. Mantenere i timeout, dimensionare il pool sul budget totale solo dopo le misure.

<a id="d11"></a>

### D11 · Operazioni sincrone dentro handler asincroni

**C, impatto I · Medio-alta · Costo M · Rischio medio.** `app/routes/org_admin.py:713-729,5333-5354,5367-5387`, `app/routes/affiliation.py:1985-1993,2012-2026,2042-2053`, `app/routes/member.py:856-872`, `app/main.py:99-106`, `tests/test_upload_execution.py:118-148`.

La rimozione facoltativa dello sfondo del logo crea tuple RGBA per ogni pixel e salva su disco. Il chiamante asincrono esegue direttamente anche ORM e commit sincroni. Nel webhook Stripe di affiliazione abilitato esiste un percorso con query sincrona `FOR UPDATE`. Il watchdog rileva blocchi prolungati, non misura la normale latenza di coda.

**Intervento e verifica.** Dopo la lettura asincrona eseguire il lavoro sincrono come unità sequenziale in thread con sessione dedicata. Usare primitive Pillow per maschera e alpha dopo confronto di equivalenza. Con immagini sintetiche e provider simulato misurare ritardo del loop, RAM e p95 di una richiesta parallela. Obiettivo di mantenere il loop reattivo anche durante una lettura lenta o un lock, come già testato per altri upload.

<a id="d12"></a>

### D12 · La coda email condivide un ciclo seriale con cinque altri lavori

**C, impatto I · Media · Costo S per strumenti, M per separazione · Rischio medio.** `app/workers/email_sender.py:36-78`, `docker-compose.yml:159-174`, `tests/test_email_worker_low_cards_isolation.py:6-26`.

Ogni ciclo esegue comunicazioni prenotazioni, campagne pianificate, report mensile e WhatsApp prima dell'outbox email, poi Telegram. I due rami ripetono lo stesso elenco. Una lavorazione lenta può ritardare anche una mail di accesso, indipendentemente dal tempo della richiesta HTTP. Non è stato osservato un ritardo reale di consegna.

**Intervento e verifica.** Condividere il ciclo fra esecuzione singola e continua. Misurare durata per fase e anzianità del messaggio più vecchio per categoria. Simulare un provider lento e un errore in ciascuna fase. Se aumenta il p95 di accodamento → presa in carico delle mail di accesso, dare loro un budget dedicato o separare il consumatore mantenendo claim e deduplicazione. Verificare assenza di doppio invio e recupero dopo fermo.

## Qualità

Il repository separa già route, servizi, processi in background, infrastruttura e client. Nel frontend convivono componenti di dominio e primitive comuni. Il progetto usa TypeScript strict con controlli sugli inutilizzati (`frontend/tsconfig.app.json:11-18`). Il margine maggiore è ridurre la quantità di stato e di regole da comprendere per una singola modifica.

<a id="q01"></a>

### Q01 · File con molte responsabilità e stato locale disperso

**M sulle dimensioni, C sulla struttura · Media · Costo M per singola estrazione · Rischio medio-alto.** `app/routes/org_admin.py:5395-5498,6163-6345,8637-8706,9078-9136`, `app/routes/super_admin.py:427-696`, `app/routes/join.py:940-1471`, `lib/api.ts:1-27,2219-2224,3433-3466,7175-7201`, `pages/org-admin/OrgAdminBookings.tsx:465-530,785-858,2131-2186`, `pages/org-admin/OrgAdminForms.tsx:566-677,1035-1054`.

Il router Org Admin ha 9.633 righe e 135 decoratori sul simbolo `router`. Super Admin ha 5.222 righe. La sola funzione multipart di iscrizione ne ha 532. Il client API conta 7.673 righe. Prenotazioni ha 3.216 righe e 47 chiamate dirette a `useState` sul file, Form 3.569 e 44. Questi conteggi indicano ampiezza della modifica e costo di revisione. Da soli non misurano il rendering React.

**Intervento e verifica.** Sfruttare U05 e U06 per estrarre stato e caricamento giornata in un hook, mantenendo mappa ed editor separati. Spostare proiezioni di lettura sale e agenda in servizi con contratti testati. Estrarre funzioni API per dominio dietro gli export esistenti. Rinviare modifiche al percorso multipart finché non è coperto per fasi. Misurare dipendenze fra moduli, numero di file toccati da un cambio filtro e commit React per cambio data. Mantenere identici URL, payload e transazioni.

<a id="q02"></a>

### Q02 · Implementazioni parallele senza percorso di import

**M sul grafo statico, I sulla rimozione sicura · Media · Costo S/M · Rischio medio.** `pages/org-admin/OrgAdminCommunications.tsx:7-12,304-307`, `pages/org-admin/components/communications/MessagesComposerHub.tsx:45-46,689-702`, `pages/org-admin/components/communications/MessagesHub.tsx:1-50,668-780,3007-3040`, `lib/apiClient.ts:25-40,69-125`, `lib/api.ts:8-27`.

Una visita dal `main.tsx` degli import statici, dinamici letterali e re-export TS, compresi quelli di tipo, ha trovato **9 moduli senza percorso dall'entry**. Nessun import relativo TS non risolto nel criterio usato. Il vecchio `MessagesHub.tsx` ha 3.040 righe e lo stesso nome di export dell'implementazione attiva. Le politiche timeout/retry del vecchio `apiClient` non sono applicate automaticamente al wrapper in uso.

| Altri candidati, oltre ai due già citati | Verifica prima di intervenire |
|---|---|
| `components/SceneBackground.tsx:1-62`, `hooks/useSuperAdminOrganizationsQueryState.ts:1-116`, `pages/Register.tsx:1-239` | Confermare assenza di entry alternative e mantenere i deep link di iscrizione attuali |
| `hooks/useAuth.tsx:1-155`, `components/auth/index.ts:1-3`, `components/auth/ProtectedRoute.tsx:1-71` | Verificare insieme il vecchio sottografo auth e i relativi test |
| `pages/org-admin/components/communications/SandboxedEmailPreview.tsx:1-21` | Esiste un test dedicato in `pages/org-admin/components/communications/SandboxedEmailPreview.test.tsx:1-15`. Verificare la copertura della preview effettiva prima di rimuovere codice o test |

**Intervento e verifica.** Rimuovere per gruppi soltanto dopo controllo dei consumatori fuori grafo. Confrontare manifest, navigazione e test dopo ogni gruppo. Attesi meno falsi riferimenti durante manutenzione e meno sorgenti da controllare. Nessun risparmio di download attribuito a file già fuori bundle. Il workspace `OrgAdminForms` è invece raggiungibile da `pages/org-admin/components/communications/PublicFormsHub.tsx:5-49`.

<a id="q03"></a>

### Q03 · Dipendenze 3D e GSAP senza import applicativi

**M sul grafo · Bassa · Costo S · Rischio basso.** `frontend/package.json:18-19,25,32`, `frontend/vite.config.ts:143-149`.

Non risultano import TS/TSX applicativi per `@react-three/drei`, `@react-three/fiber`, `three` e `gsap`. Rimane una regola manuale per il chunk GSAP. La build non emette `vendor-gsap`.

**Intervento e verifica.** Verificare eventuali script esterni, poi rimuovere i soli pacchetti diretti confermati inutili, aggiornare il lockfile e ripetere installazione pulita, build e test. Confrontare nodi del lockfile, spazio installato e durata di installazione a cache fredda. Il beneficio atteso è nel grafo delle dipendenze e nella CI, non quantificato sul browser.

<a id="q04"></a>

### Q04 · Contratti di risposta deboli fra Python e TypeScript

**M sul conteggio, C sul rischio di divergenza · Media · Costo M per dominio · Rischio medio.** `app/routes/org_admin.py:6163-6176,6276-6345`, `app/routes/onboarding.py:24-32,47-73`, `lib/api.ts:3118-3126,3303-3342,7175-7201`, `pages/org-admin/components/communications/GrapesEmailBuilder.tsx:143-173,293-327`, `pages/org-admin/components/communications/CommunicationsOverview.tsx:80-105`.

Fra 473 dichiarazioni HTTP, 3 indicano esplicitamente `response_model` e 2 decoratori si riferiscono a funzioni con ritorno annotato. Il conteggio include route binarie e alias. Non è una misura della validazione in ingresso. Numerose risposte vengono costruite come dizionari e assunte corrette da `res.json()`. Nel TS applicativo, escludendo dichiarazioni e test, risultano 33 nodi AST `any` espliciti, 21 nel builder email.

**Intervento e verifica.** Partire da elenco soci, riepilogo agenda e formato errore. Introdurre modelli di risposta o contratti verificati in test e confrontare lo schema con i tipi consumati. Confinare gli adattatori generici al confine con i plugin del builder. Escludere streaming e file dalla conversione automatica. Misurare campi inattesi, casi di contratto falliti in CI, tempo di serializzazione e variazione dei byte. Conservare null, alias legacy ed errori previsti.

<a id="q05"></a>

### Q05 · Duplicazione delle date e rumore dei warning

**M e C · Media · Costo S per parser, M per migrazione graduale del codice temporale · Rischio medio-alto.** `app/services/whatsapp_evolution.py:301-312`, `app/services/whatsapp_sync.py:1690-1701`, `app/routes/org_admin.py:449,2153,5407-5410`, `app/models.py:2122-2127`, `tests/test_performance_reads.py:29-31`.

I due `_parse_datetime` hanno corpi AST identici e rimuovono l'informazione di fuso senza conversione. Se il provider fornisce offset diversi da UTC, il significato dell'istante va verificato. Il run Python 3.12 ha prodotto 5.435 warning, con 75 gruppi di origine nel riepilogo per `datetime.utcnow()`. Le ripetizioni includono default ORM e fixture. Nessun disallineamento temporale live accertato.

**Intervento e verifica.** Un solo parser condiviso con contratto esplicito, test per Z, offset, valori senza fuso, ora legale e confine annuale di Roma. Adeguare le sorgenti di tempo per dominio mantenendo la compatibilità delle colonne naive esistenti. Misurare gruppi di warning per esecuzione e parità degli istanti ordinati. Evitare sostituzioni meccaniche di tutte le date.

<a id="q06"></a>

### Q06 · Misure di interazione locali e funzione di arresto ricorsiva

**M sul cleanup, C sulla telemetria · Media · Costo S per cleanup, M per misure reali · Rischio basso-medio.** `README_INP.md:1-13`, `frontend/src/main.tsx:50-55`, `lib/perfConfig.ts:21-39`, `lib/perf.ts:13-19,110-143,174-184,208-219,230-261`, `frontend/vite.config.ts:151-153`.

INP e attività lunghe vengono scritti su console, rimossa dalla build di produzione. Non emerge da questo percorso una distribuzione dei tempi di apertura. Nel ramo attivo `stopPerf` contiene prima il cleanup e poi viene riassegnato a una funzione che richiama `stopPerf`. Invocando il valore restituito dal modulo TypeScript compilato in isolamento con observer simulati si ottiene `RangeError: Maximum call stack size exceeded`. Il bootstrap corrente non chiama lo stop, quindi la ricorsione non spiega il caricamento ordinario.

**Intervento e verifica.** Catturare il cleanup originale e testare avvio, doppio stop e riavvio. Misurare separatamente risposta all'interazione e contenuto effettivamente disponibile, con campionamento e nomi di route normalizzati. Escludere query string, frammenti, label DOM, ID e valori digitati. Attesi zero listener residui e una baseline p75/p95 consultabile per vista e classe di dispositivo.

<a id="q07"></a>

### Q07 · Build periferiche e selezione delle immagini da ricostruire

**C · Media · Costo S/M · Rischio medio.** `Dockerfile:16-23`, `Dockerfile.affiliation-video-worker:46-57`, `requirements.txt:1-27`, `docker/evolution-lite/Dockerfile:3-16,26-32`, `.github/workflows/deploy-hetzner.yml:87-114,194-216`.

L'immagine web installa Python dal lock con hash. Il worker video aggiorna pip e installa direttamente l'input con sole tre versioni fissate. Evolution copia il lock del progetto esterno ma usa `npm install`. Lo script `scripts/patch_evolution_lite.js` viene copiato durante la build senza comparire nel filtro specifico Evolution. Una modifica isolata alla patch può non ricostruire l'immagine corrispondente.

**Intervento e verifica.** Validare un lock compatibile per il worker, allineare i filtri a lock e script effettivamente consumati e provare `npm ci` per Evolution su sorgente fissata. Testare la matrice file cambiato → immagine attesa senza pubblicare. Confrontare due build pulite, inventario pacchetti e smoke test del renderer con dati sintetici. Obiettivo di zero dipendenze variabili inattese e ricostruzione selettiva corretta.

<a id="q08"></a>

### Q08 · File temporanei e asset duplicati nel renderer

**M · Bassa · Costo S · Rischio basso-medio.** `video-renderer/services/welcome-video/src/renderHud.ts:553-571,700-727`, `.gitignore:1-34`, `.dockerignore:36-40`. Nel sottoprogetto `video-renderer/services/welcome-video/` sono tracciati 7 file in `.tmp/hudtest_duration/`. I binari non hanno numeri di riga.

SHA-256 identico per `assets/audio/welcome_hud_audio.wav` e `public/welcome_hud_audio.wav` (2.304.078 byte ciascuno), per tre copie del logo da 260.933 byte e per due coppie di effetti audio. Un percorso pubblico può essere necessario al rendering anche se il contenuto è uguale.

**Intervento e verifica.** Escludere i temporanei dal tracciamento futuro. Documentare la sorgente canonica e produrre le copie necessarie in fase di build, solo dopo aver verificato la risoluzione degli asset. Confrontare contenuti distinti, dimensioni del contesto e un render di prova senza servizi esterni. Nessun risparmio Git stimato dalla semplice somma dei file, dato che Git riusa i blob identici.

## Sicurezza e affidabilità

### Controlli presenti e confini della prova

La verifica riguarda i controlli difensivi documentati, il loro uso nei percorsi esaminati e test di regressione locali. Nessun test intrusivo, dato reale o richiesta a servizi della piattaforma. Non costituisce attestazione di sicurezza dell'installazione in esercizio. Per il disegno dei controlli si sono usati come riferimento la [verifica delle autorizzazioni per richiesta di OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) e l'[isolamento della cache fra tenant](https://cheatsheetseries.owasp.org/cheatsheets/Multi_Tenant_Security_Cheat_Sheet.html).

| Area | Evidenza e copertura | Vincolo da mantenere |
|---|---|---|
| Account socio | `app/services/member_sessions.py:53-96`. Eseguiti `tests/test_member_accounts.py:246-265,281-329,423-441,536-603` e `tests/test_member_session_revocation.py:85-171` | L'account personale e l'iscrizione selezionata hanno confini distinti. Verificare versione credenziali, appartenenza, accesso limitato alla sola iscrizione, documenti e revoca delle sessioni |
| Org Admin | `app/services/org_admin_sessions.py:24-32,123-171`, `app/routes/org_admin.py:439-441,6175-6196`. Letti `tests/test_org_admin_mfa.py:183-253,341-386` | Il server risolve sessione, ruolo, associazione attiva, revoca e MFA applicabile. Derivare sempre l'organizzazione dal contesto verificato |
| Super Admin | `app/services/super_admin_auth.py:373-434`. Letti `tests/test_super_admin_mfa.py:88-136,172-203`. Eseguito il test del vecchio login dismesso `tests/test_security_hardening_audit.py:195-214` | Mantenere scadenza assoluta e inattività, revoca e verifica recente per le azioni sensibili. Il router amministrativo HTML storico non è montato |
| Dati e integrazioni | Eseguiti `tests/test_member_accounting.py:244-270,385-405`, `tests/test_audit_registry.py:29-71,148-175,189-228`. Letti `app/security.py:59-94` e `tests/test_integration_issue_member.py:310-335` | Rispettare scope e associazione della chiave, filtri per registro e incassi, redazione dei metadati e neutralizzazione delle formule negli export |
| Sessioni e input | `app/main.py:220-239`, `app/middleware.py:135-207`, `app/services/security_rate_limits.py:18-61`. Eseguiti i casi CSRF con origine diversa e intestazioni in `tests/test_security_hardening_audit.py:99-142` e i primi tre casi di `tests/test_distributed_security_rate_limits.py:23-129` | Cookie sessione con SameSite strict e Secure condizionato all'URL HTTPS. Controlli Origin/Referer e limiti distribuiti dedicati. I test generali con limiter simulato non coprono i limiti reali |
| File ed errori DB | Eseguiti `tests/test_svg_upload_security.py:39-102`, `tests/test_upload_execution.py:42-148`, `tests/test_database_http_failures.py:11-45`. Gestori in `app/main.py:197-218,344-355` | Conservare sanitizzazione, gestione dei file parziali, risposte DB senza parametri privati, 503 temporanea e health degradato |

Nei campioni eseguiti non è emerso un accesso indebito tra associazioni. Restano da verificare i casi seguenti. La distinzione fra codice esistente, test assenti e configurazione operativa è essenziale.

<a id="s01"></a>

### S01 · Lo snippet degli upload è più ampio della politica applicativa

**C sulla divergenza, I sull'installazione · Alta potenziale · Costo S per verifica e documentazione, M se serve riallineare il proxy · Rischio medio.** `docs/WALLET_BRANDING.md:44-50`, `ops/nginx/assonam-uploads-static.conf.example:1-10`, `app/main.py:265-270`, `app/public_uploads.py:7-38`, `tests/test_security_hardening_audit.py:163-193`.

FastAPI pubblica solo categorie esplicite e applica intestazioni dedicate agli SVG. La guida consiglia uno snippet che tratta l'intero albero degli upload come statico, con cache pubblica di 30 giorni. Se adottato alla lettera nello stesso spazio di archiviazione, non garantirebbe gli stessi controlli su documenti e risorse pubbliche. Il test applicativo è superato. Lo snippet è un esempio e non si sa se sia attivo.

**Intervento e verifica.** Trattare la verifica della configurazione effettiva come prima attività operativa di una fase successiva. Correggere insieme esempio e guida. Servire solo un insieme esplicito di risorse pubbliche, preferibilmente separato fisicamente dai file riservati, preservando la politica di intestazioni e accesso. Validare in un ambiente isolato con asset pubblici, file fittizi privati e SVG, confrontando proxy e applicazione. Obiettivo di zero file privati nelle risposte pubbliche e nelle cache condivise, senza interrompere logo, Wallet ed email. Non sono stati verificati server o cache reali.

<a id="s02"></a>

### S02 · Le risposte 422 possono ripetere l'input e risultare illeggibili

**M · Medio-alta · Costo S/M · Rischio medio.** `app/main.py:123-138,146-172`, `app/routes/member.py:104-110`, `lib/api.ts:807-820,6384-6417`, `pages/dashboard/DashboardProfile.tsx:192-210`.

Il gestore conserva gli errori grezzi e, quando disponibile, il corpo decodificato della richiesta. Su un oggetto Request sintetico il campo sentinella estraneo all'errore è presente nella 422. Il dato torna allo stesso client. Non c'è evidenza di inoltro a terzi. Provando il formato con `detail` array, `message` e `request_id`, la funzione modifica contatto restituisce `[object Object]` e il parser comune mostra il fallback con riferimento, ignorando il messaggio valido.

**Intervento e verifica.** Esporre solo campo, codice, messaggio controllato e riferimento. Evitare corpo, input grezzi e contesto arbitrario. Nel client normalizzare stringa, array e oggetto, gestendo separatamente status e contenuti non JSON. Rispettare l'indicazione di [OWASP sugli errori inattesi](https://cheatsheetseries.owasp.org/cheatsheets/Error_Handling_Cheat_Sheet.html). Testare sentinelle in campi validi e non validi, messaggi localizzati e fallback. Attesi zero eco dell'input, zero `[object Object]`, dimensione della 422 indipendente dal corpo estraneo e riferimento preservato.

<a id="s03"></a>

### S03 · La pipeline versionata non richiede il successo delle suite

**C · Alta · Costo M · Rischio basso-medio.** `.github/workflows/deploy-hetzner.yml:3-7,22-43,154-198,220-222`, `Dockerfile:7-11`, `frontend/package.json:6-11`, `tests/conftest.py:13-21,39-55`, `tests/test_member_accounts_postgres.py:20-25,73-105`, `tests/test_card_reservations_postgres.py:27-34,176-238`.

Nel workflow tracciato il rilascio dipende dalla build. La build web comprende TypeScript ma non risultano passi pytest o Vitest. Non si può escludere una CI esterna. Sono presenti 7 moduli PostgreSQL con 22 funzioni di test, conteggio statico prima della parametrizzazione. La fixture generale imposta SQLite e diversi moduli PostgreSQL si autoescludono senza profilo dedicato. Una suite verde locale non garantisce esecuzione dei casi su lock e concorrenza.

**Intervento e verifica.** Rendere prerequisiti i test frontend, un gruppo backend essenziale e un job separato su PostgreSQL effimero con profilo di test previsto dal repository. Pubblicare conteggi raccolti/eseguiti/esclusi e fallire se una categoria obbligatoria è vuota. Eseguire i test di concorrenza su pagamenti, ultima tessera e account. Verificare in workflow di prova senza pubblicazione che un test fallito impedisca il passaggio allo stadio successivo. Monitorare durata e instabilità.

<a id="s04"></a>

### S04 · Verifica di isolamento incompleta su serate e assegnazioni

**Gap · Media · Costo S · Rischio basso.** `app/routes/org_admin.py:8947-8993,9479-9518`, `app/services/booking_rooms.py:148-169,326-342`, `tests/test_forms_module.py:959-1008,2658-2826,2839-2917`.

Le query ispezionate vincolano gli oggetti all'organizzazione. I test esaminati coprono creazione, elenco, capienza e assegnazione ordinaria. Non ho individuato nei test Python riferimenti letterali alle route di modifica/eliminazione della singola serie né una matrice completa con prenotazione, sala e tavolo di associazioni diverse. La ricerca per testo può non rilevare URL costruiti dinamicamente.

**Intervento e verifica.** Aggiungere fixture A/B e verificare accesso consentito, negato, modulo disabilitato, oggetto assente, assenza di modifiche collaterali e rollback. Usare dati sintetici e controllare anche audit, eventi e notifiche. Obiettivo di un caso positivo e un negativo per operazione e proprietà, senza variazioni di stato nell'altra organizzazione.

<a id="s05"></a>

### S05 · Doppia verifica della capienza e concorrenza da provare

**C sulla duplicazione, I sul conflitto · Alta potenziale · Costo S per test, M per correzione · Rischio medio-alto.** `app/routes/org_admin.py:9497-9518`, `app/services/bookings.py:1068-1082`, `app/services/booking_rooms.py:148-169,326-396,407-451`, `app/services/org_capacity.py:22-48,79-93`, `tests/test_forms_module.py:2776-2815`.

La route risolve sala e tavolo e valida la capienza. Il servizio ripete queste operazioni. Con tavolo e data presenti il percorso ordinario comporta altre tre letture dedotte dal codice. Esiste anche un secondo `raise` irraggiungibile dopo il primo 409. Il lock dell'alert giornaliero riguarda il conteggio dopo il flush. L'eventuale superamento della capienza con due assegnazioni simultanee resta un'ipotesi.

**Intervento e verifica.** Partire da una prova concorrente su PostgreSQL isolato con due operazioni sull'ultimo posto, includendo assegnazione automatica e spostamento. Centralizzare verifica e scrittura in una sola unità transazionale. Se necessario serializzare per tavolo con ordine stabile e rilettura prima della conferma. Attesi eliminazione della lettura doppia, al massimo una conferma sull'ultimo posto, nessun evento duplicato e assenza di deadlock nei test ripetuti.

<a id="s06"></a>

### S06 · Alcune azioni Super Admin risolvono due volte la stessa sessione

**C · Media · Costo M · Rischio alto.** `app/routes/super_admin.py:283-291,1823-1831,2423-2433`, `app/services/super_admin_auth.py:373-434`, `tests/test_super_admin_mfa.py:88-136,172-203`.

Su 24 funzioni con dipendenza esplicita di verifica recente, 22 richiamano direttamente anche `_require_super_admin` nel corpo secondo l'AST. Il valore della dipendenza viene scartato. Ogni risoluzione legge sessione e amministratore. Il costo aggiuntivo stimato è di due SELECT sul percorso positivo senza aggiornamento della sessione.

**Intervento e verifica.** Usare l'amministratore restituito dalla dipendenza come parametro tipizzato della singola richiesta, se non intervengono commit, attese o necessità di una nuova verifica. Mantenere revoca, verifica recente e successivi controlli transazionali. Nessuna cache di autorizzazione fra richieste. Confrontare SELECT e matrice MFA, scadenza, revoca e cambio ruolo. Procedere solo con identici esiti di autorizzazione.

## Roadmap

### Ordine di intervento

Il punteggio serve a confrontare il **primo intervento utile** di ogni scheda. Beneficio B da 1 a 5 in base a frequenza presunta, impatto, evidenza e riduzione del rischio. Costo C con S = 1, M = 2 e L = 3. Punteggio = B/C. A parità prevalgono correttezza, frequenza del percorso e facilità di verifica. Le stime non sono dati di utilizzo. Se una scheda inizia con una diagnosi, la successiva correzione va stimata dopo il risultato.

| Ordine | Schede | B/C | Primo risultato da consegnare |
|---:|---|---:|---|
| 1 | [S01](#s01) | 5/1 = 5 | Verificare la politica upload e allineare l'esempio. Se la divergenza è attiva, gestirla subito con priorità operativa |
| 2 | [U01](#u01) | 5/1 = 5 | Layout privato continuo, fallback limitato al contenuto |
| 3 | [D01](#d01), [D02](#d02) | 5/1 = 5 | Due modifiche separate con test. Una riga per sala e un'unica lettura eventi della pagina |
| 4 | [U03](#u03), [U07](#u07) | 5/1 = 5 | Riprova dopo 503, aggiornamento del KPI senza rimontare |
| 5 | [U13](#u13) | 4/1 = 4 | Test con più hash, identificazione deterministica dell'entry e cache del fallback corretta |
| 6 | [S02](#s02), [U09](#u09) | 4/1 = 4 | Prima correggere la risposta 422 e il caso contatti. Condividere le impostazioni del tab Comunicazioni |
| 7 | [S04](#s04), [S05](#s05) | 4/1 = 4 | Matrice di isolamento e prova concorrente sull'ultimo posto. Se fallisce, anticipare la correzione transazionale |
| 8 | [U04](#u04), [U10](#u10) | 3/1 = 3 | Una lettura condivisa per sessione in corso o feed, debounce solo per il testo |
| 9 | [Q06](#q06), [D08](#d08) | 3/1 = 3 | Riparare lo stop, introdurre misure minime e raccogliere piani su copia PostgreSQL |
| 10 | [D05](#d05) | 3/1 = 3 | Un solo aggregato documenti. Omissione del riepilogo in un passo separato |
| 11 | [U06](#u06), [S03](#s03) | 5/2 = 2,5 | Filtri globali con prova di 101 righe e suite obbligatorie prima del rilascio |
| 12 | [U05](#u05), [U02](#u02) | 5/2 = 2,5 | Giornata senza attese estranee, profilo e versione indipendenti dal pathname |
| 13 | [D03](#d03), [D04](#d04) | 4/2 = 2 | Proiezione campagne e lettura in blocco incassi, con controlli contabili |
| 14 | [Q07](#q07), [U11](#u11), [U12](#u12) | 3/2 = 1,5 | Build riproducibili, ingresso progressivo Super Admin e tour differito |
| 15 | [D06](#d06), [D07](#d07) | 3/2 = 1,5 | KPI aggregati e memoria della ricerca limitata, confrontando i piani |
| 16 | [D10](#d10), [D11](#d11) | 3/2 = 1,5 | Ridurre possesso delle connessioni e lavoro sul loop se la prova con provider lenti conferma l'impatto |
| 17 | [U08](#u08), [U14](#u14) | 3/2 = 1,5 | Invalidazioni mirate dopo le verifiche di identità, bonifica PWA limitata ai casi legacy |
| 18 | [Q01](#q01), [Q04](#q04) | 3/2 = 1,5 | Estrarre un solo dominio con contratto di risposta e test, iniziando dall'agenda |
| 19 | [D12](#d12), [Q02](#q02), [Q03](#q03), [Q05](#q05) | 1/1 = 1 | Misure di coda, rimozioni confermate e parser data condiviso con test |
| 20 | [S06](#s06) | 2/2 = 1 | Riuso del risultato MFA nella stessa richiesta se i test dimostrano parità |
| 21 | [D09](#d09) | 3/3 = 1 | Operazioni massive a blocchi se volumi e memoria ne confermano la priorità |
| 22 | [Q08](#q08) | 1/1 = 1 | Igiene del renderer e provenienza degli asset |

**Sequenza di consegna suggerita.** Il punteggio non obbliga ad attendere gli interventi precedenti quando esiste una dipendenza di correttezza. Avviare S01, i test di S03–S05 e una baseline minima Q06 subito. Per il primo incremento utente abbinare U01, U03 e U07 a prove di navigazione. Per Agenda includere U06 nello stesso ciclo di D01 e D02, poi U05. Dare precedenza ai risultati negativi di sicurezza o integrità. Rivalutare le altre voci dopo misure sui percorsi più frequenti.

### Obiettivo di navigazione quasi istantanea

1. **Al click** aggiornare voce attiva e intestazione senza sospendere la navigazione. Conservare posizione lista, filtri e focus al ritorno. Separare le modifiche non salvate dalla normale navigazione.
2. **Prima del click**, quando l'intenzione è chiara, importare il modulo più probabile. Precaricare soltanto letture piccole, autorizzate e riusabili con la stessa chiave. Non anticipare PDF, mappa, editor e scanner completo.
3. **A cache valida** rendere subito lo snapshot corrispondente a ruolo, identità, club, filtri e pagina. **A cache scaduta** mantenere visibili i dati solo dove consentito, indicare il refresh e pubblicare il nuovo risultato. Per cambio identità o permessi sospendere la visualizzazione privata fino alla verifica.
4. **A freddo** avviare insieme le letture indipendenti. Mostrare prima l'elemento che serve per lavorare, poi metriche, suggerimenti e storico. Un errore del pannello secondario non deve cancellare quello principale.
5. **Dopo una modifica** distinguere successo della scrittura da errore di rilettura. Aggiornare le proiezioni pertinenti e riconciliare in background. Per incassi, emissioni e autorizzazioni confermare sempre lo stato sul server prima di considerare conclusa l'azione.

### Misura del beneficio e protezione dai regressi

| Indicatore proposto | Come raccoglierlo | Criterio iniziale da validare |
|---|---|---|
| Continuità di navigazione | Campionare menu e fallback a ogni frame, distinguere primo ingresso da passaggio interno | 0 frame con navigazione nascosta nei passaggi interni |
| Click → contenuto utile | Marca al click, fine al frame con prima riga, tessera, o stato vuoto confermato. Separare errore e placeholder | A caldo p75 ≤100 ms, p95 ≤250 ms sui percorsi frequenti. A freddo iniziare con riduzione del p75 ≥25% a rete e dati invariati |
| Reattività e stabilità | INP e attività lunghe, React Profiler in build di profiling separata, focus e spostamento dei contenuti | Nessun peggioramento del p75 INP e nessun salto del layout nei casi prima stabili |
| Fetch e prefetch | GET per chiave durante la navigazione, hit a caldo, byte anticipati effettivamente riutilizzati entro 30 s | Zero GET simultanei identici evitabili. Disabilitare prefetch a basso riuso o su connessioni limitate |
| FastAPI e DB | p50/p95 endpoint, query, righe lette, byte JSON, attesa pool, tempo di possesso, RAM e lag del loop | Budget di [D01](#d01)–[D06](#d06) rispettati e nessuna crescita di 5xx o attese di lock |
| Correttezza | Test A/B associazioni, accesso revocato, scadenze, ricevute, storico, QR e concorrenza | Zero differenze inattese nei payload e nelle decisioni di accesso |

Per un confronto prima/dopo fissare commit, build, browser, ruoli e fixture. Ripetere almeno 30 volte per scenario come prima verifica, poi usare campioni più ampi e riportare numerosità per stimare la coda p95. Separare cold start, seconda visita, ritorno oltre TTL, SW aggiornato e profilo offline. Usare desktop e telefono, rete locale e rete limitata. Correlare la richiesta con `request_id` senza registrare token o payload. La prima verifica in ambiente reale richiede accesso autorizzato alle sole metriche pertinenti.

**Rilascio futuro.** Una modifica per volta per loader, query e semantica dei filtri. Prima test di contratto e misure sulla stessa fixture, poi ambiente isolato e rilascio controllato secondo il processo del progetto. Arrestare l'estensione in caso di divergenza tra associazioni, saldi o conteggi, aumento degli errori o peggioramento ripetibile del p95. Mantenere reversibile la proiezione di lettura conservando il contratto precedente. Questo audit non ha eseguito alcuna di queste operazioni di rilascio.

## Verifica

### Protocollo riproducibile

**Build e grafo.** Creare una copia isolata del commit, senza file di ambiente. Usare `frontend/package-lock.json` per ricostruire il grafo in un ambiente dedicato o replicare le versioni locali indicate sopra. Dopo la build leggere `dist/.vite/manifest.json`. Visitare `index.html` e i nomi delle viste, seguire ricorsivamente `imports` con insieme dei visitati, aggiungere `file` e `css` una sola volta e comprimere ogni file singolarmente. Non seguire `dynamicImports` a meno di simularne l'apertura. Per il codice non raggiunto analizzare import, re-export e `import()` letterali con l'AST TypeScript, risolvendo anche `index.ts(x)`. Il conteggio Python considera decoratori di metodo HTTP su app e router, annotazioni e keyword esplicite.

**Browser.** Servire HTML e asset dal dist tramite intercettazione locale su origine fittizia. Rifiutare ogni altra origine. Simulare amministratore con associazione attiva e moduli abilitati, campanello vuoto, una sala e nessun deep link. Ritardare le API di 120 ms e, nel caso U01, il primo JS di Presenze di altri 400 ms. Attivare i link senza hover per isolare il caso senza intenzione anticipata. Confrontare larghezza, identità del nodo sidebar e testo visibile con `requestAnimationFrame`. Il tracciamento delle richieste usa l'orologio del processo di prova, quello dei frame `performance.now()` nella pagina. Gli intervalli sono confrontabili all'interno di ciascuna traccia.

- U06 usa due risposte distinte per offset 0 e 100 e riepilogo con totale 101 e `request_pending=1`. Confermare che il filtro iniziale sia Richieste e osservare entrambe le pagine.
- U07 restituisce 11 poi 22 al secondo GET metriche, con l'orologio avanzato solo durante la seconda navigazione. U03 restituisce 503 al solo profilo. U13 confronta il nome nel manifest e il valore del risolutore per un hash inesistente, poi usa una directory fittizia con un secondo modulo più recente.
- S02 usa un oggetto richiesta sintetico e un errore di validazione costruito in memoria. Il client è stato valutato mediante transpile TypeScript delle funzioni interessate e `fetch` simulato. Q06 usa il modulo di misurazione con configurazione attiva e dipendenze browser simulate.

**SQL.** In un processo di prova senza credenziali usare `APP_ENV=test`, SQLite nuovo in directory temporanea, metadati ORM e insert sintetici. Nessun avvio dell'applicazione con lifespan. Ogni misurazione usa una nuova sessione, configura gli oggetti di contesto prima del timer e conta le istruzioni SELECT/WITH emesse fino al ritorno. Per le route misurate direttamente, fornire un amministratore fittizio già risolto. Usare gli stessi filtri e ordinamento nelle varianti. I numeri non comprendono l'autorizzazione e non sono benchmark HTTP.

| Fixture | Operazione di controllo |
|---|---|
| Una sala, 20 tavoli, 1/100/1.000 prenotazioni confermate collegate alla sala | Contare le righe della SELECT catturata con una count esterna. Ripetere con due aggregati per sala e controllare identità dei dizionari serializzati |
| 100 prenotazioni nella stessa giornata, senza form o eventi | Confrontare `agenda_day_payload` ai limiti 1/25/100 con stessa query e `selectinload(Booking.events)`, stesso ordinamento e serializzatore. Non estendere la parità agli eventi con storico senza altri test |
| 100 soci temporanei con un acquisto emesso a testa da 10 euro e ricevuta da 1.000 centesimi | Eseguire `suggestions` ai limiti 1/25/100 senza allocazioni, poi in futuro aggiungere storni e pagamenti coperti |
| Una campagna, stringa HTML da 16.384 caratteri ASCII e 1/100/1.000 destinatari inviati | Verificare presenza di contenuto e relazione destinatari nella SELECT, confrontare con JSON compatto restituito |
| 100/1.000/5.000 soci, primi 100 temporanei, stesso cognome, email sintetiche distinte | Lista da 25 senza filtro, metriche senza lotti e ricerca diretta per ID crescente. La distribuzione avversa serve a chiarire il costo dei suggerimenti |

### Suite backend e limiti

Per rispettare il vincolo sulle migrazioni è stata esclusa la fixture standard. `tests/conftest.py:39-55` invoca `init_db()` già in raccolta e il lifespan lo richiamerebbe (`app/main.py:74-94`). Usati pytest con `--noconftest`, plugin temporaneo esterno senza startup e `TestClient` senza contesto lifespan per l'app ASSO.N.A.M. Schema creato ex novo dai modelli e nessun upgrade, stamp o riparazione dello schema. Fixture di outbox e mock dei limiter equivalenti a quelli generali, con ripristino del limiter reale nei casi dedicati. Bloccate connessioni esterne. La prima prova bloccava anche il loopback di asyncio su Windows. Dopo aver corretto l'isolamento locale è stata ripetuta la selezione da zero su database nuovo.

**Selezione finale di 144 casi passati** nei seguenti file sotto `tests/`.

- `test_performance_reads.py`, `test_database_http_failures.py`, `test_spa_static_files.py`.
- `test_member_session_revocation.py`, `test_member_accounts.py`, `test_member_account_consolidation.py`, `test_member_accounting.py`, `test_audit_registry.py`.
- `test_upload_execution.py`, `test_svg_upload_security.py`, i quattro casi CSRF, header, upload e dismissione login legacy di `test_security_hardening_audit.py`.
- I primi tre casi di `test_distributed_security_rate_limits.py`. Escluso il quarto (`tests/test_distributed_security_rate_limits.py:130-147`) perché entra esplicitamente nel lifespan dell'applicazione. I precedenti run su sottoinsiemi sono inclusi nel totale finale e non sono stati sommati.

Le prove esistenti già proteggono buone scelte architetturali. Il centro quote verifica tre SELECT con pagine da 25 e 500 e KPI globali (`tests/test_performance_reads.py:36-79`). Form e messaggi hanno prove dedicate su collezioni numerose e pagine successive (`tests/test_performance_reads.py:81-143`). Cache SWR e deduplicazione delle letture concorrenti sono testate separatamente. Estendere quelle prove ai percorsi di navigazione reali offre più valore di una sostituzione generalizzata dello stack.

**Resta fuori dalla prova** la suite Python integrale, lo schema migrato, i test di concorrenza PostgreSQL, l'esecuzione di container e worker, il rendering video, i provider, la configurazione reale di Nginx/CDN, il traffico live e l'offline con SW registrato. I risultati sono riferiti al commit indicato, senza attestare quale immagine sia in esercizio.
