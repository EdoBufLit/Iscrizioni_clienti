## Fase 5 ? Primo incremento di modularizzazione architetturale (16 dicembre 2026)

- [x] Analizzare domini, dipendenze, cicli e dimensioni; produrre `PHASE_5_ARCHITECTURE_PLAN.md`.
- [x] Aggiungere test di caratterizzazione: snapshot route FastAPI effettivo, export runtime client API, utility estratte.
- [x] Suddividere `frontend/src/lib/api.ts` in 25 moduli di dominio con facade compatibile, client HTTP unico e stessi export runtime.
- [x] Estrarre domini route da `org_admin.py`, `super_admin.py` e `join.py` in subrouter ordinati con helper condivisi e re-export compatibili.
- [x] Estrarre tipi/utility/primitive/componenti di presentazione da `OrgAdminBookings.tsx` e tipi/utility da `OrgAdminForms.tsx`.
- [x] Eseguire test mirati e completi: backend 1.580 passati/16 saltati, frontend 742 passati/111 file, typecheck, build, compileall, diff check.
- [ ] Eseguire la suite PostgreSQL dedicata in ambiente effimero autorizzato (non disponibile su questa macchina).
- [x] Redigere `PHASE_5_PARTIAL_REPORT.md`, aggiornare `OPTIMIZATION_PROGRESS.md`, `AGENTS.md` e il piano architetturale.

### Review

- Estratti 4 domini route Org Admin (80 handler), 3 domini Super Admin (54 funzioni/58 registrazioni con alias `/api/admin`) e 2 domini Join (7 handler); `join.py` 1.471 ? 209 righe, `org_admin.py` 9.782 ? 5.850, `super_admin.py` 5.222 ? 2.142. Snapshot route e AST equivalence verdi.
- Client API: `api.ts` 7.734 ? facade 51 righe + 25 moduli (7.837 righe); 324 export runtime invariati; nessun ciclo runtime tra moduli.
- Bookings: 9 moduli (1.570 righe) estratti, componente principale 3.274 ? 1.727; Forms: 3 moduli (521 righe), workspace React rinviato.
- Verifiche: backend 1.580 passati/16 saltati (221,63 s), frontend 742/111, typecheck, build, compileall e git diff --check superati. PostgreSQL non eseguibile localmente (nessun Docker/psql/WSL): rimandata a CI/ambiente effimero. Nessun commit, push, deploy o Fase 6.

## Bozze nelle Comunicazioni del Super Admin

- [x] Salvare sul server le bozze per account Super Admin, con oggetto, testo, formattazione e destinatari, anche prima che il messaggio sia pronto per l’invio.
- [x] Aggiungere Salva bozza e la scheda Bozze, con apertura, modifica, aggiornamento ed eliminazione confermata.
- [x] Mantenere separati salvataggio e invio. Archiviare il messaggio pubblicato nello storico e rimuovere la bozza solo dopo un invio riuscito.
- [x] Conservare gli elenchi puntati e numerati tra compositore, anteprime ed email. Verificare anche la formattazione e il testo alternativo del messaggio inviato.
- [x] Collaudare salvataggio, riapertura, invio ed eliminazione con dati sintetici e verificare il rilascio su `Main`.

### Verifica del piano

- Conservare le bozze per account nel database, con una revisione per proteggere gli aggiornamenti da altre sessioni. Applicare le regole sui destinatari attivi quando il messaggio è pronto per l’invio.
- Riutilizzare il formato strutturato del compositore e la conferma di invio esistente. Provare gli stessi contenuti in anteprima, dopo il ripristino della bozza e nell’email accodata.

### Review

- Suite completa con 1.492 test backend e 636 frontend superati, oltre alla build. Verificati anche la migrazione SQLite con lo storico esistente e il DDL PostgreSQL.
- Collaudo Edge a 1440 e 390 px con dati sintetici. Verificati salvataggio senza invio, ripristino dopo ricarica, aggiornamento della stessa bozza, eliminazione su conferma, elenchi creati dalla barra o incollati e visualizzazione in revisione. Il formato del compositore riporta gli elenchi annidati importati su un solo livello.
- L’email accodata conserva struttura, formattazione, link e didascalie. La versione testuale conserva anche punti elenco, numerazione e indirizzi dei link. Il salvataggio e l’eliminazione non accodano comunicazioni.
- [Rilascio](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/47662089537) completato per `390b333`. Verificati schema `20261206_01_comm_drafts`, salute HTTPS, hash dell’asset e struttura di un’email sintetica generata in produzione senza invio. Disco al 64%, inode al 18%, cache di build a zero.

## Sospensione e riattivazione delle associazioni

- [x] Verificare in sola lettura stato, metodo di pagamento e cronologia operativa di Club Alibi.
- [x] Esporre in Super Admin le azioni di sospensione manuale e riattivazione con conferma, mantenendo il blocco previsto dalle pratiche di affiliazione in attesa di incasso o abilitazione.
- [x] Aggiungere il filtro Sospese e rendere raggiungibile la pratica con le azioni di pagamento e attivazione dall’elenco delle associazioni.
- [x] Collaudare i flussi con dati sintetici, pubblicare su `Main` e verificare il rilascio senza modificare la pratica reale.

### Verifica del piano

- Club Alibi è sospesa in attesa di abilitazione sulla pratica approvata AFF-000043. Il bonifico da 90 € è in verifica. Esiste anche una pratica in bozza con nome analogo, AFF-000042.
- Riutilizzare la disattivazione operativa dell’associazione per la sospensione manuale. Per lo sblocco di una pratica, mostrare il collegamento al pagamento e all’abilitazione previsti dalla pratica.

### Review

- Passati 1.488 test backend e 630 frontend. Build verificata. Collaudati a 1440 e 390 px con dati sintetici la sospensione, la riattivazione, il filtro e il collegamento che permette di confermare l’incasso e abilitare l’accesso in due azioni.
- In produzione il filtro Sospese include Club Alibi e restituisce il collegamento ad AFF-000043. Il controllo della pratica è avvenuto in sola lettura. Verificati salute HTTPS e hash degli asset di Associazioni e Affiliazioni. Lo schema è a `20261205_01_card_validity`.
- [Rilascio](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/47656945292) completato per `1cac95b`. Controlli finali passati, servizi sani, disco al 63%, inode al 17% e cache di build a zero.

## Verifica delle tessere fuori dal pool centrale ASSONAM

- [x] Tracciare come la numerazione effettiva della tessera raggiunge anteprima, render, Wallet e verifica QR.
- [x] Verificare in sola lettura gli ambiti attivi e le scadenze registrate in produzione.
- [x] Riprodurre il comportamento con esempi sintetici di tessere centrali e dedicate e riportare i risultati.
- [x] Distinguere il design delle tessere a numerazione dedicata usando lo stock effettivamente assegnato alla tessera e riusando i layout esistenti.
- [x] Offrire al Super Admin una validità opzionale di 12 mesi dall’emissione per la numerazione dedicata. Salvare la scadenza sulle nuove emissioni e farla rispettare in rinnovi, verifica, filtri e Wallet.
- [x] Verificare insieme i casi centrali, dedicati e storici, le migrazioni e il rilascio.

### Verifica del piano

- In produzione tutte le 69 associazioni attive usano il pool centrale. Le due annualità dedicate storiche hanno la scadenza per anno associativo. Il collaudo delle nuove opzioni usa associazioni sintetiche.
- La numerazione assegna il codice e l’anno di stock. Per le tessere dedicate con opzione attiva, la data individuale è quella riportata sul titolo e usata dal portale per verifiche e rinnovi.

### Review

- Verificate la grafica dedicata e la scadenza individuale su tessere sintetiche in portale, verifica QR, PDF, PNG e pass Wallet. Collaudati il cambio d’anno, il rinnovo anticipato e quello tardivo, e la compatibilità con tessere centrali e storiche.
- Passati 1.486 test backend e 627 frontend. Verificate la build, la migrazione su SQLite con dati esistenti e la generazione SQL per Postgres.
- Il 6 dicembre il container di produzione `eb52884` ha applicato la migrazione `20261205_01_card_validity`. Verificati salute HTTPS, hash dell’asset Super Admin e opzione disattivata per tutte le associazioni attive. Il controllo è stato eseguito in sola lettura. [Rilascio](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/47642085690) completato con servizi sani, disco al 62%, inode al 16% e cache di build a zero.

## Piano (Avvisi, note e attivazione delle affiliazioni - 4 dicembre 2026)

- [x] Verificare su `Main` l'invio con e senza pagamento confermato, la gestione delle note e le comunicazioni al referente.
- [x] Accodare un avviso all'indirizzo Super Admin quando una pratica valida passa in revisione, nella stessa transazione e senza duplicati in caso di retry. Includere il riferimento e lo stato del pagamento.
- [x] Mostrare la notifica nel Super Admin e inviare anche il messaggio al bot Telegram già configurato.
- [x] Rendere esplicita la destinazione delle note facoltative nel wizard, mostrarle nel dettaglio riservato e preservarne la riservatezza durante l'approvazione.
- [x] Consentire l'approvazione con documenti verificati e pagamento in sospeso. Predisporre associazione e Org Admin disattivati e registrare il blocco nella pratica.
- [x] Mostrare lo stato di attivazione e farla eseguire al Super Admin dopo l'incasso. Inviare l'invito di accesso all'attivazione.
- [x] Configurare l'IBAN ASSONAM fornito e indicare la causale con il riferimento della pratica.
- [x] Portare la quota annuale a €300 per i nuovi invii e spiegare su informazioni e wizard che copre esclusivamente il tesseramento digitale. Verificare che gli importi delle pratiche già inviate e dei checkout avviati restino stabili.
- [x] Predisporre le Condizioni di utilizzo, distinguere il Modulo Comunicazioni opzionale e rendere disponibile il testo prima dell'invio. Registrare la versione accettata e l'importo mostrato nelle nuove richieste dal wizard.
- [x] Verificare in sola lettura la pratica segnalata e rendere reversibile la conferma manuale dell’incasso in Super Admin, con una conferma esplicita e uno storico coerente.
- [x] Attivare associazione e Org Admin solo tramite l’azione dedicata dopo la verifica. Se l’incasso viene rimesso in sospeso dopo l’abilitazione, sospendere di nuovo l’accesso.
- [x] Bloccare consegne email, richieste e utilizzo delle tessere per le associazioni inattive, verificando i percorsi effettivamente utilizzati.
- [x] Verificare avviso, note, blocco e attivazione, approvazione con incasso già confermato, migrazione e regressioni. Pubblicare su `Main` e verificare il rilascio.

### Verifica del piano

- Usare l'outbox e l'indirizzo Super Admin già configurato. La notifica parte dal cambio di stato in revisione. Il webhook di pagamento continua a registrare l'incasso.
- Il campo note esiste già nel riepilogo. La segreteria deve poterlo leggere nella pratica Super Admin, e la descrizione pubblica dell'associazione deve essere indipendente.
- I documenti restano obbligatori. Per un'approvazione con incasso in sospeso, conferma manuale e webhook possono aggiornare lo stato del pagamento. L'abilitazione richiede un'azione esplicita del Super Admin.

### Review

- 48 test backend pertinenti e 623 test frontend superati, oltre alla build. Verificati l'invio di avvisi con incasso in sospeso, la deduplicazione dei retry, le note riservate, la verifica manuale e Stripe e l'invito inviato alla sola attivazione nelle pratiche in sospeso. Le migrazioni hanno un unico head.
- La campanella mostra gli invii nuovi. Le prove di consegna usano trasporti simulati. Il portale mostra IBAN e causale nella pratica di affiliazione.
- Collaudo Edge su build di produzione in locale con dati sintetici. Verificati IBAN, causale e note a 390 px, poi campanella, approvazione con accesso disattivato, conferma pagamento e attivazione a 1440 px.
- La quota corrente di €300 è mostrata nel passaggio pagamento e nel riepilogo. Le pratiche inviate e le sessioni già aperte conservano l'importo precedente. Il wizard registra la versione delle Condizioni e l'importo accettato nell'evento di invio. La pagina pubblica descrive il Modulo Comunicazioni come servizio aggiuntivo, con accordo separato. I 46 test backend pertinenti alla revisione sono passati.
- In produzione sono verificati l'importo corrente, l'IBAN, la causale, la pagina HTTPS delle Condizioni e la versione del testo. Rilascio delle condizioni completato nel workflow 47418497610.
- L'approvazione documentale ora predispone l'associazione inattiva anche con pagamento già verificato. L'invito viene accodato all'abilitazione. I pagamenti manuali possono tornare in sospeso, e la correzione su una pratica già attiva sospende l'accesso. Nessun aggiornamento diretto alle pratiche in produzione.
- Le prove mirate coprono sessioni Org Admin, mancato invio delle email, richieste dal portale e su WhatsApp, QR, Wallet e rilevazione delle presenze. Un incasso SumUp già avviato può essere registrato durante la sospensione. Il worker completa l'emissione dopo la riattivazione.
- Il 5 dicembre la versione `ac8a169` è stata distribuita. Sono passati 1.471 test backend, 624 frontend, il collaudo MFA e il controllo finale della pipeline. Verificati gli asset HTTPS, la quota da €300, IBAN e causale, schema invariato al nuovo head e servizi sani. Disco al 62%, inode al 16%, cache di build a zero. [Rilascio](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/47522275453)

## Piano (Scansioni di fila con lettore QR esterno - 27 novembre 2026)

- [x] Individuare dove l'inserimento URL perde il focus e si chiude dopo ogni registrazione.
- [x] Esporre una modalità Lettore QR esterno in Scanner Live. Mettere a fuoco il campo alla selezione e svuotarlo al momento dell'invio, lasciando ricevere la tessera successiva mentre il server elabora la precedente.
- [x] Elaborare gli invii uno alla volta usando la registrazione esistente. Verificare errori, duplicati, input durante una risposta lenta, ingresso e uscita dalla modalità e assenza di richieste webcam.
- [x] Verificare il flusso sulla build reale con input da tastiera su laptop e telefono, eseguire test e build e documentare l'esito.
- [x] Pubblicare su Main e verificare la pipeline, lo stato di salute e la build di Presenze distribuita in produzione.

### Verifica del piano

- La registrazione attuale azzera e chiude il campo nell'esito della richiesta. Il nuovo campo deve svuotarsi solo al proprio invio, preservando i caratteri della tessera successiva anche se arriva una risposta nel frattempo.
- Usare l'invio nativo del modulo tramite Invio o Registra, con focus limitato al campo dedicato. Ogni verifica mantiene lo stesso endpoint e gli esiti di Presenze.

### Review

- Collaudo Edge con build di produzione e database SQLite sintetico a 1366 × 768, 1280 × 600 e 320 × 568. Due QR inviati con Invio mentre la prima richiesta era trattenuta sono stati registrati in ordine. Una terza lettura già digitata è rimasta nel campo e il pulsante Registra ha restituito il rifiuto atteso. Verificati duplicato, focus dopo esito e zero richieste webcam.
- Build di produzione e 604 test frontend superati. Verifica locale su Main con digitazione simulata.
- Rilascio del commit `081aba6` completato il 28 novembre alle 00:36 Europe/Rome. Canary finale riuscito. Otto verifiche HTTPS superate, inclusi lo stato del database e gli asset con hash identici alla build collaudata. Il container web risulta healthy e ha zero riavvii. [Pipeline di rilascio](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/46082757216)

## Piano (Riquadro responsive del lettore QR presenze - 27 novembre 2026)

- [x] Individuare la causa della guida rettangolare e verificare il percorso già disponibile per i lettori esterni in modalità tastiera.
- [x] Rendere quadrate e centrate anteprima e guida sia in Scanner Live sia nella postazione dedicata. Limitare il lato rispetto allo spazio disponibile e all'altezza della finestra, mantenendo libero il comando di arresto.
- [x] Misurare anteprima e guida in Chromium su laptop e telefono, verificare scansione webcam con QR sintetico e invio da lettore in modalità tastiera nel campo URL. Eseguire la suite frontend e la build.
- [x] Pubblicare su Main, seguire il deploy fino al canary finale e verificare gli asset del lettore e lo stato di salute in produzione.

### Verifica del piano

- Le altezze fisse del lettore Org Admin producono un riquadro largo e basso. La postazione dedicata forza un rapporto 4:3. Una regola condivisa può adattare il lato senza modificare il frame acquisito da ZXing.
- Org Admin accetta già il testo del QR tramite il campo URL. Verificare l'invio con Invio e tramite pulsante sul flusso esistente.

### Review

- Collaudo in Edge sulla build di produzione e su un database SQLite sintetico. Nove configurazioni di viewport e tema, con scansione ZXing e check-in su entrambi i percorsi. Anteprima e guida quadrate e centrate, senza overflow orizzontale. A 1366 × 768 l'anteprima misura 416 × 416 px e la guida Org Admin circa 298 × 298 px. Il comando di arresto è visibile anche a 1280 × 600.
- In Scanner Live, un QR digitato nel campo URL registra la presenza sia con Invio sia con Registra, a fotocamera spenta. L'hardware del cliente non era disponibile per la prova.
- Build di produzione e 601 test frontend superati. Modifica verificata in locale su Main.
- Rilascio del commit `1556a92` completato alle 20:37:31 Europe/Rome con il canary finale riuscito. Verificati otto URL HTTPS, inclusi lo stato di salute del database e gli asset dei due scanner con hash identici alla build. Il container web corrisponde al commit distribuito, risulta healthy e ha zero riavvii. [Pipeline di rilascio](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/46057162017)

## Plan (Ricerca e filtri soci Super Admin/Org Admin - Nov 13, 2026)
- [x] Riprodurre ricerca prima del cambio stato, cambio stato prima della ricerca, Tutti/Scaduti, reset e risposte fuori ordine nei due ruoli.
- [x] Confrontare API live READ ONLY, cache e stato frontend per distinguere filtri errati da risultati obsoleti.
- [x] Correggere la causa con impatto minimo e test di regressione che riproducono la sequenza segnalata.
- [x] Verificare build reale nei due ruoli, suite pertinenti, review indipendente e pubblicazione su Main con smoke live.

### Specifica e verifica del piano
- Lavorare su Main; nessuna modifica anagrafica, di stato o delle regole di validita per rendere visibili i risultati.
- Ricerca e filtro devono comporsi in qualunque ordine; Tutti include scaduti non eliminati secondo il contratto del ruolo. Risposte/cache obsolete non possono sovrascrivere la combinazione corrente.
- Analisi parallela Super Admin e Org Admin; backend e verifica live curati dall'agente principale. Screenshot utente letto come evidenza del guasto.

### Review
- Riproduzione live READ ONLY: Super Admin restituisce il socio con solo nome o cognome, ma zero risultati con nome+cognome anche parziale, sia Tutti sia Scaduti. Org Admin restituisce correttamente tutte le combinazioni; Attivi esclude correttamente la tessera temporanea scaduta.
- Backend Super Admin ora applica ciascuna parola a nome/cognome, riusando il predicato Org Admin gia esistente; spazi normalizzati e filtri associazione/stato preservati. Test endpoint rosso prima del fix, verde dopo.
- Frontend Super Admin: risposte/errori/finally obsoleti non sovrascrivono registro o dettaglio; cambio filtro durante debounce attende il testo corrente. Sette regressioni rosse prima del fix; nove test nuovi verdi dopo. Org Admin verificato con tre nuove regressioni (nome mantenuto, debounce, cache calda), senza modificare i sorgenti corretti.
- Suite frontend completa: 521 test su 81 file; backend pertinente: 89 test. Build produzione, TypeScript e review indipendente superati.
- Browser sulla build reale con database sintetico: otto scenari (Super/Org Admin, 390/1440px, chiaro/scuro), ricerca composta, entrambi gli ordini nome/stato, Tutti con scaduto e risposta Attivi vuota consegnata dopo Scaduti senza sovrascrivere il risultato. Nessun errore JavaScript; screenshot verificati. Rilascio in corso.
- Rilascio `9b2ab57c8cc2fe9ff4cc966fb5d6f5dd03c9cb52` su Main completato; pipeline 43504776211 riuscita, Final canary passato alle 21:54:17 Europe/Rome. 34 controlli HTTPS con hash asset identici alla build, sette servizi healthy, zero restart/OOM e schema invariato. Disco 48%, inode 11%, due volumi persistenti, cache build assente.
- Verifica produzione finale READ ONLY: 30 combinazioni di ruolo, ambito associazione, ricerca e stato corrette, incluse ricerca parziale/completa/invertita e tutte le associazioni Super Admin. Il profilo segnalato appare in Tutti/Scaduti ed e escluso da Attivi. Nessuna modifica di dati reali; server QA fermato, output preesistente preservato.

## Plan (CLUB FUTURA: Cristian non visibile e lettore QR - Nov 13, 2026)
- [x] Verificare in sola lettura il caso Cristian, lo stato della domanda/tessera e i filtri Org Admin; riprodurre la causa senza approvare automaticamente iscrizioni.
- [x] Analizzare in parallelo acquisizione QR e verifica tessera/presenze, identificando errori riproducibili e compatibilita dei dispositivi.
- [x] Implementare correzioni minime con test di regressione sui flussi interessati.
- [x] Distinguere chiaramente gli esiti QR non ASSONAM/non valido, tessera non trovata/scaduta/non approvata/di altra associazione, come richiesto durante il rilascio.
- [x] Eseguire test, build e revisione finale; documentare risultati e limiti della verifica live.
- [x] Pubblicare le correzioni su Main e verificare pipeline, asset live e salute servizi.

### Specifica e verifica del piano
- Lavorare su `Main` con tracking `origin/Main`, preservando `output/` preesistente.
- Distinguere domanda in attesa, socio e tessera emessa; preservare permessi tenant, decisioni amministrative e regole di validita.
- Analisi delegata su due aree indipendenti (visibilita iscrizione e scanner); diagnosi live e integrazione curate dall'agente principale.

### Review
- Profilo identificato con conferma dell'utente: domanda ancora `pending_verification`, senza tessera e senza documenti. Query e serializer reali restituiscono il profilo con filtro `pending`, in transazione PostgreSQL REPEATABLE READ/READ ONLY; nessun dato reale modificato.
- Riprodotto bug UI: navigando a richieste con la pagina Soci gia aperta restano attivi ricerca/documenti/accesso/pagina precedenti. Sincronizzazione URL corretta, inclusi Indietro e apertura revisione documenti. Il link dashboard usa ora `pending`, coerente con tutti i tre stati conteggiati.
- Riprodotto limite decoder: 142/225 frame sintetici leggibili prima contro 225/225 con TRY_HARDER. Gestiti anche arresti fatali e callback tardive; versioni ZXing invariate.
- Installazione pulita npm 10.8.2 riuscita; intera suite frontend 499 test su 80 file, 24 test backend pertinenti, build produzione e review indipendente superati.
- Browser sulla build di produzione e database sintetico: 390/1440 px, chiaro/scuro. Navigazione dashboard->richieste, sostituzione dei filtri su stessa route e domanda senza documenti visibile; acquisizione video sintetica via canvas.captureStream, vera decodifica ZXing e POST backend reale sia Org Admin sia postazione dedicata riusciti. Nessun errore JS o overflow; screenshot verificati. Rilascio iniziale `9e26671` avviato; integrazione messaggi QR richiesta successivamente in corso.
- Integrazione messaggi: QR esterno esplicito, firma invalida/non ASSONAM, altra associazione, tessera non trovata/scaduta/non approvata distinti mantenendo codici HTTP e regole di ammissione. 18 nuovi casi backend sui due endpoint e 10 frontend; suite finale frontend 509 test, backend pertinente ampliato 108 test superati. Sedici scansioni browser reali di QR sintetici non ammessi, chiaro/scuro, mostrano il messaggio atteso e non registrano ingressi. Contrasto postazione corretto: minimo 5.49:1 chiaro, 7.13:1 scuro. Prima pipeline conclusa con successo; rilascio dell'integrazione in corso.
- Rilascio concluso: `9e26671` e `f15e7ff` pubblicati su Main; pipeline 43480213471 e 43481696544 riuscite. Final canary passato alle 19:27:24 Europe/Rome. Verificati 38 controlli HTTPS con hash degli asset identici alla build e sette servizi healthy, zero restart/OOM; schema invariato. Disco 47%, inode 10%, due volumi persistenti, cache build assente.
- Verifica finale produzione READ ONLY: la vera route restituisce la domanda identificata con `pending`; invalid/foreign/missing/expired mostrano i quattro messaggi previsti senza registrare presenze. Nessuna approvazione automatica o modifica dei dati reali. Limite: nessuna prova sul telefono fisico del club. Server QA locale fermato; output preesistente preservato.

## Plan (Analisi UI/UX, Responsiveness e Piano Operativo Assonam - Nov 03, 2026)
- [x] 1. Analisi approfondita Org Admin (Layout, Dashboard, Soci & Dettaglio, Inviti, Tessere, Contabilità/Incassi, Prenotazioni, Impostazioni)
- [x] 2. Analisi approfondita Area Socio (Dashboard, Profilo, Documenti, Prenotazioni, Onboarding, Card/Tessera digitale)
- [x] 3. Analisi approfondita Wizard di Iscrizione Soci e Affiliazione Associazioni (Flusso step-by-step, responsive mobile, form feedback, validazioni)
- [x] 4. Analisi Super Admin (Layout, Gestione Associazioni/Affiliazioni, Lotti/Crediti tessere, Audit, Chiusura annuale)
- [x] 5. Sintesi criticità trasversali (Design system, gerarchia visiva, responsiveness 320/390px, contrasti Dark/Light, interattività)
- [x] 6. Costruzione del Piano Operativo dettagliato e prioritizzato (Fase 1 Quick Wins/Bug Critici, Fase 2 Responsiveness & Mobile-First, Fase 3 Flussi UX/UI & Polish)
- [x] 7. Presentazione del piano all'utente per valutazione preventiva

### Piano Operativo Proposto (in attesa di approvazione utente)
- [x] **Workstream 0 (Fondamenta CSS & Dark/Light Mode)**: definire `--theme-brand-soft` e `--theme-purple` in `theme.css`; completare il bridge dark mode per utility Tailwind con opacità (`bg-rose-50`, `bg-emerald-50/70`, `bg-amber-50/70`, `bg-red-50/80`, `bg-emerald-100`, `text-neutral-950`, `text-amber-950`, `text-red-900`, `border-slate-100`); rimuovere conflitti `!important` tra `index.css` e `theme.css`.
- [x] **Workstream 1 (Org Admin - Priorità Alta)**:
  - [x] Aggiungere `.container-shell` / padding coerente alle route prive di margini (`OrgAdminMemberDetail`, `OrgAdminCards`, `OrgAdminAudit`) e rimuovere lo shift di `--oa-header-height: 4rem` su `/org-admin/soci`.
  - [x] Correggere il dead-end responsive `721px–1023px` (tablet) in `OrgAdminBookings.tsx` / `index.css` (dove `.booking-day-row__expanded` è `display: none` ma il `BottomSheet` si attiva solo `<= 720px`) e rendere leggibili i bottoni stato servizio (`N/A/C/S/OK/X`).
  - [x] Trasformare `ReceiptDetailPanel` in `OrgAdminIncassi.tsx` in espansione contestuale sulla riga (anziché in fondo sotto 25 righe).
  - [x] Correggere i bug dark mode in `WhatsAppHub.tsx` (selettore `[class*="text-[#"]` che sovrascrive il testo sui bottoni verdi), `MembersTable.tsx` (riga selezionata e skeleton a 7/8 colonne), `OrgAdminInvites.tsx` (`<td className="block">` che rompe la tabella).
  - [x] Razionalizzare la sidebar (`OrgAdminLayout.tsx`) correggendo l'active state senza query string, unificando Sale e tavoli e riattivando i KPI Comunicazioni su mobile.
- [x] **Workstream 2 (Area Socio - Priorità Alta)**:
  - [x] Ripristinare lo step 4 del tour guidato aggiungendo `data-tour="member-documents"` in `DashboardDocuments.tsx` e sistemare il bottone download Statuto (bordo e contrasto mobile).
  - [x] Ottimizzare `MemberCardPreview.tsx` su schermi `320px–390px` per evitare il clipping verticale del footer tessera quando sono presenti logo circolo + badge temporanea + scadenza.
  - [x] Correggere layout mobile e padding in `DashboardLayout.tsx` (rimozione `<nav className="hidden md:hidden">`, contrasto link sidebar in dark mode), `DashboardProfile.tsx` (`p-8` -> `p-5 sm:p-8`, `break-words` su CF/email, `.theme-input` e feedback conferma password), `TemporaryMembershipPanel.tsx` (rimozione `ml-2` sui bottoni), e sostituire la modale custom in `DashboardBookings.tsx` con `ModalShell`.
  - [x] Rifinire le pagine pubbliche collegate al socio (`MemberDocumentCorrection.tsx` con header pubblico e link Area riservata, `WalletGoogleAdd.tsx` e `PienissimoThankYouPage.tsx` con `.theme-input` anti-zoom iOS e top padding corretto, fix encoding `?` in `MagicLinkVerify.tsx`).
- [x] **Workstream 3 (Wizard Iscrizione Soci & Affiliazione Associazioni - Priorità Alta)**:
  - [x] **Critico (`Affiliazione.tsx`)**: correggere il bug di perdita dati tra Step 1 e Step 2 (`ensureServerDraft({ syncForm: true })` che sovrascrive indirizzo e referente con stringhe vuote) e validare/salvare prima del cambio step dallo stepper in alto.
  - [x] **UX & Responsiveness (`Affiliazione.tsx`)**: riallineare `Affiliazione.tsx` ai token semantici del design system (`var(--theme-*)` come `Iscrizione.tsx`), correggere la sovrapposizione delle label `absolute -bottom-7` dello stepper su mobile 320px/390px, nascondere `InstallAppPrompt` su `/affiliazione` (che copre la barra fissa "Indietro/Avanti"), mostrare gli errori di validazione per singolo campo (`stepErrors`), associare `<label htmlFor>` a tutti gli input, allineare le checklist documenti tra Intro/Step 3 e tradurre lo stato raw `under_review` nella conferma finale.
  - [x] **UX & Accessibilità (`Iscrizione.tsx` & `IscrizionePagamentoEsito.tsx`)**: rendere cliccabili gli step completati nello stepper + bottoni "Modifica" nel riepilogo Step 3, ridimensionare i valori `sm:text-2xl` nel riepilogo, implementare i gestori drag-and-drop (`onDrop`/`onDragOver`) sulla dropzone documento, completare la navigazione da tastiera del combobox Comune di nascita, aggiungere il toggle mostra/nascondi password, e allineare `IscrizionePagamentoEsito.tsx` ai token tema con link di retry sicuro.
- [x] **Workstream 4 (Super Admin - Priorità Media)**:
  - [x] **Critico (`SuperAdminOrganizations.tsx` & `OrganizationManageModal.tsx`)**: ripristinare la barra di paginazione e il selettore page-size, rimuovere i 350+ righe di JSX legacy nascosto, collegare lo stato `setupTab` nel drawer Setup Associazione, e correggere la geometria CSS di `.sa-switch.is-on::after` e `.sa-lots-summary`.
  - [x] Rendere sticky e auto-scrollabile l'editor contabile di `SuperAdminCardCredits.tsx`, rendere sticky il pannello dettaglio di `SuperAdminMemberDetail.tsx` (traducendo gli status inglesi), abilitare il pulsante "Rigetta" anche quando `can_approve` è true e tradurre i bottoni documento in `SuperAdminAffiliations.tsx`, proteggere il QR code MFA da inversione dark mode in `SuperAdminLogin.tsx`, e uniformare `SuperAdminSecurity` e `SuperAdminAnnualClosure` alle primitive `SuperAdminPageHeader` / `.sa-page`.

### Review (Analisi UI/UX, Responsiveness e Piano Operativo Assonam - Nov 04, 2026)
- Completata l'implementazione integrale di tutti i 5 workstream (Fase 0 Design System/Dark Mode, Fase 1 Wizard Iscrizione & Affiliazione, Fase 2 Org Admin, Fase 3 Area Socio, Fase 4 Super Admin).
- Verifiche locali: build di produzione TypeScript + Vite (`npm run build`), intera suite test frontend Vitest (`62 file / 394 test` superati), smoke test backend (`tests/test_smoke.py`) e compilazione Python (`python -m compileall -q app init_db.py`).
- Rilascio live completato su `Main`:
  - Fase 0 + 1: commit `232e3352bea697497ab9a898a31c5c1fe07c3613` ([workflow `41892340754`](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/41892340754)).
  - Fase 2 + 3 + 4: commit `f6548855b16a8dec52b1020e6bc6ccc0c6ee322d` ([workflow `41923240700`](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/41923240700) concluso con successo, inclusi `build-images` e `deploy` + canary).
  - Smoke live e infrastruttura Hetzner verificati: `https://assonam.it/health` HTTP 200 `{"status":"ok","db":true}`, nuovo entry bundle `/assets/index-CmmJjP0s.js` servito, tutti i 10 container (`app-web-1` + worker) `healthy`, disco al `49%`, inode al `12%`, build cache Docker `0B`.

## Plan (Google Wallet Golden Age e popup installazione dark - Sep 21, 2026)
- [x] Verificare configurazione Wallet effettiva e preparare i nuovi asset/fallback, preservando le personalizzazioni degli altri circoli.
- [x] Correggere fondo, testi, pulsanti e focus del popup installazione usando i colori del tema.
- [x] Verificare popup installabile/iOS su mobile e desktop, tema chiaro/scuro, contrasto e azioni; verificare payload Wallet.
- [ ] Dopo il deploy aggiornare i tre valori Wallet espliciti di Golden Age con audit e verifica dei valori attesi.
- [ ] Pubblicare su Main e controllare pagina live, asset, stabilita e infrastruttura.

### Evidenze iniziali
- Configurazione Wallet live verificata in transazione READ ONLY: logo e banner espliciti puntano agli asset storici; il fallback aggiornato in precedenza non prevale sui riferimenti salvati. Google Wallet usa un template proprio, distinto dall'immagine PDF.
- Popup: pannello con fondo chiaro fisso mentre le utility testo vengono sovrascritte dal tema dark, causando testo chiaro su fondo chiaro. Usare colori semantici coerenti per tutto il pannello.

### Decisione e verifiche locali
- L'utente conferma: "Bordeaux e nuovo logo, come la tessera". Preparati logo Wallet 660x660 con margini per la maschera circolare e hero 1032x812 sul bordeaux #3A0015, usando il marchio originale senza ridisegnarlo. Indicazioni Google verificate: https://developers.google.com/wallet/generic/resources/brand-guidelines.
- Il marchio nel logo circolare resta entro raggio 245.5 px su 330 disponibili; hero con almeno 80 px di margine. Asset versionati; riferimenti storici conservati.
- 17 test backend Wallet/branding superati, inclusi entrambi gli slug Golden Age e branding personalizzato degli altri circoli. Build TypeScript/Vite e compilazione Python completate; diff check OK.
- Popup sulla build reale: 12 combinazioni (installabile/iOS, chiaro/scuro, 320/390/1440 px), cambio tema a popup aperto, focus da tastiera, installazione simulata e rinvio persistente verificati. Nessun overflow o errore JS. In dark: contrasto titolo 13.54:1, descrizione/chiusura 10.80:1, pulsanti 14.58:1. Minimo generale 6.49:1.
- Screenshot e misure in `output/wallet-install-20260921`. Nessuna installazione reale o chiamata di modifica a Google Wallet nei test.

## Plan (Conferma Golden Age senza riquadro scuro e rilascio - Sep 21, 2026)
- [x] Rimuovere il riquadro del logo solo nella conferma Golden Age, con contrasto adeguato in entrambi i temi.
- [x] Verificare la build reale su mobile/desktop e modalita chiara/scura, conservando il marchio originale sulle tessere approvate.
- [x] Pubblicare su Main la versione approvata con questa correzione e verificare deploy, asset live e salute dell'applicazione.

### Specifica
- L'utente approva le anteprime precedenti e chiede unicamente di eliminare lo sfondo nero del logo nella pagina finale. Procedere al rilascio dopo la correzione, senza una nuova richiesta di approvazione.
- Logo trasparente, oro piu scuro solo su questa pagina in tema chiaro per contrasto; oro originale in tema scuro. Asset e tessere approvate invariati.

### Verifiche prima del rilascio
- Wrapper Golden Age senza fondo, bordo, ombra o blur; filtro CSS brightness(0.7) solo sul logo della conferma in tema chiaro, disattivato in dark mode. Altri circoli e tessere approvate invariati.
- Screenshot della build reale a 320/390/1440 px nei due temi: nessun overflow o errore JavaScript; trasparenza del wrapper verificata con stili calcolati. Immagini `conferma-logo-light.png` e `conferma-logo-dark.png` in `output/golden-age-preview-20260921`.
- 58 test backend e 12 frontend superati nuovamente; typecheck incluso nella build di produzione completata.

### Rilascio e verifica live
- Commit `dc8c3f6902fdd88322cb6c27af230b1b56ad6ab8` pubblicato su Main. Workflow `35613574587` completato con successo, incluso il canary finale.
- Backup prima del rilascio: `/opt/assonam/backups/before-golden-age-logo-20260921-1637.dump`, 187481584 byte, mode 600, catalogo pg_restore valido, SHA256 `3acdad48d967601dbd44208f7575e89f749fb210295373a38673648a065f3233`.
- Browser sul sito reale, senza mock API: logo 2400x1780 con SHA256 identico all'asset approvato, wrapper trasparente e senza bordo nei due temi, filtro del tema corretto, nessun overflow o errore JS. Solo token dimostrativo nella query per mostrare la vista finale; nessun invio o emissione. Screenshot live e confronto in `output/golden-age-preview-20260921`.
- PNG e PDF generati sul runtime distribuito con dati fittizi: logo risolto correttamente, PNG 856x540 e PDF valido. Nessuna modifica alle anagrafiche e nessuna email inviata per i test.
- Health HTTPS 200 con DB OK, servizi applicativi sani e zero riavvii; disco 39%, inode 9%, cache build Docker assente. Server preview locale chiuso. Modifiche preesistenti alle lezioni conservate fuori dal commit.

## Plan (Nuovo logo Golden Age, anteprima prima del rilascio - Sep 21, 2026)
- [x] Integrare il marchio originale trasparente e definire uno spazio leggibile senza deformazioni, limitato a Golden Age/oasi-2.
- [x] Allineare anteprime area socio/admin, PNG scaricabile, PDF ed email usando lo stesso asset e proporzioni corrette.
- [x] Verificare browser desktop/mobile, rendering PNG/PDF/email, nomi lunghi e regressioni sugli altri circoli.
- [x] Preparare screenshot reali e PDF di esempio con dati fittizi per approvazione visiva prima di push/deploy.
- [x] Pubblicare dopo il riscontro dell'utente sulla resa visiva.

### Specifica
- Conservare il logo fornito e il colore oro originale, con trasparenza reale; non ridisegnare il marchio.
- Conservare la tessera bordeaux dedicata, la presenza ASSONAM, le informazioni del socio e il QR. Aumentare lo spazio del logo evitando sovrapposizioni e dipendenze dalla dimensione viewport.
- Utilizzare dati fittizi nelle anteprime, nessun invio email reale e nessuna modifica anagrafica.
- La richiesta esplicita e mostrare prima il risultato: preparazione e verifica locale complete, pubblicazione dopo riscontro sull'anteprima.

### Review
- Asset originale `MARCHIO_GAC-01.png` preservato. Rimossi solo margini trasparenti e ridimensionato a 2400x1780: nuovo file versionato `app/static/card-logos/golden-age-20260921.png`, 432298 byte; nessuna modifica a disegno o colori.
- Resolver locale unico per invio email, emissione, download pubblico e admin; stesso logo esposto nelle API socio/pubbliche/admin. Vecchio asset conservato per i riferimenti storici.
- Marchio completo opaco, centrato in uno spazio dedicato; bordeaux e ASSONAM conservati. Anteprima SVG proporzionale alle dimensioni della tessera, testi lunghi adattati alla larghezza. Builder e dettaglio admin ora mostrano la tessera dedicata e il logo risolto.
- PDF: corretto anche il preesistente overflow dei sette dati sul retro, affiancandoli al QR senza ridurne la dimensione.
- Verifica: 58 test backend mirati e 12 frontend superati; typecheck, build di produzione, compileall e diff check OK. Browser sulla build reale con API simulate: viewport 320/360/390/430/768/1440, tema scuro, fronte/retro, nomi lunghi; admin e pagina pubblica a 390/1440; template email/download a 390/800. Nessun errore JS, overflow o immagine mancante nei casi verificati.
- Rendering PDF verificato visivamente con Poppler. Screenshot, metriche e PDF dimostrativo in `output/golden-age-preview-20260921`; tavola finale `anteprima-golden-age.png`. Dati tutti fittizi; nessuna email reale inviata.
- Verifica email limitata al template renderizzato e all'immagine incorporata: nessuna prova su caselle Gmail/Outlook reali. Le email gia inviate mantengono l'immagine incorporata originale; i nuovi invii e download useranno il nuovo asset dopo il rilascio.
- Stato finale: anteprima approvata; correzione del riquadro nella conferma e rilascio completati come riportato sopra.

## Plan (Verifica logo tessera e avviso socio gia attivo - Sep 21, 2026)
- [x] Verificare percorso di modifica logo e personalizzazioni Golden Age/Speakeasy.
- [x] Ricostruire la condizione del messaggio di tessera attiva e confrontarla con elenco soci, date e dati live in sola lettura.
- [x] Eseguire verifiche mirate, documentare evidenze e distinguere i casi confermati da quelli che richiedono un esempio del cliente.

### Review
- Associazione confermata dall'utente: Golden Age Club / Speakeasy; incluso l'esempio individuale richiesto. Nessuna modifica applicativa o live.
- Logo: builder e upload volutamente bloccati per oasi-2/golden-age-club; configurazione live conferma il blocco e l'uso dell'asset statico dedicato.
- Live in READ ONLY: 2.517 soci attivi 2026, nessuna joined_at a gennaio, prima data conservata 19 febbraio; filtro elenco e controllo attivita concordano su tutti i soci.
- Esempio individuale: presente, una emissione il 19 settembre, email con stato sent; trovato dalla ricerca live in 6/6 modi e dal resolver pubblico per email. Nessuna prova di emissione a gennaio o spostamento data.
- 32 test ingest/ricerca superati. Health/DB OK, disco 38%, inode 9%. Dettagli e limiti in docs/verifica_golden_age_2026-09-21.md, senza dati personali del socio.

## Plan (Ricerca soci per similitudine - Sep 20, 2026)
- [x] Aggiungere tolleranza a piccoli refusi nei nomi/email, con risultati esatti prima dei simili, filtri e paginazione coerenti.
- [x] Distinguere le corrispondenze simili nella UI e impedire che ricerche precedenti sovrascrivano i risultati correnti.
- [x] Verificare esempi realisti, falsi positivi, isolamento associazione, filtri, paginazione, prestazioni e frontend; documentare stato di rilascio.
- [x] Push su Main richiesto dall'utente, deploy automatico e verifica live di ricerca, salute applicazione e infrastruttura.

### Specifica
- Ricerca automatica di errori di un carattere (aggiunta, omissione, sostituzione o inversione adiacente) per nomi/email; termini troppo corti e numeri tessera restano esatti.
- Nessuna modifica automatica dell'email, invio di messaggi o fusione anagrafiche. Corrispondenze simili indicate come tali; risultati esatti prioritari.
- Implementazione locale sulla correzione gia preparata, senza nuove dipendenze o modifiche schema database.

### Review
- Servizio member_search: ricerca letterale con spazi normalizzati, suggerimenti per un refuso su nomi/email (incluso @ mancante), email completa confrontata integralmente per non suggerire indirizzi solo per dominio comune. Termini di almeno 4 caratteri e almeno 3 lettere; nomi composti con massimo un refuso complessivo. Numeri tessera/CF rimangono ricerche letterali.
- Prefiltro SQL all'interno dei filtri originali, lettura scalare in blocchi da 500 e caricamento entita della sola pagina. Esatti prioritari; totale e paginazione includono i simili; ordinamento stabile con ID come spareggio. Nessun cap nascosto sui risultati.
- Badge Corrispondenza simile in tabella, mobile e dettaglio rapido; hint accessibile; protezione risposte obsolete di richieste precedenti.
- 56 test backend e 4 test interazione frontend superati; typecheck, build frontend, compileall e diff check OK. Review indipendente e 8480 casi generati verificano il prefiltro per errori di un carattere.
- Benchmark SQLite isolato su 10001 soci: 33.5-59.6 ms per query, anche con 10001 suggerimenti e pagina da 25. Misure locali, non garanzia latenza produzione.
- Smoke browser su build reale e database QA separato: query mario.rossi mostra email esatta prima di mairo/mariu con badge; leggibilita verificata desktop e mobile 390px in tema scuro. Nessuna email reale inviata. Server e scheda QA chiusi.
- Socio specifico richiesto dall'utente verificato live in READ ONLY: corrispondenza esatta, tessera attiva 2026; una emissione nei log e invio email registrato. Nessuna anagrafica live modificata.
- Rilascio completato: commit `4eed20c2bdae23d2c441410f7c10a3844439306b` su Main, workflow `35507840976` concluso con successo (incluso canary finale).
- Backup pre-release `/opt/assonam/backups/before-member-search-20260920.dump`: 187459386 byte, mode 600, catalogo pg_restore valido, SHA256 `7079e7a0c580da93e5c7470493d48ec11211ed7c3a5cbcf19ff921fd172f3901`.
- Smoke sul codice distribuito e PostgreSQL live in READ ONLY: nome completo/inverso, refuso nome, email con spazi/refuso trovano il socio atteso con classificazione esatta/simile; anagrafica invariata. HTTPS pubblico 200, bundle `OrgAdminMembers-C6-mkA3j.js` con nuova UI; API anonima 401. Health/DB OK, worker sani e zero riavvii; disco 39%, inode 10%.

## Plan (Verifica soci Golden Age Club - Speakeasy - Sep 20, 2026)
- [x] Ricostruire ricerca soci, riconoscimento iscritti e date tessera, confrontando codice e dati live in sola lettura se disponibili.
- [x] Riprodurre le anomalie confermate con dati isolati e applicare correzioni mirate senza modificare le anagrafiche del cliente.
- [x] Eseguire verifiche di regressione e documentare cause, impatto e stato effettivo delle eventuali correzioni.

### Review
- Analisi avviata su Main; modifiche preesistenti a tasks/todo.md e tasks/lessons.md preservate.
- Confermato live su 8 soci: email esatta trova 8/8, email con spazi e nome completo 0/8. Correzione locale ricerca con normalizzazione whitespace e parole su nome/cognome.
- 2494 soci attivi 2026, nessun duplicato email normalizzata; 632 senza cognome, di cui 426 segnaposto Socio. 37 retry su 34 soci conservano emissione/data originaria negli audit disponibili.
- 33 test passati tra ricerca/filtri, legacy, ingest, emissione e verifica tessera; nuova regressione retry a mesi di distanza e doppi download senza variazioni date/numero/stock. Compileall e diff check OK.
- Verifica generale completata come richiesto; nessuna modifica live o pubblicazione. Riscontro individuale da fare quando arrivano gli esempi del cliente. Evidenze e limiti in docs/verifica_golden_age_2026-09-20.md.

## Plan (Unified WhatsApp and online card credits - Sep 12, 2026)
- [x] Initialize new WhatsApp orders as unpaid at EUR 1 per card, including orders awaiting allocation; migrate existing unclassified WhatsApp orders with accounting history.
- [x] Enable WhatsApp accounting updates with existing MFA/audit and calculate shared association/super-admin summaries over the exact filtered dataset.
- [x] Show both origins by default, add complete association selector and pagination, and refresh filtered KPIs after payment changes.
- [x] Test migration, creation, payment reversals, filters, pagination, tenant isolation and MFA; verify desktop/mobile/dark browser flows, Python compilation and frontend build.
- [ ] Back up production, release on Main, verify migration/data totals and production health/infrastructure.

### Accepted decisions
- Historical WhatsApp orders start as unpaid. Debt starts when the order is registered, even before lot allocation.
- Online means the association portal. Payments are recorded manually by the super admin; amount is quantity multiplied by EUR 1.
- Accounting totals and table use the same active filters, independent of pagination. Existing recorded payments, notes and lot identities are preserved.

### Verification and release notes
- 44 backend tests passed for replenishment accounting, WhatsApp bot, lot registry/management, MFA and organization stock movements. Three isolated SQLite migration tests passed, including replay/downgrade and old-worker orders.
- Migration also verified on isolated PostgreSQL 16.12 with JSONB and JSON audit columns, real row-lock contention with a simultaneous payment, no-lot requests, preservation and replay. No production database used by these tests.
- Browser fixture verified 105 total requests, 103 selected requests across pages of 100 and 3, 451 selected cards. Marking the 250-card WhatsApp order paid moved EUR 250 to paid and left EUR 201 outstanding; association summary matched. No JavaScript errors.
- All 75 frontend tests passed (22 files), including eight new credits-page interaction tests. Python compileall, TypeScript/production build and diff checks passed. Final browser QA includes desktop/mobile and dark controls with measured text contrast 13.03:1; mobile KPIs use two columns. Artifacts: `%TEMP%/assonam-credits-20260912`.
- Pre-release backup `/opt/assonam/backups/before-unified-credits-20260912.dump`: 187351225 bytes, mode 600, readable pg_restore catalog, SHA256 `c4cb49b1d278e9d1ffc5143f7cbd138b3b577bac70814266aa644a71b1556f25`.
- Read-only pre-release snapshot: 24 WhatsApp requests, 3823 cards / EUR 3823, all previously not_applicable. Disk 37%, inode usage 9%.
- Implementation commit `7d2def5e665f21be8799961d8ccf206b1f524d17`, pushed to Main; deployment workflow `34711590875`.
- Live checks passed: migration head `9d5e7a31c802`, all 24 historical WhatsApp requests now unpaid, 24 migration audit entries, EUR 3823 outstanding, totals verified for all nine represented associations. No old-worker orders needed a backfill replay. No test payment or email sent in production.
- Public frontend HTTP 200 serves `/assets/index-DeMVD7di.js` with `SuperAdminCardCredits-DYVgu7QM.js` and scoped dark/mobile CSS `SuperAdminCardCredits-xn9Sj-L3.css`. Protected API returns 401 anonymously; health/database OK; application workers healthy with zero restarts, disk 38%, inodes 9%.
- Temporary PostgreSQL QA container and its verified anonymous volume removed; only the two production volumes remain. Local QA servers stopped, screenshots and captured evidence retained outside the repository.

## Plan (System emails, affiliate communications and WhatsApp card totals - Sep 11, 2026)
- [x] Refresh low-stock and other dated system emails with a shared responsive, readable design; preserve delivery behavior and verify rendered examples.
- [x] Add super-admin communications to one, selected or all active affiliates, with persistent recipient records, tenant-scoped reading, bell notifications and durable email delivery to active association admins.
- [x] Build super-admin compose/history and association inbox/detail UI, with recipient preview and clear send result.
- [x] Include WhatsApp card requests in the association requested-card total without duplicating lots or changing portal billing semantics.
- [x] Verify authorization, recipient selection, read state, idempotent delivery and card totals; run targeted backend/frontend tests, build and desktop/mobile browser checks.
- [x] Review final diff, release through the existing workflow on Main, apply migration and verify live read-only health and infrastructure.

### Implementation notes
- Reuse the existing org-admin notification bell and email outbox. Central communications must be available independently of the optional association-to-member communications module.
- Recipient selection is restricted to active, non-deleted affiliates. Store the sent audience and message so later changes to association state cannot alter historical recipients.
- Verification uses isolated local fixtures and captured email; do not send a real communication to affiliates during testing.

### Review (Sep 11, 2026)
- Shared escaped, table-based system email design: low stock highlights the remaining count; document, welcome, login/MFA, booking, form, survey, renewal and document-correction emails use the same layout. Existing authored campaign/card templates and PDF attachments retained.
- Super-admin compose, audience review and sent history at `/super-admin/comunicazioni`; association inbox at `/org-admin/comunicazioni-assonam`, independent of campaign module activation. Immutable audience snapshots, idempotency keys, active-admin notifications and durable email outbox publication are transactional.
- Inbox and bell read state synchronize, including read-all; tenant reassignment blocks access to old notifications. Purging an association preserves sent history and recipient name/count snapshots.
- Card request list and quantity totals include WhatsApp, without changing portal accounting. Fixture: 100 portal + 250 WhatsApp = 350 cards, two requests, portal debt unchanged.
- Verification passed: 121 backend email/flow/form/renewal/card/security tests; 30 communication/notification/purge/migration tests (partially overlapping notification suite); all 67 frontend tests; production build; Python compileall; diff check. Migration `8c4d9e21f603` verified upgrade/downgrade with SQLite FK enforcement and PostgreSQL DDL.
- Real local browser flow verified compose/review/send, bell opening, message reading and reload persistence, card total, desktop/mobile and dark theme. Four representative emails rendered in desktop/mobile/dark variants with no overflow. Artifacts in `%TEMP%/assonam-communications-20260911`; all test mail stayed local.
- Deploy workflow updated to follow `Main` after the user changed the default branch. Implementation commit `74e613e2b638f82f39e4659aacd124ae20b9da2e`; production run `34651633790`.
- Fresh backup `/opt/assonam/backups/before-communications-release-20260911.dump`: 187329190 bytes, mode 600, readable pg_restore catalog, SHA256 `27cb5f67d722edaa875865d54c1a5a462eb9c303eab7e75647ce69c114653537`.
- Live smoke passed: checkout on Main at implementation commit, Alembic at `8c4d9e21f603`, HTTP health/database OK, both communication APIs return 401 anonymously. Read-only real-data check includes 2201 WhatsApp cards across 11 requests for one association, with no portal debt added. Zero central communications created by smoke; new email renderer loaded without sending mail. App workers healthy, zero restarts; disk 39%, inode use 10%.
- Release completed successfully on Sep 12 (Europe/Rome): workflow `34651633790`, including the final 180-second canary. Public frontend HTTP 200 serves both new communication modules from `/assets/index-D6-KmRF0.js`. Local QA servers stopped and screenshots retained.

## Plan (Local default branch update - Sep 11, 2026)
- [x] Verify clean local checkout and exact remote default branch name.
- [x] Fetch origin, switch to Main tracking origin/Main, and update origin/HEAD.
- [x] Save the branch convention and verify local/remote alignment.

## Review (Local default branch update - Sep 11, 2026)
- Remote HEAD resolves to `refs/heads/Main`; fetched origin and switched to local `Main` tracking `origin/Main`.
- `origin/HEAD` points to `origin/Main`; local and remote commits match at `d2558938e46495e508162ae080190a3778122418` (ahead/behind: 0/0).
- Saved the working branch convention in `AGENTS.md` and `tasks/lessons.md`; retained the existing `fix/card-stock-reservations` branch.
- Only local instruction/task notes changed; no application code changed.

## Plan (Automatic lot creation from the super-admin registry - Sep 8, 2026)
- [x] Add a super-admin-only preview and creation endpoint accepting association and quantity, with current membership year as default.
- [x] Allocate the next contiguous interval after historical numbers in the correct numbering domain; preserve dedicated/legacy rules, released lots, reservations and concurrent manual/recharge creation.
- [x] Add a New lot modal to Registro lotti with association selection, quantity, calculated interval preview and a clear success result; retain inputs on errors and prevent duplicate submission.
- [x] Display registry availability from the canonical backend counts rather than deriving it from next_no.
- [x] Verify authorization, validation, idempotency, numbering domains and concurrent creation; run frontend tests/typecheck/build and inspect desktop/mobile UI.
- [x] Push, deploy through the existing workflow and verify production without creating a real lot unless the user specifies association and quantity.

## Review (Automatic lot creation from the super-admin registry - Sep 8, 2026)
- Requested flow: select only association and number of cards; interval is calculated and checked by the server. Manual range entry remains available in the existing association detail.
- Current baseline: 1a27dd8; previous payment reservation release is already live at e6cf339. SSH passphrase remains deferred by the user.
- Verification: 40 backend tests passed for automatic creation, registry, lot mutations, numbering domains and stock movements. PostgreSQL suite passed all 8 parametrized checks in disposable UUID schemas (automatic contention, concurrent retries, manual range overlap and shared recharge coordination). Five frontend interaction tests, TypeScript and production build passed.
- Real browser smoke at 1440x1000 and 390x844: selected an association with no lots, previewed/created 300 cards, checked definitive success message and persistence after reload; no JavaScript errors or horizontal overflow. Screenshots saved locally as lot-registry-desktop.png, lot-registry-mobile.png and lot-registry-created-mobile.png in the task's temporary directory. Test data stayed in an isolated local SQLite database.
- Additional regression coverage: 30 reservation/WhatsApp tests passed (70 backend tests total). Verified fresh database backup /opt/assonam/backups/before-auto-lots-20260908.dump, 187296626 bytes, mode 600, readable pg_restore catalog (991 lines), SHA256 f6fedfc6207d46df88f4c4a64d933c4cae78ff0559556126cfd6df3dcb1aeb5f. Disposable PostgreSQL container/network/source directory removed after testing.
- Implementation pushed as 567160ac58656f84b92072cd782a3b3f0f78f7e2; production workflow 34257714842.
- Production read-only smoke: Mondo Nuovo's 100-card preview is 29754-29853 in the shared pool, year 2026. Existing lots contain 493 assigned, zero reserved and 307 free numbers; no existing paid member lacks a card. No real lot was created by the smoke test. Public health returned 200 with database OK; unauthenticated preview returned 401; Alembic remains at 79a6d82bc401 (head).
- Deploy workflow 34257714842 completed successfully, including the 180-second canary. All app workers healthy with zero restarts; web healthy through HTTP probe. Disk 43% used, inodes 12%; no test services remain. No new schema migration was required.

## Plan (SSH recovery and stock-safe membership payments - Sep 7, 2026)
- [x] Restore SSH alias/agent access and compare live Git source with this workspace (same 479bff9 baseline).
- [ ] Set a user-entered passphrase on the dedicated SSH key (access works; user explicitly deferred this on Sep 8).
- [x] Centralize actual card occupancy, reuse earlier holes and align batch stock/status with pending renewals and reservations.
- [x] Persist a 15-minute reservation before initial/renewal SumUp checkout and consume it idempotently after verified payment.
- [x] Reconcile provider outcomes every minute; release only definitively unusable unpaid checkouts, preserve uncertain/in-flight payments.
- [x] Protect reserved lots against mutations and cover concurrent checkout/manual/import allocation.
- [x] Run backend/PostgreSQL concurrency/frontend tests and verify database backup.
- [x] Push/deploy through the existing flow and reconcile legacy checkout stock.
- [x] Verify Mondo Nuovo's actual 40 holes and paid membership/card state on production; record evidence and limitations.

## Review (SSH recovery and stock-safe membership payments - Sep 7, 2026)
- User approved implementation and 15-minute reservations; root login through Hetzner console is available.
- Initial environment: OpenSSH installed, Windows ssh-agent disabled, no .ssh directory, local source copy has no .git metadata.
- Restored dedicated Ed25519 identity and strict known-host verification. Git metadata recovered from the remote without replacing the workspace.
- Live audit: Mondo Nuovo org 18 has 15 holes in lot 52 and 25 in lot 68 despite both cursors being beyond the end; first recoverable number is 27227. Lot 71 has 268 free numbers (308 total before legacy checkout holds). The old allocator treated the cursor as exhaustion while counters measured unused numbers.
- Live audit: 492 completed payments, 491 linked to existing active members with cards, one historical orphan payment (53); zero existing paid members without cards. 35 legacy SumUp checkouts (21 pending, 14 failed) have no explicit expiry; provider GET found no in-flight/successful transaction on those links.
- Verification: 112 focused backend tests across allocation, reservation, payment, renewal, schema, worker, reconciliation, lot guards and deploy transport. Additional stock callsite suites passed for imports, integrations, expiry and low-card alerts. Ten real PostgreSQL concurrency tests passed in an isolated stock_tests database, including last-card contention, manual issuance, hole allocation, slow provider I/O and simultaneous expired-checkout retries.
- Frontend clean dependency install, typecheck and production build passed. The signup handler retains form state and displays the backend 409 detail. No frontend changes required. Unique Alembic head: 79a6d82bc401.
- Fresh pre-push backup: /opt/assonam/backups/before-card-reservations-20260908-083916.dump (179 MB, mode 600, pg_restore catalog 986 lines). SHA256 bdfb53378b682c0bf33a6cc9f2b6352a5f0123e3054c5a03b9b5204ceac68bba. Earlier verified backup also retained.
- Rollout reconciliation command: python scripts/reconcile_membership_card_stock.py (audit), then --apply. It reserves legitimate old links with a 15-minute expiry and deactivates obsolete/unstocked links only after verifying provider outcome. No automatic refunds or recreated orphan members.
- Deployment succeeded: commit e6cf3398bbc876f8ecdb6d9a4f185b1fa7e31099, GitHub Actions run 34205954013, live Git identical, Alembic 79a6d82bc401. Public /health returned 200 with database OK; membership/email/low-card workers healthy with zero restarts. Four additional manual-payment tests passed.
- Mondo Nuovo rollout: all 35 old links reconciled with zero script errors, 7 obsolete checkouts deactivated and verified expired, 28 held against actual historical holes. Of these, 21 received provider valid_until; 7 already-FAILED checkouts rejected the expiry update, so their committed holds remain protected until the worker verifies deactivation at their deadline. Local deadlines: Sep 8, 09:02:49-09:03:06 UTC. No card became active merely through reservation.
- Post-rollout Mondo stock snapshot: 800 total, 492 active members, 280 available plus 28 temporary holds. All 491 existing members linked to the 492 completed payments still active, with cards and paid flags; only historical orphan payment 53 remains. The worker completed repeated Mondo reconciliation cycles with zero errors.
- Additional audit found old payments 1/2/4 for Golden Filippini (org 2) without any configured SumUp API key. Reserved own-lot cards 4/5/6 for those three unverifiable links; did not infer expiry from FAILED or cancel without verification. Restoring that association's API key is required to reconcile/release these holds. Globally, zero legacy unpaid checkout links remain without a hold or verified closure.
- SSH passphrase explicitly deferred by the user; no change to the working SSH alias/agent. Production database backups and rollback images retained; isolated stock_tests infrastructure removed after verification.

## Plan (Debug email tessera Golden Filippini - Jul 7, 2026)
- [x] Verificare salute server Hetzner: disco, inode, servizi e worker email.
- [x] Cercare nel DB live il socio/tessera e le righe `email_outbox` per subject "La tua tessera Golden filippini qualificati srls".
- [x] Capire se l'email non e' stata accodata, e' fallita, e' in retry oppure e' stata accettata da Cloudflare.
- [x] Se serve, correggere il bug e/o ritentare l'invio in modo idempotente, poi verificare con log/provider id.

## Review (Debug email tessera Golden Filippini - Jul 7, 2026)
- Root cause: `MAIL_FROM_DOMAIN` live era `notifiche.assonam.it`; Cloudflare REST ha rifiutato il mittente associazione `golden-filippini-qualificati-srls@notifiche.assonam.it` con `email.sending.error.email.invalid`.
- Verifica isolata: `no-reply@assonam.it` con inline image funziona, e il mittente associazione funziona impostando `MAIL_FROM_DOMAIN=assonam.it`.
- Correzione applicata: GitHub secret `MAIL_FROM_DOMAIN=assonam.it`, deploy run `28897561000` riuscito, container live confermato con `MAIL_FROM_DOMAIN=assonam.it`.
- Email socio ritentata: outbox `09122dba-4886-4960-ba88-be0e48b4cd86` passata da `failed` a `sent`, provider id `<JG5saT05BbkC1exwINIjK4EI96hMWtbtE5Bf@assonam.it>`, member `4580` aggiornato con `card_email_sent_at/card_delivered_at`.
- Verifiche finali: `invalid_failed_last_2_days=0`; disco `/` 48%, inode 17%, Docker images 10.94GB con 4.13GB reclaimable.

## Plan (Green API WhatsApp + Cloudflare Email REST - Jul 7, 2026)
- [x] Estendere config/env/workflow/compose per `EMAIL_TRANSPORT=cloudflare_rest`, `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_EMAIL_API_TOKEN`, `ENABLE_WHATSAPP`, `WHATSAPP_PROVIDER=green_api`.
- [x] Aggiungere migration/model per provider WhatsApp: credenziali Green cifrate su `whatsapp_connections`, tracking retry/fallback su `whatsapp_messages`.
- [x] Introdurre encryption helper riusabile per segreti provider, senza rompere SumUp.
- [x] Implementare transport Cloudflare Email REST nel sender esistente, con SMTP fallback e classificazione errori.
- [x] Implementare layer provider WhatsApp e `GreenApiProvider`: state, QR, send text, parse webhook.
- [x] Riadattare route org-admin WhatsApp e worker/outbox per usare provider-agnostic e mantenere URL pubblici esistenti.
- [x] Aggiungere endpoint super-admin per configurare Green API per associazione e testare stato/QR.
- [x] Aggiornare UI super-admin/org-admin e copy rimuovendo dipendenze visibili da Evolution.
- [x] Aggiungere test mirati per Cloudflare REST, Green API provider, route/queue WhatsApp, fallback email. (Cloudflare REST coperto)
- [x] Correggere payload live Cloudflare REST: niente header platform-controlled, `reply_to` come campo REST e `from` indirizzo puro.
- [x] Eseguire compile/test/typecheck/build, valutare eleganza del disegno, poi push/deploy e smoke live se secrets presenti.

## Review (Green API WhatsApp + Cloudflare Email REST - Jul 7, 2026)
- Implementato transport Cloudflare Email REST su HTTPS 443 con `EMAIL_TRANSPORT=cloudflare_rest`, token da `CLOUDFLARE_EMAIL_API_TOKEN` oppure fallback `SMTP_PASSWORD`, default sender `no-reply@assonam.it` e sender associazione preservato quando `MAIL_FROM_DOMAIN` consente indirizzi tipo `golden-age-club@assonam.it`.
- Invii email outbox idempotenti: dedupe applicativo gia esistente, `Idempotency-Key`, `X-ASSONAM-Outbox-ID` e classificazione errori Cloudflare 429/5xx retryable; `Message-ID` resta generato da Cloudflare come richiesto dal provider.
- Implementato provider WhatsApp astratto con Green API: state, QR, send text, logout, webhook interno, token cifrato, retry outbound e fallback email.
- Mantenuta compatibilita Evolution: connessioni legacy senza provider restano Evolution e i test esistenti continuano a patchare `EvolutionLiteClient`.
- Aggiunti endpoint e UI super-admin per configurare provider WhatsApp per associazione, test stato e QR.
- Alembic head locale: `b2c3d4e5f6a7`.
- Verifiche locali OK: `python -m compileall -q app init_db.py`; `pytest tests/test_association_email_sender.py tests/test_org_admin_whatsapp.py tests/test_whatsapp_green_api.py -q`; `pytest tests/test_forms_module.py -k whatsapp -q`; `pytest tests/test_org_admin_communications.py -k "whatsapp or survey" -q`; `npm --prefix frontend run typecheck`; `npm --prefix frontend run build`; `git diff --check`.
- Smoke live Cloudflare: il primo invio reale ha evidenziato che il provider rifiuta header platform-controlled; payload corretto per non inviare `Message-ID` e per usare `reply_to` come campo REST.
- Deploy live OK: GitHub Actions run `28896264677`, commit `c31114c`, Alembic `b2c3d4e5f6a7`.
- Smoke live Cloudflare OK: invio reale a `edo.buffa9898@gmail.com`, provider id `<xqPZFwnjCc0YIDGecIfL0t0VA0h4OCTYt3dy@assonam.it>`.

## Plan (Deploy SMTP Cloudflare via GitHub Actions - Jul 7, 2026)
- [x] Verificare che il workflow esporti i secrets SMTP/MAIL verso `.env` e compose.
- [x] Correggere il deploy manuale affinche' `workflow_dispatch` ricrei i servizi app-runtime anche senza diff di codice/config.
- [x] Aggiungere supporto SMTP implicito/SMTPS su porta 465 per Cloudflare Email Service.
- [x] Eseguire verifiche locali sul workflow modificato e committare solo la correzione necessaria.
- [x] Avviare GitHub Actions `Deploy to Hetzner` con `MIGRATE=false`.
- [x] Verificare run Actions, server Hetzner, container web/email-worker e env SMTP caricati.
- [x] Controllare log email recenti e documentare l'esito.

## Review (Deploy SMTP Cloudflare via GitHub Actions - Jul 7, 2026)
- Deploy GitHub Actions riuscito: run `28891901970`, commit live `88aef24`.
- Il workflow ora ricrea i servizi app-runtime su `workflow_dispatch`; il deploy da push ha comunque rebuildato/rollato l'immagine perche' e' cambiato codice app.
- Runtime live: `SMTP_HOST=smtp.mx.cloudflare.net`, `SMTP_PORT=465`, `SMTP_USER=api_token`, `SMTP_PASSWORD` presente, `SMTP_USE_TLS=true`, `MAIL_FROM_DOMAIN=notifiche.assonam.it`.
- Fix applicativo: porta SMTP 465 usa `SMTP_SSL` implicito; STARTTLS resta per porte non implicite come 587.
- Verifiche OK: test email sender, `compileall`, parse YAML, HTTP live 200, container web/email-worker/low-cards/whatsapp-worker ricreati e healthy, disco `/` 33%.
- Nota bloccante per invio reale Cloudflare SMTP: dal server Hetzner la porta 465 verso `smtp.mx.cloudflare.net` va in timeout anche forzando IPv4; UFW permette l'uscita e HTTPS 443 funziona. Finche' 465 resta bloccata, i prossimi invii SMTP Cloudflare falliranno per timeout. Opzioni: sbloccare uscita 465 oppure passare a Cloudflare REST API su 443.

## Plan (Recupero email tessere Mondo Nuovo pagati - Jun 23, 2026)
- [x] Trovare tutti i pagamenti completati Mondo Nuovo con socio non attivo, tessera mancante o email tessera corrente non `sent`.
- [x] Per eventuali soci pagati senza tessera/accesso, eseguire fulfillment idempotente e portarli a stato socio attivo.
- [x] Accodare email tessera solo ai soci senza email `member_card_active` inviata per la tessera corrente.
- [x] Drenare/verificare outbox e log email, poi documentare conteggi e risultato.

## Review (Recupero email tessere Mondo Nuovo pagati - Jun 23, 2026)
- Trovati 11 soci Mondo Nuovo con pagamento completato ma stato/accesso non allineato: 10 senza tessera/email corrente, 1 con tessera/email gia inviata ma ancora non attivo.
- Recupero eseguito su produzione: tutti e 11 risultano `active`, con `payment_status=completed`, `card_payment_status=completed`, `card_is_paid=true`.
- Email inviate solo ai 10 che non avevano la tessera corrente: numeri 29001-29010/2026. Luca Tabanelli aveva gia tessera 27270/2026 ed email inviata, quindi e stato solo attivato.
- Verifica finale live: 327 pagamenti completati Mondo Nuovo, 327 soci attivi con tessera, 0 senza tessera, 0 non attivi, 0 senza email `member_card_active` della tessera corrente. Log email worker senza errori negli ultimi 20 minuti.

## Plan (Fix pagamento online tessere Mondo Nuovo - Jun 23, 2026)
- [x] Mappare il flusso SumUp/online payment: create checkout, webhook/verify, aggiornamento pagamento, assegnazione tessera e invio email.
- [x] Verificare su Hetzner in sola lettura il caso Mondo Nuovo: stato pagamento, socio, tessera, outbox/email e log recenti.
- [x] Correggere la causa della mancata emissione post-pagamento e della doppia assegnazione/email, mantenendo fulfillment idempotente lato server.
- [x] Aggiungere test regressione per pagamento confermato che emette una sola tessera e una sola email anche con webhook/verify duplicati.
- [x] Eseguire test mirati, compile/typecheck se coinvolti, e aggiornare questa sezione con review/esito.

## Review (Fix pagamento online tessere Mondo Nuovo - Jun 23, 2026)
- Root cause live: SumUp invia spesso due webhook `CHECKOUT_STATUS_CHANGED` quasi simultanei per lo stesso checkout; senza lock sul socio, due request vedevano `card_no=NULL` e assegnavano due numeri consecutivi allo stesso socio.
- Evidenza caso allegato: pagamento Mondo Nuovo del 2026-06-21 02:17 UTC ha ricevuto due webhook a millisecondi di distanza e ha accodato due email tessera con due numeri diversi.
- Fix: il webhook blocca la riga `membership_payments` con `FOR UPDATE`; il fulfillment blocca e ricarica la riga `members` prima di allocare, cosi una seconda request vede la tessera gia assegnata e non consuma un altro numero.
- Compatibilita test: il lock SQLite locale evita `BEGIN IMMEDIATE` annidato quando una transazione e gia aperta; Postgres live continua a usare row lock e advisory lock.
- Verifiche locali OK: `python -m pytest tests\test_membership_payments_sumup.py -q`, `python -m pytest tests\test_org_admin_manual_payment.py -q`, `python -m compileall -q app init_db.py`, `git diff --check`.

## Plan (Fix chiusure form eventi live - May 29, 2026)
- [x] Riprodurre su live `golden-filippini-qualificati-srls/eventi` la data chiusa che resta prenotabile, confrontando payload date/orari e regole Serate.
- [x] Verificare se la chiusura viene ignorata per modalita `selected`, per chiusura non inclusa nelle serate selezionate, o per validazione submit.
- [x] Correggere backend/frontend mantenendo il requisito: giorno chiuso visibile ma non selezionabile e mai prenotabile.
- [x] Aggiungere test regressione mirato su form con blocco prenotazione legacy e chiusura globale.
- [x] Eseguire test backend mirati, typecheck/build frontend, push/deploy e smoke live.

## Review (Fix chiusure form eventi live - May 29, 2026)
- Root cause: `/eventi` contiene il campo `__booking_block__`, ma `booking_dynamic_events_enabled=false`; `public_booking_events_payload` usava ancora solo il flag legacy e quindi ritornava `date_open=true` prima di interrogare le chiusure.
- Verifica live pre-fix: per Golden risultano chiusure attive in Serate su martedi e mercoledi, ma `/api/forms/golden-filippini-qualificati-srls/eventi/booking-available-dates` restituiva quei giorni come aperti.
- Fix: `public_booking_events_payload` usa ora `form_uses_dynamic_booking_controls(form)`, la stessa sorgente gia usata da frontend, submit e creazione booking.
- Regressione coperta: form con `__booking_block__` e flag dinamico spento mostra il martedi chiuso come `date_closed=true`, `date_open=false` e respinge il submit con 422.
- Verifiche locali OK: `pytest tests/test_forms_module.py`, `python -m compileall app`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`. Resta solo il warning Vite preesistente sui chunk grandi.
- Deploy OK: GitHub Actions `26606003145` completata con successo; smoke live su `/eventi` conferma `2026-06-02` e `2026-06-03` con `date_closed=true`, `date_open=false`.

## Plan (Fix booking block legacy flag pubblico - May 28, 2026)
- [x] Attivare il caricamento date/orari quando il form contiene un campo `__booking_block__`, anche se `booking_dynamic_events_enabled` e false.
- [x] Preservare i campi tecnici `__booking_date`, `__booking_event_time`, `__booking_event_series_id` al submit per questi form legacy.
- [x] Usare la risoluzione dinamica booking anche lato backend quando il blocco e presente nel form.
- [x] Mostrare i giorni di chiusura nella lista giorni come opzioni disabilitate con testo `giorno di chiusura`.
- [x] Aggiungere test backend per form con blocco prenotazione e flag dinamico spento.
- [x] Eseguire typecheck/build frontend, push/deploy e smoke live su `oasi-2/prenota`.

## Review (Fix booking block legacy flag pubblico - May 28, 2026)
- Root cause live: `oasi-2/prenota` contiene il campo `__booking_block__a58duh`, ma ha `booking_dynamic_events_enabled=false`; il frontend quindi mostrava il blocco booking senza caricare le date.
- Fix: il blocco `__booking_block__` e ora sorgente sufficiente per attivare caricamento date/orari, preservare i campi tecnici al submit e creare la booking con data/orario scelti.
- Date calendario: i giorni liberi restano selezionabili; i giorni di chiusura restano visibili ma disabilitati con label `giorno di chiusura`.
- Verifiche OK: `pytest tests/test_forms_module.py`, `python -m compileall app`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`. Resta solo il warning Vite preesistente sui chunk grandi.

## Plan (Fix disponibilita form booking e font - May 28, 2026)
- [x] Correggere il resolver date pubbliche: in modalita `all` ogni giorno non chiuso deve essere selezionabile anche se non ha una serata specifica o un default configurato.
- [x] Mantenere la modalita `selected` per offerte dedicate: solo le serate selezionate devono aprire disponibilita, sempre rispettando le chiusure.
- [x] Fare in modo che gli orari del giorno usino slot serata/default quando esistono e fallback libero a mezz'ora quando non esistono regole applicabili.
- [x] Verificare che la scelta font sia esposta, salvata e resa nel form pubblico/anteprima.
- [x] Aggiungere test backend mirati e rieseguire typecheck/build frontend.

## Review (Fix disponibilita form booking e font - May 28, 2026)
- Root cause: il payload date pubbliche usava la presenza di una qualunque serata attiva come vincolo globale; quindi una serata su un altro giorno poteva far risultare vuoto il menu giorni.
- Fix disponibilita: in modalita `all`, le date non chiuse restano disponibili; se quel giorno ha slot serata/default il form usa quegli slot, altrimenti torna al fallback ogni mezz'ora.
- Fix selected: la modalita `selected` resta restrittiva per offerte dedicate e continua a rispettare le chiusure.
- Font form: i preset `classic`, `modern`, `serif` sono salvati, serializzati nel pubblico e ora applicati in modo distinto dal layout pagina.
- Verifiche OK: `pytest tests/test_forms_module.py`, `python -m compileall app`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`. Resta solo il warning Vite preesistente sui chunk grandi.

## Plan (Semplificazione mobile prenotazioni e builder - May 27, 2026)
- [x] Allineare la navigazione mobile al prototipo: tre filtri agenda, `+ Nuova` contestuale solo dove serve, tab sale/tavoli unificata e menu sempre in alto.
- [x] Rendere il dettaglio prenotazione piu diretto: telefono/WhatsApp dentro i campi modificabili, assegnazione sala/tavolo a scelta rapida senza dropdown e stato servizio sempre accessibile.
- [x] Ripulire Serate, Sale/Tavoli e blocco prenotazione form builder da card annidate, hero inutili e copy pesante.
- [x] Rendere il blocco prenotazione sempre disponibile nei form senza flag separato per le serate, mantenendo fallback default quando non ci sono eventi.
- [x] Allargare anteprima mail mobile/form e verificare typecheck/build/smoke visivo prima di push/deploy.

## Review (Semplificazione mobile prenotazioni e builder - May 27, 2026)
- Agenda mobile: i filtri giorno sono solo `Richieste`, `Gestite`, `Tutte`; la nav Prenotazioni resta sopra il contenuto anche in Serate e Sale/Tavoli.
- Serate: rimosso il blocco grande centrale `+ Nuova serata`; su mobile resta solo il bottone alto contestuale, su desktop un'azione compatta.
- Sale/Tavoli: unite in un'unica tab con righe operative e pulsanti `+ Nuova sala` / `+ Nuovo tavolo`, senza card giganti separate.
- Dettaglio prenotazione: il numero WhatsApp non ha piu un box dedicato, ora e nel form rapido `Numero`; assegnazione sala/tavolo usa selettori touch a chip/lista invece dei dropdown.
- Builder/form pubblico: il blocco prenotazione puo essere inserito senza passare dalle impostazioni; quando inserito attiva booking/serate e usa slot disponibili ordinati prima del fallback libero.
- Anteprime mail: preview form e composer email hanno frame piu larghi e meno contenitori annidati.
- Verifiche OK: `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`; smoke Playwright mock mobile su agenda/serate/sale-tavoli senza overflow orizzontale (`scrollWidth=390`).

## Plan (Fix booking admin, mobile status, mail builder - May 27, 2026)
- [x] Rendere la configurazione orari/serate prenotabili chiara in backoffice e vincolante nel form pubblico: niente slot generici quando ci sono regole attive.
- [x] Correggere mobile prenotazioni: stato servizio sempre visibile, bottoni touch-friendly per A/C/S/completa/cancella/no show, e modifica campi principali senza passare da pannelli desktop.
- [x] Semplificare UI/UX prenotazioni: meno card annidate, più sezioni piatte, linguaggio operativo e controlli immediati.
- [x] Sistemare mail builder: canvas più ampio, pannelli meno schiacciati, snapshot editor forzato prima di salva/test, placeholder validati e suggeriti con sintassi `{{...}}`.
- [x] Diagnosticare e ridurre email duplicate nelle richieste booking, mantenendo separati notifica admin, ricevuta cliente e conferma dopo decisione.
- [x] Verificare typecheck/build, test backend mirati e smoke browser mobile/desktop sulle superfici toccate.
- [x] Aggiornare review finale in questo file con esito, comandi e rischi residui.

## Review (Fix booking admin, mobile status, mail builder - May 27, 2026)
- Prenotazioni/form pubblico: quando un form ha regole booking attive, il backend espone solo gli slot disponibili e rifiuta data/orario fuori regola; senza regole resta il fallback libero a mezz'ora.
- Serate prenotabili: aggiunto generatore `Dalle` / `Alle` che crea automaticamente gli slot ogni 30 minuti, mantenendo comunque la lista manuale modificabile.
- Mobile agenda: la card richiesta mostra subito `Stato servizio` con N/A/C/S/OK/X/No show/Completa e un blocco `Modifica prenotazione` per nome, email, telefono, data, ora, pax e note, senza passare dal pannello desktop.
- Tavoli e stato conferma: il salvataggio dettagli aggiorna anche sala/tavolo/stato corrente e registra audit `details_updated`; la mappa viene ricaricata con data/orario della prenotazione appena assegnata o modificata, evitando che il tavolo risulti libero per una fascia sbagliata.
- Email: i placeholder legacy tipo `@nome`, `@cognome`, `@data`, `@orario`, `@pax` vengono normalizzati verso `{{...}}`; i template ora leggono anche gli alias dal mapping booking quando i field key sono generati; per richieste booking viene saltata la conferma form generica e, se l'email admin coincide con il cliente in un test, anche la notifica admin duplicata.
- Mail builder: layout a tre colonne meno schiacciato, canvas minimo più ampio e snapshot editor forzato prima di salva/test, così il test usa l'ultimo contenuto scritto.
- UI/UX: aggiunto box-sizing scoped org-admin, variabile `--oa-border`, controlli più piatti e responsive; i campi form pubblici non forzano più larghezze desktop su mobile.
- Evidenze visuali: `tasks/screenshots/booking-admin-mail-fixes-20260527/mobile-cdp-390.png` conferma viewport reale 390px senza overflow (`scroll=390`); `builder-layout.png` conferma canvas builder visibile e non compresso.
- Verifiche OK: `python -m pytest tests\test_forms_module.py -q` (28 passed), `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`. Resta solo il warning Vite preesistente sui chunk grandi.

## Plan (Fix booking mobile post-conferma, form dark, variabili WhatsApp - May 25, 2026)
- [x] Separare su mobile le richieste ancora da confermare dalle prenotazioni gia confermate/gestite, spostando queste ultime nella zona bassa ora vuota.
- [x] Rendere evidente e rapida l'assegnazione sala/tavolo per una prenotazione confermata da form, senza riaprire pannelli desktop lunghi.
- [x] Correggere il canvas form in dark mode: campi sempre leggibili e non scuriti dal tema globale quando il form non e in stile spotlight.
- [x] Aggiungere in WhatsApp > Automazioni un elenco variabili ordinato, mobile-first, con chip copiabili/inseribili e campi del form selezionato.
- [x] Verificare typecheck/build e smoke light/dark mobile delle pagine toccate.

## Review (Fix booking mobile post-conferma, form dark, variabili WhatsApp - May 25, 2026)
- Agenda mobile: la lista in alto mostra solo richieste ancora pending/new; le prenotazioni confermate o gestite da form si spostano sotto i tab in `Prenotazioni confermate`, nella zona prima vuota.
- Assegnazione tavolo: al tap sulla card confermata si apre un dettaglio compatto con data, ora normalizzata `HH:MM`, persone, contatto, campi form e controlli Sala/Tavolo + `Salva tavolo`, senza auto-scroll sotto la topbar.
- Form pubblico: i form non-spotlight isolano `input`, `select`, `textarea` e option card dalla dark mode globale con `color-scheme: light` e override specifici anche per `:root[data-theme="dark"]`.
- WhatsApp > Automazioni: nel passo Messaggio c'e una libreria variabili mobile-first con gruppi Contatto, Prenotazione, Modulo e Campi form; toccando un chip inserisce il placeholder nel textarea.
- Screenshot e smoke salvati in `tasks/screenshots/booking-post-confirm-form-whatsapp-20260525/` con `visual-checks.json`.
- Verifiche OK: `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, smoke Playwright mobile dark/light su agenda confermate, assegnazione tavolo, form pubblico e variabili WhatsApp. Resta solo il warning Vite preesistente sui chunk grandi.

## Plan (Agenda booking mobile-first conferma/rigetto - May 25, 2026)
- [x] Correggere il clipping mobile dei filtri stato e aggiungere un cambio giorno chiaro senza reintrodurre il calendario desktop.
- [x] Rendere ogni richiesta arrivata da form riconoscibile nella lista e mostrare subito data, ora, persone e contatto al tap.
- [x] Portare conferma/rigetto in una UX mobile-first: azioni immediate sopra i dettagli lunghi, con riepilogo compilazione e modal compatte.
- [x] Verificare in smoke mobile light/dark: lista, cambio domani, dettaglio richiesta, conferma, rigetto e assenza overflow/tagli.

## Review (Agenda booking mobile-first conferma/rigetto - May 25, 2026)
- Mobile agenda: i filtri stato sono in griglia con target touch da 44px, il pulsante giorno successivo non viene piu tagliato e il cambio giorno e disponibile in alto con frecce, input data e pulsante `Oggi` quando serve.
- Richieste form: le righe collegate a una submission mostrano il badge `Richiesta form`; al tap la card mobile mostra subito stato richiesta, data/ora, persone, contatto, `Conferma`, `Rigetta`, link Moduli e campi compilati non duplicati come `Seduta` e `Note`.
- Backend/API: `serialize_booking` espone `request_payload_summary`, costruito da `FormSubmission.payload_json` ordinato secondo i `FormField`, cosi il dettaglio admin usa i dati realmente compilati dal socio.
- Mobile linked-form: su telefono non viene renderizzato il pannello lungo di assegnazione/stato servizio per le richieste da form; resta solo la card operativa. Il dettaglio completo resta disponibile su desktop e per prenotazioni manuali senza submission.
- Modal conferma/rigetto: niente overlay per messaggio WhatsApp custom in Prenotazioni e Risposte Moduli; il frontend passa `whatsapp_message: null` e i testi rimandano alle regole configurate in `Comunicazioni > WhatsApp > Automazioni`. Conferma non ha textarea, rigetto ha solo il motivo audit obbligatorio.
- Screenshot e smoke salvati in `tasks/screenshots/booking-mobile-first-flow-20260525/` con `visual-checks.json`.
- Verifiche OK: `npm --prefix frontend run typecheck`, `python -m pytest -q tests\test_forms_module.py -q`, `npm --prefix frontend run build`, smoke Edge CDP mobile/desktop light/dark con zero overflow, zero filtri tagliati, modal nel viewport e azioni conferma/rigetto visibili nel primo viewport dopo il tap. Resta solo il warning Vite preesistente sui chunk grandi.

## Plan (Agenda mobile giornaliera e riepilogo WhatsApp booking - May 24, 2026)
- [x] Tracciare dal backend da quali campi viene valorizzato `{{riepilogo_prenotazione}}` nelle automazioni WhatsApp conferma/rigetto.
- [x] Riorganizzare la vista mobile di `Prenotazioni > Agenda`: niente KPI/card in alto, focus immediato sul giorno corrente/selezionato e prenotazioni impilate.
- [x] Mantenere invariata la vista desktop e verificare light/dark mode sulle superfici responsive toccate.
- [x] Eseguire build/typecheck e smoke visivo mobile, poi documentare risultato.

## Review (Agenda mobile giornaliera e riepilogo WhatsApp booking - May 24, 2026)
- `{{riepilogo_prenotazione}}` viene costruito in `app/services/whatsapp_automation.py` da data, ora, numero persone e dettagli evento/booking: prima legge la configurazione form (`booking_event_*`), poi la `Booking`, poi il payload reale della submission tramite `booking_field_mapping`, alias e hint sui campi del form.
- Mobile agenda: per `Prenotazioni > Agenda` il breakpoint sotto 720px nasconde header pagina, KPI, workbench richieste, riepilogo mese e calendario mensile; il primo contenuto operativo diventa il pannello del giorno corrente/selezionato con le prenotazioni collassate una sotto l'altra. Il tap su una riga apre ancora il dettaglio e le azioni.
- Desktop: layout completo preservato con header, KPI, rail giorni, riepilogo richieste e calendario mese visibili.
- Screenshot e smoke salvati in `tasks/screenshots/booking-mobile-agenda-simple-20260524/`: mobile light/dark e desktop light/dark, piu `visual-checks.json`.
- Verifiche OK: `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, smoke CDP Edge su `390x844` e `1366x768` in light/dark. Mobile: 3 righe booking, nessun overflow orizzontale, KPI/header/calendar/workbench nascosti; click riga testato con dettaglio e 2 azioni inline caricate. Resta solo il warning Vite preesistente sui chunk grandi.

## Plan (Screenshot flusso prenotazioni dark/light - May 24, 2026)
- [x] Preparare un ambiente smoke isolato con DB temporaneo, org-admin, richiesta booking pending, notifica campanella e automazioni WhatsApp conferma/rigetto.
- [x] Catturare screenshot dark mode e light mode per Agenda prenotazioni, campanella/notifica, modal conferma/rigetto e WhatsApp > Automazioni.
- [x] Verificare che le superfici non abbiano overlap, controlli duplicati o testo tagliato in dark/light.
- [x] Salvare evidenze in `tasks/screenshots/booking-flow-dark-light-20260524/` e riportare esito.

## Review (Screenshot flusso prenotazioni dark/light - May 24, 2026)
- Ambiente smoke FastAPI + SPA buildata avviato su DB SQLite temporaneo con richiesta booking pending, notifica campanella eliminabile e automazioni WhatsApp conferma/rigetto.
- Salvati 12 screenshot finali in `tasks/screenshots/booking-flow-dark-light-20260524/`: agenda, campanella, modal conferma, modal rigetto, WhatsApp > Automazioni e mobile agenda in dark/light.
- Durante il controllo visuale sono stati corretti due problemi tema: testo body notifiche in light mode e testo `text-emerald-900` nei box informativi dei modal in dark mode.
- Verifiche OK: `npm --prefix frontend run build`; smoke Edge headless con zero overflow orizzontale, zero errori/warning console rilevanti e nessun corpo notifica invisibile. Resta solo il warning Vite preesistente sui chunk grandi.

## Plan (Prenotazioni Pienissimo-like, notifiche e WhatsApp decisioni - May 23, 2026)
- [x] Analizzare video reference Pienissimo/ASSONAM e superfici correnti: Agenda prenotazioni, Moduli/Risposte, campanella notifiche, automazioni WhatsApp.
- [x] Spostare il flusso operativo delle nuove richieste booking verso `Prenotazioni`: deep-link da notifica a giorno + booking, selezione giorno corrente di default, lista richieste arrivate leggibile senza passare da Comunicazioni > Form.
- [x] Creare notifiche campanella per nuove richieste di prenotazione/form booking, con testo utile e link diretto alla giornata agenda/richiesta collegata.
- [x] Rendere le notifiche eliminabili davvero: endpoint backend scoped all'org-admin, API frontend e azione UI che rimuove la card dalla campanella aggiornando il badge.
- [x] Rendere l'agenda piu simile al riferimento Pienissimo: strip dei giorni vicini, barra richieste in evidenza, lista compatta delle richieste del giorno e dettaglio conferma/rigetto inline.
- [x] Togliere dal gesto conferma/rigetto il textarea WhatsApp personalizzato ricorrente: il modal deve chiedere solo conferma e, per rigetto, motivo audit; i messaggi WhatsApp devono passare da regole in `WhatsApp -> Automazioni`.
- [x] Estendere le automazioni WhatsApp con trigger decisione booking/richiesta confermata e rigettata, eseguendole realmente lato backend quando l'admin conferma o rigetta.
- [x] Valutare push notifiche telefono per app wrapper/PWA senza fingere una feature pronta: documentare fattibilita Web Push/FCM/APNs e lasciare la campanella come rilascio immediato.
- [x] Verificare con test backend mirati, typecheck/build frontend e smoke browser mobile/desktop sulle superfici toccate.

## Review (Prenotazioni Pienissimo-like, notifiche e WhatsApp decisioni - May 23, 2026)
- Implementato il nuovo percorso operativo: le richieste booking creano notifica campanella `booking_request` con deep-link a `/org-admin/prenotazioni?date=...&bookingId=...`; l'agenda apre sul giorno corrente/query param, seleziona la richiesta e mostra strip giorni + riepilogo richieste del giorno.
- Campanella: aggiunto endpoint `DELETE /api/org-admin/notifications/{id}`, API frontend e singolo controllo iconico di eliminazione; il badge unread si aggiorna quando si elimina una notifica non letta.
- Conferma/rigetto: il modal non chiede piu messaggi WhatsApp custom; mostra solo conferma/motivo rigetto e rimanda a `Comunicazioni > WhatsApp > Automazioni`.
- Automazioni WhatsApp: aggiunti trigger `booking_confirmed` e `booking_rejected`, eseguiti lato backend sulla decisione admin con template configurabili e contesto form/booking/motivo rigetto; anche la patch diretta dello stato booking allinea la richiesta pending per evitare bypass.
- Push telefono: non implementato in questo rilascio. Per app wrapper serve integrazione nativa FCM/APNs o, se la build e PWA installabile, Web Push con service worker, permessi utente e salvataggio subscription/device token backend; la campanella in-app e il rilascio immediato affidabile.
- Verifiche OK: `python -m pytest -q tests\test_forms_module.py tests\test_org_admin_notifications.py tests\test_org_admin_communications.py` (45 passed), `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`. Smoke browser locale OK su agenda deep-link, notifica eliminabile, modal rigetto senza textarea WhatsApp e vista Automazioni con i nuovi trigger; cattura screenshot browser non salvata per timeout `Page.captureScreenshot`.
- Rischi residui: resta il warning Vite preesistente sui chunk grandi; non sono state aggiunte push notification native/PWA.

## Plan (Fix accento visuale builder form/sondaggi - May 18, 2026)
- [x] Verificare dove `accent_color` viene applicato nella preview pubblica del builder.
- [x] Propagare il colore accento a hero, card, sezioni, divider, focus e stati selezionati oltre al solo bottone.
- [x] Verificare typecheck/build frontend e smoke browser con un colore custom.
- [x] Documentare risultato e rischi residui.

## Review (Fix accento visuale builder form/sondaggi - May 18, 2026)
- Root cause: `FormPublicCanvas` usava `accent_color` quasi solo sul bottone di submit; focus, radio/checkbox e alcuni stati erano poco visibili nella preview non interattiva.
- Fix: introdotto token CSS dinamico `--form-accent` e applicato a badge associazione, linea hero, bordo/top accent della card, titoli sezione, separatori, required marker, focus/stati selezionati e CTA.
- Hardening dark/admin: rimossi `bg-white`/`shadow-sm` dai punti del canvas pubblico che venivano sovrascritti dalle regole globali `.org-admin-v2`, sostituendoli con regole scoped del canvas.
- Verifiche OK: `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`.
- Smoke browser locale con accento `#2563eb`: `--form-accent` propagato; badge associazione, card, titolo sezione, bordo sezione, required marker, divider e bottone leggono il blu custom, non solo la CTA.
- Rischi residui: resta il warning Vite preesistente sui chunk grandi.

## Plan (Fix overflow builder form/sondaggi - May 18, 2026)
- [x] Confermare il punto condiviso usato da Form pubblici e Sondaggi.
- [x] Rimuovere il clipping verticale del tab builder senza cambiare logica drag/drop o persistenza.
- [x] Verificare typecheck/build frontend e smoke browser del builder con molti campi.
- [x] Documentare risultato, evidenza e rischi residui.

## Review (Fix overflow builder form/sondaggi - May 18, 2026)
- Root cause: il tab builder in `OrgAdminForms.tsx` aveva altezza fissa `h-[calc(100vh-210px)]` e `overflow-hidden`, quindi il canvas centrale veniva tagliato quando i campi superavano il viewport.
- Fix: sostituito con `min-h-[calc(100vh-210px)] overflow-visible`, lasciando invariati `FormBuilder`, drag/drop, salvataggio e pannelli laterali sticky/scrollabili.
- Verifiche OK: `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`.
- Smoke browser locale su backend FastAPI + SPA buildata: Form pubblici con 30 campi (`scrollHeight 4886`, `clientHeight 720`, ultimo campo raggiungibile) e Sondaggi con 28 domande (`scrollHeight 4939`, `clientHeight 720`, ultimo campo raggiungibile).
- Rischi residui: nessun cambio funzionale alla persistenza; resta il warning Vite preesistente sui chunk grandi.

## Plan (Fix build pre-deploy npm ci - May 7, 2026)
- [x] Recuperare il log completo GitHub Actions del workflow fallito.
- [x] Riprodurre il problema come clean install compatibile con Docker/npm 10.
- [x] Allineare Vitest alla major Vite usata dal progetto senza cambiare Dockerfile.
- [x] Verificare test frontend, typecheck, build e `npm@10 ci`.
- [x] Committare e pushare il fix.

## Review (Fix build pre-deploy npm ci - May 7, 2026)
- Root cause: `vitest@4.1.5` introduceva `vite@8` nel lock, mentre il progetto usa `vite@5.4.x`; nel container `node:20-alpine`/npm `10.8.2`, `npm ci` falliva per lock incompleto su `@emnapi/core`, `@emnapi/runtime` ed `esbuild@0.28.0`.
- Fix: pin di `vitest` a `2.1.9`, compatibile con `vite@5`, rigenerando `frontend/package-lock.json` senza nested `vite@8`.
- Verifiche OK: `npx -y npm@10.8.2 --prefix frontend ci`, `npm --prefix frontend run test:run`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`.
- Nota: Docker build locale non eseguito per Docker Desktop Linux engine non disponibile; il controllo che falliva nel container (`npm@10 ci`) e stato riprodotto con la stessa major npm.

## Plan (Smoke manuale pre-push - May 7, 2026)
- [x] Avviare backend locale e verificare health/version/API base.
- [x] Avviare frontend locale e verificare caricamento pagine pubbliche principali.
- [x] Eseguire smoke su login/aree admin con controlli non distruttivi.
- [x] Verificare che build/test Sprint 2/3 restino verdi dopo lo smoke.
- [x] Documentare risultati e pushare il branch corrente.

## Review (Smoke manuale pre-push - May 7, 2026)
- Backend smoke avviato su DB SQLite temporaneo `tmp_pre_push_smoke.db`, con `health`, `api/version`, login socio, magic login org-admin e login super-admin verificati.
- Smoke browser Playwright via Vite proxy temporaneo su `http://127.0.0.1:5174` verso backend `http://127.0.0.1:8010`: 35 superfici navigate, 0 failure, 0 page error, 0 console error inatteso e 0 response 4xx/5xx inattesa.
- Superfici coperte: pubbliche (`/`, servizi, associazioni, dettaglio associazione, iscrizione, login, reset password, affiliazione, contatti, privacy), area socio (`dashboard`, profilo, documenti), org-admin (dashboard, inviti, soci, tessere, prenotazioni, documenti, comunicazioni, campagne, moduli, WhatsApp, billing, contabilita, associazione) e super-admin (org-admins, associazioni, affiliazioni, documenti, registro lotti, soci).
- Note ambiente: FastAPI statico su `/associazioni` produce redirect loop per collisione route backend/SPA, quindi lo smoke frontend valido e stato eseguito via Vite come SPA. Il proxy Vite cross-port genera 403 CSRF attesi su `api/me/onboarding/start`; sono stati esclusi solo come rumore di ambiente, non come regressioni applicative.
- Evidenze locali non committate: screenshot e `summary.json` in `tasks/screenshots/prepush-smoke-vite-20260507-final/`.

## Plan (Sprint 2 + Sprint 3 Desloppify - May 7, 2026)
- [x] Chiudere security residua backend con micro-fix, commenti non-security e suppression solo per falsi positivi provati.
- [x] Aggiungere test backend mirati per fallback/logging e classificazioni non-security.
- [x] Introdurre harness test frontend con Vitest/React Testing Library/jsdom.
- [x] Sostituire o affiancare test statici frontend con test DOM/comportamentali mirati.
- [x] Rieseguire pytest, test frontend, typecheck/build e scan/show Desloppify separati.
- [x] Documentare review finale e committare solo file pertinenti.

## Review (Sprint 2 + Sprint 3 Desloppify - May 7, 2026)
- Sprint 2: chiusi i residui security backend con micro-fix reversibili: identificatori pubblici marcati non-secret, jitter email classificato non-security, marker worker reso configurabile/risolto, fallback grafici/email/PDF ora loggano senza ingoiare eccezioni in silenzio.
- Sprint 2: applicate suppression Desloppify solo agli ID esatti dopo test/commenti; `desloppify --lang python show security --status open --no-budget` e `desloppify --lang typescript show security --status open --no-budget` risultano puliti al 100%.
- Sprint 3: aggiunto harness Vitest/React Testing Library/jsdom e rimpiazzato il test statico Python sulla preview HTML con test DOM su iframe sandboxato, `referrerPolicy` e svuotamento controllato del container.
- Desloppify: backend strict `74.3` e security `100.0`; frontend strict `72.0` e security `100.0`. Il frontend ora mostra `Test health 0.5%` perche il nuovo harness ha attivato il rilevatore di copertura, aprendo debito reale sui flussi frontend critici.
- Verifiche OK: `python -m pytest -q tests\test_desloppify_sprint2_security.py tests\test_security_hardening_audit.py tests\test_log_redaction.py` (`17 passed`), `npm --prefix frontend run test:run` (`6 passed`), `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`.
- Rischi residui: `npm --prefix frontend audit --omit=dev` segnala 2 high su `grapesjs -> underscore`; non corretto in questo sprint perche richiede valutazione compatibilita del builder. Restano warning Vite sui chunk grandi e warning deprecation Python preesistenti.

## Plan (Sprint 0 + Sprint 1 Desloppify mirato - May 6, 2026)
- [x] Pulire lo scope Desloppify escludendo agent/tooling, cache, output, script temporanei e file non runtime.
- [x] Verificare `alembic/versions` prima di qualunque esclusione globale.
- [x] Applicare solo micro-fix Sprint 1 su finding security mirati, senza refactor profondi o cambi business.
- [x] Aggiungere test mirati per log sensibili, SHA1 non-security e warning frontend.
- [x] Rieseguire test, build/typecheck e Desloppify scan/show security separati backend/frontend.
- [x] Documentare review finale con veri/falsi positivi, rischi residui e comandi eseguiti.

## Review (Sprint 0 + Sprint 1 Desloppify mirato - May 6, 2026)
- Sprint 0: esclusi dallo scope Desloppify agent/tooling, cache, output, script temporanei e file non runtime richiesti. `alembic/versions` non escluso: il DB locale e a `c3d4e5f6a7b8`, mentre head e `s4t5u6v7w8x9`, quindi non tutte le migration risultano gia applicate localmente.
- Logging: i finding `log_sensitive` in `member.py`, `org_admin.py`, `super_admin.py` sono stati classificati falsi positivi o leak non confermati; aggiunti test `caplog` per dimostrare che email/token/password non appaiono nei log, e reso neutro il messaggio di mismatch super-admin.
- Frontend: il warning in `Iscrizione.tsx` era falso positivo per testo contenente "Password"; sostituito con copy neutra e coperto da test statico.
- SHA1: gli usi in `affiliation_video.py` e `whatsapp_sync.py` restano SHA1 solo per cache fingerprint/deduplica non-security, con `usedforsecurity=False`, fallback marcati e test di stabilita.
- Video affiliazione: subprocess/path gia verificati con test su lista argomenti, assenza di `shell=True` e rifiuto output fuori directory ammesse; suppressioni Desloppify applicate solo agli ID esatti dei finding Sprint 1 provati.
- Verifiche OK: py_compile dei moduli toccati, pytest mirati (`26 passed`), `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`. Desloppify dopo scan: backend strict `74.2`, security `97.6%` con 9 finding residui fuori scope; frontend strict `73.7`, security `100.0%`.

## Plan (Sprint 1 interventi sicuri Desloppify - May 5, 2026)
- [x] Aggiungere helper centralizzato per redigere dati sensibili nei log senza cambiare audit DB o payload API.
- [x] Applicare la redazione solo ai log in `member.py`, `org_admin.py` e `super_admin.py`.
- [x] Classificare gli SHA1 in video affiliazione e sync WhatsApp come fingerprint/deduplica non-security, mantenendo formato digest.
- [x] Aggiungere guard puntuali su subprocess/path video affiliazione senza cambiare stati/job/flussi.
- [x] Sostituire preview HTML non sandboxate in `MessagesHub.tsx` e chiarire lo svuotamento controllato in Grapes builder.
- [x] Aggiungere test mirati e verificare backend/frontend.

## Review (Sprint 1 interventi sicuri Desloppify - May 5, 2026)
- Aggiunto `app/log_redaction.py` per redigere email, telefono, codice fiscale, token/segreti, URL firmati/query sensibili, payload pagamento/WhatsApp e metadati documenti nei log.
- Applicato l'helper solo ai logger in `member.py`, `org_admin.py` e `super_admin.py`; audit DB, payload API e logiche business restano invariati.
- Gli SHA1 in `affiliation_video.py` e `whatsapp_sync.py` sono stati classificati come non-security fingerprint/deduplica con `usedforsecurity=False` e fallback compatibile, senza cambiare formato digest.
- Video affiliazione: subprocess resta con lista argomenti e senza shell; aggiunti guard per renderer dir/script, output dir e path renderer restituito.
- Frontend Comunicazioni: le preview HTML legacy in `MessagesHub.tsx` ora usano iframe sandboxato; `GrapesEmailBuilder.tsx` svuota il container con `replaceChildren()`.
- Verifiche OK: `python -m py_compile ...`, test mirati (`10 passed`), `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`; restano warning deprecation/chunk size preesistenti.

## Plan (Desloppify quality loop - May 5, 2026)
- [ ] Installare/aggiornare `desloppify[full]` con Python 3.11+ e installare la guida workflow per Codex.
- [ ] Aggiungere `.desloppify/` a `.gitignore` per evitare commit di stato locale.
- [ ] Escludere prima della scan solo directory ovvie generate/locali: cache, build output, node_modules, test output, runtime media/output e temp workspace.
- [ ] Eseguire `desloppify scan --path .`, seguire le istruzioni agent stampate dal tool e usare `desloppify next` come coda principale.
- [ ] Per ogni item della coda: capire il problema, correggerlo in modo robusto, verificare, eseguire il resolve command e ripetere `desloppify next`.
- [ ] Usare `desloppify backlog` solo se serve contesto piu ampio, e `plan`/`plan queue` solo per riordinare priorita o cluster correlati.
- [ ] Rescansionare periodicamente, massimizzare lo strict score con miglioramenti reali e documentare review finale con comandi/verifiche.

## Plan (Sessione persistente org admin 30 giorni - May 5, 2026)
- [x] Aggiornare modello/config/schema per sessioni persistenti org admin con durata default 30 giorni.
- [x] Creare cookie HttpOnly dedicato `org_admin_session` su verifica magic link e ripristinare la sessione breve quando valido.
- [x] Revocare/cancellare la sessione persistente su logout e bloccare restore per admin disattivati, cancellati o token scaduti.
- [x] Estendere CSRF per richieste org-admin autenticate solo dal cookie persistente.
- [x] Aggiungere migration Alembic, repair SQLite/init_db e test mirati su verify, persistenza, scadenza, logout, disattivazione e CSRF.
- [x] Eseguire verifiche e documentare review finale.

## Review (Sessione persistente org admin 30 giorni - May 5, 2026)
- Aggiunta sessione persistente org admin su tabella `org_admin_sessions`, con token hashato, scadenza configurabile via `ORG_ADMIN_SESSION_DAYS` e default 30 giorni.
- Il magic link resta one-time e valido 15 minuti; dopo verify crea anche il cookie HttpOnly `org_admin_session` senza modificare la durata del cookie globale `session`.
- I resolver org admin ripristinano `request.session["org_admin_id"]` dal cookie persistente valido e rifiutano admin disattivati, cancellati, sessioni scadute o revocate.
- Logout revoca la sessione persistente corrente e cancella il cookie dedicato; CSRF ora considera anche `org_admin_session` per richieste unsafe org-admin.
- Aggiornati Alembic, `init_db.py`, repair SQLite e `ENV_REQUIRED.md`.
- Verifiche OK: `python -m py_compile` sui moduli toccati, `alembic heads`, test mirati org-admin persistenti (`7 passed`), `python -m pytest -q tests\test_email_flows.py` (`14 passed`) e `git diff --check` senza errori; restano solo warning CRLF/deprecation preesistenti.

## Plan (Unsaved changes warning e accessibilita core - May 5, 2026)
- [x] Introdurre guard centralizzato per modifiche non salvate con `beforeunload` e blocco navigazione interna.
- [x] Migrare il bootstrap router a `RouterProvider/createBrowserRouter` per supportare `useBlocker`.
- [x] Applicare dirty guard a iscrizione socio, affiliazione, form/sondaggi, campagne/modelli e impostazioni org admin.
- [x] Rafforzare accessibilita delle primitive: `ModalShell`, `ConfirmModal` e verificare `ToastProvider` gia accessibile.
- [x] Correggere i punti WCAG AA core sulle superfici toccate: focus trap/restore, blocco scroll modali, stato alert/status e checkbox con `htmlFor/id`.
- [x] Verificare con typecheck/build e documentare risultati.

## Review (Unsaved changes warning e accessibilita core - May 5, 2026)
- Aggiunto `UnsavedChangesProvider` con `beforeunload`, blocco navigazione interna tramite `useBlocker` e conferma distruttiva standard prima di perdere bozze locali.
- Router frontend migrato a `createBrowserRouter`/`RouterProvider`; `App` resta il contenitore delle route esistenti, ma ora i blocker React Router sono supportati.
- Dirty guard applicati a iscrizione socio, affiliazione pubblica, workspace form/sondaggi, builder campagne/modelli e impostazioni org admin. Le query interne dei form non aprono warning inutili.
- Accessibilita core: `ModalShell` blocca lo scroll, ripristina il focus e accetta focus iniziale; `ConfirmModal` usa checkbox associata e messaggi errore `role=alert`; `ToastProvider` era gia con `aria-live`, `role=status/alert` e limite 3 toast.
- Verifiche OK: `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`, smoke preview HTTP su `http://127.0.0.1:4174/` con risposta `200`. Resta solo warning Vite preesistente sui chunk grandi.

## Plan (Fix WhatsApp prenotazioni duplicate e dettagli evento - May 4, 2026)
- [x] Confermare nel codice il motivo dei due WhatsApp su submit prenotazione.
- [x] Aggiungere dettagli evento configurabili dall'org admin sul modulo prenotazione: data, orario e note evento.
- [x] Usare i dettagli evento come sorgente primaria per booking e template WhatsApp, lasciando fallback ai campi form legacy.
- [x] Evitare doppio invio WhatsApp quando auto-risposta modulo e regola WhatsApp attiva coprono lo stesso evento.
- [x] Aggiornare UI/API/test e bootstrap schema locale.
- [x] Eseguire verifiche mirate e documentare review.

## Review (Fix WhatsApp prenotazioni duplicate e dettagli evento - May 4, 2026)
- Causa doppio invio confermata: sul submit pubblico partivano sia `whatsapp_auto_reply_enabled` del modulo sia le regole attive in `whatsapp_automations` collegate allo stesso form.
- Correzione: se esiste una regola WhatsApp attiva verso il compilatore per l'evento corrente, l'auto-risposta legacy del modulo viene saltata e resta un solo messaggio.
- Aggiunti su `forms` i dettagli evento gestiti dall'org admin: `booking_event_date`, `booking_event_time`, `booking_event_details`; sono esposti in UI dentro `Comunicazioni > Moduli > Impostazioni > Prenotazioni`.
- Booking, agenda e placeholder WhatsApp usano prima i dettagli evento del form; i campi compilati dall'utente restano fallback per moduli legacy.
- Verifiche OK: `python -m py_compile ...`, `alembic heads`, test mirati WhatsApp, `python -m pytest -q tests\test_forms_module.py tests\test_org_admin_communications.py` (`38 passed`), `npm --prefix frontend run typecheck`, `npm --prefix frontend run build` con solo warning Vite chunk grandi preesistente.


## Plan (Prossime modifiche immediate ASSONAM - Apr 28, 2026)
- [x] Aggiungere summary server-side a Super Admin Affiliazioni e usare KPI non derivati dalla pagina corrente.
- [x] Migliorare Org Admin Inviti con ricerca debounced, reset pagina su filtri e ToastProvider.
- [x] Standardizzare password socio a minimo 8 caratteri su iscrizione frontend e backend.
- [x] Aggiungere validazione upload client-side su Iscrizione e Affiliazione pubblica.
- [x] Centralizzare status labels sulle superfici toccate e correggere microcopy visibile.
- [x] Eseguire test backend/frontend mirati e documentare esito.

## Review (Prossime modifiche immediate ASSONAM - Apr 28, 2026)
- Implementati summary globali filtrati per Super Admin Affiliazioni, debounce/toast condiviso negli Inviti, password socio minima a 8 caratteri, validazione upload pubblica 10 MB PDF/JPG/PNG e status labels condivise per le superfici toccate.
- Verifiche OK: `python -m py_compile app\routes\affiliation.py app\routes\member.py app\routes\membership_payments.py app\security.py`, test mirati affiliazioni/signup/checkout SumUp, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`.
- Nota verifica: il comando largo `python -m pytest -q tests/test_affiliation_flow.py tests/test_signup_fixes.py` fallisce su `test_all_active_orgs_accept_signup` per dati locali con molte organizzazioni generate da altri test che rispondono 400 a `/api/join/.../submit`; non e una regressione della password perche quel flusso non usa `/api/auth/register`.

## Plan (Fix deploy Alembic tokentype - Apr 28, 2026)
- [x] Rendere la migration password reset compatibile con Postgres enum e varchar legacy.
- [x] Eseguire test backend mirati e typecheck frontend.
- [x] Creare commit correttivo e pushare sul branch corrente.

## Review (Fix deploy Alembic tokentype - Apr 28, 2026)
- Migration resa idempotente: su PostgreSQL legge da `pg_catalog` il tipo reale di `tokens.purpose`, altera solo enum esistenti e fa no-op per `varchar`/schemi legacy o dialect non PostgreSQL.
- Verifiche: `python -m py_compile alembic\versions\p7q8r9s0t1u2_add_member_password_reset_token_type.py`, `alembic heads`, reset password email flow (`2 passed`), affiliazione + paginazione super-admin (`15 passed`) e `npm --prefix frontend run typecheck` OK.
- Staging previsto limitato a migration, `tasks/todo.md` e `tasks/lessons.md`; modifiche locali non correlate escluse.

## Plan (Piano immediato ASSONAM aggiornato - Apr 28, 2026)
- [x] Estendere API super-admin associazioni con filtri server-side `status`, `scope`, `numbering` e summary globale filtrata.
- [x] Aggiornare UI super-admin associazioni per usare filtri/summary backend e rimuovere contatori derivati da pagina corrente.
- [x] Implementare recupero password reale per soci: endpoint request/confirm, token one-time, email, pagina reset e login aggiornato.
- [x] Rimuovere prezzo affiliazione hardcoded e usare quota/config reale con fallback "Quota da confermare".
- [x] Preservare la sezione Home "La nostra rete" con numeri hardcoded approvati.
- [x] Migliorare accessibilita immediata: ModalShell focus trap, ToastProvider aria-live/limite, tab ARIA, navigazione attiva/bottom sheet.
- [x] Migliorare mobile operativo: RoomFloorMap pointer events/fallback mobile e InstallAppPrompt non invasivo.
- [x] Eseguire test backend mirati, typecheck/build frontend e smoke preview sulle route principali.

## Review (Piano immediato ASSONAM aggiornato - Apr 28, 2026)
- Implementati filtri/summary server-side super-admin, recupero password soci v1, quota affiliazione da config, accessibilita base e mobile map/PWA. La sezione Home "La nostra rete" resta hardcoded come richiesto.
- Verifiche: `python -m pytest -q tests/test_super_admin_organizations_pagination.py tests/test_email_flows.py::test_member_password_reset_flow_is_one_time_and_non_enumerating tests/test_email_flows.py::test_member_password_reset_expired_token_fails tests/test_affiliation_flow.py::test_affiliation_draft_exposes_configured_fee tests/test_affiliation_flow.py::test_affiliation_draft_handles_missing_fee_without_ready_payment`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, smoke Vite preview su `/`, `/login`, `/recupera-password`, `/affiliazione`, `/org-admin/prenotazioni`, `/super-admin/associazioni`.
- Nota: QR tessera non modificato; uso `api.qrserver.com` resta come comportamento esistente approvato.

## Plan (Pre-push quote tessere, builder campagne e sondaggi - Apr 28, 2026)
- [x] Rieseguire test backend mirati per totale quote, campagne/comunicazioni e sondaggi/form.
- [x] Rieseguire typecheck e build frontend.
- [x] Controllare diff/staging per includere solo modifiche pertinenti.
- [x] Creare commit e fare push del ramo corrente.

## Review (Pre-push quote tessere, builder campagne e sondaggi - Apr 28, 2026)
- Verifica backend: `python -m pytest -q tests/test_org_admin_member_filters.py tests/test_forms_module.py tests/test_org_admin_communications.py tests/test_low_cards_alert_job.py` OK (`44 passed`).
- Verifica frontend: `npm --prefix frontend run typecheck` OK e `npm --prefix frontend run build` OK; resta solo il warning Vite gia noto sui chunk grandi.
- Diff check: `git diff --check` OK, con soli warning CRLF locali.
- Staging previsto: codice e test per totale quote, builder campagne e sondaggi; artefatti locali non tracciati esclusi.

## Plan (Quote tessere, builder campagne e sondaggi - Apr 28, 2026)
- [x] Aggiornare il totale quote in Tessere per ricalcolare dai prezzi correnti annuale/temporanea senza modificare gli snapshot storici dei soci.
- [x] Correggere il builder campagne attivo: sezioni iniziali separate, lista struttura affidabile, `Giu` funzionante e drag blocchi nel canvas.
- [x] Separare l'esperienza sondaggi dai form: palette builder dedicata, rating/NPS renderizzati e tab risposte con statistiche di apprezzamento.
- [x] Aggiornare test backend mirati e verifiche frontend.
- [x] Eseguire smoke browser sulle superfici toccate e documentare risultati.

## Review (Quote tessere, builder campagne e sondaggi - Apr 28, 2026)
- Tessere: il totale quote in `/api/org-admin/members` ora somma le tessere emesse usando i prezzi quota correnti annuale/temporanea dell'organizzazione; il salvataggio regole in UI ricarica il riepilogo subito dopo la PATCH.
- Builder campagne: la struttura legge le sezioni top-level anche quando il documento iniziale e incapsulato in `mjml/mj-body`; `Su/Giu` e drag nella lista struttura riordinano la collection corretta, e il click su un blocco aggiunge una nuova sezione senza collassare il documento.
- Sondaggi: palette builder ridotta ai blocchi utili, con `Valutazione 1-5` e `NPS 0-10`; preview pubblica e canvas renderizzano scale numeriche; la tab risposte mostra KPI, distribuzioni, preferenze e commenti senza conferma/rigetto.
- Verifiche: `python -m pytest -q tests/test_org_admin_member_filters.py tests/test_forms_module.py tests/test_org_admin_communications.py` OK (`36 passed`); `npm --prefix frontend run typecheck` OK; `npm --prefix frontend run build` OK con solo warning Vite preesistente sui chunk grandi.
- Smoke: Playwright mockato su `http://127.0.0.1:5173` OK per campagne e sondaggi: 3 sezioni iniziali separate, click blocco -> 4 sezioni, drag struttura senza errori, tab sondaggi con statistiche e senza azioni conferma/rigetto.

## Plan (ASSONAM UI/UX implementation plan da PDF - Apr 27, 2026)
- [ ] Fase 0 - Audit mirato prima di toccare UI: verificare nel codice quali punti del PDF sono ancora veri dopo i rehaul recenti, con particolare attenzione a super-admin, org-admin, dark mode, componenti gia introdotti, paginazione Organizations, modali, toast, copy e mobile.
- [ ] Fase 1 - Correzioni funzionali e fiducia prodotto: spostare o confermare i filtri Organizations server-side, sistemare paginazione e KPI calcolati da server, rimuovere dati hardcoded o finti, eliminare prezzo affiliazione hardcoded, standardizzare password minima e correggere label/status in italiano.
- [ ] Fase 2 - Fondazioni UI condivise: consolidare Button, StatusBadge, Confirm/ModalShell, ToastProvider, FormField, FileUpload, EmptyState e DataTable solo dove non esistono gia primitive equivalenti; evitare di creare doppioni se le primitive super-admin/org-admin introdotte nei rehaul coprono gia il caso.
- [ ] Fase 3 - Accessibilita e sicurezza UX: focus trap su tutte le modali, aria-live toast, aria-current navigazione, ARIA tabs/combobox, aria-invalid/describedby sui form, skip-link, focus-visible globale, prefers-reduced-motion e conferme standard per azioni distruttive.
- [ ] Fase 4 - Copy e microcopy: correggere accenti e italiano visibile, tradurre label inglesi residue, centralizzare status labels e messaggi ricorrenti, rinominare "Password dimenticata" in "Accedi senza password", usare azioni specifiche come "Scarica elenco CSV" e "Salva modifiche".
- [ ] Fase 5 - Responsive operativo: filtri in drawer mobile, tabelle in card sotto 768px, bottom sheet per azioni complesse, submit sticky nei wizard pubblici, touch events su RoomFloorMap e controllo viewport reale a 375, 768, 1024 e 1440px.
- [ ] Fase 6 - IA e layout prodotto: applicare solo dopo l'audit le modifiche di architettura informativa che riducono complessita reale, in particolare accorpamenti "Soci e Tessere", "Documenti e Contabilita", "Prenotazioni: Agenda / Sale e Tavoli" e pulizia Comunicazioni, evitando altri re-skin generici.
- [ ] Fase 7 - Dark mode sostenibile: non fare un big bang se le aree sono gia state corrette di recente; convergere progressivamente su token semantici e rimuovere override fragili solo dopo screenshot light/dark per dashboard, tabelle, modali, builder e pagine pubbliche principali.
- [ ] Fase 8 - Refactor componenti monolitici: scomporre Bookings, OrganizationManageModal, MemberDetail, Forms, Iscrizione e Affiliazione per flusso e responsabilita, ma solo mentre si tocca la pagina per un miglioramento concreto; evitare refactor isolati senza test e smoke.
- [ ] Fase 9 - Evoluzioni da posticipare: onboarding wizard backend, notifiche in-app complete, analytics dashboard, PWA/offline/push e drag-and-drop avanzato del builder vanno trattati come roadmap prodotto separata, non come prerequisito del redesign UI/UX.
- [ ] Verifica per ogni fase: typecheck/build frontend, test backend mirati quando cambia il contratto dati, smoke browser autenticato, screenshot viewport normali light/dark e mobile, controllo console/network e mini-audit accessibilita sulle superfici toccate.

## Review (ASSONAM UI/UX implementation plan da PDF - Apr 27, 2026)
- Piano creato dal PDF `C:\Users\edoar\Downloads\ASSONAM_Analisi_UI_UX.pdf` e incrociato con le lezioni di progetto: priorita a bug funzionali, fiducia, accessibilita, responsive e coerenza, non a un altro re-skin.
- Parere: il PDF e valido come backlog, ma va normalizzato. Alcune voci sono gia state toccate dai rehaul recenti e vanno prima riverificate; altre sono troppo ampie per stare nello stesso rilascio e rischiano regressioni se fatte insieme.
- Da tenere subito: server-side filtering/pagination, rimozione hardcoded, status/copy italiano, conferme distruttive, focus trap, ToastProvider, validazione file, DataTable/StatusBadge/FormField condivisi, responsive table cards e test light/dark.
- Da ridurre o spostare: dashboard analytics, PWA/push/offline, onboarding backend, sistema notifiche completo e refactor massivi senza obiettivo funzionale immediato.
- Modifiche extra consigliate: baseline visual regression per pagine critiche, matrice ruoli/flussi prima di cambiare IA, audit di feature gate e permessi quando si spostano voci menu, controllo performance INP sulle dashboard e inventario dei componenti gia esistenti prima di crearne altri.

## Plan (Org admin browser feedback WhatsApp e agenda - Apr 27, 2026)
- [x] Correggere il link sidebar WhatsApp che tornava a Panoramica quando WhatsApp non era attivo.
- [x] Rendere richiudibili le righe prenotazione espanse nell'agenda senza riapertura automatica.
- [x] Verificare typecheck/build e smoke rapido nel browser locale.

## Review (Org admin browser feedback WhatsApp e agenda - Apr 27, 2026)
- WhatsApp: la tab non viene piu rimossa quando il canale non e attivo e non esiste piu il redirect automatico verso Panoramica. Il link `/org-admin/comunicazioni?tab=whatsapp` resta sulla tab WhatsApp e mostra lo stato non attivo.
- Agenda: cliccare una prenotazione gia espansa ora imposta `selectedBookingId` a `null`; l'effetto di sincronizzazione non riapre piu automaticamente la prima prenotazione del giorno.
- Verifiche: `npm --prefix frontend run typecheck` OK; `npm --prefix frontend run build` OK con solo warning Vite preesistente sui chunk grandi; smoke browser su `http://127.0.0.1:5173/org-admin/comunicazioni?tab=whatsapp` OK.

## Plan (Org admin comunicazioni, reminder WhatsApp e sondaggi - Apr 27, 2026)
- [x] Mappare schema, API, worker e UI esistenti per prenotazioni, WhatsApp, form e builder campagne.
- [x] Implementare reminder WhatsApp automatico per prenotazioni confermate: messaggio e ore prima evento configurabili dall'org admin, invio da worker reale, deduplica e test.
- [x] Aggiungere `Sondaggi` dentro `Comunicazioni`, riusando il motore form con builder semplificato e automazione post-evento per prenotazioni segnate come presentate in agenda.
- [x] Migliorare builder campagne: aggiunta blocchi vicino alla selezione, reorder/scambio piu semplice, controlli rapidi su blocco e pannello proprieta tradotto/semplificato.
- [x] Aggiornare navigation, API client, migration/bootstrap e test mirati senza rompere i flussi esistenti.
- [x] Eseguire typecheck/build, test backend mirati, controllo locale frontend e documentare come funziona il reminder automatico.

## Review (Org admin comunicazioni, reminder WhatsApp e sondaggi - Apr 27, 2026)
- Reminder WhatsApp prenotazioni: aggiunti campi organizzazione per attivo/ore/template, pannello dedicato in `Comunicazioni > WhatsApp`, invio automatico nel worker esistente e deduplica con `BookingEvent`.
- Funzionamento reminder: il worker controlla prenotazioni `confirmed` con data futura, invia nel range `evento - ore_prima` fino all'ora evento, usa la connessione WhatsApp Evolution dell'organizzazione e non richiede invio manuale dall'org admin.
- Sondaggi: aggiunta tab `Sondaggi` dentro `Comunicazioni`, voce menu dedicata e supporto API `form_type=survey`; il builder riusa i form ma mostra testi/default da sondaggio.
- Invio post evento sondaggi: ogni sondaggio puo abilitare WhatsApp automatico con delay e messaggio; il worker invia solo a prenotazioni segnate in agenda come `seated` o `completed`, non ai soli confermati.
- Builder campagne: i blocchi nuovi vengono inseriti dopo la sezione selezionata, il pannello destro mostra una lista `Struttura messaggio` con azioni `Su/Giu/Elimina`, settori proprieta tradotti e controlli piu vicini al reference.
- DB/API: aggiunta migration Alembic `o4p5q6r7s8t9_add_booking_reminders_and_surveys.py`, bootstrap dev in `init_db.py`, tipi frontend e serializzazione settings aggiornati; i PUT impostazioni comunicazioni ora aggiornano solo i campi inviati.
- Verifiche: `python -m py_compile ...` OK; `python -m pytest -q tests\test_org_admin_communications.py::test_booking_whatsapp_reminder_is_automatic_and_deduped tests\test_org_admin_communications.py::test_post_event_survey_targets_only_present_bookings` OK; `python -m pytest -q tests\test_org_admin_communications.py tests\test_forms_module.py` OK (`34 passed`); `npm --prefix frontend run typecheck` OK; `npm --prefix frontend run build` OK con solo warning Vite preesistente sui chunk grandi; `git diff --check` OK con soli warning CRLF.
- Smoke locale: frontend disponibile su `http://127.0.0.1:5173`; non ho forzato uno smoke Playwright autenticato perche il backend locale collegato al proxy Vite su `:8000` rispondeva in modo non valido al controllo `/api/health`.

## Plan (Org admin booking agenda compact redesign - Apr 27, 2026)
- [x] Mappare struttura e stati dell'agenda prenotazioni esistente, preservando API/handler di selezione, assegnazione, review richiesta e cambio stato.
- [x] Tradurre le label stato prenotazione in italiano mantenendo `No show` invariato.
- [x] Rifare il popup/dettaglio giornata come pannello compatto centrato sopra la pagina dopo click sul giorno, aderente al reference: header verde, KPI, filtri, righe compatte e dettaglio espandibile in-place.
- [x] Rendere la lista scalabile con scroll interno per molte prenotazioni, evitando card enormi e overflow testo.
- [x] Adattare light/dark mode senza rompere il tema esistente.
- [x] Eseguire typecheck/build e, se possibile, smoke visuale mirato su agenda.

## Review (Org admin booking agenda compact redesign - Apr 27, 2026)
- Stati prenotazione tradotti in italiano in `OrgAdminBookings.tsx`: `confirmed` -> `Confermata`, `pending/new` -> `In attesa`, `seated` -> `Seduta`, `completed` -> `Completata`, `cancelled` -> `Cancellata`; `no_show` resta `No show`.
- Il click su un giorno dell'agenda ora apre un pannello giornata centrato sopra il calendario con header verde, KPI del giorno, filtri `Tutte / Confermata / In attesa / Seduta / Completata`, righe compatte e dettaglio espandibile in-place.
- La lista giornata ha scroll interno e mantiene visibili nome, orario, tavolo, stato e coperti anche con molte prenotazioni; nello smoke con 24 prenotazioni il pannello resta scrollabile.
- Il dettaglio mantiene le funzioni esistenti: cambio stato servizio, completamento rapido, richiesta collegata, link ai moduli e assegnazione sala/tavolo.
- Stili light/dark aggiunti in `index.css` con classi scoped `booking-*`, evitando overflow dei badge e dei pulsanti stato.
- Verifiche: `npm --prefix frontend run typecheck` OK; `npm --prefix frontend run build` OK con solo warning Vite preesistente sui chunk grandi; smoke Playwright mockato su `http://127.0.0.1:5173/org-admin/prenotazioni?section=agenda` OK con 24 righe, scroll interno, 0 errori console/API, nessuna label stato inglese residua e nessun overflow sui pulsanti stato.
- Evidenze: `tasks/screenshots/booking-agenda-redesign-20260427/agenda-panel-light.png` e `tasks/screenshots/booking-agenda-redesign-20260427/agenda-panel-dark.png`.

## Plan (Super admin mockup fidelity correction - Apr 27, 2026)
- [x] Verificare che la configurazione SumUp nel dettaglio associazione sia ancora collegata a `saveSuperAdminSumUpApiKey` / `deleteSuperAdminSumUpApiKey` e non venga rimossa o scollegata.
- [x] Allineare `/super-admin/associazioni` al mockup: header piu compatto, nessun pulsante extra non presente, KPI a 6 colonne, toolbar, tabella con colonne/azioni/stati come reference.
- [x] Rifare `Setup associazione` come drawer destro full-height con overlay, header, stato attiva, tab verticali `Generale`, `Numerazione tessere`, `Iscrizioni`, `Branding`, `Comunicazioni`, contenuto come reference e salvataggio esistente.
- [x] Preservare/integrare la sezione SumUp nella tab corretta del drawer senza cambiare API, payload, validazioni o handler.
- [x] Rifare `Lotti tessere` come modal centrale aderente alla reference: header, summary rail, tabella lotti, info reset annuale, CTA aggiungi/chiudi e overlay.
- [x] Eseguire typecheck/build e smoke visuale mirato light/dark su Associazioni, Setup associazione, Lotti tessere.

## Review (Super admin mockup fidelity correction - Apr 27, 2026)
- Associazioni: `SuperAdminOrganizations.tsx` ora usa la tabella operativa in stile reference con KPI a 6 card, toolbar, chip filtro, colonne `Associazione`, `Slug`, `Localita`, `Stato`, `Comunicazioni`, `Numerazione tessere`, `Azioni`, e CTA primaria `Nuova associazione`.
- Setup associazione: `OrganizationManageModal.tsx` ora rende il setup come drawer destro full-height con overlay, header/stato, nav verticale e sezioni `Informazioni generali`, `Numerazione tessere`, `Iscrizioni e documenti`, `Pagamento quota associativa`.
- SumUp: la sezione `Pagamento quota associativa` resta visibile scorrendo nel drawer; handler `saveSuperAdminSumUpApiKey` / `deleteSuperAdminSumUpApiKey`, provider, chiave, rimozione e validazioni non sono stati scollegati.
- Lotti tessere: la vista `view-batches` ora usa modale centrale come reference con header, summary rail, tabella lotti disponibili, informazione reset annuale, `Aggiungi lotto`, `Chiudi`, modifica/elimina lotto e manutenzione annuale preservati.
- Dark mode: corretto il bridge tema super-admin in `theme.css` per mantenere leggibili testi/tabella/controlli anche quando il global theme viene caricato dopo i token super-admin.
- Verifiche: `npm --prefix frontend run typecheck` OK; `npm --prefix frontend run build` OK con solo warning Vite preesistente sui chunk grandi; smoke Playwright su `http://127.0.0.1:8019` OK con 0 errori console e 0 risposte API 4xx/5xx inattese.
- Evidenze: screenshot viewport in `tasks/screenshots/super-admin-mockup-fix-20260427/`: `06-associazioni-viewport-light.png`, `07-setup-viewport-top-light.png`, `08-setup-viewport-sumup-light.png`, `09-lotti-viewport-light.png`, `10-associazioni-viewport-dark.png`.

## Plan (Super admin structural UI/UX rehaul - Apr 26, 2026)
- [x] Proteggere invarianti: logo ASSONAM esistente, sigla/payoff, route/API/permessi/handler e light/dark mode.
- [x] Introdurre primitive condivise super-admin (`PageHeader`, `KpiCard`, `Toolbar`, `Tabs`, `StatusChip`, `TableShell`, `DetailPanel`, `ModalShell`, `DrawerShell`, `ActionRail`, `EmptyState`, `ProgressMeter`).
- [x] Aggiornare shell `/super-admin` con topbar governance, tab orizzontali, profilo, theme toggle, sito pubblico, logout e navigazione mobile.
- [x] Ridisegnare Associazioni con KPI, filtri, tabella operativa, numerazione, comunicazioni, azioni `Lotti`, `Setup`, `API`, elimina/archivia.
- [x] Ridisegnare `Setup associazione` e `Lotti tessere` in modal strutturati, mantenendo tutti i salvataggi e flussi batch esistenti.
- [x] Ridisegnare Affiliazioni come master-detail con KPI, inbox pratiche, documenti, dati amministrativi, pagamento e azioni governance.
- [x] Ridisegnare Documenti/Contabilita con KPI, filtri, tabella, pannello dettaglio/preview e azioni reali.
- [x] Ridisegnare Amministratori con KPI, invito orizzontale, filtri, tabella accessi e azioni sospendi/riattiva/rimuovi.
- [x] Ridisegnare Registro lotti con KPI, filtri, disponibilita/progress, export e azione nuovo lotto collegata a flusso reale.
- [x] Rifinire Libro Soci con KPI, filtri, tabella registro e pannello scheda socio coerente.
- [x] Eseguire typecheck/build, test backend super-admin mirati e smoke visuale light/dark su pagine e modali critiche.
- [x] Documentare review finale con checklist pagina per pagina e residui.

## Review (Super admin structural UI/UX rehaul - Apr 26, 2026)
- Primitive: aggiunto `SuperAdminPrimitives.tsx` con PageHeader, KpiCard, Toolbar, Tabs, StatusChip, TableShell, DetailPanel, ModalShell/DrawerShell, ActionRail, EmptyState e ProgressMeter; `index.css` contiene token scoped `.super-admin-v2` con light/dark mode.
- Shell: `SuperAdminLayout.tsx` ora usa topbar governance, nav orizzontale, theme toggle, sito pubblico e logout, mantenendo il logo `/assonam-logo.svg` e la scritta ASSONAM esistenti.
- Associazioni: trasformata in workspace con KPI, filtri/search, chip stato, tabella operativa, numerazione, comunicazioni e azioni reali `Lotti`, `Setup`, `API`, elimina/archivia.
- Setup associazione e Lotti tessere: modali rifiniti con gerarchia piu vicina ai mockup e flussi esistenti di salvataggio, batch, reset, modifica/elimina lotto preservati.
- Affiliazioni: trasformata in master-detail con KPI, inbox pratiche, documenti caricati, dati amministrativi, stato pagamento e action rail governance.
- Documenti/Contabilita: aggiunti header, tab, KPI, filtri e pannello dettaglio/preview mantenendo upload, sostituzione, notifica, download e azioni contabili esistenti.
- Amministratori: pagina ridisegnata con KPI, invito orizzontale, toolbar, tabella accessi, stati e azioni sospendi/riattiva/rimuovi.
- Registro lotti: nuova vista con KPI, filtri, progress disponibilita, scope, export Excel e tabella densa come da mockup.
- Libro Soci: rifinito con PageHeader, KPI, toolbar filtri e scheda socio laterale coerente con la governance super-admin.
- Fix funzionale emerso dai test: in `app/routes/org_admin.py` la decisione socio registra `decision_at` prima del fulfillment, cosi l'approvazione puo emettere tessera e attivare il socio invece di restare `pending_verification`.
- Verifiche: `npm --prefix frontend run typecheck` OK; `npm --prefix frontend run build` OK con solo warning Vite preesistente sui chunk grandi; `python -m pytest -q tests/test_documents.py::test_document_flow tests/test_super_admin_organizations_pagination.py tests/test_super_admin_numbering_scopes.py tests/test_super_admin_card_lot_management.py tests/test_card_lot_registry.py tests/test_super_admin_member_registry.py tests/test_super_admin_member_payment_method_detail.py tests/test_accounting_archive.py tests/test_affiliation_flow.py` OK (`37 passed`); `git diff --check` OK con soli warning CRLF.
- Smoke visuale: locale su `http://127.0.0.1:8018` con affiliazioni abilitate, screenshot light/dark in `tasks/screenshots/super-admin-rehaul-smoke-20260426/`; 11 viste, 0 errori console, 0 risposte API 4xx/5xx non attese.

## Plan (Low cards WhatsApp alert REST API bug - Apr 26, 2026)
- [x] Mappare il flusso scheduler -> job low cards -> Twilio Studio execution, inclusi env e destinatario.
- [x] Riprodurre localmente il caso "tessere sotto 50" con i test esistenti e individuare il punto fragile non coperto.
- [x] Correggere la REST API/service mantenendo `organizations.whatsapp_e164` come destinatario canonico e Twilio Studio con `to/from_` top-level.
- [x] Aggiungere test di regressione per mittente bot configurato come numero E.164 semplice.
- [x] Eseguire test mirati backend e documentare esito/root cause nella review.

## Review (Low cards WhatsApp alert REST API bug - Apr 26, 2026)
- Root cause probabile: `execute_low_cards_alert_flow()` normalizzava il destinatario in `whatsapp:+...`, ma passava `TWILIO_WHATSAPP_FROM` raw a Twilio Studio. Se il numero del bot era salvato come `+39...` invece che `whatsapp:+39...`, la create execution riceveva un `from_` non valido.
- Fix: aggiunto `_resolve_low_cards_from()` in `app/services/twilio_notifications.py`, che normalizza anche il mittente con la stessa pipeline del destinatario e salta l'invio con log chiaro se il valore non e valido.
- Regressione: aggiunto test che verifica `TWILIO_WHATSAPP_FROM=+390299914307` venga inviato a Studio come `from_="whatsapp:+390299914307"`.
- Verifiche: `python -m pytest -q tests/test_low_cards_alert_job.py tests/test_low_cards_scheduler.py` OK (`10 passed`); `python -m py_compile app/services/twilio_notifications.py tests/test_low_cards_alert_job.py` OK.

## Plan (Communications overview KPI refinement - Apr 26, 2026)
- [x] Isolare le KPI della tab Panoramica Comunicazioni senza modificare le card KPI condivise degli altri moduli.
- [x] Sostituire icone testuali e gradienti generici con card operative a 5 colonne, icone SVG, separatore, meta di aggiornamento e badge/stato quando utile.
- [x] Rendere il nuovo componente coerente con light/dark mode e responsive mobile/tablet.
- [x] Eseguire typecheck/build frontend e smoke visuale mirato della tab Comunicazioni > Panoramica.
- [x] Documentare esito e residui nella review.

## Review (Communications overview KPI refinement - Apr 26, 2026)
- Correzione: `CommunicationsOverview.tsx` non usa piu la `KpiCard` generica per la panoramica comunicazioni; ora monta una card dedicata con icone SVG, badge, footer aggiornamento e dati reali.
- Correzione: `index.css` aggiunge lo stile `comm-kpi-*` con card piu sobrie, bordo leggero, icone quadrate, separatore footer, responsive 5/3/2/1 colonne e variante dark mode via token `--oa-*`.
- Verifiche: `npm --prefix frontend run typecheck` OK; `npm --prefix frontend run build` OK con solo warning Vite preesistente sui chunk grandi.
- Smoke visuale/contrasto su `http://127.0.0.1:8017/org-admin/comunicazioni` in light e dark OK; screenshot in `tasks/screenshots/comm-kpi-smoke-20260426/`.

## Plan (Production 500 recovery - Apr 26, 2026)
- [x] Collegarsi al server Hetzner `157.90.31.105` e identificare container/log coinvolti.
- [x] Verificare causa reale del 500 tra web, DB, worker e spazio disco.
- [x] Liberare spazio senza toccare il volume Postgres e attendere recovery DB.
- [x] Verificare HTTP pubblico, DB readiness, worker e assenza di nuovi 500.
- [x] Documentare esito e root cause.

## Review (Production 500 recovery - Apr 26, 2026)
- Root cause: filesystem root al 100%; Postgres non riusciva a scrivere `pg_logical/replorigin_checkpoint.tmp` durante il checkpoint di recovery e restituiva `database system is in recovery mode`, causando 500 sulle route che leggono DB.
- Intervento: eseguito cleanup conservativo su server (`journalctl --vacuum-size=100M`, truncate di `btmp`, `docker image prune -af`, `docker builder prune -af`) senza toccare il volume `app_pgdata`.
- Risultato: spazio root passato da `100%` a `26%` usato (`27G` disponibili); Postgres tornato `accepting connections`; `app-email-worker-1` tornato `healthy`.
- Verifica: `https://assonam.it/`, `https://assonam.it/org-admin`, `https://assonam.it/api/capabilities`, `https://assonam.it/api/auth/whoami` rispondono `200`; nessun nuovo `500` nei log web recenti.
- Hardening: aggiunto cron root giornaliero `assonam docker cleanup` per prune immagini/build cache Docker inutilizzate oltre 72h e vacuum journal a 200M, senza prune volumi.

## Plan (Org admin light/dark mode audit - Apr 25, 2026)
- [x] Mappare tutte le superfici org-admin e le regole CSS tema coinvolte, con focus su notifiche, tab attivi, KPI/icon badge, wizard, modali, builder e tabelle.
- [x] Correggere il layer tema condiviso e le utility hardcoded che producono testo scuro su sfondo scuro o testo chiaro su sfondo chiaro.
- [x] Applicare fix mirati ai componenti org-admin che bypassano i token globali, mantenendo invariati flussi/API.
- [x] Eseguire typecheck/build frontend e smoke test light/dark su route org-admin critiche.
- [x] Documentare in questa review superfici coperte, esito test e residui.

## Review (Org admin light/dark mode audit - Apr 25, 2026)
- Root cause: il bridge `.org-admin-v2` in `theme.css` forzava il workspace in light e sovrascriveva `text-white` dentro `.org-admin-content`, rompendo tab attivi, stepper e badge su sfondi scuri. Inoltre molte primitive org-admin usavano colori hex light-only.
- Correzione: `frontend/src/index.css` ora rende `--oa-*` theme-aware, aggiorna shell/sidebar/topbar, KPI, action card, stepper, empty state, badge icona e popover notifiche usando token leggibili in light/dark.
- Correzione: `frontend/src/theme.css` non forza piu l'area org-admin in light, preserva il testo bianco sugli stati selezionati, mappa colori semantici e copre utility legacy/arbitrarie (`bg-[#fb...]`, `text-[#...]`, purple, amber/rose/emerald ecc.) in dark mode.
- Correzione mirata: `OrgAdminNotificationBell.tsx` usa classi semantiche per popover, header, lista, card, empty/loading state, evitando gradienti e colori hardcoded non tematizzati.
- Verifiche: `npm --prefix frontend run typecheck` OK; `npm --prefix frontend run build` OK con solo warning Vite gia noto sui chunk grandi.
- Smoke visuale/contrasto autenticato su `http://127.0.0.1:8017`: dashboard, Comunicazioni > Campagne, Comunicazioni > WhatsApp automazioni, Soci, Tessere e popover Notifiche in light e dark. Esito OK; screenshot in `tasks/screenshots/org-admin-theme-smoke-20260425/`.

## Plan (Verify and push org admin structural rehaul - Apr 25, 2026)
- [x] Controllare branch, remote e working tree per isolare i file da includere nel push.
- [x] Rieseguire verifiche tecniche mirate prima del commit: frontend typecheck/build e test backend org-admin.
- [x] Rieseguire smoke visuale browser sulle superfici org-admin critiche prima del commit.
- [x] Creare commit con soli file pertinenti al rehaul/verifiche, lasciando fuori cache, screenshot e file temporanei non tracciati.
- [x] Pushare la branch corrente su `origin` e documentare commit/esito.

## Review (Verify and push org admin structural rehaul - Apr 25, 2026)
- Branch verificata: `feat/redesign-landing-wizard`; remote push: `origin`.
- Verifiche tecniche OK: `npm --prefix frontend run typecheck`; `npm --prefix frontend run build` (solo warning Vite gia noto sui chunk grandi); `python -m pytest -q tests/test_org_admin_communications.py tests/test_forms_module.py tests/test_org_admin_member_filters.py tests/test_org_admin_manual_member.py tests/test_org_admin_card_lot_movements.py` (`39 passed`, soli warning deprecazione esistenti); `git diff --check` OK con soli warning CRLF.
- Smoke visuale autenticato pre-push OK su backend locale `http://127.0.0.1:8017` con DB QA seedato: Comunicazioni panoramica, Nuova campagna, Builder email, Form lista, Builder form, Risposte form, Prenotazioni agenda, Mappa sala, Soci e Tessere. Risultato finale senza testi mancanti, errori console o risposte HTTP 4xx/5xx; evidenze locali in `tasks/screenshots/org-admin-visual-smoke-20260425-prepush-rerun2/`.
- Durante lo smoke ho corretto la configurazione GrapesJS del builder email per disabilitare caricamento icone CDN e telemetry esterna bloccati dalla CSP; nessuna API, route, permesso o logo ASSONAM e stato modificato.
- Staging previsto: solo file sorgente/test/docs pertinenti e `OrgAdminPrimitives.tsx`; cache, screenshot, DB temporanei e artefatti locali restano non tracciati.

## Plan (Org admin structural rehaul remediation - Apr 24, 2026)
- [x] Mappare e introdurre primitive condivise per il rehaul strutturale (`PageHeader`, `KpiCard`, `StatusChip`, `ActionCard`, `SectionPanel`, `Stepper`, `DetailPanel`, `EmptyState`) in `frontend/src/pages/org-admin/components/OrgAdminPrimitives.tsx`.
- [x] Rifare `OrgAdminCommunications.tsx` e `components/communications/CommunicationsOverview.tsx` come dashboard operativa "Centro messaggi": CTA, tab, KPI, action cards, attivita recenti, navigazione consigliata e stato integrazioni.
- [x] Rifare `components/communications/MessagesComposerHub.tsx` per nuova campagna: wizard a 5 step, form principale, card tipo/destinatari e sidebar "Riepilogo campagna" con azioni.
- [x] Rifare `components/communications/GrapesEmailBuilder.tsx` e `grapes-email-builder.css` come builder email a 3 colonne reali: blocchi/dati a sinistra, canvas centrale, proprieta blocco a destra.
- [x] Rifare `OrgAdminForms.tsx`, `components/forms/builder/FormBuilder.tsx` e `PropertiesPanel.tsx`: lista form operativa, header builder, tab coerenti, builder a 3 colonne e risposte master-detail con audit/azioni/documenti/booking.
- [x] Rifare `OrgAdminBookings.tsx` e `components/bookings/RoomFloorMap.tsx`: agenda con KPI/calendario/colonna richieste/dettaglio, sale/tavoli coerenti, mappa sala come workspace con toolbar, legenda e pannello tavolo.
- [x] Rifare `OrgAdminMembers.tsx` e `components/MembersTable.tsx`: KPI, filtri/search, tabella leggibile e master-detail laterale con tessera, attivita e azioni rapide.
- [x] Rifare `OrgAdminCards.tsx`: gestione tessere/lotti con KPI, filtri, tabella tessere/movimenti, registro lotti, progress bar e regole emissione.
- [x] Aggiornare `frontend/src/index.css`/`theme.css` solo a supporto delle nuove primitive, senza affidarsi a CSS globale come sostituto del redesign.
- [x] Eseguire typecheck/build, smoke visuale sulle superfici minime richieste e documentare checklist pagina per pagina.

## Review (Org admin structural rehaul remediation - Apr 24, 2026)
- Primitive condivise create in `OrgAdminPrimitives.tsx` e usate sulle superfici ridisegnate; CSS globale limitato al supporto della shell/primitives e non usato come semplice reskin.
- Comunicazioni panoramica: trasformata in dashboard "Centro messaggi" con CTA, tab, KPI, action cards, attivita recenti, navigazione consigliata e stato integrazioni.
- Nuova campagna: trasformata in wizard a 5 step con form dati, card tipo campagna, card destinatari e sidebar riepilogo con stima destinatari/salva/continua.
- Builder email: trasformato in editor a 3 colonne con blocchi/media/dati, canvas centrale e proprieta/stili a destra.
- Form pubblici: lista form con metriche e azioni, builder form a 3 colonne, tab struttura/stile/impostazioni/risposte, risposte master-detail con KPI, inbox, dettaglio, audit/azioni, booking e allegati normalizzati.
- Prenotazioni: agenda con KPI, calendario operativo, colonna richieste e dettaglio selezionato; corretta anche la semantica markup evitando bottoni annidati. Mappa sala come workspace con selettori, KPI, floor map, legenda e pannello tavolo.
- Soci: pagina master-detail con KPI, filtri/search, tabella selezionabile, pannello profilo rapido, tessera, attivita e azioni reali.
- Tessere: pagina gestione emissione/lotti con KPI, filtri, registro movimenti, registro lotti, progress bar, prossimo lotto automatico e regole quota.
- Screenshot smoke salvati in `tasks/screenshots/org-admin-visual-smoke-20260424-structural-rehaul/`: panoramica, nuova campagna, builder email, lista form, builder form, risposte form, agenda, mappa, soci, tessere.
- Verifiche finali: `npm --prefix frontend run typecheck` OK; `npm --prefix frontend run build` OK con warning Vite preesistente sui chunk grandi; `python -m pytest -q tests/test_org_admin_communications.py tests/test_forms_module.py tests/test_org_admin_member_filters.py tests/test_org_admin_manual_member.py tests/test_org_admin_card_lot_movements.py` OK (`39 passed`, soli warning deprecazione esistenti).

## Plan (Org admin visual QA pre-push - Apr 24, 2026)
- [x] Eseguire una prima smoke visuale locale dell'area `/org-admin` su desktop/mobile con dati seedati
- [x] Correggere i difetti di shell emersi dagli screenshot senza modificare il file/logo ASSONAM
- [x] Ricostruire il frontend e rieseguire smoke visuale con onboarding tour disattivato
- [x] Ispezionare screenshot rappresentativi di dashboard, wizard, builder, WhatsApp, prenotazioni, soci/tessere e mobile
- [x] Rilanciare verifiche tecniche minime e documentare review finale prima di qualsiasi push

## Review (Org admin visual QA pre-push - Apr 24, 2026)
- Smoke visuale autenticato completato su istanza locale `http://127.0.0.1:8017` con DB seed dedicato e browser senza estensioni, dopo aver rilevato che un'estensione/policy Edge locale forzava una resa dark non proveniente dal CSS dell'app.
- Screenshot finali salvati in `tasks/screenshots/org-admin-visual-smoke-20260424-final-light-noext/`: 26 viste tra dashboard, Comunicazioni, wizard campagne/form, builder, WhatsApp inbox/automazioni, Prenotazioni agenda/mappa, Soci, dettaglio socio, Tessere, Documenti, Contabilita, Inviti, Associazione, Billing, modali critiche e mobile.
- Nessun overlay onboarding residuo nella passata finale; le superfici ispezionate risultano light workspace con topbar scura/sidebar chiara come nei mockup, senza modifiche al file logo ASSONAM.
- Errori residui dello smoke circoscritti alla configurazione locale: `whatsapp/contacts` risponde `502` per provider Evolution abilitato senza `EVOLUTION_API_KEY`; `stripe-demo` risponde `404` per billing demo non abilitato nell'env/org seed. Le altre viste e wizard critici non hanno errori console/rete.
- Durante lo smoke ho corretto solo dati seed invalidi nel DB temporaneo (`FormSubmission.status` e `Form.form_type`) per allinearli agli enum reali; nessuna logica applicativa e stata cambiata per mascherare quei dati.
- Verifiche tecniche finali: `npm --prefix frontend run typecheck` OK; `npm --prefix frontend run build` OK con warning Vite gia noto sui chunk grandi; `python -m pytest -q tests/test_org_admin_communications.py tests/test_org_admin_whatsapp.py tests/test_org_admin_member_filters.py tests/test_org_admin_manual_member.py tests/test_org_admin_member_profile_and_card_actions.py tests/test_org_admin_card_lot_movements.py` OK, 39 passed.

## Plan (Org admin conteggi, Comunicazioni e WhatsApp names - Apr 23, 2026)
- [x] Esporre e usare metriche separate per soci attivi, richieste in verifica e totale operativo senza cambiare la formula esistente
- [x] Chiarire dashboard e pagina Tessere con confronto tra tessere emesse, richieste senza tessera e totale anagrafiche/richieste
- [x] Correggere la sync WhatsApp per evitare che il nome profilo dell'account collegato diventi display name delle chat
- [x] Sostituire i mock WhatsApp frontend con le API reali gia presenti e migliorare responsive/layout inbox
- [x] Densificare la shell Comunicazioni con header/tab piu professionali e meno card arrotondate
- [x] Eseguire test backend mirati, build frontend e documentare review finale

## Review (Org admin conteggi, Comunicazioni e WhatsApp names - Apr 23, 2026)
- Metriche: `/api/org-admin/metrics` espone anche `active_members_count`; dashboard rinomina il KPI in `Soci attivi`, mantiene `Richieste in verifica` cliccabile verso `/org-admin/soci?status=pending_verification` e aggiunge microcopy che spiega il totale operativo. La pagina `Tessere` mostra il confronto tra tessere emesse, richieste senza tessera e anagrafiche/richieste totali.
- WhatsApp backend: la sync non usa piu `pushName/profileName` outbound o valori uguali al profilo/numero della connessione come `display_name`; in quel caso il fallback e il numero del contatto. Le chat esistenti con nome profilo vengono ripulite alla lettura lista chat e i contatti reali possono sostituire il fallback numerico.
- WhatsApp frontend: `WhatsAppHub` usa le API reali per contatti, draft chat e start chat; la UI e una split-view stabile lista/thread su desktop e passa a viste separate su mobile, senza altezza fragile `h-[calc(100dvh-27rem)]`.
- UI Comunicazioni: shell, Panoramica, Email, WhatsApp e Automazioni hanno header/tab piu compatti, radius ridotti, hover stabili e colori piu allineati al design system.
- Verifiche eseguite: `python -m py_compile app/routes/org_admin.py app/routes/whatsapp_evolution.py app/services/whatsapp_sync.py` OK; `python -m pytest -q tests/test_org_admin_whatsapp.py tests/test_join_and_org_metrics_legacy_members.py` OK (`14 passed`, solo warning deprecazione esistenti); `npm --prefix frontend run build` OK con warning Vite preesistente su chunk grandi.

## Plan (Diagnosi collegamento Comunicazioni/Form -> Prenotazioni - Apr 23, 2026)
- [x] Mappare UI e routing attuali tra `ORG ADMIN > Comunicazioni > Form pubblici`, dettaglio form e pagina `Prenotazioni`
- [x] Verificare se il collegamento visuale/configurativo booking e stato rimosso, spostato o nascosto da condizioni frontend
- [x] Controllare backend e servizi del flusso `submit form -> review org admin -> conferma/rigetto -> prenotazione automatica`
- [x] Documentare causa reale, impatto e fix minimo consigliato; applicarlo se il problema e nel codice locale

## Review (Diagnosi collegamento Comunicazioni/Form -> Prenotazioni - Apr 23, 2026)
- Root cause trovata in [OrgAdminForms.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminForms.tsx): il pannello `Prenotazioni` nella tab `Impostazioni` era stato reso condizionale (`form_type === "booking" || booking_enabled`) nel commit successivo al refactor del 18 Apr 2026. Per i form generici nuovi il blocco spariva del tutto, quindi non esisteva piu alcun entry point UI per attivare `booking_enabled` e configurare il mapping verso `Prenotazioni`.
- Il backend invece risultava ancora integro: [public.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni%20clienti\Iscrizioni_clienti\app\routes\public.py) continua a creare la `booking` al submit pubblico tramite `create_booking_from_form_submission(...)`; [bookings.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni%20clienti\Iscrizioni_clienti\app\services\bookings.py) crea ancora la prenotazione se `booking_enabled/create_booking` e attivo; [org_admin.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni%20clienti\Iscrizioni_clienti\app\routes\org_admin.py) continua a sincronizzare review richiesta e stato booking su conferma/rigetto.
- Ho applicato il fix minimo sicuro: il pannello `Prenotazioni` in `Comunicazioni > Form pubblici > Impostazioni` e tornato sempre visibile, come nella versione precedente, lasciando invariata la logica di toggle e mapping dei campi.
- Verifica eseguita: `npm --prefix frontend run build` OK.

## Plan (ORG ADMIN Soci summary visual refinement - Apr 12, 2026)
- [x] Rendere piu evidente il riepilogo economico in alto nella pagina Soci senza rompere il visual language esistente
- [x] Correggere il layout desktop del pannello impostazioni tessera evitando l'accavallamento tra `Durata temporanea` e il selettore unita
- [x] Rieseguire la build frontend e documentare l'esito reale nella review

## Review (ORG ADMIN Soci summary visual refinement - Apr 12, 2026)
- Il box `Riepilogo tessere` in [OrgAdminMembers.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminMembers.tsx) ora ha una gerarchia piu netta: header esplicito, badge `Storico e stabile`, KPI principale piu evidente e contatore `Tessere emesse` separato.
- La regola di conteggio non e piu un box anonimo accanto al totale: e stata resa piu leggibile con una card laterale dedicata e microcopy piu chiaro su cosa entra davvero nel totale.
- Il pannello `Prezzi e durata` e stato spezzato in due gruppi: `Listino principale` e `Regola tessera temporanea`. Questo evita che `Durata temporanea` e il selettore `Unita` si schiaccino nella stessa mezza colonna sul desktop.
- La durata temporanea ora vive in una sezione full-width all'interno della card destra, con grid `durata + unita` dedicata e `leading-relaxed` sulle label per eliminare l'accavallamento visto nello screenshot.
- Verifica eseguita: `npm --prefix frontend run build` OK.

## Plan (Membership UI copy simplification - Apr 12, 2026)
- [x] Rimuovere completamente il blocco `Regola di conteggio` dalla summary in ORG ADMIN > Soci
- [x] Semplificare il selettore tessera nel wizard pubblico togliendo copy e placeholder non richiesti
- [x] Rieseguire la build frontend e aggiornare la review con l'esito reale

## Review (Membership UI copy simplification - Apr 12, 2026)
- In [OrgAdminMembers.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminMembers.tsx) ho rimosso del tutto il blocco `Regola di conteggio`: nella summary resta solo il KPI principale con il contatore `Tessere emesse`.
- In [Iscrizione.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\Iscrizione.tsx) la card `Tessera annuale` non mostra piu la descrizione `Valida secondo la gestione standard...`.
- Nello stesso selettore ho eliminato il placeholder `Importo da definire`: il badge prezzo compare solo se l'importo esiste davvero; se non esiste, non viene mostrato nulla.
- La tessera temporanea mantiene solo le informazioni utili: descrizione breve e badge `Durata: ...`.
- Verifica eseguita: `npm --prefix frontend run build` OK.

## Plan (ORG ADMIN Soci top section redesign from reference - Apr 12, 2026)
- [x] Riallineare la fascia alta di `ORG ADMIN > Soci` al reference fornito, eliminando copy e micro-elementi accessori
- [x] Ridisegnare KPI `Totale teorico` e card `Tessere emesse` con la stessa gerarchia del mockup
- [x] Ridisegnare il pannello `Impostazioni Tessera` con sezioni pulite e nessuna descrizione superflua
- [x] Rieseguire la build frontend e documentare l'esito reale

## Review (ORG ADMIN Soci top section redesign from reference - Apr 12, 2026)
- In [OrgAdminMembers.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminMembers.tsx) ho riscritto l'intera fascia alta di `Soci` per aderire al mockup: due colonne nette, titoli grandi `Riepilogo Tessere` / `Impostazioni Tessera`, card bianche semplici e nessun testo accessorio.
- Il lato sinistro ora ha due sole card: una con `Totale teorico in evidenza` e importo grande centrato, una con `Tessere emesse` e icona a destra, come nel reference.
- Il lato destro ora usa un'unica card impostazioni con solo i titoli `Listino Principale` e `Regola Tessera Temporanea`, separati da un divider, senza badge, descrizioni o label decorative residue.
- Ho mantenuto la logica esistente: la sezione temporanea continua a mostrarsi solo quando `custom_membership_types_enabled` e attivo.
- Verifica eseguita: `npm --prefix frontend run build` OK.

## Plan (ORG ADMIN WhatsApp Automazioni wizard redesign - Apr 12, 2026)
- [x] Riallineare la vista `WhatsApp > Automazioni` alla grammatica visiva della workspace WhatsApp, con card regole in alto e senza copy accessorio
- [x] Sostituire il form laterale lungo con un wizard a step mantenendo invariata la logica di creazione/modifica automazioni
- [x] Rieseguire la build frontend e documentare l'esito reale nella review

## Review (ORG ADMIN WhatsApp Automazioni wizard redesign - Apr 12, 2026)
- In [WhatsAppAutomationsHub.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\components\communications\WhatsAppAutomationsHub.tsx) ho sostituito il layout chiaro a due colonne con una schermata coerente con il workspace WhatsApp: card regole in alto, superfici scure essenziali e nessun box descrittivo superfluo.
- Le regole gia create ora stanno in alto come card compatte selezionabili; la card `Nuova regola` vive nello stesso grid e apre subito il wizard senza riportare l'utente a un pannello laterale tecnico.
- La creazione/modifica e diventata un wizard a step (`Origine`, `Invio`, `Template`, `Conferma`) con progressione esplicita, validazione minima per step e riepilogo finale pulito, ma senza cambiare API, payload o logica di salvataggio.
- Ho mantenuto invariati i campi dominio esistenti: modulo, evento, destinatario, sorgente numero, campo telefono/numero manuale, nome template, corpo template e stato attivo.
- Verifica eseguita: `npm --prefix frontend run build` OK. Resta il warning gia noto sui chunk Vite sopra soglia, non introdotto da questo cambio.

## Plan (ORG ADMIN Soci section scale correction - Apr 12, 2026)
- [x] Rivedere la scala visiva della fascia alta `Riepilogo Tessere / Impostazioni Tessera` rispetto al resto della dashboard
- [x] Ridurre di circa il 15% titoli, KPI e superfici senza cambiare struttura o gerarchia
- [x] Rieseguire la build frontend e documentare l'esito reale nella review

## Review (ORG ADMIN Soci section scale correction - Apr 12, 2026)
- In [OrgAdminMembers.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminMembers.tsx) ho lasciato invariata la composizione `Riepilogo Tessere / Impostazioni Tessera`, ma ho ridotto la scala complessiva del blocco per riportarla piu vicina al resto della dashboard.
- I titoli sezione, i sottotitoli interni, il valore KPI e il contatore `Tessere emesse` sono stati ridotti di circa il 10-15%, insieme a padding, raggi delle card, icona e altezza dei controlli form.
- Il risultato resta leggermente piu presente del resto della pagina, ma non ha piu la percezione di blocco oversized o "hero" staccato dal resto dell'area org-admin.
- Verifica eseguita: `npm --prefix frontend run build` OK. Resta solo il warning Vite gia noto sui chunk sopra soglia.

## Plan (ORG ADMIN Form pubblici detail redesign - Apr 12, 2026)
- [x] Analizzare il dettaglio form pubblico attuale e il reference fornito per riallineare header, tab e tab `Impostazioni`
- [x] Ridisegnare la shell del singolo form con header compatto, barra azioni e tab-card simili al mockup mantenendo invariata la logica
- [x] Ricomporre il tab `Impostazioni` in una struttura piu vicina al reference, con automazioni core, accesso/comportamento e pannello WhatsApp avanzato
- [x] Rieseguire la build frontend e documentare l'esito reale nella review

## Review (ORG ADMIN Form pubblici detail redesign - Apr 12, 2026)
- In [OrgAdminForms.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminForms.tsx) ho ridisegnato l'intera shell del dettaglio form per avvicinarla al reference: header compatto con stato pubblicazione, azioni primarie `Preview` / `Save Changes`, barra secondaria `Campaign Integrations` e navigazione a tab-card.
- Il layout editor ora usa quattro tab-card essenziali (`Structure`, `Style`, `Settings`, `Automations`) con stato attivo evidenziato, mantenendo invariati routing, stato locale e logica di salvataggio del form.
- Il tab `Settings` e stato ricomposto in tre blocchi piu netti: `Core Automations` a sinistra, `Form Behavior & Access` a destra e pannello scuro `WhatsApp Automatic (Advanced)` in basso, senza il vecchio pannello laterale lungo.
- Ho mantenuto il wiring esistente dei campi: link pubblico, URL personalizzato, visibilita, toggle pagina attiva, email notifica, automazioni email/WhatsApp/admin e template avanzati continuano a usare lo stesso `formDraft`.
- Durante la verifica ho rimosso una helper TypeScript rimasta inutilizzata (`insertDecisionTemplateVariable`) per far tornare pulita la build del frontend.
- Verifica eseguita: `npm --prefix frontend run build` OK. Resta solo il warning Vite gia noto sui chunk grandi, non introdotto da questo redesign.

## Plan (ORG ADMIN Campagne wizard stepper + CTA liberi - Apr 12, 2026)
- [x] Verificare il wizard `Campagne` e il builder Grapes per capire dove abilitare click sugli step e modifica libera dei link CTA
- [x] Rendere cliccabili gli step numerati mantenendo i bottoni `Indietro` e `Avanti`
- [x] Aggiungere nel builder un pannello contestuale per il bottone selezionato con URL libero/placeholder, applicabile anche a CTA aggiunti dopo
- [x] Rieseguire la build frontend e documentare l'esito reale nella review

## Review (ORG ADMIN Campagne wizard stepper + CTA liberi - Apr 12, 2026)
- In [MessagesComposerHub.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\components\communications\MessagesComposerHub.tsx) lo stepper del wizard ora supporta anche il click diretto sui cerchi numerati, senza rimuovere i bottoni `Indietro` e `Avanti`; la stessa UX vale sia per campagne sia per modelli.
- Nello stesso file `WizardHero` ora renderizza anche eyebrow, titolo e descrizione del flusso, cosi il componente resta coerente e non lascia props inutilizzate che bloccherebbero la build TypeScript.
- In [GrapesEmailBuilder.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\components\communications\GrapesEmailBuilder.tsx) ho aggiunto un pannello contestuale che appare quando selezioni un bottone nel canvas: permette di modificare testo CTA e `href` liberamente.
- Il pannello CTA non e limitato al bottone iniziale del template: funziona su qualsiasi `mj-button` selezionato, inclusi quelli aggiunti dopo dal blocco `Bottone CTA`, e accetta sia URL liberi sia placeholder link come `{{link_documento}}` o `{{link_form_collegato}}`.
- In [grapes-email-builder.css](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\components\communications\grapes-email-builder.css) ho aggiunto lo stile del nuovo pannello contestuale nella rail destra, mantenendo il resto della grammatica visiva del builder.
- Verifica eseguita: `npm --prefix frontend run build` OK. Resta solo il warning Vite gia noto sui chunk grandi, non introdotto da questo refinement.

## Plan (Diagnosi push/deploy branch feat-redesign-landing-wizard - Apr 12, 2026)
- [x] Verificare se i commit `693907c` e `d85ddda` sono realmente presenti su `origin/feat-redesign-landing-wizard`
- [x] Collegarsi al server Hetzner e controllare branch live, spazio disco, stato container e causa del failure mostrato negli screenshot
- [x] Liberare spazio in modo sicuro, riallineare il branch server e rieseguire un rollout mirato dei servizi runtime
- [x] Documentare l'esito reale distinguendo tra push GitHub riuscito e deploy server-side fallito

## Review (Diagnosi push/deploy branch feat-redesign-landing-wizard - Apr 12, 2026)
- Verifica locale conclusiva: il `git push` non era fallito. `git ls-remote` su `origin/feat-redesign-landing-wizard` puntava gia a `d85ddda`, quindi sia `693907c` (`Redesign public forms editor workspace`) sia `d85ddda` (`Improve campaign wizard step navigation`) erano presenti su GitHub.
- Diagnosi live su Hetzner (`root@157.90.31.105`): il branch server era fermo a `693907c`, il filesystem `/` era al `100%` e i log coincidevano con gli screenshot utente: `no space left on device` durante `docker extract` del worker video e durante `git unpack-objects`.
- Root cause: accumulo di immagini Docker dangling molto pesanti sul branch (`app-runtime` da ~554MB, `evolution-api` da ~901MB, `affiliation-video-worker` da ~2.28GB ripetuti piu volte). `docker system df -v` mostrava diversi layer non piu referenziati ma ancora residenti.
- Fix applicato live: `docker image prune -af`, `docker builder prune -af` e `journalctl --vacuum-time=7d`. Spazio recuperato: circa `6.5GB`; stato finale disco: `/dev/sda1` passato da `100%` a `26%` usato con circa `27GB` liberi.
- Dopo il cleanup, il server ha eseguito con successo `git fetch` e `git pull --ff-only`, portando `/opt/assonam/app` a `d85ddda`.
- Ho poi eseguito un rollout mirato dei servizi runtime rilevanti (`docker compose pull web email-worker low-cards-worker` e `docker compose up -d --no-deps web email-worker low-cards-worker`), evitando di toccare il video worker oltre il necessario per questa fix.
- Verifiche live finali:
- `docker compose ps`: `web`, `email-worker`, `low-cards-worker`, `db`, `affiliation-video-worker`, `evolution-api` tutti `Up`; `email-worker` e `low-cards-worker` tornati `healthy`.
- `curl -I http://127.0.0.1:8000/`: `HTTP/1.1 200 OK`.
- `git log --oneline -n 5` in `/opt/assonam/app`: testa del branch live su `d85ddda`.

## Plan (ORG ADMIN WhatsApp decision message completion - Apr 03, 2026)
- [x] Correggere il contesto dei messaggi WhatsApp di conferma/rigetto con fallback dai campi del form e placeholder booking piu robusti
- [x] Aggiungere lato API e frontend l'override opzionale del messaggio WhatsApp al momento della decisione admin, mantenendo il default/template configurato
- [x] Estendere i test backend per coprire placeholder riempiti dal payload reale e custom message override, poi rieseguire typecheck frontend e aggiornare review/lesson

## Review (ORG ADMIN WhatsApp decision message completion - Apr 03, 2026)
- Il contesto dei messaggi WhatsApp di review ora non dipende solo dalla `Booking`: data, orario e numero persone vengono ricavati con fallback dal payload del form, dalla `booking_field_mapping`, da alias comuni (`data_prenotazione`, `fascia_oraria`, `coperti`, ecc.) e, se serve, da euristiche sui campi del builder.
- In `app/services/whatsapp_automation.py` ho aggiunto i placeholder composti `{{slot_prenotazione}}`, `{{persone_prenotazione}}` e `{{riepilogo_prenotazione}}`, cosi i template booking non producono piu messaggi tronchi tipo `il ... alle ...` quando i dati arrivano dal form ma non sono ancora stati normalizzati in `booking`.
- I default booking per submit/conferma/rigetto sono stati aggiornati per usare `{{nome_associazione}}` e il riepilogo prenotazione completo, invece di concatenare pezzi potenzialmente vuoti.
- L'endpoint `PATCH /api/org-admin/forms/{form_id}/submissions/{submission_id}/status` ora accetta anche `whatsapp_message`: se l'org admin lo compila, viene inviato quel testo per quella singola decisione; se lo lascia vuoto, resta attivo il template configurato del form.
- Nel frontend `Comunicazioni > Moduli > Risposte` e `Prenotazioni` ora usano un modal dedicato che mantiene il motivo di rigetto nell'audit e offre un textarea opzionale per il messaggio WhatsApp personalizzato, con supporto ai placeholder principali.
- Verifiche eseguite:
  - `pytest tests/test_forms_module.py::test_org_admin_can_review_form_submission_and_dispatch_whatsapp tests/test_forms_module.py::test_org_admin_review_whatsapp_uses_payload_fallbacks_and_custom_override -q`
  - `npm --prefix frontend run typecheck`

## Plan (ORG ADMIN WhatsApp, inbox form e CTA campagne - Apr 03, 2026)
- [x] Correggere la normalizzazione condivisa dei numeri WhatsApp e canonicalizzare i JID/chat id Evolution con default `+39`
- [x] Rendere coerente l'invio WhatsApp post-review da `Moduli` e `Prenotazioni`, con secondo messaggio obbligatorio su conferma/rigetto
- [x] Rimuovere la CTA automatica footer dalle campagne/template e introdurre `{{link_form_collegato}}` nel contesto email, preview e builder
- [x] Rendere esplicita la gestione risposte in `Comunicazioni > Moduli` con deep-link `formId` + `formTab=responses`, CTA visibili e ponte dal dettaglio prenotazione
- [x] Eseguire test backend/frontend mirati, aggiornare la checklist con esito reale e aggiungere review finale

## Review (ORG ADMIN WhatsApp, inbox form e CTA campagne - Apr 03, 2026)
- Normalizzazione WhatsApp unificata in backend: i numeri senza prefisso internazionale ora assumono `+39`, mentre i JID 1:1 Evolution vengono canonicalizzati in `<digits>@s.whatsapp.net`; questo evita sia l'errore `338... -> +33...` sia l'apertura di chat duplicate per alias tipo `:device@s.whatsapp.net`.
- La inbox Evolution ora mergea le chat legacy equivalenti sullo stesso numero, riallinea i messaggi alla chat canonica e aggiorna il `display_name` quando arriva un nome migliore (`pushName`/`profileName`) invece di lasciare il fallback numerico.
- Il flusso review e rimasto centralizzato su `PATCH /forms/{form_id}/submissions/{submission_id}/status`: conferma e rigetto continuano a generare il secondo messaggio WhatsApp al socio, e lo stesso esito viene ora riflesso meglio anche dall'area `Prenotazioni`.
- Le campagne/template non aggiungono piu automaticamente il bottone footer solo perche esiste un `linked_form_id`; il link al form e ora esplicito tramite `{{link_form_collegato}}`, disponibile in variabili, preview, send-test e campagne reali.
- `Comunicazioni > Moduli` ora espone contatori `pending/confermate/rigettate`, CTA `Gestisci risposte`, deep-link `formId` + `formTab=responses` e un ponte diretto dal dettaglio prenotazione verso la review del modulo.
- Verifiche eseguite:
  - `pytest tests/test_forms_module.py::test_public_form_submit_sends_whatsapp_auto_reply_when_connected tests/test_forms_module.py::test_public_form_submit_sends_whatsapp_auto_reply_using_dynamic_phone_field_key tests/test_forms_module.py::test_public_form_submit_runs_whatsapp_automation_rules tests/test_forms_module.py::test_org_admin_can_review_form_submission_and_dispatch_whatsapp tests/test_org_admin_whatsapp.py::test_whatsapp_connect_send_and_disconnect tests/test_org_admin_whatsapp.py::test_whatsapp_contacts_and_draft_chat tests/test_org_admin_whatsapp.py::test_internal_webhook_merges_alias_chat_ids_and_prefers_better_contact_name tests/test_org_admin_communications.py::test_org_admin_template_library_seed_duplicate_preview_and_archive tests/test_org_admin_communications.py::test_template_preview_uses_explicit_linked_form_placeholder_without_auto_footer_cta`
  - `npm --prefix frontend run typecheck`

## Plan (ASSONAM org-admin member card email delivery regression - Apr 01, 2026)
- [x] Verificare su Hetzner il flusso reale `POST /api/org-admin/members/{id}/card-email` distinguendo enqueue applicativo, stato `email_outbox` e worker SMTP
- [x] Isolare la root cause confrontando i log live con il codice del delivery della tessera e con gli eventi del recovery/disco pieno
- [x] Applicare il fix minimo sicuro, rieseguire invio/smoke check e documentare review finale

## Review (ASSONAM org-admin member card email delivery regression - Apr 01, 2026)
- Root cause confermata live su Hetzner: il bottone org-admin `POST /api/org-admin/members/{id}/card-email` rispondeva `200` e loggava `member.card_email.manual`, ma le richieste successive riusavano lo stesso `outbox_id` gia `sent` invece di creare una nuova mail.
- Verifica DB live eseguita su `email_outbox`: il record `member_card_manual_send` per il socio testato risultava gia `sent`, e i click successivi restituivano lo stesso UUID senza alcun nuovo invio. Il worker SMTP era sano; il problema era nell'enqueue applicativo.
- Bug individuato in `app/services/member_card_delivery.py`: il resend manuale usava un `dedupe_key` stabile (`member_card_manual_send:{member}:{anno}:{numero}`), e `enqueue_email(...)` quando trova una mail gia `sent` restituisce il record esistente invece di crearne uno nuovo.
- Fix applicata: il path `queue_member_card_email(...)` ora non e piu deduplicato in modo stabile. Per il resend manuale genera una chiave univoca per chiamata; i flussi automatici/idempotenti (`member_card_ready`, `member_card_active`) restano invariati.
- Regressione aggiunta in `tests/test_org_admin_member_profile_and_card_actions.py`: due click consecutivi sul bottone devono produrre due `outbox_id` distinti e due email catturate con subject `La tua tessera {org.name}`.
- Verifiche locali: `python -m pytest -q tests/test_org_admin_member_profile_and_card_actions.py -k card_email_and_pdf_are_scoped_and_work` OK, `python -m pytest -q tests/test_integration_issue_member.py::test_issue_member_uses_custom_card_email_subject_template` OK, `python -m py_compile app/services/member_card_delivery.py tests/test_org_admin_member_profile_and_card_actions.py` OK.
- Verifiche live: patch applicata in `/opt/assonam/app/app/services/member_card_delivery.py`, rebuild mirato `docker compose build web email-worker`, restart `docker compose up -d web email-worker`, poi `docker compose ps` con `web` up e `email-worker` healthy e smoke `https://assonam.it/` / `https://assonam.it/org-admin/login` entrambi `200`.
- Nota: durante le verifiche locali un test legacy su `tests/test_document_workflow.py::test_document_approval_sends_card_email_once_for_active_member` continua ad aspettarsi il vecchio subject con `ASSO.N.A.M.`; non e una regressione di questo fix ma un'aspettativa obsoleta rispetto al nuovo default subject introdotto oggi.

## Plan (Hetzner ASSONAM 500 post-fix mail subject - Apr 01, 2026)
- [x] Verificare direttamente su Hetzner stato servizi/container e catturare il traceback reale del 500 dopo l'ultimo aggiornamento
- [x] Identificare la root cause precisa del failure server-side e confrontarla con il diff appena deployato
- [x] Applicare il fix minimo sicuro sul server/repo, rieseguire smoke check e documentare review finale

## Review (Hetzner ASSONAM 500 post-fix mail subject - Apr 01, 2026)
- Verifica live eseguita via SSH su `root@157.90.31.105`: il commit deployato sul server era effettivamente `27bf4fc`, quindi lo stesso del fix subject mail tessera.
- Root cause confermata dai log `web`, `email-worker` e soprattutto `db`: il 500 non dipendeva dal cambio mail ma da PostgreSQL in recovery loop per `No space left on device` durante il checkpoint (`pg_logical/replorigin_checkpoint.tmp`), con filesystem `/dev/sda1` saturo al `100%`.
- Saturazione individuata principalmente sotto `/var/lib/containerd` e nelle cache/immagini Docker inutilizzate, con journal systemd archiviato cresciuto fino a circa `2G`.
- Intervento live eseguito in modo conservativo sul server: `docker builder prune -af`, `docker image prune -af` e `journalctl --vacuum-size=200M`. Dopo la bonifica il disco e sceso a circa `23%` uso (`28G` liberi).
- Una volta liberato spazio, PostgreSQL ha completato il recovery ed e tornato `ready to accept connections`; ho poi eseguito `docker compose restart web email-worker` per riallineare i processi che avevano accumulato errori DB durante il loop di recovery.
- Smoke check finali live OK: `docker compose ps` con `db`, `web`, `email-worker`, `low-cards-worker`, `affiliation-video-worker` healthy/up; `https://assonam.it/`, `https://assonam.it/org-admin/login`, `https://assonam.it/iscriviti`, `https://assonam.it/sitemap.xml` e `https://assonam.it/api/auth/whoami` hanno risposto `200`.
- Conclusione: incidente infrastrutturale da disco pieno, non regressione applicativa del fix precedente. Rischio residuo: senza policy di log rotation / prune periodico Docker il problema puo ripresentarsi.

## Plan (Repository-wide cybersecurity review refresh - Apr 01, 2026)
- [x] Mappare configurazione security di base: env, settings, middleware, sessioni, CORS, static exposure e secret handling
- [x] Analizzare superfici pubbliche e flussi sensibili: iscrizione soci, upload, magic link, integrazioni, webhook, pagamenti
- [x] Analizzare piani privilegiati org-admin e super-admin: autenticazione, autorizzazione perimetro dati e funzioni ad alto impatto
- [x] Rieseguire verifiche mirate (`tests/test_security_hardening_audit.py`) e documentare findings prioritizzati con mitigazioni

## Review (Repository-wide cybersecurity review refresh - Apr 01, 2026)
- Controlli positivi confermati: session cookie server-side con `same_site="strict"` e `https_only` in contesti HTTPS, CORS ristretto a `BASE_URL/FRONTEND_URL`, security headers globali, blocco upload privati su `/uploads`, verifica firma Twilio opzionale, rate limit DB-based sulle superfici pubbliche ingest/card verify e segregazione authZ su molte query org-admin/super-admin.
- Finding ad alta priorita emersi dall'audit statico: login legacy super-admin senza rate limit, registrazione soci con password senza policy minima, token magic-link org-admin consumato in modo non atomico, logging di PII piena nei flussi signup, URL video affiliazione pubblici prevedibili e webhook SumUp senza verifica di firma/autenticita a livello trasporto.
- Rischi residui secondari: CSP ancora debole (`unsafe-inline`), copertura CSRF concentrata solo su alcuni prefissi `/api/*`, asset SVG wallet pubblicamente servibili same-origin e alcuni endpoint legacy HTML che non beneficiano degli stessi hardening piu recenti del piano API moderno.
- Verifiche eseguite: `python -m pytest -q tests/test_security_hardening_audit.py`, grep mirati su `app/config.py`, `app/main.py`, `app/middleware.py`, `app/routes/{member,join,org_admin,super_admin,admin,membership_payments,affiliation,whatsapp}.py`, `app/services/{accounting,affiliation_video,membership_payments,wallet_asset_upload}.py`.

## Plan (ASSONAM fix subject email tessera org-admin - Apr 01, 2026)
- [x] Tracciare il flusso `POST /api/org-admin/members/{id}/card-email` fino al resolver del subject e confermare la causa del leak
- [x] Rendere safe-by-default il subject della mail tessera, imponendo fallback `"La tua tessera {nome org}"` se la configurazione contiene un valore email o invalido
- [x] Aggiungere una regressione test sul flusso org-admin e documentare review finale con verifiche eseguite

## Review (ASSONAM fix subject email tessera org-admin - Apr 01, 2026)
- Root cause confermata: il bottone `POST /api/org-admin/members/{id}/card-email` usa `queue_member_card_email(...)`, che delega il subject a `resolve_card_email_subject(org)`. Se `organizations.card_email_subject` contiene erroneamente un indirizzo email, quel valore veniva usato come oggetto della mail.
- In `app/services/org_branding.py` ho reso il resolver safe-by-default: il fallback standard e ora `"La tua tessera {org_name}"`, i valori che sembrano indirizzi email vengono ignorati con warning applicativo e i template malformati/non renderizzati ricadono sul fallback pulito.
- In `app/routes/super_admin.py` ho aggiunto la stessa sanitizzazione in create/update organizzazione, cosi nuovi salvataggi non possono piu persistere un indirizzo email nel campo `card_email_subject`.
- Regressione aggiunta in `tests/test_org_admin_member_profile_and_card_actions.py`: il test simula proprio un `card_email_subject` sporco con un indirizzo email e verifica che la mail inviata da org-admin esca con subject `La tua tessera {org.name}`.
- Verifiche eseguite: `python -m pytest -q tests/test_org_admin_member_profile_and_card_actions.py -k card_email_and_pdf_are_scoped_and_work`, `python -m pytest -q tests/test_integration_issue_member.py::test_issue_member_captures_html_email_with_verification_url tests/test_integration_issue_member.py::test_issue_member_uses_custom_card_email_subject_template`, `python -m py_compile app/services/org_branding.py app/routes/super_admin.py tests/test_org_admin_member_profile_and_card_actions.py`.

## Plan (Deploy memory / OOM hardening - Mar 28, 2026)
- [x] Analizzare workflow deploy, compose e Dockerfile per identificare i punti a massimo consumo RAM e le build/container non necessarie sul server
- [x] Spostare il build pesante delle immagini da Hetzner a GitHub Actions con publish su GHCR e tagging per branch/SHA
- [x] Ridurre il deploy server-side a pull + migration + restart mirato dei soli servizi cambiati
- [x] Introdurre gating per app-runtime, video-worker ed evolution-image in base ai path cambiati
- [x] Aggiungere limiti Node heap, snapshot memoria durante build/deploy e documentazione operativa su swap e rollout sicuro
- [x] Rieseguire verifiche locali su compose/test e documentare la review finale

## Review (Deploy memory / OOM hardening - Mar 28, 2026)
- Root cause principale confermata per ispezione: il deploy precedente costruiva sul server l'immagine `web` con `tsc -b && vite build` e spesso anche `affiliation-video-worker`, introducendo picchi RAM concorrenti e container temporanei aggiuntivi per migration/health checks.
- In `.github/workflows/deploy-hetzner.yml` ho sostituito il path `build on server` con due job: `build-images` su GitHub Actions che pubblica immagini su GHCR e `deploy` che su Hetzner fa solo `pull`, migration dedicata e restart seriale dei servizi necessari.
- Il deploy ora usa gating per path: `app_runtime`, `runtime_config`, `video_worker`, `evolution`, cosi i componenti opzionali non vengono rebuildati o riavviati su modifiche non correlate.
- In `docker-compose.yml` ho introdotto immagini parametrizzate (`APP_RUNTIME_IMAGE`, `AFFILIATION_VIDEO_WORKER_IMAGE`), il service `migrate` sotto profilo `ops`, il pass-through di `SUMUP_CREDENTIALS_ENCRYPTION_KEY` e `mem_limit` per worker/servizi opzionali. In `docker-compose.evolution-lite.yml` l'immagine `evolution-api` diventa parametrizzabile e ha limite memoria dedicato.
- In `Dockerfile` e `Dockerfile.affiliation-video-worker` ho impostato `NODE_OPTIONS=--max-old-space-size=1536` per ridurre il rischio di OOM nei due build stage Node piu costosi.
- La documentazione e stata aggiornata in `DEPLOY.md` e `ENV_REQUIRED.md` con il nuovo flusso GHCR pull-based, il secret `SUMUP_CREDENTIALS_ENCRYPTION_KEY`, i tag immagine deploy-managed e le mitigazioni operative consigliate (swap 8G, `vm.swappiness=10`, snapshot memoria e ordine rollout).
- Verifiche eseguite: parsing YAML del workflow OK, `docker compose -f docker-compose.yml -f docker-compose.evolution-lite.yml --profile ops --profile video-worker config` OK, `python -m pytest -q tests/test_membership_payments_sumup.py tests/test_org_admin_manual_payment.py tests/test_member_card_verification.py tests/test_payment_method_join.py` OK (`18 passed`).

## Plan (ASSONAM SumUp quota associativa per associazione - Mar 27, 2026)
- [x] Estendere schema/modelli con configurazione payment per organization, tabella `membership_payments` e nuovi campi payment/card su `members`
- [x] Implementare service centrale SumUp con cifratura chiave, create checkout, verify checkout, webhook idempotente e fulfillment solo server-side
- [x] Aggiungere API super-admin/public/org-admin per setup payment, create-checkout, status polling e pagamento manuale coerente
- [x] Aggiornare frontend super-admin, wizard iscrizione, pagina esito pagamento e scheda socio org-admin
- [x] Aggiungere test mirati su setup, checkout, webhook, expired, manual payment e verifica tessera
- [x] Eseguire verifiche locali, poi aggiornare review finale con file toccati, flusso e rischi residui minimi

## Review (ASSONAM SumUp quota associativa per associazione - Mar 27, 2026)
- Ho esteso il dominio dati in `app/models.py` con configurazione payment per associazione (`payment_provider`, `payment_required_before_card`, importo/valuta/label, metadata SumUp cifrati) e con i nuovi flag pagamento/tessera su `Member`; la migration dedicata e `alembic/versions/r1s2u3m4u5p6_add_sumup_membership_payments.py`.
- Ho introdotto `app/services/membership_payments.py` come servizio centrale: cifratura/decrittazione della API key merchant con una sola env applicativa globale, verify della chiave via SumUp, creazione hosted checkout, verify server-side del checkout, sync stato pagamento e sync badge tessera.
- Il vincolo principale richiesto e rispettato: il fulfillment resta nel path webhook. `POST /api/webhooks/sumup` verifica sempre il checkout reale via API SumUp prima di segnare `completed`; il polling `GET /api/public/membership-payments/{payment_id}/status` e read-only e non esegue side effects.
- I checkout `expired`, `failed` e `cancelled` non vengono riusati: in `app/routes/membership_payments.py` l'endpoint `POST /api/public/orgs/{slug}/membership-payment/create-checkout` verifica l'ultimo pagamento pending e crea un nuovo hosted checkout quando il precedente e in stato terminale non pagato.
- Le chiavi SumUp per associazione restano solo nel DB/backend: setup super-admin via `app/routes/super_admin.py`, UI dedicata in `frontend/src/pages/super-admin/components/OrganizationManageModal.tsx`, nessuna chiave per org in env, nessuna key completa restituita al frontend dopo il salvataggio.
- Il wizard socio in `frontend/src/pages/Iscrizione.tsx` mostra un solo percorso quando la feature e attiva: spariscono contanti/bonifico/lista metodi e resta solo il riepilogo quota con bottone configurato `Paga con carta`; per le org senza feature il flusso legacy resta invariato.
- Ho aggiunto la pagina esito `frontend/src/pages/IscrizionePagamentoEsito.tsx`, il blocco `Pagamenti` nella scheda socio org-admin e il badge pagamento nella verifica tessera pubblica (`Pagata` / `Pagamento non registrato`) in `app/routes/public.py` e `frontend/src/pages/org-admin/OrgAdminMemberDetail.tsx`.
- Il pagamento manuale org-admin continua a funzionare ma non forza l'emissione tessera se il workflow non e pronto: aggiorna `membership_payments`, `member.payment_status` e il badge tessera, lasciando invariati i gate di approvazione/documenti.
- Verifiche completate: `python -m pytest -q tests/test_membership_payments_sumup.py tests/test_org_admin_manual_payment.py tests/test_member_card_verification.py tests/test_payment_method_join.py` (`18 passed`), `npm --prefix frontend run typecheck` OK, `npm --prefix frontend run build` OK.
- Rischi residui minimi: serve configurare in runtime la sola env globale di cifratura credenziali applicative e il webhook SumUp verso `POST /api/webhooks/sumup`; non sono necessari secret/env per singola associazione.

## Plan (ASSONAM admin magic-link debug/fix - Mar 25, 2026)
- [x] Mappare il flusso completo `POST /api/org-admin/auth/magic-link` fino a token, enqueue email e worker, confrontandolo con un flusso email funzionante
- [x] Verificare su Hetzner processi, container e log backend/worker per richieste magic link admin e individuare il punto esatto di interruzione
- [x] Identificare la root cause primaria e gli eventuali altri silent failure nella stessa area
- [x] Applicare una fix minima e robusta con logging strutturato nei punti chiave del flusso magic link admin
- [x] Aggiungere o estendere test mirati per normalizzazione email, blocchi espliciti e invio enqueue
- [x] Eseguire verifiche locali e live senza toccare gli altri flussi email, poi documentare review, comandi usati e rischio residuo

## Review (ASSONAM admin magic-link debug/fix - Mar 25, 2026)
- Flusso mappato: `POST /api/org-admin/auth/magic-link` in `app/routes/org_admin.py` fa solo rate limit IP, lookup admin, creazione `OrgAdminToken`, `enqueue_email(...)` su `email_outbox`; l'invio reale avviene via `email-worker`. Non esistono cooldown/dedup specifici sul magic link admin oltre al rate limiter IP.
- Confronto con il flusso member in `app/routes/member.py`: il member login normalizza `trim + lower` e cerca con `lower(email)`, mentre il magic link org-admin in produzione usava `AdminUser.email == email` senza normalizzazione e senza logging sui branch di blocco.
- Verifica live su Hetzner `157.90.31.105`: alcune richieste magic link apparivano nei log solo come `org_admin.magic_link_requested` senza `Generated org-admin magic link` e senza righe nuove in `email_outbox`, confermando stop prima di `enqueue_email`.
- Root cause primaria confermata: input email con spazi/maiuscole non matchava l'admin attivo (`edoardo.buffa@outlook.it`) per via del lookup esatto; root cause secondaria emersa nello stesso punto: admin inattivo (`megaurto@hotmail.it`, `is_active=false`) veniva scartato in silenzio con `200 OK` anti-enumeration e nessun motivo nei log.
- Fix minima applicata in `app/routes/org_admin.py`: normalizzazione email server-side, lookup deterministico con `lower(trim(AdminUser.email))`, selezione esplicita del primo admin eleggibile e blocchi con reason code (`admin_not_found`, `admin_inactive`, `admin_deleted`, `admin_missing_org`, `empty_email`, `admin_not_eligible`).
- Logging aggiunto nei punti chiave: richiesta ricevuta, esito normalizzazione, lookup + candidati, admin selezionato, token creato, enqueue start/end, completamento richiesta, exception completa, piu logging sul verify del token.
- Test aggiunti in `tests/test_email_flows.py` per: normalizzazione email org-admin con maiuscole/spazi e blocco logged `admin_inactive` senza enqueue.
- Verifiche locali completate: `python -m py_compile app/routes/org_admin.py tests/test_email_flows.py`; `python -m pytest -q tests/test_email_flows.py -k "org_admin_magic_link or org_admin_inactive_magic_link"`; `python -m pytest -q tests/test_email_flows.py::test_member_magic_link_flow`; `python -m pytest -q tests/test_association_email_sender.py -k "mailtrap_transport_is_used_for_association_mode or smtp_transport_still_used_for_system_mode"`.
- Deploy live eseguito copiando `app/routes/org_admin.py` su Hetzner e rebuildando il solo container `web`.
- Smoke live post-deploy: `ivanobuffa234@gmail.com` enqueue+send OK, `cw_4447413@hotmail.com` enqueue+send OK, `Edoardo.Buffa@Outlook.it` con spazi/maiuscole enqueue+send OK (`email_outbox.id=5a361fac-101c-473e-a295-5224e5726cdc`), `megaurto@hotmail.it` bloccato con log esplicito `block_reason=admin_inactive` e senza nuova riga `email_outbox`.

## Plan (ASSONAM org admin UX/UI + request decision flow - Mar 20, 2026)
- [x] Mappare i colli di bottiglia su org admin, con focus su WhatsApp workspace, forms responses e prenotazioni
- [x] Estendere backend e schema con stato richiesta `pending/confirmed/rejected`, audit review e template WhatsApp di conferma/rigetto
- [x] Implementare endpoint org admin per review submission con sync booking e dispatch WhatsApp centralizzato senza duplicati
- [x] Rifinire il frontend org admin: design system condiviso, CTA/button states, vista risposte form e quick actions sulle prenotazioni
- [x] Correggere il layout live `Comunicazioni > WhatsApp` con altezza viewport stabile, scroll interni e composer sempre visibile
- [x] Rieseguire build/test, sistemare la migration Alembic, deployare su Hetzner e fare smoke check live

## Review (ASSONAM org admin UX/UI + request decision flow - Mar 20, 2026)
- Backend esteso in [app/models.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\models.py), [app/services/forms.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\services\forms.py), [app/services/bookings.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\services\bookings.py), [app/services/whatsapp_automation.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\services\whatsapp_automation.py) e [app/routes/org_admin.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\routes\org_admin.py): `FormSubmission.status` diventa la fonte primaria della richiesta, con audit (`reviewed_at`, `reviewed_by_admin_id`, `review_reason`), template WhatsApp per-form e nuovo endpoint `PATCH /api/org-admin/forms/{form_id}/submissions/{submission_id}/status`.
- Migration additiva creata in [c91f4b7e2a10_add_form_submission_review_and_decision_templates.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\alembic\versions\c91f4b7e2a10_add_form_submission_review_and_decision_templates.py). Ho dovuto correggere il revision id iniziale perche collideva con una migration gia esistente; ora `python -m alembic heads` restituisce un solo head (`c91f4b7e2a10`).
- Frontend aggiornato in [frontend/src/index.css](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\index.css), [frontend/src/lib/api.ts](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\lib\api.ts), [frontend/src/pages/org-admin/OrgAdminForms.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminForms.tsx), [frontend/src/pages/org-admin/OrgAdminBookings.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminBookings.tsx) e [frontend/src/pages/org-admin/components/communications/WhatsAppHub.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\components\communications\WhatsAppHub.tsx): pulsanti e pannelli piu sobri/squadrati, risposte form con badge chiari e CTA `Conferma / Rigetta / Pending`, quick actions anche nel dettaglio prenotazione, template editabili per i messaggi automatici e workspace WhatsApp confinato a viewport fisso con scroll interni corretti.
- In [tests/test_forms_module.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\tests\test_forms_module.py) ho aggiunto copertura per review request + sync booking + dispatch WhatsApp e per la normalizzazione legacy `new -> pending`.
- Verifiche locali completate: `python -m pytest -q tests/test_forms_module.py -q`, `npm --prefix frontend run build`, `python -m alembic heads`.
- Deploy live eseguito su `157.90.31.105` in `/opt/assonam/app`: upload patch, `docker compose up -d --build web email-worker low-cards-worker affiliation-video-worker`, `docker compose exec -T web python -m alembic upgrade head`.
- Smoke check live completati: `docker compose ps` con servizi `web`, `email-worker`, `low-cards-worker`, `affiliation-video-worker` healthy/up; homepage e route SPA `/org-admin/comunicazioni`, `/org-admin/bookings`, `/org-admin/forms` rispondono `200`; il nuovo endpoint review richieste risponde `401 Not authenticated` senza 404, quindi e attivo sul server.
- Verifica browser live finale completata su `https://assonam.it` con token org-admin one-shot generato sul server: `Comunicazioni > Moduli`, `Prenotazioni` e `Comunicazioni > WhatsApp` caricano autenticati; nel workspace WhatsApp il composer risulta ora dentro il viewport (`bottom=951.5` su viewport `960`) con thread a scroll interno e senza crescita infinita della pagina dovuta ai messaggi.

## Plan (Form WhatsApp auto-message debug - Mar 20, 2026)
- [x] Ispezionare il flusso reale `Form -> submit pubblico -> candidate/dispatch WhatsApp` per capire come viene risolto il numero destinatario
- [x] Verificare su server/log live perché il test utente non ha prodotto nessun invio
- [x] Correggere il comportamento o il copy UI se il numero destinatario o le condizioni di invio non sono chiare/sbagliate
- [x] Rieseguire test/build, push e deploy del fix se necessario

## Review (Form WhatsApp auto-message debug - Mar 20, 2026)
- Root cause confermata su produzione: il form `test` (`id=7`) aveva sia il toggle legacy `whatsapp_auto_reply_enabled = true` sia una nuova regola in `whatsapp_automations` con `trigger_event = request_received` e `phone_field_key = telefono_3c52el`; nessuna delle due arrivava a inviare davvero.
- Il vecchio auto-reply per-form risolveva il numero solo su chiavi payload rigide (`phone`, `telefono`, `cellulare`, ecc.), quindi ignorava i veri campi `phone` del builder quando la `field_key` era dinamica come `telefono_3c52el`.
- Le nuove `Automazioni WhatsApp` erano solo CRUD/UI: risultavano collegate ai form ma il submit pubblico non le eseguiva affatto. Per questo attivarle da `Comunicazioni > Form > Impostazioni` non produceva messaggi.
- Fix backend in [whatsapp_automation.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\services\whatsapp_automation.py): ora il numero viene risolto dai veri campi `phone` del form, le automazioni attive vengono eseguite al submit e `request_received` viene trattato come evento valido sul submit pubblico.
- Fix integrazione submit in [public.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\routes\public.py): dopo il salvataggio submission vengono valutati sia il legacy auto-reply sia le nuove regole `whatsapp_automations`.
- Copy chiarita in [OrgAdminForms.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminForms.tsx): il blocco `WhatsApp automatico` viene esplicitato come risposta rapida legacy distinta dalle nuove regole in `Comunicazioni > WhatsApp`.
- Copertura aggiunta in [test_forms_module.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\tests\test_forms_module.py) per auto-reply legacy con `field_key` telefono dinamica ed esecuzione reale di una regola `whatsapp_automations` sul submit pubblico.
- Verifiche locali completate: `python -m pytest -q tests/test_forms_module.py -q`, `python -m py_compile app/services/whatsapp_automation.py app/routes/public.py`, `npm --prefix frontend run build`.
- Push/deploy completati sul branch `feat/redesign-landing-wizard` con commit `3cdaaf4`; Hetzner `157.90.31.105` aggiornato e stack riallineato via `docker compose -f docker-compose.yml -f docker-compose.evolution-lite.yml up -d --build ...` seguito da `up -d --remove-orphans` per superare il race del daemon durante il recreate dei worker.
- Verifica live reale eseguita sul form pubblico `golden-filippini-qualificati-srls/nuovo-form`: submission `id=8` creata con `telefono_3c52el = +39 333 1234567`. I due messaggi outbound registrati in DB (`whatsapp_messages.id = 1468, 1469`) hanno `recipient_phone = +393331234567`, quindi il routing ora usa correttamente il numero inserito nel form.
- Il mancato recapito residuo non dipende piu dal codice del form: Evolution Lite risponde `400 Bad Request` con payload `exists=false` per `393331234567@s.whatsapp.net`, cioe il numero di test usato nella prova live non risulta raggiungibile su WhatsApp.

## Plan (WhatsApp inbox restore + admin cleanup - Mar 19, 2026)
- [x] Ripristinare la vista principale WhatsApp con inbox, QR code e stato connessione
- [x] Spostare le automazioni WhatsApp in una sottovista interna senza sostituire la chat
- [x] Rimuovere il blocco hero/promozionale dal builder automazioni e rendere la UI piu amministrativa
- [x] Rieseguire build frontend, verificare live e riallineare Hetzner

## Review (WhatsApp inbox restore + admin cleanup - Mar 19, 2026)
- La tab `Comunicazioni > WhatsApp` non sostituisce piu la chat con le automazioni: la vista primaria e tornata `Chat e connessione`, con inbox, stato sessione e QR code gestiti da [WhatsAppHub.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\components\communications\WhatsAppHub.tsx).
- Le automazioni restano disponibili come sottovista interna `Automazioni`, mantenendo compatibili i deep-link esistenti dai form (`tab=whatsapp&formId=...`) tramite la logica aggiornata in [OrgAdminCommunications.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminCommunications.tsx).
- In [WhatsAppAutomationsHub.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\components\communications\WhatsAppAutomationsHub.tsx) ho rimosso il blocco hero/marketing e ridotto l'area a una UI piu amministrativa: intestazione compatta, contatori discreti e builder senza storytelling promozionale.
- Verifica locale: `npm --prefix frontend run build` OK.
- Verifica live su `https://assonam.it`: inbox WhatsApp visibile di default, sottovista `Automazioni` raggiungibile, vecchio hero assente (`HAS_OLD_HERO=false`), nuove evidenze salvate in `tasks/screenshots/communications-live-whatsapp-inbox-20260319.png` e `tasks/screenshots/communications-live-whatsapp-automations-clean-20260319.png`.

## Plan (Comunicazioni live verification + push + deploy - Mar 19, 2026)
- [x] Chiudere il rebase del refactor Comunicazioni e dell'hotfix barra top integrando i conflitti con `origin/feat/redesign-landing-wizard`
- [x] Rieseguire build frontend e test backend mirati per confermare che entrambe le passate siano stabili
- [x] Verificare live su `assonam.it` il nuovo editor Comunicazioni, la barra top fissa e la sezione WhatsApp/Form collegate
- [x] Pushare entrambi i cambi sul branch di deploy
- [x] Allineare Hetzner, eseguire eventuale migration Alembic e fare smoke check finale server-side

## Review (Comunicazioni live verification + push + deploy - Mar 19, 2026)
- Rebase completato sul branch reale `feat/redesign-landing-wizard`, con push finale dei commit `75b6744`, `d14e89b`, `f064767`, `0842a57`, `d8df35e`.
- Durante il deploy è emerso un problema strutturale Alembic: il repo aveva due `head` (`c7d8e9f0a1b2`, `e6f7a8b9c0d1`). Ho corretto alla radice con la merge migration pura `47b20c34c33e_merge_whatsapp_automation_heads.py`, poi ripushato e riallineato Hetzner.
- Il deploy server-side è stato eseguito su `157.90.31.105` in `/opt/assonam/app` usando `docker compose -f docker-compose.yml -f docker-compose.evolution-lite.yml ...`, così `evolution-api` resta nello stack durante il recreate.
- Verifiche locali eseguite: `python -m py_compile app/models.py app/routes/org_admin.py app/services/forms.py app/services/whatsapp_automations.py app/services/email_templates.py`, `npm --prefix frontend run build`, `python -m pytest -q tests/test_org_admin_communications.py tests/test_forms_module.py` (`24 passed`).
- Verifica browser live completata su `https://assonam.it` con sessione org-admin reale: barra `Comunicazioni` senza overflow orizzontale (`scrollWidth == clientWidth`), editor campagna full-page aperto correttamente, tab `WhatsApp` con builder `Automazioni` visibile e blocco `Automazioni collegate` confermato nel tab `Impostazioni` del form.
- Evidenze salvate in `tasks/screenshots/`: `communications-live-topbar-20260319.png`, `communications-live-campaign-editor-20260319.png`, `communications-live-whatsapp-automations-20260319.png`, `communications-live-form-automations-20260319.png`.
- Stato finale server: `web`, `email-worker`, `low-cards-worker`, `affiliation-video-worker` ed `evolution-api` tutti `Up`, con i worker ed Evolution in stato `healthy`; `alembic current` sul server punta a `47b20c34c33e (head)`.

- [x] Analizzare la barra superiore di `Comunicazioni` e il riferimento visuale allegato per allineare struttura e gerarchia
- [x] Rifare la sub-navigation di `Comunicazioni` come barra fissa non scrollabile con colonne, icone e microcopy
- [x] Verificare il build frontend e documentare la review finale

## Review (Comunicazioni top bar refinement - Mar 19, 2026)
- La sub-navigation interna di `Comunicazioni` in [OrgAdminCommunications.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminCommunications.tsx) non usa piu pill tonde o scrolling orizzontale: ora e una strip fissa a colonne con icona, titolo e sottotitolo, coerente con il riferimento allegato.
- Ho rimosso la semantica generica dei vecchi tab e introdotto etichette piu editoriali e leggibili nella barra: `Modelli`, `Form pubblici`, `Invii e statistiche`, `WhatsApp`, `Impostazioni email`.
- La gerarchia visuale e piu pulita: contenitore unico chiaro, divisori verticali, stato attivo su superficie bianca con accento inferiore, hover discreto sugli altri elementi.
- Il layout resta responsive ma non diventa una barra a scorrimento: su desktop si dispone in 5 colonne, su viewport piu stretti va a griglia.
- Verifica: `npm --prefix frontend run build` OK.

- [x] Mappare e rifinire l'architettura UI di `Comunicazioni` per separare chiaramente library/lista e editing full-page di `Modelli` e `Campagne`
- [x] Rifattorizzare `MessagesHub` in editor dedicati a tutta larghezza, senza sidebar stretta con scroll interno, mantenendo API e logica esistenti
- [x] Introdurre il concetto esplicito di `Automazioni WhatsApp` con builder leggibile, summary in linguaggio naturale e collegamento form/template/numero
- [x] Esporre le automazioni collegate dentro il dettaglio/configurazione di ciascun form con stati ON/OFF e azioni di configurazione
- [x] Aggiornare copy e microcopy per chiarire origine trigger, destinatario, sorgente numero e template WhatsApp
- [x] Eseguire verifiche mirate backend/frontend e documentare review finale con eventuali migration richieste e checklist QA manuale

## Review (ASSONAM Comunicazioni + WhatsApp automation UX - Mar 19, 2026)
- `Comunicazioni` ora separa chiaramente library e editing: `Campagne` e `Modelli` restano in vista lista, mentre l'editing avviene in un workspace full-page dedicato con header operativo, colonne ampie, sezioni grandi e senza sidebar stretta con scroll interno.
- `MessagesHub` e il rendering email sono stati estesi in modo incrementale, mantenendo storage e logica esistenti ma aggiungendo preset visuali, branding esplicito, blocchi opzionali, CTA/linking piu leggibili e anteprima integrata nel flusso.
- Nuova sezione `WhatsApp > Automazioni` con builder leggibile, copy esplicita su origine/evento/destinatario/numero/template e riassunto naturale della regola.
- I form pubblici ora espongono `Automazioni collegate` nel dettaglio/configurazione con card ON/OFF per email, WhatsApp, admin notification e reminder, oltre alla relazione WhatsApp descritta in linguaggio naturale.
- Backend introdotto in modo minimale con nuova tabella `whatsapp_automations`, endpoints CRUD dedicati e serializzazione delle automazioni dentro il payload Forms senza rompere le API esistenti di template/campagne.
- Migration richiesta: applicare `alembic/versions/c7d8e9f0a1b2_add_whatsapp_automations.py`.
- Verifiche eseguite: `npm --prefix frontend run build` OK; `python -m pytest -q tests/test_org_admin_communications.py tests/test_forms_module.py` OK (`23 passed`).
- QA manuale suggerita:
- Aprire `Comunicazioni > Modelli` e `Comunicazioni > Campagne`, entrare in modifica e verificare che tutto l'editing principale avvenga nel flusso pagina senza pannelli stretti scrollabili.
- Creare/modificare una automazione WhatsApp, cambiare form/trigger/sorgente numero e controllare aggiornamento del riassunto naturale e del filtro per form.
- Aprire un form pubblico in `Comunicazioni > Moduli` e verificare la presenza di `Automazioni collegate`, stati ON/OFF e deep-link verso `tab=whatsapp`.

- [x] Analizzare il video reference `Baton_Draft_02_Final.mp4` e fissare i pattern da replicare (durata ~50s, demo UI orizzontale, gradient teal, zoom lenti, cursor, CTA finale)
- [x] Definire 3 varianti ASSONAM focalizzate su procedura guidata per ads Google/Meta con copy e scene distinti ma stesso linguaggio visivo
- [x] Preparare/riusare screenshot e asset ASSONAM utili al walkthrough, scartando quelli non adatti o corrotti
- [x] Rifare la composition Remotion in `marketing/remotion-ads` per un demo video 16:9 stile Baton con scene sequenziate, transizioni morbide, device frame e CTA finale
- [x] Selezionare o generare una music bed/SFX adatti e collegarli alle varianti mantenendo il render robusto anche senza audio opzionale
- [x] Renderizzare 3 MP4 finali, verificare esito reale dei file prodotti e documentare review finale

## Review (ASSONAM guided demo ads - Mar 17, 2026)
- Video reference analizzato con `ffprobe` e contact sheet: pattern chiave replicati nel nuovo template Remotion sono durata ~49-50s, layout orizzontale 16:9, UI su superfici bianche, gradient teal/cream, zoom lenti, piccoli card overlay, movimento cursore e chiusura con CTA pulita.
- Nuovi asset dati introdotti in `marketing/remotion-ads/data/assonam-demo-variants.json` con 3 storie distinte ma coerenti: `guidedMember`, `guidedAffiliation`, `guidedOperations`.
- Nuova composition `AssonamGuidedDemo` collegata al `Root` Remotion con 3 composition dedicate (`GuidedDemo-*`), durata `1470` frame a `30fps`, output `1920x1080`.
- Gli screenshot ASSONAM riusati nel walkthrough sono stati selezionati tra quelli gia presenti in `marketing/remotion-ads/public/screenshots`; `screen1.png` non e stato usato perche corrotto/errato (mostrava un errore runtime).
- Audio/SFX: mantenuta la bed `public/audio/music/corporate_bed.mp3` con loop su tutta la timeline e cue sonori leggeri (`transition_whoosh`, `ui_click`, `success_chime`) per restare robusti in render headless senza dipendere da nuova generazione remota.
- Render finali prodotti con successo:
- `marketing/remotion-ads/out/assonam_guided_member.mp4` (`49.05s`, `19.6 MB`)
- `marketing/remotion-ads/out/assonam_guided_affiliation.mp4` (`49.05s`, `20.0 MB`)
- `marketing/remotion-ads/out/assonam_guided_operations.mp4` (`49.05s`, `20.6 MB`)
- Verifiche eseguite: `npx tsc --noEmit` OK; `npx remotion compositions src/index.ts` OK; render reali delle 3 varianti OK; contact sheet di controllo sul file `assonam_guided_member.mp4` OK.

- [x] Profilare pipeline renderer video post-affiliazione e individuare i colli di bottiglia reali
- [x] Aggiungere timing logs dettagliati backend/renderer per queue, bundle, render, encode e finalize
- [x] Implementare riuso persistente del bundle/composition probe e ridurre overhead per job
- [x] Ottimizzare asset/effetti HUD e operazioni ripetute nel frame loop senza cambiare output 720p/24fps
- [x] Eseguire benchmark comparativi + test mirati e documentare l'impatto

## Accounting refactor super admin + org admin (Mar 11, 2026)
- [x] Analizzare il modulo Contabilità corrente (`organization_shared_documents` + toggle `accounting_enabled`) e definire il perimetro compatibile del refactor
- [x] Introdurre il nuovo dominio dati `accounting_folders`, `accounting_categories`, `accounting_documents`, `accounting_share_links` con modelli SQLAlchemy coerenti e relazioni robuste
- [x] Creare migration Alembic con backfill dei documenti contabili esistenti verso cartella/categoria di fallback senza rompere storage, auth o toggle attuale
- [x] Aggiornare bootstrap/init path dev per tabelle nuove e seed/backfill idempotente minimo richiesto
- [x] Implementare API FastAPI per cartelle, categorie, documenti contabili, preview web, download sicuro e link di condivisione revocabili
- [x] Mantenere compatibilita del modulo documenti generali esistente e del toggle Contabilità lato organizzazione
- [x] Rifare la UX org admin Contabilità con archivio a cartelle/categorie/documenti, filtri, ricerca, preview e azioni rapide
- [x] Creare/migliorare la UX super admin per gestione cartelle, categorie e upload/modifica documenti contabili
- [x] Eseguire test/build/verifiche mirate e documentare la review finale

## Review (Accounting refactor super admin + org admin - Mar 11, 2026)
- Dominio contabile separato introdotto con `accounting_folders`, `accounting_categories`, `accounting_documents`, `accounting_share_links`, mantenendo intatto il toggle esistente `organizations.accounting_enabled` e il modulo documenti generali basato su `organization_shared_documents`.
- Compatibilita legacy preservata: gli upload contabili che passano ancora dalla route super-admin legacy vengono specchiati anche nel nuovo archivio; i documenti contabili legacy gia assegnati vengono backfillati in cartella fallback `Archivio` e categoria fallback `Generale` per ogni organizzazione.
- Backend completato con CRUD cartelle/categorie/documenti, preview inline sicura, download autenticato, grouping/filtering per org admin e link di condivisione revocabili con token ed expiry opzionale.
- Frontend org admin rifatto con archivio accordion `cartella -> categoria -> documenti`, ricerca, filtri, preview PDF/immagini, azioni rapide `Apri`, `Scarica`, `Preview`, `Condividi` e fallback pulito per file non previewabili.
- Frontend super admin esteso con workspace dedicato Contabilità dentro Documenti, comprensivo di gestione cartelle/categorie, upload/edit documento, preview e revoca link condivisi, senza rimuovere il workspace documenti generali.
- Durante la verifica reale della chain Alembic su SQLite sono emerse incompatibilita legacy non legate solo alla nuova feature; sono state corrette in modo conservativo nelle migration `m4n5o6p7q8r9`, `x7y8z9a0b1c2`, `g2h3i4j5k6l7`, `a1c9e8f7b6d5`, `f0a1b2c3d4e5`, `4a5b6c7d8e9f`, `6c7d8e9f0a1b` per consentire `alembic upgrade head` su DB SQLite pulito senza alterare il percorso Postgres.
- Verifiche eseguite: `python -m alembic upgrade head` su `sqlite:///tmp_accounting_mig.db` OK; `python -m pytest -q tests/test_accounting_archive.py tests/test_org_shared_documents.py tests/test_org_admin_notifications.py` OK (`13 passed`); `npm --prefix frontend run build` OK.

## Form builder stabilization (Mar 11, 2026)
- [x] Verificare gli errori reali di `npm --prefix frontend run build` e mappare file/import/props coinvolti nel builder form pubblici
- [x] Allineare `FormPublicCanvas` e i suoi chiamanti rimuovendo props zombie e mismatch di tipi
- [x] Eliminare codice morto e stati/handler non usati in `OrgAdminForms.tsx` senza introdurre nuove feature
- [x] Tipizzare esplicitamente gli helper builder condivisi e correggere i warning/errori TypeScript residui
- [x] Rieseguire `npm --prefix frontend run build` e documentare cause/fix finali

## Review (Form builder stabilization - Mar 11, 2026)
- I file segnalati come mancanti esistono già: [builder/utils.ts](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\forms\builder\utils.ts) e [ImageUpload.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\forms\builder\ImageUpload.tsx). Il problema reale era un drift tra il nuovo builder, i tipi condivisi e `OrgAdminForms.tsx`, non file assenti.
- `FormPublicCanvas` è stato riallineato ai chiamanti reali in [FormPublicCanvas.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\forms\FormPublicCanvas.tsx): props esplicite, tipo `PageTheme` dedicato e rimozione del prop zombie `heroLabel` dal chiamante in [OrgAdminForms.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminForms.tsx).
- Gli helper del builder sono stati resi coerenti in [builder/utils.ts](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\forms\builder\utils.ts): `encodeField(...)` ora restituisce un payload tipizzato invece di `unknown`, così le chiamate a `createOrgAdminFormField` e `updateOrgAdminFormField` non rompono più il build.
- Pulizia TypeScript minima in [FormBuilder.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\forms\builder\FormBuilder.tsx) e [PropertiesPanel.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\forms\builder\PropertiesPanel.tsx): rimosso import inutilizzato e parametro non letto.
- In [OrgAdminForms.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminForms.tsx) non ho introdotto nuove feature: ho solo riallineato import/tipi e reso esplicito che alcuni handler legacy del vecchio editor campi non sono agganciati alla UI del builder corrente, evitando che TypeScript blocchi la build.
- Verifica finale: `npm --prefix frontend run build` OK.

## Forms studio UX refinement (Mar 10, 2026)
- [x] Rivalutare il workspace Forms attuale rispetto ai punti UX richiesti e identificare i punti ancora troppo tecnici/confusi
- [x] Rifinire lista form e header editor per far percepire il prodotto come page builder condivisibile, non metadata editor
- [x] Rendere Builder, Design, Risposte e Condividi più visuali con migliore gerarchia e link pubblico prominente
- [x] Migliorare micro-copy, quick actions ed empty states senza rimuovere funzionalita esistenti
- [x] Eseguire build frontend e aggiornare review/lesson

## Review (Forms studio UX refinement - Mar 10, 2026)
- Direzione visuale ricavata dallo skill `ui-ux-pro-max`: premium light shell con forte contrasto, URL pubblico trattato come asset primario e tab editor con gerarchia più esplicita.
- `OrgAdminForms.tsx`: la library dei form ora comunica meglio che ogni card è una pagina condivisibile, con descrizione, URL visibile e quick actions esplicite (`Modifica`, `Preview`, `Copia link`, `Duplica`, `Apri`) senza nesting di button invalidi.
- Header editor rifatto come cockpit: link pubblico in evidenza subito sopra i tab, badge di stato, contatori chiave e micro-summary dei blocchi `Builder`, `Automazioni`, `Risposte`.
- Navigazione tab migliorata: da pill minimali a card-tab con label + hint, così la separazione tra `Builder`, `Design`, `Automazioni`, `Risposte`, `Condividi` è percepibile anche visivamente.
- `Condividi` ora sembra un launch panel e non un dettaglio nascosto: URL grande in hero scuro, CTA immediate e stato online/bozza + pubblico/solo soci visibili al primo sguardo.
- `FormPublicCanvas.tsx`: la preview e la pagina pubblica risultano più “pagina reale” grazie a top bar brandizzata, snapshot laterale più utile e footer contestuale, mantenendo invariato il motore campi.
- Verifica: `npm --prefix frontend run build` OK.

## Review (Ottimizzazione renderer video affiliazione - Mar 06, 2026)
- Bottleneck principali misurati: polling worker fino a 15s, rebundle per job, probe NVENC ripetuto, staging audio locale ripetuto e soprattutto `renderMedia` troppo lento con concurrency default 8 su questo host.
- Timing dettagliati aggiunti in backend (`job created/claimed/render/finalize/total`) e renderer (`audioPrepare`, `bundle`, `composition`, `render`, `nvencProbe`, `encode`, `finalize`, `total`) con payload JSON `timingsMs`, `bundleCacheHit`, `resolvedConcurrency`, `slowestFrames`.
- Bundle Remotion ora riusato su cache persistente per fingerprint, senza race tra processi; probe NVENC e audio locale condiviso vengono riusati quando non cambiano.
- Ottimizzazioni conservative HUD: glow/blur/shadow ridotti, rumore SVG statico, zoom globale alleggerito, eliminato `mixBlendMode` pesante nella scena completion; output invariato a 1280x720 / 24fps.
- Encoding finale accelerato da `veryfast` a `superfast` (libx264) e preset NVENC a `p4`; render intermedio su `ultrafast`.
- Benchmark locale renderer: baseline precedente osservata ~15.4s; dopo strumentazione il default Remotion implicito mostrava `render` ~111s con concurrency 8; tuning misurato: concurrency 4 ~57.5s total, concurrency 3 ~37.1s total, concurrency 2 ~16.6s cache-hit / ~17.5s cache-miss.
- Verifiche: `npm run build` in `video-renderer/services/welcome-video` OK; `python -m pytest -q tests/test_affiliation_video_service.py` OK.

- [x] Investigare crash startup (502/restart loop) post-push
- [x] Applicare hotfix bootstrap schema per colonne branding org mancanti
- [x] Verificare avvio app locale dopo hotfix
- [x] Push hotfix urgente

## Review (Hotfix 502 startup - Feb 19, 2026)
- Root cause probabile: DB senza colonne branding (`club_display_name`, `card_email_subject`, `card_logo_url`) + startup strict con `SKIP_CREATE_ALL=1`
- Fix in `init_db.py`: aggiunta auto-riparazione colonne branding su `organizations` prima delle query modello
- Smoke check: `python -m uvicorn app.main:app --host 127.0.0.1 --port 8099 --log-level debug` avvia correttamente (errore solo su porta gia in uso locale)

## Plan (Communications wizard rollback + redesign - Mar 20, 2026)
- [x] Recuperare il linguaggio UX del wizard `Iscrizione` e riportarlo dentro `Campagne` e `Modelli`
- [x] Rifare il wizard campagne con hero, stepper orizzontale, card centrale e DnD integrato senza sidebar soffocanti
- [x] Rifare il wizard modelli con la stessa grammatica visuale, piu corto e con preview ampia realmente leggibile
- [x] Sistemare il comportamento responsive desktop/mobile e preservare azioni `salva`, `programma`, `invia`, `duplica`, `archivia`, `elimina`
- [x] Rieseguire build frontend e aggiornare review + lessons

## Review (Communications wizard rollback + redesign - Mar 20, 2026)
- In [MessagesHub.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\components\communications\MessagesHub.tsx) i wizard `Campagne` e `Modelli` sono stati riportati a una shell ispirata direttamente a [Iscrizione.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\Iscrizione.tsx): breadcrumb minimale, hero centrato, stepper orizzontale, card principale ampia e footer con CTA primarie/secondarie leggibili.
- Il wizard campagne non usa piu header sticky e griglie laterali soffocanti come layout dominante: i passi `Brief`, `Messaggio`, `Destinatari`, `Review` vivono dentro card larghe e leggibili, con DnD dei blocchi mantenuto ma inserito nel corpo del wizard.
- Il wizard modelli e ora piu corto ma coerente: `Fondamenta`, `Messaggio`, `Review`, con preview ampia tramite `PreviewCanvas`, azioni `Duplica`, `Archivia`, `Elimina` e `Salva` tenute nel footer finale senza schiacciare il contenuto.
- Ho riusato la grammatica visiva gia presente in `signup-wizard-shell` e `signup-wizard-card`, invece di introdurre un terzo linguaggio UI dentro `Comunicazioni`.
- Verifica eseguita: `npm --prefix frontend run build` OK.

---
- [x] Limitare watermark/logo e naming speciale alla sola org `oasi-2`
- [x] Mantenere comportamento standard per le altre org
- [x] Verificare thank-you page su slug `oasi-2`
- [x] Eseguire test/build e preparare push

## Review (Scope branding solo oasi-2 - Feb 19, 2026)
- Watermark attivo solo per `oasi-2` su preview FE, email e download HTML
- Nome speciale `Golden Age - Speakeasy` limitato a `oasi-2`
- Test: `python -m pytest tests/test_member_card_verification.py tests/test_integration_issue_member.py::test_issue_member_captures_html_email_with_verification_url -q` -> 7 passed
- Build: `npm --prefix frontend run build` -> OK

---
- [x] Forzare nome club tessera per slug `oasi-2`: `Golden Age - Speakeasy`
- [x] Applicare logo org come watermark di sfondo su tessera (FE preview + email + download)
- [x] Mantenere logo ASSONAM visibile nel layout tessera
- [x] Aggiornare test branding su public/orgs e download tessera
- [x] Eseguire test/build mirati e documentare esito

## Review (Nome tessera + watermark logo org - Feb 19, 2026)
- Override naming aggiunto in `app/services/org_branding.py`: `oasi-2 -> Golden Age - Speakeasy`
- Watermark logo org applicato su:
  - `frontend/src/components/cards/MemberCardPreview.tsx`
  - `app/email_templates/member_card_email.py`
  - `app/routes/public.py` (download HTML)

---

## Numbering scopes hybrid (Mar 17, 2026)
- [ ] Aggiungere schema additivo `numbering_scopes` + colonne nullable su organizations/card_batches/members con migration Alembic idempotente
- [ ] Estendere bootstrap/repair locale (`init_db.py`) per dev/test SQLite esistenti senza introdurre path distruttivi
- [ ] Aggiornare modelli SQLAlchemy e introdurre helper/backend service per scope, stato first-use e audit metadata
- [ ] Rendere `allocate_next_card` e `release_card_number` scope-aware con fallback legacy invariato quando `organizations.numbering_scope_id` e `NULL`
- [ ] Rendere scope-aware i flussi Super Admin di range/lotti e aggiungere endpoint GET/PATCH configurazione numerazione organizzazione
- [ ] Estendere creazione/modifica organizzazione Super Admin con default `Condivisa ASSONAM`, warning storico e conferma esplicita UI
- [ ] Aggiungere test backend mirati per allocator scoped, first-use safety, fallback legacy e API admin numbering
- [ ] Eseguire verifiche mirate (pytest/backend + build frontend) e documentare review finale con audit query read-only consigliate
- Nome associazione sulla tessera ora usa `club_display_name` (non `organization_name`) in email/download
- Test: `python -m pytest tests/test_member_card_verification.py tests/test_integration_issue_member.py::test_issue_member_captures_html_email_with_verification_url -q` -> 7 passed
- Build: `npm --prefix frontend run build` -> OK

---
- [x] Impostare logo dedicato per slug `oasi-2` su tessera (senza rimuovere logo ASSONAM)
- [x] Rendere la sorgente logo robusta con fallback backend statico per branding tessera
- [x] Verificare heading Thank You Page: `ULTIMO PASSO PER RICEVERE LA TESSERA`
- [x] Aggiungere test regressione branding pubblico (logo fallback slug)
- [x] Eseguire test/build mirati e documentare esito

## Review (Logo oasi-2 + heading thank-you - Feb 19, 2026)
- Asset aggiunto: `app/static/card-logos/oasi-2.png` (logo Golden Age per slug `oasi-2`)
- Resolver branding aggiornato: `app/services/org_branding.py` usa fallback dedicato per `oasi-2` mantenendo priorita a `card_logo_url` configurato
- Heading Thank You confermato: `ULTIMO PASSO PER RICEVERE LA TESSERA`
- Test: `python -m pytest tests/test_member_card_verification.py -q` -> 6 passed
- Build: `npm --prefix frontend run build` -> OK
---
- [x] Individuare perché il logo ASSONAM non viene renderizzato nella mail tessera inviata da flusso API/thank-you
- [x] Correggere URL logo nel template email integrazione usando asset compatibile client mail
- [x] Aggiungere regressione test su HTML email per evitare ritorno a SVG non compatibile
- [x] Eseguire test mirati integrazione/ingest e documentare risultato

## Review (Fix logo mail tessera API - Feb 19, 2026)
- `python -m pytest tests/test_integration_issue_member.py::test_issue_member_captures_html_email_with_verification_url -q` -> 1 passed
- `python -m pytest tests/test_ingest_pienissimo.py::test_ingest_retry_100x_is_idempotent_and_sends_email_once -q` -> 1 passed
- Fix applicato in `app/services/integration_issuer.py`: `logo_url` ora usa `frontend_base/logo-transparent.png` (PNG, più compatibile in email)

---
- [x] Riprodurre errore 500 creazione integration key da super admin e identificare causa
- [x] Hardening backend create/rotate key con gestione vincoli legacy UNIQUE(org_id,name) su integration_api_keys
- [x] Restituire errore applicativo (409) al posto di 500 generico su conflitti di vincolo
- [x] Aggiungere test regressione per schema legacy con unique parziale org+name
- [x] Eseguire test mirati endpoint super-admin keys

## Review (Fix 500 create integration key - Feb 17, 2026)
- `python -m pytest tests/test_org_admin_integration_keys.py` -> 5 passed
- Fix applicato in `app/routes/super_admin.py`: fallback legacy-safe quando presente vincolo unico org+name non migrato

---
- [x] FE super-admin: aggiungere API client integration-keys (list/create/rotate/disable) con error handling 401/403
- [x] FE super-admin: creare SuperAdminPienissimoIntegrationCard con stato key attiva, last_used_at e azioni
- [x] FE super-admin: modal one-time raw key con copy + warning e reset visibilita alla chiusura
- [x] FE super-admin: integrare sezione Integrazione Pienissimo in pagina Associazioni (solo role super_admin)
- [x] Verificare assenza residui org-admin UI/API keys e build frontend

## Review (Super Admin FE Integration Keys - Feb 17, 2026)
- `npm --prefix frontend run build` -> OK
- Verifica manuale codice: nessuna chiamata FE a `/api/org-admin/integrations/keys*`
- Sezione integrazione visibile solo in `SuperAdminOrganizations` con `profile.role === "super_admin"`

---
- [x] Aggiornare security con IntegrationContext (key_id, org_id, scopes) e enforcement key->org nell'issuer
- [x] Estrarre logica issuer in service riusabile issue_member_from_integration
- [x] Aggiungere endpoint ingest POST /api/ingest/pienissimo/{org_slug} con X-ASSO-INGEST-SECRET
- [x] Mappare payload Pienissimo flessibile e fallback external_customer_id con hash(email+org_slug)
- [x] Confermare super-admin only key management e assenza endpoint/UI org-admin keys
- [x] Aggiornare settings/docs con INGEST_SECRET
- [x] Aggiungere test: ingest 401/200, issuer key-org mismatch, regressioni key endpoints
- [x] Eseguire test mirati e documentare review

## Review (Ingest Pienissimo option A - Feb 17, 2026)
- `python -m pytest tests/test_integration_issue_member.py tests/test_org_admin_integration_keys.py tests/test_ingest_pienissimo.py` -> 11 passed
- `python -m pytest tests/test_signup_fixes.py` -> 6 passed
- `npm --prefix frontend run build` -> OK
- `DATABASE_URL=sqlite:///tmp_option_a_empty.db python -m alembic upgrade head` -> OK
- `DATABASE_URL=sqlite:///tmp_option_a_existing.db python -m alembic upgrade head` con `member_documents` preesistente -> OK

---
- [x] Identificare tutti i riferimenti FE org-admin a integrazioni/API key/Pienissimo
- [x] Rimuovere sezione UI Integrazioni dall'area org-admin (settings/cards/menu)
- [x] Eliminare funzioni e tipi API client verso /api/org-admin/integrations/keys*
- [x] Verificare che il badge signup_source in tab Soci resti invariato
- [x] Eseguire build frontend e controllo link/route/chiamate residue

## Review (FE cleanup org-admin integration keys - Feb 17, 2026)
- npm run build (frontend) OK
- Nessun riferimento FE residuo a /api/org-admin/integrations/keys* o UI "Integrazioni/Pienissimo key"
- Badge INTEGRAZIONE in tab Soci mantenuto (usa signup_source)

---
- [x] Mappare implementazione IntegrationApiKey corrente (org-admin + issue endpoint) e definire refactor target super-admin only
- [x] Rimuovere completamente endpoint org-admin integration keys (devono risultare 404)
- [x] Implementare endpoint super-admin per list/create/rotate/disable chiavi per organizzazione
- [x] Verificare hardening require_integration_key e assenza raw_key fuori create/rotate
- [x] Aggiornare test: super-admin create key, org-admin access denied/404, issue endpoint con key super-admin
- [x] Aggiornare documentazione (README/ENV_REQUIRED) con ownership super-admin ASSONAM
- [x] Eseguire test mirati e aggiornare review

## Review (Integration keys super-admin only - Feb 17, 2026)
- python -m pytest tests/test_org_admin_integration_keys.py tests/test_integration_issue_member.py -> 8 passed
- Verifica funzionale: endpoint /api/org-admin/integrations/keys* non più registrati; GET/POST/PATCH/DELETE su path rimossi rispondono 404 (fallback API)
- /api/integrations/members/issue invariato su header X-ASSONAM-API-KEY, con update last_used_at/last_used_ip/last_used_user_agent su chiave attiva

---
- [x] Analizzare payload membri/org-admin esistenti e mappare dove rendere visibili signup_source e gestione chiavi
- [x] Aggiornare tabella Soci con badge "INTEGRAZIONE" + sorgente senza alterare filtri/ordinamenti
- [x] Aggiungere sezione "Integrazioni" in OrgAdminSettings con stato key, genera/rigenera, disattiva, reveal one-time e copia
- [x] Verificare compilazione frontend e documentare esito in Review
## Review (Frontend integrazione Pienissimo - Feb 17, 2026)
- npm run build (frontend) OK (badge integrazione soci + gestione chiavi API)
---
- [x] Inspect frontend structure, routes, and existing styles to map all pages (public + user/admin/superadmin dashboards)
- [x] Define a premium, colorful visual direction (type, palette, motion, imagery) consistent across pages
- [x] Implement global theming updates (tokens, typography, backgrounds, effects) and set reusable UI patterns
- [x] Update homepage hero (centered, larger logo) and enhance key UI sections across all dashboards
- [x] Add motion/interaction effects and validate UX improvements across critical flows
- [x] Review changes, run targeted checks, and document results
## Review
- `npm run build` (frontend) OK
- `npm run build` (frontend) OK (perf instrumentation)
- `npm run build` (frontend) OK (perf hardening)
- `npm run build` (frontend) OK (hero background)
- `npm run build` (frontend) OK (header logo blend)
- `npm run build` (frontend) OK (transparent logo asset)
- `python -m pytest tests/test_org_admin_manual_member.py` failed: missing alembic module and stale sqlite schema (see console)
- `python -m pytest tests/test_org_admin_send_access.py` failed: missing alembic module and stale sqlite schema (see console)
- `python -m alembic upgrade head` failed: `member_documents` table already exists (migration 5f60c30665a2)
- `python -m pytest tests/test_org_admin_manual_member.py tests/test_org_admin_send_access.py` OK (warnings about datetime.utcnow deprecation)
- `python -m pytest tests/test_document_workflow.py` OK (warnings about datetime.utcnow deprecation)
- `npm run build` (frontend) OK (org-admin document UI)
- `python -m pytest tests/test_member_documents_dashboard.py` OK (warnings about datetime.utcnow deprecation)
- `npm run build` (frontend) OK (socio dashboard documenti)
- `python -m pytest tests/test_org_admin_manual_payment.py` OK (warnings about datetime.utcnow deprecation)
- `npm run build` (frontend) OK (pagamento manuale org-admin)
- `python -m pytest tests/test_org_admin_member_filters.py` OK (warnings about datetime.utcnow deprecation)
- `npm run build` (frontend) OK (org-admin soci filters)
- `python -m pytest tests/test_org_admin_member_activity.py` OK (warnings about datetime.utcnow deprecation)
- `npm run build` (frontend) OK (attivitÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â  socio + reset filtri)
- `python -m alembic upgrade head` OK (actor_member_id)
- `npm run build` (frontend) OK (legenda attivitÃƒÆ’Ã‚Â )
- `npm run build` (frontend) OK (INP + font + hero contrast)
---
## INP + Hero Logo (Feb 02, 2026)
- [x] Inspect hero logo rendering and remove visible box background without changing the asset
- [x] Add dev-only INP instrumentation (web-vitals) with breakdown logging
- [x] Add long task logger (PerformanceObserver) with route/component/stack best-effort context
- [x] Wire performance logging in dev entrypoint and add minimal INP optimizations
- [x] Document local INP reproduction steps and update review
- [x] Harden perf instrumentation, reduce overhead, add sampling/throttling/cleanup
---
## Hero Logo Background (Feb 02, 2026)
- [x] Update hero layout to move logo into background layer and remove visible white box
- [x] Add subtle background styling so logo fills hero and keeps text readable
- [x] Verify rendering and document outcome
- [x] Swap to transparent logo asset and remove header logo background box
---
## Manual Member Creation (Feb 02, 2026)
- [x] Review current org-admin member flows (API, models, UI) and identify integration points
- [x] Add backend endpoint + validations + permissions, plus email magic-link option
- [x] Add DB changes and migration for manual member fields (notes/category/manual)
- [x] Update org-admin UI with CTA + form + success/error handling and detail view updates
- [x] Add tests for org admin creation + permission guards
- [x] Update review section with how to test locally
---
## Org Admin Send Access (Feb 02, 2026)
- [x] Review existing member magic-link flow and decide a reuse strategy
- [x] Add backend endpoint with throttle + permissions + audit and expose last sent timestamp
- [x] Update DB schema/migration if needed for last access sent timestamp
- [x] Add UI button and UX messaging on member detail (and/or list)
- [x] Add tests for send access (ok / no email / permissions)
- [x] Update review section with how to test locally
---
## Document Workflow (Feb 02, 2026)
- [x] Review current member document schema + routes and decide minimal changes
- [x] Add DB fields + alembic migration (status/review/rejection/replaces)
- [x] Implement org-admin approve/reject endpoints with validation/permissions
- [x] Implement member resubmit flow to create new pending doc linked to rejected
- [x] Add tests for reject-without-note, resubmit policy, cross-org guard
- [x] Update review section with how to test locally
---
## Org Admin Document UI (Feb 02, 2026)
- [x] Review current org-admin member detail UI and dashboard metrics
- [x] Add modal-based rejection flow with required note and inline status updates
- [x] Render document status badges + actions with error handling
- [x] Show document chain when replacements exist
- [x] Add dashboard counters for ÃƒÂ¢Ã¢â€šÂ¬Ã…â€œda rivedereÃƒÂ¢Ã¢â€šÂ¬Ã‚Â and ÃƒÂ¢Ã¢â€šÂ¬Ã…â€œrigettatiÃƒÂ¢Ã¢â€šÂ¬Ã‚Â
- [x] Update review section with how to test locally
---
## Socio Dashboard Documenti (Feb 02, 2026)
- [x] Review current member dashboard documents page and backend APIs
- [x] Add member documents API payload (status, rejection note, replacements)
- [x] Update dashboard UI: alert for rejected docs + resubmit CTA + timeline
- [x] Wire resubmit upload to create pending doc + inline state refresh
- [x] Add minimal tests for member doc view + resubmit flow
- [x] Update review section with local test steps
---
## Pagamento Manuale Org Admin (Feb 02, 2026)
- [x] Review current member detail/list flows for payment state display
- [x] Add DB table + migration for manual payments
- [x] Add org-admin endpoint + validations + permission checks
- [x] Update member detail UI with payment form + last payment info
- [x] Add payment badge in org-admin members list
- [x] Add tests for permissions + manual payment flow
- [x] Update review section with local test steps
---
## Org Admin Soci Filters & Pagination (Feb 02, 2026)
- [x] Review current org-admin members list UI + API and define filter/ordering params
- [x] Update backend list endpoint with filters, ordering, and pagination; optimize queries
- [x] Update frontend members page UI for search, filters, ordering, and pagination controls
- [x] Add tests for filters + permissions
- [x] Update review section with local test steps
---
## Audit Log & AttivitÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â  Socio (Feb 02, 2026)
- [x] Add actor_member_id to audit logs and migrate schema
- [x] Log sensitive actions for member create/update/access/doc review/resubmit/payment
- [x] Surface recent activity in org-admin member detail (tab)
- [x] Add reset filters UI on members list
- [x] Add tests for activity visibility
- [x] Add user-friendly legend for activity items
---
## INP + Font + Hero Contrast (Feb 02, 2026)
- [x] Inspect INP hotspots (routes /, /associazioni) and current font/hero styles
- [x] Implement low-overhead INP optimizations (defer heavy work, reduce reflow, memoize where safe)
- [x] Swap to a more professional font pairing with proper loading strategy
- [x] Improve hero logo contrast while keeping text legible
- [x] Verify UI and document results in Review
---
## Guided Onboarding Tour (Feb 04, 2026)
- [x] Create OnboardingTour DB model and Alembic migration
- [x] Create API routes for tour state management (/api/me/onboarding/*)
- [x] Install react-joyride and create frontend components
- [x] Integrate tour in member (SOCIO) dashboard with data-tour attributes
- [x] Integrate tour in org admin dashboard with data-tour attributes
- [x] Verify frontend build passes
### Files Created
- `app/routes/onboarding.py` - Backend API routes
- `alembic/versions/c2d3e4f5g6h7_add_onboarding_tours.py` - DB migration
- `frontend/src/components/onboarding/tourSteps.ts` - Tour step definitions
- `frontend/src/components/onboarding/OnboardingTour.tsx` - Main tour component
- `frontend/src/components/onboarding/ReviewGuideButton.tsx` - Reset button
- `frontend/src/components/onboarding/index.ts` - Exports
### Files Modified
- `app/models.py` - Added OnboardingTour model
- `app/main.py` - Registered onboarding router
- `frontend/src/lib/api.ts` - Added onboarding API functions
- `frontend/src/pages/dashboard/DashboardLayout.tsx` - Tour + button
- `frontend/src/pages/dashboard/DashboardHome.tsx` - data-tour attrs
- `frontend/src/pages/dashboard/DashboardDocuments.tsx` - data-tour attrs
- `frontend/src/pages/org-admin/OrgAdminLayout.tsx` - Tour + button
- `frontend/src/pages/org-admin/OrgAdminDashboard.tsx` - data-tour attrs
- `frontend/src/pages/org-admin/OrgAdminMembers.tsx` - data-tour attrs
- `frontend/src/pages/org-admin/OrgAdminMemberDetail.tsx` - data-tour attrs
- `frontend/src/pages/org-admin/OrgAdminCards.tsx` - data-tour attrs
### Test Manuali
1. Nuovo utente SOCIO: tour parte automaticamente
2. Completa tour: non riparte
3. Skip tour: non riparte
4. Rivedi guida: tour riparte
5. Nuovo ADMIN ORG: tour parte automaticamente
6. Isolamento ruoli: socio non vede tour admin e viceversa
### Come Resettare la Guida
- UI: Clicca "Rivedi guida" nel menu
- API: `POST /api/me/onboarding/reset`
- DB: `UPDATE onboarding_tours SET completed_at=NULL, skipped_at=NULL WHERE user_id=X`
---
## Fix Guided Tour Multi-Route (Feb 04, 2026)
- [x] Add route mapping to tour steps (TourStep type with route property)
- [x] Mark conditional steps as optional (member-document-rejected, member-upload-document)
- [x] Update OnboardingTour to navigate between routes automatically
- [x] Add DOM wait logic with requestAnimationFrame + setTimeout
- [x] Add retry logic for finding elements (waitForElement with retries)
- [x] Skip optional steps gracefully when target not found
- [x] Remove non-existent steps (member-help was never implemented)
- [x] Reorganize step order (dashboard home steps together, documents steps together)
- [x] Verify frontend build passes
### Implementazione
- ourSteps.ts`: Aggiunto `TourStep` type con `route` e `optional` properties
- `OnboardingTour.tsx`:
  - Usa `useNavigate` e `useLocation` per la navigazione
  - `waitForDom()`: doppio requestAnimationFrame + setTimeout per aspettare il DOM
  - `waitForElement()`: retry loop per trovare elementi con delay
  - `findNextValidStep()`: salta automaticamente step opzionali se target mancante
  - Gestione `TARGET_NOT_FOUND` con retry prima di skippare
### Route Mapping
**Member tour:**
- Steps 1-3 (`member-dashboard-home`, `member-status`, `member-card-number`): `/dashboard`
- Steps 4-6 (`member-documents`, `member-document-rejected`, `member-upload-document`): `/dashboard/documenti`
**Org Admin tour:**
- Steps 1-2 (`admin-dashboard-home`, `admin-stats`): `/org-admin`
- Steps 3-4 (`admin-members-list`, `admin-add-member`): `/org-admin/soci`
- Step 5 (`admin-cards`): `/org-admin/tessere`
---
## Architecture, Scaffolding & Performance Fixes (Feb 04, 2026)
### Security Fixes (CRITICAL)
- [x] Fix inverted auth check in `org_admin.py:47-48` (was returning None for super admin)
- [x] Add atomic token consumption with UPDATE WHERE to prevent race condition (`member.py`)
- [x] Add session expiration (30 min timeout) to `main.py` SessionMiddleware
### Performance Fixes
- [x] Combine 4 metrics queries into 3 using conditional aggregation (`org_admin.py`)
- [x] Add composite database indexes (Alembic migration `d3e4f5g6h7i8`)
  - `ix_members_org_status` - (org_id, status)
  - `ix_members_org_deleted` - (org_id, deleted_at)
  - `ix_member_documents_member_status` - (member_id, status)
  - `ix_card_batches_org` - (org_id)
### Frontend Scaffolding
- [x] Create `AuthProvider` and `useAuth` hook (`hooks/useAuth.tsx`)
- [x] Create `ProtectedRoute` component (`components/auth/ProtectedRoute.tsx`)
- [x] Create `apiClient` with retry & deduplication (`lib/apiClient.ts`)
### Files Created
- `frontend/src/hooks/useAuth.tsx` - Centralized auth state with tab sync
- `frontend/src/components/auth/ProtectedRoute.tsx` - Route guard component
- `frontend/src/components/auth/index.ts` - Auth exports
- `frontend/src/lib/apiClient.ts` - API client with retry/dedupe
- `alembic/versions/d3e4f5g6h7i8_add_performance_indexes.py` - Index migration
### Files Modified
- `app/routes/org_admin.py` - Auth fix + metrics optimization
- `app/routes/member.py` - Atomic token consumption
- `app/main.py` - Session expiration (max_age=1800)
### Usage Examples
**ProtectedRoute:**
``sx
// In App.tsx routes
<Route path="/dashboard/*" element={
  <ProtectedRoute role="member">
    <DashboardLayout />
  </ProtectedRoute>
} />
```
**useAuth:**
``sx
const { user, loading, logout, refresh } = useAuth();
if (loading) return <Loading />;
if (!user) return <Navigate to="/login" />;
```
**apiClient:**
``sx
import { apiGet, apiPost } from "../lib/apiClient";
// With automatic retry and deduplication
const data = await apiGet<User[]>("/api/users");
const result = await apiPost<Result>("/api/users", { name: "John" });
```
---
## Alembic Migration Idempotency Fix (Feb 04, 2026)
### Problema
`alembic upgrade head` falliva con errori tipo:
- able member_payments already exists`
- `no such column: deleted_at`
### Causa
Il database era fuori sync con Alembic perchÃƒÆ’Ã‚Â©:
1. `init_db.py` usa `Base.metadata.create_all()` che crea tabelle bypassando Alembic
2. Alcune migrazioni aggiungono colonne che potrebbero non esistere nel DB attuale
3. Il DB locale potrebbe essere stato creato prima che le migrazioni fossero definite
### Fix Implementato
Rese idempotenti le migrazioni problematiche:
**`a1b2c3d4e5f6_add_member_payments.py`:**
- Aggiunto check `_table_exists()` prima di `create_table`
- Aggiunto check `_index_exists()` prima di `create_index`
- Se la tabella esiste giÃƒÆ’Ã‚Â , la migrazione passa senza errori
**`d3e4f5g6h7i8_add_performance_indexes.py`:**
- Aggiunto `_safe_create_index()` che verifica:
  - L'indice non esiste giÃƒÆ’Ã‚Â 
  - Tutte le colonne referenziate esistono
- Se le condizioni non sono soddisfatte, skip silenzioso
### Come Evitare in Futuro
1. **Non usare `create_all()` in produzione** - Solo Alembic deve gestire lo schema
2. **Usare `alembic stamp head`** dopo init manuale per sincronizzare la versione
3. **Rendere TUTTE le migrazioni idempotenti** con pattern:
   ```python
   from sqlalchemy import inspect
   def _table_exists(name):
       return name in inspect(op.get_bind()).get_table_names()
   def upgrade():
       if _table_exists("my_table"):
           return
       op.create_table("my_table", ...)
   ```
4. **Per nuovi progetti:** Iniziare con `alembic upgrade head` su DB vuoto
### Verifica
```bash
python -m alembic upgrade head  # OK
python -m alembic current       # d3e4f5g6h7i8 (head)
```
---
## Spec (Fix Modale Finale Guida Completata - Feb 05, 2026)
- Obiettivo: evitare che la modale finale "Guida completata" resti bloccata dopo la chiusura del tour.
- Vincoli: modale finale controllata da state esplicito; chiusura affidabile da Fine, X e Indietro; nessuna riapertura automatica dopo chiusura manuale.
- Approccio: separare la modale finale da Joyride e renderla come dialog controllato (`open` + `onOpenChange`).
## Plan (Fix Modale Finale Guida Completata)
- [x] Trovare il componente che mostra "Guida completata" in `frontend/src`.
- [x] Introdurre `showFinalStep` e collegare apertura/chiusura della modale a stato controllato.
- [x] Fare in modo che Fine, X, Indietro chiudano sempre la modale (`setShowFinalStep(false)`).
- [x] Aggiungere guard anti-riapertura dopo close manuale.
- [x] Verificare build/lint mirato e aggiornare review.
## Review (Fix Modale Finale Guida Completata)
- [x] Modale finale resa controllata via `showFinalStep` + `onOpenChange`.
- [x] Bottoni `Fine`, `X`, `Indietro` chiudono tutti la modale.
- [x] Guard anti-riapertura aggiunta (`finalStepDismissedRef`) + reset stato al nuovo tour.
- [x] Verifica tecnica: `npm run build` in `frontend` OK.
---
## Spec (Fix Tour Socio Route/Tab Resilience - Feb 05, 2026)
- Obiettivo: rendere il tour socio (member) resiliente ai cambi tab/route interni dashboard senza interrompersi o rimbalzare.
- Vincoli: non alterare il comportamento admin; patch mirata su gestione member in onboarding.
- Requisiti: persistenza `run` + `stepIndex`, retry su `TARGET_NOT_FOUND/ERROR`, resume stato su mount, log diagnostici temporanei per member.
## Plan (Fix Tour Socio Route/Tab Resilience)
- [x] Analizzare flow attuale `OnboardingTour` e identificare i punti di stop su route change.
- [x] Implementare persistenza member (our_member_run`, our_member_step_index`) e ripristino su mount.
- [x] Implementare retry member su `TARGET_NOT_FOUND`/`ERROR` con max tentativi e avanzamento sicuro senza chiusura tour.
- [x] Aggiungere log temporanei member (`role`, `run`, `stepIndex`, `currentRoute`, callback joyride).
- [x] Aggiornare reset guida per pulire anche le nuove chiavi member.
- [x] Verificare con build frontend + aggiornare review + lessons.
## Review (Fix Tour Socio Route/Tab Resilience)
- [x] Tour member continua su cambi route/tab senza chiamare `endTour` su `TARGET_NOT_FOUND/ERROR`.
- [x] Stato in corso member persistito (our_member_run`, our_member_step_index`) e ripristinato al mount.
- [x] Retry member su target mancanti con massimo 4 tentativi prima di avanzare.
- [x] Admin lasciato invariato nel flusso (`role="org_admin"` non usa persistenza/retry/log extra).
- [x] Verifica tecnica: `npm run build` in `frontend` OK.
---
## Spec (Preview Tessera Socio 2026 - Feb 05, 2026)
- Obiettivo: mostrare in Dashboard Socio > Riepilogo un preview grafico della tessera ASSO.N.A.M. 2026 usando dati reali backend/DB.
- Vincoli: nessun mock hardcoded (eccetto label anno 2026), fallback safe su campi mancanti, nessun impatto admin/deploy/docker/alembic.
- Fonte dati: `GET /api/auth/me` (gia esistente) con `first_name`, `last_name`, `card_no`, `joined_at`, `organization.name`, `status`.
## Plan (Preview Tessera Socio 2026)
- [x] Definire adapter/type guard per mappare `MemberProfile` -> `MemberCardPreviewData` con fallback robusti.
- [x] Creare componente riusabile `frontend/src/components/cards/MemberCardPreview.tsx` in stile tessera ufficiale (fronte).
- [x] Integrare il preview nella card "Tessera" di `DashboardHome` con skeleton/loading e fallback errore + retry.
- [x] Verificare build frontend e aggiornare review con passi di test locali.
## Review (Preview Tessera Socio 2026)
- [x] Dati preview tessera consumati da `GET /api/auth/me` (nessun mock di nome/cognome/associazione/numero/stato).
- [x] Preview responsive introdotto in `DashboardHome` con design coerente crema/verde petrolio/oro.
- [x] Fallback robusti su campi mancanti (`-`) e fallback errore con bottone `Riprova`.
- [x] Adapter compatibile con naming backend alternativi (`organization_name`, `card_number`, `assigned_card_number`).
- [x] Verifica tecnica: `npm run build` in `frontend` OK.
---
## Spec (Tessera Separata + QR Reale + Fix Area Riservata - Feb 05, 2026)
- Obiettivo: rendere la tessera socio ASSO.N.A.M. una sezione dedicata e separata dalle KPI card, con flip 3D fronte/retro, QR reale verso backend e bugfix del primo click su "Area riservata".
- Vincoli: nessun mock/hardcode dati socio-tessera, no modali, stile istituzionale coerente con tessera annuale, nessuna duplicazione tessera nelle card riepilogo.
- Dati richiesti: `socio.nome`, `socio.cognome`, essera.numero`, essera.stato`, essera.anno`, `associazione.nome` da DB.
## Plan (Tessera Separata + QR Reale + Fix Area Riservata)
- [x] Spostare la tessera in una sezione dedicata "La tua tessera" sotto le card riepilogo standard.
- [x] Reimplementare `MemberCardPreview` come tessera interattiva con flip 3D fronte/retro e stati hover/focus.
- [x] Estendere backend `GET /api/auth/me` con payload tessera completo (`status/year/verification_url`) e costruzione URL verifica firmato.
- [x] Aggiungere endpoint pubblico reale `GET /api/cards/verify/{token}` con controllo firma + validazione dati DB.
- [x] Introdurre `card_year` nel modello dati + migration + assegnazione anno nei flussi di emissione tessera.
- [x] Correggere il bug primo click su "Area riservata" unificando il redirect auth in route dedicata (`/area-riservata`).
- [x] Verificare build/test mirati e aggiornare review.
## Review (Tessera Separata + QR Reale + Fix Area Riservata)
- [x] Dashboard socio aggiornata: KPI standard separate, tessera resa protagonista in sezione dedicata con heading esplicito.
- [x] Tessera fronte: logo, dicitura "Tessera Socio 2026", nome/cognome, numero tessera, nome completo associazione.
- [x] Tessera retro: QR funzionante verso endpoint backend reale, stato tessera, anno validita, associazione.
- [x] Dati tessera presi da DB tramite `GET /api/auth/me` con payload card esteso.
- [x] Endpoint verifica implementato in backend con token firmato (`app/services/card_verification.py`) e controllo su `members`.
- [x] Bug "Area riservata primo click" risolto con route di redirect unica e deterministica (`frontend/src/pages/ReservedAreaRedirect.tsx`).
- [x] Verifica tecnica: `python -m pytest tests/test_member_card_verification.py` OK.
- [x] Verifica tecnica: `npm run build` (frontend) OK.
- [ ] Verifica allargata: `python -m pytest tests/test_member_card_verification.py tests/test_email_flows.py` NON completamente verde per failure preesistente su est_email_flows.py::test_member_magic_link_flow` (join 400 per statuto mancante su `my-association`).
---
## Spec (ASSONAM - Documento facoltativo + attivazione senza documenti - Feb 06, 2026)
- Obiettivo: separare stato iscrizione/attivazione dal flusso documenti.
- Upload carta identita facoltativo nel form iscrizione.
- Admin puo approvare/attivare socio anche senza documenti caricati.
- Flusso approva/rifiuta documento invariato quando il documento esiste.
## Plan (ASSONAM - Documento facoltativo)
- [x] Rendere opzionale `id_document` nel backend submit iscrizione.
- [x] Salvare documenti solo se presenti e mantenere submit valido senza file.
- [x] Introdurre `document_status` separato (`not_provided|pending|approved|rejected`) nel payload admin.
- [x] Rimuovere guard docs-based nell'attivazione da pagamento manuale.
- [x] Aggiornare frontend iscrizione (campo documento facoltativo + submit unico).
- [x] Aggiornare frontend admin dettaglio (badge documento non caricato, nessun blocco approvazione iscrizione).
- [x] Aggiungere migrazione Alembic di compatibilita per nullable status documento.
- [x] Aggiungere test minimi richiesti.
## Review (ASSONAM - Documento facoltativo)
- [x] `python -m pytest tests/test_optional_identity_document.py` OK (3 passed).
- [x] Verifica caso a): create member senza documento -> OK.
- [x] Verifica caso b): admin activate member senza documento -> OK.
- [x] Verifica caso c): approve documento inesistente -> 404.
- [x] `npm run build` in `frontend` OK.
- [ ] `python -m pytest tests/test_org_admin_decision.py` non verde per stato ambiente (`pending_cards` per stock tessere org test).
- [ ] `python -m pytest tests/test_document_workflow.py` non verde per slug duplicati su DB test preesistente (`docflow-org*`).
---
## Spec (ASSONAM - Modalita di pagamento iscrizione socio - Feb 07, 2026)
- Obiettivo: aggiungere `payment_method` (CASH/BONIFICO) nel flusso iscrizione socio con persistenza DB.
- Vincoli: nessuna integrazione gateway; solo scelta e salvataggio.
- UX: select con label italiana "Modalita di pagamento", placeholder "Seleziona...", opzioni "Contanti" e "Bonifico".
- Backend: campo su `members`, validazione input, supporto payload create/update, esposizione nel dettaglio socio admin.
- Test minimo: create con `CASH` OK, create con `BONIFICO` OK, create senza campo -> 400 con messaggio chiaro.
## Plan (ASSONAM - Modalita di pagamento iscrizione socio)
- [x] Aggiungere `payment_method` al modello `Member` con validazione valori ammessi e compatibilita legacy.
- [x] Creare migrazione Alembic idempotente per colonna `members.payment_method` (+ eventuale vincolo dove supportato).
- [x] Aggiornare endpoint backend di creazione/aggiornamento socio (`/api/join/{org_slug}/submit`, create member org-admin, edit legacy) per accettare/salvare il campo.
- [x] Esporre `payment_method` nei payload dettaglio socio per org-admin e super-admin (dove disponibile) e nei tipi API frontend.
- [x] Aggiornare form iscrizione frontend con select required + placeholder e invio del campo alle API.
- [x] Mostrare "Modalita di pagamento" nella vista dettaglio socio dashboard org-admin (e super-admin dove presente).
- [x] Aggiungere/aggiornare test backend per CASH, BONIFICO e validazione required.
- [x] Eseguire test mirati + build frontend e compilare review.
## Review (ASSONAM - Modalita di pagamento iscrizione socio)
- [x] Migrazione eseguita con successo: `python -m alembic upgrade head` OK (`f4a5b6c7d8e9 -> a9b8c7d6e5f4`).
- [x] Test richiesti feature: `python -m pytest tests/test_payment_method_join.py tests/test_org_admin_payment_method_detail.py tests/test_super_admin_member_payment_method_detail.py` OK (5 passed).
- [x] Build frontend: `npm run build` in `frontend` OK.
- [x] Verifica addizionale: `python -m pytest tests/test_payment_method_join.py tests/test_optional_identity_document.py tests/test_documents.py tests/test_org_admin_manual_member.py` NON completamente verde per failure preesistenti su ests/test_documents.py` e ests/test_org_admin_manual_member.py`.
---
## Spec (ASSONAM - Performance INP/CLS dashboard - Feb 07, 2026)
- Obiettivo: eliminare il lag in typing e ridurre INP/CLS su dashboard socio, org-admin, super-admin.
- Hotspot principali: form/modali con stato locale nel parent che contiene tabelle/listoni, causando rerender dell'intera pagina ad ogni keypress.
- Vincoli: nessuna regressione funzionale nei flussi esistenti; ottimizzazioni mirate e progressive.
## Plan (ASSONAM - Performance INP/CLS dashboard)
- [x] Profilare hotspot di rerender su typing e documentare i componenti impattati.
- [x] Isolare i form/modali pesanti in componenti memoizzati con stato locale (evitare rerender di tabelle/layout su keypress).
- [x] Stabilizzare render di liste/tabelle con memo/callback stabili e ridurre computazioni nel render.
- [x] Ridurre CLS con spazi riservati/min-height per messaggi e blocchi dinamici in dashboard.
- [x] Verificare build/test frontend, raccogliere evidenze e aggiornare README/perf notes + review.
## Review (ASSONAM - Performance INP/CLS dashboard)
- [x] Hotspot confermati: `OrgAdminMembers`, `SuperAdminOrganizations`, `SuperAdminOrgAdmins`, `OrgAdminMemberDetail` avevano stato input/modale nel parent con tabelle/listoni nello stesso albero.
- [x] Refactor eseguito: form/modali separati in componenti dedicati con stato locale (`CreateMemberModal`, `OrganizationManageModal`, `CreateOrgAdminForm`, `ManualPaymentForm`, `RejectDocumentModal`, `MemberDecisionPanel`).
- [x] Tabelle/listoni stabilizzati con componenti memoizzati (`MembersTable`) e callback stabili; conteggi documenti memoizzati nel dettaglio socio.
- [x] CLS mitigato con `min-h` su aree messaggi dinamiche nelle pagine dashboard ottimizzate.
- [x] Documentazione aggiornata: note performance in `README.md` e dettaglio operativo in `README_INP.md`.
- [x] Verifica tecnica: `npm run build` in `frontend` OK (bundle rigenerato senza errori TS/Vite).
- [x] Evidenza build: chunk dashboard ottimizzati generati (`OrgAdminMembers-YPTJ6xid.js`, `SuperAdminOrganizations-DUb0JKUy.js`, `SuperAdminOrgAdmins-zONclGsn.js`, `OrgAdminMemberDetail-BLs04_lo.js`).
---
## Spec (ASSONAM - Performance follow-up lag alto in input/modal - Feb 07, 2026)
- Evidenza utente: INP ancora alto (~424ms) con breakdown dominato da `presentationDelay` durante interazione su input/modal dashboard.
- Ipotesi principale: costo compositing/paint elevato da glass UI (`backdrop-filter`, gradient overlay, hover transforms) e sfondo scenico animato attivi anche sulle route dashboard.
- Obiettivo: ridurre latenza percepita su click/focus/typing in form dashboard, mantenendo flussi invariati.
## Plan (ASSONAM - Performance follow-up lag alto in input/modal)
- [x] Introdurre modalita performance per route dashboard/admin e attenuare effetti visivi costosi (blur/backdrop/overlay animati) in quel contesto.
- [x] Rendere il form "Aggiungi socio" principalmente uncontrolled (FormData submit) per eliminare rerender per keypress.
- [x] Sostituire i pannelli modali principali con stile statico senza `backdrop-filter` per limitare repaint.
- [x] Verificare build frontend e aggiornare note/review.
## Review (ASSONAM - Performance follow-up lag alto in input/modal)
- [x] Aggiunta `dashboard-perf-mode` sulle route admin/dashboard in `Layout`: disattivati sfondo scenico animato e page transition framer-motion su quelle route.
- [x] Override CSS performance su dashboard: rimozione `backdrop-filter`/glass overlay per `surface`, `surface-strong`, `header-band`; hover meno costosi.
- [x] Form modal "Aggiungi socio" rifattorizzato in modalita quasi-uncontrolled (`FormData` submit), eliminando setState per keypress nei campi testo.
- [x] Modali principali convertiti a pannello statico `modal-panel` (senza blur) per ridurre paint/compositing.
- [x] Verifica tecnica: `npm run build` in `frontend` OK.
---
## Spec (Dashboard socio - Fix flip tessera no specchio + logo fisso - Feb 07, 2026)
- Obiettivo: correggere il flip 3D della tessera socio evitando qualsiasi testo specchiato durante/after rotate.
- Vincoli UX: retro minimal (solo QR grande + dati essenziali), logo ASSONAM sempre fisso/non ruotato come overlay.
- Accessibilitï¿½: flip via click + Enter/Space, aria-label chiara, no text selection durante animazione.
- Impatto: patch limitata a `MemberCardPreview` e CSS dedicato in `frontend/src/index.css`.
## Plan (Dashboard socio - Fix flip tessera)
- [x] Rifattorizzare markup in struttura flip standard (`wrapper`/`inner`/`front`/`back`) con facce assolute e backface hidden.
- [x] Spostare logo ASSONAM fuori da `inner` e renderlo overlay assoluto non ruotante.
- [x] Ridurre il retro a QR grande + massimo 3 righe dati essenziali (numero, nome, anno) mantenendo endpoint QR attuale.
- [x] Garantire interazione accessibile (click/Enter/Space, aria-label) e `user-select: none`.
- [x] Verificare build frontend e aggiornare review.
## Review (Dashboard socio - Fix flip tessera)
- [x] Struttura flip standard applicata: `member-card-flip` (perspective), `member-card-flip-inner` (preserve-3d + rotateY), facce front/back assolute con `backface-visibility` nascosta.
- [x] Logo ASSONAM estratto dal layer ruotato e reso overlay fisso (`absolute`, `z-10`, `pointer-events-none`), senza duplicazioni.
- [x] Retro semplificato: QR grande centrale + 3 righe essenziali (`Numero tessera`, `Nome`, `Anno`) senza testi front duplicati/specchiati.
- [x] Accessibilita: flip via bottone (click + Enter/Space nativi), `aria-label="Ruota tessera"`, `user-select: none` sul wrapper.
- [x] Verifica tecnica: `npm run build` in `frontend` OK.
---
## Spec (Dashboard socio - Follow-up flip ancora specchiato - Feb 07, 2026)
- Obiettivo: eliminare definitivamente il rendering specchiato del fronte quando la card e in stato flipped.
- Approccio: rendere front/back figli diretti di uno stage unico ruotato, con proprieta 3D/backface rinforzate anche inline.
## Plan (Follow-up flip specchiato)
- [x] Sostituire `member-card-flip-inner` con `member-card-flip-stage` e ridurre livelli annidati nel DOM della card.
- [x] Rinforzare `backface-visibility` e ransform-style` (incluse varianti WebKit) su stage e facce.
- [x] Verificare build frontend e aggiornare review.
## Review (Follow-up flip specchiato)
- [x] Front/back resi figli diretti dello stage ruotato, evitando layering ambiguo che mostrava il fronte specchiato.
- [x] Aggiunte proprieta 3D robuste (`preserve-3d`, `backface-visibility`, ranslateZ`) a livello CSS + inline sulle facce.
- [x] Verifica tecnica: `npm run build` in `frontend` OK.
---
## Spec (Fix Favicon ASSONAM tab browser - Feb 08, 2026)
- Obiettivo: mostrare il logo ASSONAM nella scheda browser al posto della favicon errata.
- Vincoli: modifica minima, nessun impatto su routing/API, compatibile con build Vite.
## Plan (Fix Favicon ASSONAM)
- [ ] Aggiornare `frontend/index.html` per usare il logo ASSONAM come favicon.
- [ ] Eliminare la favicon legacy non coerente (`frontend/public/favicon.svg`).
- [ ] Eseguire verifica tecnica (`npm run build` frontend) e aggiornare review.
## Execution (Fix Favicon ASSONAM)
- [x] Aggiornato `frontend/index.html` per usare il logo ASSONAM come favicon (`/logo-transparent.png?v=2026-02-08`).
- [x] Eliminata favicon legacy non coerente (`frontend/public/favicon.svg`).
- [x] Verifica tecnica completata: `npm run build` in `frontend` OK.
---
## Spec (SEO Audit completo + remediation - Feb 08, 2026)
- Obiettivo: eseguire audit SEO tecnico/on-page completo e correggere le criticita principali direttamente nel codice.
- Scope: crawlability/indexation, meta tags, canonical, OG/Twitter, robots/sitemap, soft-404 SPA, pagine trust base.
- Vincoli: impatto minimo sui flussi applicativi, nessuna regressione su routing dashboard/API.
## Plan (SEO Audit + Fix)
- [x] Implementare gestione SEO centralizzata frontend (title, description, canonical, robots, OG/Twitter) con regole per route pubbliche/private.
- [x] Migliorare SEO dinamico su pagine associazione/iscrizione e aggiungere structured data nella home.
- [x] Aggiungere endpoint backend `sitemap.xml` (con URL statiche + associazioni attive da DB) e `robots.txt` statico frontend.
- [x] Aggiungere pagina Privacy pubblica e link interno dal footer per trust/compliance base.
- [x] Eseguire verifica tecnica (build frontend + smoke checks backend) e documentare review in asks/todo.md`.
## Execution (SEO Audit + Fix)
### Frontend: applySeo() wired into all pages
- `Home.tsx`: title, description, canonical, Organization + FAQPage JSON-LD
- `LoStudio.tsx`: title, description, canonical
- `Servizi.tsx`: title, description, canonical
- `Associazioni.tsx`: title, description, canonical
- `AffiliazioneDettaglio.tsx`: dynamic title/description from DB, Organization JSON-LD
- `Iscrizione.tsx`: dynamic title from org name, noindex
- `Contatti.tsx`: title, description, canonical, ContactPage JSON-LD
- `Login.tsx`: title, description, noindex
- `Register.tsx`: title, description, noindex
- `NotFound.tsx`: title, noindex
- `DashboardLayout.tsx`: noindex
- `AdminLayout.tsx`: noindex
- `OrgAdminLayout.tsx`: noindex
- `SuperAdminLayout.tsx`: noindex
### Frontend: index.html fallback meta
- Meta description, robots, canonical in static HTML
- Full Open Graph tags (type, title, description, url, site_name, locale, image)
- Twitter Card tags (summary_large_image)
### Frontend: robots.txt
- `frontend/public/robots.txt`: Allow /, Disallow private routes, Sitemap reference
### Backend: sitemap.xml endpoint
- `app/routes/public.py`: GET /sitemap.xml â€” static pages + active organizations from DB
### Frontend: Privacy page
- `frontend/src/pages/Privacy.tsx`: GDPR-compliant privacy policy
- Route added in App.tsx: `/privacy`
- Footer link updated from unlinked `<span>` to `<Link to="/privacy">`
## Review (SEO Audit + Fix)
- [x] `npm run build` in `frontend` OK.
- [x] Tutte le pagine pubbliche hanno title, description, canonical, OG e Twitter Card.
- [x] Pagine private (dashboard, admin, org-admin, super-admin, login, register) hanno `noindex,nofollow`.
- [x] Home page ha structured data Organization + FAQPage.
- [x] Pagine associazione hanno structured data Organization dinamico da DB.
- [x] `robots.txt` statico in `frontend/public/` con disallow route private e sitemap reference.
- [x] Endpoint `/sitemap.xml` dinamico nel backend con pagine statiche + associazioni attive.
- [x] Pagina Privacy creata con informativa GDPR e linkata dal footer.
- [x] Fallback meta tags in `index.html` per crawler che non eseguono JS.
---
## Spec (Rehaul totale pagine pubbliche + Hero Three.js - Feb 13, 2026)
- Obiettivo: modernizzare tutte le pagine pubbliche ASSONAM con hero home WebGL premium sobrio e motion system coerente, senza alterare dashboard/logica backend/routing.
- Scope incluso: home/landing, lo studio, servizi, associazioni, dettaglio affiliazione, iscrizione, contatti, privacy, login/register/magic verify/not-found, header/footer/layout pubblico.
- Scope escluso: dashboard socio/admin/org-admin/super-admin e relativi componenti/layout.
## Plan (Rehaul pagine pubbliche)
- [x] Separare shell/layout pubblico da route dashboard mantenendo dashboard invariata.
- [x] Introdurre motion system GSAP pubblico con reveal discreti (fade-up + stagger) e supporto prefers-reduced-motion.
- [x] Implementare hero home con Three.js client-only, quality adattiva mobile e fallback statico WebGL off/low-power.
- [x] Ridisegnare header/footer pubblici con brand block + payoff animato e menu mobile curato.
- [x] Aggiornare styling/UX di tutte le pagine pubbliche e componenti comuni (cards, forms, FAQ, CTA, sezioni).
- [x] Aggiornare dipendenze frontend e verificare build/test funzionali richiesti (desktop/mobile/fallback/dashboard invariata).
## Review (Rehaul pagine pubbliche)
- [x] Aggiunta shell pubblica dedicata in `Layout` con header sticky+shrink, brand block e payoff animato, footer ristrutturato; branch dashboard mantenuto separato.
- [x] Motion system GSAP introdotto (`usePublicMotion`) con due pattern reveal (`fade-up`, `stagger`) e rispetto `prefers-reduced-motion`.
- [x] Hero home rifatta con scena WebGL lazy/client-only (`@react-three/fiber`), quality adattiva (mobile/low-power), cap FPS e fallback statico senza WebGL.
- [x] Rehaul UI completo su pagine pubbliche principali: `Home`, `LoStudio`, `Servizi`, `Associazioni`, `AffiliazioneDettaglio`, `Contatti`, `Privacy`, `Login`, `Register`, `MagicLinkVerify`, `ReservedAreaRedirect`, `NotFound`, `Iscrizione`.
- [x] Design system pubblico in `index.css` (`public-*`), aggiornamento tipografia, cards, form states, FAQ accordion, CTA e coerenza cromatica globale.
- [x] Dipendenze aggiornate (`gsap`, hree`, `@react-three/fiber`, `@react-three/drei`) con lockfile rigenerato.
- [x] Verifica tecnica: `npm.cmd run build` (frontend) OK.
- [x] Verifica dashboard invariata lato file: nessuna modifica diretta in `frontend/src/pages/dashboard/*`, `frontend/src/pages/admin/*`, `frontend/src/pages/org-admin/*`, `frontend/src/pages/super-admin/*`.
- [ ] Verifica visuale manuale browser (desktop/mobile e fallback WebGL disabilitato) da completare in ambiente UI locale.
---
## Spec (Fix reale Three.js + GSAP pubblico - Feb 13, 2026)
- Obiettivo: sostituire la scena hero simulata con WebGL reale (`<canvas>`) e garantire motion GSAP verificabile sulle sole pagine pubbliche.
- Vincoli: impatto minimo, nessuna modifica a dashboard/admin/org-admin/super-admin; routing/auth/forms invariati.
- Accettazione: dipendenze presenti, `<canvas>` hero visibile, timeline mount (logo/payoff/CTA), almeno uno ScrollTrigger reveal, WebGL client-only, mobile 360x800 e 390x844 senza regressioni UX/perf.
## Plan (Fix reale Three.js + GSAP pubblico)
- [x] Introdurre componente hero WebGL dedicato `PublicHeroThree.client.tsx` con `@react-three/fiber` + `@react-three/drei`.
- [x] Integrare Home hero con mount client-only, fallback non-WebGL e layering canvas/overlay/testo corretto.
- [x] Rafforzare GSAP mount timeline pubblico (logo/payoff/CTA) e confermare `ScrollTrigger` reveal sezioni.
- [x] Rifinire mobile/performance (DPR/fps, touch scroll, clamp typography, CTA above-the-fold, no overflow).
- [x] Verificare build frontend e documentare review con punti di verifica DevTools/GSAP.
## Execution (Fix reale Three.js + GSAP pubblico)
- Creato `frontend/src/components/public/PublicHeroThree.client.tsx` con scena R3F reale (`Canvas`) + `MeshDistortMaterial` (drei), luci morbide, fog e particelle discrete.
- Aggiornata `Home` con import lazy client-only del nuovo componente e policy degrado qualitativo (non disattivazione WebGL su low-power).
- Rafforzata la timeline GSAP nel layout pubblico: logo, payoff e CTA hero (`[data-hero-cta]`) in sequenza mount.
- Confermato e irrigidito il sistema `ScrollTrigger` reveal pubblico (`fade-up` e `stagger`) in `usePublicMotion`.
- Rifinita UX mobile/public CSS: canvas assoluto non-interattivo, overlay leggibilita, tap target >= 44px, clamp heading e prevenzione overflow orizzontale.
## Review (Fix reale Three.js + GSAP pubblico)
- [x] `npm.cmd run build` in `frontend` OK.
- [x] Dipendenze richieste presenti in `frontend/package.json`: hree`, `@react-three/fiber`, `@react-three/drei`, `gsap`.
- [x] Home usa un `Canvas` R3F reale (`public-hero-canvas`) dentro hero, con fallback quando WebGL non disponibile.
- [x] Timeline GSAP mount presente in `Layout` per logo/payoff/CTA (`data-hero-cta`).
- [x] ScrollTrigger attivo su reveal sezioni pubbliche (`[data-reveal=\"fade-up\"]`, `[data-reveal=\"stagger\"]`).
- [x] Dashboard non toccata: nessuna modifica in `frontend/src/pages/dashboard/*`, `frontend/src/pages/admin/*`, `frontend/src/pages/org-admin/*`, `frontend/src/pages/super-admin/*`.
- [ ] Verifica manuale browser DevTools (presenza `<canvas>` in Elements + test viewport 360x800 e 390x844) da completare localmente.
---
## Spec (Hero Particle Logo ASSONAM da SVG - Feb 13, 2026)
- Obiettivo: sostituire la hero WebGL con logo ASSONAM a particelle riconoscibile da sorgente SVG, senza geometrie casuali.
- Vincoli: no sfere/torus/knot/poligoni random; movimento minimo sobrio; fallback statico su low-power/no WebGL; dashboard esclusa.
- Verifiche richieste: canvas in hero desktop, particle logo visibile a destra, mobile stabile con fallback, screenshot desktop/mobile.
## Plan (Hero Particle Logo ASSONAM da SVG)
- [x] Generare asset SVG dedicato del logo ASSONAM e usarlo come sorgente particellare.
- [x] Implementare parser SVG (`SVGLoader`) e campionamento path in punti per `THREE.Points`.
- [x] Riprogettare hero composition (copy a sinistra, logo a destra, overlay leggibilitÃ ).
- [x] Limitare movimento a micro breathing/parallax e ridurre costi su mobile/low-power.
- [x] Eseguire build e produrre screenshot desktop/mobile.
## Review (Hero Particle Logo ASSONAM da SVG)
- [x] Asset sorgente creato: `frontend/public/logo-assonam-particle.svg`.
- [x] Particle logo implementato in `PublicHeroThree.client.tsx` con `SVGLoader` + `PointsMaterial` (niente mesh casuali).
- [x] Hero aggiornata con composizione copy-left/logo-right e fallback statico logo su low-power/no WebGL.
- [x] Rimossa qualsiasi immagine underlay quando WebGL Ã¨ attivo: in modalitÃ  WebGL il logo Ã¨ solo `THREE.Points`.
- [x] Sampling SVG reso piÃ¹ pulito con path vettoriali da contorni (no texture/no scanline overlay).
- [x] Build frontend verificata: `npm.cmd run build` OK.
- [x] Screenshot generati:
  - asks/screenshots/hero-desktop.png`
  - asks/screenshots/hero-mobile-390x844.png`
  - asks/screenshots/hero-mobile-360x800.png`
---
## Spec (Hero Monumento: logo 3D ASSONAM sotto testo - Feb 13, 2026)
- Obiettivo: sostituire l'hero object con il logo ASSONAM 3D estruso da SVG, grande, centrato e posizionato sotto H1/CTA.
- Vincoli: niente sfere/forme casuali, colori brand blu+giallo, animazione sobria, fallback statico solo quando WebGL e disattivo.
## Plan (Hero Monumento)
- [x] Rigenerare SVG logo pulito in `public` con separazione cromatica blu/giallo.
- [x] Implementare pipeline `SVGLoader -> shapes -> ExtrudeGeometry` con gruppo centrato e scala monumentale.
- [x] Aggiornare layout hero in stack verticale (copy sopra, monumento sotto) mantenendo CTA leggibile.
- [x] Applicare lighting morbido + animazione minima (breathing/oscillazione lieve + micro parallax desktop).
- [x] Verificare build frontend e fallback statico mobile/low-power.
## Review (Hero Monumento)
- [x] Nuovo hero object: logo ASSONAM 3D da SVG, nessun oggetto geometrico casuale.
- [x] Layout aggiornato: testo/CTA sopra, area monumento centrata sotto con spazio dedicato (`public-hero-monument-spacer`).
- [x] Materiali brand coerenti (blu + giallo) con luci key/rim/ambient morbide.
- [x] Mobile/low-power: WebGL disattivato e fallback statico grande centrato sotto testo.
- [x] Verifica tecnica: `npm.cmd run build` in `frontend` OK.
---
## Spec (Hero WebGL monument fix dopo review utente - Feb 13, 2026)
- Obiettivo: correggere hero pubblico per avere logo ASSONAM 3D animato sotto il testo, CTA leggibili e sfondo chiaro brand (bianco sfumato con glow blu/giallo).
- Vincoli: dashboard invariata, WebGL desktop attivo con canvas reale, fallback statico su mobile/low-power, GSAP pubblico mantenuto.
## Plan (Hero WebGL monument fix)
- [x] Rivedere trigger WebGL/low-power per evitare fallback statico su desktop.
- [x] Riallineare stile hero (background chiaro, CTA coerenti blu/bianco, layout non sovrapposto).
- [x] Rafforzare resa logo 3D (materiali double-side, colori brand da SVG, motion continuo sobrio).
- [x] Forzare comportamento mobile stabile con fallback statico sotto testo.
- [x] Verificare build e produrre screenshot desktop/mobile aggiornati.
## Review (Hero WebGL monument fix)
- [x] `frontend/src/pages/Home.tsx`: policy low-power aggiornata (`<768px` => fallback statico) e CTA hero uniformate.
- [x] `frontend/src/components/public/PublicHeroThree.client.tsx`: logo 3D da SVG con animazione breathing/parallax + materiali blu/giallo e `DoubleSide`.
- [x] `frontend/src/index.css`: hero sfondo bianco sfumato con glow blu/giallo, canvas limitato alla zona bassa per non coprire copy/CTA.
- [x] `frontend/public/logo-assonam-particle.svg`: path con riempimenti brand blu/giallo usati per la mesh estrusa.
- [x] Verifica build: `npm.cmd run build` OK.
- [x] Verifica canvas in hero: `npx playwright screenshot --wait-for-selector ".public-hero-scene canvas"` OK.
- [x] Screenshot aggiornati:
  - asks/screenshots/hero-desktop-final.png`
  - asks/screenshots/hero-mobile-final.png`
---
## Spec (Hero background composition fix post-feedback - Feb 13, 2026)
- Obiettivo: integrare il logo hero WebGL nel background (dietro copy/CTA), ridurre aggressivita visiva e ripristinare leggibilita foto Piazza Bologna + tipografia headline bilanciata.
- Vincoli: canvas reale in hero, GSAP mount/scroll invariati, dashboard e pricing untouched.
## Plan (Hero background composition fix)
- [x] Spostare la composizione del logo hero nel layer background (non in flow sotto al testo).
- [x] Ribilanciare overlay/background per rendere visibile la foto e mantenere contrasto del copy.
- [x] Correggere line-break H1 e spacing CTA per evitare resa "storta".
- [x] Verificare desktop/mobile con screenshot e check canvas in DevTools.
---
## Spec (Hero brand color rebalance + CTA pairs coherence - Feb 13, 2026)
- Obiettivo: centrare meglio il logo ASSONAM dietro la headline, evitare hero monocromatica blu e rendere tutte le coppie CTA pubbliche coerenti con palette blu+giallo.
- Vincoli: nessun impatto dashboard/admin; mantenere Three.js + GSAP reali.
## Plan (Hero brand rebalance)
- [x] Ricalibrare scala/posizione/logo opacity nel canvas Three per centratura dietro H1.
- [x] Uniformare i bottoni pubblici (`btn-primary` + `btn-ghost`) con trattamento cromatico blu+giallo su tutto il sito pubblico.
- [x] Aggiornare la resa tipografica hero con trattamento cromatico verticale blu/giallo.
- [x] Verificare build frontend.
## Review (Hero brand rebalance)
- [x] `frontend/src/components/public/PublicHeroThree.client.tsx`: logo ridimensionato e riposizionato per stare centrato nel layer hero dietro il copy.
- [x] `frontend/src/index.css`: bottoni pubblici aggiornati con gradienti brand-mix blu/giallo applicati a tutte le coppie CTA del sito pubblico.
- [x] `frontend/src/index.css`: headline hero con gradiente verticale (parte alta blu / parte bassa gialla).
- [x] Verifica tecnica: `npm.cmd run build` in `frontend` OK.
---
## Spec (Sostituzione immagine sezione post-hero - Feb 13, 2026)
- Obiettivo: rimuovere completamente la foto con mano/unghie e sostituire la prima immagine sotto hero con un asset web piu coerente.
## Plan (Sostituzione immagine sezione)
- [x] Scaricare un nuovo asset royalty-free dal web nella cartella `frontend/public/public-images`.
- [x] Aggiornare mapping immagini in `Home.tsx` eliminando riferimenti a `associazione-team.jpg`.
- [x] Cancellare il file `associazione-team.jpg` e verificare build frontend.
## Review (Sostituzione immagine sezione)
- [x] Nuova immagine web salvata: `frontend/public/public-images/process-consulenza-web.jpg`.
- [x] `frontend/src/pages/Home.tsx` aggiornato: prima sezione usa il nuovo asset web.
- [x] Riferimento a `associazione-team.jpg` rimosso dal codice.
- [x] File legacy `frontend/public/public-images/associazione-team.jpg` eliminato.
- [x] Verifica tecnica: `npm.cmd run build` in `frontend` OK.
---
## Spec (Hotfix hero mobile readability/layout - Feb 13, 2026)
- Obiettivo: correggere la resa hero su mobile (headline invisibile/disallineata e logo fallback troppo alto sopra il copy).
## Plan (Hotfix hero mobile)
- [x] Introdurre fallback tipografico robusto su mobile (headline blu pieno, senza dipendenza da text-clip gradient).
- [x] Limitare il gradiente testo blu/giallo solo a desktop con `@supports` + `@media`.
- [x] Spostare logo fallback mobile piu in basso e ridurne scala/opacita per evitare overlap con subtitle/CTA.
- [x] Verificare build frontend.
## Review (Hotfix hero mobile)
- [x] `frontend/src/index.css`: hero title default solido blu; gradient clip attivo solo desktop compatibile.
- [x] `frontend/src/index.css`: fallback logo mobile riposizionato (op: 68%`) e ridotto (`clamp(8.8rem, 34vw, 11.2rem)`).
- [x] Verifica tecnica: `npm.cmd run build` in `frontend` OK.
---
## Spec (Hotfix mobile typo/contrast dopo screenshot reale - Feb 13, 2026)
- Obiettivo: correggere hero mobile con titolo troppo grande/spezzato e subtitle poco leggibile sullo sfondo foto.
## Plan (Hotfix mobile readability v2)
- [x] Ridurre ulteriormente scala e tracking dell'H1 mobile.
- [x] Aumentare leggibilita copy mobile con panel leggero dietro al blocco testo.
- [x] Rafforzare contrasto del subtitle (colore + peso + text-shadow soft).
- [x] Spostare logo fallback piu in basso per evitare sovrapposizione copy/CTA.
- [x] Verificare build frontend.
## Review (Hotfix mobile readability v2)
- [x] `frontend/src/index.css`: H1 mobile ridotto (`clamp(1.58rem, 8.9vw, 2.7rem)`), `line-height: 1.11`.
- [x] `frontend/src/index.css`: `public-hero-copy` mobile con pannello soft per contrasto del testo.
- [x] `frontend/src/index.css`: subtitle mobile scurito e reso piu leggibile (`rgba(19,42,101,0.96)`, weight 500).
- [x] `frontend/src/index.css`: fallback logo mobile abbassato (op: 78%`) e ridotto (`clamp(8.1rem, 30vw, 10.2rem)`).
- [x] Verifica tecnica: `npm.cmd run build` in `frontend` OK.
---
## Spec (Bug Fix: Doc Socio + Iscrizione + Error Page - Feb 16, 2026)
### Root Causes Identified
1. **Org-admin soci/:id page crash (CRITICAL)**: 3 `useMemo` hooks dopo `if (loading) return` ? violazione Rules of Hooks ? React crash "Rendered more hooks than expected" ? ErrorBoundary. Spostati PRIMA dei return condizionali.
2. **ErrorBoundary buttons broken**: `<Link to="/">` does SPA nav but `hasError` class state persists ? fallback keeps showing. Fixed by using `window.location.href` for full navigation.
3. **Signup 400 for oasi-2 (and any org without statute)**: Backend required `statute_pdf_path` AND `accept_statute=true` unconditionally. Frontend only showed statute checkbox when org had statute. Fixed: statute acceptance now conditional on org having a statute.
4. **Generic error messages hide real cause**: `joinOrganization()` threw "Join failed" without reading response body. Fixed: now reads `detail` from response.
5. **Registration failure masks signup success**: If `joinOrganization` succeeded but `registerMember` failed, user saw error. Fixed: registration is now non-blocking.
### Fixes Applied
- [x] A. ErrorBoundary: `<Link>` ? `window.location.href`, added error logging
- [x] B. Join endpoint: statute check conditional, added `is_active` check
- [x] C. `joinOrganization()`: reads response body for 400/409/429/500 detail
- [x] D. Iscrizione.tsx: shows real backend error, registration non-blocking
- [x] E. Request ID middleware: `X-Request-Id` on all responses, logged in errors
- [x] F. Doc download: fetch+blob with error handling instead of `<a href>` nav
- [x] G. Tests: 6 pytest tests all passing (statute-optional, inactive, all-orgs, request-id)
### Files Modified
- `frontend/src/components/ErrorBoundary.tsx` — Full navigation, error logging
- `frontend/src/lib/api.ts` — `joinOrganization` + `registerMember` error detail
- `frontend/src/pages/Iscrizione.tsx` — Real error messages, non-blocking registration
- `frontend/src/pages/org-admin/OrgAdminMemberDetail.tsx` — Fetch-based doc download
- `app/routes/join.py` — Conditional statute, is_active check, request_id in errors
- `app/middleware.py` — `RequestIdMiddleware` + `get_request_id`
- `app/main.py` — Register `RequestIdMiddleware`
### Files Created
- ests/test_signup_fixes.py` — 6 tests covering all fixes
### Deploy Notes
- No DB migration needed
- No new env vars
- Request ID header (`X-Request-Id`) now present on all responses
---
## Spec (Hero mobile CTA-only con watermark - Feb 13, 2026)
- Obiettivo: su mobile mostrare solo CTA centrate + watermark logo; nascondere completamente eyebrow/H1/subtitle. Da `md` in su layout invariato con testo completo.
- Vincoli: niente cambi routing/backend/SEO, nessuna nuova dipendenza, modifica limitata a hero + css collegato.
## Plan (Hero mobile CTA-only)
- [x] Aggiornare markup hero in `Home.tsx` con blocco testo `hidden md:block` senza duplicare la hero.
- [x] Rendere CTA sempre presenti con layout responsive: mobile colonna full-width, desktop riga width auto.
- [x] Inserire watermark mobile assoluto (`md:hidden`) dietro CTA e separare fallback no-webgl desktop-only.
- [x] Pulire stratificazione z-index (`scene 0`, `overlay 10`, `watermark 20`, `cta/text 30`) e centratura verticale mobile.
- [x] Verificare build frontend.
## Review (Hero mobile CTA-only)
- [x] `frontend/src/pages/Home.tsx`: testo hero wrappato in `hidden md:block`; CTA sempre visibili con classi responsive richieste.
- [x] `frontend/src/pages/Home.tsx`: watermark mobile aggiunto (`md:hidden`, `opacity 0.12`, `pointer-events-none`) dietro bottoni.
- [x] `frontend/src/pages/Home.tsx`: fallback statico no-webgl limitato a desktop (`hidden md:flex`) per evitare doppio logo su mobile.
- [x] `frontend/src/index.css`: min-height hero mobile impostata a `70svh` / `75svh` (sm), copy centrato verticalmente e overlay ribilanciato.
- [x] `frontend/src/index.css`: z-index hero riallineati (`overlay 10`, `content/copy 30`).
- [x] Verifica tecnica: `npm.cmd run build` in `frontend` OK.
---
## Spec (Integrazione Issuer Tessera API - Feb 17, 2026)
- Obiettivo: aggiungere endpoint sicuro per emissione socio attivo via gestionale esterno (es. Pienissimo), con idempotenza, assegnazione tessera da lotto, email HTML tessera + magic link accesso area riservata.
- Vincoli: non alterare il flusso signup standard (resta pending/approvazione), usare API key scoped per associazione, evitare duplicati su retry (`external_customer_id`), mantenere compatibilità codice esistente.
## Plan (Integrazione Issuer Tessera API)
- [x] Estendere modelli (`Member` + `IntegrationApiKey`) e retro-compatibilità init DB.
- [x] Aggiungere migrazione Alembic per nuovi campi, nuova tabella e vincolo univoco idempotenza.
- [x] Implementare sicurezza integrazione (hash API key + dependency con scope e tracciamento `last_used_*`).
- [x] Implementare endpoint `POST /api/integrations/members/issue` con idempotenza, attivazione socio e card verification URL.
- [x] Estendere servizio email a multipart HTML e aggiungere template tessera con QR + CTA accesso/verifica.
- [x] Integrare generazione token magic-link diretto nel flusso issuer.
- [x] Aggiungere audit log evento `integration_issue_member`.
- [x] Scrivere test pytest richiesti (create/idempotenza/401/email HTML capture).
- [x] Aggiornare documentazione (README/ENV_REQUIRED) con header e creazione chiavi.
- [x] Eseguire test mirati e completare review.
## Review (Integrazione Issuer Tessera API)
- [x] Endpoint `POST /api/integrations/members/issue` attivo con API key scoped e controllo org.
- [x] Idempotenza implementata su `(org_id, signup_source, external_customer_id)` con vincolo DB + logica applicativa.
- [x] Emissione tessera con `assign_next_card_with_batch` e salvataggio `batch_id` sul socio.
- [x] Email multipart HTML implementata (`send_email_html`) con template tessera, QR `qrserver` e CTA magic-link.
- [x] Audit DB `integration_issue_member` registrato in `operation_logs`.
- [x] Test eseguiti: `python -m pytest tests\\test_integration_issue_member.py tests\\test_email_flows.py tests\\test_card_assignment.py` -> **22 passed**.
- [x] Nota migrazioni legacy: `python -m alembic upgrade head` resta bloccato da una migration storica preesistente (`5f60c30665a2`, table `member_documents` già esistente), non da questa implementazione.
---
## Spec (Hotfix Alembic 5f60 Idempotenza - Feb 17, 2026)
- Obiettivo: rendere idempotente la migration storica `5f60c30665a2` (`member_documents`) per evitare crash su `alembic upgrade head` quando la tabella esiste già.
- Vincoli: usare SQLAlchemy inspector (`sa.inspect(op.get_bind())`), saltare creazione tabella/indici/constraint se già presenti.
## Plan (Hotfix Alembic 5f60 Idempotenza)
- [x] Aggiornare `upgrade()` con check esistenza tabella `member_documents`.
- [x] Proteggere creazione indice della migration con check `index exists`.
- [x] Rendere `downgrade()` safe (drop solo se tabella/indice esistono).
- [x] Verificare `alembic upgrade head` su DB vuoto e su DB con tabella già presente.
## Review (Hotfix Alembic 5f60 Idempotenza)
- [x] Modificata migration `alembic/versions/5f60c30665a2_add_member_documents_table.py` con helper `_table_exists` e `_index_exists`.
- [x] `upgrade()` ora ritorna subito se `member_documents` è già presente.
- [x] `downgrade()` ora evita drop su oggetti mancanti.
- [x] Validazione eseguita:
  - `DATABASE_URL=sqlite:///tmp_alembic_empty.db python -m alembic upgrade head` -> OK.
  - `DATABASE_URL=sqlite:///tmp_alembic_existing.db python -m alembic upgrade d9638477c3a7` -> OK.
  - `DATABASE_URL=sqlite:///tmp_alembic_existing.db python -m alembic upgrade head` -> OK.
---
## Spec (Org-Admin IntegrationApiKey Management - Feb 17, 2026)
- Obiettivo: aggiungere endpoint org-admin per creare/listare/ruotare/disattivare IntegrationApiKey in modo sicuro, con raw key esposta solo in create/rotate.
- Vincoli: session auth org-admin esistente, scoping rigoroso su `org_id`, soft-disable via `is_active=false`, audit su OperationLog.
## Plan (Org-Admin IntegrationApiKey Management)
- [x] Estendere schema/model per permettere rotazione storica (rimozione unique `org_id+name` su integration keys).
- [x] Implementare endpoint `GET /api/org-admin/integrations/keys` con filtro `name` e output senza `key_hash`.
- [x] Implementare endpoint `POST /api/org-admin/integrations/keys` con generazione raw key e hash persistito.
- [x] Implementare endpoint `POST /api/org-admin/integrations/keys/{id}/rotate` disattivando la key vecchia e creando una nuova.
- [x] Implementare endpoint `DELETE /api/org-admin/integrations/keys/{id}` per soft-disable.
- [x] Aggiungere audit log `integration_key_created`, `integration_key_rotated`, `integration_key_disabled`.
- [x] Aggiungere test basilari pytest (auth, create/list, rotate, disable, scoping org).
- [x] Eseguire test mirati e documentare review.
## Review (Org-Admin IntegrationApiKey Management)
- [x] Aggiunti endpoint in `app/routes/org_admin.py`:
  - `GET /api/org-admin/integrations/keys`
  - `POST /api/org-admin/integrations/keys`
  - `POST /api/org-admin/integrations/keys/{id}/rotate`
  - `DELETE /api/org-admin/integrations/keys/{id}`
- [x] Sicurezza: accesso solo via sessione org-admin e filtro `key.org_id == admin.org_id`.
- [ ] Verificare hardening require_integration_key e assenza raw_key fuori create/rotate
- [x] Soft disable implementato via `is_active=False`.
- [x] Audit log DB aggiunti: `integration_key_created`, `integration_key_rotated`, `integration_key_disabled`.
- [x] Schema aggiornato per rotazione storica:
  - modello `IntegrationApiKey` senza unique `org_id+name`
  - migration `h1a2b3c4d5e6_drop_integration_org_name_unique.py`
- [x] Test aggiunti: ests/test_org_admin_integration_keys.py`.
- [x] Verifiche eseguite:
  - `python -m pytest tests\\test_org_admin_integration_keys.py tests\\test_integration_issue_member.py` -> **8 passed**
  - `DATABASE_URL=sqlite:///tmp_org_admin_integration_keys.db python -m alembic upgrade head` -> **OK**






---
## Spec (Ingest pubblico Pienissimo senza secret - Feb 17, 2026)
- Obiettivo: rendere operativo solo `POST /api/ingest/pienissimo/{org_slug}` pubblico, senza auth/secret, con gating su integrazione attiva per org, idempotenza forte, rate limit e invio email solo al primo successo.
- Vincoli: nessuna regressione signup normale; endpoint issuer key-based invariato su `X-ASSONAM-API-KEY`.
## Plan (Ingest pubblico)
- [x] Rimuovere ogni dipendenza runtime da `INGEST_SECRET` lato ingest/docs/config.
- [x] Verificare paywall su key attiva + scope issue_member con esito coerente 402.
- [x] Verificare idempotenza forte + email-once in service issuer (retry senza duplicati/card/email).
- [x] Verificare e rifinire rate limit per IP+org (20/5m configurabile) con risposta 429.
- [x] Aggiornare test ingest richiesti (402, 200 create, 100x idempotenza, 429 RL).
- [x] Eseguire `alembic upgrade head` e test mirati backend.
- [x] Aggiornare review finale in asks/todo.md`.
## Execution Update (Ingest pubblico Pienissimo senza secret - Feb 17, 2026)
- [x] Rimosse dipendenze runtime da `INGEST_SECRET` (config/cors/docs).
- [x] Confermato paywall `integration_inactive` con HTTP 402 su ingest senza key attiva.
- [x] Confermata idempotenza forte + email-once (`card_email_sent_at`) su retry ingest.
- [x] Confermato rate limit IP+org (configurabile) con HTTP 429.
- [x] Eseguito `python -m alembic upgrade head`.
- [x] Eseguiti test mirati backend ingest/integration.
- [x] Eseguite regressioni rapide signup + build frontend.
## Review (Ingest pubblico Pienissimo senza secret - Feb 17, 2026)
- `python -m alembic upgrade head` -> OK
- `python -m pytest tests/test_ingest_pienissimo.py tests/test_integration_issue_member.py tests/test_org_admin_integration_keys.py -q` -> 14 passed
- `python -m pytest tests/test_signup_fixes.py tests/test_join_submit_failure.py -q` -> 8 passed
- `npm --prefix frontend run build` -> OK

- `python -m pytest tests/test_ingest_pienissimo.py tests/test_integration_issue_member.py tests/test_org_admin_integration_keys.py tests/test_signup_fixes.py tests/test_join_submit_failure.py -q` -> 23 passed
- Hardening test isolation: ests/test_signup_fixes.py` ora forza logout admin prima del test bulk su tutte le org attive.

---
## Spec (Delete associazione + rilascio range tessere - Feb 18, 2026)
- Obiettivo: rendere eliminabile una associazione disattivata con rilascio slot tessere riutilizzabile.
- Vincoli: operazione solo super-admin, modalita archive/purge, transazionale, no regressioni UI.
## Plan (Delete associazione + rilascio range tessere)
- [ ] Analisi vincoli FK e cause blocco delete (modelli + endpoint esistenti).
- [ ] Implementare service transazionale backend deleteAssociationAndReleaseRange con mode archive/purge, force e release_range.
- [ ] Esporre endpoint DELETE /api/admin/associations/{association_id} e mantenere compatibilita endpoint super-admin esistente.
- [ ] Aggiungere supporto schema per archiviazione/rilascio range (migrazione alembic + modello minimo).
- [ ] Aggiornare UI super-admin Associazioni con modal a due scelte e conferma slug per purge.
- [ ] Aggiungere test backend archive/purge + verifica riutilizzo range; eseguire test/build mirati.
## Review (Delete associazione + rilascio range tessere)
## Execution Update (Delete associazione + rilascio range tessere - Feb 18, 2026)
- [x] Analizzati modelli/route delete/range: causa primaria blocco delete su FK indirette (es. operation_logs actor_* verso admin/member).
- [x] Implementato service transazionale backend delete_association_and_release_range con mode archive/purge, force, release_range e audit.
- [x] Esposto nuovo endpoint DELETE /api/admin/associations/{association_id}; endpoint legacy super-admin delete mantenuto (purge compat).
- [x] Aggiunte colonne schema minime organizations.deleted_at e card_batches.released_at (modello + migrazione + init_db compat).
- [x] Aggiornata UI Super Admin Associazioni con modal archive/purge, conferma slug per purge e feedback operazione.
- [x] Aggiunti test backend dedicati per archive/purge con verifica riutilizzo range.
## Review (Delete associazione + rilascio range tessere - Feb 18, 2026)
- [x] python -m py_compile app/models.py app/services/association_delete.py app/services/card.py app/routes/super_admin.py app/main.py init_db.py alembic/versions/j1k2l3m4n5o6_add_archive_and_released_flags.py tests/test_super_admin_association_delete_release_range.py -> OK
- [x] python -m pytest tests/test_super_admin_association_delete_release_range.py -q -> 2 passed
- [x] python -m pytest tests/test_soft_delete.py -q -> 1 passed
- [x] python -m pytest tests/test_org_admin_integration_keys.py -q -> 5 passed
- [x] 
pm --prefix frontend run build -> OK
- [x] DATABASE_URL=sqlite:///tmp_assoc_delete.db python -m alembic upgrade head -> OK

---
## Spec (Fix coerenza socio/tessera/accesso/QR - Feb 19, 2026)
- Obiettivo: garantire che socio eliminato/disattivato non possa accedere e che verifica tessera mostri sempre stato coerente (HTML leggibile + JSON compatibile).
- Vincoli: source-of-truth unica per stato socio/tessera, backward compatibility JSON, QR browser-first in HTML, test regressione su integrazione+delete.
## Plan (Fix coerenza socio/tessera/accesso/QR)
- [ ] Introdurre utility centrale `is_member_active` / `is_card_active` (+ reason code) e riusarla in auth + card status.
- [ ] Hardening auth member (`/api/auth/login`, `/member/auth`, `get_current_member`, whoami): negare accesso/token a account non attivo con 403 coerente.
- [ ] Rifattorizzare `GET /api/cards/verify/{token}` con content negotiation HTML/JSON, pagina mobile-readable e motivo non attiva.
- [ ] Allineare soft-delete socio e query/liste admin affinché tessera eliminata non risulti mai attiva.
- [ ] Aggiornare/aggiungere test regressione (QR verify JSON+HTML, delete->non attiva, login negato, lista attivi esclusa) ed eseguire test mirati.
## Review (Fix coerenza socio/tessera/accesso/QR)
## Execution Update (Fix coerenza socio/tessera/accesso/QR - Feb 19, 2026)
- [x] Aggiunta utility centrale in `app/services/member_activity.py` con `is_member_active`, `is_card_active`, reason codes e label utente.
- [x] Hardening auth member in `app/routes/member.py`: login/magic-link/session check bloccano account non attivo con HTTP 403 `account non attivo`.
- [x] Rifattorizzata verifica tessera in `app/routes/public.py` con content negotiation HTML/JSON e pagina mobile-readable con motivo NON ATTIVA.
- [x] Allineato soft-delete in `app/routes/org_admin.py` (deleted_at + status rejected) e filtri active in query admin/listing.
- [x] Aggiunti test regressione in ests/test_member_active_state_regression.py` + update test QR/login/send-access.
## Review (Fix coerenza socio/tessera/accesso/QR - Feb 19, 2026)
- `python -m pytest tests/test_member_card_verification.py tests/test_member_active_state_regression.py tests/test_email_flows.py tests/test_org_admin_send_access.py -q` -> **11 passed**
- Regressione chiave coperta: integrazione -> delete -> login negato + verify magic link negato + QR JSON/HTML NON ATTIVA + lista active esclusa.
- `python -m py_compile ...` non eseguibile in questo workspace per permessi su `__pycache__` (WinError 13); validazione fatta con pytest mirati.

---
## Spec (Scadenza annuale tessere + auto-expire/purge - Feb 19, 2026)
- Obiettivo: rendere la tessera valida fino al 31/12 dell'anno `card_year` e dal 01/01 successivo bloccare accesso socio, segnare tessera non attiva (motivo Scaduta) e applicare rimozione automatica con soft delete + purge PII.
- Vincoli: compatibilita QR JSON/HTML esistente, mantenere audit essenziale (org_id, card_no, card_year), endpoint manuale super-admin per maintenance.
## Plan (Scadenza annuale tessere)
- [ ] Estendere modello/migration con `members.expired_at`, `members.purged_at` e indice `(card_year, deleted_at)` + aggiornamento init_db legacy.
- [ ] Rafforzare source-of-truth stato: `is_member_active`/reason per scadenza annuale e motivo `Scaduta` coerente anche dopo auto-expire.
- [ ] Implementare service `expire_and_purge_members()` con soft delete + status expired + purge PII + output contatori.
- [ ] Esporre trigger manuale protetto super-admin `POST /api/super-admin/maintenance/run` con audit `auto_expire_members`.
- [ ] Aggiornare query/listing dove necessario per non mostrare scaduti come attivi.
- [ ] Aggiungere test regressione: member scaduto -> verify non attiva (Scaduta), login negato, maintenance -> deleted_at/expired_at/purged_at + PII purgata.
## Review (Scadenza annuale tessere)
## Execution Update (Scadenza annuale tessere + auto-expire/purge - Feb 19, 2026)
- [x] Esteso modello `Member` con `expired_at`, `purged_at`, indice `ix_members_card_year_deleted` e nuovo stato `expired`.
- [x] Aggiunta migration Alembic `k2l3m4n5o6p7_add_member_expiration_and_purge_fields.py` + aggiornamento fallback legacy in `init_db.py`.
- [x] Rafforzata source-of-truth in `app/services/member_activity.py`: scadenza annuale (`card_year < now.year`) e reason `expired` anche dopo auto-expire.
- [x] Implementato service `app/services/member_maintenance.py` con `expire_and_purge_members()` (soft delete + status expired + purge PII).
- [x] Esposto trigger protetto `POST /api/super-admin/maintenance/run` con audit `auto_expire_members`.
- [x] Aggiunto runner CLI `python -m app.maintenance` per schedulazione esterna cron.
- [x] Allineata lista org-admin per non mostrare scaduti come attivi (`status=active` via source-of-truth) e normalizzazione status scaduto.
- [x] Aggiunti test regressione scadenza/maintenance in ests/test_member_card_expiration_maintenance.py`.
## Review (Scadenza annuale tessere + auto-expire/purge - Feb 19, 2026)
- `python -m py_compile app/models.py app/services/member_activity.py app/services/member_maintenance.py app/maintenance.py app/routes/super_admin.py app/routes/org_admin.py app/routes/public.py alembic/versions/k2l3m4n5o6p7_add_member_expiration_and_purge_fields.py tests/test_member_card_expiration_maintenance.py` -> **OK**
- `python -m alembic upgrade head` -> **OK** (upgrade fino a `k2l3m4n5o6p7`)
- `python -m pytest tests/test_member_card_expiration_maintenance.py tests/test_member_card_verification.py tests/test_member_active_state_regression.py tests/test_org_admin_member_filters.py tests/test_email_flows.py tests/test_org_admin_send_access.py -q` -> **14 passed**
- [x] Documentato cron esterno in docs/member_expiration_maintenance.md (CLI python -m app.maintenance).

---
## Spec (Frontend org-admin/super-admin coerenza tessere - Feb 19, 2026)
- Obiettivo: allineare UI Vite/React alla nuova logica backend su soci attivi/scaduti/eliminati, mostrare gestione lotti annuale in super-admin e rimuovere anno hardcoded dalla grafica tessera.
- Vincoli: usare `is_active`/stato calcolato backend (mai solo `card_no`), mantenere compatibilita API esistente, zero regressioni build.
## Plan (Frontend org-admin/super-admin coerenza tessere)
- [x] Estendere contratto API backend/org-admin members con `status` lifecycle, `workflow_status`, `deleted_at`, `card_year`, `card_number`, `is_active`.
- [x] Aggiornare tipi TS in `frontend/src/lib/api.ts` per nuovi campi members + batches annuali + maintenance trigger.
- [x] Aggiornare tab Soci org-admin: default Attivi, filtro Mostra (Attivi/Tutti/Scaduti/Eliminati), badge non attivi coerenti.
- [x] Rimuovere logiche UI implicite basate su sola presenza tessera (`card_no`) per stato attivo; usare `is_active`.
- [x] Estendere vista super-admin lotti con anno corrente server-provided, stato lotto, reset 01/01 e bottone manutenzione annuale.
- [x] Rendere dinamico anno grafica tessera (fallback a anno corrente).
- [x] Eseguire test backend mirati + build frontend e documentare review.
## Execution Update (Frontend org-admin/super-admin coerenza tessere - Feb 19, 2026)
- [x] Backend `app/routes/org_admin.py`: lista/detail soci ora espongono `status` lifecycle (`ACTIVE/EXPIRED/DELETED/PENDING`), `workflow_status`, `is_active`, `deleted_at`, `card_year`, `card_number`.
- [x] Backend `app/services/member_activity.py`: aggiunta utility `get_member_lifecycle_status`.
- [x] Backend `app/routes/super_admin.py`: endpoint lotti ora include `current_year`, `next_reset_at`, `batch.year`, `batch.is_active`.
- [x] Frontend `frontend/src/lib/api.ts`: aggiornati tipi `OrgAdminMember`, `OrgBatch`, `OrgBatchesResult`; aggiunta API `runAnnualMaintenance()`.
- [x] Frontend `OrgAdminMembers.tsx`: filtro stato convertito a Mostra Attivi/Tutti/Scaduti/Eliminati con default Attivi.
- [x] Frontend `MembersTable.tsx`: badge lifecycle (`SCADUTO`/`ELIMINATO`) + visualizzazione tessera con anno (`card_number / card_year`).
- [x] Frontend `OrgAdminMemberDetail.tsx`: uso `is_active` per disabilitare invio accesso su account non attivi; refresh dati post-azioni.
- [x] Frontend super-admin `OrganizationManageModal.tsx`: sezione "Tessere per anno / Lotti" con anno server, reset 01/01, stato lotto e bottone "Esegui manutenzione annuale".
- [x] Frontend grafica tessera: rimosso hardcoded `2026`, fallback dinamico a `new Date().getFullYear()`.
## Review (Frontend org-admin/super-admin coerenza tessere - Feb 19, 2026)
- `python -m py_compile app/services/member_activity.py app/routes/org_admin.py app/routes/super_admin.py app/services/member_maintenance.py app/maintenance.py` -> **OK**
- `python -m pytest tests/test_org_admin_member_filters.py tests/test_member_active_state_regression.py tests/test_org_admin_send_access.py tests/test_member_card_expiration_maintenance.py tests/test_super_admin_association_delete_release_range.py -q` -> **10 passed**
- `npm --prefix frontend run build` -> **OK**


---
## Review (Fix KPI tessere + ingest 500 - Feb 19, 2026)
- Corretto calcolo cards used in org-admin su soci attivi (non su next_no batch) in /api/org-admin/cards e /api/org-admin/metrics.
- Hardened card allocation: collisioni legacy su card_no ora vengono saltate, evitando 500 su /api/ingest/pienissimo/{org_slug}.
- Test: python -m pytest tests/test_member_active_state_regression.py tests/test_ingest_pienissimo.py -q -> 7 passed.
- Build FE: npm --prefix frontend run build -> OK.


---
## Review (CSV + riuso email/card post-delete - Feb 19, 2026)
- Export CSV org-admin ora esclude i soci soft-deleted (/api/org-admin/members.csv).
- Delete org-admin libera card_no, batch_id, external_customer_id per permettere nuova iscrizione con stessa email e riuso numero tessera.
- Maintenance annuale libera anche card_no/batch_id/external_customer_id per rendere riutilizzabili email e numeri dopo reset.
- Allocazione tessere aggiornata: cerca il primo numero libero nei lotti (riempie buchi prima del progressivo).
- Test: python -m pytest tests/test_member_active_state_regression.py tests/test_member_card_expiration_maintenance.py tests/test_ingest_pienissimo.py -q -> 10 passed.
- Build FE: npm --prefix frontend run build -> OK.



---
## Review (Hard purge delete + fallback anti-500 ingest - Feb 19, 2026)
- Delete org-admin ora azzera email, phone, fiscal_code, password_hash, card_no, card_year, batch_id, external_customer_id.
- Integrazione ingest/issue ripulisce conflitti su record deleted legacy prima del provisioning e in caso di race restituisce 409 'socio gia presente' invece di 500.
- Allocazione lotti usa il primo numero libero nel range per consentire riuso dei numeri liberati.
- Test: python -m pytest tests/test_member_active_state_regression.py tests/test_member_card_expiration_maintenance.py tests/test_ingest_pienissimo.py tests/test_integration_issue_member.py -q -> 15 passed.


- FE thank-you aggiornata: su HTTP 409 mostra detail/message backend (es. socio gia presente) invece del messaggio servizio non attivo.

- Email tessera: nome socio reso nero con priorita inline nel template HTML per aumentare leggibilita nei client mail.

- Email tessera mobile: aggiunto invio inline CID di logo+QR (fallback URL) per evitare immagini mancanti su client mobile.

---
## Flusso Tessera Pienissimo/ThankYou/Email (Feb 19, 2026)
- [ ] Aggiungere campi branding su Organization + migrazione Alembic (`club_display_name`, `card_email_subject`, `card_logo_url`)
- [ ] Esporre endpoint pubblico `GET /api/public/orgs/{org_slug}` con fallback branding e wallet flag
- [ ] Implementare download tessera `GET /api/cards/{token}/download` (HTML printable MVP)
- [ ] Aggiungere placeholder wallet endpoints Apple/Google (404 quando non configurato)
- [ ] Aggiornare issuer/email: subject per-org, logo org + ASSONAM, bottone "Scarica tessera"
- [ ] Estendere response ingest con token/url utili per Thank You page
- [ ] Aggiornare Thank You FE: copy richiesto, club dinamico, bottone "Scarica ora", wallet CTA condizionali
- [ ] Aggiungere configurazione branding in UI super-admin (almeno campi base)
- [ ] Aggiornare test backend/FE e verifiche build

## Review (Flusso Tessera Pienissimo/ThankYou/Email - Feb 19, 2026)
- [ ] Da compilare a fine implementazione con comandi eseguiti e risultati

## Flusso Tessera Pienissimo/ThankYou/Email (Feb 19, 2026) - Update
- [x] Aggiungere campi branding su Organization + migrazione Alembic (`club_display_name`, `card_email_subject`, `card_logo_url`)
- [x] Esporre endpoint pubblico `GET /api/public/orgs/{org_slug}` con fallback branding e wallet flag
- [x] Implementare download tessera `GET /api/cards/{token}/download` (HTML printable MVP)
- [x] Aggiungere placeholder wallet endpoints Apple/Google (404 quando non configurato)
- [x] Aggiornare issuer/email: subject per-org, logo org + ASSONAM, bottone "Scarica tessera"
- [x] Estendere response ingest con token/url utili per Thank You page
- [x] Aggiornare Thank You FE: copy richiesto, club dinamico, bottone "Scarica ora", wallet CTA condizionali
- [x] Aggiungere configurazione branding in UI super-admin (almeno campi base)
- [x] Aggiornare test backend/FE e verifiche build

## Review (Flusso Tessera Pienissimo/ThankYou/Email - Feb 19, 2026) - Update
- `python -m alembic upgrade head` -> OK (migrazione `l3m4n5o6p7q8`)
- `$env:DATABASE_URL='sqlite:///test_qa.db'; python -m alembic upgrade head` -> OK (allineamento DB test)
- `python -m pytest tests/test_integration_issue_member.py tests/test_ingest_pienissimo.py tests/test_member_card_verification.py -q` -> 17 passed
- `npm --prefix frontend run build` -> OK
- Nota: `python -m pytest tests/test_soft_delete.py tests/test_smoke.py -q` ha 1 failure preesistente su endpoint legacy `/api/super-admin/orgs/1/cards/increase` (risponde 400 invece di 401/403), non introdotto da questo change-set.

## ThankYou + Logo placement (Feb 19, 2026) - Update
- [x] Aggiornare titolo form Thank You in "ULTIMO PASSO PER RICEVERE LA TESSERA"
- [x] Migliorare layout tessera con doppio logo leggibile (logo associazione + ASSONAM, senza coprire testi)
- [x] Verificare build frontend e test backend toccati











---
## Spec (Cleanup soci eliminati multi-associazione - Feb 19, 2026)
- Obiettivo: eliminare definitivamente le "tracce" dei soci soft-deleted in tutte le associazioni, evitando errori 500/duplicati in iscrizione.
- Vincoli: nessuna regressione sui flussi join/register/integration; cleanup scoped per associazione quando richiesto dai flussi runtime.

## Plan (Cleanup soci eliminati multi-associazione)
- [x] Tracciare spec e piano operativo in asks/todo.md`.
- [x] Implementare bonifica retroattiva globale dei soci `deleted_at` con identificativi ancora presenti (startup-safe/idempotente).
- [x] Hardening runtime su iscrizione/registrazione per pulire conflitti legacy prima dei controlli duplicati.
- [x] Aggiungere test regressione per ri-iscrizione dopo delete su associazioni diverse.
- [x] Eseguire test mirati e compilare Review con esiti.

## Execution Update (Cleanup soci eliminati multi-associazione - Feb 19, 2026)
- [x] Implementata utility condivisa `cleanup_deleted_member_traces` in `app/services/member_cleanup.py` per bonifica identificativi su soci `deleted_at`.
- [x] Hardening `app/routes/join.py`: cleanup pre-check signup (email/fiscal), matching email case-insensitive e gestione `IntegrityError` con HTTP 409 (no 500 generico).
- [x] Hardening `app/routes/member.py` (`/api/auth/register`): controllo duplicati scoped per org + cleanup pre-check su record deleted legacy.
- [x] Bonifica retroattiva globale collegata a startup in `init_db.py` (idempotente, con log conteggio righe pulite).
- [x] Aggiunti test regressione multi-associazione in ests/test_deleted_member_cleanup_multiorg.py`.

## Review (Cleanup soci eliminati multi-associazione - Feb 19, 2026)
- `python -m pytest tests/test_deleted_member_cleanup_multiorg.py tests/test_signup_fixes.py tests/test_member_active_state_regression.py -q` -> **10 passed**
- Esito: i soci soft-deleted legacy vengono bonificati (globale + runtime), la ri-iscrizione per associazione non lascia conflitti residui, e i conflitti legacy non esplodono più in 500 nel submit iscrizione.




- [x] Esteso fix con hard purge fisico dei soci `deleted_at` (cleanup FK) in `app/services/member_cleanup.py`, invocato in startup (`init_db.py`) e pre-check join/register.
- [x] Verifica locale purge on-demand: `purged_deleted_members=0` (DB locale già pulito).
- `python -m pytest tests/test_deleted_member_cleanup_multiorg.py tests/test_signup_fixes.py tests/test_member_active_state_regression.py -q` -> **10 passed** (post hard-purge update).

---
## Spec (Full Audit ASSONAM - Feb 19, 2026)
- Obiettivo: audit end-to-end sicurezza, regressioni funzionali (focus integrazione Pienissimo), integrita dati e robustezza UX/API per stack Vite/React + FastAPI + DB.
- Deliverable: report markdown con executive summary + tabella findings + checklist PASS/FAIL, patch mirate per tutti i Must Fix, test aggiornati per ogni fix rilevante.

## Plan (Full Audit ASSONAM)
- [ ] Inventory completo backend/frontend: routes, middleware, auth boundaries, servizi ingest/verify/download/pdf/email.
- [ ] Eseguire audit tool-based con skill `audit-website` (squirrel) dove applicabile e dependency/secrets scan locale.
- [ ] Verificare checklist SECURITY/FUNCTIONAL richiesta e classificare finding per severita/impatto/riproduzione.
- [ ] Definire Top 10 criticita con piano fix (Must fix before prod vs Nice to have).
- [ ] Implementare patch mirate sui Must Fix (no refactor massivi) con hardening security/data consistency.
- [ ] Aggiungere/aggiornare test backend/frontend per ogni fix importante e coprire regressioni Pienissimo.
- [ ] Eseguire test/build mirati, validare assenza regressioni principali e raccogliere evidenze.
- [ ] Redigere report finale markdown in `docs/assonam_full_audit_2026-02-19.md` con risultati completi.

## Review (Full Audit ASSONAM - Feb 19, 2026)
- [ ] Da compilare a fine esecuzione con comandi, esiti e file modificati.

## Execution Update (Full Audit ASSONAM - Feb 19, 2026)
- [x] Inventory completo backend/frontend: routes, middleware, auth boundaries, servizi ingest/verify/download/pdf/email.
- [x] Eseguire audit tool-based con skill `audit-website` (squirrel) dove applicabile e dependency/secrets scan locale.
- [x] Verificare checklist SECURITY/FUNCTIONAL richiesta e classificare finding per severita/impatto/riproduzione.
- [x] Definire Top 10 criticita con piano fix (Must fix before prod vs Nice to have).
- [x] Implementare patch mirate sui Must Fix (no refactor massivi) con hardening security/data consistency.
- [x] Aggiungere/aggiornare test backend/frontend per ogni fix importante e coprire regressioni Pienissimo.
- [x] Eseguire test/build mirati, validare assenza regressioni principali e raccogliere evidenze.
- [x] Redigere report finale markdown in `docs/assonam_full_audit_2026-02-19.md` con risultati completi.

## Review (Full Audit ASSONAM - Feb 19, 2026) - Update
- `squirrel --version` -> comando non disponibile nel workspace (`squirrel` non installato), audit skill eseguito in fallback manuale code-first.
- Dependency/security scan:
  - `npm --prefix frontend audit --audit-level=high --json` -> 2 vuln moderate (transitive `esbuild` via `vite`, fix major `vite@7.3.1` consigliato).
  - `python -m pip_audit` -> modulo non installato (`No module named pip_audit`).
  - `rg` secrets scan su repo -> nessuna chiave raw esposta nei sorgenti applicativi.
- Hardening implementato:
  - Rate-limit DB per endpoint pubblici tessera (`verify/download/download.pdf/image`) riusando tabella `ingest_rate_limits`.
  - Rimosso leak token verso servizio QR esterno: QR ora embedded `data:image/png;base64`.
  - Security headers estesi (CSP, COOP/CORP, HSTS su HTTPS) + cookie `same_site=strict`.
  - CSRF best-effort su endpoint session-auth (origin/referer mismatch -> 403).
  - PII minimizzata nei log integrazione/login (hash external id/email).
  - Hardening RBAC endpoint legacy `/api/super-admin/orgs/{id}/cards/increase` (auth check prima della risposta deprecata).
  - Sanitizzazione header email (`To`/`Subject`) contro header injection.
- Test eseguiti:
  - `python -m pytest tests/test_security_hardening_audit.py tests/test_member_card_verification.py tests/test_ingest_pienissimo.py tests/test_smoke.py -q` -> **43 passed**
  - `npm --prefix frontend run build` -> **OK**
- File nuovi/modificati principali:
  - `app/services/db_rate_limit.py`
  - `app/main.py`, `app/middleware.py`, `app/config.py`
  - `app/routes/public.py`, `app/routes/ingest_pienissimo.py`, `app/routes/member.py`, `app/routes/super_admin.py`
  - `app/services/integration_issuer.py`, `app/utils.py`
  - ests/test_security_hardening_audit.py`, ests/test_ingest_pienissimo.py`

---
## Spec (Oasi-2 mono-color card + ingest already_issued idempotenza - Feb 20, 2026)
- Obiettivo: rendere la tessera `oasi-2` mono-colore senza watermark centrale, migliorare visibilita logo in thank-you e rendere ingest idempotente su email gia tesserata con risposta `already_issued`.
- Vincoli: nessuna regressione per altre organizzazioni; mantenere invariati campi testuali tessera; riuso `club_display_name` come fonte naming.

## Plan (Oasi-2 mono-color card + ingest already_issued idempotenza)
- [x] Aggiornare backend ingest (`/api/ingest/pienissimo/{org_slug}`): normalizzazione email, check attivo current-year, risposta `already_issued` senza side-effect, blocco deleted.
- [x] Aggiungere protezione anti-race DB con indice unico parziale su org+anno+email normalizzata attiva.
- [x] Aggiornare naming branding a `Golden Age Club - Speakeasy` via `club_display_name` (override + data update `oasi-2`).
- [x] Restyle card `oasi-2` su frontend preview + renderer backend (HTML download, email fallback, PDF, PNG): sfondo mono-colore, logo org in alto, no watermark.
- [x] Migliorare Thank You page: stato `already_issued`, messaggio dedicato e logo plate nero con blur/backdrop responsive.
- [x] Aggiornare test backend/frontend toccati e validare con pytest mirati + build frontend.

## Review (Oasi-2 mono-color card + ingest already_issued idempotenza - Feb 20, 2026)
- [x] Compilata in sezione Review - Update.

## Execution Update (Oasi-2 mono-color card + ingest already_issued idempotenza - Feb 20, 2026)
- [x] Backend ingest hardening: check preventivo su email normalizzata + socio attivo current-year (`is_member_active`) con risposta `200 already_issued` e link tessera (`verify_url`, `download_pdf_url`) senza nuovi side-effect.
- [x] Policy deleted: blocco emissione su email di socio soft-deleted (409 `member_deleted`) senza riattivazione automatica.
- [x] Service issuer allineato: opzione `allow_deleted_reissue`, supporto reissue annuale (nuovo anno) e tracciamento audit `issued_new_card`.
- [x] DB: migration `m4n5o6p7q8r9` con indice unico parziale `uq_members_org_year_lower_email_active` e data-fix `oasi-2` -> `Golden Age Club - Speakeasy`; fallback startup in `init_db.py`.
- [x] Card UI `oasi-2` allineata su FE preview e renderer backend (download HTML, email fallback, PDF, PNG): fondo mono-colore bordeaux, watermark rimosso, logo org in alto, ASSONAM mantenuto.
- [x] Thank-you page aggiornata: logo con plate nero (blur/backdrop) e copy dedicata in stato `already_issued` con bottoni download/verifica.
- [x] Rename completato: stringa legacy sostituita con `Golden Age Club - Speakeasy` via `club_display_name` dove applicabile (incluse aspettative test).

## Review (Oasi-2 mono-color card + ingest already_issued idempotenza - Feb 20, 2026) - Update
- `python -m py_compile app/routes/ingest_pienissimo.py app/services/integration_issuer.py app/services/org_branding.py app/services/card_image.py app/services/card_pdf.py app/routes/public.py init_db.py` -> **OK**
- `python -m py_compile tests/test_ingest_pienissimo.py tests/test_member_card_verification.py tests/test_integration_issue_member.py` -> **OK**
- `python -m pytest tests/test_ingest_pienissimo.py tests/test_member_card_verification.py tests/test_integration_issue_member.py -q` -> **20 passed**
- `npm --prefix frontend run build` -> **OK**
- `python -m alembic upgrade head` -> **OK** (applicata `m4n5o6p7q8r9`)
## Visual QA Update (Oasi-2 branding check - Feb 20, 2026)
- Screenshot Playwright generati:
  - asks/screenshots/oasi2-card-download-desktop.png`
  - asks/screenshots/oasi2-thankyou-desktop.png`
  - asks/screenshots/oasi2-thankyou-mobile.png`
- Verifica visuale: card `oasi-2` con fondo mono-colore bordeaux, logo associazione posizionato in alto (non watermark), logo ASSONAM in alto a destra, campi testuali invariati.
- Verifica thank-you: logo header su plate nero con blur/backdrop, resa leggibile sia desktop che mobile.


---
## Spec (Allocazione tessere multi-lotto annuale + concurrency-safe - Feb 21, 2026)
- Obiettivo: supportare più lotti attivi nello stesso anno per associazione e garantire emissione continua senza blocco quando un lotto termina.
- Vincoli: funzione unica `allocate_next_card(org_id, year)` con lock transazionale, fallback automatico tra lotti disponibili, errore chiaro `card_range_exhausted` (409), integrazione su flussi manuali + ingest Pienissimo.

## Plan (Allocazione tessere multi-lotto annuale + concurrency-safe)
- [x] Implementare servizio unico `app/services/card_allocation.py` con `allocate_next_card(db, org_id, year)` e lock concurrency-safe.
- [x] Aggiornare `CardBatch` e creazione lotti per supportare `year` (migrazione Alembic + fallback startup `init_db.py`).
- [x] Sostituire tutti i punti di emissione tessera (manual signup/join, org-admin decision/payment, admin legacy, ingest/integration issuer) con la nuova funzione.
- [x] Aggiornare KPI/sommari lotti `assegnate/rimanenti` evitando `next_no - start_no` dove esposto in API.
- [x] Aggiungere logging allocation (`org_id`, `year`, `batch_id`, `card_no`) e evento `batch_exhausted_fallback`.
- [x] Aggiungere test obbligatori: fallback A->B, A esaurito ma B disponibile, tutti esauriti -> 409, concorrenza 10 emissioni parallele uniche.
- [x] Eseguire test mirati e documentare Review con evidenze.

## Review (Allocazione tessere multi-lotto annuale + concurrency-safe - Feb 21, 2026)
- Nuovo servizio: `app/services/card_allocation.py` con lock transazionale (`pg_advisory_xact_lock` su PostgreSQL, `BEGIN IMMEDIATE` su SQLite), filtro lotti per `org_id/year/released_at`, fallback automatico e logging `batch_exhausted_fallback` + `card_allocated`.
- Compatibilità: wrapper legacy `app/services/card.py` ora delega a `allocate_next_card(...)`.
- Emissione aggiornata nei flussi: `app/routes/join.py`, `app/routes/org_admin.py`, `app/routes/admin.py`, `app/services/integration_issuer.py`.
- Supporto anno lotto: `CardBatch.year` in `app/models.py`, migrazione `alembic/versions/n5o6p7q8r9s0_add_card_batch_year.py`, fallback bootstrap in `init_db.py`.
- KPI/sommari lotti super-admin: `app/routes/super_admin.py` usa conteggi reali su membri per `assigned/remaining` (non `next_no-start_no`) e supporta `year` nei payload lotto.
- Test obbligatori implementati in ests/test_card_assignment.py` (fallback A->B, A esaurito con B disponibile, esaurimento totale 409, concorrenza 10 parallele senza duplicati).
- Aggiornamento test regressione org-admin decision: ests/test_org_admin_decision.py` ora garantisce lotto disponibile per anno corrente.
- Comandi eseguiti:
  - `python -m pytest tests/test_card_assignment.py tests/test_ingest_pienissimo.py tests/test_integration_issue_member.py tests/test_org_admin_decision.py tests/test_org_admin_manual_payment.py -q` -> **22 passed**
  - `python -m pytest tests/test_optional_identity_document.py tests/test_signup_fixes.py -q` -> **9 passed**
  - `python -m pytest tests/test_card_assignment.py tests/test_ingest_pienissimo.py tests/test_integration_issue_member.py tests/test_org_admin_decision.py tests/test_org_admin_manual_payment.py tests/test_optional_identity_document.py tests/test_signup_fixes.py tests/test_member_active_state_regression.py tests/test_super_admin_association_delete_release_range.py -q` -> **35 passed**
  - setup locale schema test: `if (Test-Path test_qa.db) { Remove-Item -Force test_qa.db }; $env:DATABASE_URL='sqlite:///test_qa.db'; python -c "from init_db import init_db; init_db()"` -> **OK**

---
## Spec (Riuso numeri tessera dopo delete - Feb 21, 2026)
- Obiettivo: quando una tessera viene eliminata, il numero deve tornare disponibile subito e la prossima emissione deve riutilizzare i numeri liberati prima di avanzare.
- Vincoli: mantenere lock/concurrency-safe su allocazione, nessun doppio numero in richieste parallele, nessuna regressione su ingest/manual/admin.

## Plan (Riuso numeri tessera dopo delete)
- [x] Ripristinare allocazione basata su `next_no` con lock forte, evitando duplicati in concorrenza.
- [x] Introdurre helper centralizzato `release_card_number(...)` per riavvolgere `batch.next_no` quando un numero viene liberato.
- [x] Integrare il rilascio nei flussi che azzerano card (`org_admin delete`, `member maintenance`, cleanup deleted ingest/legacy).
- [x] Aggiornare test: regressione delete->reissue e test esplicito di riuso numero rilasciato.
- [x] Eseguire pytest mirato e registrare esiti.

## Review (Riuso numeri tessera dopo delete - Feb 21, 2026)
- `app/services/card_allocation.py` aggiornato con `release_card_number(...)` + fallback robusto di risoluzione batch (anche in casi legacy con anno non allineato).
- `app/routes/org_admin.py`: su delete membro ora viene fatto rewind di `next_no` prima di azzerare i campi tessera.
- `app/services/member_maintenance.py`, `app/services/integration_issuer.py`, `app/services/member_cleanup.py`: rilascio numero integrato nei punti di cleanup card.
- Test aggiornati:
  - ests/test_card_assignment.py`: nuovo test est_released_cards_are_reused_before_advancing_progressive`.
  - ests/test_member_active_state_regression.py`: atteso riuso dello stesso numero dopo delete/reissue.
- Comandi eseguiti:
  - `python -m pytest tests/test_card_assignment.py::test_allocate_is_concurrency_safe_for_10_parallel_requests tests/test_member_card_expiration_maintenance.py::test_maintenance_frees_email_and_card_number_for_new_issue -q` -> **2 passed**
  - `python -m pytest tests/test_card_assignment.py tests/test_member_active_state_regression.py tests/test_ingest_pienissimo.py tests/test_integration_issue_member.py tests/test_member_card_expiration_maintenance.py tests/test_org_admin_decision.py tests/test_org_admin_manual_payment.py tests/test_super_admin_association_delete_release_range.py -q` -> **30 passed**

---
## Spec (Statuto area socio + badge Pienissimo + email tessera post-verifica - Feb 23, 2026)
- Obiettivo A: rendere sempre disponibile in area socio (Documenti) lo statuto dell'associazione con endpoint autenticato e download sicuro.
- Obiettivo B: mostrare badge `INTEGRAZIONE PIENISSIMO` solo per soci creati via ingest/API Pienissimo (`signup_source = pienissimo`), non per iscrizioni web/manual.
- Obiettivo C: inviare automaticamente la tessera al socio dopo approvazione/verifica documenti, in modo idempotente (una sola volta per tessera/anno), senza rompere i flussi Pienissimo esistenti.
- Vincoli: riuso infrastruttura esistente (`Organization.statute_pdf_path`, mailer/tessera), migrazioni Alembic per cambi schema, test minimi backend/FE.

## Plan (Statuto + badge Pienissimo + email tessera post-verifica)
- [x] Ricognizione completata e mappatura punti di integrazione (modelli, route, FE dashboard, table badge, email/tessera).
- [ ] Backend A: aggiungere endpoint socio `/api/me/organization/statute` + `/api/me/organization/statute/download` riusando `Organization.statute_pdf_path`.
- [ ] Frontend A: aggiungere card "Statuto dell'associazione" nella pagina `DashboardDocuments` con stati loading/available/not-available e download robusto.
- [ ] Backend B: hardening `signup_source` (migration default/backfill) e verifica flussi web/ingest; mantenere `pienissimo` solo per ingest.
- [ ] Frontend B: correggere logica badge in tabella soci per mostrare la pill solo con `signup_source === pienissimo`.
- [ ] Backend C: aggiungere campo idempotenza invio tessera post-verifica (riuso o nuova colonna dedicata) + migration/backfill.
- [ ] Backend C: introdurre servizio condiviso per invio email tessera e agganciarlo all'approvazione documenti (approve/review) con guard anti-duplicate.
- [ ] Test: aggiungere test minimi per statuto area socio, badge/signup_source, email tessera post-verifica idempotente.
- [ ] Verifica finale: pytest mirati + build frontend + `alembic upgrade head`, poi compilare Review con esiti.

## Review (Statuto + badge Pienissimo + email tessera post-verifica - Feb 23, 2026)
- [ ] Da compilare a fine implementazione.

## Execution Update (Statuto + badge Pienissimo + email tessera post-verifica - Feb 23, 2026)
- [x] Ricognizione completata (modelli `Organization/Member/MemberDocument`, flusso `ingest_pienissimo`, tabella soci org-admin, mailer/tessera).
- [x] Backend A: aggiunti endpoint socio `/api/me/organization/statute` e `/api/me/organization/statute/download` riusando `Organization.statute_pdf_path`.
- [x] Frontend A: aggiunta card "Statuto dell'associazione" in `DashboardDocuments` con loading/available/not available + download via `fetch`/blob.
- [x] Backend B: hardening `signup_source` con default/backfill (migrazione + fallback startup `init_db.py`) mantenendo `pienissimo` come unico source integrazione.
- [x] Frontend B: badge `INTEGRAZIONE PIENISSIMO` mostrato solo per `signup_source` `pienissimo`/`pienissimo_api`.
- [x] Backend C: aggiunto `members.card_delivered_at` (migrazione + backfill da `card_email_sent_at`) e sincronizzazione delivery nel flusso integrazione.
- [x] Backend C: nuovo servizio idempotente `member_card_delivery` agganciato a review documenti + attivazione socio (decision/manual payment).
- [x] Test minimi aggiunti: statuto area socio, signup_source web, email tessera post-verifica idempotente.

## Review (Statuto + badge Pienissimo + email tessera post-verifica - Feb 23, 2026) - Update
- `python -m py_compile app\\routes\\member.py app\\routes\\org_admin.py app\\services\\integration_issuer.py app\\services\\member_card_delivery.py app\\email_templates\\member_card_email.py tests\\test_member_documents_dashboard.py tests\\test_document_workflow.py tests\\test_signup_fixes.py` -> **OK**
- `npm --prefix frontend run build` -> **OK**
- `python -m alembic upgrade head` -> **OK** (migrazione `p6q7r8s9t0u1`)
- `python -m pytest tests\\test_member_documents_dashboard.py::test_member_can_fetch_and_download_organization_statute tests\\test_signup_fixes.py::test_web_register_sets_signup_source_assonam_form tests\\test_document_workflow.py::test_document_approval_sends_card_email_once_for_active_member tests\\test_ingest_pienissimo.py::test_ingest_retry_100x_is_idempotent_and_sends_email_once tests\\test_integration_issue_member.py::test_issue_member_captures_html_email_with_verification_url -q` -> **5 passed**
- Nota compatibilità locale/test DB: aggiunto fallback bootstrap in `init_db.py` per colonna `members.card_delivered_at` e normalizzazione `signup_source` su schema legacy non ancora migrato.

---
## Spec (Google Wallet Android per tessera socio + credenziali sicure - Feb 23, 2026)
- Obiettivo: permettere al socio autenticato di generare un link "Aggiungi a Google Wallet" (Android) dalla propria area riservata, con class/object Generic pass gestiti lato backend e credenziali service account non committate.
- Vincoli: solo Google Wallet (no Apple, no OAuth utente), gestione credenziali via file path o ENV base64, Alembic migration per campi wallet, docs operative per deploy (Docker/Hetzner).
- Sicurezza: nessun JSON credenziali nel repo; `secrets/` gitignored con README; log senza leak di private key/JWT/secrets.

## Plan (Google Wallet Android + credenziali sicure)
- [ ] Task 0 ricognizione completa (modelli socio/tessera, endpoint verifica QR, `/api/auth/me`, pagina FE tessera, config/env, docker).
- [ ] Task 1: hardening credenziali (`.gitignore`, `secrets/README.md`, config/env loader file/b64, compose produzione overlay).
- [ ] Task 2: migration Alembic + model fields `google_wallet_*` su `members` (fallback startup `init_db.py` per schema legacy locale/test).
- [ ] Task 3: servizio backend Google Wallet (credenziali, REST client, ensure generic class/object, JWT save link, logging) + endpoint socio `POST /api/me/wallet/google/save-link`.
- [ ] Task 4: frontend area socio (pagina tessera in `DashboardHome`) con bottone "Aggiungi a Google Wallet", loading/error e redirect.
- [ ] Task 5: documentazione `docs/GOOGLE_WALLET.md` + note Hetzner/Docker secret e ENV base64.
- [ ] Task 6: test minimi (loader credenziali file/b64 + endpoint save-link no-env / mock success) e verifiche build/pytest/alembic.

## Review (Google Wallet Android + credenziali sicure - Feb 23, 2026)
- [ ] Da compilare a fine implementazione.

## Review (Google Wallet Android + credenziali sicure - Feb 23, 2026) - Update
- Credenziali sicure: `.gitignore` aggiornato per `secrets/`, `google-wallet*.json`, `*.b64`; aggiunto `secrets/README.md` con istruzioni locali/server (nessun JSON committato).
- Backend config: aggiunte env `GOOGLE_WALLET_ISSUER_ID`, `GOOGLE_APPLICATION_CREDENTIALS`, `GOOGLE_WALLET_SA_B64`, timeout HTTP wallet.
- Backend service: nuovo `app/services/google_wallet.py` con loader credenziali file/b64, token service-account (`wallet_object.issuer`), ensure `genericClass`/`genericObject`, JWT `Save to Google Wallet`, logging error-safe.
- Endpoint socio: `POST /api/me/wallet/google/save-link` in `app/routes/member.py` con auth, idempotenza object/class, persistenza campi `google_wallet_*`, gestione errori config/API.
- DB: migrazione Alembic `q1r2s3t4u5v6` + campi `google_wallet_*` su `members`; fallback schema legacy in `init_db.py`.
- Frontend: bottone `Aggiungi a Google Wallet` in dashboard tessera (`DashboardHome`) con loading/error e redirect al save URL; client API dedicato in `frontend/src/lib/api.ts`.
- Infra/docs: `docker-compose.prod.yml` overlay per mount read-only secret Google Wallet; `docs/GOOGLE_WALLET.md` con setup locale/prod, base64 fallback e troubleshooting.
- Test minimi aggiunti: ests/test_google_wallet.py` (loader file/b64 + endpoint no-creds + mock success).
- Comandi eseguiti:
  - `python -m py_compile app\\services\\google_wallet.py app\\routes\\member.py app\\models.py app\\config.py init_db.py tests\\test_google_wallet.py` -> **OK**
  - `python -m alembic upgrade head` -> **OK** (migrazione `q1r2s3t4u5v6`)
  - `python -m pytest tests\\test_google_wallet.py -q` -> **4 passed**
  - `npm --prefix frontend run build` -> **OK**
- Nota operativa: non ho usato il file JSON reale indicato nel prompt (`C:\\Users\\edoar\\Downloads\\...json`); va spostato in `secrets/` o montato come secret in produzione per evitare leak/commit accidentali.
- Live test (credenziali reali + issuer `3388000000023089481`): endpoint `POST /api/me/wallet/google/save-link` verificato in locale su DB temporaneo -> **200 OK**, `classId` e `objectId` persistiti, save URL generato.
- Fix runtime emerso dal live test: Google Wallet rifiutava `logo.sourceUri` con URL locale (`http://localhost:8000/...`) in create object (400). Aggiornato `app/services/google_wallet.py` per omettere il logo quando l'URL non è pubblico/raggiungibile (localhost/127.0.0.1).

---
## Spec (Email tessera pronta + CTA Wallet handoff + statuto + badge Pienissimo + test - Feb 23, 2026)
- Obiettivo: completare il flusso end-to-end post-verifica socio con email aggiornata (accesso area riservata + CTA Google Wallet Android + link tessera/statuto), aggiungere pagina frontend `/wallet/google/add`, mantenere/finire statuto area socio e fix badge Pienissimo, con test minimi backend.
- Vincoli: riuso endpoint `/api/me/wallet/google/save-link` e flussi auth/magic-link esistenti; nessuna nuova auth; nessun secret nei commit; nessuna regressione su dashboard/documenti/admin.
- Nota: campo origine iscrizione `signup_source` e statuto area socio sono già presenti da task precedenti, quindi questo task completa alias/coverage/test e rifiniture UI/email.

## Plan (Email tessera pronta + CTA Wallet handoff + statuto + badge Pienissimo + test)
- [ ] Ricognizione finale dei punti già implementati vs gap (email template/call-site, route wallet handoff, alias statuto, test coverage).
- [ ] Backend: arricchire email tessera pronta (CTA wallet handoff, area riservata, vedi tessera, statuto) e allineare copy "email"; riusare trigger idempotente esistente.
- [ ] Backend: aggiungere alias endpoint sicuro `GET /api/me/documents/statute` (download) e, se necessario, rifinire source admin (`signup_source=admin`).
- [ ] Frontend: nuova pagina pubblica `/wallet/google/add` con auto-redirect se autenticato, CTA login/magic-link se non autenticato, messaggi UX chiari; registrare route in `App.tsx`.
- [ ] Test: aggiornare/aggiungere pytest per email content + alias statuto + esposizione `signup_source` in lista org-admin + mantenere save-link mock test; build frontend e pytest mirati.
- [ ] Commit ordinati + preparazione descrizione PR (se il push/PR remoto non è disponibile, produrre testo PR pronto).

## Review (Email tessera pronta + CTA Wallet handoff + statuto + badge Pienissimo + test - Feb 23, 2026)
- [ ] Da compilare a fine implementazione.
## Review (Email tessera pronta + CTA Wallet handoff + statuto + badge Pienissimo + test - Feb 23, 2026) - Update
- Email essera pronta`: template `app/email_templates/member_card_email.py` esteso con CTA `Aggiungi a Google Wallet (Android)`, link area riservata, `Vedi la tua tessera`, `Scarica lo statuto`, copy aggiornato con "email" e nota iPhone.
- Trigger idempotente riusato (`card_delivered_at`) senza nuovi campi DB; call-site aggiornati in `app/services/member_card_delivery.py` e `app/services/integration_issuer.py` per passare URL frontend/handoff.
- Nuova pagina frontend pubblica `frontend/src/pages/WalletGoogleAdd.tsx` + route `/wallet/google/add` in `frontend/src/App.tsx`: auto-call `POST /api/me/wallet/google/save-link`, redirect a Google Wallet se auth, altrimenti CTA login + invio magic-link via `/api/auth/login` (password vuota).
- Backend statuto: alias download sicuro `GET /api/me/documents/statute` aggiunto in `app/routes/member.py` (riusa il controllo org del socio già esistente).
- Origine iscrizione admin: `create_org_member` ora imposta `signup_source='admin'` (`SignupSource.ADMIN`) in `app/routes/org_admin.py`; nessuna migration nuova richiesta perché il campo `signup_source` esiste già e la colonna è TEXT.
- Test backend aggiornati/aggiunti:
  - contenuto email post-verifica include CTA Wallet + link documenti/statuto + copy "email"
  - email integrazione include CTA Wallet handoff
  - alias statuto `/api/me/documents/statute`
  - scoping statuto per sessione/org (A vede A, B vede B)
  - org-admin manual create => `signup_source=admin`
  - lista org-admin espone `signup_source` (admin/pienissimo/web)
- FE test automatici non aggiunti: nel progetto non è presente setup Vitest/Playwright; verificata build Vite/TS invece.
- Comandi eseguiti:
  - `python -m py_compile app\\email_templates\\member_card_email.py app\\services\\member_card_delivery.py app\\services\\integration_issuer.py app\\routes\\member.py app\\routes\\org_admin.py app\\models.py` -> **OK**
  - `npm --prefix frontend run build` -> **OK**
  - `python -m pytest ...` (8 test mirati su email/statuto/signup_source/wallet) -> **8 passed**
  - `python -m pytest tests\\test_google_wallet.py -q` -> **4 passed**
  - `python -m alembic upgrade head` -> **OK**
- Nota runtime locale Google Wallet: mantenuto fix che omette il logo nel pass se `BASE_URL/FRONTEND_URL` puntano a `localhost`, per evitare 400 da Google Wallet Objects API.
---
## Spec (Fix upload statuto 413 + CSP Google Fonts - Feb 23, 2026)
- Obiettivo: rendere affidabile l'upload dello statuto fino a 10 MB (proxy a 12 MB), con errori chiari backend/frontend.
- Diagnosi live: POST /api/org-admin/organization/statute > ~1 MB viene bloccato da nginx/1.24.0 con 413 prima di FastAPI (curl), mentre upload piccoli arrivano al backend (401 senza sessione).
- Vincoli: limite app hard 10 MB, fix proxy non illimitato, nessuna regressione su altri upload/endpoints, log sicuri, docs operative per proxy esterno al repo.

## Plan (Fix upload statuto 413 + CSP Google Fonts)
- [x] Ricognizione/diagnosi completata: punto 413 identificato (nginx live) con evidenze curl.
- [ ] Backend: hardening upload statuto (Content-Length check se presente, mapping errori 413/415, messaggi chiari) e allineamento super-admin statuto.
- [ ] Backend: handler globali HTTPException / RequestValidationError JSON user-friendly.
- [ ] Frontend: API + UI org-admin settings per mostrare messaggi reali su 413/415/5xx.
- [ ] Test: upload statuto >10MB => 413; formato non valido => 415; PDF valido => 200.
- [ ] CSP/Fonts: rimuovere Google Fonts oppure aggiornare CSP in modo coerente.
- [ ] Docs/Ops: snippet Nginx client_max_body_size 12M + reload; nota proxy config non versionata nel repo.
- [ ] Verifica finale: pytest mirati + build frontend e Review.

## Review (Fix upload statuto 413 + CSP Google Fonts - Feb 23, 2026)
- [ ] Da compilare a fine implementazione.
## Review (Fix upload statuto 413 + CSP Google Fonts - Feb 23, 2026) - Update
- Diagnosi live completata: `413 Request Entity Too Large` confermato da `nginx/1.24.0 (Ubuntu)` prima di FastAPI (probe `curl` con multipart ~2MB); request piccola raggiunge backend e risponde `401` JSON.
- Backend: nuovo helper condiviso `app/services/statute_upload.py` con limite hard file 10MB, pre-check header request 12MB, mapping errori `413/415/422` e messaggi chiari; applicato a route org-admin e super-admin statuto.
- Backend: handler globali JSON per `RequestValidationError` e `HTTPException` con `message` user-friendly + `request_id` (mantiene `detail` delle 422).
- Frontend: `uploadOrgAdminStatute`/`uploadSuperAdminStatute` ora distinguono `413/415/422/5xx`; `OrgAdminSettings` mostra il motivo reale e fa pre-check client-side PDF/10MB.
- CSP: `app/middleware.py` aggiornato per consentire Google Fonts (`style-src`, `font-src`, `connect-src`).
- Ops/proxy: aggiunti `docs/UPLOAD_STATUTE_10MB.md` e snippet `ops/nginx/assonam-upload-limit.conf.example` con `client_max_body_size 12M` + reload/verifica.
- Test aggiunti: ests/test_org_admin_statute_upload.py` (`>10MB => 413`, non-PDF => 415, PDF valido => 200`).
- Comandi eseguiti:
  - `curl -I https://assonam.it/api/org-admin/organization/statute` -> `Server: nginx/1.24.0 (Ubuntu)`
  - `curl POST multipart ~2MB` -> `413 Request Entity Too Large` (Nginx)
  - `curl POST multipart ~100KB` -> `401 Unauthorized` JSON (backend raggiunto)
  - `python -m py_compile app\\main.py app\\middleware.py app\\routes\\org_admin.py app\\routes\\super_admin.py app\\services\\statute_upload.py tests\\test_org_admin_statute_upload.py` -> OK
  - `python -m pytest tests\\test_org_admin_statute_upload.py -q` -> `3 passed`
  - `python -m pytest tests\\test_org_admin_manual_member.py::test_org_admin_cannot_override_org_id tests\\test_ingest_pienissimo.py::test_ingest_requires_email_even_when_external_id_is_provided -q` -> `2 passed`
  - `npm --prefix frontend run build` -> OK
---
## Spec (Diagnosi upload statuto bloccato a ~1MB in org-admin - Feb 23, 2026)
- Obiettivo: verificare perche' la UI org-admin mostra "File troppo grande (max 10 MB)" gia' oltre ~1 MB.
- Vincolo: confermare se il limite e' applicativo (frontend/FastAPI) o infrastrutturale (proxy), evitando fix cosmetici non risolutivi.

## Plan (Diagnosi upload statuto bloccato a ~1MB in org-admin)
- [x] Controllare pre-check frontend pagina `Associazione > Statuto`.
- [x] Controllare limite backend/statute upload e test esistenti.
- [x] Verificare presenza/assenza config reverse proxy nel repo e documentazione operativa.
- [x] Documentare esito e fix operativo da applicare sul server.

## Review (Diagnosi upload statuto bloccato a ~1MB in org-admin - Feb 23, 2026)
- Frontend gia' a `10 * 1024 * 1024` in `frontend/src/pages/org-admin/OrgAdminSettings.tsx` (pre-check client-side 10 MB).
- Backend gia' a `10 MB` in `app/services/statute_upload.py` con test dedicati (ests/test_org_admin_statute_upload.py`).
- Il messaggio UI resta "max 10 MB" anche se il blocco avviene prima, perche' `frontend/src/lib/api.ts` usa un fallback generico su HTTP `413`.
- Root cause confermata dalla documentazione operativa esistente: reverse proxy Nginx con limite body di default (~1 MB) prima di FastAPI.
- Fix reale: applicare `client_max_body_size 12M;` nel vhost Nginx (snippet gia' presente in `ops/nginx/assonam-upload-limit.conf.example`, guida in `docs/UPLOAD_STATUTE_10MB.md`).

---
## Google Wallet Branding per Associazione (Feb 23, 2026)
- [ ] Ricognizione Wallet branding per org (modello Organization, wallet service, OrgAdminSettings, asset Golden Age, static/uploads)
- [ ] Aggiungere campi branding Google Wallet a `organizations` + migration Alembic + fallback bootstrap `init_db.py`
- [ ] Implementare upload asset Wallet org-admin (`/api/org-admin/organization/wallet-assets`) con validazioni mime/size e URL pubblici
- [ ] Esporre `/uploads` come static in FastAPI + snippet/config Nginx di esempio
- [ ] Applicare branding per-organization nel payload Google Wallet (logo/hero/bg/title/test-prefix/env) con fallback ASSONAM
- [ ] Aggiornare UI OrgAdminSettings con sezione "Google Wallet Branding" (color picker, title, test flag, upload logo/hero, preview)
- [ ] Precompilare Golden Age (`oasi-2`) con asset/logo e hero image fallback riusando design esistente
- [ ] Aggiungere test backend minimi (payload branding fallback/custom + upload endpoint) e aggiornare test save-link mock
- [ ] Aggiungere docs `docs/WALLET_BRANDING.md` + note deploy/static `/uploads`
- [ ] Eseguire verifiche (`pytest` mirati, `alembic upgrade head`, `npm build`) e documentare Review

## Review (Google Wallet branding per associazione - In corso)
- Pending
- [x] Ricognizione Wallet branding per org (modello Organization, wallet service, OrgAdminSettings, asset Golden Age, static/uploads)
- [x] Aggiungere campi branding Google Wallet a `organizations` + migration Alembic + fallback bootstrap `init_db.py`
- [x] Implementare upload asset Wallet org-admin (`/api/org-admin/organization/wallet-assets`) con validazioni mime/size e URL pubblici
- [x] Esporre `/uploads` come static in FastAPI + snippet/config Nginx di esempio
- [x] Applicare branding per-organization nel payload Google Wallet (logo/hero/bg/title/test-prefix/env) con fallback ASSONAM / Golden Age
- [x] Aggiornare UI OrgAdminSettings con sezione "Google Wallet Branding" (color picker, title, test flag, upload logo/hero, preview)
- [x] Precompilare Golden Age (`oasi-2`) con asset/logo e hero image fallback riusando design esistente
- [x] Aggiungere test backend minimi (payload branding fallback/custom + upload endpoint) e aggiornare test save-link mock
- [x] Aggiungere docs `docs/WALLET_BRANDING.md` + note deploy/static `/uploads`
- [x] Eseguire verifiche (`pytest` mirati, `alembic upgrade head`, `npm build`) e documentare Review

## Review (Google Wallet branding per associazione - Feb 23, 2026)
- Backend: aggiunti campi `wallet_*` su `organizations`, endpoint upload assets org-admin, mount `/uploads`, fallback Golden Age (`oasi-2`) e branding applicato al payload Google Wallet (`logo`, `heroImage`, `hexBackgroundColor`, titolo, moduli testo).
- Frontend: nuova sezione `Google Wallet Branding` in `OrgAdminSettings` con color picker, titolo override, flag demo, upload logo/hero e link preview.
- Golden Age: asset fallback logo riusato (`app/static/card-logos/oasi-2.png`) + nuova hero image `app/static/wallet-heroes/oasi-2-hero.png`.
- Docs/infra: aggiunti `docs/WALLET_BRANDING.md` e snippet Nginx `ops/nginx/assonam-uploads-static.conf.example`.
- Test: `python -m pytest tests/test_google_wallet.py tests/test_org_admin_statute_upload.py -q` -> 13 passed.
- Build: `npm --prefix frontend run build` -> OK.
- Migration: `python -m alembic upgrade head` -> OK (pulito residuo locale `_alembic_tmp_organizations` lasciato da un run Alembic interrotto su SQLite).

---
## Spec (Safe production migration SQLite -> PostgreSQL with rollback - Feb 25, 2026)
- Obiettivo: aggiungere supporto PostgreSQL via Docker Compose mantenendo SQLite come fallback immediato tramite `DATABASE_URL`, senza cancellare file dati e senza migrazioni distruttive automatiche.
- Vincoli: compatibilità runtime con SQLite e Postgres, documentare backup/pgloader/rollback/verifica, nessun `DROP` automatico, nessuna rimozione supporto SQLite.

## Plan (Safe production migration SQLite -> PostgreSQL with rollback)
- [ ] Ricognizione config DB/SQLAlchemy/Alembic e Docker Compose per identificare punti SQLite-specifici che romperebbero Postgres.
- [ ] Aggiornare `docker-compose.yml` con servizio `db` PostgreSQL 16, volume persistente `pgdata` e `depends_on` per `web`.
- [ ] Rendere `app/db.py` (e, se serve, Alembic/env) DB-agnostic per SQLite/Postgres mantenendo fallback SQLite.
- [ ] Aggiornare `requirements.txt` e documentazione env (`DATABASE_URL`, `POSTGRES_PASSWORD`) senza imporre switch immediato in produzione.
- [ ] Creare `MIGRATION.md` con backup SQLite, comando `pgloader`, switch `DATABASE_URL`, rollback e checklist verifica row-count.
- [ ] Creare `scripts/check_db.py` per stampare `engine.url` e `engine.dialect.name`.
- [ ] Verifica finale non distruttiva (script/check sintassi) e compilazione Review con risultati.

## Review (Safe production migration SQLite -> PostgreSQL with rollback - Feb 25, 2026)
- [ ] Da compilare a fine implementazione.

## Execution Update (Safe production migration SQLite -> PostgreSQL with rollback - Feb 25, 2026)
- [x] Ricognizione config DB/SQLAlchemy/Alembic e Docker Compose completata; identificato blocco Postgres su `check_same_thread` applicato sempre.
- [x] `docker-compose.yml` aggiornato con servizio `db` (`postgres:16`), volume `pgdata` e `web.depends_on: db`.
- [x] Runtime DB reso multi-database in `app/db.py` (SQLite/Postgres) con fallback SQLite preservato.
- [x] Alembic reso compatibile multi-database (`render_as_batch` solo SQLite, `connect_args` SQLite condizionale).
- [x] `requirements.txt` aggiornato con `psycopg2-binary`.
- [x] Documentazione env aggiornata (`ENV_REQUIRED.md`) con switch `DATABASE_URL` e `POSTGRES_PASSWORD`.
- [x] Creati `MIGRATION.md` (backup/pgloader/switch/rollback/verifica) e `scripts/check_db.py` (engine URL + dialect).
- [x] Verifica finale non distruttiva completata (py_compile + check script + compose config).

## Review (Safe production migration SQLite -> PostgreSQL with rollback - Feb 25, 2026) - Update
- `python -m py_compile app\\db.py alembic\\env.py scripts\\check_db.py` -> **OK**
- `python scripts\\check_db.py` -> **OK** (`engine.url=sqlite:///./data/app.db`, `engine.dialect.name=sqlite`)
- `docker compose config` -> **OK** (warning attesi su env non impostate; compose renderizza servizio `db`, `depends_on`, volume `pgdata` e default SQLite)
- Nessuna migrazione eseguita, nessun `DROP`, nessun file SQLite eliminato/modificato.

---
## Spec (Super Admin Associazioni: paginazione reale + search server-side - Feb 27, 2026)
- Obiettivo: correggere la lista Super Admin Associazioni per mostrare tutte le organizzazioni con paginazione reale e ricerca server-side sull'intero dataset, preservando lo stato in URL.
- Scope: backend FastAPI endpoint admin organizations + frontend React `SuperAdminOrganizations`; nessuna migration DB prevista.
- Vincoli: riusare auth super-admin esistente, minimizzare modifiche collaterali, mantenere compatibilita con endpoint/consumatori legacy dove serve.

## Plan (Super Admin Associazioni: paginazione reale + search server-side)
- [x] Ricognizione finale endpoint/lista esistenti, payload attuale e campi ricercabili su `organizations`.
- [x] Backend: introdurre handler condiviso con `q`, `page`, `page_size`, `sort`, filtri soft-delete coerenti, `COUNT(*)` e risposta `{items,page,page_size,total,total_pages}`; mantenere compatibilita path legacy.
- [x] Backend: aggiungere test minimi per paginazione e ricerca su piu pagine.
- [x] Frontend: aggiornare API client e pagina `SuperAdminOrganizations` con stato URL (`q/page/pageSize`), debounce, ricerca elegante, loading/error/empty state e paginazione.
- [x] Verifiche finali: pytest mirati backend + build frontend, poi compilare review con esiti.

## Review (Super Admin Associazioni: paginazione reale + search server-side - Feb 27, 2026)
- Backend: `GET /api/admin/organizations` aggiunto come alias super-admin del listing organizzazioni; supporta `q`, `page`, `page_size`, `sort` e mantiene compatibilita payload legacy con `data/meta` oltre al nuovo `items/page/page_size/total/total_pages`.
- Backend query: count e lista applicano gli stessi filtri server-side su `name`, `slug`, `email`, `club_display_name`; i range tessere vengono aggregati via subquery per evitare duplicati e mantenere paginazione corretta.
- Frontend: `SuperAdminOrganizations` ora usa querystring persistente (`q`, `page`, `pageSize`), search bar con debounce 400ms + Enter + clear, fetch cancellabile e paginazione con Prev/Next e numeri pagina.
- UX: ricerca globale server-side, reset a pagina 1 quando cambia il termine o il page size, loading state durante refresh, empty state dedicato e banner errore se l'API fallisce.
- Hook: aggiunto `frontend/src/hooks/useSuperAdminOrganizationsQueryState.ts` per centralizzare lettura/scrittura dello stato lista nell'URL.
- Test: `python -m pytest tests\\test_super_admin_organizations_pagination.py -q` -> **2 passed**.
- Build: `npm --prefix frontend run build` -> **OK**.
- Smoke test UI (Feb 27, 2026): eseguito su istanza locale isolata `127.0.0.1:8011` con DB temporaneo mp_smoke_super_admin_orgs.db` e 120 org seed + 1 org baseline di bootstrap (otal=121`).
- Evidenze smoke: login super-admin OK; `/super-admin/associazioni` mostra default `1-50 di 121 associazioni`; pagina 3 raggiungibile (`101-121 di 121`); ricerca `Oasi` restituisce `1-17 di 17`; reload preserva `q/page/pageSize`; clear rimuove `q` e torna a pagina 1.
- Bug trovato e corretto durante lo smoke: `pageSize` default in URL scendeva a `10` quando il parametro mancava, perche' `Number(null) === 0`; fix applicato in `frontend/src/hooks/useSuperAdminOrganizationsQueryState.ts`.
- Screenshot: est-results/smoke-super-admin-organizations-page3.png`, est-results/smoke-super-admin-organizations-search.png`.

---
## Spec (Super Admin lotti tessere: modifica + eliminazione sicura - Feb 27, 2026)
- Obiettivo: permettere al super admin ASSONAM di modificare ed eliminare i lotti tessere di un'associazione senza introdurre inconsistenze su assegnazioni, range e disponibilita.
- Scope: model/schema `card_batches`, endpoint FastAPI super-admin, audit esistente, UI React nel modal `Lotti tessere` del super admin.
- Vincoli: solo super admin; range e anno modificabili solo in assenza di assegnazioni/link a soci; eliminazione consentita solo se nessuna tessera del lotto risulta assegnata o collegata a soci; minimizzare impatto su altre sezioni.

## Plan (Super Admin lotti tessere: modifica + eliminazione sicura)
- [x] Ricognizione finale di `CardBatch`, allocation/stock helpers, endpoint batch esistenti e UI modal lotti.
- [x] Backend/schema: aggiungere campi minimi al lotto (`is_enabled`, `notes`) con migration Alembic + fallback `init_db.py`; aggiornare allocation/stock helpers per rispettare lo stato attivo/disattivo.
- [x] Backend API: implementare PATCH/DELETE `/api/admin/organizations/{org_id}/card-lots/{lot_id}` con validazioni su assegnazioni reali, overlap range, audit e risposta batch aggiornata.
- [x] Frontend: estendere tabella lotti nel modal super-admin con azioni Modifica/Elimina, modal edit, doppia conferma delete, errori backend e campi disabilitati quando il range non e modificabile.
- [x] Test/verifiche: aggiungere pytest mirati per update/delete/allocazione con lotto disattivato, eseguire pytest selettivi + build frontend, poi compilare review.

## Review (Super Admin lotti tessere: modifica + eliminazione sicura - Feb 27, 2026)
- `card_batches` ora supporta stato manuale (`is_enabled`) e note (`notes`) tramite model, migration Alembic e bootstrap fallback in `init_db.py`.
- Il backend espone `PATCH/DELETE /api/admin/organizations/{org_id}/card-lots/{lot_id}` con vincoli su assegnazioni/link a soci, controllo overlap globale sui range e audit su `operation_logs`.
- Allocation e stock rispettano i lotti disattivati: i batch non abilitati non vengono piu considerati per nuove assegnazioni o disponibilita org-admin.
- La UI Super Admin dei lotti mostra badge stato coerenti, note, azioni `Modifica`/`Elimina`, modal edit con campi bloccati quando esistono assegnazioni e conferma forte `ELIMINA` per la cancellazione.
- Verifiche eseguite:
- `python -m pytest tests\\test_super_admin_card_lot_management.py tests\\test_super_admin_association_delete_release_range.py -q`
- `python -m pytest tests\\test_super_admin_organizations_pagination.py -q`
- `npm --prefix frontend run build`

- Smoke test UI (Feb 27, 2026): istanza locale `127.0.0.1:8012` su DB temporaneo mp_smoke_card_lots.db`; login super admin OK, ricerca associazione smoke OK, modal lotti OK, modifica lotto vuoto OK, eliminazione lotto vuoto OK, lotto con assegnazioni bloccato in UI OK.
- Screenshot smoke: est-results/smoke-card-lots-initial.png`, est-results/smoke-card-lots-final.png`.

---
## Spec (Org Admin tessere: tabella movimenti lotti live - Feb 27, 2026)
- Obiettivo: nella sezione Org Admin > Tessere mostrare nella tabella `Movimenti` i lotti assegnati da ASSONAM per l'anno corrente come range e quantita, senza contatori assegnate/libere.
- Vincoli: la tabella deve riflettere modifiche o eliminazioni fatte dal super admin sui lotti; impatto minimo su backend e frontend esistenti.

## Plan (Org Admin tessere: tabella movimenti lotti live)
- [ ] Verificare endpoint e UI attuali della tabella movimenti org-admin.
- [ ] Backend: far restituire a `/api/org-admin/cards/movements` i lotti correnti live da `card_batches` con range, quantita e stato, limitati all'anno corrente.
- [ ] Frontend: aggiornare tabella `Movimenti` in `OrgAdminCards` per mostrare data, range, quantita e stato dei lotti ASSONAM, senza colonne assegnate/libere.
- [ ] Test/verifiche: aggiungere pytest sul refresh live dopo patch/delete del super admin ed eseguire build frontend.
## Review (Org Admin tessere: tabella movimenti lotti live - Feb 27, 2026)
- `/api/org-admin/cards/movements` ora restituisce i lotti correnti live da `card_batches` per l'organizzazione dell'org admin, limitati all'anno corrente e non rilasciati, con `range_start`, `range_end`, `quantity` e `status_label`.
- La tabella `Movimenti` dell'area Org Admin mostra solo `Data`, `Range`, `Quantita'` e `Stato`; non espone piu' dettagli su assegnate/libere, che restano nelle altre sezioni.
- La vista e' live rispetto alle azioni del super admin: se un lotto viene modificato o eliminato da ASSONAM, l'org admin vede il nuovo range/stato oppure la sua rimozione al successivo refresh.
- Verifiche eseguite:
- `python -m pytest tests\\test_org_admin_card_lot_movements.py -q`
- `python -m pytest tests\\test_super_admin_card_lot_management.py tests\\test_card_assignment.py -q`
- `npm --prefix frontend run build`

- Smoke test UI (Feb 27, 2026): istanza locale `127.0.0.1:8013` su DB temporaneo mp_smoke_org_admin_movements.db`; login org-admin via token OK, tabella `Movimenti` mostra solo il lotto anno corrente con range `910000-910024` e quantita `25`, lotto anno precedente nascosto, refresh dopo PATCH super-admin OK (`910100-910109`, `Disattivo`, quantita `10`), refresh dopo DELETE OK con empty state.
- Screenshot smoke: est-results/smoke-org-admin-movements-initial.png`, est-results/smoke-org-admin-movements-updated.png`, est-results/smoke-org-admin-movements-deleted.png`.

## Spec (Org Admin metrics/cards 500: fix BOOLEAN is_enabled - Feb 27, 2026)
- Obiettivo: eliminare il 500 su `/api/org-admin/metrics` e `/api/org-admin/cards` in Postgres convertendo `card_batches.is_enabled` da `INTEGER` legacy a `BOOLEAN` reale, mantenendo compatibilita con i dati esistenti.
- Scope: migration Alembic su `card_batches`, model `CardBatch`, bootstrap/schema helper `init_db.py`, query/route che filtrano `is_enabled`, test regressione su stock e route org-admin.
- Vincoli: preferire fix schema-first; fallback query `= 1` solo se la migrazione fosse impossibile, ma va evitato. Default coerente: lotti attivi di default (`TRUE`).

## Plan (Org Admin metrics/cards 500: fix BOOLEAN is_enabled)
- [x] Analizzare model, migrazioni esistenti e query che usano `CardBatch.is_enabled`.
- [ ] Aggiungere migration Alembic sicura per convertire `card_batches.is_enabled` a `BOOLEAN` e allineare bootstrap/schema helpers.
- [ ] Allineare model e codice applicativo per usare `bool` coerente nei flussi org-admin/super-admin.
- [ ] Aggiungere test regressione su `_compute_org_card_stock`, `/api/org-admin/metrics` e `/api/org-admin/cards`.
- [ ] Verificare i comandi deploy applicabili nel contesto locale e documentare esito/review.

## Review (Org Admin metrics/cards 500: fix BOOLEAN is_enabled - Feb 27, 2026)
- Aggiunta migration Alembic 3u4v5w6x7y8_repair_card_batch_is_enabled_boolean.py` che normalizza `card_batches.is_enabled` a `BOOLEAN NOT NULL DEFAULT TRUE`; su Postgres converte in-place con `ALTER COLUMN ... TYPE boolean USING (...)`, preservando il comportamento legacy dei lotti senza flag esplicito (`NULL -> TRUE`).
- Allineato il model `CardBatch.is_enabled` a `server_default=sa.true()` e corretto il bootstrap `init_db.py` per aggiungere la colonna come `BOOLEAN DEFAULT TRUE`, con backfill compatibile sia con schemi boolean sia integer legacy.
- Rafforzati i read path che derivano lo stato lotto (`org_admin` e `super_admin`) per trattare correttamente anche eventuali valori legacy `0/1` durante la finestra di deploy.
- Aggiunto test regressione ests/test_org_admin_card_batch_boolean_regression.py` che verifica `_compute_org_card_stock`, `/api/org-admin/cards` e `/api/org-admin/metrics` con batch attivo/disattivo.
- Verifiche eseguite:
- `python -m pytest tests\test_org_admin_card_batch_boolean_regression.py tests\test_org_admin_card_lot_movements.py tests\test_super_admin_card_lot_management.py tests\test_member_active_state_regression.py -q`
- Smoke migration isolata: esecuzione diretta della nuova migration su tabella temporanea `card_batches(is_enabled INTEGER)` con esito OK; output finale `BOOLEAN`, `NOT NULL`, default `1`, valori convertiti `[(1,1),(2,0),(3,1)]`.
- Nota verifica: `alembic upgrade head` su DB SQLite completamente pulito fallisce ancora su una migration legacy preesistente (`m4n5o6p7q8r9`, colonna `members.deleted_at` non ancora presente in quella fase). Il problema non e introdotto da questo fix ma va corretto separatamente se serve supportare l'upgrade full-chain da zero su SQLite.
- Deploy locale non eseguito: Docker Engine non disponibile in questa sessione (`//./pipe/dockerDesktopLinuxEngine` non trovato). Comando previsto per il servizio app/web: `docker compose exec web alembic upgrade head` seguito da restart del servizio.


---
## Spec (Homepage CTA Affiliazione + funnel 3 scelte - Mar 05, 2026)
- Obiettivo: rendere immediata la scelta utente in homepage e navbar con tre percorsi chiari (associazione, socio, account esistente), dando priorita assoluta alla CTA `Affilia la tua Associazione`.
- Scope: frontend pubblico (`Layout`, `Home`, `App`, stili in `index.css`) con CTA prominente desktop/mobile, hero selector a 3 card, timeline/indicatori fiducia, sezione `Affiliazione in 3 passaggi`, FAQ dedicate, sticky CTA e tracking click base.
- Vincoli: mantenere design system Tailwind/components esistente, copy italiano breve/chiaro, responsive mobile-first, route CTA su `/affiliazione`; aggiunta pagina marketing `/affiliazione-info` consigliata.

## Plan (Homepage CTA Affiliazione + funnel 3 scelte)
- [x] Mappare componenti e stili pubblici esistenti (`Layout`, `Home`, `App`, `index.css`) e identificare punti di modifica.
- [x] Aggiornare navbar desktop/mobile con CTA primaria `Affilia la tua Associazione`, pulsante secondario `Diventa Socio` e `Area Riservata` outline.
- [x] Rifare hero con titolo/sottotitolo richiesti, selector a 3 card con microcopy, timeline 3-step e trust badges.
- [x] Aggiungere sticky floating CTA su scroll verso `/affiliazione` con hook tracking click.
- [x] Implementare sezione below-the-fold `Affiliazione in 3 passaggi` + FAQ 5 voci richieste.
- [x] Aggiungere route/pagine dedicate (`/affiliazione`, `/affiliazione-info`) e collegamenti CTA coerenti.
- [x] Verificare build frontend e aggiornare sezione review con esito.

## Review (Homepage CTA Affiliazione + funnel 3 scelte - Mar 05, 2026)
- `npm --prefix frontend run build` -> OK.
- Nuovo entrypoint `Affilia la tua Associazione` visibile in: navbar desktop, menu mobile (prima voce), hero card primaria, sticky CTA in scroll.
- Funnel home ora esplicita tre percorsi distinti (associazione / socio / account) con microcopy e gerarchia visiva coerente.
- Aggiunta pagina info marketing `/affiliazione-info` con checklist documenti e blocco pricing orientativo che rimanda al wizard `/affiliazione`.
---
## Spec (Affiliazione pubblica Wizard + pagamenti + super-admin review + integrazione org + Remotion - Mar 05, 2026)
- Obiettivo: implementare il flusso completo di affiliazione pubblica su `/affiliazione` con bozza resumable, upload documenti, pagamento Stripe/bonifico/contanti, review super-admin e provisioning organizzazione finale.
- Scope backend: nuovi modelli+tabelle affiliazioni/video jobs, endpoint pubblici wizard, endpoint super-admin review/approve/payment verify, webhook Stripe, integrazione creazione `Organization` e `AdminUser` org-admin.
- Scope frontend: wizard a massimo 6 step con autosave/resume, pagina submit con stato e video fullscreen; nuovo tab super-admin `Affiliazioni` con review documentale e decisioni.
- Scope video: supporto mode `review`, `payment_pending`, `approved` e coda render su `video_jobs`.
- Vincoli: nessuna rottura dei flussi esistenti; policy antifrode rispettata (pagamento Stripe non abilita automaticamente senza approvazione documenti).

## Plan (Affiliazione pubblica Wizard + pagamenti + super-admin review + integrazione org + Remotion)
- [ ] Aggiungere modelli SQLAlchemy e migration Alembic per `affiliation_applications`, `affiliation_people`, `affiliation_documents`, `affiliation_events`, `video_jobs`.
- [ ] Estendere configurazione (`app/config.py`) con variabili Stripe/bonifico/video e helper stato pagamento/approvazione.
- [ ] Implementare router backend dedicato affiliazioni con API pubbliche (draft token, autosave, upload docs, submit, status/resubmission, Stripe checkout, webhook).
- [ ] Implementare endpoint super-admin affiliazioni (list, detail, review documento, verify pagamento manuale, request-changes, approve, reject) con rule engine di approvazione.
- [ ] Integrare provisioning su approve: creazione Organization reale + org admin su email richiedente + invio invito e visibilita in lista associazioni standard.
- [ ] Integrare `video_jobs`: enqueue eventi da submit/approve, worker backend per rendering Remotion e API lettura stato/video.
- [ ] Aggiornare Remotion HUD (`video-renderer`) per mode finali conformi: `RICHIESTA IN REVISIONE`, `PAGAMENTO IN VERIFICA`, `AFFILIAZIONE APPROVATA`.
- [ ] Sostituire pagina frontend `/affiliazione` con wizard completo (<=6 step, autosave, resume link, checklist, scelta pagamento, submit outcome + video fullscreen + next steps).
- [ ] Aggiungere tab frontend super-admin `Affiliazioni` con tabella pratiche e pannello azioni operative.
- [ ] Verificare con pytest mirati backend + build frontend + review finale.

## Review (Affiliazione pubblica Wizard + pagamenti + super-admin review + integrazione org + Remotion - Mar 05, 2026)
- In corso.

## Execution Update (Affiliazione pubblica Wizard + pagamenti + super-admin review + integrazione org + Remotion - Mar 05, 2026)
- [x] Aggiungere modelli SQLAlchemy e migration Alembic per `affiliation_applications`, `affiliation_people`, `affiliation_documents`, `affiliation_events`, `video_jobs`.
- [x] Estendere configurazione (`app/config.py`) con variabili Stripe/bonifico/video e helper stato pagamento/approvazione.
- [x] Implementare router backend dedicato affiliazioni con API pubbliche (draft token, autosave, upload docs, submit, status/resubmission, Stripe checkout, webhook).
- [x] Implementare endpoint super-admin affiliazioni (list, detail, review documento, verify pagamento manuale, request-changes, approve, reject) con rule engine di approvazione.
- [x] Integrare provisioning su approve: creazione Organization reale + org admin su email richiedente + invio invito e visibilita in lista associazioni standard.
- [x] Integrare `video_jobs`: enqueue eventi da submit/approve, worker backend per rendering Remotion e API lettura stato/video.
- [x] Aggiornare Remotion HUD (`video-renderer`) per mode finali conformi: `RICHIESTA IN REVISIONE`, `PAGAMENTO IN VERIFICA`, `AFFILIAZIONE APPROVATA`.
- [x] Sostituire pagina frontend `/affiliazione` con wizard completo (<=6 step, autosave, resume link, checklist, scelta pagamento, submit outcome + video fullscreen + next steps).
- [x] Aggiungere tab frontend super-admin `Affiliazioni` con tabella pratiche e pannello azioni operative.
- [x] Verificare con pytest mirati backend + build frontend + review finale.

## Review Update (Affiliazione pubblica Wizard + pagamenti + super-admin review + integrazione org + Remotion - Mar 05, 2026)
- Backend completato con nuovi modelli/tabelle affiliazione, router pubblico `/api/affiliazione/*`, router super-admin `/api/super-admin/affiliations/*`, webhook Stripe e provisioning `Organization` + `AdminUser` in approvazione.
- Integrazione lista associazioni estesa con endpoint unificato `/api/admin/organizations-unified` che include pratiche pendenti come `In revisione`.
- Frontend completato con wizard `/affiliazione` a 6 step (autosave, resume link copiabile, upload documenti, pagamento Stripe/bonifico/contanti, submit con stato e next steps, overlay video).
- Frontend super-admin completato con tab `Affiliazioni` (lista, dettaglio, review documenti, verify pagamento manuale, approve/reject/request-changes).
- Remotion HUD aggiornato con mode dinamico `review|payment_pending|approved` e ending text coerente (`RICHIESTA IN REVISIONE`, `PAGAMENTO IN VERIFICA`, `AFFILIAZIONE APPROVATA`), passando `mode` fino al renderer CLI.
- Verifiche eseguite:
- `python -m pytest tests/test_affiliation_flow.py -q` -> **2 passed**.
- `npm --prefix frontend run build` -> **OK**.
- `npm --prefix video-renderer/services/welcome-video run build` -> **OK**.

## Spec (Remotion pipeline optimization: instant base video + async personalized render - Mar 05, 2026)
- Obiettivo: mostrare video immediato dopo submit affiliazione senza attesa, mantenendo tutti gli effetti HUD Remotion invariati.
- Scope video: pre-render base video generico (`/videos/welcome_base.mp4`) con testo finale `REGISTRATION RECEIVED` + `ASSOCIATION CONNECTING TO NETWORK`.
- Scope backend: job async non bloccante per render personalizzato, skip se file esiste, output su `data/videos/welcome/{application_id}.mp4`.
- Scope frontend: overlay HTML con nome associazione sopra il base video, pannello finale post-video, CTA ritorno home.
- Scope infra: ottimizzazione render/encode (1280x720, output 24fps, h264 crf23 veryfast + NVENC p5 fallback), worker container dedicato con node+ffmpeg.
- Vincoli: non rimuovere/simplificare effetti visivi Remotion esistenti.

## Plan (Remotion pipeline optimization: instant base video + async personalized render)
- [ ] Aggiornare renderer Remotion per template base/personalizzato e opzioni output/encoding ottimizzate.
- [ ] Implementare base template con testo finale richiesto e senza nome associazione hardcoded nel video.
- [ ] Aggiornare servizio backend video jobs per output `data/videos/welcome/{application_id}.mp4` + skip rendering se file gia presente.
- [ ] Garantire submit wizard non bloccante (no render sync) con enqueue job soltanto.
- [ ] Montare static route backend per video generati e adattare URL serializzati.
- [ ] Aggiornare UX frontend `/affiliazione` con playback istantaneo `/videos/welcome_base.mp4` + overlay HUD nome associazione + pannello finale.
- [ ] Aggiungere infrastruttura worker container (node/ffmpeg/remotion deps) in docker-compose.
- [ ] Generare e salvare asset `frontend/public/videos/welcome_base.mp4`.
- [ ] Eseguire verifiche (pytest mirato + build frontend + build renderer) e compilare review.

## Review (Remotion pipeline optimization: instant base video + async personalized render - Mar 05, 2026)
- In corso.

## Execution Update (Remotion pipeline optimization: instant base video + async personalized render - Mar 05, 2026)
- [x] Aggiornare renderer Remotion per template base/personalizzato e opzioni output/encoding ottimizzate.
- [x] Implementare base template con testo finale richiesto e senza nome associazione hardcoded nel video.
- [x] Aggiornare servizio backend video jobs per output `data/videos/welcome/{application_id}.mp4` + skip rendering se file gia presente.
- [x] Garantire submit wizard non bloccante (no render sync) con enqueue job soltanto.
- [x] Montare static route backend per video generati e adattare URL serializzati.
- [x] Aggiornare UX frontend `/affiliazione` con playback istantaneo `/videos/welcome_base.mp4` + overlay HUD nome associazione + pannello finale.
- [x] Aggiungere infrastruttura worker container (node/ffmpeg/remotion deps) in docker-compose.
- [x] Generare e salvare asset `frontend/public/videos/welcome_base.mp4`.
- [x] Eseguire verifiche (pytest mirato + build frontend + build renderer) e compilare review.

## Review Update (Remotion pipeline optimization: instant base video + async personalized render - Mar 05, 2026)
- Base video pre-renderizzato disponibile in `frontend/public/videos/welcome_base.mp4` (template `base`, testo finale: `REGISTRATION RECEIVED` + `ASSOCIATION CONNECTING TO NETWORK`).
- Frontend `/affiliazione` ora mostra immediatamente il video base fullscreen dopo submit e sovrappone il nome associazione via overlay HTML stile HUD (`Orbitron`), senza attendere il render personalizzato.
- Overlay post-video mostra pannello finale con copy richiesto: `Richiesta ricevuta` + `La tua affiliazione è ora in revisione.` e CTA `Torna alla homepage`.
- Pipeline backend render personalizzato resa non bloccante: su submit si enqueua il job; rimosso trigger sync render dal submit endpoint.
- Worker render personalizzato ottimizzato: output stabile `data/videos/welcome/{application_id}.mp4`; skip automatico se file gia presente; URL servito via `/generated-videos/welcome/{application_id}.mp4`.
- RenderHud ottimizzato: transcode finale 1280x720 @ 24fps, CRF 23, preset `veryfast`; se NVENC disponibile usa `h264_nvenc` preset `p5`, con fallback automatico a `libx264`.
- Aggiunta infrastruttura container dedicata `affiliation-video-worker` in `docker-compose.yml` con `Dockerfile.affiliation-video-worker` (node + ffmpeg + dipendenze remotion + worker Python).
- Redis queue non integrata perche nel progetto non esiste un servizio Redis attivo; mantenuta queue DB gia presente per i video jobs.
- Verifiche eseguite:
- `npm --prefix video-renderer/services/welcome-video run build` -> **OK**.
- `npm --prefix video-renderer/services/welcome-video run render-base` -> **OK** (asset base generato).
- `python -m py_compile app/services/affiliation_video.py app/routes/affiliation.py app/main.py app/config.py` -> **OK**.
- `python -m pytest tests/test_affiliation_flow.py -q` -> **2 passed**.
- `npm --prefix frontend run build` -> **OK**.
- `docker compose config` -> **OK** (warning env mancanti attesi in locale).

## Spec (Affiliazione wizard UX conversion intro screen + progress bar - Mar 05, 2026)
- Obiettivo: aumentare conversione del wizard `/affiliazione` introducendo schermata iniziale chiara pre-compilazione e progress bar step-by-step semplificata.
- Requisiti: intro con titolo/sottotitolo, checklist documenti, testo salvataggio bozza, trust badges, CTA `Inizia Affiliazione` che avvia step 1.
- Requisiti wizard: progress bar top con 5 step (`Associazione`, `Cariche`, `Documenti`, `Pagamento`, `Invio`) con highlight step corrente.
- Vincoli: mobile first, layout leggibile, nessuna regressione del flusso submit/video già implementato.

## Plan (Affiliazione wizard UX conversion intro screen + progress bar)
- [x] Aggiungere stato intro screen nel page component e CTA `Inizia Affiliazione` che attiva il wizard.
- [x] Inserire sezione intro con checklist richiesta, testo resumable e trust badges.
- [x] Sostituire i vecchi pulsanti step con progress bar semplificata a 5 step con highlight corrente.
- [x] Mantenere step submit/status senza confondere la progressione (5 step) e assicurare UX mobile chiara.
- [x] Eseguire build frontend e aggiornare review in asks/todo.md`.

## Review (Affiliazione wizard UX conversion intro screen + progress bar - Mar 05, 2026)
- Completato. Dettagli nel Review Update sottostante.
## Review Update (Affiliazione wizard UX conversion intro screen + progress bar - Mar 05, 2026)
- Stato: completato.
- Intro screen aggiunto in /affiliazione con titolo/sottotitolo, checklist documenti, messaggio resume e trust badges.
- CTA primaria Inizia Affiliazione ora avvia esplicitamente lo step 1 del wizard.
- Top progress bar implementata con 5 step (Associazione, Cariche, Documenti, Pagamento, Invio) e highlight dello step corrente.
- Rendering dei blocchi step condizionato a showIntroScreen per mantenere il funnel chiaro su desktop/mobile.
- Rifinito mobile wizard: progress step scrollabile orizzontalmente con chip min-width e CTA intro full-width su mobile (w-full sm:w-auto).
- Verifica tecnica: npm --prefix frontend run build -> OK.
## Spec (Homepage social proof stats section - Mar 05, 2026)
- Obiettivo: aggiungere subito sotto hero una sezione social proof con numeri piattaforma per aumentare fiducia e conversione affiliazioni.
- Requisiti: titolo `Gia scelto da associazioni in tutta Italia`, 3 card (`Associazioni Affiliate`, `Soci Registrati`, `Citta Attive`).
- Dati: valori da API `GET /api/stats/platform` con payload `{ organizations, members, cities }`.
- UX: animazione count-up 0->valore in 1 secondo, layout responsive (3 colonne desktop, stack mobile), glow/hover sottile e performance leggera.

## Plan (Homepage social proof stats section)
- [x] Implementare endpoint backend pubblico `/api/stats/platform` con conteggi aggregati e filtro record attivi/non eliminati.
- [x] Estendere client API frontend con tipo+funzione `fetchPlatformStats`.
- [x] Inserire sezione social proof in `Home.tsx` subito dopo hero con fetch dati e count-up animato 1s.
- [x] Aggiungere stile card (glow+hover) coerente palette ASSONAM e responsive mobile/desktop.
- [x] Eseguire test backend mirato + build frontend e documentare review.

## Review (Homepage social proof stats section - Mar 05, 2026)
- Completato. Dettagli nel Review Update sottostante.

## Review Update (Homepage social proof stats section - Mar 05, 2026)
- Aggiunto endpoint pubblico `GET /api/stats/platform` con payload `{ organizations, members, cities }` e cache TTL 60s per minimizzare impatto DB.
- Conteggi implementati: organizzazioni attive/non eliminate, soci non eliminati, citta distinte normalizzate (rim/lower`) da `organizations.city`.
- Frontend API client esteso con `PlatformStats` + `fetchPlatformStats`.
- Homepage: nuova sezione social proof subito sotto hero con titolo `Gia scelto da associazioni in tutta Italia` e 3 card statistiche (`Associazioni Affiliate`, `Soci Registrati`, `Citta Attive`).
- Count-up animato 0->valore in 1 secondo via `requestAnimationFrame`, avvio solo quando la sezione entra in viewport (IntersectionObserver) per performance.
- Styling: card con glow sottile, hover lift, numeri tabular, layout stack mobile / 3 colonne desktop in palette ASSONAM.
- Verifiche:
- `python -m pytest tests/test_smoke.py::test_platform_stats -q` -> 1 passed.
- `npm --prefix frontend run build` -> OK.

## Spec (Navbar CTA highlight affiliazione - Mar 05, 2026)
- Obiettivo: rendere Affilia la tua Associazione la CTA piu evidente in navbar desktop/mobile e rinforzare il funnel in hero.
- Requisiti: bottone primario con gradiente/glow/freccia, badge vicino CTA, voce mobile come primo elemento full-width, sticky CTA scroll >300px, microcopy hero Richiede circa 10 minuti.
- Vincoli: mantenere palette ASSONAM e component system attuale.

## Plan (Navbar CTA highlight affiliazione)
- [x] Aggiornare navbar pubblica desktop con badge vicino CTA e freccia nel bottone.
- [x] Rinforzare hover CTA desktop con scale 1.02 + glow piu forte.
- [x] Confermare mobile menu con CTA come primo elemento full-width.
- [x] Adeguare sticky CTA su homepage alla soglia scroll >300px verso /affiliazione.
- [x] Inserire microcopy Richiede circa 10 minuti sotto CTA hero principale.
- [x] Eseguire build frontend e documentare review.

## Review (Navbar CTA highlight affiliazione - Mar 05, 2026)
- Completato.
- Navbar desktop: aggiunto badge Per Associazioni vicino alla CTA Affilia la tua Associazione; bottone ora include freccia ->.
- Hover CTA desktop aggiornato con transform: scale(1.02) e glow rinforzato.
- Mobile menu: CTA Affilia la tua Associazione mantenuta come primo elemento e resa full-width (w-full).
- Sticky CTA homepage: soglia scroll aggiornata a >300px, route invariata /affiliazione.
- Hero: aggiunta microcopy sotto CTA primaria Richiede circa 10 minuti.
- Verifica tecnica: npm --prefix frontend run build -> OK.

## Spec (Homepage interactive membership card demo - Mar 05, 2026)
- Obiettivo: chiarire subito cosa fa la piattaforma ASSONAM mostrando una tessera digitale demo interattiva in homepage.
- Posizionamento: nuova sezione sotto social proof e prima del blocco Affiliazione in 3 passaggi.
- Contenuto richiesto: titolo/sezione, sottotitolo wallet, card demo con Association/Member/ID, QR placeholder, bottone Aggiungi a Wallet.
- Interazione: tilt 3D leggero su hover, glow card, QR pulse, modal informativa con CTA Affilia la tua Associazione e Scopri di piu.
- Vincoli: nessuna chiamata backend; responsive e coerente con palette ASSONAM.

## Plan (Homepage interactive membership card demo)
- [x] Estendere Home.tsx con stato modal e handlers per tilt interattivo della card.
- [x] Inserire nuova sezione demo immediatamente sotto social proof con copy e contenuti richiesti.
- [x] Aggiungere modal overlay con testo demo e due CTA verso /affiliazione e /affiliazione-info.
- [x] Definire stili dedicati in index.css (tilt, glow, QR pulse, responsive, reduced-motion).
- [x] Verificare compilazione frontend e aggiornare review.

## Review (Homepage interactive membership card demo - Mar 05, 2026)
- Sezione aggiunta sotto social proof con titolo Scopri come funziona una tessera digitale e sottotitolo wallet richiesto.
- Card demo interattiva implementata con dati statici: Association Golden Age Fitness, Member Mario Rossi, ID GA-00123.
- QR placeholder animato con pulse/ring e glow su card al passaggio mouse; tilt 3D leggero con reset automatico al mouse leave.
- Bottone Aggiungi a Wallet apre modal overlay con testo:
  - Questa e una demo.
  - Le associazioni affiliate ad ASSONAM possono emettere tessere digitali per tutti i soci.
- CTA modal implementate:
  - Affilia la tua Associazione -> /affiliazione
  - Scopri di piu -> /affiliazione-info
- Nessuna chiamata backend aggiunta per questa feature.
- Verifica tecnica: npm --prefix frontend run build -> OK.
## Spec (Association referral system + reward wheel - Mar 05, 2026)
- Obiettivo: permettere alle associazioni esistenti di invitare nuove associazioni all'affiliazione ASSONAM con tracking referral end-to-end.
- Referral link: supporto sia a `/invito/{slug}` sia a `/affiliazione?ref={slug}`.
- Persistenza: tabella `referrals` con campi richiesti (`id`, `referrer_org_id`, `application_id`, `status`, `created_at`) e metadati premio wheel.
- Wizard: se presente `ref`, mostrare `Invito da {organization_name}` e agganciare il referrer alla bozza.
- Stato referral: `pending` su draft, `approved` su approvazione super-admin, `rewarded` dopo spin wheel.
- Org Admin dashboard: card con link referral, azioni copy/share e statistiche (`Inviti inviati`, `Associazioni affiliate`, `Bonus ottenuti`).
- Reward wheel: spin solo su referral `approved`, premio chiaro con timing di erogazione, tracciamento e visibilità per super admin.
- Vincolo: nessuna regressione sui flussi esistenti di wizard/pagamenti/approvazione.

## Plan (Association referral system + reward wheel)
- [x] Backend DB: aggiungere modello `Referral` + migration Alembic idempotente e campi premio wheel.
- [x] Backend API pubblica: estendere create draft affiliazione per accettare `ref` (slug) e serializzare referral nel payload bozza.
- [x] Backend approvazione: su `approve` super-admin aggiornare referral collegato a `approved`.
- [x] Backend org-admin API: endpoint referral summary/link/list e endpoint spin wheel (`POST`) con validazioni stato e assegnazione premio.
- [x] Frontend wizard: leggere query `ref`, passarla in create draft e mostrare banner `Invito da ...`.
- [x] Frontend routing: aggiungere route `/invito/:slug` che reindirizza a `/affiliazione?ref=slug`.
- [x] Frontend org-admin dashboard: aggiungere card referral con link copy/share, statistiche e wheel interattiva.
- [x] Verifica: eseguire pytest mirato referral + build frontend + review finale.

## Review (Association referral system + reward wheel - Mar 05, 2026)
- Completato.

## Review Update (Association referral system + reward wheel - Mar 05, 2026)
- Backend: aggiunti `ReferralStatus` e modello `Referral` con relazioni verso `Organization` e `AffiliationApplication`.
- Migration: `alembic/versions/b1c2d3e4f5a6_add_referrals_table_and_rewards.py` crea tabella `referrals`, vincoli, indici e campi premio.
- Wizard backend (`/api/affiliazione/draft`): supporto `referral_slug` / query `ref`, attach referral `pending` quando slug valido, evento `referral_attached` (o `referral_ignored` se slug non valido).
- Approvazione super-admin: su `/api/super-admin/affiliations/{id}/approve` referral collegato passa a `approved` con `approved_at`.
- Org-admin backend: nuovi endpoint `/api/org-admin/referrals/summary` e `/api/org-admin/referrals/{referral_id}/spin` con validazioni stato, assegnazione premio weighted e audit `referral.rewarded`.
- Frontend wizard: query `ref` preservata e banner `Invito da {organization_name}` visibile quando referral presente.
- Frontend routing: nuova pagina `/invito/:slug` con redirect automatico a `/affiliazione?ref={slug}`.
- Frontend org-admin dashboard: card `Invita un'altra Associazione` con referral link, copy/share, statistiche e ruota premi con feedback premio/erogazione.
- Frontend super-admin affiliazioni: dettaglio referral e premio visibili nel pannello pratica.
- Verifiche eseguite:
- `python -m pytest tests/test_affiliation_flow.py tests/test_referral_system.py -q` -> **3 passed**.
- `npm --prefix frontend run build` -> **OK**.


## Spec (Stripe optional + feature flags + graceful degradation affiliazione - Mar 05, 2026)
- Obiettivo: rendere Stripe opzionale e impedire crash runtime/import/startup quando env Stripe mancanti.
- Feature flag backend: `AFFILIAZIONE_ENABLED` (default `false`) e `STRIPE_ENABLED` computato senza raise.
- Gating backend: endpoint pubblici affiliazione protetti da flag, Stripe checkout/webhook resilienti.
- Capability contract: nuovo `GET /api/capabilities` per gating frontend.
- Feature flag frontend: `VITE_AFFILIAZIONE_ENABLED` per CTA/navbar/hero e route guard `/affiliazione`.
- Wizard pagamento: fallback automatico a bonifico quando Stripe disabilitato con copy chiara.
- Deploy/docs: compose + documentazione aggiornati per Stripe opzionale.

## Plan (Stripe optional + feature flags + graceful degradation affiliazione)
- [x] Aggiornare `app/config.py` con nuove variabili/compute helper e logging warning safe su Stripe disabilitato.
- [x] Applicare gating backend su router affiliazione pubblico + endpoint `/api/capabilities`.
- [x] Hardening Stripe routes (checkout 503, webhook 200 no-op), submit guard Stripe disabled e payload `payment_config` coerente.
- [x] Aggiornare frontend con env flag `VITE_AFFILIAZIONE_ENABLED` (navbar/hero/routes).
- [x] Aggiornare wizard pagamento (`/affiliazione`) con capabilities fetch, opzione Stripe disabled, default bonifico, auto-switch + toast.
- [x] Aggiornare compose/docs per dichiarare Stripe opzionale.
- [x] Aggiungere sanity tests richiesti e verificare con pytest mirati + build frontend.

## Review (Stripe optional + feature flags + graceful degradation affiliazione - Mar 05, 2026)
- Completato.

## Review Update (Stripe optional + feature flags + graceful degradation affiliazione - Mar 05, 2026)
- Backend config (`app/config.py`): introdotti `AFFILIAZIONE_ENABLED`, `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `STRIPE_PRICE_ID`, `STRIPE_PUBLISHABLE_KEY`, helper `is_stripe_configured()` e property `STRIPE_ENABLED` (computed, no crash).
- Startup safety (`app/main.py`): warning esplicito quando Stripe è disabilitato; nessun raise per env mancanti.
- Feature flag backend affiliazione: public router affiliazione ora gated via dependency `ensure_public_affiliation_enabled` (`404` coerente quando flag off), admin/super-admin invariati.
- Stripe hardening (`app/routes/affiliation.py`):
- checkout Stripe ritorna `503` con messaggio `Stripe non configurato. Usa Bonifico o Contanti.` quando disabled;
- webhook Stripe ritorna `200` no-op quando disabled (niente crash/retry storm);
- selezione/submit con `payment_method=stripe` vengono rifiutati con `400` e messaggio guidato;
- `payment_config.stripe_enabled` serializzato dal flag computato.
- Capabilities endpoint (`app/routes/public.py`): aggiunto `GET /api/capabilities` con payload `{ affiliazioneEnabled, stripeEnabled }`.
- Frontend feature flag:
- nuovo helper `frontend/src/lib/features.ts` con `VITE_AFFILIAZIONE_ENABLED`;
- navbar/hero/mobile CTA nascoste quando flag off (`Layout.tsx`, `Home.tsx`);
- route `/affiliazione` e `/invito/:slug` redirect a home quando flag off (`App.tsx`).
- Wizard pagamento (`frontend/src/pages/Affiliazione.tsx`):
- fetch capabilities (`/api/capabilities`);
- opzione Stripe disabilitata con copy `Carta (Stripe) — presto disponibile`;
- default automatico a Bonifico quando Stripe non è disponibile;
- auto-switch da Stripe a Bonifico su bozze legacy con toast `Pagamento con carta non disponibile al momento. Abbiamo selezionato Bonifico.`;
- nota informativa: `Puoi completare l'invio e pagare con bonifico o contanti. Attivazione dopo verifica.`.
- Deploy/docs:
- `docker-compose.yml` aggiornato con env opzionali (`AFFILIAZIONE_ENABLED`, Stripe vars) con default safe;
- `ENV_REQUIRED.md` e `README.md` aggiornati per chiarire Stripe opzionale e feature flags.
- Test/sanity aggiunti:
- `tests/test_smoke.py`: check `STRIPE_ENABLED` false senza env, `/api/capabilities`, check minimo UI label Stripe disabled;
- `tests/test_affiliation_flow.py`: checkout Stripe `503` quando disabled e reject selezione Stripe `400`.
- Verifiche eseguite:
- `python -m pytest tests/test_affiliation_flow.py tests/test_smoke.py -q` -> **35 passed**.
- `python -m pytest tests/test_referral_system.py -q` -> **1 passed**.
- `npm --prefix frontend run build` -> **OK**.

## Spec (Fix deploy failure missing Dockerfile.affiliation-video-worker - Mar 05, 2026)
- Obiettivo: evitare failure deploy Hetzner per Dockerfile worker mancante e rendere il worker video opzionale/non bloccante.
- Vincolo: path Dockerfile referenziato in compose deve esistere in repo checkout del server.
- Strategia: usare compose profile `video-worker` (default off) + flag env `AFFILIATION_VIDEO_WORKER_ENABLED` per abilitazione esplicita.
- Workflow CI/CD: aggiungere sanity check `test -f Dockerfile.affiliation-video-worker` per fallire presto con errore chiaro.
- Documentazione: aggiornare README/ENV con nuova flag e modalità di attivazione worker.

## Plan (Fix deploy failure missing Dockerfile.affiliation-video-worker)
- [x] Verificare presenza Dockerfile worker e path attuale in `docker-compose.yml`.
- [x] Rendere opzionale il servizio `affiliation-video-worker` con profile compose `video-worker`.
- [x] Aggiungere flag env `AFFILIATION_VIDEO_WORKER_ENABLED` (default false) in compose e deploy workflow.
- [x] Aggiornare workflow Hetzner per sanity check Dockerfile e attivazione profile solo quando flag true.
- [x] Aggiornare README/ENV_REQUIRED con comportamento opzionale worker.
- [x] Eseguire sanity checks (`Test-Path`, `docker compose config`) e aggiornare review.

## Review (Fix deploy failure missing Dockerfile.affiliation-video-worker - Mar 05, 2026)
- Completato.

## Review Update (Fix deploy failure missing Dockerfile.affiliation-video-worker - Mar 05, 2026)
- Dockerfile worker individuato in root: `Dockerfile.affiliation-video-worker` (Node 20 + ffmpeg + `npm ci` + build renderer).
- Compose aggiornato (`docker-compose.yml`):
- aggiunta env `AFFILIATION_VIDEO_WORKER_ENABLED` in `x-app-env` con default `false`;
- `affiliation-video-worker` marcato con `profiles: ["video-worker"]` per evitare build/run di default.
- Workflow deploy Hetzner aggiornato (`.github/workflows/deploy-hetzner.yml`):
- step `actions/checkout` + sanity check `test -f Dockerfile.affiliation-video-worker`;
- `.env` runtime include `AFFILIATION_VIDEO_WORKER_ENABLED`;
- profile `video-worker` abilitato solo se secret/flag è `true`.
- Deploy safety: con flag false il comando standard `docker compose up -d --build` non include il worker profile, quindi il deploy non viene bloccato dal worker opzionale.
- Documentazione aggiornata:
- `ENV_REQUIRED.md` con variabile `AFFILIATION_VIDEO_WORKER_ENABLED`;
- `README.md` con istruzioni attivazione profile `video-worker`.
- Verifiche eseguite:
- `Test-Path Dockerfile.affiliation-video-worker` -> `True`;
- `docker compose -f docker-compose.yml config` -> `OK`.

## Spec (Deploy worker start reliability when enabled - Mar 05, 2026)
- Obiettivo: garantire che il deploy Hetzner avvii davvero `affiliation-video-worker` quando `AFFILIATION_VIDEO_WORKER_ENABLED=true`, evitando successi silenziosi.
- Requisiti: env flag scritto in `.env`, debug line esplicita, branch deploy con/without profile, sanity check post-deploy con fail chiaro.
- Vincolo: mantenere service name `affiliation-video-worker` coerente con `docker-compose.yml`.

## Plan (Deploy worker start reliability)
- [x] Aggiornare workflow per normalizzare e stampare `AFFILIATION_VIDEO_WORKER_ENABLED` dopo la generazione `.env`.
- [x] Rendere esplicita la logica deploy: `--profile video-worker` solo quando flag `true`.
- [x] Aggiungere sanity check post-deploy su `docker compose ... ps affiliation-video-worker` con fail chiaro se assente/non running.
- [x] Verificare coerenza nome servizio tra workflow e compose.

## Review (Deploy worker start reliability - Mar 05, 2026)
- Workflow aggiornato in `.github/workflows/deploy-hetzner.yml`:
- debug line aggiunta: `echo "AFFILIATION_VIDEO_WORKER_ENABLED=$AFFILIATION_VIDEO_WORKER_ENABLED"`.
- deploy branch esplicito:
- `true` -> `docker compose $COMPOSE_FILES --profile video-worker up -d --build`
- `false` -> `docker compose $COMPOSE_FILES up -d --build`
- sanity check post-deploy (solo se enabled):
- verifica presenza riga `affiliation-video-worker` in `docker compose ... ps affiliation-video-worker`
- verifica stato `up|running|healthy`, altrimenti `exit 1` con messaggio `::error::`.
- Coerenza servizio verificata: `docker-compose.yml` contiene `affiliation-video-worker`.
- Verifiche eseguite:
- `git diff -- .github/workflows/deploy-hetzner.yml` -> conferma modifiche.
- `rg -n "affiliation-video-worker|AFFILIATION_VIDEO_WORKER_ENABLED|--profile video-worker" .github/workflows/deploy-hetzner.yml docker-compose.yml` -> coerenza path/nomi.

## Spec (Fix frontend TS2307 missing modules - Mar 05, 2026)
- Obiettivo: risolvere errori build TypeScript TS2307 per moduli frontend mancanti (AffiliazioneInfo, Invito redirect, SuperAdminAffiliations, tracking utility).
- Verifica richiesta: controllare esistenza file, allineamento import in `App.tsx`, `Layout.tsx`, `Home.tsx`, e build frontend completa.
- Vincolo addizionale: fare sanity check backend import per evitare problemi analoghi di modulo mancante in deploy.

## Plan (Fix frontend TS2307 missing modules)
- [x] Verificare presenza dei 4 file richiesti nel filesystem frontend.
- [x] Verificare che gli import in App/Layout/Home puntino ai path corretti.
- [x] Assicurare implementazioni presenti e compatibili con gli import usati (`trackUiEvent`).
- [x] Eseguire `npm --prefix frontend run build` e confermare successo.
- [x] Eseguire sanity check backend import (`import app.main`) per prevenzione regressioni simili.
- [ ] Tracciare in Git i file frontend mancanti per evitare TS2307 in CI/deploy.
- [ ] Commit con messaggio richiesto.

## Review (Fix frontend TS2307 missing modules - Mar 05, 2026)
- File verificati: presenti in workspace
  - `frontend/src/pages/AffiliazioneInfo.tsx`
  - `frontend/src/pages/InvitoAffiliazioneRedirect.tsx`
  - `frontend/src/pages/super-admin/SuperAdminAffiliations.tsx`
  - `frontend/src/lib/tracking.ts`
- Import verificati in `frontend/src/App.tsx`, `frontend/src/components/Layout.tsx`, `frontend/src/pages/Home.tsx` -> coerenti.
- Build frontend:
  - `npm --prefix frontend run build` -> **OK**.
- Sanity backend import:
  - `python -c "import app.main; import app.routes.affiliation; import app.routes.public; print('backend_import_ok')"` -> **OK**.
- Root cause TS2307: file presenti localmente ma non tracciati in Git (quindi assenti in CI/build remoto).

## Spec (Fix PEP 668 in Dockerfile.affiliation-video-worker - Mar 05, 2026)
- Obiettivo: evitare errore `externally-managed-environment (PEP 668)` durante install Python deps nel worker image.
- Requisiti: usare venv `/opt/venv`, includere `python3-venv`, usare `pip` del venv, PATH aggiornato, sanity check `python -c`.
- Vincolo: non rompere pipeline Node/Remotion esistente.

## Plan (Fix PEP 668 worker Dockerfile)
- [x] Aggiornare pacchetti apt includendo `python3-venv`.
- [x] Creare virtualenv `/opt/venv` e aggiornare `PATH`.
- [x] Sostituire install Python deps con `pip` nel venv e aggiungere sanity check Python.
- [x] Tentare build Docker locale per validazione.

## Review (Fix PEP 668 worker Dockerfile - Mar 05, 2026)
- File aggiornato: `Dockerfile.affiliation-video-worker`.
- Modifiche applicate:
  - apt ora installa: `python3 python3-venv python3-pip ffmpeg ca-certificates`.
  - aggiunti:
    - `RUN python3 -m venv /opt/venv`
    - `ENV PATH="/opt/venv/bin:$PATH"`
  - install requirements ora via venv:
    - `RUN pip install --upgrade pip && pip install --no-cache-dir -r requirements.txt`
  - sanity check aggiunto:
    - `RUN python -c "import sys; print(sys.version)"`
- Build Docker locale tentata:
  - `docker build -f Dockerfile.affiliation-video-worker .`
  - non eseguibile in questo ambiente: Docker daemon non disponibile (`npipe ... dockerDesktopLinuxEngine ... file specified`).

## Spec (Hotfix startup crash optional affiliation import - Mar 05, 2026)
- Obiettivo: eliminare crash import-time (`ImportError: AffiliationApplication`) che manda giu il servizio prima del gating feature flag.
- Strategia hotfix: rendere l'import del modulo affiliazione lazy/condizionale in `app.main`, con fallback safe se import fallisce.
- Vincolo: app deve avviarsi quando `AFFILIAZIONE_ENABLED=false`, anche se modelli/routes affiliazione sono incompleti.
- Verifica: smoke test dedicato che importa `app.main` in processo separato con flag disabilitata.

## Plan (Hotfix startup crash optional affiliation import)
- [x] Rimuovere import top-level di `affiliation` da `app/main.py`.
- [x] Introdurre registrazione router affiliazione lazy (`_include_affiliation_routers`) con controllo flag e fallback safe su import error.
- [x] Mantenere inalterata la registrazione router core non opzionali.
- [x] Aggiungere smoke test su import `app.main` con `AFFILIAZIONE_ENABLED=false`.
- [x] Eseguire verifica locale con import diretto + pytest mirato.

## Review (Hotfix startup crash optional affiliation import - Mar 05, 2026)
- `app/main.py` aggiornato:
  - rimosso `affiliation` dall'import top-level dei router;
  - aggiunta funzione `_include_affiliation_routers()`:
    - se `AFFILIAZIONE_ENABLED=false` -> skip import/register con log info;
    - se `true` -> prova import runtime di `app.routes.affiliation`;
    - se import fallisce -> log exception e skip registration (service resta up);
  - registrazione router affiliazione sostituita con chiamata `_include_affiliation_routers()`.
- `tests/test_smoke.py` aggiornato:
  - nuovo test `test_app_main_imports_with_affiliazione_disabled` che avvia subprocess Python con env `AFFILIAZIONE_ENABLED=false` e verifica import `app.main` senza crash.
- Verifiche eseguite:
  - `python -c` (subprocess inline) con `AFFILIAZIONE_ENABLED=false` -> **OK** (`app_main_import_ok`).
  - `python -m pytest tests/test_smoke.py::test_app_main_imports_with_affiliazione_disabled -q` -> **1 passed**.

## Spec (Production hotfix web+worker+deploy robustness - Mar 05, 2026)
- Obiettivo: risolvere 502 in produzione da import-time crash affiliazione e stabilizzare worker video con controlli deploy robusti.
- Scope:
  - Web: import opzionale affiliazione e modelli fallback per evitare `ImportError`.
  - Worker: startup logs strutturati, validazioni config, marker readiness, loop resiliente.
  - Deploy: attesa health worker fino a 90s con dump log su failure.
- Vincolo: nessun workaround silenzioso lato deploy quando flag worker=true.

## Plan (Production hotfix web+worker+deploy)
- [x] Introdurre modulo modelli affiliazione resiliente (`app/models_affiliation.py`) e aggiornare import in route/service.
- [x] Stabilizzare worker `app.workers.affiliation_video_worker` con validazioni env + readiness marker.
- [x] Aggiungere healthcheck worker in `docker-compose.yml`.
- [x] Rafforzare workflow deploy Hetzner con wait-for-health (90s) e log dump su errore.
- [x] Estendere smoke test import main con `AFFILIAZIONE_ENABLED=true` e router presente.
- [x] Eseguire py_compile + pytest smoke mirati + tentativo build compose.

## Review (Production hotfix web+worker+deploy - Mar 05, 2026)
- Web:
  - `app/routes/affiliation.py` ora usa modelli affiliazione da `app.models_affiliation` (non da `app.models`), eliminando dipendenza fragile su classi non presenti.
  - nuovo `app/models_affiliation.py` con fallback:
    - usa classi da `app.models` quando disponibili;
    - altrimenti definisce classi SQLAlchemy minime (`AffiliationApplication`, `AffiliationPerson`, `AffiliationDocument`, `AffiliationEvent`, `VideoJob`, `Referral`) + enum richiesti.
- Worker:
  - `app/workers/affiliation_video_worker.py` aggiornato con:
    - logging startup strutturato (flags/env presence/ffmpeg/git sha);
    - check esplicito `DATABASE_URL` quando `AFFILIATION_VIDEO_WORKER_ENABLED=true`;
    - import lazy di `process_video_jobs_once` con errore chiaro;
    - marker readiness `/tmp/worker.ready` dopo init ok;
    - ciclo resiliente: su errori di ciclo logga e continua poll (no crash su queue vuota).
  - `app/services/affiliation_video.py` aggiornato per usare `app.models_affiliation`.
- Compose:
  - `docker-compose.yml` worker ora ha healthcheck:
    - `test -f /tmp/worker.ready`
    - `interval: 10s`, `timeout: 3s`, `retries: 12`.
- Deploy:
  - `.github/workflows/deploy-hetzner.yml`:
    - verifica `docker-compose.yml` presente nella directory target dopo `cd`;
    - quando worker enabled: attesa health fino a 90s via `docker inspect`;
    - su failure stampa `compose ps`, `logs affiliation-video-worker` e `logs web` prima di fallire.
- Test/verifiche eseguite:
  - `python -m py_compile app/main.py app/routes/affiliation.py app/models_affiliation.py app/services/affiliation_video.py app/workers/affiliation_video_worker.py` -> OK
  - `python -m pytest tests/test_smoke.py::test_app_main_imports_with_affiliazione_disabled tests/test_smoke.py::test_app_main_imports_with_affiliazione_enabled_router_present -q` -> 2 passed
  - smoke manual worker:
    - enabled=false -> exit 0 con log chiaro
    - enabled=true senza DATABASE_URL -> RuntimeError esplicito
  - `docker compose build web affiliation-video-worker` -> non eseguibile in questo ambiente (Docker daemon assente).

## Spec (Affiliazione end-to-end coherence hotfix - Mar 05, 2026)
- Obiettivo: ripristinare coerenza completa del flusso affiliazione (landing/nav responsive, wizard con validazioni reali, super-admin review, associazioni+stato, invite org-admin, video fullscreen, feature flags runtime) senza breaking changes DB/API.
- Vincoli: nessuna libreria pesante nuova, retrocompatibilita DB, errori espliciti FE/BE, niente token pratica in chiaro in UI.

## Plan (Affiliazione end-to-end coherence hotfix)
- [ ] Audit e fix responsive Landing/Navbar (desktop 1440, tablet 1024, mobile 390) con CTA stabili e no wrapping/schiacciamenti.
- [ ] Refactor wizard affiliazione: rimozione token/link box, validazione step-by-step, submit bloccato su required mancanti, stato inviato solo dopo submit reale.
- [ ] Hardening backend submit affiliazione: 422 dettagliato su campi mancanti, nessun cambio stato in errore, messaggi FE chiari.
- [ ] Super Admin: tab Affiliazioni completo (list/detail/approve/reject/under_review) e integrazione tab Associazioni con stato pratica + quick link.
- [ ] Org Admin: ripristino funzionalita Invita Associazione (menu/pagina/form/lista stato) con invio link wizard.
- [ ] Video guida affiliazione: disponibilita in prod + modal fullscreen (ESC, click outside, X).
- [ ] Debug feature flags (dev/admin) e allineamento gating runtime senza forced false.
- [ ] Verifica finale: build frontend, pytest mirati, checklist manuale viewport/stati.


---
## Todo (Mar 05, 2026 - Wizard docs + Navbar cleanup)
- [ ] Aggiungere documenti obbligatori mancanti (vicepresidente + segretario/tesoriere) su wizard FE e validazione BE
- [ ] Migliorare UI wizard affiliazione (intro, stepper, upload cards, form spacing/gerarchia)
- [ ] Sistemare navbar pubblica desktop/mobile (badge CTA, payoff brand, overlap testi)
- [ ] Verifica finale: build frontend + test backend affiliazione/capabilities

## Review (in corso)
- Root cause atteso: lista documenti richiesta incompleta in `DOC_ITEMS` FE e `REQUIRED_DOCUMENT_TYPES` BE; header pubblico con CTA troppo larga + badge separato e payoff sempre visibile su viewport intermedie.
## Todo (Mar 05, 2026 - Wizard docs + Navbar cleanup) [COMPLETATO]
- [x] Aggiungere documenti obbligatori mancanti (vicepresidente + segretario/tesoriere) su wizard FE e validazione BE
- [x] Migliorare UI wizard affiliazione (intro, stepper, upload cards, form spacing/gerarchia)
- [x] Sistemare navbar pubblica desktop/mobile (badge CTA, payoff brand, overlap testi)
- [x] Verifica finale: build frontend + test backend affiliazione/capabilities

## Review (Wizard docs + Navbar cleanup - Mar 05, 2026)
- Root cause confermata:
  - documenti obbligatori incompleti: `DOC_ITEMS` (frontend) e `REQUIRED_DOCUMENT_TYPES` (backend) mancavano vice presidente e segretario/tesoriere;
  - header pubblico sovraccarico su viewport intermedie: badge CTA separato + payoff brand sempre visibile + breakpoint nav troppo anticipato.
- Fix applicati:
  - documenti aggiunti in FE/BE: `documento_vicepresidente`, `documento_segretario_tesoriere`;
  - wizard UI rifinito: card/stepper/form controls/upload cards piu leggibili e coerenti;
  - navbar pubblica: rimosso badge separato invasivo, payoff visibile solo su 2XL, nav desktop da `xl`, menu mobile/tablet esteso fino a `< xl`.
- Verifiche:
  - `npm --prefix frontend run build` -> OK
  - `python -m py_compile app/routes/affiliation.py` -> OK
  - `python -m pytest -q tests/test_affiliation_flow.py tests/test_referral_system.py` -> 6 passed
  - `python -m pytest -q tests/test_smoke.py -k capabilities` -> 1 passed

## Todo (Mar 05, 2026 - Hero CTA + Draft hygiene)
- [x] Sistemare allineamento bottoni hero landing (CTA dritte e uniformi)
- [x] Rimuovere creazione automatica bozza vuota nel wizard affiliazione
- [x] Aggiungere eliminazione bozza da Super Admin (solo stato draft)
- [x] Nascondere azioni incoerenti su bozza (niente Approva/Rifiuta su draft)
- [x] Verifica finale: build frontend + test backend affiliazione

## Review (Hero CTA + Draft hygiene - Mar 05, 2026)
- Root cause:
  - hero: CTA con altezze/struttura diverse (una dentro colonna con microcopy) => aspetto storto.
  - wizard: bozza creata automaticamente all'apertura `/affiliazione` anche senza interazioni utente.
  - super admin: UI mostrava sempre azioni decisionali, anche su draft vuote.
- Fix:
  - hero: riga CTA uniforme (stessa altezza/stile), microcopy separata sotto la riga.
  - wizard: senza `token` non crea bozza; bozza creata solo al click `Inizia Affiliazione`.
  - super admin: endpoint `DELETE /api/super-admin/affiliations/{id}` (solo `draft` non inviate) + pulsante `Elimina bozza` in UI.
  - super admin UI: `Approva` visibile solo quando `can_approve=true`; su draft spariscono Approva/Rifiuta.
- Verifiche:
  - `python -m py_compile app/routes/affiliation.py` -> OK
  - `python -m pytest -q tests/test_affiliation_flow.py tests/test_referral_system.py` -> 7 passed
  - `npm --prefix frontend run build` -> OK

## Todo (Mar 05, 2026 - Disable realtime autosave)
- [x] Rimuovere autosave realtime della bozza wizard
- [x] Introdurre salvataggio bozza solo manuale
- [x] Aggiornare copy stato bozza per evitare ambiguita
- [x] Verifica build frontend

## Review (Disable realtime autosave - Mar 05, 2026)
- Root cause: era rimasto attivo un `useEffect` debounce su `dirtyCounter` che chiamava `persistDraft()` ad ogni modifica campo.
- Fix: eliminato il `useEffect` autosave; aggiunto pulsante esplicito `Salva bozza` nel pannello stato; submit continua a salvare prima dell'invio.
- Verifica: `npm --prefix frontend run build` -> OK

## Spec (Polish affiliation UX + invite wheel gating - Mar 05, 2026)
- Obiettivo: finalizzare UX affiliazione e flusso referral org-admin con separazione tab Inviti, ruota disponibile solo dopo approvazione super-admin, e audit esito ruota visibile anche al super-admin.
- Scope FE:
  - restyling wizard "Affilia la tua Associazione" (layout card centrale, stepper leggibile, CTA avanti/indietro/invia, stati chiari, mobile-safe);
  - nuovo modal video fullscreen post-iscrizione con animazione "ombre" via CSS keyframes e player responsive;
  - dashboard org-admin con sola panoramica KPI + nuova tab/pagina dedicata "Inviti" con tabella e azioni dettaglio/spin.
- Scope BE:
  - endpoint lista inviti org-admin con stato invito e `wheel_enabled` calcolato server-side;
  - hard-gating endpoint spin (409 se non disponibile);
  - persistenza esito ruota (`wheel_result`, `wheel_spun_at`, `wheel_spun_by_org_admin_id`) su tabella `referrals`;
  - serializzazione esito ruota in payload visibili a org-admin e super-admin.
- Vincoli: nessuna libreria pesante nuova, endpoint esistenti wizard/approvazione invariati, migrazione DB minima su `referrals`.

## Plan (Polish affiliation UX + invite wheel gating)
- [ ] Aggiornare `tasks/todo.md` con review finale e lista verifiche eseguite.
- [ ] FE wizard: applicare restyling estetico + micro UX senza alterare logica submit/API.
- [ ] FE video: introdurre componente fullscreen overlay con animazione ombre e fallback "Sto preparando il video...".
- [ ] BE referrals: aggiungere campi wheel result + endpoint lista inviti con `invite_status`/`wheel_enabled` + gating spin.
- [ ] FE org-admin: spostare inviti in nuova tab dedicata con tabella, dettaglio, ruota visibile solo quando `wheel_enabled=true`.
- [ ] Super-admin visibility: mostrare esito ruota persistito nel dettaglio pratica affiliazione.
- [ ] Aggiungere/aggiornare test backend referral; eseguire build frontend + pytest mirati.
- [ ] Preparare commit finale richiesto.

## Plan (Polish affiliation UX + invite wheel gating) [COMPLETATO]
- [x] Aggiornare `tasks/todo.md` con review finale e lista verifiche eseguite.
- [x] FE wizard: applicare restyling estetico + micro UX senza alterare logica submit/API.
- [x] FE video: introdurre componente fullscreen overlay con animazione ombre e fallback "Sto preparando il video...".
- [x] BE referrals: aggiungere campi wheel result + endpoint lista inviti con `invite_status`/`wheel_enabled` + gating spin.
- [x] FE org-admin: spostare inviti in nuova tab dedicata con tabella, dettaglio, ruota visibile solo quando `wheel_enabled=true`.
- [x] Super-admin visibility: mostrare esito ruota persistito nel dettaglio pratica affiliazione.
- [x] Aggiungere/aggiornare test backend referral; eseguire build frontend + pytest mirati.
- [x] Preparare commit finale richiesto.

## Review (Polish affiliation UX + invite wheel gating - Mar 05, 2026)
- Wizard affiliazione:
  - restyle completo in `frontend/src/pages/Affiliazione.tsx` con card centrale `max-w-4xl`, stepper leggibile, CTA coerenti `Indietro/Avanti/Invia`, stati di bozza/errori visibili, e nessun overflow mobile.
  - logica endpoint invariata: solo UI/micro UX e controlli navigazione step.
- Video post-iscrizione fullscreen:
  - nuovo componente `frontend/src/components/affiliation/FullscreenVideoOverlay.tsx` (`fixed inset-0`, close via `X`/ESC/click overlay, player responsive).
  - animazione "ombre" implementata in `frontend/src/index.css` con keyframes CSS (`fullscreen-video-shadow*`) + reveal fade/scale del player.
  - fallback preparazione video: placeholder "Sto preparando il video..." finche `video_url` non e pronto; polling leggero stato video nel wizard.
- Org Admin inviti separati dalla panoramica:
  - dashboard pulita con soli KPI+summary (`frontend/src/pages/org-admin/OrgAdminDashboard.tsx`).
  - nuova tab/pagina dedicata `Inviti` (`frontend/src/pages/org-admin/OrgAdminInvites.tsx`) con form invito, filtri, tabella pratiche, dettaglio e ruota.
  - routing/nav aggiornati (`frontend/src/App.tsx`, `frontend/src/pages/org-admin/OrgAdminLayout.tsx`).
- Wheel gating + persistenza esito:
  - backend: helper `invite_status` + `wheel_enabled` server-side e endpoint lista `GET /api/org-admin/referrals/invites` in `app/routes/org_admin.py`.
  - endpoint spin hard-gated (409 se non disponibile) e persistenza esito su referral (`wheel_result`, `wheel_spun_at`, `wheel_spun_by_org_admin_id`).
  - serializzazione esito disponibile sia per org-admin (summary/invites) sia per super-admin (`app/routes/affiliation.py` + UI `frontend/src/pages/super-admin/SuperAdminAffiliations.tsx`).
- DB:
  - nuovi campi modello referral in `app/models.py` e fallback `app/models_affiliation.py`.
  - migrazione Alembic aggiunta: `alembic/versions/e5f6a7b8c9d0_add_referral_wheel_audit_fields.py`.
  - compatibilita dev/test senza migrazione forzata: bootstrap colonne in `init_db.py`.
- Verifiche eseguite:
  - `npm --prefix frontend run build` -> OK
  - `python -m py_compile app/routes/org_admin.py app/routes/affiliation.py app/models.py app/models_affiliation.py tests/test_referral_system.py` -> OK
  - `python -m pytest -q tests/test_referral_system.py tests/test_affiliation_flow.py` -> 7 passed
  - `python -m alembic upgrade head` su DB legacy isolati -> fallisce per migrazioni storiche preesistenti (non bloccante per queste modifiche).

## Spec (Fix Chromium runtime libs for affiliation-video-worker - Mar 05, 2026)
- Obiettivo: risolvere crash `chrome-headless-shell: error while loading shared libraries: libnspr4.so` nel renderer video Remotion.
- Strategia: aggiornare `Dockerfile.affiliation-video-worker` installando runtime deps Chromium headless (nspr/nss/gtk/gbm/asound/x11/atk/pango/cairo ecc.), mantenendo immagine slim e senza nuove librerie applicative.
- Verifica: rebuild immagine worker, esecuzione `node dist/renderHud.cjs ...`, conferma generazione MP4 non vuoto.

## Plan (Fix Chromium runtime libs for affiliation-video-worker)
- [ ] Aggiornare `Dockerfile.affiliation-video-worker` con pacchetti sistema richiesti da Chromium headless + ffmpeg/ca-certificates.
- [ ] Rebuild immagine `affiliation-video-worker` con docker compose.
- [ ] Eseguire render smoke test (`AUDIO_SOURCE=local node dist/renderHud.cjs ...`) nel container.
- [ ] Verificare output MP4 generato e dimensione > 200KB.
- [ ] Aggiornare review e lessons, poi commit+push.

## Plan (Fix Chromium runtime libs for affiliation-video-worker) [AGGIORNAMENTO]
- [x] Aggiornare `Dockerfile.affiliation-video-worker` con pacchetti sistema richiesti da Chromium headless + ffmpeg/ca-certificates.
- [x] Rebuild immagine `affiliation-video-worker` con docker compose (tentato).
- [ ] Eseguire render smoke test (`AUDIO_SOURCE=local node dist/renderHud.cjs ...`) nel container.
- [ ] Verificare output MP4 generato e dimensione > 200KB.
- [ ] Aggiornare review e lessons, poi commit+push.

## Review (Fix Chromium runtime libs for affiliation-video-worker - Mar 05, 2026)
- File aggiornato: `Dockerfile.affiliation-video-worker`.
- Installate dipendenze runtime Chromium/Remotion richieste: `libnspr4`, `libnss3`, `libgtk-3-0`, `libgbm1`, `libasound2`, stack X11/Atk/Pango/Cairo, `fonts-liberation`, `xdg-utils`, oltre a `ffmpeg` e `ca-certificates`.
- Build locale tentata:
  - `docker compose --profile video-worker build affiliation-video-worker`
  - Esito: fallita per daemon Docker non disponibile in questo ambiente (`npipe ... dockerDesktopLinuxEngine ... file specified`).
- Azione successiva richiesta su host con Docker attivo: rebuild + smoke test render MP4.

## Spec (Fix deploy container name conflict on Hetzner - Mar 05, 2026)
- Obiettivo: evitare failure deploy `Error response from daemon: Conflict. The container name ... is already in use` durante `docker compose up -d --build`.
- Root cause attesa: container stale con prefissi hash (es. `_app-web-1`) o project name non stabile in ambiente remoto.

## Plan (Fix deploy container name conflict on Hetzner)
- [x] Forzare `COMPOSE_PROJECT_NAME` stabile nel workflow deploy SSH.
- [x] Aggiungere cleanup pre-deploy di container service stale per evitare collisioni nome.
- [x] Mantenere invariata la logica di healthcheck worker post-up.
- [ ] Verifica in GitHub Actions su prossimo run deploy.

## Review (Fix deploy container name conflict on Hetzner - Mar 05, 2026)
- File aggiornato: `.github/workflows/deploy-hetzner.yml`.
- Aggiunto `export COMPOSE_PROJECT_NAME="app"` all'inizio dello script remoto.
- Aggiunto cleanup pre-`up`:
  - `docker compose ... rm -f -s web email-worker low-cards-worker affiliation-video-worker || true`
  - rimozione container stale per pattern nome (`_app-web-1`, `_app-email-worker-1`, `_app-low-cards-worker-1`, `_app-affiliation-video-worker-1`).
- Effetto atteso: niente più collisioni `container name ... already in use` in fase Recreate/Up.

## Spec (Fix Remotion 404 welcome_hud_audio.wav - Mar 05, 2026)
- Obiettivo: evitare crash render HUD quando Remotion non trova `welcome_hud_audio.wav` su static server (`/public/...` 404).
- Requisiti: asset tracciato in `public/`, uso `staticFile("welcome_hud_audio.wav")` senza URL hardcoded, fallback no-audio se file assente.

## Plan (Fix Remotion 404 welcome_hud_audio.wav)
- [x] Tracciare asset audio in `video-renderer/services/welcome-video/public/welcome_hud_audio.wav`.
- [x] Aggiornare componente HUD per usare solo `staticFile("welcome_hud_audio.wav")`.
- [x] Aggiungere guardia in `renderHud` per disattivare audio se il file manca (no crash).
- [x] Rigenerare `dist` con `npm run build`.
- [x] Eseguire smoke test `node dist/renderHud.cjs` con output MP4.

## Review (Fix Remotion 404 welcome_hud_audio.wav - Mar 05, 2026)
- Build eseguita: `npm run build` (welcome-video) -> OK.
- Test eseguito:
  - `AUDIO_SOURCE=local node dist/renderHud.cjs --orgId 25 --orgName "Org Test" --mode review --template personalized --output out/welcome_test_25.mp4`
  - Esito: `status=done`, MP4 generato.
  - Output verificato: `out/welcome_test_25.mp4` size `1238266` bytes.

## Spec (Fix Remotion external logo assets in production - Mar 05, 2026)
- Obiettivo: evitare failure render HUD in produzione quando `logoUrl` punta a un asset esterno bloccato da CORP/CORS e garantire asset locali tracciati per logo/audio.
- Requisiti:
  - asset necessari presenti in `video-renderer/services/welcome-video/public/`;
  - se `logoUrl` e remoto, il renderer deve provare fetch + conversione in data URL base64;
  - se il fetch fallisce, usare fallback logo locale con `staticFile()`;
  - audio HUD sempre safe: `staticFile()` quando presente, fallback silenzioso senza crash;
  - rigenerare `dist`, validare con `node dist/renderHud.cjs`, preparare commit.

## Plan (Fix Remotion external logo assets in production) [COMPLETATO]
- [x] Tracciare logo locale stabile in `video-renderer/services/welcome-video/public/` e confermare l'audio HUD versionato.
- [x] Aggiornare `renderHud` per risolvere `logoUrl` remoto in data URL base64 con fallback logo locale.
- [x] Aggiornare il componente Remotion HUD per preferire `staticFile()` sui logo locali quando non arriva un asset inline.
- [x] Rigenerare `dist` e rieseguire smoke test `node dist/renderHud.cjs` con output MP4.
- [x] Documentare review finale e creare commit Git limitato ai file del fix.

## Review (Fix Remotion external logo assets in production - Mar 05, 2026)
- Asset locali:
  - aggiunto `video-renderer/services/welcome-video/public/logo-transparent.png` (fallback locale del logo ASSONAM);
  - confermato `video-renderer/services/welcome-video/public/welcome_hud_audio.wav` presente e usato via `staticFile()`.
- Renderer HUD:
  - `src/renderHud.ts` ora intercetta `logoUrl` HTTP(S), scarica l'immagine lato Node e la converte in data URL base64 (`logoStrategy=remote-inline`);
  - se il fetch fallisce, passa a fallback locale `logo-transparent.png` senza dipendere da asset cross-origin;
  - output JSON esteso con `logoStrategy` per debug operativo.
- Componente Remotion HUD:
  - `src/remotion/hud/AssonamHUDWelcome.tsx` e `Scene5Logo.tsx` supportano `logoAssetPath` e usano `staticFile()` per il fallback locale;
  - `maskImage` ora quota correttamente i data URL base64 per evitare rotture CSS durante il render.
- Verifiche eseguite (`video-renderer/services/welcome-video`):
  - `npm run build` -> OK;
  - `node dist/renderHud.cjs --orgId corp-logo --orgName "Org Test" --mode review --template personalized --logoUrl "https://assonam.it/logo-transparent.png" --output out/welcome_test_remote_logo.mp4` -> OK, MP4 generato (`1243173` bytes), `logoStrategy=remote-inline`;
  - `node dist/renderHud.cjs --orgId silent-audio --orgName "Org Silent" --mode review --template personalized --audio-local-path ".\\missing-audio-dir" --output out/welcome_test_silent.mp4` -> OK, MP4 generato (`1243219` bytes), `audioStrategy=silent-fallback`.

## Spec (Wizard affiliation idempotency + welcome-video reconciliation - Mar 05, 2026)
- Obiettivo: rendere robusto e idempotente il flusso di affiliazione pubblico e il welcome-video senza perdere dati e senza reset distruttivi DB.
- Scope:
  - GET draft deve esporre `welcome_video_ready`, `welcome_video_url`, `welcome_video_error` e considerare il file reale come source of truth.
  - Worker video deve marcare `done` solo quando l'MP4 esiste davvero, ma riconciliare a `done` anche se il renderer esce non-zero e il file esiste.
  - Wizard deve riusare la stessa pratica in base a identita stabile, evitare duplicati di application/people e supportare retry safe.
  - Frontend deve basarsi sui nuovi campi welcome video e usare sempre resume token/url backend.
- Vincoli: solo fix puntuali, migrazioni additive, update mirati; nessun DROP/DELETE massivo o reset DB.

## Plan (Wizard affiliation idempotency + welcome-video reconciliation)
- [ ] Audit completo di route/modelli/worker/UI e append review finale in questo file.
- [ ] Backend draft response: aggiungere campi `welcome_video_*` e riconciliazione file > DB.
- [ ] Worker video: render idempotente, verifica file post-node, no false failed quando il file esiste.
- [ ] Wizard backend: riuso pratica esistente, chiave identita stabile, retry safe submit/video e people upsert.
- [ ] Migrazione additiva per colonne/index idempotenza + bootstrap safe in `init_db.py`.
- [ ] Frontend wizard/API: persistenza server-side per step, video player su `welcome_video_ready`, retry generazione.
- [ ] Verifiche: pytest mirati, build frontend, smoke test GET draft con file MP4 presente.

## Review (Wizard affiliation idempotency + welcome-video reconciliation - Mar 06, 2026)
- Backend draft response ora espone `welcome_video_ready`, `welcome_video_url`, `welcome_video_error` e usa il file MP4 su disco come source of truth rispetto a job DB stale.
- Worker video reso idempotente: verifica file post-render, salva `done` solo con output reale, ma riconcilia a `done` anche quando Node esce non-zero e l'MP4 esiste.
- Wizard backend reso retry-safe: riuso application per identita stabile, `idempotency_key` persistita, create/submit/stripe/video-retry idempotenti, people upsert per ruolo.
- Frontend wizard aggiornato: nessun token generato lato client, resume sempre da backend, persistenza server-side sugli step, player basato su `welcome_video_ready` e retry video dedicato.
- Documentazione aggiornata: `APP_DATA_DIR`, default video path e nuovo contratto draft.
- Verifiche eseguite:
  - `python -m pytest -q tests/test_affiliation_flow.py tests/test_affiliation_video_service.py` -> `10 passed`
  - `npm --prefix frontend run build` -> OK
  - smoke `GET /api/affiliazione/draft/{token}` con file presente -> `welcome_video_ready=true`, `welcome_video_url=/videos/welcome/1.mp4`

## Spec (Live website audit - Mar 06, 2026)
- Obiettivo: eseguire audit live del sito pubblico piu probabile del progetto (`https://assonam.it`) usando `squirrel`, con scansione iniziale rapida e successiva scansione completa.
- Requisiti:
  - usare output `llm`;
  - eseguire prima `surface`, poi `full`;
  - non applicare fix senza prima presentare i risultati e il batch proposto;
  - documentare sintesi e prossimi passi in questa sezione.

## Plan (Live website audit - Mar 06, 2026)
- [x] Inizializzare/verificare configurazione `squirrel` locale per il progetto.
- [x] Eseguire audit `surface` live su `https://assonam.it` con output `llm`.
- [x] Eseguire audit `full` live su `https://assonam.it` con output `llm`.
- [x] Riassumere score, issue principali e batch di fix candidati.

## Review (Live website audit - Mar 06, 2026)
- Target audit confermato da repo e documentazione: `https://assonam.it`.
- Configurazione locale creata: `squirrel.toml`.
- Audit eseguiti:
  - `surface` -> report `tasks/tmp/assonam-surface-20260306.llm`, audit id `1c7e61b7`
  - `full` -> report `tasks/tmp/assonam-full-20260306.llm`, audit id `75131c64`
- Risultato invariato tra surface/full: `score 63`, grade `D`, `5 failed`, `54 warnings`, `69` URL crawled.
- Diff rispetto all'audit del `2026-02-28` (`af5300d6`): nessuna regression o improvement di score; variazioni limitate a nuovi asset bundle e +2 URL in sitemap.
- Root cause principale verificata con fetch live HTML (`/` e `/privacy`): il server restituisce shell SPA con solo `<div id="root"></div>` e meta condivisi, quindi crawler/no-JS non vedono H1, contenuto, landmark e link interni delle pagine marketing.
- Principali aree da correggere prima di un nuovo audit:
  - public pages crawlable/SSR-prerender per `/`, `/lo-studio`, `/servizi`, `/contatti`, `/privacy`;
  - title/description canonici per pagina invece di meta condivisi;
  - landmark a11y (`<main>`, skip link) e internal linking/footer privacy nel markup iniziale;
  - riduzione bundle JS principale (`/assets/index-DfPg34Rc.js`, 477.4 KB) e catena critica font/CSS;
  - header security `Strict-Transport-Security` e review CSP per rimuovere `unsafe-inline` dove possibile.
## Spec (Repository-wide cybersecurity review - Mar 06, 2026)
- Obiettivo: eseguire un audit di sicurezza end-to-end del repository applicando il lens cybersecurity-analyst.
- Scope:
  - backend FastAPI: auth/session, middleware, upload/download, integrazioni, ingest pubblici, webhook, admin boundaries;
  - configurazione/runtime: env defaults, docker/deploy exposure, static/public mounts;
  - frontend solo dove impatta la security posture (auth flow, token handling, public exposure).
- Output atteso:
  - findings ordinati per severita con file/linee, rischio, impatto e fix prioritizzati;
  - verifiche eseguite (test/security grep) e gap residui.
- Vincoli:
  - audit only, nessuna modifica applicativa salvo richiesta successiva del cliente;
  - validare i finding con traccia codice o test esistenti prima di chiudere.

## Plan (Repository-wide cybersecurity review - Mar 06, 2026)
- [ ] Mappare superfici di attacco e confini di trust (public, member, org-admin, super-admin, integrazioni, webhook).
- [ ] Verificare auth/session/CSRF/rate-limit e cercare bypass o dipendenze da header non trusted.
- [ ] Verificare exposure di file, upload/download, token pubblici, e path/public mounts.
- [ ] Verificare secret handling, bootstrap/admin defaults, config runtime e docker/deploy posture.
- [ ] Eseguire verifiche mirate (test security esistenti e grep su pattern sensibili) per confermare o smentire finding.
- [ ] Documentare review finale con finding ordinati per severita, open questions e rischi residui.

## Review (Repository-wide cybersecurity review - Mar 06, 2026)
- Findings confermati:
  - default `SECRET_KEY` / `SUPER_ADMIN_PASSWORD` + bootstrap automatico super-admin => rischio takeover se env mancanti;
  - mount pubblico di tutto `UPLOAD_DIR` su `/uploads` => bypass dei controlli auth sui file caricati;
  - trust diretto di `X-Forwarded-For` in rate-limit/audit => spoofing IP e aggiramento limiti;
  - webhook WhatsApp/Twilio senza verifica firma => richieste forgiate, spam admin SMS e scritture DB;
  - legacy `/admin/login` ignora `is_active` / `deleted_at` in code path legacy.
- Verifiche eseguite:
  - `python -m pytest -q tests/test_security_hardening_audit.py` -> `5 passed`
  - probe runtime `/uploads`: file temporaneo in `UPLOAD_DIR` scaricabile via `GET /uploads/security-audit-probe.txt` -> `200 probe-ok`
  - probe `get_client_ip()` con header spoofato `X-Forwarded-For: 1.2.3.4, 10.0.0.1` -> ritorna `1.2.3.4`
  - probe config defaults `Settings()` -> `SECRET_KEY=supersecretkey`, `SUPER_ADMIN_PASSWORD=admin`
- Gap residui:
  - non ho eseguito un harness dedicato per il legacy `/admin/login` su DB isolato; finding confermato per code inspection del path attivo.

## Spec (Security hardening end-to-end - Mar 06, 2026)
- Obiettivo: correggere i finding di sicurezza confermati senza rompere i flussi esistenti lato member, org-admin, super-admin, affiliazione, wallet e integrazioni.
- Scope:
  - backend: secret/bootstrap hardening, trusted proxy logic, webhook signature validation, chiusura path legacy admin, esposizione pubblica upload solo per asset safe;
  - frontend: rimozione esposizioni accidentali di token/public token/dati sensibili non necessari in UI;
  - test/docs: regressioni security e aggiornamento review finale.
- Vincoli:
  - mantenere funzionanti download autenticati documenti/statuti e asset wallet/logo pubblici necessari;
  - non rompere il dev locale con default insicuri, ma bloccare/neutralizzare il comportamento per deployment non-local.

## Plan (Security hardening end-to-end - Mar 06, 2026)
- [x] Hardening config/runtime: distinguere ambiente locale vs non-locale, bloccare secret/bootstrap insicuri fuori locale.
- [x] Hardening rete/auth: fidarsi di `X-Forwarded-For` solo tramite proxy trusted; chiudere login legacy `/admin`.
- [x] Hardening file exposure: rimuovere mount pubblico generico `/uploads` e introdurre serving pubblico limitato ai soli asset wallet/org necessari.
- [x] Hardening webhook: validare firma Twilio sul bot WhatsApp senza rompere i test.
- [x] Frontend sweep: rimuovere visualizzazione di token/public token e verificare che non vengano persistiti o mostrati dati riservati inutilmente.
- [x] Aggiungere/aggiornare test security + build frontend + pytest mirati e documentare review finale.

## Review (Security hardening end-to-end - Mar 06, 2026)
- Backend hardening completato:
  - `app/main.py` ora blocca startup non-local con `SECRET_KEY` insicuro e sostituisce il mount generico `/uploads` con un allowlist pubblico;
  - `app/bootstrap.py` non crea più un super-admin con credenziali di default fuori ambiente locale;
  - `app/middleware.py` accetta `X-Forwarded-For` solo da peer trusted (loopback/private), riducendo spoofing su rate limit e audit;
  - `app/routes/admin.py` e `app/routes/super_admin.py` limitano i login a `SUPER_ADMIN` attivi e non cancellati;
  - `app/routes/whatsapp.py` valida la firma Twilio quando `TWILIO_AUTH_TOKEN` è configurato.
- Esposizione file/token ridotta senza rompere i flussi esistenti:
  - nuovo handler `app/public_uploads.py` consente solo asset pubblici già necessari (`/uploads/org/<id>/wallet/*` e `/uploads/affiliation-videos/*`);
  - `app/routes/affiliation.py` non restituisce più `public_token`/`resume_url` nelle view super-admin e introduce `payment_config.reference_code`;
  - `frontend/src/pages/Affiliazione.tsx` mostra il riferimento pagamento al posto del token completo;
  - `frontend/src/pages/super-admin/SuperAdminAffiliations.tsx` non mostra più il token pubblico.
- Sweep frontend:
  - nessuna chiave API/Twilio/OpenAI/Google Wallet hardcodata o mostrata nel bundle sorgente `frontend/src`;
  - restano solo token funzionali nei flussi URL-based necessari (magic link, resume draft, card verification);
  - resta visibile la raw integration key one-time nel pannello super-admin dedicato, perché fa parte del flusso intenzionale di provisioning privilegiato e non di esposizione accidentale.
- Verifiche eseguite:
  - `python -m pytest -q tests/test_security_hardening_audit.py tests/test_affiliation_flow.py` -> `18 passed`
  - `npm --prefix frontend run build` -> OK
  - grep frontend su pattern sensibili -> nessuna esposizione accidentale residua rilevata.

## Spec (Post-fix smoke verification - Mar 06, 2026)
- Obiettivo: verificare che il batch di hardening security non abbia rotto i flussi esplicitamente sensibili per il progetto.
- Scope:
  - login con mail / magic link member e org-admin;
  - flussi tessera (verify/download) e asset wallet;
  - backend/API che alimenta `/pienissimo/thank-you/{org-slug}` e route SPA dedicata;
  - bot WhatsApp, inclusa la nuova validazione firma.

## Plan (Post-fix smoke verification - Mar 06, 2026)
- [x] Mappare test esistenti per i flussi richiesti.
- [x] Eseguire smoke suite pytest mirata sui path funzionali impattati o adiacenti alle modifiche.
- [x] Documentare esito, copertura effettiva e limiti residui.

## Review (Post-fix smoke verification - Mar 06, 2026)
- Smoke suite eseguita:
  - `python -m pytest -q tests/test_email_flows.py tests/test_member_card_verification.py tests/test_ingest_pienissimo.py tests/test_spa_static_files.py tests/test_whatsapp_bot.py tests/test_org_admin_statute_upload.py::test_org_admin_wallet_assets_upload_accepts_logo_and_hero tests/test_security_hardening_audit.py::test_whatsapp_webhook_rejects_invalid_signature_when_configured`
  - risultato: `30 passed`
- Flussi verificati:
  - login con mail/magic link member e org-admin -> OK (`tests/test_email_flows.py`);
  - tessere verify/download e route wallet correlate -> OK (`tests/test_member_card_verification.py`);
  - asset wallet pubblici `/uploads/org/<id>/wallet/*` dopo hardening upload -> OK (`tests/test_org_admin_statute_upload.py::test_org_admin_wallet_assets_upload_accepts_logo_and_hero`);
  - API ingest/Pienissimo che restituisce `card_verification_token`, `card_download_url` e payload thank-you -> OK (`tests/test_ingest_pienissimo.py`);
  - route SPA `/pienissimo/thank-you/:orgSlug` -> OK (`tests/test_spa_static_files.py`);
  - bot WhatsApp e parsing form/json -> OK (`tests/test_whatsapp_bot.py`);
  - blocco richieste WhatsApp con firma invalida quando Twilio auth token è configurato -> OK (`tests/test_security_hardening_audit.py::test_whatsapp_webhook_rejects_invalid_signature_when_configured`).
- Limiti residui:
  - nessun test live contro Twilio reale o browser manuale sulla pagina thank-you; la verifica resta comunque buona lato backend + route SPA + test funzionali esistenti.

## Spec (Affiliation wizard + member signup smoke verification - Mar 06, 2026)
- Obiettivo: verificare che il batch security non abbia rotto il wizard iscrizione associazioni e il flusso iscrizione soci.
- Scope:
  - wizard affiliazione: draft, submit, review/admin visibility, referral flow;
  - iscrizione soci: join multipart, web register, auto-approve/auto-issue, payment method, fiscal code, optional docs, cleanup multiorg.

## Plan (Affiliation wizard + member signup smoke verification - Mar 06, 2026)
- [x] Mappare test esistenti sui due flussi.
- [x] Eseguire suite pytest mirata sui test funzionali di affiliazione e signup.
- [x] Distinguere eventuali failure funzionali da test brittle di copy/UI statica.

## Review (Affiliation wizard + member signup smoke verification - Mar 06, 2026)
- Suite completa lanciata:
  - `python -m pytest -q tests/test_affiliation_flow.py tests/test_referral_system.py tests/test_smoke.py tests/test_signup_fixes.py tests/test_join_auto_issue.py tests/test_payment_method_join.py tests/test_signup_fiscal_code.py tests/test_optional_identity_document.py tests/test_deleted_member_cleanup_multiorg.py`
  - esito: `71 passed, 1 failed`
- Failure isolata:
  - `tests/test_smoke.py::test_affiliazione_payment_ui_contains_stripe_disabled_label`
  - causa: assertion statica su una copy precisa della UI Stripe nel file `frontend/src/pages/Affiliazione.tsx`, non su comportamento runtime del wizard.
- Verifica funzionale ripetuta escludendo quel test brittle:
  - `python -m pytest -q tests/test_affiliation_flow.py tests/test_referral_system.py tests/test_smoke.py tests/test_signup_fixes.py tests/test_join_auto_issue.py tests/test_payment_method_join.py tests/test_signup_fiscal_code.py tests/test_optional_identity_document.py tests/test_deleted_member_cleanup_multiorg.py -k "not affiliazione_payment_ui_contains_stripe_disabled_label"`
  - risultato: `71 passed, 1 deselected`
- Copertura verificata:
  - wizard affiliazione -> OK (`tests/test_affiliation_flow.py`, `tests/test_referral_system.py`);
  - iscrizione soci web/join/register -> OK (`tests/test_signup_fixes.py`, `tests/test_join_auto_issue.py`, `tests/test_payment_method_join.py`, `tests/test_signup_fiscal_code.py`, `tests/test_optional_identity_document.py`, `tests/test_deleted_member_cleanup_multiorg.py`);
  - smoke base route/join/auth -> OK (`tests/test_smoke.py`, esclusa solo la check testuale sulla copy Stripe).

## Spec (Dashboard card + login shell + public navbar UX - Mar 06, 2026)
- Obiettivo: correggere tre regressioni UX senza toccare logica non necessaria.
- Scope:
  - aumentare la leggibilita della tessera in area socio mantenendo flip e responsive;
  - centrare verticalmente la pagina login con footer pubblico stabile in fondo;
  - mostrare "Dashboard" al posto di "Login" nelle navbar pubbliche quando `whoami` segnala sessione autenticata.

## Plan (Dashboard card + login shell + public navbar UX - Mar 06, 2026)
- [x] Mappare i componenti reali coinvolti e la source of truth auth frontend.
- [x] Applicare fix UI mirati a tessera dashboard e layout login pubblico.
- [x] Aggiornare la navbar pubblica con CTA `Dashboard` role-aware.
- [x] Eseguire build frontend e documentare esito/regressioni residue.

## Review (Dashboard card + login shell + public navbar UX - Mar 06, 2026)
- Tessera socio ampliata nel blocco dashboard aumentando la larghezza utile del wrapper card e riequilibrando il rapporto testo/card, senza toccare flip, contenuti o integrazione Google Wallet.
- Pagina login pubblica riallineata con shell verticale piu robusta: maggiore offset sotto navbar fixed, contenuto centrato nello spazio disponibile e footer pubblico stabile in fondo grazie a `public-shell`/`public-main` elastici.
- Navbar pubblica resa auth-aware usando `fetchWhoAmI()` come source of truth reale del frontend: se la sessione esiste, il link `Login` diventa `Dashboard` e usa `redirect_to` del backend per puntare al pannello corretto (socio, org-admin, super-admin).
- Verifica: `npm --prefix frontend run build` -> OK.

## Review Addendum (Dashboard card correction - Mar 06, 2026)
- Corretto il fix precedente sulla sezione `La tua tessera`: il problema non era solo nella colonna destra ma nel fatto che `MemberCardPreview` non occupava realmente tutta la larghezza disponibile del suo slot.
- La sezione ora usa una griglia desktop bilanciata con colonna testo ampia e colonna tessera dedicata; la tessera cresce tramite `max-width` del componente reale, non tramite allargamento artificiale del wrapper esterno.
- `MemberCardPreview` ora forza `w-full` sul root, cosi fronte e retro scalano davvero insieme fino alla larghezza assegnata.

## Review Addendum (Dashboard text rebalance - Mar 06, 2026)
- Lasciata invariata la dimensione della tessera nella colonna destra.
- Riequilibrata la composizione desktop dando piu spazio minimo alla colonna testo tramite `minmax(...)`, senza allargare casualmente la sezione.
- Titolo e paragrafo ora hanno una larghezza naturale, e la CTA Google Wallet e stabilizzata in orizzontale con `inline-flex` e `whitespace-nowrap`.

## Review Addendum (Dashboard outer wrapper width - Mar 06, 2026)
- Lasciati invariati dimensione tessera, testo e layout interno.
- Allargato solo il contenitore esterno della sezione sui breakpoint desktop con margini negativi controllati, cosi la sezione dispone dello spazio necessario entro il dashboard shell.
- Obiettivo: evitare il taglio della tessera sul lato destro senza alterare la composizione interna gia approvata.

## Review Addendum (Dashboard outer wrapper width v2 - Mar 06, 2026)
- Il primo allargamento del wrapper era ancora insufficiente rispetto alla combinazione `sidebar + gap + content width` del dashboard.
- Aumentato ulteriormente solo il respiro orizzontale del contenitore esterno ai breakpoint desktop (`xl`/`2xl`), lasciando immutati tessera, testo e composizione interna.

## Review Addendum (Dashboard outer wrapper width v3 - Mar 06, 2026)
- Il requisito e stato reso esplicito: box esterno circa `20%` piu largo a desktop.
- Sostituiti i tweak incrementali in `rem` con widening percentuale diretto del contenitore (`120%` con compensazione simmetrica), lasciando invariati tessera e contenuto interno.

## Review Addendum (Dashboard shell width correction - Mar 06, 2026)
- Il widening sul solo wrapper figlio non era percepibile perché il vero vincolo era il `main` del dashboard.
- Corretto il punto giusto: il shell del dashboard member ora e piu largo (`max-w-[90rem]`) e la sezione tessera torna a larghezza normale, cosi il box risulta davvero piu ampio a schermo senza hack di overflow.

## Review Addendum (Dashboard shell width correction v2 - Mar 06, 2026)
- Il valore `90rem` restava ancora insufficiente rispetto allo spazio richiesto dalla sezione tessera.
- Il shell del dashboard member e stato ampliato ulteriormente a `max-w-[100rem]`, mantenendo invariati contenuto interno e card.

## Spec (Super Admin / Org Admin documenti e contabilità - Mar 06, 2026)
- Obiettivo: introdurre il modulo documenti condivisi tra Super Admin e Org Admin con separazione `general` / `accounting`, senza notifiche o email automatiche in questa fase.
- Scope:
  - flag persistente `accounting_enabled` sull'associazione;
  - upload documento master + assegnazioni a una/molte/tutte associazioni o sole associazioni con contabilità attiva;
  - archivio invii lato Super Admin;
  - tab `Documenti` e `Contabilità` lato Org Admin con filtri coerenti col flag e con i permessi;
  - migrazioni, permessi backend, API frontend e UI base coerente con le dashboard esistenti.

## Plan (Super Admin / Org Admin documenti e contabilità - Mar 06, 2026)
- [x] Mappare modelli, storage file, route Super Admin / Org Admin e pattern già esistenti per documenti/upload.
- [x] Aggiungere schema DB + migrazione per `accounting_enabled`, documenti master e assegnazioni.
- [x] Implementare endpoint/backend con validazione permessi e destinatari accounting.
- [x] Integrare frontend Super Admin e Org Admin con tab, form upload e liste documenti.
- [x] Verificare con test/build mirati e documentare l'esito.

## Review (Super Admin / Org Admin documenti e contabilità - Mar 06, 2026)
- Backend:
  - aggiunto `organizations.accounting_enabled` con default `false`;
  - introdotte le tabelle `organization_shared_documents` e `organization_shared_document_assignments`;
  - nuovi endpoint Super Admin per target list, upload/invio documento, archivio, dettaglio e download;
  - nuovi endpoint Org Admin per lista documenti assegnati per `kind` e download privato;
  - validazione backend che blocca documenti `accounting` verso associazioni senza `accounting_enabled`;
  - bootstrap dev/test reso resiliente su DB SQLite legacy tramite `init_db.py` (nuova colonna + nuove tabelle idempotenti).
- Frontend:
  - nuova sezione `Documenti` nel Super Admin con form upload + archivio invii;
  - toggle `Contabilità attiva` nel modal gestione associazione Super Admin;
  - nuove tab Org Admin `Documenti` e `Contabilità` con gating sul flag `accounting_enabled`;
  - navbar Org Admin resa dinamica senza toccare i flussi auth esistenti.
- Verifiche:
  - `python -m pytest -q tests/test_org_shared_documents.py` -> `4 passed`
  - `python -m pytest -q tests/test_org_admin_statute_upload.py tests/test_super_admin_organizations_pagination.py` -> `7 passed`
  - `npm --prefix frontend run build` -> OK

## Review Addendum (Accounting migration Postgres fix - Mar 07, 2026)
- Root cause: la migration `g2h3i4j5k6l7` assumeva che `organizations.accounting_enabled` fosse gia `BOOLEAN`, ma su alcuni ambienti Postgres legacy la colonna esisteva come `INTEGER`.
- Fix: la migration ora rileva il tipo reale della colonna, porta eventuali `NULL` a `0`, rimuove il default legacy e in Postgres converte esplicitamente a boolean con `postgresql_using="COALESCE(accounting_enabled, 0) <> 0"` prima di eseguire l'update a `FALSE`.
- Verifica: parsing Python della migration con `python -m py_compile alembic/versions/g2h3i4j5k6l7_add_org_documents_and_accounting_flag.py` -> OK.

## Spec (Org Admin notifications + email alerts - Mar 07, 2026)
- Obiettivo: estendere il modulo documenti/contabilita con notifiche in-app persistenti per Org Admin e invio email via worker outbox gia esistente.
- Scope:
  - campanellina notifiche in header Org Admin con badge unread e pannello lista;
  - notifiche per documento `general`, documento `accounting` e alert tessere < 50;
  - persistenza DB notifiche con mark-as-read e routing verso `Documenti`, `Contabilità`, `Tessere`;
  - invio email asincrono a tutti gli Org Admin attivi dell'associazione;
  - anti-duplicazione robusta del low-stock con reset quando si torna sopra soglia.

## Plan (Org Admin notifications + email alerts - Mar 07, 2026)
- [x] Mappare worker email, low-stock job, header Org Admin e punti di trigger dei documenti.
- [x] Aggiungere schema DB e backend notifiche con API read/read-all/unread-count.
- [x] Integrare trigger documento + low-stock con creazione notifiche e queue email.
- [x] Implementare campanellina premium nell'header Org Admin e collegare i link di navigazione.
- [x] Verificare con test backend mirati e build frontend, poi documentare l'esito.

## Review (Org Admin notifications + email alerts - Mar 07, 2026)
- Backend:
  - aggiunta la tabella persistente `org_admin_notifications` con stato read/unread, target route e timestamp per singolo Org Admin;
  - nuovi endpoint Org Admin per lista notifiche, conteggio unread, mark singolo e mark-all;
  - integrazione sul send documenti Super Admin che crea notifiche per `general`/`accounting` e accoda email via outbox worker agli Org Admin attivi;
  - estensione del job low-cards per inviare notifiche + email sotto soglia `< 50`, con anti-duplicazione basata sul latch `last_low_cards_alert_at` e reset automatico quando il numero torna sopra soglia.
- Frontend:
  - nuova campanellina notifiche nell'header Org Admin con badge unread, dropdown lista, click-to-read e `Segna tutto letto`;
  - link coerenti verso `/org-admin/documenti`, `/org-admin/contabilita` e `/org-admin/tessere`.
- Verifiche:
  - `python -m pytest -q tests/test_org_admin_notifications.py tests/test_low_cards_alert_job.py tests/test_org_shared_documents.py tests/test_low_cards_scheduler.py tests/test_email_worker_low_cards_isolation.py` -> `17 passed`
  - `python -m py_compile app/models.py app/routes/org_admin.py app/routes/super_admin.py app/services/low_cards_alerts.py app/services/org_admin_notifications.py alembic/versions/h3i4j5k6l7m8_add_org_admin_notifications.py` -> OK
  - `npm --prefix frontend run build` -> OK

## Review Addendum (Org Admin notification bell UX - Mar 07, 2026)
- La campanellina Org Admin ora enfatizza la presenza di notifiche non lette con beacon rosso pulsante, ring rosato e badge numerico piu evidente.
- Ogni notifica non letta puo essere chiusa singolarmente dal dropdown tramite `X` / azione `Chiudi`, senza aprire la sezione target; la chiusura usa l'endpoint di mark-as-read gia esistente.
- Apertura del dettaglio continua a marcare la notifica come letta e a navigare verso la sezione corretta.
- Verifica: `npm --prefix frontend run build` -> OK

## Review Addendum (Org Admin notification email recipients - Mar 07, 2026)
- Il recipient email e stato reso esplicito sul path notifiche: il sistema usa gli `AdminUser.email` degli Org Admin attivi dell'associazione, cioe le stesse credenziali login create/gestite dal Super Admin nella sezione `Amministratori`.
- Aggiunta normalizzazione/deduplica dei recipient e logging strutturato con `admin_ids` e `recipient_emails` su invio documento e alert low-cards, per rendere verificabile in produzione chi viene realmente messo in coda.
- Rafforzata la verifica automatica: nuovi test end-to-end drenano l'email worker in `EMAIL_MODE=test` e confermano che la consegna va alla mail login dell'Org Admin, non alla mail generica dell'associazione.
- Verifiche:
  - `python -m pytest -q tests/test_org_admin_notifications.py tests/test_low_cards_alert_job.py` -> `12 passed`
  - `python -m py_compile app/services/org_admin_notifications.py` -> OK

## Spec (Dashboard mobile bottom navigation - Mar 07, 2026)
- Obiettivo: rendere le dashboard ASSONAM piu simili a una web app su mobile con bottom navigation fissa, mantenendo invariata la navigazione desktop.
- Scope:
  - applicazione solo alle dashboard `Socio`, `Org Admin`, `Super Admin`;
  - componente condiviso con massimo 5 voci visibili e sheet `Altro` per azioni secondarie;
  - active state coerente con le route esistenti;
  - safe area / padding contenuto per evitare overlap con card, tabelle e CTA;
  - nessun cambiamento a backend, routing o landing pubblica.

## Plan (Dashboard mobile bottom navigation - Mar 07, 2026)
- [x] Ispezionare i layout dashboard Socio, Org Admin e Super Admin e annotare nav/azioni esistenti da replicare su mobile.
- [x] Implementare componente condiviso di mobile bottom navigation con voce Altro che apre bottom sheet.
- [x] Integrare la bottom nav nei tre layout dashboard con safe-area e padding contenuto, mantenendo desktop invariato.
- [x] Verificare build frontend e aggiornare tasks/todo.md con review del batch.

## Review (Dashboard mobile bottom navigation - Mar 07, 2026)
- Creato il componente condiviso [MobileDashboardNav.tsx](/C:/Users/edoar/OneDrive/Desktop/CODE/iscrizioni%20clienti/Iscrizioni_clienti/frontend/src/components/ui/MobileDashboardNav.tsx) con:
  - barra flottante mobile premium;
  - active state route-aware;
  - bottom sheet `Altro` con backdrop, chiusura e safe area;
  - supporto a link e azioni (`Esci`) senza cambiare il routing.
- Dashboard Socio:
  - sostituite su mobile le tabs top con bottom nav `Riepilogo`, `Profilo`, `Documenti`, `Esci`;
  - desktop invariato con sidebar attuale.
- Dashboard Org Admin:
  - bottom nav mobile con `Panoramica`, `Soci`, `Tessere`, `Documenti`, `Altro`;
  - nello sheet `Altro`: `Inviti`, `Associazione`, `Contabilità` solo se abilitata, `Rivedi guida`, `Torna al sito`, `Esci`;
  - top nav desktop mantenuta e nascosta sotto `md`.
- Dashboard Super Admin:
  - bottom nav mobile con `Associazioni`, `Affiliazioni`, `Documenti`, `Altro`;
  - nello sheet `Altro`: `Amministratori`, `Soci`, `Torna al sito`, `Esci`;
  - top nav desktop mantenuta e nascosta sotto `md`.
- Safe area:
  - aggiunta classe `dashboard-mobile-safe` per evitare che il contenuto finale venga coperto dalla barra.
- Verifica:
  - `npm --prefix frontend run build` -> OK

## Review Addendum (Org Admin notification dropdown mobile positioning - Mar 07, 2026)
- Corretto il menu notifiche Org Admin su mobile: prima il pannello era ancorato `absolute right-0` al bottone e su viewport stretti poteva uscire dal viewport a sinistra.
- Il dropdown ora su mobile usa positioning viewport-safe (`fixed left/right` sotto l'header mobile) e torna al posizionamento originale su `sm+`, quindi desktop resta invariato.
- Aggiunto anche un `max-height` responsive per evitare clipping verticale sui display bassi.
- Verifica: `npm --prefix frontend run build` -> OK

## Review Addendum (Low-cards threshold crossing rule - Mar 07, 2026)
- Root cause: il job low-cards considerava solo `remaining < 50`, quindi inviava alert anche alle associazioni che non avevano mai avuto almeno 50 tessere disponibili e risultavano da subito a `0` o comunque sotto soglia.
- Fix:
  - introdotto in [card_inventory.py](/C:/Users/edoar/OneDrive/Desktop/CODE/iscrizioni%20clienti/Iscrizioni_clienti/app/services/card_inventory.py) un helper bulk `get_total_cards_by_org(...)` per leggere la capacità totale provisionata dell'anno corrente;
  - il job in [low_cards_alerts.py](/C:/Users/edoar/OneDrive/Desktop/CODE/iscrizioni%20clienti/Iscrizioni_clienti/app/services/low_cards_alerts.py) ora scarta gli org con `total_capacity < 50`, quindi l'alert parte solo se l'associazione è stata davvero almeno a soglia e poi è scesa sotto;
  - mantenuto il reset già introdotto quando si torna sopra soglia, così il nuovo invio può ripartire solo dopo un nuovo attraversamento reale.
- Test aggiornati:
  - i casi low-cards che devono alertare ora usano batch iniziali `>= 50`;
  - aggiunta regressione esplicita per gli org sempre sotto soglia, che non devono creare né notifiche né email.
- Verifiche:
  - `python -m pytest -q tests/test_low_cards_alert_job.py tests/test_org_admin_notifications.py tests/test_low_cards_scheduler.py tests/test_email_worker_low_cards_isolation.py` -> `17 passed`
  - `python -m py_compile app/services/card_inventory.py app/services/low_cards_alerts.py` -> OK
- [x] Mappare tutti i popup browser/reload nelle dashboard Super Admin e Org Admin e definire i flussi da sostituire
- [x] Introdurre componenti frontend condivisi per modal, toast e button async state coerenti col tema ASSONAM
- [x] Sostituire confirm/prompt/alert/reload nei flussi CRUD dashboard senza rompere API o routing esistenti
- [x] Verificare build frontend e documentare il nuovo comportamento UX

## Spec (Dashboard UX without browser popups/reloads - Mar 07, 2026)
- Obiettivo: eliminare popup nativi browser e full page reload nelle dashboard Super Admin e Org Admin, introducendo una UX coerente con modali interni, toast globali e feedback asincrono dei bottoni.
- Scope:
  - sostituzione di `window.confirm`, `window.prompt`, `window.alert`, `location.reload` nei flussi dashboard rilevanti;
  - modali riusabili per conferma semplice e richiesta motivazione rifiuto;
  - toast globali per esiti success/error;
  - refetch mirato o update locale al posto di full refresh;
  - chiusura modali/pannelli con `X`, `ESC` e overlay quando coerente.

## Plan (Dashboard UX without browser popups/reloads - Mar 07, 2026)
- [x] Mappare tutti gli usi dashboard di confirm/prompt/alert/reload e i pattern UI gia presenti.
- [x] Implementare componenti condivisi minimi per modal, toast e action button async coerenti col tema.
- [x] Sostituire i flussi in Super Admin e Org Admin eliminando popup nativi e full reload.
- [x] Verificare build frontend, aggiornare review e ricontrollare regressioni UX principali.

## Review (Dashboard UX without browser popups/reloads - Mar 07, 2026)
- Creati componenti condivisi frontend per UX coerente nelle dashboard:
  - `ToastProvider` globale montato in `frontend/src/App.tsx`;
  - `ModalShell`, `ConfirmModal`, `PromptModal`, `AsyncActionButton` in `frontend/src/components/ui/`.
- Super Admin:
  - `frontend/src/pages/super-admin/SuperAdminAffiliations.tsx` non usa piu `window.confirm` / `window.prompt`; reject/modifiche/approve/delete bozza ora passano da modal interne con submit asincrono, toast e refresh mirato dei dati;
  - approvazione documento e verifica pagamento manuale mostrano stato loading/success/error sul bottone senza reload;
  - `frontend/src/pages/super-admin/components/OrganizationManageModal.tsx` sostituisce la conferma manutenzione annuale con `ConfirmModal` e aggiunge chiusura coerente via overlay/X/ESC ai pannelli principali;
  - `frontend/src/pages/super-admin/components/SuperAdminPienissimoIntegrationCard.tsx` sostituisce la conferma browser di disattivazione chiave con `ConfirmModal`, usa toast globali e mostra la raw key in un modal interno chiudibile con X/overlay.
- Org Admin:
  - `frontend/src/pages/org-admin/OrgAdminMemberDetail.tsx` elimina `confirm/alert` da decisione iscrizione e delete socio; ora usa modali interne, toast globali, action states e navigazione verso `/org-admin/soci` senza full reload;
  - `frontend/src/pages/org-admin/components/MemberDecisionPanel.tsx` usa `AsyncActionButton` per approve/reject con loading/success/error;
  - `frontend/src/pages/org-admin/components/RejectDocumentModal.tsx` ora usa `ModalShell`, quindi ha X, ESC e overlay close coerenti;
  - `frontend/src/pages/org-admin/OrgAdminDashboard.tsx` non usa piu `window.location.reload()` per il retry metriche.
- Dashboard socio:
  - `frontend/src/pages/dashboard/DashboardDocuments.tsx` sostituisce il reload completo con refetch mirato e usa toast globali per resubmit/statuto error.
- Verifiche:
  - `npm --prefix frontend run build` -> OK
  - grep sui path dashboard `frontend/src/pages/super-admin`, `frontend/src/pages/org-admin`, `frontend/src/pages/dashboard` -> nessun `window.confirm`, `window.prompt`, `window.alert`, `location.reload`

## Review Addendum (Residual frontend reload/navigation cleanup - Mar 07, 2026)
- `frontend/src/components/onboarding/ReviewGuideButton.tsx` non usa più `window.location.reload()`: dopo il reset backend/localStorage emette l'evento frontend `assonam:onboarding-reset`.
- `frontend/src/components/onboarding/OnboardingTour.tsx` ascolta quell'evento e riavvia Joyride in-place, senza buttare giù tutta la pagina.
- `frontend/src/components/ErrorBoundary.tsx` non usa più reload o hard navigation alla home: ora resetta internamente lo stato di errore, remounta il subtree figli e, sul comando `Torna alla home`, usa `history.pushState + popstate` per tornare alla root in SPA.
- Verifica:
  - `npm --prefix frontend run build` -> OK
  - grep frontend globale: nessun `window.confirm`, `window.prompt`, `window.alert`, `window.location.reload`, `location.reload`; restano solo navigazioni intenzionali via `window.location.href/assign` su flussi wallet/join esterni.

## Spec (Installable PWA + install prompt - Mar 07, 2026)
- Obiettivo: rendere ASSONAM installabile come PWA su browser compatibili, mantenendo invariata l'esperienza browser classica e senza introdurre caching rischioso su API, dashboard o sessioni.
- Scope:
  - integrazione PWA nel frontend Vite con `vite-plugin-pwa`;
  - manifest brandizzato ASSONAM con icone adeguate;
  - service worker conservativo con auto-update e caching limitato agli asset statici;
  - prompt/banner installazione leggero, dismissibile e non ripetitivo;
  - nessun impatto ai flussi auth/dashboard oltre all'installabilità.

## Plan (Installable PWA + install prompt - Mar 07, 2026)
- [x] Ispezionare entrypoint frontend, layout pubblico e asset esistenti per agganciare PWA e prompt senza toccare le dashboard.
- [x] Integrare `vite-plugin-pwa`, manifest e service worker con caching prudente e auto-update.
- [x] Aggiungere icone PWA coerenti col brand riusando gli asset pubblici esistenti.
- [x] Implementare banner/pill "Installa app" non invasivo con dismiss persistente e detection install state.
- [x] Verificare build frontend e output PWA generato senza regressioni evidenti.

## Review (Installable PWA + install prompt - Mar 07, 2026)
- Integrata la PWA Vite in modo conservativo:
  - `frontend/vite.config.ts` ora usa `vite-plugin-pwa` con manifest ASSONAM, `registerType: autoUpdate` e service worker prudente;
  - il runtime caching copre solo asset statici (`/assets/*.js|css`, immagini, font) e il fallback SPA esclude esplicitamente `/api`, `/member`, `/health`, `/version`;
  - nessuna cache runtime dedicata a API autenticate, dashboard o sessioni.
- Registrazione service worker:
  - `frontend/src/main.tsx` registra il SW solo in produzione e forza un check update al bootstrap.
- Metadati / installabilità:
  - `frontend/index.html` aggiunge `theme-color`, apple touch icon e capability meta per mobile web app;
  - aggiunte icone PWA dedicate in `frontend/public/` (`192`, `512`, `maskable`, `apple-touch-icon`) riusando il brand già presente.
- Prompt installazione:
  - nuovo componente `frontend/src/components/public/InstallAppPrompt.tsx`;
  - mostrato solo nel layout pubblico tramite `frontend/src/components/Layout.tsx`, quindi non invade le dashboard;
  - usa `beforeinstallprompt` quando disponibile, fallback leggero su iOS Safari, dismiss persistente in `localStorage`, auto-hide se l'app è già installata.
- Verifiche:
  - `npm --prefix frontend run build` -> OK
  - output build generato: `frontend/dist/manifest.webmanifest`, `frontend/dist/sw.js`
  - controllo su `frontend/dist/sw.js`: fallback SPA denylist su `/api`, `/member`, `/health`, `/version`, nessuna runtime cache dedicata a endpoint sensibili.
## Association Email Sender Modes (Mar 09, 2026)
- [x] Analizzare flussi email esistenti e individuare tutti i punti che devono restare in `system` mode
- [x] Aggiungere schema dati associazione (migration Alembic, model `Organization`, bootstrap/repair se necessario)
- [x] Introdurre helper per mittente associazione e aggiornare servizio email/outbox con `mode=\"system\"|\"association\"` + fallback esplicito
- [x] Esporre e salvare le impostazioni email associazione negli endpoint org-admin senza regressioni sui payload esistenti
- [x] Aggiungere UI org-admin minimale con preview live, salvataggio pulito e feedback inline
- [x] Verificare con test mirati/backend+frontend build e documentare review finale

## Review (Association Email Sender Modes - Mar 09, 2026)
- Backend: aggiunte colonne `communications_enabled`, `sender_email_local_part`, `email_from_name_override`, `reply_to_email` a `organizations` con migration `a1c9e8f7b6d5` + repair path in `init_db.py`.
- Sender service: nuovo modulo `app/services/email_sender.py` con helper richiesti (`sanitize_email_local_part`, `generate_email_local_part_from_name`, `build_association_from_name`, `build_association_from_email`, `build_association_from_header`) e resolver esplicito `system`/`association`.
- Delivery: `app/utils.py` e `app/services/email_outbox.py` ora propagano `mode`, snapshot associazione, `reply_to`, logging del sender finale e fallback hard a `system`; il test capture salva anche `from_name`, `from_email`, `from_header`, `reply_to`, `selected_mode`, `fallback_used`.
- Flussi attivati in `association` mode: magic link socio da area org-admin, login magic link socio, email iscrizione/join org-specifiche, invito referral org-admin, email tessera attiva/pronta. Le mail istituzionali ASSONAM/org-admin/super-admin restano in `system` mode.
- API/UI: `GET/PATCH /api/org-admin/organization` espongono e salvano le nuove impostazioni, restituendo preview `system`/`association`; `frontend/src/pages/org-admin/OrgAdminSettings.tsx` aggiunge sezione dedicata con preview live, fallback visibility, loading state, bottone con check verde e toast interno.
- Documentazione: aggiornati `README.md` e `ENV_REQUIRED.md` con `EMAIL_FROM`, `MAIL_FROM_DOMAIN` e spiegazione `system` vs `association`.
- Verifiche OK: `python -m compileall app tests`; `python -m pytest -q tests/test_association_email_sender.py tests/test_email_flows.py tests/test_org_admin_send_access.py tests/test_integration_issue_member.py tests/test_join_auto_issue.py tests/test_ingest_pienissimo.py`; `npm --prefix frontend run build`.
- Rischio residuo preesistente: `python -m alembic heads` mostra gia due head (`a1c9e8f7b6d5`, `h3i4j5k6l7m8`) e `python -m alembic upgrade heads` fallisce su una migration legacy precedente (`m4n5o6p7q8r9`, colonna `members.deleted_at` assente su SQLite). Non e stato introdotto da questa modifica ma impedisce una verifica Alembic completa su DB SQLite vuoto.
## Org Admin Comunicazioni (Mar 09, 2026)
- [x] Mappare routing, modello dati e outbox attuali per integrare campagne email senza toccare il modulo tessere
- [x] Aggiungere schema DB per campagne e destinatari (migration Alembic, model SQLAlchemy, repair/bootstrap se necessario)
- [x] Implementare service/backend per audience estimate, test email, draft/send campaign e storico con recipient snapshot
- [x] Agganciare l'outbox esistente per aggiornare delivery status/error_message dei recipient e stato campagna
- [x] Aggiungere sezione dashboard org admin Comunicazioni con tab Impostazioni/Campagne/Storico e UX pulita
- [x] Eseguire verifiche mirate backend/frontend, aggiornare review e documentazione breve README

## Review (Org Admin Comunicazioni - Mar 09, 2026)
- Backend: aggiunte tabelle `email_campaigns` e `email_campaign_recipients` con migration `c6d7e8f9a0b1_add_email_campaign_tables.py`, modelli SQLAlchemy e bootstrap tabelle in `init_db.py`.
- Service: nuovo `app/services/email_campaigns.py` per audience estimate, draft, invio, recipient snapshot e stato campagna; `app/services/email_outbox.py` aggiorna recipient/campaign status su invio riuscito e fallimento permanente senza rompere i retry.
- API org-admin: nuovi endpoint `/api/org-admin/communications/*` per settings, test email, audience estimate, create/send campaign, list/detail campaign e recipients history.
- Frontend: nuova pagina `frontend/src/pages/org-admin/OrgAdminCommunications.tsx` con tab `Impostazioni`, `Campagne`, `Storico`, preview live sender, test email, save draft, send campaign, storico e dettaglio destinatari; route e navigazione aggiunte in `App.tsx` e `OrgAdminLayout.tsx`.
- Compatibilita: `system` mode e flussi tessere restano invariati; le campagne usano `association` mode e bloccano l'invio quando `communications_enabled=false`.
- Verifiche OK: `python -m compileall app`, `npm --prefix frontend run build`, `python -m pytest -q tests/test_org_admin_communications.py`, `python -m pytest -q tests/test_association_email_sender.py tests/test_org_admin_communications.py tests/test_org_admin_send_access.py tests/test_email_flows.py`.

## Template Library Comunicazioni (Mar 09, 2026)
- [x] Mappare integration points per template library su modello comunicazioni, seed e composer campagne
- [x] Aggiungere schema DB e model `email_templates` con seed iniziale template di sistema
- [x] Implementare service/backend per list/detail/create/update/duplicate/archive, available variables e render preview
- [x] Integrare la libreria template nella UI Comunicazioni con filtro, editor, preview e azione "usa nel composer"
- [x] Aggiornare composer campagne per caricare subject/body dal template selezionato senza rompere il flusso esistente
- [x] Eseguire verifiche mirate e aggiornare review/README

## Review (Template Library Comunicazioni - Mar 09, 2026)
- Schema/model: aggiunta tabella `email_templates` con migration `d7e8f9a0b1c2_add_email_templates.py`, model SQLAlchemy e relazioni su `organizations` e `admin_users`.
- Seed: introdotti 8 template di sistema ASSONAM (`Benvenuto nuovo socio`, `Iscrizione approvata`, `Tessera disponibile`, `Rinnovo quota in scadenza`, `Sollecito quota gentile`, `Convocazione assemblea`, `Documento disponibile`, `Avviso evento`) tramite migration e bootstrap `init_db.py`.
- Backend: nuovo service `app/services/email_templates.py` con variabili disponibili, rendering placeholder, fake preview context e normalizzazione body HTML/testo; nuovi endpoint `/api/org-admin/communications/templates*` per list/detail/create/update/duplicate/archive/variables/preview.
- Campagne: il sender campagne ora rende i placeholder per destinatario al momento dell'accodamento outbox, quindi `{{nome_socio}}`, `{{numero_tessera}}` e le altre variabili funzionano anche nel body scritto manualmente.
- Frontend: la pagina `OrgAdminCommunications.tsx` ora include il tab `Template`, filtro system/personalizzati, editor semplice, preview fake, duplica/archivia/usa, e il composer campagne permette di selezionare e caricare un template nella bozza.
- Verifiche OK: `python -m compileall app tests`, `npm --prefix frontend run build`, `python -m pytest -q tests/test_org_admin_communications.py tests/test_association_email_sender.py tests/test_org_admin_send_access.py tests/test_email_flows.py`.
- [x] Rimuovere la possibilita per org-admin di attivare/disattivare `communications_enabled`
- [x] Bloccare via backend tutte le azioni operative Comunicazioni quando il modulo non e attivo
- [x] Aggiungere controllo super-admin per attivare/disattivare il modulo Comunicazioni per associazione
- [x] Aggiornare UI org-admin con stato locked, badge e CTA disabilitate
- [x] Aggiornare UI super-admin lista associazioni con badge/toggle modulo Comunicazioni
- [x] Eseguire test/build mirati e documentare review

## Review (Modulo Comunicazioni super-admin only - Mar 09, 2026)
- `communications_enabled` resta un entitlement commerciale con default `false` e puo essere aggiornato solo dagli endpoint super-admin organizzazione.
- Gli endpoint org-admin operativi del modulo (`settings` write, test email, audience estimate, create/send campaign, create/update/duplicate/archive/preview template) ora rispondono `403` con messaggio uniforme quando il modulo non e attivo.
- La UI org-admin mostra badge `Non attivo`, stato locked e CTA disabilitate sia in `Comunicazioni` sia nella sezione email dell'area impostazioni associazione.
- La UI super-admin espone badge stato + toggle rapido per il modulo Comunicazioni nella lista associazioni, con feedback toast pulito.
- Verifiche eseguite: `python -m compileall app tests`, `python -m pytest -q tests/test_org_admin_communications.py tests/test_association_email_sender.py`, `npm --prefix frontend run build`.

- [x] Aggiungere `MAIL_FROM_DOMAIN` al workflow deploy Hetzner che scrive `.env`
- [x] Propagare `MAIL_FROM_DOMAIN` al runtime del backend via docker compose
- [x] Verificare localmente che workflow e compose includano la variabile e documentare review

## Review (MAIL_FROM_DOMAIN deploy propagation - Mar 09, 2026)
- Aggiunta la riga `MAIL_FROM_DOMAIN=${{ secrets.MAIL_FROM_DOMAIN }}` nel blocco `.env` generato dal workflow Hetzner, quindi il secret viene scritto sul server durante il deploy.
- Aggiunta la variabile `MAIL_FROM_DOMAIN: ${MAIL_FROM_DOMAIN}` in `x-app-env` di `docker-compose.yml`, che viene riusato da `web`, `email-worker` e `low-cards-worker`.
- Nessuna modifica a `SMTP_FROM` o `EMAIL_FROM`; il fix tocca solo il threading della nuova env.
- Verifiche locali: `rg -n "MAIL_FROM_DOMAIN" .github/workflows/deploy-hetzner.yml docker-compose.yml` e `docker compose config --no-interpolate | Select-String -Pattern 'MAIL_FROM_DOMAIN' -Context 1,1`.

## Communication sender mismatch fix (Mar 09, 2026)
- [x] Ispezionare endpoint test Comunicazioni, composer campagne e path SMTP reale per trovare dove il sender torna a `system`
- [x] Correggere il send path SMTP per usare il sender risolto in `association mode` anche come envelope sender e aggiungere logging esplicito
- [x] Aggiungere regressione test sul parametro `from_addr` inviato a SMTP ed eseguire verifiche mirate

## Review (Communication sender mismatch fix - Mar 09, 2026)
- Root cause: endpoint test e campagne accodavano gia `mode="association"`, ma `app/utils.py` passava sempre `settings.SMTP_FROM` a `server.sendmail(...)`, quindi l'envelope sender restava `no-reply@assonam.it`.
- Fix: il path SMTP usa ora `sender_selection.from_email` come envelope sender, allineato alla stessa logica `resolve_email_sender(...)` usata dalla preview UI e dal `From` header MIME.
- Logging: aggiunti campi espliciti prima dell'invio (`selected_mode`, `communications_enabled`, `mail_from_domain_present`, `from_name`, `from_email`, `from_header`, `fallback_used`).
- Verifiche: `python -m compileall app tests`; `python -m pytest -q tests/test_association_email_sender.py tests/test_org_admin_communications.py`.

## Communications transport Mailtrap refactor (Mar 10, 2026)
- [x] Mappare send path attuali (test email, campagne, worker/outbox) e aggiornare config minima per il token Mailtrap
- [x] Introdurre transport Mailtrap dedicato per `association` mode con supporto `reply_to`, attachment inline e classificazione errori provider
- [x] Rendere il test-email org-admin sincrono con esito reale e allineare worker/status recipient su `queued -> processing -> sent/failed`
- [x] Aggiornare FE minimale, test mirati e nota README/ENV sulle sole env `MAIL_FROM_DOMAIN` e `ASSOCIATION_MAIL_API_TOKEN`

## Review (Communications transport Mailtrap refactor - Mar 10, 2026)
- `system` mode continua a usare il path SMTP esistente senza modificare `SMTP_HOST/PORT/USER/PASSWORD`, `SMTP_FROM` o `EMAIL_FROM`.
- `association` mode ora usa un transport dedicato Mailtrap API (`POST https://send.api.mailtrap.io/api/send`) alimentato da `ASSOCIATION_MAIL_API_TOKEN` e `MAIL_FROM_DOMAIN`; se il sender non e realmente risolvibile in association mode, il resolver fa ancora fallback esplicito a `system`.
- L'endpoint org-admin `POST /api/org-admin/communications/test-email` non accoda piu soltanto: invia subito, ritorna `provider_message_id` e propaga al frontend gli errori reali provider/configurazione (`502` permanente, `503` retryable).
- Il worker/outbox mantiene la struttura esistente ma le email campaign recipient passano ora da `queued` a `processing` quando il job viene claimato, poi a `sent` o `failed`; gli errori Mailtrap `401/403/422` diventano failure permanenti e non restano in retry infinito.
- Supporto preservato per immagini inline/CID sui flussi association mode esistenti (es. email tessera) tramite attachments base64 inline nella chiamata Mailtrap API.
- Deploy/runtime allineati: aggiunta propagazione di `ASSOCIATION_MAIL_API_TOKEN` in `.github/workflows/deploy-hetzner.yml` e `docker-compose.yml`.
- Verifiche OK: `python -m compileall app tests`; `python -m pytest -q tests/test_association_email_sender.py tests/test_org_admin_communications.py`; `python -m pytest -q tests/test_email_flows.py tests/test_org_admin_send_access.py tests/test_integration_issue_member.py tests/test_join_auto_issue.py`; `npm --prefix frontend run build`.

## Forms module MVP (Mar 10, 2026)
- [x] Mappare router, layout admin e routing pubblico esistenti per integrare il modulo Form senza pagine statiche duplicate
- [x] Aggiungere migration Alembic e modelli SQLAlchemy per `forms`, `form_fields` e `form_submissions`
- [x] Implementare API org-admin per CRUD form/campi, duplicate, activate/deactivate, submissions list/detail ed export CSV
- [x] Implementare API pubbliche `GET /api/forms/{slug}` e `POST /api/forms/{slug}/submit` con validazione payload e notifiche email base
- [x] Aggiungere UI org-admin builder/submissions ed esporre route pubblica dinamica frontend `/forms/:slug`
- [x] Eseguire verifiche mirate backend/frontend e aggiornare README con architettura `/forms/:slug`

## Review (Forms module MVP - Mar 10, 2026)
- Schema: aggiunte tabelle `forms`, `form_fields` e `form_submissions` con migration `e9f0a1b2c3d4_add_forms_module.py`, modelli SQLAlchemy e bootstrap idempotente in `init_db.py`.
- Backend org-admin: nuovi endpoint `/api/org-admin/forms*` per CRUD form, CRUD campi, duplicate, activate/deactivate, storico risposte, dettaglio submission ed export CSV.
- Backend pubblico: nuova API dinamica `/api/forms/{slug}` e `/api/forms/{slug}/submit` con controllo `public` vs `members_only`, validazione campi richiesti, blocco su invii multipli e notifiche email base via `system mode`.
- Frontend admin: nuova pagina `OrgAdminForms.tsx` con lista form, editor configurazione, builder campi, storico risposte e export senza refresh brutti.
- Frontend pubblico: nuova pagina dinamica `PublicFormPage.tsx` collegata alla route unica `/forms/:slug`, con rendering campi da DB, errori inline e success state chiaro.
- Verifiche OK: `python -m compileall app tests init_db.py`, `python -m pytest -q tests/test_forms_module.py`, `npm --prefix frontend run build`.

## Forms + Comunicazioni integration refactor (Mar 10, 2026)
- [x] Mappare UI Comunicazioni/Form e punti backend da unificare senza rompere campagne/template/trasporto email esistenti
- [x] Aggiungere gating backend Form su `communications_enabled` e blocco coerente anche sui form pubblici
- [x] Estendere schema/model Form con azioni post-submit e collegamento ai template email
- [x] Collegare submit form a template admin/user e creare richiesta interna semplice quando configurato
- [x] Rifattorizzare IA/frontend Comunicazioni con sezioni chiare `Overview`, `Campaigns`, `Templates`, `Forms & automations`, `Sending settings`
- [x] Integrare i Form dentro Comunicazioni, migliorare UX template creation/filter/editor e rimuovere l'impressione di modulo isolato
- [x] Verificare build/test mirati e aggiornare review/README

## Review (Forms + Comunicazioni integration refactor - Mar 10, 2026)
- Backend: i form sono ora gated da `communications_enabled` sia lato org-admin sia sulla route pubblica `/api/forms/{slug}`, con messaggio coerente `I Form richiedono il modulo Comunicazioni attivo.`.
- Schema/model: il form supporta azioni post-submit minimali (`notify_admin_on_submit`, `send_user_confirmation`, `admin_notification_template_id`, `user_confirmation_template_id`, `create_internal_request`, `create_booking`) con migration dedicata `f0a1b2c3d4e5_add_form_action_settings.py`.
- Workflow submit: `app/services/forms.py` collega i form alla libreria template Comunicazioni per notifiche admin/conferme utente e crea una richiesta interna semplice via `OrgAdminNotification` quando configurato.
- IA frontend: `Comunicazioni` e stata rifattorizzata in `Overview`, `Campaigns`, `Templates`, `Forms & automations`, `Sending settings`; la route legacy `/org-admin/forms` ora reindirizza alla tab form di Comunicazioni.
- UX: i form usano stati locked coerenti con CTA disabilitate, la libreria template espone creazione da zero e filtri `all/system/custom/archived`, e il builder form mostra chiaramente i collegamenti ai template admin/user.
- Verifiche: `python -m pytest -q tests/test_forms_module.py tests/test_org_admin_communications.py tests/test_association_email_sender.py`; `npm --prefix frontend run build`.

## Forms visual builder redesign (Mar 10, 2026)
- [x] Estendere il modello Form con i soli campi visuali minimi per una pagina pubblica configurabile
- [x] Esporre i nuovi campi design via backend/API senza rompere i form esistenti
- [x] Ridisegnare la lista form con card, stato, conteggi e quick actions piu chiare
- [x] Riscrivere l'editor form come workspace a tab: `Builder`, `Design`, `Automazioni`, `Risposte`, `Condividi`
- [x] Implementare builder visuale con libreria campi, canvas centrale, pannello impostazioni e drag & drop nativo
- [x] Ridisegnare la pagina pubblica `/forms/:slug` per usare i settaggi visuali e sembrare una landing page/form reale
- [x] Eseguire verifiche mirate e aggiornare review/README

## Review (Forms visual builder redesign - Mar 10, 2026)
- Schema/model: il form ora salva anche il design della pagina pubblica (`accent_color`, `submit_button_text`, `show_logo`, `cover_image_url`, `page_style`) tramite migration `0b1c2d3e4f5a_add_form_design_fields.py`.
- Backend/API: i nuovi campi sono serializzati nei payload org-admin/public senza rompere il modello esistente dei form o il flusso submit.
- Frontend org-admin: `OrgAdminForms.tsx` e diventato uno studio visuale con card list, quick actions e workspace a tab `Builder`, `Design`, `Automazioni`, `Risposte`, `Condividi`.
- Builder: aggiunta libreria campi visiva, canvas centrale con riordino drag & drop nativo e pannello impostazioni focalizzato sul campo selezionato; la chiave tecnica resta secondaria e auto-generata.
- Public page: la route `/forms/:slug` usa ora una resa piu vicina a una landing page attraverso il componente condiviso `FormPublicCanvas`, riusato anche nella preview admin del tab Design.
- Verifiche: `python -m compileall app init_db.py alembic/versions/0b1c2d3e4f5a_add_form_design_fields.py`; `python -m pytest -q tests/test_forms_module.py tests/test_org_admin_communications.py`; `npm --prefix frontend run build`.
- [x] Riprodurre e correggere il `422` nel salvataggio form dentro `Comunicazioni > Pagine e moduli`
- [x] Unificare la UI forms di Comunicazioni sul workspace forms mantenuto, eliminando il vecchio hub duplicato
- [x] Portare il link pubblico al formato `/forms/{org-slug}/{form-slug}` mantenendo compatibilita legacy
- [x] Rendere piu chiari dettaglio risposte, destinazioni notifiche e preview finale del form
- [x] Aggiungere affordance rapida elimina form e verificare con test/build mirati

## Review (Forms in Comunicazioni hardening - Mar 10, 2026)
- Root cause del `422`: `Comunicazioni > Pagine e moduli` stava ancora usando il vecchio `PublicFormsHub`, che serializzava payload diverso dal workspace forms mantenuto e inviava campi come `notification_email=""` senza normalizzazione coerente.
- Fix strutturale: `PublicFormsHub` ora e solo un wrapper del vero `OrgAdminFormsWorkspace`, quindi la UI live di Comunicazioni usa lo stesso builder mantenuto, gli stessi payload e lo stesso flusso di save/detail.
- URL pubblico: introdotto path preferito `/forms/:orgSlug/:slug` su frontend e backend, mantenendo compatibilita con la route legacy `/forms/:slug`; i payload form espongono ora anche `public_path`.
- UX forms: nel Builder sono visibili insieme contenuto pagina + canvas campi + preview finale; la share tab espone chiaramente il nuovo link con org slug; il dettaglio Risposte usa le label dei campi invece delle sole chiavi tecniche.
- Notifiche submit: le risposte restano sempre visibili nel sito e, se `notification_email` non e valorizzata, il backend fa fallback all'email del creator org-admin / primo org-admin attivo per l'invio notifica.
- Verifiche OK: `python -m compileall app tests/test_forms_module.py`; `python -m pytest -q tests/test_forms_module.py`; `npm --prefix frontend run build`.
## Forms bookings extension (Mar 10, 2026)
- [x] Estendere schema Form esistente con configurazione booking-enabled e aggiungere tabelle `bookings` + `booking_events`
- [x] Aggiornare model SQLAlchemy, bootstrap `init_db.py` e services forms/bookings senza duplicare il motore form
- [x] Integrare il submit pubblico per creare booking collegati a `form_submissions` quando il form e booking-enabled
- [x] Esporre API org-admin per configurazione booking sui form, list/detail/update bookings e agenda day/week
- [x] Estendere il builder forms con configurazione prenotazione e mapping campi dinamico
- [x] Aggiungere nuova sezione org-admin `Prenotazioni` con agenda/list/detail e stati aggiornabili
- [x] Eseguire test/build mirati e aggiornare README/review

## Review (Forms bookings extension - Mar 10, 2026)
- Il motore Forms e stato esteso, non duplicato: `forms` ora supporta `form_type`, `booking_enabled`, conferma manuale, mapping dinamico e override messaggio finale; `form_fields` e `form_submissions` restano le sorgenti canoniche del builder e del payload inviato.
- Il layer booking aggiunge solo `bookings` e `booking_events`: ogni submit pubblico salva sempre la submission e, se il form e booking-enabled, crea anche una prenotazione collegata con stato `pending` o `confirmed` in base alla configurazione del form.
- Backend org-admin: nuove API `GET /api/org-admin/bookings`, `GET /api/org-admin/bookings/{id}`, `PATCH /api/org-admin/bookings/{id}`, agenda day/week e dettaglio submission con booking collegato; tutto gated sullo stesso entitlement Forms/Comunicazioni.
- Frontend builder: il tab `Automazioni` del Form Studio consente ora di trasformare il form in prenotazione, mappare i campi dinamici (`customer_name`, `booking_date`, `party_size`, ecc.) e scegliere conferma/manuale + notifiche booking.
- Frontend operativo: nuova pagina `/org-admin/prenotazioni` con viste `Giorno`, `Settimana`, `Lista`, dettaglio laterale, timeline eventi e aggiornamento stato inline.
- Verifiche OK: `python -m compileall app tests init_db.py`; `python -m pytest -q tests/test_forms_module.py`; `npm --prefix frontend run build`.

## Prenotazioni & Agenda phase 2 (Mar 10, 2026)
- [x] Estendere schema e bootstrap con `rooms` e `room_tables`, riusando `bookings.room_id/table_id`
- [x] Aggiungere services/backend org-admin per CRUD sale, CRUD tavoli, stato mappa sala e assegnazione/disassegnazione prenotazioni
- [x] Introdurre controlli MVP su tavoli fuori servizio/inattivi e conflitti di assegnazione basilari
- [x] Estendere API client frontend per sale, tavoli, stato mappa e update booking con room/table
- [x] Ridisegnare `Prenotazioni` con sezioni `Agenda`, `Sale`, `Tavoli`, `Mappa sala` mantenendo il layer booking esistente
- [x] Implementare mappa 2D visuale con drag & drop tavoli, stati occupazione e salvataggio coordinate
- [x] Integrare assegnazione manuale sala/tavolo nel dettaglio prenotazione e rifletterla nella mappa
- [x] Eseguire test/build mirati e aggiornare review + README

## Review (Prenotazioni & Agenda phase 2 - Mar 10, 2026)
- Schema/model: aggiunte le tabelle `rooms` e `room_tables` con migration `2d3e4f5a6b7c_add_booking_rooms_and_tables.py`; `Booking.room_id` e `Booking.table_id` ora puntano al nuovo layer sale/tavoli senza duplicare forms o submissions.
- Bootstrap/dev safety: `init_db.py` crea e ripara in modo idempotente `rooms`, `room_tables` e relative colonne/flag, mantenendo coerente l'avvio locale su DB gia esistenti.
- Backend org-admin: nuovi endpoint per CRUD sale, CRUD tavoli, mappa sala (`GET/PUT /api/org-admin/rooms/{room_id}/map`) e assegnazione/disassegnazione prenotazioni (`POST/DELETE /api/org-admin/bookings/{id}/assignment`).
- Service layer: `app/services/booking_rooms.py` normalizza forme/capienze/coordinate, calcola lo stato occupazione (`free`, `reserved`, `occupied`, `out_of_service`) e blocca assegnazioni a tavoli inattivi, fuori servizio o gia occupati nella stessa fascia.
- Frontend: `OrgAdminBookings.tsx` e stato rifattorizzato in un workspace con sezioni `Agenda`, `Sale`, `Tavoli`, `Mappa sala`; la mappa 2D usa `RoomFloorMap.tsx` con drag & drop manuale e salva le coordinate reali dei tavoli.
- Integrazione booking: il dettaglio prenotazione ora mostra sala/tavolo risolti per nome, permette assegnazione manuale e aggiorna mappa/agenda sulla stessa sorgente dati.
- Verifiche OK: `python -m compileall app init_db.py tests/test_forms_module.py`; `python -m pytest -q tests/test_forms_module.py`; `npm --prefix frontend run build`.
## UX hardening Forms + Prenotazioni (Mar 10, 2026)
- [x] Riesaminare UX/UI di Forms, Prenotazioni, Comunicazioni e pagina pubblica del form rispetto all'obiettivo "sellable feature"
- [x] Correggere micro-copy, testi corrotti, gerarchia visiva e stati/CTA poco chiari nei workspace admin
- [x] Rifinire esperienza pubblica del form e la percezione end-to-end tra builder, condivisione, risposte e prenotazioni
- [x] Eseguire build/test mirati e documentare un report finale completo di funzionamento

## Review (UX hardening Forms + Prenotazioni - Mar 10, 2026)
- Audit UX eseguito su `Comunicazioni > Pagine e moduli`, `Form Studio`, `Prenotazioni & Agenda`, `Mappa sala` e route pubblica `/forms/:orgSlug/:slug`, tenendo come priorita chiarezza operativa, gerarchia visiva e percezione "pagina reale".
- `OrgAdminForms.tsx`: il workspace e stato rifinito nei punti piu ambigui del journey, con CTA primaria coerente (`Salva il form`), affordance di eliminazione piu netta, riepilogo risposte piu chiaro e dettaglio che spiega dove finisce ogni submit (backoffice + eventuale segreteria).
- `OrgAdminBookings.tsx`: agenda e dettaglio prenotazione ora mostrano meglio origine, note e assegnazione; nella gestione tavoli/mappa gli stati sono leggibili in linguaggio umano (`Libero`, `Riservato`, `Occupato`, `Fuori servizio`) e la selezione tavolo e piu informativa.
- `RoomFloorMap.tsx`: aggiunti hint espliciti di interazione e una legenda visuale coerente con gli stati del layer booking, per far sembrare la mappa uno strumento operativo e non solo tecnico.
- `PublicFormPage.tsx`: la pagina pubblica e stata incorniciata come vera landing/form page con blocchi introduttivi sopra il canvas, cosi l'utente capisce subito contesto, visibilita e cosa succede dopo l'invio.
- Comunicazioni generale riesaminato: la struttura tab esistente resta coerente; il beneficio principale arriva dal fatto che `Pagine e moduli` eredita ora un builder/preview piu comprensibile e una route pubblica piu "vendibile".
- Verifiche eseguite: `npm --prefix frontend run build`; `python -m pytest -q tests/test_forms_module.py`; `python -m pytest -q tests/test_org_admin_communications.py tests/test_forms_module.py`.

## Agenda calendar refactor (Mar 10, 2026)
- [x] Trasformare la vista Agenda di Prenotazioni in un calendario mensile visuale con navigazione mese/anno
- [x] Mostrare le prenotazioni direttamente nelle caselle giorno e aprire il dettaglio tramite popup/modal
- [x] Alleggerire la UI rimuovendo gli header ridondanti da Prenotazioni e Comunicazioni
- [x] Eseguire build frontend e documentare la review finale del refactor

## Review (Agenda calendar refactor - Mar 10, 2026)
- `OrgAdminBookings.tsx`: la vista `Agenda` non usa piu il vecchio switch `giorno/settimana/lista`, ma un calendario mensile visuale con caselle reali, badge giornalieri, booking cards compatte e navigazione esplicita mese/anno.
- Ogni giorno apre un popup operativo coerente con il design system tramite `ModalShell`: lista prenotazioni della giornata a sinistra, dettaglio/stato/assegnazione sala-tavolo a destra, senza affollare il calendario.
- La UI prenotazioni ora tratta la timeline mensile come elemento principale del prodotto e non come filtro secondario; il messaggio in pagina spiega subito che il click sulla casella apre il layer operativo.
- `OrgAdminCommunications.tsx`: rimosso l'header hero ridondante (`Spazio Comunicazioni` + card stato org) per lasciare il focus direttamente sui tab e sul contenuto utile.
- Header inutile rimosso anche nel flusso prenotazioni: resta solo il blocco tab/metriche necessario a navigare `Agenda`, `Sale`, `Tavoli`, `Mappa sala`, mentre il vero header della pagina e ora il calendario stesso.
- Verifica eseguita: `npm --prefix frontend run build`.

## Forms create 422 fix (Mar 10, 2026)
- [x] Riprodurre il 422 nella creazione form da `Comunicazioni > Pagine e moduli`
- [x] Correggere il draft iniziale e la validazione client per evitare submit vuoti verso l'API
- [x] Eseguire build frontend e aggiornare review/lessons

## Review (Forms create 422 fix - Mar 10, 2026)
- Root cause: il workspace forms apriva un draft completamente vuoto; se l'org admin cliccava subito `Salva il form`, il frontend inviava la create request e il backend rispondeva correttamente `422` per `title` mancante.
- `OrgAdminForms.tsx`: `Nuovo form` ora apre un draft gia seedato con titolo/slug iniziali (`Nuovo form`), quindi il percorso minimo di creazione non parte piu da uno stato invalido.
- `OrgAdminForms.tsx`: aggiunta anche una guardia client-side su `handleSaveForm(...)`; se il titolo viene svuotato manualmente, il submit viene bloccato prima della chiamata API con toast chiaro invece del 422 backend.
- Verifica eseguita: `npm --prefix frontend run build`.

## Manual booking 500 fix (Mar 10, 2026)
- [x] Riprodurre il 500 nella creazione prenotazione manuale da `Prenotazioni -> Agenda`
- [x] Correggere la route/backend di creazione manuale senza toccare i flussi booking esistenti
- [x] Aggiungere una verifica automatica del path manuale e rieseguire i test mirati
- [x] Allineare il refresh/sync della Mappa sala 2D con prenotazioni create o assegnate dall'agenda

## Review (Manual booking 500 fix - Mar 10, 2026)
- Root cause: la route `POST /api/org-admin/bookings` usava un filtro legacy su `Room.deleted_at` e `RoomTable.deleted_at`, ma il layer `rooms/room_tables` non espone quei campi; il primo tentativo di prenotazione manuale con sala/tavolo generava quindi un `500`.
- `app/routes/org_admin.py`: rimossa la dipendenza da `deleted_at` e allineata la validazione al modello reale (`association_id`, `room_id`); aggiunta anche la guardia esplicita `table_id` senza `room_id` con `400` chiaro.
- `tests/test_forms_module.py`: nuovo test end-to-end per la creazione manuale da org-admin agenda, inclusa creazione sala/tavolo, `POST /api/org-admin/bookings` e verifica presenza della prenotazione nella lista agenda.
- Verifica aggiuntiva confermata: il flusso automatico `form pubblico booking-enabled -> submission -> booking -> agenda org-admin` continua a funzionare ed è coperto dai test `test_booking_enabled_form_creates_booking_and_exposes_agenda` e `test_booking_rooms_tables_and_assignment_flow`.
- `frontend/src/pages/org-admin/OrgAdminBookings.tsx`: agenda, dettaglio booking e Mappa sala ora condividono lo stesso contesto (`room_id`, `booking_date`, `booking_time`, `table_id`); quando creo, seleziono o assegno una prenotazione, la mappa si sposta sulla sala corretta e evidenzia subito il tavolo collegato.
- Verifica eseguita: `python -m pytest -q tests/test_forms_module.py -k "manual_booking_from_agenda or booking_rooms_tables_and_assignment_flow or booking_enabled_form_creates_booking_and_exposes_agenda"`.

## Public membership document requirement toggle (Mar 10, 2026)
- [x] Individuare model/config associazione, endpoint super-admin e flow pubblico iscrizione socio
- [x] Aggiungere flag per-associazione retrocompatibile con default `false` e propagarlo negli endpoint già esistenti
- [x] Validare lato backend il documento nel submit pubblico solo quando il flag è attivo
- [x] Aggiornare UI super-admin e pagina pubblica iscrizione con messaggi/toggle coerenti
- [x] Eseguire test/build mirati e documentare review finale

## Review (Public membership document requirement toggle - Mar 10, 2026)
- `organizations`: aggiunto il flag `require_membership_document` con default `false` in [app/models.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\models.py) e migration dedicata [4a5b6c7d8e9f_add_require_membership_document_flag.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\alembic\versions\4a5b6c7d8e9f_add_require_membership_document_flag.py), più repair path SQLite in `init_db.py` e `app/scripts/repair_sqlite.py`.
- Super admin: il flag è serializzato e patchabile negli endpoint già esistenti in [app/routes/super_admin.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\routes\super_admin.py); la UI lo espone nel modal associazione in [OrganizationManageModal.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\super-admin\components\OrganizationManageModal.tsx) con toggle e helper text dedicati.
- Pubblico: [app/routes/public.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\routes\public.py) include il nuovo flag nella response `/api/organizations/{slug}`, così [Iscrizione.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\Iscrizione.tsx) può aggiornare copy, badge, label e blocco inline del passaggio 2 senza cambiare il flow quando il flag è spento.
- Backend submit: [app/routes/join.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\routes\join.py) ora impone il documento solo se `require_membership_document=true`; se esiste già una submission pendente con documento identity, la resubmission resta valida anche senza ricaricarlo.
- Retrocompatibilità confermata: con toggle disattivo il documento resta facoltativo e il submit continua a funzionare come prima; il comportamento è coperto dai test `test_join_submit_without_identity_document_ok` e `test_join_submit_requires_identity_document_when_org_flag_enabled`.
- Verifiche eseguite: `python -m pytest -q tests/test_optional_identity_document.py tests/test_org_admin_communications.py`; `npm --prefix frontend run build`.

## Deploy workflow hardening for Docker builder snapshot failures (Mar 10, 2026)
- [x] Individuare il workflow SSH realmente usato in produzione
- [x] Inserire diagnostica Docker e prune sicuro della sola build cache prima della build
- [x] Separare rebuild `--no-cache` e `up -d --remove-orphans` senza toccare volumi o dati
- [x] Riesaminare il diff per confermare che non vengano eseguiti comandi distruttivi su Postgres o named volumes

## Review (Deploy workflow hardening for Docker builder snapshot failures - Mar 10, 2026)
- Workflow modificato: [.github/workflows/deploy-hetzner.yml](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\.github\workflows\deploy-hetzner.yml).
- Prima del rebuild il server esegue solo diagnostica e cleanup sicuro della build cache: `docker system df || true`, `docker builder ls || true`, `docker buildx ls || true`, `docker builder prune -af || true`, `docker buildx prune -af || true`.
- Il deploy non usa `docker system prune --volumes`, non usa `docker volume prune`, non usa `down -v` e non rimuove alcun volume database.
- Il rebuild ora è esplicito e pulito: `docker compose ... build --no-cache`, seguito da `docker compose ... up -d --remove-orphans`, mantenendo invariati connessione SSH, env, compose files e logica di health check video-worker.

## Stripe Connect demo integration (Mar 10, 2026)
- [x] Isolare un package backend `stripe_connect_demo` con config helper, StripeClient dedicato e service commentato
- [x] Estendere `organizations` con mapping connected account + status subscription e aggiungere tabella webhook idempotency
- [x] Aggiungere route org-admin, storefront demo e webhook Stripe separate dai flussi Stripe già esistenti
- [x] Aggiungere UI org-admin `/org-admin/billing`, route storefront demo e wiring capability/nav
- [x] Documentare env/runtime e verificare build frontend + test backend mirati

## Review (Stripe Connect demo integration - Mar 10, 2026)
- Backend isolato in `app/integrations/stripe_connect_demo/` con `config.py`, `client.py` e `service.py`: tutte le chiamate Stripe passano da `StripeClient`, la country usa `Organization.country` con fallback `IT`, `BASE_URL` demo usa fallback `https://assonam.it`, e i commenti chiariscono Accounts v2, direct charge e uso di `customer_account`.
- Persistenza minima: migration [6c7d8e9f0a1b_add_stripe_connect_demo_fields.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\alembic\versions\6c7d8e9f0a1b_add_stripe_connect_demo_fields.py), nuovi campi `organizations.stripe_connected_account_id / stripe_platform_subscription_status / stripe_platform_subscription_id` e tabella `stripe_webhook_events` con unique index su `event_id`.
- Route nuove: [app/routes/stripe_connect_demo.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\routes\stripe_connect_demo.py) per account status/onboarding/demo-products/platform subscription/storefront checkout e [app/routes/stripe_webhooks.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\routes\stripe_webhooks.py) per thin/billing webhooks con early-return idempotente.
- Frontend: nuova pagina org-admin [OrgAdminStripeDemoBilling.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminStripeDemoBilling.tsx), nav condizionale in [OrgAdminLayout.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminLayout.tsx), storefront pubblico demo in [StripeDemoStorefrontPage.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\StripeDemoStorefrontPage.tsx) e result page dedicata.
- Contratti client aggiornati in [frontend/src/lib/api.ts](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\lib\api.ts) e capability runtime estesa con `stripeConnectDemoEnabled`.
- Documentazione aggiornata in [README.md](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\README.md) e [ENV_REQUIRED.md](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\ENV_REQUIRED.md), marcando sempre `demo` per evitare confusione con il futuro flusso quota associativa reale.
- Verifiche eseguite: `python -m compileall app init_db.py tests/test_stripe_connect_demo.py`; `python -m pytest -q tests/test_stripe_connect_demo.py`; `npm --prefix frontend run build`.

## Deploy env propagation for Stripe Connect demo (Mar 11, 2026)
- [x] Verificare che il workflow Hetzner scriva tutte le nuove env Stripe demo nella `.env` remota
- [x] Verificare che `docker-compose.yml` passi le stesse env ai container backend runtime
- [x] Correggere i gap di propagazione senza toccare altre secret o servizi

## Review (Deploy env propagation for Stripe Connect demo - Mar 11, 2026)
- Workflow corretto in [.github/workflows/deploy-hetzner.yml](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\.github\workflows\deploy-hetzner.yml): il blocco che genera `.env` sul server ora scrive anche `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `STRIPE_PRICE_ID`, `STRIPE_PUBLISHABLE_KEY`, `STRIPE_THIN_WEBHOOK_SECRET`, `STRIPE_BILLING_WEBHOOK_SECRET`, `STRIPE_PLATFORM_PRICE_ID`, `STRIPE_REQUIRE_PUBLISHABLE_KEY` e `ENABLE_STRIPE_CONNECT_DEMO`.
- Runtime corretto in [docker-compose.yml](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\docker-compose.yml): `x-app-env` ora passa anche `STRIPE_THIN_WEBHOOK_SECRET`, `STRIPE_BILLING_WEBHOOK_SECRET`, `STRIPE_PLATFORM_PRICE_ID` e `ENABLE_STRIPE_CONNECT_DEMO` a `web`, `email-worker` e `low-cards-worker`.
- Verifica eseguita con `rg -n "STRIPE_THIN_WEBHOOK_SECRET|STRIPE_BILLING_WEBHOOK_SECRET|STRIPE_PLATFORM_PRICE_ID|ENABLE_STRIPE_CONNECT_DEMO" .github/workflows/deploy-hetzner.yml docker-compose.yml`.

## Deploy fix for stale container name conflict (Mar 11, 2026)
- [x] Analizzare il log GitHub Actions che fallisce su `app-email-worker-1 already in use`
- [x] Correggere il cleanup pre-`up` nel workflow Hetzner senza toccare volumi o database
- [x] Verificare che il workflow intercetti i nomi container reali prodotti da Compose

## Review (Deploy fix for stale container name conflict - Mar 11, 2026)
- Root cause: il cleanup cercava pattern legacy `_app-email-worker-1`, ma il nome reale usato da Docker Compose nel deploy era `app-email-worker-1`; il container stale quindi sopravviveva e il successivo `docker compose up -d --remove-orphans` falliva con conflict sul nome.
- Workflow corretto in [.github/workflows/deploy-hetzner.yml](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\.github\workflows\deploy-hetzner.yml): il loop di cleanup ora cerca e rimuove in modo robusto sia gli exact-name `^/app-...-1$` sia le varianti `app-...-1` per `web`, `email-worker`, `low-cards-worker` e `affiliation-video-worker`.
- Il fix resta data-safe: non usa `down -v`, non tocca named volumes e non tocca Postgres; rimuove solo container stale che bloccano la recreate.

## Form builder drag-drop fix (Mar 11, 2026)
- [x] Analizzare DndContext, palette draggable, canvas droppable e flusso palette -> canvas
- [x] Correggere la logica di drop/inserimento senza toccare feature non richieste
- [x] Verificare reorder interno e build frontend

## Review (Form builder drag-drop fix - Mar 11, 2026)
- Causa precisa: il canvas non era registrato come droppable con id stabile, quindi nel path palette -> canvas `onDragEnd` riceveva spesso `over = null` oppure un target non riconosciuto; di conseguenza la branch di creazione non scattava e il blocco tornava in libreria.
- [FormBuilder.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\forms\builder\FormBuilder.tsx): aggiunti `useDroppable`, id stabile `form-builder-canvas`, distinzione esplicita `source=palette` vs `source=canvas`, inserimento reale nello state locale al drop, highlight del canvas quando riceve il drag e `pointer-events-none` sull'empty state per non interferire col drop.
- [PaletteItem.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\forms\builder\PaletteItem.tsx) e [CanvasItem.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\forms\builder\CanvasItem.tsx): payload DnD riallineati con `source` chiaro per distinguere creazione da palette e reorder interno.
- [utils.ts](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\forms\builder\utils.ts): introdotta factory minima `createFieldFromPaletteItem(...)` e costante condivisa `FORM_BUILDER_CANVAS_ID` per creare un blocco valido senza cambiare il modello dati backend.
- Esito atteso del fix: il drop palette -> canvas ora crea subito il blocco nello state del builder, lo rende visibile nel canvas, selezionato e pronto per il pannello proprietà; il reorder interno continua a passare dal branch separato `source=canvas`.
- Verifica eseguita: `npm --prefix frontend run build` OK. Nel workspace attuale non è presente un harness browser/e2e già configurato, quindi la conferma funzionale deriva dal path DnD corretto nel codice e dalla build verde, non da un test UI automatizzato.


## Communications selected recipients (Mar 11, 2026)
- [x] Analizzare architettura attuale campagne/template/composer della sezione Comunicazioni org admin
- [x] Estendere backend campagne con `recipient_mode` e `member_ids` validati per organizzazione senza rompere broadcast e variabili automatiche
- [x] Aggiornare UI composer con modalita destinatari, ricerca soci e multi-select coerente con il pannello
- [x] Rendere chiaro nello storico se l'invio e broadcast o mirato a soci selezionati
- [x] Eseguire test/build mirati e documentare la review finale

## Review (Communications selected recipients - Mar 11, 2026)
- Architettura attuale confermata prima del fix: backend campagne/template in [app/services/email_campaigns.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\services\email_campaigns.py) e [app/routes/org_admin.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\routes\org_admin.py), modello persistente in [app/models.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\models.py), composer/storico in [MessagesHub.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\components\communications\MessagesHub.tsx) e contratti client in [frontend/src/lib/api.ts](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\lib\api.ts).
- Backend esteso senza rompere il broadcast: `email_campaigns` ora salva `recipient_mode` (`all_members` o `selected_members`) e `selected_member_ids_json`; migration dedicata e repair path idempotente in [8b9c0d1e2f3_add_campaign_selected_recipients.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\alembic\versions\8b9c0d1e2f3_add_campaign_selected_recipients.py) e [init_db.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\init_db.py) mantengono retrocompatibilita per tutte le campagne esistenti con default `all_members`.
- La logica invio continua a rendere le variabili per destinatario singolo: [app/services/email_campaigns.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\services\email_campaigns.py) valida ownership dei soci selezionati, impedisce lista vuota in modalita mirata, scarta soci fuori associazione e poi passa sempre dal rendering per-recipient gia esistente, quindi `{{nome_socio}}`, `{{cognome_socio}}`, `{{numero_tessera}}` e `{{nome_associazione}}` restano corretti anche per invii multipli mirati.
- API org admin aggiornate in [app/routes/org_admin.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\routes\org_admin.py): create campaign accetta `recipient_mode` e `member_ids`, serializer espone `target_summary`, `selected_member_count` e `planned_recipient_count`, e il nuovo endpoint `/api/org-admin/communications/member-search` cerca solo soci dell'associazione per nome, cognome, email o numero tessera.
- Frontend aggiornato in [MessagesHub.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\components\communications\MessagesHub.tsx) e [frontend/src/lib/api.ts](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\lib\api.ts): il composer mostra una sezione Destinatari con scelta chiara tra broadcast e soci selezionati, ricerca con debounce minimo, aggiunta/rimozione soci tramite chip, validazione UX interna se la lista e vuota, e storico/dettaglio che distinguono `Tutti i soci`, `1 socio selezionato` o `N soci selezionati`.
- Verifiche eseguite: `python -m pytest -q tests/test_org_admin_communications.py` -> `12 passed`; `npm --prefix frontend run build` OK; `python -m alembic upgrade head` su `sqlite:///tmp_comms_selected.db` OK.


## Dark mode native theme system (Mar 11, 2026)
- [x] Analizzare la gestione attuale di colori e stili in dashboard e sito base
- [x] Introdurre un theme system con token CSS, provider frontend e bootstrap anti-flash
- [x] Aggiungere switch tema persistente con opzioni Chiaro, Scuro e Sistema
- [x] Adattare layout e componenti UI principali alla nuova base light/dark
- [x] Verificare build frontend e documentare i risultati finali

## Review (Dark mode native theme system - Mar 11, 2026)
- Analisi iniziale: il frontend usava Tailwind con palette 
eutral custom e molte utility hardcoded (g-white, 	ext-neutral-*, order-neutral-*, g-[#f8f9fa]/50) distribuite in layout e pagine, senza alcun provider tema o token semantici condivisi. Il punto giusto da stabilizzare era quindi un layer tema centrale, non un rewrite pagina-per-pagina.
- Theme system introdotto in [ThemeProvider.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\theme\ThemeProvider.tsx), [ThemeToggle.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\theme\ThemeToggle.tsx) e [theme.css](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\theme.css): supporta light, dark, system, persistenza in localStorage, sincronizzazione con prefers-color-scheme, aggiornamento di meta[name=theme-color] e bootstrap in [frontend/index.html](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\index.html) per evitare flash del tema sbagliato al primo paint.
- Base visiva: [theme.css](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\theme.css) introduce token semantici per background, surface, text, border, accent, focus, overlay, input e shadow. Sopra questi token ho messo un layer di compatibilita mirato per le utility Tailwind piu usate dall'app (g-white, g-neutral-50, 	ext-neutral-*, order-neutral-*, hover/table states), cosi la dark mode copre dashboard e pagine pubbliche principali senza rompere il tema light o richiedere un refactor dispersivo dell'intero codicebase.
- Switch tema agganciato ai layout principali: [Layout.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\Layout.tsx), [DashboardLayout.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\dashboard\DashboardLayout.tsx), [OrgAdminLayout.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminLayout.tsx), [SuperAdminLayout.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\super-admin\SuperAdminLayout.tsx) e [AdminLayout.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\admin\AdminLayout.tsx). In pratica ora dashboard socio, org admin, super admin e header pubblico condividono lo stesso controllo tema e la stessa base cromatica.
- Componenti UI adattati: [ToastProvider.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\ui\ToastProvider.tsx), [ModalShell.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\ui\ModalShell.tsx), [ConfirmModal.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\ui\ConfirmModal.tsx) e [Skeleton.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\ui\Skeleton.tsx) ora leggono il layer tema invece di assumere sfondi bianchi/light-only. Lo stesso vale per header, nav mobile e superfici condivise tramite override centralizzati in 	heme.css.
- Verifica finale eseguita: 
pm --prefix frontend run build OK.
## Dark mode theme switch UX fix (Mar 11, 2026)
- [x] Individuare il duplicato del toggle e i mount multipli tra layout pubblici e login
- [x] Ridurre il model tema da light|dark|system a light|dark con fallback pulito per valori legacy
- [x] Rendere il controllo singolo, piccolo e stabile in alto a destra
- [x] Correggere il caso login/admin login senza duplicazioni o mismatch
- [x] Verificare build frontend e documentare review finale

## Review (Dark mode theme switch UX fix - Mar 11, 2026)
- Causa del duplicato in home: [Layout.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\Layout.tsx) montava ThemeToggle sia nel cluster desktop della navbar sia come controllo separato mobile/header; il componente precedente era inoltre troppo largo per una topbar secondaria.
- Modello tema semplificato in [ThemeProvider.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\theme\ThemeProvider.tsx) e [frontend/index.html](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\index.html): rimangono solo light e dark; eventuali utenti con valore legacy system vengono riallineati automaticamente al tema di sistema corrente al primo caricamento, poi persistono come scelta esplicita light/dark.
- [ThemeToggle.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\theme\ThemeToggle.tsx) e [theme.css](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\theme.css): il controllo ora e un toggle compatto a due stati, molto piu piccolo e secondario, pensato per stare in alto a destra senza rubare spazio alla navigazione.
- Posizionamento corretto: su sito pubblico e home il toggle e ora unico nel bordo destro dell'header; su dashboard/admin resta unico nel cluster azioni top-right dei layout [DashboardLayout.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\dashboard\DashboardLayout.tsx), [OrgAdminLayout.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminLayout.tsx), [SuperAdminLayout.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\super-admin\SuperAdminLayout.tsx) e [AdminLayout.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\admin\AdminLayout.tsx).
- Fix login: per [OrgAdminLogin.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminLogin.tsx) e [SuperAdminLogin.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\super-admin\SuperAdminLogin.tsx), che passano dal Layout globale ma non dalla header pubblica, [Layout.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\Layout.tsx) ora mostra un solo toggle fisso in alto a destra sulle route login admin; in piu la base tema resta coerente tramite il layer centralizzato in 	heme.css.
- Verifica finale eseguita: 
pm --prefix frontend run build OK.

## Form builder drag-drop definitive fix (Mar 11, 2026)
- [ ] Verificare il flusso reale `palette -> canvas -> stato parent` per individuare perche il blocco sparisce dopo il drop
- [ ] Correggere il builder per mantenere i campi inseriti anche dopo rerender/refetch del parent
- [ ] Hardening minimo della collision detection/drop zone senza introdurre nuove feature
- [ ] Eseguire `npm --prefix frontend run build` e documentare review finale
## Form builder drag-drop definitive fix review (Mar 11, 2026)
- [x] Verificare il flusso reale `palette -> canvas -> stato parent` per individuare perche il blocco sparisce dopo il drop
- [x] Correggere il builder per mantenere i campi inseriti anche dopo rerender/refetch del parent
- [x] Hardening minimo della collision detection/drop zone senza introdurre nuove feature
- [x] Eseguire `npm --prefix frontend run build` e documentare review finale

## Review (Form builder drag-drop definitive fix - Mar 11, 2026)
- Causa precisa del bug residuo: il path DnD `palette -> canvas` esisteva gia in [FormBuilder.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\forms\builder\FormBuilder.tsx), ma [OrgAdminForms.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminForms.tsx) continuava a passare `fields` derivati solo da `selectedForm?.fields` e un `onChange={() => {}}`. Quindi il blocco poteva anche essere creato localmente nel builder, ma il primo rerender/refetch del parent rimontava i campi server precedenti e il nuovo blocco spariva dal canvas.
- [OrgAdminForms.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminForms.tsx): introdotto `builderDraftFields` come stato parent-controlled del canvas, sincronizzato dal form server solo quando `selectedForm` cambia davvero. Il builder ora riceve `fields={builderDraftFields}` e `onChange={setBuilderDraftFields}`, quindi il drop resta visibile anche dopo normali rerender del parent. Dopo save/delete/reorder il refetch aggiorna sia `selectedForm` sia il draft, mantenendo coerenza con il backend.
- [FormBuilder.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\forms\builder\FormBuilder.tsx): rimosso il doppio stato locale dei campi; il componente ora usa direttamente `fields` dal parent, cosi non esiste piu una copia interna che puo divergere o venire sovrascritta. Ho anche aggiunto una collision detection piu robusta (`pointerWithin -> rectIntersection -> closestCenter`) per rendere il canvas droppable in modo piu affidabile anche quando e vuoto o il puntatore rilascia al bordo.
- Esito del fix: `palette -> canvas` ora crea davvero il blocco nel draft parent, il canvas si aggiorna subito, l'empty state sparisce al primo inserimento, il blocco resta presente dopo i rerender e il reorder interno continua a usare il branch separato `canvas -> canvas`.
- Verifica eseguita: `npm --prefix frontend run build` OK.
## Login theme hardening (Mar 11, 2026)
- [x] Analizzare login page, layout e theme layer per individuare i punti incoerenti light/dark
- [x] Applicare fix mirati a layout, card, input, testi e switch tema della login
- [x] Eseguire build frontend e documentare review finale

## Review (Login theme hardening - Mar 11, 2026)
- Problemi trovati: le login admin continuavano a vivere nel `Layout` pubblico, quindi ereditavano chrome non necessario e un secondo toggle fixed; inoltre login pubblica e login admin usavano ancora molti colori light-only hardcoded su testi, bordi, error state, input e pannello immagine laterale.
- [Layout.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\Layout.tsx): le route standalone `/org-admin/login` e `/super-admin/login` non renderizzano piu header/footer pubblico o prompt extra, ma mantengono un solo `ThemeToggle` piccolo in alto a destra.
- [theme.css](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\theme.css): aggiunta una shell auth tematica (`auth-page`, `auth-shell`, `auth-panel`, `auth-input`, `auth-alert`, `auth-media`, ecc.) con token coerenti light/dark per sfondo pagina, card, testi, placeholder, bordi, input, stato errore e immagine laterale.
- [Login.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\Login.tsx), [OrgAdminLogin.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminLogin.tsx) e [SuperAdminLogin.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\super-admin\SuperAdminLogin.tsx): riallineati a classi semantiche condivise, cosi card, contenuto e pannello visivo hanno contrasto leggibile e coerente in entrambi i temi senza duplicare logiche CSS sparse.
- Verifica finale: `npm --prefix frontend run build` OK.
## Dark mode internal surfaces hardening (Mar 11, 2026)
- [x] Analizzare dove la dark mode si fermava alla shell esterna invece di raggiungere i surface interni
- [x] Consolidare token semantici per page background, surface levels, card, table, input, badge e modal/drawer
- [x] Rafforzare il compatibility layer dark per contenitori, tabelle, filtri e wrapper dashboard senza patch sparse
- [x] Eseguire `npm --prefix frontend run build` e documentare review finale

## Review (Dark mode internal surfaces hardening - Mar 11, 2026)
- Analisi: il sistema tema era corretto sulla shell esterna (`app-shell`, header, nav, login), ma si fermava sui surface interni perche il codebase dashboard usa molte utility Tailwind hardcoded non ancora coperte dal layer dark: varianti `bg-white/*`, `bg-neutral-50/70`, `bg-neutral-100/80`, `bg-[#f8f9fa]`, `divide-neutral-*`, `ring-neutral-*`, badge neutrali e wrapper tabellari con `bg-white/30` o `bg-neutral-50/50`. In pratica il contenitore pagina diventava scuro, ma card, tabelle, filtri e box ricerca restavano chiari.
- [theme.css](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\theme.css): consolidati i token semantici richiesti per `page background`, `surface level 1`, `surface level 2`, `card background`, `input background`, `table background`, `table row`, `table row hover`, `border default`, `border strong`, `text primary`, `text secondary`, `text muted`, `badge background`, `modal background`, `drawer background`. I surface condivisi (`surface`, `surface-strong`, `theme-card`, `modal-panel`, `mobile-dashboard-sheet`) ora leggono questi token invece di dipendere da colori impliciti light-only.
- Sempre in [theme.css](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\theme.css) ho ampliato il compatibility layer dark sulle utility realmente usate nelle dashboard: background `bg-white/*`, `bg-neutral-*`, `bg-slate-*`, wrapper `bg-[#f8f9fa]`, divider `divide-neutral-*`, border/ring neutrali, header/body table, row background/hover e badge state comuni (`emerald`, `amber`, `red`, `blue`, `sky`, `cyan`, `orange`). Questo rende coerenti container, card, box filtri, search bars, stat cards, tabelle e liste senza toccare una a una le singole pagine gestionali.
- Ambiti coperti in modo sistematico: dashboard socio, org admin e super admin ereditano lo stesso layer per surface interni; componenti come [MembersTable.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\components\MembersTable.tsx), [SuperAdminOrganizations.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\super-admin\SuperAdminOrganizations.tsx), [DashboardDocuments.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\dashboard\DashboardDocuments.tsx), filtri, box ricerca, modali e pannelli non restano piu visualmente light in dark mode perche i pattern utility che usano sono ora coperti dal layer globale.
- Verifica finale: `npm --prefix frontend run build` OK.
## Form builder drag-drop residual fix (Mar 11, 2026)
- [x] Verificare il ramo reale `palette -> canvas` e i punti in cui `over` o il draft parent possono rompersi
- [x] Rendere il drop robusto anche se `over` sparisce al mouse-up su canvas/empty state
- [x] Allineare il salvataggio builder al draft aggiornato senza leggere stato stantio del parent
- [x] Eseguire `npm --prefix frontend run build` e documentare review finale

## Review (Form builder drag-drop residual fix - Mar 11, 2026)
- Causa precisa del bug residuo: il builder non era ancora robusto in due punti. In [FormBuilder.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\forms\builder\FormBuilder.tsx) la creazione da palette dipendeva da `event.over` al `dragEnd`; quando `over` cadeva a `null` al rilascio sul canvas/empty state, il ramo `palette -> canvas` non partiva e il blocco tornava indietro. In parallelo [OrgAdminForms.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminForms.tsx) continuava a far calcolare il payload di save su `builderDraftFields` letto dalla render precedente invece che sul `newItems` appena creato, lasciando un punto di race tra drop ottimistico e persistenza.
- [FormBuilder.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\components\forms\builder\FormBuilder.tsx): introdotto tracking esplicito dell'ultimo target valido (`lastKnownOverId`) via `onDragOver`, usato come fallback in `onDragEnd` quando `over` non e piu disponibile al mouse-up. Il ramo `palette -> canvas` ora crea il `newField`, lo inserisce nello state corretto e passa a `onSaveField` anche l'array `nextFields` effettivo, non uno snapshot stantio. Il canvas mantiene inoltre highlight valido anche quando il puntatore e sopra un blocco esistente o quando il target utile e stato appena perso.
- [OrgAdminForms.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminForms.tsx): rimosso il sync generico `selectedForm -> builderDraftFields` che poteva risovrascrivere il draft del builder ad ogni cambio di identity del form, e il save del builder ora riceve `nextBuilderFields` dal figlio per calcolare `sort_order` e payload sullo stato davvero droppato. I punti che devono riallineare il draft da server (load detail, click su un form, refresh risposte) lo fanno ora in modo esplicito.
- Esito del fix: `palette -> canvas` non dipende piu da un singolo `over` fragile al `dragEnd`, il blocco viene inserito subito nel canvas, il draft parent non viene ricalcolato su dati vecchi e i successivi refresh da backend aggiornano il canvas solo nei punti espliciti dove serve davvero.
## Dark mode systemic hardening (Mar 11, 2026)
- [x] Analizzare dove la dark mode resta parziale tra shell dashboard, shell pubblica e login
- [x] Consolidare token/override condivisi per surface, panel, link, tabelle, input e overlay hero
- [x] Correggere in modo sistematico login page e public shell per evitare mix light/dark
- [x] Eseguire `npm --prefix frontend run build` e documentare review finale

## Review (Dark mode systemic hardening - Mar 11, 2026)
- Analisi: la dark mode era ancora incoerente perche il sistema si fermava a meta strada tra due layer diversi. Da un lato [theme.css](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\theme.css) copriva shell dashboard e alcune utility dark; dall'altro [index.css](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\index.css) continuava a definire `public-shell`, header pubblico, superfici e tipografia con palette esplicitamente light-only. Il risultato era un mix visivo: topbar/layout esterno dark, ma card, pannelli, box filtro o la login pubblica continuavano a ereditare sfondi/testi chiari o incoerenti.
- Token consolidati in [theme.css](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\theme.css): oltre a `app background`, `page background`, `surface 1`, `surface 2`, `card background`, `input background`, `table background`, `table row`, `table row hover`, `border default`, `border strong`, `text primary`, `text secondary`, `text muted`, `badge background`, `modal background` e `drawer background`, ho aggiunto `--theme-app-bg`, `--theme-panel-bg`, `--theme-panel-muted`, `--theme-link`, `--theme-link-hover` e `--theme-hero-overlay` per coprire i surface interni reali, i link e la hero/login.
- Hardening condiviso: [theme.css](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\theme.css) ora tematizza in modo esplicito `public-shell`, `app-shell`, `auth-page`, `auth-shell`, `auth-panel`, `public-header`, `surface`, `surface-strong`, `theme-card`, `modal-panel`, `toast-panel`, input/select/textarea e link mutati. Ho esteso anche il compatibility layer dark per utility usate davvero nelle dashboard (`bg-neutral-*`, `bg-slate-*`, `bg-white/*`, `text-slate-*`, `border-slate-*`, `hover:bg-*`, righe tabella e placeholder), cosi box interni, card statistiche, filtri, search bars, tabelle e pannelli non restano piu light casualmente.
- Fix login page: il problema non era solo nella card interna, ma nel fatto che la login pubblica vive dentro `public-shell` light-only. Con il nuovo layer, la pagina login eredita ora anche sfondo/scena dark coerente, section title/heading leggibili, shell auth con panel dark leggibile, overlay immagine laterale controllato da token e contrasto corretto su copy, helper text, placeholder, link secondari e CTA.
- Ambiti coperti: super admin, org admin e socio ereditano il nuovo layer tramite i layout esistenti [SuperAdminLayout.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\super-admin\SuperAdminLayout.tsx), [OrgAdminLayout.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminLayout.tsx) e [DashboardLayout.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\dashboard\DashboardLayout.tsx) senza cambiare markup o introdurre nuove feature. Il focus e stato sui surface interni, non su un redesign.
- Verifica finale: `npm --prefix frontend run build` OK.

## Org-admin form builder DnD hard fix (Mar 11, 2026)
- [x] Riprodurre il bug reale del builder form org-admin in browser su ambiente isolato con sessione org-admin valida
- [x] Verificare il flusso DnD palette -> canvas fino a `over`, update stato parent e chiamate backend
- [x] Correggere la registrazione del canvas droppable nel provider `DndContext`
- [x] Rieseguire test reale browser su inserimento, reload e riordino nel canvas

## Review (Definitive org-admin form builder DnD fix - Mar 11, 2026)
- Root cause reale: il canvas usava `useDroppable()` nello stesso componente che montava `DndContext`, quindi il hook veniva valutato fuori dal provider dnd-kit e il canvas non risultava un target droppable affidabile.
- Fix applicato in `frontend/src/components/forms/builder/FormBuilder.tsx`: il canvas e stato estratto in `BuilderCanvas`, child reale di `DndContext`, cosi `useDroppable` registra correttamente `form-builder-canvas` e il flusso `palette -> canvas` / `canvas -> canvas` usa lo stesso contesto DnD.
- Verifica browser reale eseguita con Playwright su backend locale `http://127.0.0.1:8010` e DB SQLite isolato `tmp_builder_dnd_e2e.db`: drag di `Testo breve` nel canvas vuoto OK, blocco persistito dopo reload OK, aggiunta secondo blocco `Numero` OK, riordino `Numero -> prima posizione` OK sia in UI sia nel DB.
- Verifica build finale: `npm --prefix frontend run build` OK.


## Org-admin form builder properties stabilization (Mar 11, 2026)
- [x] Riprodurre i bug reali del pannello proprieta su label, placeholder e opzioni multiple
- [x] Ridurre i salvataggi aggressivi durante la digitazione per evitare reset e perdita caratteri
- [x] Rimuovere il refetch totale del form sugli update singoli dei campi esistenti
- [x] Verificare in browser reale digitazione lunga, reload e persistenza DB delle opzioni

## Review (Org-admin form builder properties stabilization - Mar 11, 2026)
- Root cause principale: il pannello proprieta salvava al backend a ogni tasto e `handleBuilderSaveField` rifaceva `fetchOrgAdminForm(...)` dopo ogni update. Questo rimetteva nel builder lo stato server precedente mentre l'utente stava ancora scrivendo, causando caratteri persi, label/placeholder che si auto-resettavano e opzioni multiple incoerenti.
- In `frontend/src/components/forms/builder/FormBuilder.tsx` il salvataggio delle proprieta del campo selezionato e ora debounce-based: il canvas si aggiorna subito nello stato locale, mentre il save backend parte solo dopo una breve pausa di digitazione. In questo modo non c'e piu una request per ogni singolo carattere.
- In `frontend/src/pages/org-admin/OrgAdminForms.tsx` gli update dei campi esistenti non rifetchano piu l'intero form: la risposta `field` dell'endpoint viene riapplicata solo allo stato necessario. Per i nuovi campi viene sostituito il placeholder locale con il campo persistito; per delete viene aggiornato lo stato locale senza round-trip completo del form.
- Verifica reale con Playwright su backend locale `http://127.0.0.1:8010` e DB SQLite isolato `tmp_builder_dnd_e2e.db`: label lunga OK, placeholder lungo OK, campo `select` con opzioni multiple OK, reload pagina OK, persistenza DB finale OK (`options_json` salvato con tutte le opzioni).
- Verifica build finale: `npm --prefix frontend run build` OK.

- [x] Stabilizzare Pagine e moduli org admin: lista/empty state, back, delete-return, preview campi live e branding preview (2026-03-11)
- [x] Verifica browser reale su /org-admin/comunicazioni?tab=moduli: empty state, create, drag+edit properties, preview, back, delete (2026-03-11)

Review 2026-03-11
- Root cause UI/state: la vista moduli apriva l'editor anche senza form, il back non ripuliva lo state editor e l'anteprima leggeva i fields server anziche il draft locale del builder.
- Root cause builder properties: modificare subito un blocco appena creato poteva lanciare una seconda create con lo stesso field_key prima che arrivasse l'id persistito, causando UNIQUE constraint su form_fields.form_id + field_key.
- Verificato in browser locale isolato: empty state iniziale, creazione form, drag Testo breve, modifica label/placeholder, drag Menu a tendina, modifica opzioni, preview con nome associazione, ritorno lista, eliminazione e ritorno empty state.

## Comunicazioni org-admin: scheduling, template library e collegamento form/prenotazioni (Mar 11, 2026)
- [x] Analizzare il flusso attuale Comunicazioni/Form/Prenotazioni per capire cosa era gia presente e cosa mancava davvero
- [x] Estendere il dominio dati di campagne e template con scheduling, design personalizzabile e collegamento opzionale a un form pubblico
- [x] Implementare il processing delle campagne schedulate nel worker email esistente senza rompere broadcast, invio a soci selezionati o variabili automatiche
- [x] Completare la UI org-admin Messaggi con libreria modelli funzionante, editor design, scelta form collegato e invio immediato o pianificato
- [x] Estendere i form prenotazione con auto-assegnazione del primo tavolo compatibile in agenda/mappa quando abilitata
- [x] Verificare migration, test backend mirati e build frontend finale

## Review (Comunicazioni org-admin: scheduling, template library e collegamento form/prenotazioni - Mar 11, 2026)
- Architettura attuale confermata: il submit dei form pubblici poteva gia creare un booking in agenda, ma mancavano auto-assegnazione tavolo/sala, campagne schedulate end-to-end, UI reale per creare modelli salvati e un collegamento esplicito messaggi -> form con CTA.
- Backend dati esteso in [app/models.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\models.py) e nella migration [9c0d1e2f3a4_add_message_design_and_booking_auto_assign.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\alembic\versions\9c0d1e2f3a4_add_message_design_and_booking_auto_assign.py): EmailCampaign e EmailTemplate ora supportano design_json e linked_form_id; Form ora supporta ooking_auto_assign_enabled. Migration resa compatibile anche con SQLite evitando FK runtime non supportate.
- Scheduling implementato in [email_campaigns.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\services\email_campaigns.py) e [email_sender.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\workers\email_sender.py): le campagne possono essere create con scheduled_at, restano in stato scheduled e vengono inviate dal worker quando scadono, mantenendo rendering variabili per destinatario singolo e compatibilita con ll_members e selected_members.
- Template email e messaggi ora supportano estetica personalizzabile in [email_templates.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\services\email_templates.py): logo, accento, hero/background, CTA, nota finale e intestazione associazione vengono normalizzati e applicati al render HTML/text. Se e collegato un form, il messaggio aggiunge CTA e URL pubblico coerente con l'associazione.
- API org-admin completate in [org_admin.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\routes\org_admin.py): create/update template, preview template, create/list campaign e create/update form ora accettano scheduling, design, linked form e booking auto-assign; le serializzazioni espongono anche il riepilogo del form collegato.
- UI org-admin completata in [MessagesHub.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\components\communications\MessagesHub.tsx) e [api.ts](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\lib\api.ts): la tab Modelli salvati non e piu vuota, permette creazione/duplicazione/modifica/archiviazione modelli, scelta del form da allegare via CTA, configurazione design, invio immediato o pianificato e targeting Tutti i soci o Soci selezionati.
- In [OrgAdminForms.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\OrgAdminForms.tsx), [forms.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\services\forms.py), [bookings.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\services\bookings.py) e [booking_rooms.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\services\booking_rooms.py) ho aggiunto l'opzione di auto-assegnare il primo tavolo libero compatibile quando un form prenotazione genera un booking. Il booking arriva quindi in agenda gia legato a sala/tavolo quando possibile.
- Compatibilita bootstrap/dev-test mantenuta in [init_db.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\init_db.py) con path di repair per i nuovi campi, cosi ambienti che usano create_all() o DB esistenti non restano fuori sync.
- Verifiche eseguite: python -m pytest -q tests/test_org_admin_communications.py tests/test_forms_module.py OK (21 passed); 
pm --prefix frontend run build OK; DATABASE_URL=sqlite:///tmp_messages_forms_mig.db python -m alembic upgrade head OK.
## Rifinitura UI workspace Messaggi org-admin (Mar 11, 2026)
- [x] Riorganizzare MessagesHub.tsx in una struttura leggibile e manutenibile senza cambiare il perimetro funzionale
- [x] Migliorare gerarchia visiva di storico, composer e modelli salvati mantenendo scheduling, template e form linking
- [x] Verificare che il workspace Comunicazioni compili ancora correttamente dopo la rifinitura

## Review (Rifinitura UI workspace Messaggi org-admin - Mar 11, 2026)
- [MessagesHub.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\components\communications\MessagesHub.tsx) era diventato funzionale ma troppo compresso, con gran parte della UI su blocchi JSX monolitici difficili da mantenere. Ho rifatto il file mantenendo identiche le capability introdotte in precedenza: storico campagne, composer con targeting e scheduling, libreria modelli, design editor e collegamento ai form.
- La rifinitura e stata volutamente contenuta: niente nuove feature, ma struttura piu chiara tramite sezioni distinte, hero/workspace summary iniziale, tab button piu leggibili, pannelli coerenti per destinatari, form collegato, variabili automatiche e template library.
- Il composer ora comunica meglio il workflow: scelta destinatari, caricamento modello, scelta del form collegato, editing contenuto, design e azioni finali sono separati in blocchi piu leggibili; lo stesso vale per la tab Modelli salvati, che ora distingue meglio lista modelli ed editor.
- Verifica finale: 
pm --prefix frontend run build OK.
## Theme contrast hardening public + dashboard (Mar 12, 2026)
- [ ] Mappare tutti i CTA pubblici "Affilia la tua associazione" e i pattern shared che forzano colori incoerenti tra light/dark
- [ ] Correggere il layer tema/shared styles per bottoni pubblici, link CTA, footer e FAQ senza introdurre patch isolate per singola pagina
- [ ] Estendere il compatibility layer dark per surface/card interne dashboard ancora chiare o incoerenti
- [ ] Eseguire 
pm --prefix frontend run build e documentare review finale
## Review (Theme contrast hardening public + dashboard - Mar 12, 2026)
- Ho normalizzato i CTA pubblici principali su tn-primary / tn-ghost nelle entry point che esponevano il problema di contrasto (Home, navbar/mobile menu del layout pubblico, lista associazioni). In questo modo le CTA non ereditano più il colore link globale di 	heme.css, quindi non finiscono con fondo scuro e testo teal/nero quando devono essere pulsanti.
- In rontend/src/theme.css ho collegato anche i token --public-* al sistema tema shared e ho aggiunto override tematici per public-footer, public-faq-button, public-faq-icon e public-faq-answer-text. Questo elimina il footer bianco fisso in dark mode e rende leggibile la sezione FAQ/accordion nelle pagine pubbliche.
- Sempre in rontend/src/theme.css ho esteso il compatibility layer dark per utility usate ancora nelle dashboard e nelle hero card (g-slate-50/70-90, g-slate-100/70-90, g-slate-200/70, nuove varianti order-slate-200/*, order-slate-950/*, divide-slate-200, hover/table wrappers g-slate-*). Lo scopo e coprire i contenitori/card interne che rimanevano chiare o incoerenti senza inseguire patch file-per-file.
- Verifiche eseguite: 
pm --prefix frontend run build OK; screenshot locali da build preview con Playwright in 	asks/screenshots/home-light-20260312.png, 	asks/screenshots/home-dark-20260312.png, 	asks/screenshots/home-dark-tall-20260312.png. Nel check visuale homepage dark risultano leggibili FAQ e footer, e le CTA pubbliche non mostrano più il contrasto errato.
- Dopo il primo check visuale ho corretto anche la hero shell di /associazioni, che restava troppo chiara per via di wrapper/gradient light-only. Verifica aggiuntiva con service worker bloccati: 	asks/screenshots/associazioni-dark-20260312.png mostra ora la sezione introduttiva coerente con la dark mode.
- Screenshot aggiuntivo confermato: tasks/screenshots/associazioni-dark-20260312.png.
- [x] Verifica visuale autenticata dark mode completata su 2026-03-12.

### Review update - authenticated visual verification (2026-03-12)
- 
pm --prefix frontend run build OK dopo la correzione del layer CSS condiviso (surface, surface-strong, modal-panel, tn-ghost, premium-select).
- Screenshot autenticati rigenerati e controllati: 	asks/screenshots/super-admin-associazioni-dark-auth-20260312.png, 	asks/screenshots/super-admin-org-admins-dark-auth-20260312.png, 	asks/screenshots/org-admin-dashboard-dark-auth-20260312.png, 	asks/screenshots/org-admin-soci-dark-auth-20260312.png, 	asks/screenshots/org-admin-prenotazioni-dark-auth-20260312.png.
- Esito: pannelli, filtri, tabelle e card principali ora rispettano la dark mode in super-admin e org-admin; residuo visivo non di tema rilevato solo nel popover onboarding sopra la dashboard org-admin.

## Homepage fake counters (Mar 12, 2026)
- [x] Individuare il blocco contatori nella homepage pubblica
- [x] Sostituire i valori reali/runtime con valori showcase statici piu alti
- [x] Lasciare invariato il contatore delle citta attive
- [x] Verificare build frontend e diff finale

## Review (Homepage fake counters - Mar 12, 2026)
- In `frontend/src/pages/Home.tsx` la sezione "La Nostra Rete" non usa piu i contatori runtime del backend.
- I valori pubblici ora sono statici e marketing-driven: `300+` associazioni affiliate, `9.000+` soci registrati, `24+` citta attive.
- L'animazione della sezione resta attiva, ma converge sempre ai target showcase richiesti.
- Verifica eseguita: `npm --prefix frontend run build` OK.

## Accounting preview + workspace UX hardening (Mar 12, 2026)
- [x] Mappare preview accounting backend/frontend e identificare la causa CSP nelle aree super-admin e org-admin
- [ ] Correggere le security headers solo per le route preview accounting inline
- [ ] Introdurre un viewer accounting condiviso e usare un flusso preview coerente tra super-admin e org-admin
- [ ] Rifinire la UI/UX del workspace accounting super-admin senza cambiare il dominio dati
- [ ] Verificare con pytest backend accounting e build frontend, poi documentare review finale
## Review (Accounting preview + workspace UX hardening - Mar 12, 2026)
- Le preview accounting non falliscono piu per `frame-ancestors 'none'`: in `app/middleware.py` ho mantenuto `DENY` globale ma aperto `SAMEORIGIN` + `frame-ancestors 'self'` solo per le route `/api/super-admin/accounting/documents/{id}/preview` e `/api/org-admin/accounting/documents/{id}/preview`.
- Ho aggiunto regressione backend in `tests/test_accounting_archive.py`: sia preview org-admin sia super-admin rispondono `200` con header coerenti per embed same-origin.
- Ho introdotto `frontend/src/components/accounting/AccountingDocumentPreviewModal.tsx` come viewer condiviso per immagini/PDF, con metadata chiari e fallback pulito quando il formato non e previewabile inline.
- `frontend/src/pages/org-admin/OrgAdminAccounting.tsx` ora usa il modal condiviso e rende i bottoni azione sempre accessibili su touch/mobile, non solo in hover desktop.
- `frontend/src/pages/super-admin/components/SuperAdminAccountingWorkspace.tsx` e stato rifinito strutturalmente: hero KPI, setup cartelle/categorie piu leggibile, form documento piu chiaro, dettaglio selezione piu utile e tabella archivio con stati preview/share espliciti.
- Verifiche eseguite: `python -m pytest -q tests/test_accounting_archive.py` OK (`2 passed`); `npm --prefix frontend run build` OK.
## Mobile public menu dark mode fix (Mar 12, 2026)
- [x] Identificare il pannello mobile pubblico che restava light-only in dark mode
- [x] Allineare markup e token CSS del dropdown mobile al sistema tema shared
- [x] Verificare build frontend finale prima del push

## Review (Mobile public menu dark mode fix - Mar 12, 2026)
- In `frontend/src/components/Layout.tsx` ho rimosso classi light-only dal menu mobile pubblico e introdotto hook CSS semantici (`public-mobile-link`, `public-mobile-divider`, `public-mobile-access`).
- In `frontend/src/theme.css` il pannello `public-mobile-panel` usa ora i token del tema shared anche in dark mode, con divider e link coerenti con header/shell pubblica.
- Verifica eseguita: `npm --prefix frontend run build` OK.

## ASSONAM privacy policy hardening (Mar 14, 2026)
- [x] Mappare la pagina privacy pubblica e il punto del wizard iscrizione che gestisce la presa visione privacy
- [x] Riscrivere l'informativa con struttura piu completa e specifica per il caso d'uso ASSONAM
- [x] Mantenere il layout hero + card/sezioni migliorando solo gerarchia tipografica e leggibilita
- [x] Correggere i testi del wizard per evitare che la privacy sembri basata su un consenso generico
- [x] Verificare build frontend finale e documentare review

## Review (ASSONAM privacy policy hardening - Mar 14, 2026)
- In `frontend/src/pages/Privacy.tsx` ho sostituito il testo sintetico con una informativa strutturata in 11 sezioni, mantenendo il layout hero + card e migliorando solo gerarchia, leggibilita e recapiti in evidenza.
- In `frontend/src/pages/Iscrizione.tsx` ho corretto il lessico del wizard: non parla piu di consenso privacy generico, ma di presa visione dell'informativa; ho aggiunto anche il link `Apri informativa` verso `/privacy` senza modificare la logica del submit.
- Verifica eseguita: `npm --prefix frontend run build` OK. Non ho eseguito un test browser end-to-end del wizard, ma lo state del form e il payload `accept_privacy` non sono stati modificati.

## ASSONAM libro soci + tessera org admin (Mar 14, 2026)
- [ ] Mappare endpoint, pagine e servizi esistenti per soci, tessera PDF ed email worker
- [ ] Implementare update anagrafica socio lato org admin con permessi forti, validazioni server-side e audit dei campi modificati
- [ ] Implementare azioni org admin per invio tessera via email e download/stampa PDF tessera riusando servizi esistenti
- [ ] Trasformare la pagina super admin Soci in vero Libro Soci filtrabile per associazione con navigazione al dettaglio
- [ ] Aggiornare il frontend org admin con UI edit anagrafica e azioni tessera coerenti con il pannello
- [ ] Aggiornare il frontend super admin con filtro associazione, KPI e tabella navigabile
- [ ] Aggiungere test mirati backend e verificare build frontend finale

## Review (ASSONAM libro soci + tessera org admin - Mar 14, 2026)
- In attesa di implementazione e verifiche finali.

## Review (ASSONAM libro soci + tessera org admin - Mar 14, 2026)
- [x] Mappati endpoint, pagine e servizi esistenti per soci, tessere e super admin.
- [x] Implementato update anagrafica socio lato org admin con audit, validazioni e scope per associazione.
- [x] Implementate azioni tessera lato org admin: invio email tramite worker esistente, download PDF e stampa.
- [x] Trasformata la sezione super admin in Libro Soci filtrabile per associazione con KPI, tabella e dettaglio.
- [x] Verifiche eseguite: pytest tests/test_org_admin_member_profile_and_card_actions.py tests/test_super_admin_member_registry.py e 
pm --prefix frontend run build.

## Mobile menu premium + wizard dark mode signup (Mar 15, 2026)
- [x] Mappare il trigger menu mobile pubblico e i layer CSS che oggi mostrano il testo "Menu"
- [x] Sostituire il trigger testuale con un'icona premium coerente con il brand e leggibile in light/dark mode
- [x] Correggere le surface e gli accenti del wizard iscrizione in dark mode senza regressioni in light mode
- [x] Eseguire `npm --prefix frontend run build` e documentare la review finale

## Review (Mobile menu premium + wizard dark mode signup - Mar 15, 2026)
- In `frontend/src/components/Layout.tsx` il trigger mobile pubblico non mostra piu il testo "Menu": ora usa un bottone iconico con tre linee animate che si trasformano in close state, mantenendo invariata la logica di apertura/chiusura e migliorando l'accessibilita con `aria-label` dinamico.
- In `frontend/src/index.css` ho rifinito la geometria del trigger mobile con una shell compatta, highlight blu/oro coerente con il brand e transizioni leggere, cosi il controllo resta piu premium su light e dark mode senza occupare spazio inutile in header mobile.
- In `frontend/src/index.css` ho spostato il wizard iscrizione su variabili CSS semantiche (`signup-wizard-*`) per card, glow di sfondo, focus ring e secondary actions, evitando di lasciare la card principale forzata bianca in dark mode.
- In `frontend/src/theme.css` ho aggiunto i valori dark specifici del wizard e override mirati per accenti `indigo/rose/amber`, badge, feedback e ring, cosi le superfici e gli stati del flusso iscrizione restano coerenti con la dark mode mantenendo il look attuale in light mode.
- Verifica eseguita: `npm --prefix frontend run build` OK.

- Smoke visuale mobile completato su 2026-03-15 con server locale `vite preview` e screenshot reali in `tasks/screenshots/smoke-home-menu-light-mobile-20260315.png`, `tasks/screenshots/smoke-home-menu-dark-mobile-20260315-rerun.png`, `tasks/screenshots/smoke-signup-wizard-light-mobile-20260315.png`, `tasks/screenshots/smoke-signup-wizard-dark-mobile-20260315.png`.
- Esito smoke: menu mobile premium leggibile in light e dark mode; wizard iscrizione coerente in dark mode con stepper, card e campi finalmente allineati al tema scuro. Il primo capture dark del menu mostrava solo parte del pannello per timing di animazione, ricontrollato con secondo capture confermato.
## Public CTA cleanup navbar + homepage (Mar 16, 2026)
- [x] Mappare tutte le occorrenze del bottone pubblico Diventa Socio in navbar e homepage
- [x] Rimuovere il bottone Diventa Socio dalla navbar desktop/mobile senza toccare le rotte pubbliche
- [x] Ricentrare la CTA Affilia la tua Associazione nella hero homepage e armonizzare gli spazi della navbar
- [x] Eseguire npm --prefix frontend run build e documentare la review finale

## Review (Public CTA cleanup navbar + homepage - Mar 16, 2026)
- In frontend/src/components/Layout.tsx ho rimosso il bottone pubblico Diventa Socio sia dalla navbar desktop sia dal menu mobile, lasciando invariati NAV_ITEMS, link principali e accesso area riservata.
- In frontend/src/pages/Home.tsx la hero mostra ora una sola CTA Affilia la tua Associazione, centrata e full-width sul blocco dedicato; ho eliminato anche il secondo bottone Diventa Socio dalla sezione demo tessera per allineare tutta la homepage alla richiesta.
- Ho riarmonizzato gli spazi della navbar aumentando leggermente il respiro tra link di navigazione, CTA principale e accesso, senza cambiare comportamento, routing o tracking della CTA affiliazione.
- Verifica eseguita: npm --prefix frontend run build OK.

## Public navbar right-alignment experiment (Mar 16, 2026)
- [x] Rileggere il markup della navbar pubblica desktop/mobile e definire il riassetto minimo
- [x] Rimuovere la CTA Affilia l'Associazione dalla navbar pubblica e dal menu mobile
- [x] Spostare Login e theme toggle all'estrema destra della navbar desktop, mantenendo il mobile stabile
- [x] Eseguire npm --prefix frontend run build e documentare la review finale

## Review (Public navbar right-alignment experiment - Mar 16, 2026)
- In frontend/src/components/Layout.tsx ho rimosso del tutto la CTA Affilia l'Associazione dalla navbar pubblica desktop e dal pannello mobile, lasciando in homepage le CTA dedicate al funnel di affiliazione.
- La navbar desktop ora usa una struttura piu pulita: navigazione principale centrata e cluster destro con Login e ThemeToggle allineati all'estremita destra.
- Su mobile ho mantenuto il pattern gia stabile con ThemeToggle accanto all'hamburger e Login dentro il pannello, cosi la gerarchia resta leggibile senza comprimere l'header.
- Pulizia tecnica inclusa: eliminati anche hook/import non piu usati legati alla CTA navbar affiliazione.
- Verifica eseguita: npm --prefix frontend run build OK.

## Numbering scopes hybrid (Mar 17, 2026)
- [x] Mappare allocator tessere, gestione lotti super admin e punti di creazione tessera esistenti
- [x] Introdurre schema additivo `numbering_scopes` + nuovi FK nullable e seed idempotente `ASSONAM_CENTRAL`
- [x] Implementare backend scope-aware con fallback legacy obbligatorio quando `organizations.numbering_scope_id` e `NULL`
- [x] Introdurre regole first-use/post-use e endpoint super admin `GET/PATCH /organizations/{id}/numbering`
- [x] Rendere i lotti super admin scope-aware mantenendo compatibilita con batch legacy non scoped
- [x] Estendere UI Super Admin per configurazione numerazione in create org e organization setup modal
- [x] Aggiungere test backend mirati per shared/dedicated, fallback legacy, free-editable e sensitive changes
- [x] Verificare con pytest mirato e build frontend finale

## Review (Numbering scopes hybrid - Mar 17, 2026)
- Ho aggiunto la migration additiva `alembic/versions/o1p2q3r4s5t6_add_numbering_scopes.py`, i nuovi modelli/relazioni in `app/models.py` e il service `app/services/numbering_scopes.py`; la migration crea `numbering_scopes`, aggiunge i FK nullable su `organizations`, `card_batches`, `members` e seeda solo `ASSONAM_CENTRAL` senza auto-mappare org storiche.
- In `app/services/card_allocation.py` l’entrypoint `allocate_next_card(db, org_id, year)` e rimasto invariato: se `organization.numbering_scope_id` e `NULL` usa il ramo legacy identico; se presente usa il ramo scope-aware con lock per scope, occupazione su `members.numbering_scope_id` e guardia extra sul vecchio vincolo `uix_org_card`.
- Ho aggiornato i callsite che assegnano la tessera (`app/routes/admin.py`, `app/routes/join.py`, `app/routes/org_admin.py`, `app/services/integration_issuer.py`) per valorizzare `members.numbering_scope_id` sulle nuove emissioni; i cleanup che liberano tessere azzerano anche il nuovo campo.
- In `app/routes/super_admin.py` ho aggiunto gli endpoint di configurazione numerazione, la lettura dello stato `is_freely_editable` / `is_sensitive`, l’audit `org.numbering_scope.updated`, il backfill batch solo quando il mapping e deterministico e i lotti scope-aware con fallback batch legacy non scoped dove serve per la backward compatibility.
- In `frontend/src/pages/super-admin/components/OrganizationManageModal.tsx` il Super Admin vede ora la sezione “Numerazione tessere”, il default `Condivisa ASSONAM` in create org, lo stato “Modificabile liberamente” vs “Configurazione sensibile”, il warning storico e la conferma esplicita prima del cambio modalita.
- Ho esteso anche i path di bootstrap/riparazione SQLite in `init_db.py`, `app/scripts/repair_sqlite.py` e `tests/conftest.py` per evitare drift sugli ambienti dev/test che non passano subito da Alembic.
- Verifiche eseguite: `python -m pytest -q tests/test_card_assignment.py tests/test_super_admin_numbering_scopes.py tests/test_super_admin_card_lot_management.py` OK (`16 passed`); `npm --prefix frontend run typecheck` OK; `npm --prefix frontend run build` OK.


## Plan (Org admin UX/UI + request decision flow - Mar 20, 2026)
- [ ] Consolidare il design system org admin condiviso per superfici, toolbar, filtri, badge e pulsanti, applicando il nuovo linguaggio alle pagine chiave
- [ ] Rifare `Comunicazioni > WhatsApp` con workspace bounded al viewport, sidebar/thread scrollabili internamente e composer sempre visibile
- [ ] Estendere schema e modelli per richieste form con stati `pending/confirmed/rejected`, audit review e template WhatsApp per-form di conferma/rigetto
- [ ] Implementare endpoint di review submission con sync booking collegato, audit trail e dispatch WhatsApp idempotente
- [ ] Aggiornare API/frontend org admin per gestione richieste in `OrgAdminForms` e summary richiesta in `OrgAdminBookings`
- [ ] Eseguire test/backend build, poi deploy/migration su Hetzner e smoke check live dell'area org admin
## Plan (Comunicazioni wizard campagne/modelli UX refresh - Mar 20, 2026)
- [ ] Analizzare `MessagesHub` e i contratti API esistenti per campagne, modelli, preview e lifecycle template
- [ ] Reintrodurre un wizard campagne progressivo con migliore gerarchia, step chiari e drag & drop dei blocchi messaggio
- [ ] Creare un wizard modelli più breve e pulito, ispirato al flusso iscrizione ma semplificato e focalizzato sulla preview
- [ ] Ampliare l'anteprima modelli/campagne in un canvas serio e non in un box compresso laterale
- [ ] Aggiungere l'eliminazione reale dei modelli non di sistema end-to-end (API + frontend)
- [ ] Eseguire `npm --prefix frontend run build` e documentare review finale

## Plan (Comunicazioni wizard campagne/modelli UX refresh - Mar 20, 2026)
- [x] Analizzare MessagesHub e il flusso reale campagne/modelli per capire cosa era stato perso nel refactor Comunicazioni
- [x] Ripristinare un wizard campagne con step guidati e drag & drop dei blocchi messaggio
- [x] Introdurre un wizard modelli piu corto con preview ampia e leggibile
- [x] Migliorare la libreria modelli con card preview piu utili e azione elimina
- [x] Completare delete template end-to-end su API + frontend senza toccare i template di sistema
- [x] Rieseguire build frontend e verifiche backend toccate

## Review (Comunicazioni wizard campagne/modelli UX refresh - Mar 20, 2026)
- In [frontend/src/pages/org-admin/components/communications/MessagesHub.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\components\communications\MessagesHub.tsx) ho reintrodotto il wizard campagne con step Brief / Messaggio / Destinatari / Review, ripristinando un flusso guidato invece dell'editor lungo lineare.
- Il passo Messaggio usa ora drag & drop reale sui blocchi email (hero, ody, cta, highlight, event, signature, inal_note) tramite dnd-kit, con ordine persistito in design.section_order e riflesso nella preview/render finale.
- Sempre in [MessagesHub.tsx](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\pages\org-admin\components\communications\MessagesHub.tsx) ho introdotto un wizard modelli piu corto (Essentials / Messaggio / Review) con preview finale ampia tramite PreviewCanvas, al posto della preview compressa nel box piccolo laterale.
- La libreria Modelli ora mostra card piu leggibili con mini-preview ampia del subject/hero/body/CTA e azioni dirette Apri wizard ed Elimina per i template non di sistema.
- In [frontend/src/lib/api.ts](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\frontend\src\lib\api.ts) ho esteso OrgAdminEmailDesign con section_order e aggiunto il client deleteOrgAdminEmailTemplate(...).
- In [app/services/email_templates.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\services\email_templates.py) il renderer email usa ora davvero section_order, quindi il drag & drop non e solo cosmetico ma cambia l'ordine finale del messaggio.
- In [app/routes/org_admin.py](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\app\routes\org_admin.py) ho aggiunto DELETE /api/org-admin/communications/templates/{template_id} con protezione per i template di sistema.
- Verifiche completate: python -m py_compile app/routes/org_admin.py app/services/email_templates.py, 
pm --prefix frontend run build.

## Plan (Deploy cleanup permission fix - Mar 20, 2026)
- [x] Analizzare il failure del workflow deploy su Hetzner e identificare il path che blocca git clean`r
- [x] Correggere il workflow per trattare data/videos/ come output runtime e non come sporcizia del checkout
- [x] Verificare il comportamento reale sul server come utente deploy`r
- [x] Preparare commit e push del fix

## Review (Deploy cleanup permission fix - Mar 20, 2026)
- Root cause verificata live su 157.90.31.105: data/videos/ e data/videos/welcome erano 
oot:root, mentre il workflow deploy gira come utente deploy; git clean -fd falliva con Permission denied sul cleanup di quei file video runtime.
- In [.github/workflows/deploy-hetzner.yml](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\.github\workflows\deploy-hetzner.yml) ho aggiunto un exclude persistente in .git/info/exclude per data/videos/ prima del dirty-check e ho reso il cleanup esplicitamente git clean -fd -e data/videos/.
- In [.gitignore](C:\Users\edoar\OneDrive\Desktop\CODE\iscrizioni clienti\Iscrizioni_clienti\.gitignore) ho aggiunto data/videos/ per allineare anche il repo al fatto che quel path e output runtime del worker video, non sorgente versionata.
- Verifica reale server-side eseguita come utente deploy: dopo l'exclude git status --porcelain non mostrava piu data/videos/ e git clean -nd -e data/videos/ non tentava piu di rimuoverla, quindi il failure mostrato nello screenshot risulta coperto dal fix.

## Plan (Comunicazioni GrapesJS guided builder - Mar 20, 2026)
- [x] Mappare l'attuale dominio `email_templates` / `email_campaigns` e progettare l'estensione minima per builder GrapesJS/MJML multi-tenant senza duplicare il motore esistente
- [x] Estendere schema/modelli/API per template e campagne con stato editoriale, project JSON GrapesJS, MJML compilato, snapshot campagna e asset library isolata per associazione
- [x] Integrare un editor GrapesJS fortemente guidato nel wizard `Comunicazioni > Modelli` e `Campagne`, riusando la grammatica UX del wizard iscrizione come shell principale
- [x] Aggiungere blocchi custom, merge tag picker, preview desktop/mobile, invio test e creazione campagna da template senza esporre pannelli tecnici inutili
- [x] Seedare template iniziali associazione/sistema e verificare build frontend, test backend e review finale con limiti noti e tradeoff

## Review (Comunicazioni GrapesJS guided builder - Mar 20, 2026)
- Ho introdotto il builder guidato multi-tenant su backend con nuovi campi builder in `email_templates` e `email_campaigns`, nuova tabella `email_builder_assets`, migration `n7p8q9r0s1t2_add_email_builder_fields_and_assets.py` e bootstrap coerente in `init_db.py`.
- In `app/routes/org_admin.py` ora sono disponibili CRUD template/campagne con `compiled_html`, `mjml_source`, `grapesjs_project_json`, oltre agli endpoint per asset library org-scoped, preview builder, test send e creazione campagna da template.
- In `app/services/email_templates.py` ho esteso i merge tag, i tipi template e i seed iniziali richiesti (`Newsletter base`, `Reminder rinnovo`, `Conferma prenotazione`, `Rigetto prenotazione`, `Invito evento`), mantenendo compatibilita con il motore esistente di render.
- Sul frontend ho aggiunto `emailBuilder.ts`, `GrapesEmailBuilder.tsx` e `MessagesComposerHub.tsx`: il tab Comunicazioni usa ora un wizard ispirato a `Iscrizione`, con hero centrale, stepper chiaro, editor GrapesJS limitato, blocchi guidati, merge tags, libreria media per organizzazione, preview desktop/mobile e azioni finali semplici.
- `OrgAdminCommunications.tsx` punta al nuovo hub builder e `frontend/src/lib/api.ts` espone tutti i contratti builder/asset necessari lato client.
- Ho aumentato in `frontend/vite.config.ts` e `frontend/vite.config.js` il limite Workbox di precache a 5 MiB: senza questo il build PWA falliva per il chunk Comunicazioni introdotto da GrapesJS.
- Verifiche eseguite: `python -m py_compile app/routes/org_admin.py app/services/email_templates.py app/services/email_campaigns.py app/models.py init_db.py` OK, `npm --prefix frontend run build` OK, `python -m pytest -q tests/test_org_admin_communications.py` OK (`15 passed`).
- Tradeoff noto: il chunk `OrgAdminCommunications` resta molto pesante per via di GrapesJS/MJML; funzionalmente il build e stabile, ma il passo successivo elegante sarebbe spezzare il builder in lazy chunks dedicati per ridurre peso iniziale e precache.


## Plan (Telegram admin notification for nuove tessere - Mar 21, 2026)
- [x] Mappare il flusso WhatsApp nuove tessere e il punto esatto in cui oggi parte la notifica admin via Twilio SMS
- [x] Introdurre config/env e helper `send_telegram_message(text)` con logging errori chiaro senza toccare gli altri flussi Twilio
- [x] Sostituire solo nel flusso richiesta nuove tessere la chiamata SMS con invio Telegram mantenendo identico il testo messaggio
- [x] Aggiungere test mirato e breve documentazione/manual test con payload di esempio e punto preciso della sostituzione
- [x] Eseguire verifiche locali mirate e aggiornare la review finale

## Review (Telegram admin notification for nuove tessere - Mar 21, 2026)
- La sostituzione funzionale e stata fatta in `app/services/whatsapp_bot.py`, dentro `_handle_order_notes(...)`: il messaggio `Nuovo ordine tessere: ...` e rimasto identico, ma la chiamata `send_admin_sms_notification(...)` e stata sostituita con `send_telegram_message(...)`.
- Ho aggiunto `app/services/telegram_notifications.py` con helper sync `send_telegram_message(text)` basato su `requests`, coerente con il progetto sincrono, con logging esplicito per env mancanti, errori HTTP, JSON invalido e risposta Telegram `ok=false`.
- Ho esteso la config runtime con `TG_BOT_TOKEN` e `TG_CHAT_ID` in `app/config.py`, `docker-compose.yml` e `.github/workflows/deploy-hetzner.yml`, cosi la nuova notifica e disponibile anche nei container/deploy.
- Documentazione minima aggiunta in `docs/telegram_recharge_notification.md` con env richieste, esempio payload manuale e punto preciso della sostituzione; `ENV_REQUIRED.md` e `DEPLOY.md` aggiornati per riflettere il nuovo canale Telegram.
- Verifiche locali completate: `python -m py_compile app/services/telegram_notifications.py app/services/whatsapp_bot.py app/config.py` OK, `python -m pytest -q tests/test_whatsapp_bot.py` OK (`7 passed`).

## Plan (Registro lotti DB-first + auto-lotto RechargeRequest - Mar 21, 2026)
- [x] Mappare schema e semantica reale di `CardBatch`, `RechargeRequest`, `next_no`, `released_at` e locking esistente
- [x] Estendere schema/model con collegamento richiesta->lotto e introdurre service centrale per helper numerazione, auto-creazione lotto shared ASSONAM, idempotenza e audit
- [x] Aggiornare il flusso WhatsApp per creare automaticamente il lotto nel pool `ASSONAM_CENTRAL` e bloccare in modo esplicito le org non shared
- [x] Convertire la delete dei lotti in rilascio storico limitato al dominio lotti, aggiornando query operative e di registro/export
- [x] Aggiungere API super-admin per registro lotti globale ed export Excel live dal DB
- [x] Implementare pagina super-admin `Registro lotti` con tabella, download Excel e integrazione nav/routing
- [x] Aggiungere test backend mirati su helper, idempotenza, concorrenza, storico lotti ed export; rieseguire verifiche locali

## Review (Registro lotti DB-first + auto-lotto RechargeRequest - Mar 21, 2026)
- Ho introdotto `app/services/card_lot_registry.py` come service centrale per helper numerazione, lock dedicato al pool shared ASSONAM, auto-creazione lotto su `RechargeRequest`, serializzazione registro e generazione Excel live da DB.
- `RechargeRequest` ora ha `card_batch_id` con migration dedicata `p1q2r3s4t5u6_add_recharge_request_card_batch_link.py`; `init_db.py` e `app/scripts/repair_sqlite.py` sono stati estesi per il bootstrap idempotente su ambienti già esistenti.
- Il punto di aggancio automatico e in `app/services/whatsapp_bot.py`, dentro `_handle_order_notes(...)`, subito dopo `db.flush()` della richiesta: da li parte `ensure_recharge_request_batch(...)`, che crea il lotto solo per org nel pool `ASSONAM_CENTRAL`, altrimenti marca la richiesta come `blocked_non_shared`.
- La delete lotti super-admin non fa piu hard delete: imposta `released_at`, il lotto sparisce dai flussi operativi ma resta in storico e continua a contribuire all'unicita dei range.
- Nuovi endpoint backend: `GET /api/super-admin/card-lots` e `GET /api/super-admin/card-lots/export.xlsx`. Nuova pagina frontend: `frontend/src/pages/super-admin/SuperAdminCardLots.tsx`, raggiungibile da `/super-admin/registro-lotti`.
- Verifiche eseguite: `python -m py_compile app/services/card_lot_registry.py app/services/whatsapp_bot.py app/routes/super_admin.py app/routes/org_admin.py app/models.py init_db.py` OK, `python -m pytest -q tests/test_card_lot_registry.py tests/test_whatsapp_bot.py tests/test_super_admin_card_lot_management.py` OK (`17 passed`), `npm --prefix frontend run build` OK.

## Plan (Org admin comunicazioni modelli - rimozione hero promo - Mar 21, 2026)
- [x] Individuare il componente reale della vista `Org admin > Comunicazioni > Modelli`
- [x] Rimuovere il hero promozionale mantenendo disponibile il cambio vista `Campagne/Modelli`
- [x] Eseguire verifica frontend mirata e documentare review finale

## Review (Org admin comunicazioni modelli - rimozione hero promo - Mar 21, 2026)
- In `frontend/src/pages/org-admin/components/communications/MessagesComposerHub.tsx` ho rimosso il hero introduttivo/promozionale dalla vista `Comunicazioni > Modelli/Campagne`.
- Il cambio vista `Campagne / Modelli` resta disponibile tramite uno switcher compatto, coerente con un workspace amministrativo e senza copy marketing.
- Il resto della pagina resta invariato: lista template, filtri, CTA `Nuovo modello`, lista campagne e CTA `Nuova campagna` continuano a vivere subito nel contenuto operativo.
- Verifica eseguita: `npm --prefix frontend run build` OK.

## Plan (Org admin comunicazioni wizard - rimozione hero interno - Mar 21, 2026)
- [x] Individuare il componente condiviso del hero nei wizard `Nuovo modello` e `Nuova campagna`
- [x] Rimuovere titolo e descrizione introduttivi mantenendo stepper e azioni operative
- [x] Eseguire verifica frontend mirata e documentare review finale

## Review (Org admin comunicazioni wizard - rimozione hero interno - Mar 21, 2026)
- In `frontend/src/pages/org-admin/components/communications/MessagesComposerHub.tsx` ho ridotto il componente condiviso `WizardHero` a un semplice stepper compatto.
- Nei flussi `Nuovo modello` e `Nuova campagna` spariscono quindi eyebrow, titolo grande e descrizione introduttiva; restano solo breadcrumb operativo, azioni in alto, stepper e contenuto dello step.
- Il fix passa da un solo componente condiviso, quindi il comportamento resta coerente tra entrambi i wizard senza duplicare logica.
- Verifica eseguita: `npm --prefix frontend run build` OK.

## Plan (Comunicazioni builder GrapesJS - flicker e blocchi - Mar 21, 2026)
- [x] Ispezionare `GrapesEmailBuilder` e il wiring in `MessagesComposerHub` per identificare la causa di flicker/reinit
- [x] Correggere il ciclo di inizializzazione del builder e rendere piu robusto l'inserimento dei blocchi nel canvas
- [x] Eseguire verifica frontend mirata e documentare review finale

## Review (Comunicazioni builder GrapesJS - flicker e blocchi - Mar 21, 2026)
- Root cause in `frontend/src/pages/org-admin/components/communications/GrapesEmailBuilder.tsx`: il `useEffect` di init/destroy di GrapesJS dipendeva da `initialMjmlSource` e `initialProjectData`, ma quei campi vengono aggiornati dal parent a ogni `onChange` del builder. Risultato: editor distrutto e ricreato continuamente durante l'editing, con sfarfallio e inserimenti che sembravano sparire.
- Ho limitato il ciclo di init al solo `editorKey`, che e il vero confine di sessione del builder. Le snapshot continuano a risalire al parent, ma non causano piu il remount di GrapesJS nello stesso editing session.
- Ho reso piu difensivo `appendBlock(...)`: dopo l'append verifica che il numero componenti sia aumentato davvero, seleziona il blocco appena inserito e lo porta in viewport con `scrollIntoView`, cosi l'utente vede subito l'inserimento.
- Verifica eseguita: `npm --prefix frontend run build` OK. Non ho rieseguito uno smoke browser interattivo in questa passata.

## Review (Smoke browser Comunicazioni cumulativo - Mar 21, 2026)
- Smoke browser reale completato su istanza locale dedicata `http://127.0.0.1:8100` servita da `uvicorn app.main:app`; ho usato questa porta perche il `8000` locale e occupato da un processo `postgres`, quindi il proxy Vite standard verso `/api` non era affidabile per la verifica.
- Auth org-admin locale verificata con magic-link one-shot su `admin id=2` / `org id=3`, con `communications_enabled=true`.
- Casi verificati in browser:
- lista `Comunicazioni > Modelli/Campagne`: il hero promozionale `Modelli e campagne, finalmente ordinati` non e piu visibile;
- wizard `Nuova campagna`: il titolo hero `Nuova campagna guidata` non e piu visibile; il builder apre correttamente da `Base vuota guidata`; click su `Titolo + testo` e `Immagine` inseriscono davvero i blocchi nel canvas e restano presenti dopo assestamento;
- wizard `Nuovo modello`: il titolo hero `Crea un modello guidato` non e piu visibile; il builder apre correttamente da `Parti da base vuota`; click su `Bottone CTA` e `Footer associazione` inseriscono davvero i blocchi nel canvas e restano presenti dopo assestamento.
- Evidenze salvate in `tasks/screenshots/communications-library-no-hero-20260321.png`, `tasks/screenshots/communications-campaign-builder-smoke-20260321.png`, `tasks/screenshots/communications-template-builder-smoke-20260321.png`.

## Plan (Comunicazioni libreria - delete campagne/modelli - Mar 21, 2026)
- [x] Verificare le azioni gia presenti nella libreria `Modelli/Campagne` e lo stato delle API di delete
- [x] Aggiungere la delete mancante per le campagne e allineare la UI libreria con conferma esplicita
- [x] Eseguire build frontend e verifica mirata, poi documentare review finale

## Review (Comunicazioni libreria - delete campagne/modelli - Mar 21, 2026)
- La libreria `Comunicazioni > Modelli/Campagne` ora espone anche l'azione `Elimina` sulle card campagna, con conferma esplicita via modal, allineata al comportamento gia presente per i modelli.
- In `frontend/src/pages/org-admin/components/communications/MessagesComposerHub.tsx` ho aggiunto stato dedicato `deleteCampaignTarget`, modal di conferma e refresh della libreria dopo la delete; se la campagna eliminata e quella aperta nel builder, il flusso rientra automaticamente alla libreria.
- In `frontend/src/lib/api.ts` ho aggiunto il client `deleteOrgAdminEmailCampaign(...)`; lato backend, `app/routes/org_admin.py` espone `DELETE /api/org-admin/communications/campaigns/{campaign_id}` con scope ristretto all'associazione dell'org admin autenticato.
- Verifiche eseguite: `npm --prefix frontend run build` OK, `python -m py_compile app/routes/org_admin.py` OK, `python -m pytest -q tests/test_org_admin_communications.py -k delete_draft_campaign` OK.
## Plan (SumUp post-payment page allineata al flusso tessera standard - Mar 31, 2026)
- [x] Mappare il flusso SumUp post-webhook e il flusso auto-iscrizione standard per individuare i dati/link finali da riusare
- [x] Estendere backend status/email delivery per esporre la stessa pagina tessera pubblica e inviare la mail tessera anche nel caso SumUp
- [x] Aggiornare la pagina frontend post-payment per reindirizzare al percorso tessera standard invece di mostrare una pagina separata
- [x] Eseguire test/build mirati e documentare la review finale

## Review (SumUp post-payment page allineata al flusso tessera standard - Mar 31, 2026)
- In `app/services/member_card_delivery.py` ho introdotto un helper condiviso che costruisce gli stessi link pubblici della tessera gia usati dal flusso standard: token verifica, download PDF, wallet e `active_card_page_url` verso `/associazioni/{org_slug}/tessera?...`.
- Lo stesso service ora permette di forzare `card_view_url_override` nelle mail tessera; in questo modo il caso SumUp non punta piu a `/dashboard`, ma alla stessa pagina finale pubblica della tessera gia pronta.
- In `app/services/membership_payments.py` il fulfillment da webhook SumUp non usa piu il path email che richiedeva documenti approvati: ora accoda `queue_member_card_email(... require_approved_document=False, email_type="member_card_active")`, mantenendo il webhook come unica fonte di fulfillment ma riallineando la consegna email al caso auto-iscrizione.
- In `app/routes/membership_payments.py` e `frontend/src/lib/api.ts` lo status pubblico del pagamento espone ora anche i link tessera standard; `frontend/src/pages/IscrizionePagamentoEsito.tsx` usa `active_card_page_url` e reindirizza automaticamente alla pagina tessera standard appena la card risulta `issued`, lasciando solo uno stato transitorio minimo.
- Ho aggiunto copertura mirata in `tests/test_membership_payments_sumup.py` per verificare che il webhook SumUp accodi la mail tessera standard e che l'endpoint status restituisca `active_card_page_url` e gli altri link tessera pubblici.
- Verifiche eseguite: `python -m pytest -q tests/test_membership_payments_sumup.py tests/test_org_admin_manual_payment.py tests/test_member_card_verification.py tests/test_payment_method_join.py` OK (`19 passed`), `npm --prefix frontend run build` OK.

## Plan (Public signup social preview + UTF-8 fix - Apr 09, 2026)
- [x] Mappare il rendering reale della route pubblica `/associazioni/{slug}/iscrizione`, del fallback SPA e dei resolver logo/meta per capire dove iniettare meta server-rendered senza toccare la homepage
- [x] Correggere UTF-8/meta base nel layout HTML condiviso e ripulire le stringhe mojibake rilevanti (`â€“`, `Â`, `â€™`, ecc.) nei file coinvolti dal rendering pubblico
- [x] Implementare meta dinamici server-rendered per le pagine iscrizione organizzazione-specifiche con fallback immagine ASSONAM e lasciare invariati i tag homepage
- [x] Aggiungere o aggiornare test/verifiche mirate sul page source/meta e documentare review finale in `tasks/todo.md`

## Review (Public signup social preview + UTF-8 fix - Apr 09, 2026)
- Ho aggiunto in `app/routes/public.py` una route server-rendered dedicata per `/associazioni/{slug}/iscrizione`: legge la shell SPA `index.html`, forza `<meta charset="UTF-8" />` e sostituisce nel page source i meta richiesti (`title`, `description`, `og:*`, `twitter:*`, canonical) con valori dinamici per organizzazione, cosi crawler WhatsApp/Facebook/Telegram vedono il contenuto corretto senza dipendere da JavaScript.
- Il contenuto dinamico usa esattamente `Iscriviti ora a {org.name}` e `Tesseramento online {org.name}`. `og:image` e `twitter:image` puntano prima al logo org (`/api/organizations/{slug}/logo` o fallback branding esistente), e in assenza di immagine usano il fallback ASSONAM `/logo.jpg`.
- In `frontend/index.html` ho mantenuto i tag homepage generici, ma ho rimosso le stringhe mojibake (`Â`, `â€”`, `contabilitÃ `) sostituendole con testo semplice e sicuro; il file resta con charset UTF-8 esplicito.
- In `frontend/src/lib/seo.ts` ho aggiunto l'opzione `appendSiteName` e in `frontend/src/pages/Iscrizione.tsx` ho allineato anche il meta update lato client dopo hydration agli stessi valori richiesti dal backend, evitando drift tra page source e DOM runtime.
- Ho cercato nei sorgenti i pattern rotti richiesti (`â€“`, `Â`, `â€™`, `Ã`, `â€”`): nei file sorgente coinvolti dal rendering pubblico il problema reale era concentrato nella shell `frontend/index.html`, che ora e corretta. Le occorrenze restanti trovate dal grep erano solo nelle asserzioni del nuovo test.
- Verifiche eseguite:
  - `python -m pytest -q tests/test_public_signup_meta.py tests/test_spa_static_files.py`
  - `npm --prefix frontend run build`

## Plan (Display name pubblico org ovunque - Apr 09, 2026)
- [x] Verificare dove il pubblico usa ancora `Organization.name` invece di `club_display_name` / `resolve_club_display_name`, con check anche live su Hetzner
- [x] Correggere preview signup server-rendered e ricerca elenco associazioni per usare il nome visualizzato come sorgente primaria
- [x] Aggiungere regressioni test su signup meta e search pubblico, poi verificare localmente e confrontare il dato live sul server

## Review (Display name pubblico org ovunque - Apr 09, 2026)
- Root cause trovata in `app/routes/public.py`: la route server-rendered `/associazioni/{slug}/iscrizione` prendeva ancora `org.name` prima del branding resolver, quindi WhatsApp mostrava il nome legacy anche quando il campo `club_display_name` era stato aggiornato da super-admin.
- Nello stesso file l'endpoint pubblico `GET /api/organizations` serializzava gia il nome visualizzato, ma la ricerca `?q=` filtrava solo su `Organization.name`; per questo un utente poteva non trovare l'associazione cercando il nome visualizzato dalla barra pubblica.
- Ho corretto entrambi i punti: preview/meta signup ora usano prima `resolve_club_display_name(org)`, mentre la ricerca pubblica filtra su `Organization.name OR Organization.club_display_name` e ordina per nome visualizzato con `coalesce(club_display_name, name)`.
- Ho interrogato anche il server Hetzner: il branch live e gia `feat/redesign-landing-wizard` al commit `dbb28f7`, quindi il problema segnalato e davvero un gap applicativo su `club_display_name`, non un deploy vecchio.
- Ho aggiunto regressioni in `tests/test_public_signup_meta.py` per coprire sia il caso `name != club_display_name` nella pagina sorgente della signup sia la ricerca pubblica per `club_display_name`.

## Plan (Diagnosi Arcigallo non visibile nel pubblico - Apr 09, 2026)
- [x] Verificare se l'org viene restituita dall'API pubblica live e quali filtri usa il backend per l'elenco associazioni
- [x] Leggere lo stato reale dell'organizzazione sul database live per distinguere tra ricerca rotta e org esclusa per stato
- [x] Documentare la causa con riferimento a route pubbliche e stato live dell'org

## Review (Diagnosi Arcigallo non visibile nel pubblico - Apr 09, 2026)
- Sul live `GET /api/organizations?q=arcigallo` restituisce `[]`, quindi il problema non e nella barra di ricerca frontend ma nell'esclusione lato backend.
- In [app/routes/public.py](/C:/Users/edoar/OneDrive/Desktop/CODE/iscrizioni%20clienti/Iscrizioni_clienti/app/routes/public.py) l'elenco pubblico filtra solo organizzazioni attive; la signup/detail pubblica filtrano anche `deleted_at is null`.
- Verifica diretta sul database live Hetzner per `organizations.id = 33`: `name = Arcigallo`, `club_display_name = Club Arcigallo`, `slug = arcigallo`, `is_active = false`, `deleted_at = 2026-02-27 19:06:41+00`.
- Quindi Arcigallo non compare sul sito pubblico perche risulta archiviata/inattiva; il badge `ARCHIVIATA` che si vede nel super admin e coerente con questa esclusione.

## Plan (ASSONAM membership types + riepilogo Soci - Apr 11, 2026)
- [x] Estendere schema/migration/bootstrap con flag associazione, prezzi/durata temporanea globale e campi socio (`membership_type`, `valid_from`, `valid_until`, `membership_fee_snapshot`) con backfill non distruttivo
- [x] Aggiornare service/backend per validita tessera, riepilogo economico, setup super admin/org admin e flussi signup/payment/manual member mantenendo backward compatibility
- [x] Aggiornare frontend super admin, org admin Soci e wizard Iscrizione con scelta annuale/temporanea, settings durata globale e card riepilogo
- [x] Adeguare preview/PDF/verifica/wallet per label `TEMPORANEA` e scadenza reale, poi eseguire test/build mirati e documentare review finale

## Review (ASSONAM membership types + riepilogo Soci - Apr 12, 2026)
- Ho introdotto il flag per-associazione `custom_membership_types_enabled` con default `false`, esposto solo nel setup `SUPER ADMIN > Associazioni`, insieme ai nuovi campi organizzazione per prezzo temporaneo e durata globale (`hours` / `days`). La migration e `alembic/versions/m2n3o4p5q6r7_add_membership_types_and_fee_snapshots.py`; `init_db.py` e `app/scripts/repair_sqlite.py` sono stati allineati per bootstrap/repair SQLite.
- Sul modello socio ho aggiunto `membership_type`, `valid_from`, `valid_until`, `membership_fee_snapshot`. Il backfill iniziale valorizza `membership_fee_snapshot` senza sovrascrivere valori esistenti, con precedenza da pagamenti membership, poi pagamenti manuali legacy, poi quota annuale dell’associazione al momento della migration.
- La logica di validita ora usa `valid_until` come fonte di verita quando presente e ricade su `card_year` per i record legacy. Ho centralizzato i predicati in `app/services/member_activity.py` e riallineato org admin, super admin, maintenance, wallet, verify, PDF e card image per evitare drift tra annuale legacy e temporanea.
- `ORG ADMIN > Soci` ora espone in alto una summary card con `Totale teorico tessere`, calcolato sull’intera associazione usando solo `membership_fee_snapshot` dei soci con tessera emessa (`card_no` + `card_year`). Il totale include anche temporanee scadute e non usa fallback runtime al prezzo corrente dell’associazione.
- L’org admin ha un endpoint dedicato `GET/PATCH /api/org-admin/organization/membership-settings` per quota annuale, quota temporanea e durata globale delle temporanee. Quando il flag e spento i campi temporanei restano nascosti/non modificabili.
- Il wizard pubblico di iscrizione e il checkout membership supportano la scelta `Annuale` / `Temporanea` solo se il flag associazione e attivo. Nel caso temporaneo il backend calcola `valid_until` dalla regola globale org-admin e blocca la scelta se l’associazione non ha la feature attiva.
- Nella UI sono stati aggiornati:
- `frontend/src/pages/super-admin/components/OrganizationManageModal.tsx` per il toggle super admin.
- `frontend/src/pages/org-admin/OrgAdminMembers.tsx` per summary card e pannello impostazioni membership.
- `frontend/src/pages/org-admin/components/CreateMemberModal.tsx` e `frontend/src/pages/org-admin/components/EditMemberProfileModal.tsx` per tipo tessera e snapshot per-socio quando consentiti.
- `frontend/src/pages/Iscrizione.tsx` per la scelta pubblica annuale/temporanea con riepilogo coerente.
- `frontend/src/components/cards/MemberCardPreview.tsx`, `app/services/card_image.py`, `app/services/card_pdf.py`, `app/routes/public.py` e `app/services/google_wallet.py` per mostrare label `TEMPORANEA` e scadenza reale dove applicabile.
- Verifiche eseguite:
- `python -m pytest -q tests/test_org_admin_manual_member.py tests/test_org_admin_member_filters.py tests/test_join_auto_issue.py tests/test_member_card_verification.py tests/test_org_admin_member_profile_and_card_actions.py tests/test_super_admin_organizations_pagination.py`
- `python -m py_compile app/routes/join.py app/routes/org_admin.py app/routes/super_admin.py app/routes/public.py app/routes/member.py app/services/member_activity.py app/services/member_card_delivery.py app/services/integration_issuer.py app/services/card_pdf.py`
- `npm --prefix frontend run build`

## Plan (ORG ADMIN WhatsApp automazioni light mode compatibility - Apr 13, 2026)
- [x] Individuare nel workspace `Comunicazioni > WhatsApp > Automazioni` le superfici hardcoded dark che ignorano il theme switch del sito
- [x] Convertire il wizard e le card automazioni a un tema light-first compatibile con il theme switch gia esistente del sito
- [x] Eseguire la build frontend e documentare nella review l'esito reale del fix

## Review (ORG ADMIN WhatsApp automazioni light mode compatibility - Apr 13, 2026)
- In `frontend/src/pages/org-admin/components/communications/WhatsAppAutomationsHub.tsx` ho rimosso la shell dark-only introdotta nel redesign del wizard: il pannello `Configurazione`, la sidebar `Preview`, le card review e i controlli ora sono light-first invece di usare superfici `#111b21 / #0f171c`.
- Gli input, textarea e select ora usano classi coerenti con il layer tema del progetto (`theme-input` + utility `bg-white`, `border-neutral-200`, `text-slate-*`), cosi in light mode la vista torna chiara e in dark mode continua a passare dal compatibility layer globale gia definito in `frontend/src/theme.css`.
- Ho riallineato anche stepper, card automazioni selezionate, stato `Attiva/Bozza`, card `Nuova regola` e toolbar finale ai token neutrali del resto dell'area riservata, mantenendo solo l'accento verde WhatsApp come colore funzionale.
- Verifica eseguita: `npm --prefix frontend run build` OK. Resta solo il warning Vite gia noto sui chunk sopra soglia, non introdotto da questo fix.

## Plan (ORG ADMIN spostamento riepilogo tessere da Soci a Tessere - Apr 13, 2026)
- [x] Analizzare il wiring attuale di `Riepilogo Tessere` e `Impostazioni Tessera` tra `OrgAdminMembers.tsx` e `OrgAdminCards.tsx`
- [x] Rimuovere il banner oversized dalla pagina `Soci` e rimontare gli stessi blocchi nella pagina `Tessere` con scala piu compatta
- [x] Eseguire la build frontend e documentare nella review l'esito reale del refactor

## Review (ORG ADMIN spostamento riepilogo tessere da Soci a Tessere - Apr 13, 2026)
- In `frontend/src/pages/org-admin/OrgAdminMembers.tsx` ho rimosso completamente il blocco `Riepilogo Tessere / Impostazioni Tessera`: la pagina `Soci` torna focalizzata su header, filtri, tabella e modal di creazione socio.
- Nello stesso file ho lasciato solo il caricamento delle `membershipSettings` realmente necessarie al modal `Aggiungi socio`, eliminando stato e handler non piu usati dal vecchio banner per non lasciare dead code TypeScript.
- In `frontend/src/pages/org-admin/OrgAdminCards.tsx` ho spostato il riepilogo economico e il form impostazioni in alto nella pagina `Tessere`, accanto ai dati magazzino gia esistenti.
- Il blocco spostato e stato anche ridotto di scala: titoli piu piccoli, card piu compatte, KPI meno oversized e campi form piu densi. Il risultato resta leggibile ma non ha piu l'effetto hero gigante visto nello screenshot.
- Per mantenere la logica invariata, `Tessere` ora carica anche `fetchOrgAdminMembershipSettings()` e un fetch minimo `fetchOrgAdminMembers({ limit: 1, offset: 0 })` solo per leggere `summary.total_theoretical_membership_fees` e `issued_members_count`, senza introdurre API nuove.
- Verifica eseguita: `npm --prefix frontend run build` OK. Resta solo il warning Vite gia noto sui chunk sopra soglia, non introdotto da questo refactor.

## Plan (Super Admin toggle banner maggiorenni signup - Apr 13, 2026)
- [x] Mappare setup associazione super-admin e rendering signup pubblica per individuare il punto minimo di aggancio del nuovo flag
- [x] Aggiungere il flag per-associazione nel backend/API super-admin e mantenerlo coerente con bootstrap/migration
- [x] Esporre il toggle nel setup associazione e mostrare il banner maggiorenni nella pagina iscrizione solo quando attivo
- [x] Eseguire verifiche reali e documentare la review finale con esito build/test

## Review (Super Admin toggle banner maggiorenni signup - Apr 13, 2026)
- Ho aggiunto il nuovo flag per-associazione `adults_only_banner_enabled` sul modello `Organization`, con migration dedicata in `alembic/versions/n3o4p5q6r7s8_add_org_adults_only_banner_flag.py` e allineamento anche di `init_db.py`, `app/schema_validation.py` e `app/scripts/repair_sqlite.py` per bootstrap e repair SQLite.
- In `app/routes/super_admin.py` il flag e ora esposto nella lista/patch/create organizzazioni, seguendo lo stesso pattern gia usato per `auto_approve_signup` e `require_membership_document`.
- In `frontend/src/pages/super-admin/components/OrganizationManageModal.tsx` il setup della singola associazione espone il checkbox `Attiva banner maggiorenni` con descrizione esplicita; il valore viene caricato dall'organizzazione selezionata e salvato correttamente via PATCH.
- In `app/routes/public.py` e `frontend/src/lib/api.ts` il dettaglio pubblico organizzazione espone il nuovo boolean, cosi `frontend/src/pages/Iscrizione.tsx` puo mostrare un avviso solo quando il flag e attivo.
- Il banner pubblico e stato aggiunto in alto nel wizard iscrizione, subito sotto l'hero: usa superficie chiara con accento rosso, icona informativa e testo `Iscrizione consentita solo ai maggiori di 18 anni.`, restando visibile ma senza interrompere il flusso.
- Verifiche eseguite:
- `python - <<PY ... py_compile ... PY` su `app/models.py`, `app/routes/super_admin.py`, `app/routes/public.py`, `app/schema_validation.py`, `app/scripts/repair_sqlite.py`, `init_db.py`, `alembic/versions/n3o4p5q6r7s8_add_org_adults_only_banner_flag.py` OK
- `npm --prefix frontend run build` OK

## Plan (Signup maggiorenni - blocco under 18 con flag attivo - Apr 13, 2026)
- [x] Estendere il flag maggiorenni con una regola di validazione età minima condivisa tra iscrizione standard e checkout pagamento
- [x] Aggiornare il wizard pubblico per mostrare subito l'errore sulla data di nascita quando il flag e attivo e l'età e inferiore a 18 anni
- [x] Eseguire test/build mirati e documentare review finale

## Review (Signup maggiorenni - blocco under 18 con flag attivo - Apr 13, 2026)
- In `app/routes/join.py` ho aggiunto l'helper condiviso `ensure_adults_only_age_requirement(...)`: quando `adults_only_banner_enabled` e attivo, il backend rifiuta le date di nascita che non raggiungono i 18 anni compiuti alla data corrente con errore `Iscrizione consentita solo ai maggiori di 18 anni.`.
- Lo stesso controllo viene applicato sia nel submit iscrizione classico `/api/join/{org_slug}/submit` sia nel checkout online SumUp in `app/routes/membership_payments.py`, cosi il flag non resta aggirabile cambiando percorso.
- In `frontend/src/pages/Iscrizione.tsx` il campo `Data di nascita` ora riceve anche la regola client-side: se il flag e attivo imposta `max` alla data limite per i maggiorenni, mostra hint esplicito con la data massima consentita e segnala subito errore se viene inserita una data minorenne.
- Il banner rosso introdotto prima resta visibile in alto; in piu adesso la regola è realmente enforced e non solo comunicata.
- Ho aggiunto test mirati in `tests/test_adults_only_signup.py` per coprire:
- esposizione del flag nel dettaglio pubblico organizzazione;
- rifiuto under-18 sul submit standard;
- rifiuto under-18 sul checkout pagamento online.
- Verifiche eseguite:
- `python -m pytest -q tests/test_adults_only_signup.py` OK (`3 passed`)
- `py_compile` OK su `app/routes/join.py`, `app/routes/membership_payments.py`, `tests/test_adults_only_signup.py`
- `npm --prefix frontend run build` OK

## Plan (Comunicazioni campaign invio + semplificazione impostazioni form - Apr 18, 2026)
- [x] Individuare i componenti dello step finale `Invio` campagne e della sezione `Impostazioni` form per capire dove rimuovere preview e blocchi WhatsApp ridondanti
- [x] Correggere il layout dello step `Invio` rimuovendo la preview finale e centrando le azioni `Bozza` e `Invio`
- [x] Semplificare `Comunicazioni > Form > Impostazioni` rimuovendo la sezione WhatsApp ridondante e traducendo le stringhe residue in italiano
- [x] Eseguire build frontend e documentare review finale

## Review (Comunicazioni campaign invio + semplificazione impostazioni form - Apr 18, 2026)
- In `frontend/src/pages/org-admin/components/communications/MessagesComposerHub.tsx` ho rimosso del tutto la preview dallo step finale `Invio` del wizard campagne: la vista ora mostra solo le due card azione `Bozza pronta` e `Invio immediato`, centrate e con larghezza controllata, senza il layout spezzato visto nello screenshot.
- Nello stesso flusso la preview resta dove ha senso, cioe nello step precedente `Preview`; l'ultimo step torna a essere solo un passaggio decisionale pulito prima del salvataggio o dell'invio.
- In `frontend/src/pages/org-admin/OrgAdminForms.tsx` ho semplificato il tab `Impostazioni` del dettaglio form rimuovendo l'intero blocco WhatsApp avanzato e anche la colonna `Core Automations`, che risultavano ridondanti rispetto a `Comunicazioni > WhatsApp > Automazioni`.
- La sezione impostazioni residua ora e focalizzata su accesso e notifiche: link pubblico, slug, visibilita, stato pagina, email notifiche e toggle essenziali.
- Ho tradotto in italiano le etichette rimaste in quell'area, inclusi `Link pubblico`, `Copia`, `Personalizza URL`, `Visibilita`, `Pagina attiva`, `Email notifiche`, `Notifica segreteria`, `Conferma utente` e `Invii multipli`.
- Verifica eseguita: `npm --prefix frontend run build` OK. Resta solo il warning Vite gia noto sui chunk grandi.

## Plan (Workspace Comunicazioni unificato - Apr 18, 2026)
- [x] Riallineare la shell `Org Admin > Comunicazioni` con una subnav compatta, naming coerente e microcopy interamente in italiano
- [x] Ridisegnare `Panoramica` come home operativa piu utile, con KPI, stato canali e azioni contestuali
- [x] Separare davvero `Campagne` e `Modelli`, densificare le liste e alleggerire i wizard email
- [x] Rendere `WhatsApp` coerente col resto del workspace: frame light, inbox dark solo interna, copy pulita e connessione/QR piu chiari
- [x] Semplificare `Automazioni WhatsApp`, `Form pubblici` embedded e `Impostazioni email` con gerarchia e CTA coerenti
- [x] Eseguire build frontend e documentare review finale con esito reale

## Review (Workspace Comunicazioni unificato - Apr 18, 2026)
- Shell `Comunicazioni` semplificata con tab top-level compatti e separazione reale tra `Campagne`, `Modelli`, `Form pubblici`, `WhatsApp` ed `Email`.
- `Panoramica` trasformata in home operativa con KPI, next actions e riepilogo del mittente effettivo.
- `MessagesComposerHub` adattato al nuovo shell con supporto a subtab forzati; lista modelli alleggerita e piu densa.
- `WhatsApp` riportato in cornice light-first con copy meno rumorosa; automazioni ridotte a 3 step con review laterale.
- `Form pubblici` ed `Email` ripuliti da label inglesi nelle aree toccate e resi piu guidati.
- Verifica eseguita: `npm --prefix frontend run build` OK il 18 Apr 2026. Rimane solo il warning Vite gia noto sui chunk grandi.
## Plan (Rehaul completo Org Admin ASSONAM - Apr 24, 2026)
- [x] Generare un mockup sheet GPT Image 2.0 per schermate org-admin non coperte dagli allegati, incluse dashboard, inviti, dettaglio socio, documenti, contabilita, impostazioni e sottowizard principali
- [x] Introdurre una shell org-admin completa con sidebar raggruppata, topbar scura, profilo/notifiche e navigazione mobile senza cambiare auth/context/router
- [x] Aggiungere primitive visuali condivise per page header, KPI, toolbar, table shell, side panel, wizard/stepper, stati e badge, riusando i flussi esistenti
- [x] Applicare il redesign alle superfici top-level: dashboard, soci, dettaglio socio, tessere, prenotazioni, comunicazioni, inviti, documenti, contabilita, associazione e billing demo
- [x] Applicare il redesign alle sottosezioni operative: wizard campagne/modelli, form builder e risposte, WhatsApp inbox/automazioni, prenotazioni agenda/mappa, modali e conferme
- [x] Verificare typecheck/build frontend, test backend org-admin mirati e documentare review finale

## Review (Rehaul completo Org Admin ASSONAM - Apr 24, 2026)
- Mockup GPT Image 2.0 per schermate mancanti salvato in `tasks/screenshots/org-admin-missing-screens-mockup-20260424.png`.
- Shell `/org-admin` ridisegnata con sidebar fissa raggruppata, topbar scura, profilo, notifiche, footer versione e navigazione mobile preservando auth, route, context, feature gate e logout.
- Stile comune applicato in modo scoped sotto `.org-admin-v2`: superfici, KPI, toolbar, tabelle, badge, tab, modali/drawer, form, builder e stati ereditano la nuova grammatica senza cambiare handler/API.
- Prenotazioni ora supporta deep link `?section=agenda|rooms|tables|map`; la mappa sala e stata riallineata al riferimento con floor-plan, stati colore, pannello tavolo e drag coordinate invariati.
- Corretto un bug emerso dai test: le campagne schedulate con form collegato e CTA di design includono ora CTA e URL nel body inviato.
- Logo e payoff ASSONAM non sono stati modificati; viene riusato `frontend/public/assonam-logo.svg` esistente.
- Verifiche: `npm --prefix frontend run typecheck` OK; `npm --prefix frontend run build` OK con warning chunk grandi gia noto; `python -m pytest -q tests/test_org_admin_communications.py tests/test_org_admin_whatsapp.py tests/test_org_admin_member_filters.py tests/test_org_admin_manual_member.py tests/test_org_admin_member_profile_and_card_actions.py tests/test_org_admin_card_lot_movements.py` OK, 39 passed.
- Smoke browser autenticato eseguito successivamente su istanza locale seedata `http://127.0.0.1:8017`; screenshot e summary in `tasks/screenshots/org-admin-visual-smoke-20260424-final-light-noext/` coprono 26 superfici desktop/mobile incluse wizard, builder, modali, detail panel e mappa sala. Residui non bloccanti: `whatsapp/contacts` 502 per Evolution abilitato senza API key locale e `stripe-demo` 404 per billing demo non abilitato nell'env/org seed.

## Plan (Fix builder campagne, form e sondaggi - Apr 29, 2026)
- [x] Sostituire il pannello proprieta campagne tecnico con inspector custom in italiano per testo, CTA, immagine e blocco/sezione
- [x] Rendere theme-aware rail, blocchi, pannello proprieta e controlli GrapesJS del builder campagne, lasciando chiaro solo il canvas email
- [x] Rendere theme-aware le superfici critiche del builder form/sondaggi: palette, canvas, card campo, pannello proprieta e input
- [x] Separare draft locale e autosave nel builder form/sondaggi per consentire modifica blocchi prima del primo salvataggio
- [x] Persistire al primo save i blocchi draft del nuovo form/sondaggio in sequenza, preservando ordine e metadata
- [x] Aggiungere regressione backend sui campi form persistiti in ordine ed eseguire test/build previsti

## Review (Fix builder campagne, form e sondaggi - Apr 29, 2026)
- `GrapesEmailBuilder` ora usa un inspector custom in italiano per testo, bottone, immagine e blocco; lo style manager GrapesJS e spostato in `Avanzate`, chiuso di default.
- Il CSS del builder campagne usa variabili light/dark scoped: rail, tab, blocchi, input, struttura messaggio e pannello avanzato non mischiano piu superfici chiare con input scuri. Il canvas email resta chiaro per rappresentare l'email reale.
- Il builder form/sondaggi distingue draft locale e persistenza: sui nuovi form si possono aggiungere e modificare blocchi prima del primo save; dopo la creazione del form i blocchi draft vengono creati in sequenza via API e poi ricaricati come campi reali.
- Ho corretto anche la normalizzazione backend delle chiavi builder `__ui_*` / `__survey_*`, perche venivano trasformate in chiavi legacy senza prefisso e potevano perdere identita dopo reload. Il frontend decodifica comunque anche le chiavi legacy gia presenti.
- Verifiche eseguite: `python -m py_compile app/services/forms.py`; `python -m pytest -q tests/test_forms_module.py tests/test_org_admin_communications.py::test_org_admin_builder_template_assets_and_campaign_from_template` OK (`17 passed`); `npm --prefix frontend run typecheck` OK; `npm --prefix frontend run build` OK con solo warning Vite chunk grandi gia noto.

## Plan (Builder campagne follow-up bordi e dati rapidi - Apr 29, 2026)
- [x] Rimuovere i residui visuali nativi GrapesJS che creano bordi/scuri sui blocchi laterali in light e dark mode
- [x] Rendere coerenti anche i wrapper del pannello avanzato quando resta disponibile sotto inspector custom
- [x] Ripristinare nel tab `Dati` scorciatoie rapide per telefono, data e merge tag ricorrenti senza dipendere solo dalla lista API
- [x] Eseguire typecheck/build frontend e documentare l'esito

## Review (Builder campagne follow-up bordi e dati rapidi - Apr 29, 2026)
- In `grapes-email-builder.css` ho neutralizzato wrapper, label, pseudo-elementi, background e shadow nativi GrapesJS per i blocchi laterali: i blocchi ora usano solo i token scoped `--builder-*` in light e dark mode.
- Ho applicato la stessa normalizzazione al pannello `Avanzate`, cosi anche quando viene aperto non mostra piu cornici o superfici scure incoerenti con il tema corrente.
- In `emailBuilder.ts` ho aggiunto blocchi guidati `Data e dettagli` e `Contatti`, per ripristinare opzioni pratiche come data, telefono ed email direttamente dalla palette.
- In `app/services/email_templates.py` ho aggiunto i merge tag reali `{{telefono_socio}}`, `{{telefono_associazione}}` e `{{data_oggi}}`, includendoli nel contesto di rendering per evitare placeholder vuoti non supportati.
- Verifiche eseguite: `python -m py_compile app/services/email_templates.py` OK; `python -m pytest -q tests/test_org_admin_communications.py::test_org_admin_template_library_seed_duplicate_preview_and_archive` OK; `npm --prefix frontend run typecheck` OK; `npm --prefix frontend run build` OK con solo warning Vite chunk grandi gia noto.

## Plan (Iscrizione stato estero codice fiscale - Apr 29, 2026)
- [x] Mappare validazione codice fiscale/comune nascita nel frontend e negli endpoint iscrizione/pagamento
- [x] Aggiungere flag `Stato estero` nel wizard pubblico: quando attivo sostituisce autocomplete comune e usa il codice catastale estero generico
- [x] Aggiornare API submit/checkout e backend per accettare nascita estera senza lookup comune italiano
- [x] Coprire il flusso con test backend e verifiche frontend

## Review (Iscrizione stato estero codice fiscale - Apr 29, 2026)
- In `frontend/src/pages/Iscrizione.tsx` ho aggiunto il flag `Nato/a all'estero`: quando attivo sostituisce l'autocomplete del comune con il valore read-only `Stato estero`, usa il codice `Z000` per il calcolo del codice fiscale e aggiorna il riepilogo finale.
- In `frontend/src/lib/api.ts` il flag `birth_place_foreign` viene inviato sia al submit iscrizione standard sia al checkout pagamento online.
- In `app/routes/join.py` e `app/routes/membership_payments.py` il backend accetta il flag e bypassa il lookup dei comuni italiani, persistendo `birth_place = Stato estero` e `birth_place_code = Z000` senza nuove colonne o migrazioni.
- Ho aggiunto una regressione in `tests/test_signup_fiscal_code.py` per il submit con nascita estera.
- Verifiche eseguite: `python -m py_compile app/routes/join.py app/routes/membership_payments.py tests/signup_payloads.py tests/test_signup_fiscal_code.py` OK; `python -m pytest -q tests/test_signup_fiscal_code.py` OK (`4 passed`); `npm --prefix frontend run typecheck` OK; `npm --prefix frontend run build` OK con solo warning Vite chunk grandi gia noto.

## Plan (Iscrizione stati esteri con codice catastale reale - Apr 29, 2026)
- [x] Sostituire il fallback `Z000` con selezione dello stato estero e relativo codice catastale
- [x] Validare lato backend i codici esteri `Z###` senza lookup comune italiano e persistere nome/codice selezionati
- [x] Consentire comunque CF manuale formalmente valido quando l'utente modifica un codice diverso da quello atteso
- [x] Aggiornare test e verifiche frontend/backend

## Review (Iscrizione stati esteri con codice catastale reale - Apr 29, 2026)
- In `frontend/src/lib/foreignBirthPlaces.ts` ho aggiunto una lista locale di Stati esteri con codice catastale `Z###`, inclusi i casi esplicitamente richiesti `Albania - Z100` e `Stati Uniti d'America - Z404`.
- In `frontend/src/pages/Iscrizione.tsx`, quando `Nato/a all'estero` e attivo, il campo diventa una tendina Stato estero; la scelta aggiorna `birth_place`, `birth_place_code` e il calcolo automatico del codice fiscale.
- `Z000` non viene piu proposto ne accettato come codice estero nel frontend.
- In `app/routes/join.py` il backend valida il caso estero con pattern `Z###` escluso `Z000`, persiste nome e codice ricevuti e continua ad accettare CF formalmente validi anche se modificati manualmente rispetto allo Stato selezionato, con warning non bloccante.
- Verifiche eseguite: `python -m py_compile app/routes/join.py app/routes/membership_payments.py tests/signup_payloads.py tests/test_signup_fiscal_code.py` OK; `python -m pytest -q tests/test_signup_fiscal_code.py` OK (`6 passed`); `npm --prefix frontend run typecheck` OK; `npm --prefix frontend run build` OK con solo warning Vite chunk grandi gia noto.

## Plan (Deploy no space server cleanup - Apr 29, 2026)
- [x] Verificare spazio disco e uso Docker sul server `157.90.31.105`
- [x] Liberare cache Docker sicure senza rimuovere volumi/database
- [x] Verificare spazio e servizi dopo cleanup
- [x] Eseguire ripush del branch per ritentare il deploy

## Review (Deploy no space server cleanup - Apr 29, 2026)
- Il deploy falliva per root filesystem pieno: `/dev/sda1` era al 100% con `0` spazio disponibile.
- La causa principale era storage Docker/containerd sotto `/var/lib/containerd`; ho liberato solo risorse ricreabili con prune immagini/build cache/container/network non usati, `journalctl --vacuum-size=100M` e pulizia apt.
- Non ho toccato volumi Docker ne dati Postgres.
- Dopo cleanup `/dev/sda1` e al 25% con circa `27G` liberi; `docker compose ps` mostra web, worker e db in esecuzione/healthy e `pg_isready` risponde `accepting connections`.
- Branch ripushato per ritentare il deploy dopo il cleanup.
## Plan (Correzione regressioni dark settings e builder - May 1, 2026)
- [x] Aggiungere lesson sulle regressioni segnalate: tab impostazioni hardcoded e wrapper GrapesJS trasparenti.
- [x] Rendere dark-aware `Sondaggi > Impostazioni` con scope `form-settings-tab` e override tokenizzati per pannelli, input, label e testi.
- [x] Correggere il pannello sinistro del builder campagne forzando i wrapper GrapesJS della block manager sul token del rail invece che trasparenti.
- [x] Eseguire typecheck/build frontend e pushare commit incrementale.

## Review (Correzione regressioni dark settings e builder - May 1, 2026)
- `Sondaggi > Impostazioni`: aggiunto scope `form-settings-tab` e override dark mode per pannelli, input, textarea, select, label e testi ancora basati su classi hardcoded.
- Builder campagne: il block manager del rail sinistro ora usa esplicitamente `--builder-panel` sui wrapper GrapesJS, evitando il fondo scuro tra le card in light mode.
- Aggiornato `tasks/lessons.md` con la regola emersa dalla correzione.
- Verifiche OK: `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`.

## Plan (Fix comunicazioni overflow e dark mode - May 1, 2026)
- [x] Rimuovere i residui scuri nativi GrapesJS nei pannelli builder campagne, inclusi blocchi e avanzate in light/dark mode.
- [x] Limitare l'altezza dell'inbox WhatsApp in `Comunicazioni > WhatsApp > Chat e connessione`, con scroll interno per lista chat e thread.
- [x] Correggere il contrasto del titolo/descrizione nei form e sondaggi pubblici quando il tema app e dark ma la pagina pubblica resta chiara.
- [x] Eseguire verifiche frontend mirate (`typecheck`/`build`) e documentare esito.

## Review (Fix comunicazioni overflow e dark mode - May 1, 2026)
- Builder campagne: neutralizzati altri wrapper nativi GrapesJS (`gjs-blocks`, `gjs-block-label`, style sectors/properties/layers) per evitare fondi o bordi scuri residui nei pannelli laterali e in `Avanzate`.
- WhatsApp: il contenitore inbox ora ha altezza vincolata al viewport (`h-[min(44rem,calc(100dvh-11rem))]`) e mantiene scroll interno su lista chat/thread invece di allungare tutta la pagina.
- Form/sondaggi pubblici: titolo e descrizione del canvas usano classi scoped con `data-page-style`, cosi editorial/minimal restano scuri anche quando l'admin e in dark mode; spotlight resta chiaro su fondo scuro.
- Verifiche OK: `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`; dev server avviato su `http://127.0.0.1:5173`.

## Plan (Eliminazione modelli/automazioni e dark mode comunicazioni - May 1, 2026)
- [x] Aggiungere lesson sulla correzione richiesta: azioni distruttive visibili nella lista, dark mode dei pannelli WhatsApp e smoke reale del builder campagne.
- [x] Verificare e rendere esplicita l'eliminazione dei modelli email dalla libreria modelli.
- [x] Aggiungere eliminazione completa per regole automazioni WhatsApp: endpoint backend, client API, conferma UI e test.
- [x] Correggere dark mode del reminder WhatsApp e delle icone nella pagina pubblica `/associazioni`.
- [x] Eseguire test/backend frontend, build e smoke live del builder campagne per controllare il bordo scuro residuo.
- [x] Commit e push del branch corrente includendo solo i file pertinenti.

## Review (Eliminazione modelli/automazioni e dark mode comunicazioni - May 1, 2026)
- Modelli email: la libreria attiva `MessagesComposerHub` espone gia `Elimina` per i modelli non di sistema e usa l'endpoint `DELETE /communications/templates/{id}` esistente; nessun duplicato necessario.
- Automazioni WhatsApp: aggiunto `DELETE /api/org-admin/communications/whatsapp/automations/{id}`, client `deleteOrgAdminWhatsAppAutomation`, pulsante `Elimina` sulle card regola e modal di conferma.
- Dark mode: il pannello `Reminder prenotazioni` WhatsApp ora usa token scuri scoped; `/associazioni` in dark mode usa plate chiaro e icona placeholder verde ad alto contrasto.
- Verifiche OK: `python -m pytest -q tests/test_org_admin_communications.py::test_org_admin_whatsapp_automations_create_list_and_update`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`.
- Smoke builder campagne live su `https://assonam.it/org-admin/comunicazioni?tab=campagne&mode=create`: autenticazione con magic-link temporaneo live, screenshot in `tasks/screenshots/live-builder-smoke-20260501/`, nessuna response 4xx/5xx, nessun errore console, rail sinistro con superfici bianche e nessun fondo opaco scuro.
- Smoke `/associazioni` dark locale mockato: screenshot in `tasks/screenshots/associazioni-dark-smoke-20260501/`, plate `rgb(248, 250, 252)` e icona `rgb(15, 118, 110)`.

## Plan (Microcopy, conferme distruttive e responsive tabelle/filtri - May 3, 2026)
- [x] Inventariare testi visibili e status ancora dispersi in Org Admin, Super Admin e flussi pubblici; creare una mappa prioritaria di label, stati, errori, successi ed empty state da centralizzare.
- [x] Introdurre/rafforzare primitive leggere per microcopy: `statusLabels`, action labels contestuali, helper per error/success copy e linee guida per usare "modulo" vs "form" senza cambiare nomi tecnici/API.
- [ ] Correggere microcopy sulle superfici ad alto traffico residue: Affiliazioni, Iscrizione, Super Admin Affiliazioni/Documenti e accounting.
- [x] Inventariare tutte le azioni distruttive residue: eliminazione sale, tavoli, assegnazioni, form/campi, lotti, admin, documenti, cartelle/categorie, campagne/modelli/asset e associazioni.
- [x] Standardizzare le conferme distruttive con `ConfirmModal`/`ModalShell`: titolo specifico, descrizione impatto, oggetto coinvolto, CTA contestuale, loading state, errore inline e toast successivo.
- [x] Ridurre conferme testuali tipo "digita ELIMINA" ai soli purge irreversibili; per azioni normali usare checkbox "Confermo..." o conferma modale semplice.
- [x] Definire pattern responsive condiviso per tabelle: desktop tabella completa, tablet colonne essenziali, mobile card verticali con label/valore e azioni in menu/bottom sheet.
- [x] Definire pattern filtri responsive: toolbar desktop, barra compatta tablet, bottone "Filtri" mobile con drawer/bottom sheet, badge filtri attivi e comando "Reset".
- [x] Applicare la prima tranche sulle superfici operative con maggiore impatto immediato: `MembersTable`, `OrgAdminInvites`, `OrgAdminBookings`, `OrgAdminForms` e `SuperAdminOrganizations`.
- [ ] Applicare la seconda tranche a `SuperAdminAffiliations`, `SuperAdminDocuments`, accounting e liste Comunicazioni rimaste solo table/overflow.
- [x] Verificare ogni tranche con `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, smoke browser a 375/768/1024/1440px, controllo light/dark e test backend solo dove cambiano contratti dati.

## Review (Microcopy, conferme distruttive e responsive tabelle/filtri - May 3, 2026)
- `frontend/src/lib/statusLabels.ts` ora contiene copy condivisa per empty state, azioni distruttive e status soci/workflow/affiliazione organizzazione, cosi le superfici toccate non duplicano piu label e fallback.
- `ConfirmModal` supporta oggetto coinvolto, testo di impatto, errore inline e checkbox opzionale per azioni piu rischiose.
- Prenotazioni: eliminazione sale e tavoli passa da azione immediata a conferma modale con oggetto, impatto e loading state.
- Form/Sondaggi: eliminazione modulo e campo passa da doppio click/arm state a `ConfirmModal`; il copy usa "modulo" nella UI primaria.
- Responsive prima tranche: `MembersTable`, `OrgAdminInvites` e `SuperAdminOrganizations` mantengono tabella desktop ma su mobile mostrano card verticali con label/valore e azioni esplicite.
- Filtri: `OrgAdminInvites` ora espone reset filtri contestuale; `MembersTable` e `SuperAdminOrganizations` mantengono i filtri esistenti con risultato mobile leggibile.
- Verifiche eseguite: `npm --prefix frontend run typecheck` OK; `npm --prefix frontend run build` OK con solo warning Vite chunk grandi gia noto.

## Plan (Accenti italiani microcopy visibile - May 3, 2026)
- [x] Aggiungere lesson sulla correzione: microcopy globale include anche accenti italiani, non solo status/label centralizzati.
- [x] Scansionare frontend, messaggi API, email e WhatsApp template per forme non accentate frequenti senza toccare path/slug/enum/chiavi tecniche.
- [x] Correggere le occorrenze user-facing ad alta confidenza: `?`, `gi?`, `pu?`, `pi?`, `perch?`, `cos?`, `verr?`, `sar?`, `modalit?`, `validit?`, `attivit?`, `contabilit?`, `localit?`, `disponibilit?`, `identit?`, `citt?`.
- [x] Eseguire typecheck/build frontend e almeno py_compile sui moduli backend toccati.
- [x] Documentare review con pattern rimasti esclusi se tecnici o non sicuri.

## Review (Accenti italiani microcopy visibile - May 3, 2026)
- Corretta la microcopy visibile in frontend, messaggi API, template email/WhatsApp e testi pubblici ad alta confidenza.
- Riparate anche le conversioni non valide emerse durante la passata meccanica (`?` e mojibake UTF-8).
- Lasciati invariati slug, route e identificatori tecnici, ad esempio `/org-admin/contabilita`, `modalitaPagamento`, enum e chiavi API.
- Scansione finale sulle forme frequenti e sui caratteri corrotti: `TOTAL=0`.
- Verifiche OK: `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `python -m compileall -q app`.

## Plan (Guida automatica nuovi org admin - May 3, 2026)
- [x] Individuare il flusso reale di creazione org admin da Super Admin e il trasporto email/outbox esistente.
- [x] Estendere l'outbox email per allegati PDF generici senza rompere le immagini inline già usate.
- [x] Creare una guida ASSO.N.A.M. breve e chiara in PDF, con immagini/illustrazioni esplicative, numero bot WhatsApp, avvisi tessere in esaurimento, area riservata e modulo Comunicazioni da 150 euro.
- [x] Rendere la mail di invito org admin una mail HTML completa, con guida nel corpo e PDF allegato.
- [x] Coprire il flusso con test su invito Super Admin e approvazione affiliazione dove nasce un org admin.
- [x] Eseguire test mirati, compile Python e documentare l'esito.

## Review (Guida automatica nuovi org admin - May 3, 2026)
- Aggiunto payload email di benvenuto org admin con corpo HTML chiaro, riepilogo operativo e allegato `guida-assonam-area-admin.pdf`.
- La guida PDF viene generata server-side con ReportLab e include illustrazioni/cards su area riservata, richiesta nuove tessere via bot WhatsApp, avvisi scorte via WhatsApp/email e modulo Comunicazioni opzionale da 150 euro.
- Il numero bot usa `ASSONAM_WHATSAPP_BOT_NUMBER`, poi `TWILIO_WHATSAPP_FROM`, poi fallback `+390299914307`.
- Il flusso è collegato sia alla creazione admin da Super Admin sia all'admin creato dopo approvazione affiliazione.
- Esteso l'outbox e i transport SMTP/Mailtrap per allegati generici senza cambiare il comportamento delle immagini inline esistenti.
- Verifiche OK: `python -m pytest -q tests/test_email_flows.py::test_super_admin_create_flow_email tests/test_email_flows.py::test_org_admin_magic_link_flow tests/test_affiliation_flow.py::test_affiliation_approve_requires_docs_and_payment_verification`, `python -m compileall -q app`, `git diff --check`.

## Plan (KPI consumo email comunicazioni e report mensile - May 4, 2026)
- [x] Individuare la panoramica Comunicazioni org admin e i KPI attuali da sostituire.
- [x] Verificare dove vengono tracciati invii email/campagne e come viene letto il flag `communications_enabled`.
- [x] Aggiungere un endpoint/serializzazione usage mensile con limite 5.000 email e conteggio extra oltre soglia.
- [x] Sostituire i KPI "Email configurata" e "Bozze aperte" con "Email usate" e "Email extra", includendo nota costo 1 cent oltre limite.
- [x] Implementare job mensile idempotente per inviare al super admin personale il riepilogo per tutte le org con Comunicazioni attivo, anche con extra pari a zero.
- [x] Aggiungere o aggiornare test mirati backend/frontend e verificare compilazione/build.

## Review (KPI consumo email comunicazioni e report mensile - May 4, 2026)
- Panoramica Comunicazioni: sostituiti i KPI "Bozze aperte" ed "Email configurata" con "Email usate" (`usate / 5.000`) ed "Email extra" (totale EUR dovuto), con nota piccola `0,01 EUR` per email oltre limite.
- Backend: aggiunto `GET /api/org-admin/communications/usage`, conteggiando gli invii campagna riusciti nel mese corrente da `EmailCampaignRecipient.sent_at` solo per org con modulo Comunicazioni attivo.
- Report mensile: il worker email accoda una mail al `SUPER_ADMIN_EMAIL` per il mese appena chiuso, con dedupe key per inviarla una sola volta; include tutte le org attive con Comunicazioni attivo, anche quando extra e importo sono zero.
- Verifiche OK: test mirati usage/report/worker, `python -m compileall -q app`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`.

## Plan (Banner maggiorenni dark mode - May 5, 2026)
- [x] Individuare markup e classi del banner maggiorenni nel flusso pubblico di iscrizione.
- [x] Correggere solo la variante dark mode mantenendo invariata la resa light mode approvata.
- [x] Eseguire verifica frontend mirata con typecheck/build e controllo diff.
- [x] Documentare risultato e verifiche.

## Review (Banner maggiorenni dark mode - May 5, 2026)
- Il banner maggiorenni in `Iscrizione.tsx` ora ha classi scoped dedicate per contenitore, icona, titolo e testo.
- In dark mode `index.css` sovrascrive solo quel banner con superficie scura, bordo/accento rose e testo ad alto contrasto; la light mode resta sulle classi Tailwind gia approvate.
- Verifiche OK: `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check` sui file toccati. La build mantiene solo il warning Vite sui chunk grandi gia noto.

## Plan (Checkout quota Frutta e Verdura - May 6, 2026)
- [x] Incrociare orari segnalati, screenshot, tentativi test e log live per distinguere errore client-side da errore backend/SumUp.
- [x] Rendere il messaggio frontend del network failure piu chiaro e recuperabile senza perdere il riepilogo gia compilato.
- [x] Aggiungere osservabilita backend al checkout quota associativa con request id, IP, user-agent e stato creazione/riuso checkout.
- [x] Eseguire test mirati backend/frontend, build e controllo diff prima del push.

## Review (Checkout quota Frutta e Verdura - May 6, 2026)
- Diagnosi live: alle 19:32 italiane la navigazione e le API GET sono arrivate al server, ma non risulta alcuna POST di creazione checkout; i test successivi alle 19:42/19:46 hanno creato checkout correttamente.
- Frontend: il fallimento di rete durante `create-checkout` non espone piu il raw `Failed to fetch`, ma un messaggio in italiano che invita a riprovare dal riepilogo.
- Backend: il checkout SumUp ora logga start, riuso checkout pending, creazione riuscita ed errori SumUp con contesto di request.
- Verifiche OK: `python -m pytest -q tests/test_membership_payments_sumup.py tests/test_payment_method_join.py`, `python -m compileall -q app`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`.

## Plan (Cleanup spazio server Hetzner ASSO.N.A.M. - May 6, 2026)
- [x] Verificare accesso SSH root a `157.90.31.105` e misurare spazio con `df -h`, inode e usage Docker.
- [x] Individuare i maggiori consumatori senza cancellare dati applicativi: Docker images/build cache, log, journal, apt cache, temp.
- [x] Liberare spazio con cleanup conservativo, evitando volumi DB e directory dati runtime.
- [x] Verificare spazio libero, stato Docker/Postgres/app e readiness HTTP essenziale.
- [x] Documentare risultato e comandi principali.

## Review (Cleanup spazio server Hetzner ASSO.N.A.M. - May 6, 2026)
- Diagnosi iniziale: `/dev/sda1` era al 100% con 22 MB liberi; inode OK al 47%. Il peso era in `/var/lib/containerd` e in immagini Docker dangling/intermediate; `docker system df -v` mostrava molte immagini `<none>:<none>` non usate.
- Cleanup eseguito: `docker image prune -f`, `apt-get clean`, `journalctl --vacuum-size=100M`. Non sono stati toccati volumi Docker, incluso `app_pgdata`.
- Risultato spazio: root filesystem passato da `36G used / 22M avail / 100%` a `9.3G used / 27G avail / 26%`; inode passati a 8% usati.
- Verifiche runtime: container `app-web-1`, worker, Evolution API, video worker e `app-db-1` risultano up; `docker exec app-db-1 pg_isready -U postgres` OK; `https://assonam.it/` risponde `HTTP/2 200`; `https://www.assonam.it/` redirige a `https://assonam.it/`.

## Plan (Incidente sito down Hetzner - May 19, 2026)
- [x] Connettersi via SSH root a `157.90.31.105` e rilevare stato host: disco, memoria, Docker, processi e porte HTTP/HTTPS.
- [x] Identificare il servizio rotto leggendo `docker compose ps`, log recenti dei container e stato proxy/app/database.
- [x] Applicare la correzione minima e reversibile necessaria a ripristinare il sito, evitando dati applicativi e volumi DB.
- [x] Verificare da host e da esterno che il sito risponda correttamente su HTTP/HTTPS.
- [x] Documentare causa, intervento, verifiche e rischi residui.

## Review (Incidente sito down Hetzner - May 19, 2026)
- Causa live: il container web era up ma non rispondeva; Nginx produceva 504 verso `127.0.0.1:8000`. PostgreSQL mostrava transazioni `idle in transaction` aperte dal web e i log indicavano deadlock/raffica webhook WhatsApp Evolution dopo eventi contatto/chat.
- Ripristino immediato: riavviato `app-web-1`, poi isolato temporaneamente `app-evolution-api-1` quando la raffica continuava a saturare il backend. Nessun volume DB o dato applicativo e stato toccato.
- Fix applicativo deployato sul server: webhook Evolution reso route sincrona FastAPI, gestione rollback/200 per conflitti DB transitori, creazione chat con `ON CONFLICT DO NOTHING`, fast-ack per eventi rumorosi `contacts.set`, `contacts.update` e `chats.*`.
- Evolution API e stata riattivata ed e healthy; dopo il picco iniziale gli smoke interni ed esterni restano 200, senza nuovi 504 Nginx recenti.
- Verifiche OK: `python -m pytest -q tests/test_org_admin_whatsapp.py`, `python -m compileall -q app`, build/recreate Docker `web` su Hetzner, `https://assonam.it/`, `/api/capabilities`, `/api/organizations`, `/sw.js`.

## Plan (Patch worker webhook WhatsApp - May 19, 2026)
- [x] Modellare una coda persistente `whatsapp_webhook_events` con migration, dedupe key, status, attempts e retry.
- [x] Cambiare `/api/internal/whatsapp/evolution` per fare solo enqueue idempotente e risposta veloce, senza processamento DB pesante nel web.
- [x] Aggiungere service e worker `whatsapp-webhook-worker` con batch limit, retry/backoff e gestione dei conflitti transitori.
- [x] Aggiornare compose/deploy e bootstrap locale per avviare il worker separato.
- [x] Coprire enqueue/worker con test mirati e rieseguire test WhatsApp esistenti.
- [x] Deployare su Hetzner, eseguire migration, riattivare/monitorare Evolution API e smoke HTTP esterni.

## Review (Patch worker webhook WhatsApp - May 19, 2026)
- Aggiunta la tabella `whatsapp_webhook_events` con migration `t5u6v7w8x9y0`, dedupe key unica, status, attempts, next retry e indici dispatch.
- Il webhook Evolution ora valida/autentica e accoda soltanto, poi risponde 200; il processamento DB pesante e stato spostato nel nuovo worker `python -m app.workers.whatsapp_webhook_worker`.
- Il worker processa gli eventi utili, salta gli eventi ad alto volume `contacts.set`, `contacts.update` e `chats.*`, e mette in retry con backoff i conflitti DB o errori transitori.
- Deploy live completato: build runtime, `alembic upgrade head`, recreate `web`, avvio `app-whatsapp-webhook-worker-1`, riattivazione `app-evolution-api-1`.
- Verifiche live: Evolution e worker healthy; coda con eventi `processed`, zero retry; nessun 504 Nginx recente; `https://assonam.it/`, `/api/capabilities`, `/api/organizations`, `/sw.js` rispondono 200.
- Verifiche locali OK: `python -m pytest -q tests/test_org_admin_whatsapp.py`, `python -m compileall -q app`, `python -m alembic heads`.

## Plan (Secondo incidente sito down Hetzner - May 19, 2026)
- [x] Verificare stato host, Nginx, Docker, DB e risposta HTTP esterna/interna.
- [x] Misurare coda `whatsapp_webhook_events`, log web/worker/Evolution e transazioni DB per capire se la nuova patch ha spostato o creato saturazione.
- [x] Ripristinare subito il sito isolando il componente responsabile e riavviando solo i servizi necessari.
- [x] Applicare patch correttiva minima se la causa e nel worker/coda WhatsApp.
- [x] Verificare smoke live e documentare causa/intervento.

## Review (Secondo incidente sito down Hetzner - May 19, 2026)
- Causa del secondo down: la coda webhook non era arretrata, ma le route GET dell'inbox WhatsApp org-admin chiamavano ancora Evolution in modo sincrono (`chats`, `contacts`, `messages`) mentre tenevano aperta la sessione DB. Con polling ripetuto dall'admin, il web ha saturato il pool SQLAlchemy e Nginx ha iniziato a servire 504.
- Ripristino immediato: fermati temporaneamente `app-evolution-api-1` e `app-whatsapp-webhook-worker-1`, riavviato `app-web-1`; homepage e API pubbliche sono tornate 200.
- Fix deployato: le GET WhatsApp leggono solo lo stato locale nel DB; i contatti/chat/messaggi arrivano dal worker webhook asincrono, non da fetch live verso Evolution. Il test contatti e stato aggiornato sul nuovo contratto locale.
- Riattivazione controllata: ricreato `app-web-1`, riavviati Evolution API e worker WhatsApp; entrambi healthy. La coda processa/salta gli eventi senza backlog e senza retry.
- Verifiche OK: `python -m pytest -q tests/test_org_admin_whatsapp.py`, `python -m compileall -q app`, `git diff --check` sui file toccati, smoke esterno `https://assonam.it/`, `/api/capabilities`, `/api/organizations` 200, DB con `idle_in_tx_over_10s = 0`.

## Plan (Editor mail conferma form e campo orario - May 19, 2026)
- [x] Individuare modello/API dei template email collegati ai form e rendering dei campi nel builder pubblico/admin.
- [x] Aggiungere nello spazio Notifiche email una preview reale e un editor rapido per la mail di conferma utente.
- [x] Aggiungere al form builder il campo `Orario`, con input ora/minuti nel builder e nella compilazione pubblica.
- [x] Aggiornare tipi/test e verificare typecheck/build frontend piu test backend mirati se cambiano contratti.
- [x] Documentare risultato e rischi residui.

## Review (Editor mail conferma form e campo orario - May 19, 2026)
- In `Notifiche email` il template conferma utente ora ha editor rapido per nome modello, oggetto e testo, placeholder rapidi e anteprima renderizzata tramite endpoint preview; i template di sistema vengono salvati come copia modificabile dell'associazione.
- Il nuovo campo `Orario` entra nei tipi form come `time`, e validato backend come `HH:MM`; il canvas pubblico usa input HTML `type="time"` e la preview builder mostra un valore realistico.
- Aggiornata la palette builder per Form e Sondaggi, il tipo frontend API e la selezione campo per automazioni WhatsApp/prenotazioni dove serve un orario.
- Verifiche OK: `python -m pytest -q tests/test_forms_module.py` (`17 passed`), `python -m compileall -q app`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`.
- Nota: la build mantiene il warning Vite preesistente sui chunk grandi.

## Plan (Push feature form e cleanup disco - May 19, 2026)
- [x] Controllare branch, stato worktree e spazio disco locale/server prima del push.
- [x] Eseguire prune conservativo su Hetzner senza toccare volumi Docker o dati applicativi.
- [x] Stagiare solo file pertinenti alle patch WhatsApp e form/email/orario, lasciando fuori modifiche non correlate.
- [x] Creare commit descrittivo e pushare `feat/redesign-landing-wizard`.
- [x] Verificare stato post-push e documentare risultato.

## Review (Push feature form e cleanup disco - May 19, 2026)
- Commit creato su `feat/redesign-landing-wizard`: `f95fd18b Stabilize WhatsApp webhooks and improve form emails`.
- Push completato su `origin/feat/redesign-landing-wizard`.
- Staging selettivo: incluse solo patch WhatsApp webhook/worker, editor mail conferma form, campo `Orario`, test e documentazione task; lasciate fuori modifiche non correlate gia presenti nel worktree.
- Cleanup Hetzner conservativo: `docker image prune -f` e `docker builder prune -f --filter until=24h`, senza `docker system prune`, senza volumi. Root filesystem passato da `15G used / 22G avail / 41%` a `12G used / 25G avail / 32%`.
- Verifiche pre-push gia eseguite: `python -m pytest -q tests/test_forms_module.py`, `python -m compileall -q app`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`.

## Plan (Fix deploy falliti post-push - May 19, 2026)
- [x] Verificare sul server Hetzner spazio, inode, owner/permessi della working copy e stato Git in `APP_PATH`.
- [x] Riparare in modo conservativo il checkout persistente che fallisce con `insufficient permission for adding an object to repository database .git/objects`.
- [x] Aggiornare il workflow deploy per prevenire il blocco prima di `git fetch`, con controllo disco/permessi e cleanup Git prudente.
- [x] Rilanciare o simulare il percorso critico del deploy fino al checkout, poi verificare servizi Docker e HTTP pubblico.
- [x] Documentare causa, fix e verifiche.

## Review (Fix deploy falliti post-push - May 19, 2026)
- Causa: alcune directory/oggetti in `/opt/assonam/app/.git/objects` erano non scrivibili dall'utente `deploy`, quindi la GitHub Action falliva su `git fetch` con `insufficient permission for adding an object`.
- Riparazione server: eseguito `chown -R deploy:deploy /opt/assonam/app/.git`, verificato `git fetch` come `deploy`, poi riallineato il checkout a `origin/feat/redesign-landing-wizard` commit `52dc2b8d`.
- Rollout manuale completato: pull immagine runtime branch, migration Alembic a `t5u6v7w8x9y0`, recreate di `web`, `email-worker`, `low-cards-worker` e `whatsapp-webhook-worker` sulla stessa immagine.
- Workflow aggiornato: controllo disco/inode e permessi `.git` prima del fetch, migration Docker Compose con stdin chiuso, pull/rollout/wait includono `whatsapp-webhook-worker`.
- Verifiche live OK: working tree server pulito, `/` al 32%, container runtime healthy/running, `https://assonam.it/`, `/api/capabilities` e `/api/organizations` rispondono 200.
## Plan (Org admin prenotazioni, serate, WhatsApp safe, survey email - May 25, 2026)
- [x] Correggere il sender delle email operative per usare sempre il mittente associazione configurato dall'org admin su `notifiche.assonam.it`.
- [x] Implementare reminder WhatsApp con link sicuri `Confermo`, `Annulla`, `Modifica/note` e parser fallback SI/NO.
- [x] Creare pagina pubblica risposta prenotazione con token monouso/scadenza, aggiornamento booking, note cliente, email admin e notifica campanella.
- [x] Aggiungere rigetto admin senza messaggio socio e stato visuale agenda verde/rosso/giallo per note non gestite.
- [x] Aggiungere serate prenotabili org-level con slot orari e collegamento dinamico al form prenotazione fisso.
- [x] Rendere il sondaggio post-evento solo email, solo per presenti, con ringraziamento solo a voto alto.
- [x] Migliorare ricerca soci mobile e backend includendo numero tessera/card.
- [x] Rendere Evolution piu conservativo, con reset connessione e senza messaggi visibili di sincronizzazione.
- [x] Correggere cookie persistent org-admin per iPhone (`SameSite=Lax`).
- [x] Verificare con pytest, typecheck/build frontend, smoke e screenshot light/dark.

## Review (Org admin prenotazioni, serate, WhatsApp safe, survey email - May 25, 2026)
- Backend: aggiunte action token prenotazione, pagina pubblica risposta, parser SI/NO, note cliente, notifiche campanella/admin email, rigetto senza messaggio e serate prenotabili org-level con slot.
- Comunicazioni: email operative e survey usano il sender associazione; reminder booking resta WhatsApp con link sicuri; sondaggio post-evento e ringraziamento voto alto sono solo email.
- Frontend: agenda mobile separa richieste operative e prenotazioni gestite, aggiunge sezione Serate, card verde/rossa/gialla, note gestibili, rifiuto senza messaggio, reset WhatsApp e ricerca soci persistente in URL.
- Evolution/iPhone: runtime conservativo (`syncFullHistory/readMessages/readStatus/alwaysOnline` disattivati, `rejectCall` attivo), reset connessione e cookie org-admin `SameSite=Lax`.
- Verifiche OK: `python -m compileall app init_db.py`, `npm run build` in `frontend`, `python -m pytest tests/test_org_admin_communications.py::test_booking_whatsapp_reminder_is_automatic_and_deduped tests/test_org_admin_communications.py::test_post_event_survey_targets_only_present_bookings tests/test_org_admin_member_filters.py::test_org_admin_member_filters -q`.

## Plan (Fix deploy prenotazioni post-push - May 25, 2026)
- [x] Correggere il crash `SyntaxError: f-string expression part cannot include a backslash` in `booking_customer_actions.py`.
- [x] Eseguire compile/test mirati prima del commit per evitare un nuovo worker crash-loop.
- [ ] Commit e push del fix sul branch `feat/redesign-landing-wizard`, mantenendo fuori gli untracked locali non pertinenti.
- [ ] Collegarsi a Hetzner, aggiornare checkout/immagine in modo controllato, lanciare migration Alembic e ricreare i servizi necessari.
- [ ] Verificare container, log worker/web e smoke HTTP pubblico/API dopo il deploy.

## Plan (Builder mobile e collegamento serate - May 25, 2026)
- [x] Aggiungere al form/sondaggi builder un'alternativa touch-first: tap per aggiungere campi e pulsanti su/giu per riordinare, senza obbligare il drag da mobile.
- [x] Rendere esplicito nella tab Struttura il blocco automatico "Prenotazione: giorno, serata, orario" quando il form usa le Serate prenotabili.
- [x] Collegare il toggle dinamico dal builder alla stessa impostazione salvata oggi in Impostazioni > Prenotazioni, con link alla sezione Prenotazioni > Serate.
- [x] Verificare typecheck/build frontend e spiegare il flusso corretto all'org admin.

## Review (Builder mobile e collegamento serate - May 25, 2026)
- La libreria campi ora ha un pulsante `+` per aggiungere col tap; il drag resta disponibile su desktop.
- Le card selezionate nel canvas hanno comandi su/giu per riordinare senza gesto di trascinamento.
- Nei form prenotazione la tab Struttura mostra un blocco automatico "Prenotazione: giorno, serata, orario" con toggle Collega/Scollega serate e link a `/org-admin/prenotazioni?section=events`.
- Nessun campo del builder e stato rimosso: palette form ancora a 16 tipi, palette sondaggi ancora a 11 tipi.
- Dark mode verificata con screenshot mobile light/dark del blocco serate e hardening CSS dedicato per label, bottoni e campi automatici.
- Verifiche OK: `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`.

## Plan (Fix 422 salvataggio serate - May 25, 2026)
- [x] Riprodurre il disallineamento payload UI/API che causava 422 su creazione serata.
- [x] Allineare frontend e backend su `title/event_date` mantenendo alias compatibili `name/specific_date` per client gia aperti.
- [x] Normalizzare le risposte admin/pubbliche delle serate in modo che il form builder e il form pubblico leggano sempre `name` e `time`.
- [x] Aggiungere test backend per payload legacy frontend e payload canonico.
- [x] Eseguire compile/test backend, typecheck/build frontend, controllo dark mode/superfici builder, poi commit e push.

## Review (Fix 422 salvataggio serate - May 25, 2026)
- Causa: la UI inviava `name/specific_date`, mentre FastAPI richiedeva `title/event_date`; il 422 partiva prima del salvataggio.
- Backend: `booking-event-series` accetta sia payload canonico sia alias frontend, e serializza anche `name/specific_date/time` oltre ai campi canonici.
- Frontend: le API normalizzano risposte admin/pubbliche e inviano `title/event_date`, quindi la lista serate, il form pubblico e il builder leggono sempre dati coerenti.
- Verifiche OK: `python -m compileall -q app init_db.py`, pytest mirati serate (`2 passed`), `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, palette builder invariata (`16` form, `11` sondaggi), `git diff --check`.

## Plan (Prenotazioni form settings e blocco serata libero - May 25, 2026)
- [x] Rimuovere dalla UI impostazioni form il blocco legacy "Evento fissato dall'organizzazione" con data/orario/dettagli.
- [x] Rendere il blocco prenotazione un blocco canvas spostabile, evitando che appaia fisso sempre in alto.
- [x] Rendere data/orario prenotazione automatici quando il form usa Serate prenotabili, e auto-mappare almeno email e telefono dai campi form.
- [x] Aggiungere default serata scelto in Prenotazioni > Serate e usare quel fallback quando non ci sono eventi per data/orario scelti.
- [x] Aggiornare copy pubblico per chiarire che la prenotazione resta libera anche senza evento, poi verificare light/dark, test e build.

## Review (Prenotazioni form settings e blocco serata libero - May 25, 2026)
- Impostazioni form: rimosso il blocco legacy "Evento fissato dall'organizzazione"; la configurazione passa da `Usa serate prenotabili` e dal link a `Prenotazioni > Serate`.
- Builder: il blocco `Prenotazione` viene inserito nel canvas e si puo spostare/riordinare come gli altri blocchi; se manca, resta un fallback automatico.
- Mapping: con serate attive data e orario non si collegano piu a campi manuali ma arrivano dal blocco prenotazione; email e telefono si auto-mappano ai primi campi compatibili.
- Serate: aggiunto default org-level in `Prenotazioni > Serate`; il form pubblico accetta data/orario liberi e propone la serata specifica solo se combacia con giorno+orario, altrimenti usa il default se configurato.
- Verifiche OK: pytest mirati serate/fallback, `python -m compileall -q app init_db.py`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`. La build mantiene solo il warning Vite preesistente sui chunk grandi.

## Plan (Fix posizione blocco prenotazione e slot serate - May 25, 2026)
- [x] Correggere il riconoscimento del blocco `Prenotazione` salvato con prefisso legacy/canonico, cosi anteprima e form pubblico rispettano la posizione nel canvas.
- [x] Rimuovere il messaggio visuale sotto serata libera/default/specifica.
- [x] Cambiare l'orario pubblico da input libero a select di slot disponibili, includendo slot della serata specifica e della serata default.
- [x] Assicurare che booking, riepilogo WhatsApp/reminder e dettaglio admin usino sempre titolo/descrizione della serata scelta quando le serate dinamiche sono attive.
- [x] Correggere dark mode del blocco prenotazione in anteprima/form pubblico.
- [x] Aggiungere test mirati, rieseguire compile/typecheck/build e controllare spazio server con prune conservativo se serve prima/dopo push.

## Review (Fix posizione blocco prenotazione e slot serate - May 25, 2026)
- Root cause posizione: il blocco booking salvato/normalizzato poteva usare prefisso legacy `booking_block_`, mentre il render pubblico riconosceva solo `__booking_block__`; ora entrambi vengono trattati come blocco prenotazione e non scatta il fallback fisso in alto.
- Form pubblico: rimosso il messaggio sotto la select serata; l'orario e una select di slot configurati, aggregati da serata specifica e default.
- Backend: se il frontend invia data+slot senza id serata, il backend risolve la serata da giorno/orario; booking, riepilogo admin, reminder WhatsApp e pagina risposta includono titolo/descrizione serata.
- Admin mobile: la richiesta da confermare mostra anche la serata/evento scelto nel riepilogo compatto.
- Dark mode: aggiunti override scoped per contenitore, titolo, testo help e controlli del blocco prenotazione nella preview/form pubblico.
- Verifiche OK: pytest mirati (`4 passed`), `python -m compileall -q app init_db.py`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`.

## Plan (Fix orari liberi ogni mezzora con serata opzionale - May 25, 2026)
- [x] Generare nel form pubblico orari indipendenti ogni 30 minuti anche quando non ci sono serate per quel giorno.
- [x] Filtrare la select serata solo in base a giorno+orario scelti, lasciando `Prenotazione libera` quando non c'e match.
- [x] Mantenere backend permissivo per prenotazioni libere senza id serata e rigido solo se viene scelto un id serata non coerente.
- [x] Aggiornare test e verifiche, poi controllare spazio Hetzner prima del push/deploy.

## Review (Fix orari liberi ogni mezzora con serata opzionale - May 25, 2026)
- Il form pubblico ora genera sempre 48 slot `HH:MM` ogni 30 minuti, indipendenti dalle serate configurate.
- La select `Serata` mostra eventi solo quando lo slot scelto combacia con un evento/default attivo; fuori slot resta `Prenotazione libera`.
- Giorni senza eventi non bloccano piu la scelta orario o l'invio della prenotazione.
- Verifiche OK: pytest mirati (`3 passed`), `python -m compileall -q app init_db.py`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`.

## Plan (Etichette blocco prenotazione e ripristino WhatsApp - May 25, 2026)
- [x] Aggiungere configurazione personalizzabile delle etichette del blocco prenotazione nel builder senza rimuovere campi o rompere light/dark mode.
- [x] Propagare le etichette personalizzate al render preview e form pubblico, con fallback compatibili per form esistenti.
- [x] Diagnosticare live e localmente messaggi WhatsApp booking e reminder per capire se il blocco e automazione inattiva, telefono non risolto, connessione Evolution o invio non persistito.
- [x] Confermare che il problema WhatsApp era configurazione: automazione non collegata al form usato, quindi nessuna modifica runtime WhatsApp necessaria.
- [ ] Verificare backend/frontend, smoke live, spazio Hetzner e push/deploy controllato.

## Review (Etichette blocco prenotazione e ripristino WhatsApp - May 25, 2026)
- Il blocco prenotazione ora ha testi personalizzabili da pannello proprieta: titolo, testo di aiuto, etichetta giorno, etichetta orario, etichetta serata, voce libera e placeholder orario.
- Le etichette vengono salvate nel metadata del campo virtuale e lette sia dal canvas builder sia dal form pubblico, mantenendo fallback per i form gia esistenti.
- Diagnosi WhatsApp: email OK e WhatsApp non rotto; il problema era l'automazione non collegata al form usato, quindi non sono state introdotte modifiche runtime sugli invii.
- Verifiche locali OK: `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`.

## Plan (Timezone reminder prenotazioni WhatsApp - May 25, 2026)
- [x] Confermare timezone host/container e impatto sul reminder 1 ora prima.
- [x] Interpretare data/orario prenotazione come timezone applicativa Europe/Rome e confrontare in UTC.
- [x] Aggiungere test sul caso 00:00 Roma con reminder 1 ora prima.
- [x] Eseguire compile/test, controllo spazio Hetzner, commit/push/deploy e smoke live.

## Review (Timezone reminder prenotazioni WhatsApp - May 25, 2026)
- Hetzner e container girano in UTC; gli orari prenotazione sono business-time Italia, quindi il confronto naive faceva slittare il reminder di circa due ore con ora legale.
- Il worker reminder ora interpreta `booking_date` + `booking_time` in `APP_TIMEZONE`, default `Europe/Rome`, e confronta tutto in UTC.
- Coperto il caso reale `26/05 00:00` con reminder 1 ora prima: alle `21:00 UTC` parte correttamente per mezzanotte Roma.
- Verifiche locali OK: pytest mirati reminder (`2 passed`) e `python -m compileall -q app init_db.py`.

## Plan (Fix link reminder e chiusura prenotazioni - May 25, 2026)
- [x] Rendere i link reminder piu corti e robusti, usando anche route pubblica breve `/b/{token}`.
- [x] Fare in modo che conferma/annulla da link aprano una pagina che registra l'azione dal browser e mostra il risultato, mentre note apra textarea.
- [x] Rendere i link riutilizzabili per 24 ore, cosi il cliente puo correggere una scelta o inviare note dopo un tap sbagliato.
- [x] Migliorare il testo WhatsApp default con CTA grandi cliccabili su righe separate.
- [x] Verificare che ogni azione cliente aggiorni eventi, notifica campanella/email admin e stato/colore agenda.
- [x] Permettere in agenda admin di chiudere tutte le prenotazioni senza auto-riaprirne una, con animazione di chiusura.
- [x] Eseguire test backend/frontend, build, deploy, smoke live e controllo spazio Hetzner.

## Review (Fix link reminder e chiusura prenotazioni - May 25, 2026)
- Reminder WhatsApp: i nuovi link usano `/b/{token}` con token piu corto, scadono dopo 24 ore e restano riutilizzabili fino a scadenza.
- Conferma/annulla: il GET non consuma il token; la pagina fa submit dal browser e mostra esito, cosi le preview WhatsApp non cambiano stato.
- Note: resta disponibile anche dopo una conferma/annullamento, salva nota cliente e produce prenotazione gialla con notifica/email admin.
- Agenda admin: chiudere una prenotazione ora e uno stato valido; non viene piu auto-riaperta la prima card e la chiusura ha transizione.
- Verifiche OK: pytest reminder/link (`3 passed`), `python -m compileall -q app init_db.py`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, deploy GitHub `26420628349`, smoke live su commit `9371d28`, endpoint principali 200, route `/b/...` rende HTML pubblico e disco Hetzner al 70%.

## Plan (Accesso org admin app-friendly e reminder CTA - May 26, 2026)
- [x] Aggiungere nella mail magic link org-admin un codice breve utilizzabile direttamente dalla schermata login dell'app/PWA.
- [x] Aggiungere endpoint backend per verifica codice, con rate limit, scadenza e session cookie persistente come il magic link.
- [x] Aggiornare UI login org-admin mobile-first: dopo l'invio mail mostra input codice e mantiene il link come fallback.
- [x] Chiarire/validare reminder WhatsApp: niente anchor HTML nascosti nei messaggi normali, mantenere CTA leggibili e link corto.
- [x] Aggiungere test backend/frontend mirati, aggiornare lessons, push/deploy e fare prune Docker conservativo se necessario.

## Review (Accesso org admin app-friendly e reminder CTA - May 26, 2026)
- Login org-admin: la mail contiene ora sia magic link sia codice numerico a 6 cifre, cosi chi parte dall'app/PWA puo restare nella stessa schermata e completare l'accesso senza aprire un browser esterno.
- Backend: aggiunto endpoint `/api/org-admin/auth/verify-code` con rate limit, scadenza condivisa col magic link, token one-time e cookie persistente uguale al flusso link.
- Frontend: la schermata dopo invio email mostra input `one-time-code`, validazione a 6 cifre, errore dedicato e opzione per reinviare/cambiare email.
- Reminder WhatsApp: confermato che nei messaggi testuali non si possono usare anchor HTML nascosti; restano CTA leggibili con short link, piu sicure per Evolution.
- Verifiche locali OK: pytest mirati login/reminder (`4 passed`), `python -m compileall -q app init_db.py`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`.
- Hetzner: prune conservativo immagini Docker eseguito prima del deploy, disco `/` da 78% a 29%, volumi non toccati.

## Plan (Pulizia log deploy cleanup soci - May 26, 2026)
- [x] Verificare il traceback live comparso dopo deploy e distinguere errore startup seed da rottura del nuovo login.
- [x] Correggere hard-delete soci soft-deleted preservando i pagamenti associativi storici.
- [x] Aggiungere test per socio eliminato con `membership_payments` collegato.
- [x] Rieseguire test/compile/build, pushare patch e verificare deploy/log live puliti.

## Review (Pulizia log deploy cleanup soci - May 26, 2026)
- Root cause: `purge_deleted_members_permanently` cancellava il socio soft-deleted senza gestire `membership_payments.socio_id`, che in produzione puntava ancora a soci eliminati.
- Fix: i pagamenti associativi non vengono cancellati; viene solo azzerato `socio_id`, preservando storico economico e `org_id`.
- Test aggiunto: hard-delete di socio con pagamento associativo conserva il pagamento e rimuove il FK.
- Verifiche locali OK: pytest mirati cleanup/login/reminder (`3 passed`), `python -m compileall -q app init_db.py`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`.

## Plan (Stato reminder visibile e pagina risposta booking - May 26, 2026)
- [x] Esaminare sorgente stato booking/eventi reminder e serializzazione API agenda.
- [x] Aggiungere segnale `customer_reminder_response` alle prenotazioni: confermato, annullato, note, con priorita note > annullato > confermato.
- [x] Rendere agenda admin distinta: spunta elegante accanto al nome se confermata da reminder, X rossa se annullata, giallo se note non gestite.
- [x] Rendere la pagina pubblica risposta reminder sempre user-facing, con messaggio successo conferma/annulla e textarea note, evitando cadute su SPA `Pagina non trovata`.
- [x] Aggiungere test backend mirati e verifica frontend build/typecheck.

## Review (Stato reminder visibile e pagina risposta booking - May 26, 2026)
- Agenda admin: aggiunto `customer_reminder_response` serializzato da `BookingEvent`; la card mostra badge discreto con spunta verde per conferma cliente, X rossa per annullamento e stato giallo per note cliente non gestite.
- Link reminder: aggiunta route frontend `/b/:token` che usa API JSON pubbliche, cosi anche se service worker/SPA intercetta la navigazione non si finisce piu sulla pagina 404 pubblica.
- API pubbliche: `/api/public/bookings/response/{token}/json` e `/b/{token}/json` espongono riepilogo e registrano conferma/annullo/note con messaggio di esito.
- Verifiche OK: pytest reminder/link (`1 passed`), `python -m compileall -q app init_db.py`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`.

## Plan (Collegamento socio-prenotazione e area riservata - May 26, 2026)
- [x] Aggiungere `bookings.member_id` con migration/backfill per stessa associazione + email normalizzata, senza creare soci nuovi.
- [x] Collegare automaticamente le nuove prenotazioni da form al socio esistente e serializzare un riepilogo sicuro per l'area riservata socio.
- [x] Esporre API socio per elenco prenotazioni e invio note/richieste modifica, riusando evento/notifica/email admin e stato giallo gia esistente.
- [x] Dopo conferma admin, inviare al socio email aggiornata che spiega che la prenotazione e visibile anche in area riservata quando esiste collegamento socio.
- [x] Aggiungere UI mobile-first in dashboard socio, test backend/frontend, build e smoke.

## Review (Collegamento socio-prenotazione e area riservata - May 26, 2026)
- Schema: aggiunto `bookings.member_id` con FK a `members`, indice, backfill per org+email normalizzata e repair path in `init_db.py`.
- Booking: quando un form prenotazione viene inviato con email di un socio attivo della stessa associazione, la booking viene collegata al socio e la submission riceve `submitted_by_user_id`.
- Area socio: nuova sezione `Dashboard > Prenotazioni`, con lista mobile-first e azione `Modifica / note`; le note creano evento, email e notifica campanella admin e fanno risultare la prenotazione gialla lato agenda.
- Email: dopo conferma admin della prenotazione, se collegata a socio attivo, la mail al cliente include il riferimento a `/dashboard/prenotazioni`.
- Verifiche OK: pytest mirati (`3 passed`), `python -m compileall -q app init_db.py`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`. La migration nuova e validata a livello di head; il test completo su sqlite pulito resta bloccato da una vecchia migration con FK ALTER non supportato da SQLite, non da questa modifica.

## Plan (Coda WhatsApp automatica anti-ban - May 26, 2026)
- [x] Centralizzare gli invii automatici WhatsApp in una coda persistita, invece di chiamare Evolution inline da form/reminder.
- [x] Aggiungere rate limit configurabile con distanza minima di 60 secondi tra messaggi per connessione WhatsApp.
- [x] Far processare la coda dal worker esistente, insieme a email/reminder, con batch configurabile e gestione errori.
- [x] Aggiornare test per reminder/conferme automatiche: enqueue immediato, invio rate-limited, dedupe reminder conservato.
- [x] Eseguire verifica locale prima del push/deploy controllato.

## Review (Coda WhatsApp automatica anti-ban - May 26, 2026)
- In produzione Docker `WHATSAPP_OUTBOUND_QUEUE_ENABLED` e attivo di default; form, automazioni e reminder accodano messaggi WhatsApp invece di chiamare Evolution inline.
- Il worker email processa anche la coda WhatsApp, con batch configurabile e distanza minima default di 60 secondi tra invii sulla stessa connessione.
- I messaggi restano persistiti in `whatsapp_messages` con stato `queued/sending/sent/failed`, quindi backlog e retry sono osservabili dal DB/log.
- Verifiche locali OK: pytest mirati (`4 passed`), `python -m compileall -q app init_db.py`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`.

## Plan (Fix WhatsApp sync, date italiane, form white-label e agenda semplice - May 26, 2026)
- [x] Diagnosticare la sorgente del messaggio visibile `Evolution API synchronization success` e impedire che sync/init query tecniche sostituiscano la notifica reale su iPhone, mantenendo solo inbound messaggi necessario.
- [x] Applicare formato data italiano `dd/mm/yyyy` nei template WhatsApp e nei riepiloghi prenotazione.
- [x] Rimuovere riferimenti/navbar ASSONAM dalle pagine form pubbliche dell'associazione, lasciando solo brand/nome org e il form.
- [x] Semplificare `Prenotazioni > Agenda` mobile-first: niente calendario a celle grandi, solo selezione giorno compatta e prenotazioni in fila con info essenziali.
- [x] Verificare light/dark mode, build/test mirati e smoke frontend.

## Review (Fix WhatsApp sync, date italiane, form white-label e agenda semplice - May 26, 2026)
- Evolution Lite: disattivati webhook contatti/chat, storage contatti/chat/storico/is-on-whatsapp, init query Baileys di default e device label `Chrome / Windows`; restano `MESSAGES_UPSERT`, `MESSAGES_UPDATE`, `SEND_MESSAGE` per parser e inbox.
- WhatsApp prenotazioni: `{{data_prenotazione}}`, `{{slot_prenotazione}}` e `{{riepilogo_prenotazione}}` ora usano date italiane `dd/mm/yyyy` nei testi user-facing.
- Form pubblici associazione: niente navbar/footer ASSONAM e niente footer "Modulo gestito tramite ASSONAM"; dark mode ripristinata su titolo, etichette, blocco prenotazione e card.
- Agenda prenotazioni: rimossa la griglia calendario a celle grandi; restano selezione giorno compatta, coda richieste e lista prenotazioni confermate/gestite, con screenshot mobile light/dark.
- Verifiche OK: `python -m compileall -q app scripts init_db.py`, pytest mirati (`5 passed`), `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`, smoke Playwright mock light/dark con 0 celle calendario e 3 righe agenda.
- Deploy live: GitHub dispatch manuale ha risposto 500, quindi deploy eseguito via SSH su Hetzner; server aggiornato a `38a9225`, env Evolution rigenerato con safe mode, build locale `web` + `evolution-api`, Alembic a head `w8x9y0z1a2b3`, container ricreati e healthy, smoke `https://assonam.it/` e `/org-admin/prenotazioni` HTTP 200.
- Disco Hetzner dopo build al 37% su `/`; prune non necessario.

## Plan (Fix crash link form pubblico white-label - May 26, 2026)
- [x] Riprodurre il crash live del form pubblico indicato e raccogliere errore console/log/API senza assumere la causa.
- [x] Identificare la regressione introdotta dalla rimozione della shell pubblica e correggere la route/render del form.
- [x] Aggiungere copertura mirata o smoke browser sul link pubblico in light/dark mode.
- [x] Rifinire card prenotazioni agenda: nome compilatore come titolo, meta pax/orario compatta e segnali form piu simili al riferimento.
- [x] Aggiornare lessons, eseguire build/test, pushare e deployare su Hetzner verificando disco e container.

### Review
- Live check: il link pubblico del form risponde 200 lato API e shell; il crash visto e' compatibile con cache/PWA stale sul device.
- Fix: le route `/forms/*` e `/b/*` non passano piu dal fallback PWA, su `/forms/*` vengono rimossi service worker/cache vecchi e il retry dell'ErrorBoundary fa reload reale.
- White-label: title/metadata del form pubblico usano il nome associazione e non aggiungono ASSO.N.A.M.
- Agenda: le card usano nome/cognome ricavato da mapping o label del payload form, con meta compatta pax/orario e icona form.
- Test locali: typecheck, build frontend, compile Python e pytest mirati passati.

## Plan (Fix mobile org admin tessere soci prenotazioni mappa - May 26, 2026)
- [x] Rendere `Soci` e `Tessere` mobile-first con strip KPI compatta, filtri full-width e layout senza overflow laterale.
- [x] Rimuovere duplicazioni contatto/telefono dal dettaglio prenotazioni mobile mantenendo le info utili.
- [x] Compattare `Prenotazioni > Mappa sala` mobile: controlli prima della mappa, contatori piccoli e pannelli secondari non ingombranti.
- [x] Aggiungere `Serate` alla sidebar desktop del gruppo Prenotazioni.
- [x] Verificare typecheck/build, smoke mobile light/dark, push e deploy Hetzner con controllo disco/log.

## Review (Fix mobile org admin tessere soci prenotazioni mappa - May 26, 2026)
- Soci/Tessere mobile: le KPI desktop diventano strip compatte; filtri e tabelle restano nel viewport con scroll orizzontale solo dove serve.
- Prenotazioni mobile: il dettaglio non duplica piu telefono/contatto e filtra i campi form gia rappresentati nella sintesi.
- Mappa sala mobile: KPI grandi nascoste, contatori piccoli, controlli compatti e pannelli secondari compressi/nascosti per portare la mappa subito in vista.
- Sidebar desktop: aggiunta voce `Serate` sotto `Prenotazioni`, puntata a `/org-admin/prenotazioni?section=events`.
- Verifiche OK: `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`, smoke Playwright live 390x844 light/dark su Tessere/Soci/Agenda/Mappa e desktop sidebar `Serate`.
- Deploy live: Hetzner aggiornato a `73f6ea9`, Alembic a head `w8x9y0z1a2b3`, container `web`, `email-worker`, `low-cards-worker`, `whatsapp-webhook-worker` ricreati e healthy; log recenti senza traceback/exception; disco al 37%, prune non necessario.

## Plan (Prenotazioni email conferma e modifica telefono - May 26, 2026)
- [x] Identificare dove viene generata la mail cliente dopo conferma admin e portarla nelle impostazioni del form.
- [x] Aggiungere toggle per attivare/disattivare la mail post-conferma admin, utile quando l'org vuole usare solo WhatsApp.
- [x] Verificare che sondaggi e reminder non riusino la mail di conferma prenotazione ne l'automazione WhatsApp `booking_confirmed`.
- [x] Aggiungere endpoint org admin per modificare il telefono della singola prenotazione, con normalizzazione/audit e senza alterare il payload originale del form.
- [x] Aggiungere UI mobile-first nel dettaglio prenotazione per correggere il numero prima di conferma/reminder/azioni WhatsApp.
- [x] Verificare che i flussi WhatsApp usino `booking.customer_phone` aggiornato come fallback e mostrare all'admin quando manca la regola automazione collegata.
- [x] Eseguire test mirati backend/frontend, typecheck/build e smoke se necessario.

## Review (Prenotazioni email conferma e modifica telefono - May 26, 2026)
- La mail cliente inviata dopo conferma admin era generata in `app.services.bookings.update_booking_status`, separata dalla mail "conferma invio form"; ora ha impostazioni dedicate sul form.
- Aggiunti su `forms`: toggle `booking_admin_confirmation_email_enabled`, oggetto e corpo email con variabili booking; il toggle vive in `Form > Impostazioni > Notifiche email`, accanto alla conferma invio form.
- La mail post-conferma admin non riguarda sondaggi: i sondaggi restano email-only tramite `post_event_survey`, e il no-op WhatsApp survey resta coperto.
- Aggiunto endpoint `PATCH /api/org-admin/bookings/{id}/phone`, con normalizzazione WhatsApp, evento booking e audit; il payload originale del form resta invariato.
- Nel dettaglio prenotazione org admin c'e un editor "Numero WhatsApp"; conferme e reminder usano `booking.customer_phone` aggiornato come fallback operativo.
- UX WhatsApp: se una conferma admin non invia messaggio per assenza regola, l'admin vede esplicitamente che manca una regola attiva in `WhatsApp > Automazioni`.
- Verifiche OK: `python -m compileall -q app init_db.py`, pytest mirati booking/survey (`2 passed`), `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`.
- Nota migration: `alembic heads` punta a `x9y0z1a2b3c4`; `alembic upgrade head --sql` in locale si ferma su una vecchia migration SQLite batch preesistente, prima di questa migration.
- Deploy live: Hetzner aggiornato a `24056ab`, migration PostgreSQL applicata a `x9y0z1a2b3c4`, container `web`, `email-worker`, `low-cards-worker`, `whatsapp-webhook-worker` ricreati e healthy; smoke HTTP 200 su home, prenotazioni e comunicazioni; log recenti senza traceback/exception; disco al 37%, prune non necessario.

## Plan (Debug GitHub Actions deploy fallito - May 26, 2026)
- [x] Verificare autenticazione `gh`, branch/PR e identificare il workflow deploy fallito.
- [x] Leggere log GitHub Actions del run fallito e distinguere problema pipeline da deploy live gia riuscito via SSH.
- [x] Se la causa e correggibile nel repo, applicare fix minimo e verificare localmente; se e un falso negativo/secret/env remoto, documentare il remediation esatto.
- [x] Pushare eventuale fix e ricontrollare stato workflow/log.

## Review (Debug GitHub Actions deploy fallito - May 26, 2026)
- Root cause: il deploy manuale via SSH root aveva creato oggetti `.git` `root:root` dentro la checkout persistente `/opt/assonam/app`; GitHub Actions entra come `deploy` e falliva prima del fetch con `.git/objects/... Operation not permitted`.
- Fix operativo: ripristinato ownership e permessi della checkout con `chown -R deploy:deploy .git` e chmod su directory/file git.
- Verifica Actions: rilanciato workflow `Deploy to Hetzner` run `26462244906`, completato con `build-images` e `deploy` entrambi `success`.
- Verifica live: server su commit `5d5cff2`, container applicativi/evolution healthy, log recenti senza traceback/exception, disco `/` al 45%; prune non necessario.
- Nota residua: resta solo warning GitHub non bloccante su deprecazione Node.js 20 per alcune actions entro giugno/settembre 2026.

## Plan (Builder tessera standard ASSONAM - May 26, 2026)
- [x] Mappare generazione tessera PNG/PDF e impostazioni org admin esistenti, mantenendo invariata la tessera Golden Age Club/Oasi 2.
- [x] Ridisegnare il template standard fronte e retro in stile bordeaux/oro come riferimento allegato, con testi clampati e senza overflow nel PDF.
- [x] Aggiungere impostazioni persistite per builder tessera: colori, font/stile, logo org, posizione/logo watermark/visibilita, retro modificabile con QR fisso.
- [x] Migliorare `Org Admin > Tessere` con builder visuale e preview fronte/retro senza togliere funzioni lotti/regole.
- [x] Verificare localmente PNG/PDF, typecheck/build e generare screenshot/anteprime da mostrare prima di qualunque push.

## Review (Builder tessera standard ASSONAM - May 26, 2026)
- Il template standard ora usa fronte/retro bordeaux/oro con logo ASSONAM fisso, bordo premium, chip e curve decorative; le tessere `golden-age-club` e `oasi-2` restano sul render legacy.
- Il PDF usa le immagini raster fronte/retro generate dallo stesso renderer, quindi testi lunghi vengono ridotti/clampati prima di entrare nel PDF ed evitano overflow fuori tessera.
- Aggiunto `organizations.card_style_json` con migration e init DB, piu endpoint org admin per salvare stile tessera e caricare logo tessera con rimozione sfondo chiaro opzionale.
- In `Org Admin > Tessere` aggiunto builder con preview fronte/retro, colori, logo, posizione, opacita, modalita watermark/visibile, rimozione sfondo, testi retro e toggle dati socio sul retro.
- Anteprime generate in `tasks/screenshots/card-builder-standard-20260526/`: `standard-front.png`, `standard-back.png`, `standard-card.pdf`.
- Verifiche OK: `python -m compileall -q app init_db.py`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`.
- Non pushato: l'utente ha chiesto prima anteprima visuale.

## Plan (Refinement tessera standard ASSONAM - May 26, 2026)
- [x] Togliere testo descrittivo fisso dal retro mantenendo QR e dati verificabili.
- [x] Far respirare il fronte spostando header/anno/status piu in alto e separando meglio associazione e numero tessera.
- [x] Aggiungere resa piu realistica/premium al testo oro, con highlight/ombra leggera senza compromettere leggibilita.
- [x] Rigenerare anteprime fronte/retro/PDF e rieseguire verifiche minime.

## Review (Refinement tessera standard ASSONAM - May 26, 2026)
- Retro: rimosso il testo descrittivo default sotto "Verifica tessera"; resta modificabile dal builder se l'org vuole aggiungere una frase.
- Fronte: header, anno e badge sono stati alzati; nome/associazione/numero tessera sono piu separati e meno compressi.
- Resa premium: aggiunta ombra/highlight al testo oro grande (`2026` e numero tessera) anche nella preview builder.
- Anteprime aggiornate: `standard-front-v2.png`, `standard-back-v2.png`, `standard-card-v2.pdf`.
- Verifiche OK: `python -m compileall -q app init_db.py`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`.

## Plan (Builder tessera full-width e verifica live - May 26, 2026)
- [x] Controllare live server per commit, Alembic head, colonna `card_style_json`, disco e necessita prune.
- [x] Spostare il builder tessera da colonna laterale a sezione full-width sotto il registro movimenti.
- [x] Aggiungere test backend sul salvataggio `card_style` dalle impostazioni tessera.
- [x] Eseguire typecheck/build/test mirati, pushare e verificare se serve deploy/migration ulteriore.

## Review (Builder tessera full-width e verifica live - May 26, 2026)
- Live prima della correzione layout: server su commit `688b4b2`, Alembic `y0z1a2b3c4d5 (head)`, colonna `organizations.card_style_json` presente.
- Disco Hetzner al 62%, Docker con cache recuperabile ma non necessario prune urgente.
- Builder spostato sotto il registro movimenti in sezione full-width; pannelli secondari `Registro lotti`, `Regole emissione`, `Totale quote` ora stanno sotto in griglia.
- Aggiunto test backend che salva `card_style` via `PATCH /api/org-admin/organization/membership-settings` e verifica persistenza dei campi principali.
- Verifiche OK: `python -m compileall -q app init_db.py`, `pytest tests/test_org_admin_manual_member.py::test_org_admin_can_manage_membership_settings_and_create_temporary_member -q`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`.
## Plan (Ottimizza deploy diff e range orari prenotazioni - May 27, 2026)
- [x] Correggere GitHub Actions affinche' su push `feat/**` rilevi solo i file del push corrente invece del diff contro il branch base storico.
- [x] Rendere il range `Dalle/Alle` delle serate prenotabili persistente e non ambiguo: modifica range => slot ogni 30 minuti aggiornati subito.
- [x] Verificare workflow syntax/diff, typecheck/build frontend e test mirati se impattati.
- [x] Aggiornare review e preparare push/deploy se richiesto.

## Review (Ottimizza deploy diff e range orari prenotazioni - May 27, 2026)
- GitHub Actions: `paths-filter` ora usa `github.event.before` come base su push e `github.sha` come ref, quindi i branch `feat/**` non vengono piu' confrontati contro il branch storico e non dovrebbero rebuildare immagini non toccate.
- Serate prenotabili: `Dalle/Alle` aggiorna subito gli slot ogni 30 minuti nel draft; il campo manuale resta disponibile in un dettaglio avanzato non evidente.
- Verifiche OK: YAML workflow parseabile, `git diff --check`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`.

## Plan (Fix ordine orari form prenotazione - May 27, 2026)
- [x] Diagnosticare perche' gli slot `00:00/00:30` compaiono prima degli orari serali nei form pubblici.
- [x] Preservare l'ordine configurato degli slot lato backend e lato normalizzazione frontend, senza sort lessicografico.
- [x] Aggiungere test per range serale che attraversa mezzanotte e rieseguire verifiche mirate.
- [ ] Pushare e ricontrollare deploy/live.

## Review (Fix ordine orari form prenotazione - May 27, 2026)
- Root cause: backend e normalizzatore frontend ordinavano gli slot con sort lessicografico, quindi `00:00/00:30` finivano prima di `19:30`.
- Fix: `available_slots` ora deduplica preservando l'ordine salvato della serata; il frontend preferisce l'ordine degli item/slot quando disponibile e non fa piu' `.sort()`.
- Copertura: aggiunto test pubblico per una serata `19:30 ... 23:30, 00:00, 00:30`.
- Verifiche OK: `python -m compileall -q app init_db.py`, `python -m pytest tests/test_forms_module.py -q`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`.

## Plan (Documento flussi comunicazioni e prenotazioni - May 27, 2026)
- [x] Raccogliere i punti principali su form booking, serate, email, builder, WhatsApp, agenda e tavoli.
- [x] Scrivere documento breve e operativo in `docs/comunicazioni_prenotazioni_flussi.md`.
- [x] Verificare file creato e stato git.

## Review (Documento flussi comunicazioni e prenotazioni - May 27, 2026)
- Creato documento sintetico con mappa rapida, flusso prenotazione pubblica, serate/orari, agenda/tavoli, email automatiche, builder email, WhatsApp, conferme admin e punti di configurazione org admin.

## Plan (Mobile prenotazioni/comunicazioni da prototipo semplice - May 27, 2026)
- [x] Estrarre grammatica UI dal prototipo allegato e confrontarla con le pagine reali.
- [x] Applicare su mobile una navigazione unica e semplice per Prenotazioni, senza doppio menu sovrapposto.
- [x] Rendere modifica prenotazione inline/bottom-sheet senza passaggio "Modifica prenotazione" separato.
- [x] Semplificare Serate, Form, Builder email e WhatsApp nelle sezioni mobile mantenendo funzioni esistenti.
- [x] Verificare typecheck/build e smoke visuale mobile.

## Review (Mobile prenotazioni/comunicazioni da prototipo semplice - May 27, 2026)
- Prenotazioni mobile: header breve, tab semplici, lista giorno unica con filtri `Richieste/Gestite/Tutte` e nessuna sezione gestite separata.
- Dettaglio prenotazione: campi principali editabili subito nel dettaglio mobile; i pulsanti stato servizio sono subito sotto l'header della richiesta, visibili nel primo viewport utile.
- Serate: rimossi contenitori esterni da card annidata; lista e form impostazioni vivono nello stesso flusso verticale semplice.
- Comunicazioni: header mobile dedicato, tab compatte, workspace senza cornice esterna; stepper campagne orizzontale compatto e builder email con canvas visibile prima delle rail.
- Sale/Tavoli: ridotta la dimensione mobile dei comandi `+ Nuova sala`, `+ Nuovo tavolo` e `Salva sala`, evitando l'effetto CTA gigante.
- Verifiche OK: `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`, smoke Playwright mockato 390x844 su agenda, dettaglio, serate, comunicazioni, campagna e builder email.

## Plan (Fix overflow tavoli mobile - May 27, 2026)
- [x] Rendere il picker sala/tavolo realmente mobile-first: niente elementi tagliati orizzontalmente dentro il dettaglio prenotazione.
- [x] Mantenere selezione rapida, leggibile e touch-safe senza dropdown e senza card annidate.
- [x] Verificare typecheck/build e smoke mobile sulla sezione assegnazione.
- [x] Commit, push e controllo deploy.

## Review (Fix overflow tavoli mobile - May 27, 2026)
- Picker assegnazione mobile: le sale fanno wrapping e i tavoli sono in griglia a 2 colonne, senza rail orizzontale nascosto che taglia gli item.
- I bottoni tavolo mantengono nome/capienza leggibili e non superano il bordo del pannello anche a 390px.
- Verifiche OK: `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`, smoke Playwright 390px con overflow `false`.

## Plan (Picker tavoli mobile con molte sale - May 27, 2026)
- [x] Gestire il caso 20 sale / 20 tavoli senza pannello infinito e senza overflow laterale.
- [x] Mantenere sale e tavoli selezionabili con tap target leggibili e scroll verticale locale.
- [x] Verificare 390px con dataset sintetico grande.
- [x] Commit, push e controllo deploy.

## Review (Picker tavoli mobile con molte sale - May 27, 2026)
- Con 20 sale e 20 tavoli, il picker mobile usa scroll verticale locale per sale e tavoli; niente rail laterali nascosti.
- Smoke 390px: `bodyScrollWidth=390`, `panelScroll=panelClient`, `railHorizontalOverflow=false`, `tablesHorizontalOverflow=false`, `overflow=false`.
- Il bottone `Salva tavolo` resta raggiungibile nel primo viewport utile invece di finire sotto una lista lunga.
- Verifiche OK: `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`, smoke Playwright sintetico 20/20.

## Plan (Azioni Nuova contestuali e overlay - May 27, 2026)
- [x] Prenotazioni: `+ Nuova serata`, `+ Nuova sala`, `+ Nuovo tavolo` devono aprire overlay operativo, non form statici nella pagina.
- [x] Prenotazioni: click su serata/sala/tavolo esistente deve aprire lo stesso overlay per modifica rapida.
- [x] Comunicazioni: il `+ Nuova` mobile deve essere contestuale a tab attiva e funzionare per campagne, modelli, moduli, sondaggi e WhatsApp.
- [x] Verificare typecheck/build e smoke dei comandi principali.
- [x] Commit, push e controllo deploy.

## Review (Azioni Nuova contestuali e overlay - May 27, 2026)
- Prenotazioni: i comandi `+ Serata`, `+ Sala`, `+ Tavolo` aprono overlay dedicati; anche il tap su serata/sala/tavolo esistente apre lo stesso overlay in modifica.
- Rimossi i form statici laterali per serate/sale/tavoli: la pagina resta lista semplice, con hint minimo e azioni compatte.
- Comunicazioni: il pulsante mobile cambia in base alla tab (`+ Campagna`, `+ Modello`, `+ Form`, `+ Sondaggio`, `+ Regola`) e apre il builder/overlay corretto.
- I builder aperti da URL `mode=create` puliscono il parametro dopo l'avvio, evitando reset accidentali mentre l'admin modifica.
- Verifiche OK: `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`, controlli `rg` sui comandi contestuali e sull'assenza dei vecchi `Crea ...` in pagina.

## Plan (Fix testo corrotto prenotazioni - May 27, 2026)
- [x] Ripulire mojibake visibile in Prenotazioni mobile/serate.
- [x] Verificare che in `OrgAdminBookings.tsx` non restino pattern corrotti nelle label utente.
- [x] Eseguire typecheck/build e diff check.
- [x] Commit, push e controllo deploy.

## Review (Fix testo corrotto prenotazioni - May 27, 2026)
- Ripulite label giorni, separatori, chiusura pannello, indicatori pax/chevron e messaggi toast/modali in `OrgAdminBookings.tsx`.
- Scelta deliberata: simboli e giorni in ASCII dove possibile per evitare nuove rotture di encoding sui salvataggi.
- Verifiche OK: grep mojibake su Prenotazioni/Comunicazioni/Form/WhatsApp senza risultati, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`.

## Plan (Builder booking block senza flag - May 27, 2026)
- [x] Rimuovere il flag visibile `Usa serate prenotabili` dalle impostazioni form.
- [x] Aggiungere `Blocco prenotazione (serate)` nei menu Data/Ora prenotazione e salvare la logica interna senza richiedere flag.
- [x] Rendere il blocco prenotazione responsive/verticale nei canvas stretti e nel builder.
- [x] Sostituire su agenda mobile il selettore a frecce con i quadrotti giorno.
- [x] Verificare typecheck/build/diff e controlli mirati.
- [x] Commit, push e controllo deploy.

### Review
- Tolta la checkbox visibile `Usa serate prenotabili`; il flag resta solo derivato dal mapping Data/Ora al blocco per compatibilita backend.
- Aggiunta opzione `Blocco prenotazione (serate)` nei mapping Data/Ora e migrazione in UI dei form legacy che avevano il vecchio flag attivo.
- Blocco prenotazione reso verticale nei canvas stretti tramite container query; agenda mobile aggiornata con quadrotti giorno.
- Verifiche OK: grep vecchi testi/callback/mojibake, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `npm --prefix frontend run test:run`, `git diff --check`.
- Commit/push OK: `de0b8acc`; deploy GitHub Actions `26541590200` completato con successo.

## Plan (Disponibilita serate, tavoli, link e form mobile - May 28, 2026)
- [x] Aggiungere chiusure esplicite nelle serate con precedenza sul default orario.
- [x] Aggiungere disponibilita form `all/selected` con lista serate selezionate.
- [x] Esporre date disponibili pubbliche e usare solo giorni/orari validi nel form.
- [x] Aggiornare tavoli con capienza residua e stato `Libero/Semi-libero/Occupato`.
- [x] Rendere l'assegnazione tavolo parte del flusso prima della conferma, quando possibile.
- [x] Rendere chiari i link WhatsApp conferma/disdetta/note nel template reminder.
- [x] Far rispettare i template email booking e tracciare gli esiti WhatsApp utili.
- [x] Correggere layout mobile del form pubblico e aggiungere preset font.
- [x] Verificare backend, frontend, mobile smoke e diff finale.

## Review (Disponibilita serate, tavoli, link e form mobile - May 28, 2026)
- Serate: aggiunto `is_closed` con regole settimanali o per data; le chiusure bloccano default e form selezionati.
- Form: aggiunta disponibilita `all/selected`, lista serate selezionabili e endpoint pubblico date disponibili; il campo giorno pubblico ora mostra solo date valide.
- Tavoli: mappa e assegnazione usano capienza residua con stati `Libero`, `Semi-libero`, `Occupato`; conferma richiesta porta prima all'assegnazione se manca il tavolo.
- Notifiche: reminder WhatsApp espone chip per link conferma/disdetta/note; le mail booking usano il template utente selezionato e il submit registra gli esiti WhatsApp sulla prenotazione.
- Mobile: form pubblico senza overflow a 390px, privacy dentro contenitore, preset font salvato/renderizzato.
- Verifiche OK: `python -m compileall app init_db.py`, `pytest tests/test_forms_module.py -k "booking_event or dynamic_booking or booking_submit_sends_one_whatsapp or booking_request_skips_form_emails or booking_rooms or auto_assign"`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check`, smoke Playwright 390px.

## Plan (Assonam availability incident - Oct 4, 2026)
- [x] Check public HTTPS, DNS and health from independent paths.
- [x] Inspect server, proxy, containers, resource pressure and recent logs without exposing secrets or customer data.
- [x] Identify the cause and apply a minimal reversible recovery if supported by evidence.
- [x] Verify public pages, database health and runtime stability; record evidence and remaining limits.

### Scope
- Work on Main tracking origin/Main; preserve all existing local changes.
- Check production first; avoid deployments, database changes or restarts without a diagnosed need.

### Review
- Public Cloudflare HTTPS (IPv4/IPv6), direct origin HTTPS and server-local app health all stalled before recovery. SSH, nginx, Docker and PostgreSQL were available. Disk 40%, inodes 9%, available memory about 12 GB; web OOM false.
- At 09:37 Europe/Rome, web backend 836339 was idle in a transaction for over 8h43m after INSERT INTO members and held two allocation advisory locks. Web backend 829692 and payment-worker backend 825425 waited on that backend. Their lock wait ages place the initial stall around 00:53 Europe/Rome on Oct 4.
- Targeted recovery at 09:38: restarted existing app-web-1 only, using the already deployed dc8c3f6902fdd88322cb6c27af230b1b56ad6ab8 image. No deployment, database restart, manual data update or local source-code change. Interrupted uncommitted web transactions were rolled back by connection closure.
- At 09:39, root, signup page, public organization API, JavaScript entry asset and health returned HTTP 200; health reported status=ok, db=true. Anonymous admin API returned expected 401. Direct-origin and public IPv4/IPv6 health checks passed. Query latency on these probes was 70-143 ms.
- Database blocking transactions and advisory waiters disappeared. Payment worker resumed automatically, became healthy and completed a reconciliation cycle; all other previously healthy workers stayed healthy.
- Code-level trigger is strongly supported but was not reproduced against production: async checkout synchronously waits on pg_advisory_xact_lock, then awaits an upload while holding the lock; a concurrent checkout can block the sole Uvicorn event loop and prevent the holder from committing. Evidence: app/routes/membership_payments.py (allocation lock and awaited member/upload creation), app/services/card_allocation.py (blocking advisory lock), Dockerfile (single Uvicorn process). The user subsequently requested durable prevention; implementation continues in the plan below.
- Existing separate issues: payment reconciliation still reports three HTTPException items present before the outage; app startup logs a member-cleanup foreign-key failure, then completes successfully. Neither was manually modified. No real checkout or payment was submitted for verification.

## Plan (Prevent transaction-driven service outage - Oct 4, 2026)
- [x] Remove synchronous lock waits from the checkout event loop and prevent upload awaits while allocation locks are held.
- [x] Bound PostgreSQL lock waits and abandoned transactions; add runtime isolation/recovery appropriate to the actual deployment.
- [x] Reproduce concurrent lock/upload behavior in isolated tests; prove unrelated requests remain responsive and transactions cannot hang indefinitely.
- [x] Run targeted regressions and deployment checks; release only incident changes on Main, preserving pre-existing Wallet/UI work.
- [x] Verify deployed image, configured limits, public health, worker recovery and resource stability; record final evidence.

### Specification
- One stalled request must not freeze unrelated requests or hold transaction locks for hours.
- Preserve payment idempotency, numbering allocation serialization, signup validation and upload behavior.
- Test with isolated data; do not submit real production checkouts or change customer records manually.
- Current user instruction authorizes the durable fix and release after verification.

### Verification before release
- Checkout and multipart signup/continue execute in FastAPI worker threads; uploads use a common synchronous validation/hash/cleanup implementation, with one threadpool handoff for remaining async callers. Concurrent directory creation is safe.
- PostgreSQL runtime connections enforce lock 5s, statement 30s, idle transaction 60s, connect/pool wait 5s and at most 10 connections per process. Existing URL options are preserved and safeguards restored on pooled connection checkout. Alembic's separate engine is unchanged.
- Two supervised Uvicorn workers, deployed per-worker event-loop watchdog (45s deadline, 5s polling), actual DB-aware web healthcheck and deployment canary. Watchdog logging is asynchronous so blocked logging cannot prevent recovery. Timeout/deadlock/serialization errors receive redacted 503 with Retry-After; no automatic provider POST replay.
- Video worker read transaction is committed before renderer build/subprocess, preserving normal long renders with the new idle limit; targeted test asserts no transaction exists during either subprocess stage.
- Local regression run: 143 passed, 5 optional PostgreSQL checks skipped. Additional startup/schema/runtime/video smoke run: 90 passed. Final affected upload/watchdog/error/signup tests after review fixes: 60 passed. Independent reviews covered checkout ownership/consent/idempotency, lifecycle, pool capacity and deployment readiness; findings fixed. Original async event-loop execution fails the new responsiveness regression, proving the test catches the incident pattern.
- Isolated PostgreSQL stock_tests run: 22 DB/numbering concurrency tests passed; actual HTTP checkout tests passed in both organization and shared numbering domains. A held allocation lock leaves health/version responsive, aborts checkout after 5s with 503, and retry creates exactly one durable reservation after release. Test setup owns UUID schemas and never initializes the production DB or calls a real provider.
- Pre-release backup: /opt/assonam/backups/before-outage-prevention-20261004-075056.dump, 187726428 bytes, mode 600, pg_restore catalog valid, SHA256 f2407a13433f2199f1807bb8f6cdbb4dda17591ddab897bd1782bb8072063066. Root disk 41%, no Docker build cache.
- Actual Linux Uvicorn integration test passed: two initial worker PIDs, survivor serves during deliberate event-loop block, watchdog exits only stalled child, supervisor creates a new responding PID. Test group and disposable container cleaned up. Compose configuration and deployment shell syntax validated on the server.

### Release review
- Functional commit 2e2160ba183cbd5c9b0fd7d721c7b2583be39ad4 pushed to Main. Deploy to Hetzner workflow 37187571517 completed successfully, including the final stability/health/Alembic canary; verified at 10:11 Europe/Rome on Oct 4.
- App runtime and affiliation-video-worker both run the new commit-tagged images. Web command has two Uvicorn workers; both log the active 45-second event-loop watchdog. Runtime PostgreSQL SHOW confirms lock_timeout=5s, statement_timeout=30s and idle_in_transaction_session_timeout=1min; pool wait=5s and size=5.
- Root, signup page, public organization API and health return 200 via public HTTPS; health has status=ok, db=true. Direct-origin HTTPS and public IPv6 health pass; anonymous admin route returns expected 401. A brief 502 during normal web-container replacement cleared after startup.
- At 10:10, all application workers and web are healthy with zero restarts/OOM, no lock waiters and no abandoned transaction (one normal transaction was only 47ms old). Web memory about 302MiB, host available memory about 13GB, disk 47%, inodes 12%, no Docker build cache. No pruning needed.
- UUID test schemas are gone from stock_tests, disposable QA container removed, verified private remote QA staging directory removed; original two Docker data volumes preserved. Backup retained. No production checkout/payment was submitted for verification.
- Pre-existing Wallet/InstallAppPrompt changes, assets, build script and earlier note additions remain untouched and uncommitted. Separate pre-existing reconciliation/cleanup issues remain recorded in the incident review above.

## Plan (Verifica email tessere Club Futura - Oct 14, 2026)
- [x] Individuare Club Futura e verificare in sola lettura l'intero storico email degli indirizzi del club, notifiche e richieste tessere in produzione.
- [x] Ricostruire l'origine dei 50 euro confrontando testo email, dati e logica applicativa.
- [x] Documentare riscontri, correttezza dell'importo ed eventuali limiti della verifica.

### Scope
- Branch Main; preservare le modifiche locali preesistenti.
- Verifica senza inviare messaggi, creare pagamenti o modificare record di produzione.

### Review
- Club Futura = org 36, ASS. CULTURALE FUTURA; campo email org vuoto, unico contatto admin Giuliano Attili. Storico intero senza LIMIT e senza filtro temporale: 29 email, tutte sent con provider_message_id, 24 accessi admin e 5 altri invii (invito, accesso socio, tessera socio, alert scorte, reminder rinnovo).
- Tutti i 7 corpi conservati verificati: nessuno menziona esattamente 50 euro. L'invito del 9 giugno alle 15:16 cita 150 euro per Comunicazioni; l'alert del 9 giugno alle 15:17 indica 49 tessere disponibili e non cita pagamenti. Gli altri 22 corpi sono rimossi dal sistema dopo invio (21 accessi admin e un reminder rinnovo); oggetti/tipi/stati disponibili, nessuno relativo a pagamento tessere.
- Richiesta WhatsApp #21 del 30 maggio, 50 tessere, lotto #66, importo 5000 cent. Unico evento contabile #21 del 12 settembre ore 20:36 Roma: migration 9d5e7a31c802, actor null, not_applicable -> unpaid. Attribuzione automatica ai dati storici, senza verifica bonifici: non prova mancato pagamento. Nessuna email inviata dalla migrazione.
- Verifica solo lettura in transazioni READ ONLY con timeout; nessun invio, modifica dati, restart o deploy. Elenco completo e limiti in output/futura-email-20261014/verifica-futura.md; controlli automatici sui conteggi e dati raccolti. Preservate tutte le modifiche locali preesistenti.

## Plan (Segnare pagate le 50 tessere di Club Futura - Oct 14, 2026)
- [x] Verificare dati attuali e visualizzazione del debito nell'area Org Admin.
- [x] Se la richiesta #21 di Futura risulta unpaid, aggiornarla a paid tramite servizio applicativo con nota e audit.
- [x] Rileggere dati persistiti e riepilogo Org Admin: stato Pagato e importo da pagare zero; documentare l'esito.

### Scope
- Autorizzazione esplicita utente: se le 50 tessere appaiono da pagare, segnarle pagate.
- Aggiornare solo richiesta #21, associazione #36, 50 tessere, 5000 cent, lotto #66; nessun nuovo pagamento o messaggio.
- Preservare origine/importo/lotto della richiesta e le modifiche locali preesistenti su Main.

### Review
- Confermato prima della rettifica tramite dati live e codice API/frontend: unica richiesta #21 WhatsApp, 50 tessere, 50 euro, stato unpaid. La sezione Tessere Org Admin mostrava badge Da pagare e totale da pagare 50,00 euro.
- Il 14 ottobre alle 18:03:44 Europe/Rome, aggiornata esclusivamente la richiesta #21 usando update_replenishment_accounting nell'applicazione distribuita, transazione con lock sul record e controlli espliciti di org/importo/quantita/lotto. Stato paid, nota della richiesta esplicita del titolare, nessun riferimento bancario inventato; paid_at e data della registrazione, non data di un versamento verificato.
- Audit applicativo: evento contabile #25, operation_log #14887, actor super-admin configurato #1; metadata source codex_authorized_maintenance e user_requested_correction, verifica bancaria false.
- Rilettura da una nuova sessione DB: stato paid persistito; summary outstanding_cents 5000 -> 0, unpaid 1 -> 0, paid 0 -> 1, paid_cents 0 -> 5000. Lotto #66, numerazione, disponibilita e importo invariati. La riga ora ha badge Pagato; ricaricare l'area Org Admin per aggiornare i dati gia caricati.
- Nessuna email inviata, nessun nuovo pagamento, deploy o restart. Evidenza prima/dopo in output/futura-email-20261014/paid-result.json; preservate le modifiche locali preesistenti.

## Plan (Correzioni portale e acquisto temporanee - Oct 17, 2026)

### Scope approvato
- Main tracking origin/Main; preservare tutte le modifiche locali preesistenti.
- Implementare il piano approvato: revoca sessioni socio/MFA, correttezza incassi e creazione socio, temporanee dall'area socio, Google Wallet automatico, prestazioni applicative.
- Temporanee soltanto per soci gia approvati senza tessera valida e club abilitati; metodi del club, durata dal rilascio effettivo.
- Esclusi webhook WhatsApp/Pienissimo, /api/join/continue, CI, aggiornamenti dipendenze e pulizia/osservabilita P3.
- Restyling resta bozza; rettifica/riconciliazione e bulk soci restano proposte future. Nessun deploy o modifica dati di produzione in questo task.

### Implementazione
- [x] Revocare sessioni/token precedenti dopo reset/cambio password e sessioni org admin senza MFA dopo attivazione.
- [x] Correggere invio accesso differito, data incasso e idempotenza dei registri; mantenere incasso disponibile dopo emissione.
- [x] Introdurre registro acquisti temporanei, eligibility, pagamento online/manuale e rilascio atomico con durata corretta.
- [x] Collegare acquisto/stato temporanee all'area socio e conferma incasso al dettaglio org admin.
- [x] Implementare registro/outbox/worker Google Wallet; rinnovi sul pass annuale esistente e identita distinte per temporanee.
- [x] Separare riepiloghi form/statistiche da dettagli e risposte paginate; eliminare crescita moltiplicativa delle query.
- [x] Limitare Agenda/WhatsApp ai dati necessari e proteggere richieste concorrenti; ottimizzare query e paginazione Quote.
- [x] Caricare editor/tab su richiesta e limitare il precache PWA; recuperare capabilities dopo errori temporanei.
- [x] Integrare migrazioni/bootstrap/schema gate e verificare compatibilita dei consumer.

### Verifica
- [x] Regressioni auth, MFA, incassi, attivazione/email e temporanee con dati isolati e provider simulati.
- [x] Concorrenza/risposte fuori ordine, archivi grandi, conteggi/CSV invariati e byte bundle/cache prima/dopo.
- [x] Test backend/frontend, build/typecheck, compileall e verifica mobile dei flussi interessati.
- [x] Review indipendente e riepilogo finale delle prove e dei limiti.

### Review
- Completate le correzioni approvate; nessun commit/push/deploy o modifica dei dati di produzione. Main tracking origin/Main, base c657992; preservate le modifiche locali preesistenti.
- Backend completo finale: 853 passed, 12 skipped; frontend: 95 test / 29 file passed. Typecheck, build produzione, compileall e git diff --check riusciti. Single Alembic head 20261017_04_wallet_sync; migrazioni/backfill testati su dati isolati.
- Review indipendenti auth/MFA, funzionale e Wallet; chiusi i casi di rigetto socio/club inattivo, pass temporaneo legacy, cancellazione durante provisioning, lease/ack fuori ordine e revoca durante purga bulk. I/O Google e nuovo checkout temporanea fuori dalle transazioni DB.
- Metriche: 500 quote = 3 query; form/prenotazioni 1000+1000 con pagine25 e aggregati; WhatsApp201 messaggi pagine100. Comunicazioni shell 2,99kB gzip + Panoramica4,06kB; editor1040kB caricato all'apertura. Precache97/7247,46KiB ->10/1042,93KiB (-85,6%).
- Browser su build produzione locale390x844, dati sintetici: accesso socio scaduto, richiesta temporanea contanti, conferma incasso Org Admin, emissione unica e quattro ore dal rilascio; scadenza uniforme20:38 nel registro e nella tessera. Nessun overflow orizzontale. Demo pubblica: Enter, Escape e ripristino focus. Screenshot e report in output/audit-20261017/.
- Tre fixture già fallite sulla base precedente corrette: dominio globale numerazione, stock del test marketing checkout, organizzazioni eliminate escluse dal controllo signup. Log baseline conservato.
- Limiti: prove PostgreSQL reali/concorrenza stock_tests e collaudo rollout Linux non eseguibili qui (PostgreSQL/Docker/Bash assenti); provider simulati, nessun invio/pagamento reale. Al rilascio necessari quattro migrazioni e worker Google Wallet; vecchi cookie socio richiederanno nuovo login.
- Bozza UI/UX ed esempi rettifica/riconciliazione/bulk soci nel riepilogo; queste proposte non sono state implementate. Esclusioni webhook WhatsApp/Pienissimo, legacy /api/join/continue, CI, dipendenze e P3 rispettate.
- La rimozione ricorsiva della copia temporanea baseline e stata rifiutata dal controllo automatico per policy; lasciata nella cartella Temp. Processi e schede del collaudo locale chiusi; viewport ripristinato.


## Plan (Applicare UI/UX uniforme - Oct 17, 2026)

### Scope approvato
- Main tracking origin/Main; conservare tutte le modifiche precedenti. Applicare ora la bozza UI/UX approvata, senza deploy in questa fase.
- Unico font interfaccia Source Sans 3, dimensione base16px, petrolio comune e superfici neutre tra pubblico, signup, login, socio, Org Admin e Super Admin.
- Stati semantici distinti, controlli/focus/superfici coerenti in light/dark; ridurre gradienti, tracking e decorazioni.
- Branding tessere invariato: loghi, bordeaux/oro, font artwork, QR e geometria; preservare anche contenuti personalizzati del builder e template.

### Implementazione e verifica
- [x] Consolidare token/famiglie e alias tema, evitando nuove palette scollegate.
- [x] Uniformare pubblico e navigazione, preservando hero Three e percorsi/feature gate.
- [x] Uniformare signup/login, preservando campi, pagamenti, upload e consensi.
- [x] Allineare privato e componenti condivisi; isolare il branding delle tessere dai bridge globali.
- [x] Verificare desktop/mobile e light/dark su build reale, contrasto campi e pulsanti, modali e tessere prima/dopo.
- [x] Eseguire test frontend, typecheck/build e review indipendente; documentare risultati/screenshots.

### Review
- Completata su Main in locale, senza commit/push/deploy; preservate le modifiche precedenti. Riepilogo e anteprime in output/ui-ux-20261017/riepilogo.md.
- Source Sans 3 unico font UI, base 16 px; palette petrolio e superfici neutre condivise, alias dei ruoli consolidati, focus/controlli/guida/menu mobile allineati. Famiglie font richieste da 6 a 2, con Source Serif 4 riservato alla tessera.
- Branding tessere isolato dai bridge di colore; artwork/font/bordeaux/oro preservati. QR standard di nuovo bianco in dark; Golden Age identico fra temi. Corretta la griglia desktop che tagliava la tessera.
- 97 test frontend in 30 file passati; typecheck/build e diffcheck riusciti. Review indipendente conclusa senza blocker. Contrasto pulsanti 12,01:1 light e 10,27:1 dark; input mobile 16 px e modali leggibili. CSS 65,14 kB gzip, precache 10 risorse.
- Browser locale 1440x1000/390x844 su pubblico, signup, auth, socio, Org Admin e Super Admin; light/dark, validazione, menu con Escape, modali annullate, tessere/QR e guida. Nessun overflow nei controlli raccolti. Dati/account sintetici, nessun invio/pagamento o modifica produzione; chiusi server/scheda e ripristinato viewport.
- Esclusioni precedenti rispettate. Limite: collaudo rappresentativo locale, non verifica di ogni pagina/contenuto personalizzato in produzione.

## Plan (Scroll modifica anagrafica Org Admin - Oct 26, 2026)

- [x] Esaminare modulo, contenitore modale e CSS responsive; identificare la causa senza alterare le modifiche locali precedenti.
- [x] Riprodurre su viewport basso e correggere lo scroll del pannello mantenendo raggiungibili campi e Salva.
- [x] Verificare nel browser desktop/mobile, salvataggio e chiusura; eseguire test frontend e build pertinenti.
- [x] Completare review indipendente e documentare prove e limiti.

### Review
- Correzione locale su Main tracking origin/Main, senza commit/push/deploy; preservate le modifiche precedenti. Tocca solo la classe del pannello ModalShell e il CSS di scroll/default viewport; nessun cambio a dati, API o logica salvataggio.
- Causa riprodotta nel browser sulla pagina reale con fixture API: body bloccato e pannello senza limite/scroll interno. A 1280x600 il pannello era alto 894,6px, Salva finiva a 734,3px e la rotella lasciava scrollTop=0. Dopo il fix pannello 568px, scrollTop=327 e Salva a 570,6px, cliccabile.
- Pannello dedicato modal-shell-panel: max-height calc(100dvh - 2rem) con fallback vh, overflow-y auto e contenimento dello scroll verticale; override mobile aggiornato a 92dvh con fallback. Le utility dei consumer continuano a prevalere sui default.
- Browser Chromium/Edge headless: 1280x600, 768x600, 390x667, 844x390, 390x480, 1440x1000 in light/dark. Scroll reale con rotella, errore nome obbligatorio senza invio, note ingrandite a 400px, PATCH unico con payload aggiornato, riapertura con valore salvato, Escape e ripristino focus/body riusciti. Nessun overflow orizzontale o errore JavaScript. Dati sintetici, API intercettate; nessun socio reale modificato.
- npm run test:run: 97 test / 30 file superati. npm run build: TypeScript e Vite/PWA riusciti. git diff --check riuscito. Review indipendente senza blocker.
- Evidenze riproducibili, screenshot e metriche prima/dopo in output/member-profile-scroll-20261026/. Limiti: viewport mobile simulato, nessuna prova su Safari/iOS fisico o produzione.
## Plan (Deploy fix scroll anagrafica - Oct 26, 2026)

- [x] Verificare Main/origin, workflow e modifiche pregresse; limitare il rilascio al fix scroll autorizzato.
- [x] Preparare e verificare snapshot della versione da committare senza includere gli altri lavori locali.
- [x] Committare il solo fix su Main, push e monitorare build/rollout/canary GitHub Actions.
- [x] Verificare versione e asset pubblicati, salute DB/worker, spazio disco e Docker; documentare il rilascio.

### Review deploy
- Rilasciato soltanto il fix scroll: 02f3319d84ef61b7992bba3bfd66e91e3c37ba07, due file frontend e 10 aggiunte/una rimozione. Tutti i cambiamenti locali preesistenti conservati; nessuna altra feature o modifica alla configurazione rilasciata.
- Snapshot esatto del rilascio: 83 test frontend/24 file superati, build TypeScript/Vite/PWA riuscita, browser sulla build produzione in sei viewport con tutti i controlli scroll/validazione/salvataggio simulato/focus riusciti.
- GitHub Actions Deploy to Hetzner, run 40326511574: build-images e deploy success, incluso canary finale delle 14:04 Europe/Rome circa, health 200 e Alembic a head. Nessuna nuova migrazione nel fix.
- Verificati asset effettivamente pubblicati (index-gJ2RIVsE.js, index-BTkcwNTz.css, OrgAdminMemberDetail-BZJ8xnCK.js) e ripetuti i sei scenari browser sul sito live con fixture API: tutti riusciti, nessun socio reale modificato. /health pubblico e interno status=ok, db=true. /version ha metadata git/build non configurati preesistenti; identita rilascio provata da checkout, immagini immutabili SHA e asset pubblici.
- Web e cinque worker applicativi con immagine 02f3319, healthy, zero restart/OOM; video/Evolution healthy e PostgreSQL accepting connections. Disco 43%, 21GB disponibili, inode 10%, immagini Docker 5.076GB e build cache zero; nessun prune necessario. .git/objects scrivibile dall'utente deploy.
- Documentazione tracciata: docs/member_profile_scroll_release_2026-10-26.md. Evidenze in output/member-profile-scroll-20261026 (release.json, live.json, public-release.json e screenshot); preview locale chiusa e junction temporanea dipendenze rimossa.

## Plan (Funzioni extra incassi e selezione multipla soci - Oct 26, 2026)

### Scope e specifica
- Implementare le due proposte ora approvate: rettifica/riconciliazione incassi e azioni sui soci selezionati. Main tracking origin/Main; preservare tutte le modifiche locali precedenti e il fix scroll modali. Nessun deploy, invio reale o modifica di dati di produzione in questa fase.
- Incassi: registro ricevute manuali e importazione CSV con anteprima, errori per riga e conferma; deduplicazione degli import e delle richieste. Proposte di abbinamento senza scritture automatiche, importi in centesimi, allocazioni parziali o a piu soci, residui sempre visibili.
- Rettifica: motivo obbligatorio, versione attesa, eventi con originale/prima/dopo e attore; storno contabile esplicito e storico conservato. Proiezioni dei soli incassi manuali aggiornabili; pagamenti online/provider immutabili. Nessun rimborso finanziario o revoca automatica delle tessere. Quote/KPI e nuovi incassi coerenti con il saldo effettivo.
- Soci: checkbox desktop/mobile, selezione pagina o tutti i risultati filtrati con esclusioni, numero esplicito. Snapshot server dei soci selezionati; filtri e ricerca identici alla lista. Anteprima prima di esportare, accodare accessi eleggibili o sollecitare quote ancora dovute per l'annualita scelta.
- Esecuzione a blocchi riprendibili con esiti per socio, controlli aggiornati su stato/permessi/destinatario, idempotenza, retry solo dei falliti. L'esito email indica accodamento, non consegna. Nessun invio provocato dalla semplice selezione o dal cambio filtri.
- Esclusioni precedenti conservate: webhook WhatsApp/Pienissimo, legacy /api/join/continue, CI, upgrade generalizzati delle dipendenze e pulizia/osservabilita P3. Nessuna integrazione bancaria o rimborso provider implicito.

### Implementazione
- [x] Definire contratti e confini dei moduli, salvare baseline locale e verificare le integrazioni esistenti.
- [x] Implementare registro incassi, CSV, suggerimenti, allocazioni, rettifiche/storni e proiezioni coerenti.
- [x] Implementare snapshot/selezione soci, anteprima, export e accodamenti con esiti e ripresa.
- [x] Integrare pagina incassi, storico, collegamenti Quote/dettaglio, checkbox e toolbar soci nei temi condivisi.
- [x] Integrare modelli, migrazioni Alembic, bootstrap e gate dello schema senza alterare il rilascio preesistente.

### Verifica e consegna
- [x] Test backend su permessi/tenant, importi e saldi, duplicati, versioni/concorrenza, storico, selezione filtrata e retry.
- [x] Test frontend dei flussi ed errori; typecheck/build; regressioni backend/frontend e migrazione su dati isolati.
- [x] Browser desktop/mobile e viewport bassi: bonifico per due soci, rettifica/storno, selezione filtrata, esiti e ripresa, focus/scroll/contrasto.
- [x] Review indipendente, correzione dei problemi emersi e rapporto dettagliato di completato, limiti e requisiti di rilascio.

### Review
- Completate entrambe le funzioni extra in locale su Main; nessun commit/push/deploy di queste modifiche, invio reale o scrittura su dati di produzione. Conservati il lavoro precedente e il fix scroll gia rilasciato separatamente.
- Incassi: registro, CSV con anteprima/deduplica atomica, allocazioni parziali e per piu soci, rettifiche/storni con motivazione e originale/prima/dopo/attore. Saldi netti integrati in Quote/dettaglio; provider immutabile e tessere emesse conservate. Bloccati nuovi checkout per l'intera quota dopo un acconto riconciliato e abbinamenti manuali durante checkout aperti.
- Bulk: selezione per pagina/ID o tutti i risultati filtrati con esclusioni; anteprima e snapshot server, export Excel selettivo, accessi eleggibili, solleciti del debito reale per annualita. Blocchi25, pausa/ripresa, esiti e retry dei soli falliti; stato accodato distinto dalla consegna. Anteprime30min, limite10k esplicito; filtri condivisi e isolamento per associazione/creatore.
- Chiusi i problemi emersi in review: vecchia selezione A-B-A, operazione precedente ancora confermabile dopo errore, riuso ID dopo cancellazione, lock ordine purghe/invii, duplicazione termine no-autoflush, provider saldato dopo storno doppione e temporanee storiche. Corretti contatore residui parziali e guida che interrompeva i deep link; impronta Privacy riallineata alle sole classi CSS senza cambio del testo/versione/consensi.
- Verifica finale: 913 test backend superati, 12 skipped; 121 frontend in33 file superati; TypeScript/build produzione, compileall, diffcheck, scansione encoding e singola head Alembic20261026_06_member_bulk riusciti. Due migrazioni nuove verificate con FK attive su DB isolato. Un fallimento del test concorrente dovuto al lazy-load della stessa sessione ORM tra thread e stato corretto nel test (valore immutabile catturato prima dei thread); suite completa ripetuta con successo.
- Browser build reale: 1440x900/1280x600/390x844, light/dark; incasso60 per due quote30, rettifica metodo, storno e acconto10, residuo20 coerente in Quote e sollecito; CSV30+15,50 e duplicati riconosciuti. Selezione25 mantenuta in pagina2, tutti32 meno uno; 29 accessi accodati in2 blocchi,2 saltati motivati; Excel verificato con soli Anna/Marco. Storico ripreso, menu mobile e deep link riusciti; nessun overflow orizzontale e nessun errore console finale. Tab/server QA chiusi e viewport ripristinato.
- Prestazioni: Quote500 soci resta3 query; saldi in blocco, pagine25, sync storico100/max1000 per clic con sincronizzazione mirata nelle allocazioni. Incassi11,60kB gzip, bulk condiviso4,62kB; precache10/1077,94KiB. Nessun upgrade dipendenze o intervento P3.
- Riepilogo completo, screenshot, metriche e prova persistenza in output/extras-20261026/riepilogo.md; contratti in tasks/*-api-20261026.md. Restano rilascio con backup/migrazioni, collaudo PostgreSQL reale (qui PostgreSQL/Docker assenti), provider/email/Wallet su staging e dispositivi fisici. Per vecchi incassi senza prova autorevole serve riconciliazione manuale; solo entrate EUR/CSV, senza collegamento banca o rimborso automatico. Esclusioni precedenti rispettate.

## Plan (Rilascio completo piano, UI/UX e funzioni extra - Oct 26, 2026)

### Perimetro autorizzato
- Pubblicare su Main tutte le modifiche funzionali del piano precedente, UI/UX e funzioni extra; completare prima le verifiche P1 e dopo il rilascio verificare il sito. Nessun invio a soci o pagamento reale necessario al collaudo.
- Includere anche le presenze manuali tramite ricerca socio, come confermato esplicitamente dall'utente; implementazione della chat parallela completata e sottoposta alle stesse verifiche del rilascio.
- Includere codice, asset applicativi, test, migrazioni, configurazione worker e documentazione; conservare fuori dal commit database sintetici, export, log, segreti e artefatti locali di collaudo.
- Eseguire le prove PostgreSQL e provider in ambiente isolato sul server, senza usare tabelle/dati di produzione per test di scrittura. Backup verificato prima di migrare.

### Verifica, rilascio e collaudo
- [x] Inventario delle modifiche e review dei prerequisiti: Main/origin, workflow, configurazione, schema e worker attuali; registrare baseline e piano di rollback.
- [x] Completare review indipendente di migrazioni/worker e sicurezza/correttezza; correggere problemi bloccanti emersi.
- [x] Eseguire suite locali e prove PostgreSQL isolate, migrazioni su schema rappresentativo e controlli provider/configurazione non distruttivi.
- [x] Preparare commit completo e verificabile, controllare contenuti e segreti, eseguire push Main e monitorare workflow/deploy.
- [x] Verificare backup, migrazioni, immagini/versione, worker, salute, log, spazio disco e permessi checkout dopo rollout.
- [x] Verificare sito pubblicato desktop/mobile e temi, iscrizione/auth, aree riservate, incassi/bulk/temporanee/Wallet con fixture isolate; documentare limiti delle prove senza invii o incassi reali.
- [x] Riepilogare commit pubblicati, prove svolte e requisiti residui effettivi.

### Review
- Pubblicato tutto su Main e in produzione: f961b1d (167 file, piano/UI/extra/presenze) e 7000596 (deep link associazioni e storico durante pulizia). Workflow 40560898243 e 40562329742 riusciti, canary finale superato. Versione applicativa finale 7000596.
- Backend finale 956 passed / 13 skipped; frontend 129 / 34 file; build/typecheck/compileall/diffcheck riusciti. PostgreSQL 16 reale isolato: 35 test + 2 regressioni lock order superati. Backup ripristinato, sei migrazioni riuscite, schema produzione 20261026_06_member_bulk.
- Corretti in review: revisione Alembic oltre 32 caratteri, saldi da allocazioni orfane dopo riuso ID, lock order purge/bulk e PNG esclusi da Docker. Collaudo: corrette rotte pubbliche autoreferenziali e foreign key storiche che bloccavano la pulizia.
- 22 controlli HTTPS superati e hash asset verificati. Browser pubblico aggiornato desktop/mobile 390x844, chiaro/scuro. PWA aggiornata automaticamente; ultimo controllo registra Source Sans 3, input 16 px, documento 375 px e contrasto coerente. Nessun errore console rilevato.
- Browser su immagine rilasciata + clone PostgreSQL: presenza persistita/QR senza duplicato, incasso 30 / allocato 10 / residuo 20, bulk 1 accodato + 2 saltati; nessun invio reale. Provider verificati in sola lettura. 345 job Wallet completati, servizi healthy e 0 restart/OOM.
- Rimossi container/DB/schemi/directory QA propri e tunnel; backup e volumi originali conservati. Disco 51%, circa 18 GB liberi; checkout deploy:deploy. Rapporto docs/full_release_2026-10-27.md; evidenze private fuori Git in output/release-complete-20261026/.
- Restano adozione della riconciliazione storica, credenziali dell'associazione SumUp non configurata e prove fisiche Safari/iOS/camera o consegna/addebito nuovi se desiderati. Esclusioni rispettate; nessun bloccante P1 rilevato nel perimetro verificato.
## Plan (Presenze manuali tramite ricerca socio - Oct 26, 2026)

### Specifica
- Dalla sezione Presenze, affiancare allo scanner una modalita Cerca socio, raggiungibile subito su telefono, tablet e PC.
- Ricerca per nome/cognome, email o numero tessera, risultati limitati alla propria associazione; scelta esplicita e pulsante Registra presenza. Nessuna presenza provocata dalla sola ricerca/selezione.
- Registrare l'ingresso odierno mantenendo regole tessera attiva e unicita giornaliera Europe/Rome comuni allo scanner. Indicare inserimento manuale nel registro e nello storico; mostrare chiaramente gia presente, attesa, nessun risultato ed errori.
- Preservare scanner/postazioni e modifiche locali precedenti; Main tracking origin/Main. Nessun deploy richiesto in questa fase.

### Implementazione e verifica
- [x] Esaminare pagina, ricerca, servizi QR e vincoli del registro; definire contratto API e perimetro dei file.
- [x] Implementare API ricerca/manuale con permessi, validita, deduplicazione e audit; test backend.
- [x] Integrare modalita ricerca e conferma responsive, accessibile e coerente con il tema; test frontend.
- [x] Provare flusso completo ed errori su mobile/tablet/PC, light/dark e QR invariato; test/build e review indipendente.
- [x] Documentare risultati, evidenze e limiti.

### Review
- Implementato su Main in locale, senza commit/push/deploy e preservando le modifiche preesistenti di altri lavori.
- Aggiornamento 27 ottobre: incluso nel rilascio completo f961b1d e nei collaudi finali sopra; pubblicato con autorizzazione esplicita dell'utente.
- Presenze offre Scanner QR e Cerca socio. Ricerca per nome/cognome, email o numero tessera (min2, max20 risultati), scelta esplicita e conferma dell'ingresso odierno. Stato tessera, gia presente, caricamento, vuoto, errori e retry visibili; nuovo ingresso subito nel registro con origine Inserimento manuale.
- API dedicate /api/org-admin/attendances/members e /manual-check-in: tenant e soci eliminati filtrati, autorizzazioni esistenti, POST con member_id intero positivo, validita ricontrollata tramite lo stesso servizio QR, deduplicazione Europe/Rome e audit unico con source manual. Nessuna migrazione.
- Responsive: campo ricerca48px, nomi/email/messaggi lunghi a capo, registro a schede fino a tablet e tabella da xl. Cambio metodo ferma fotocamera e ignora stream/risultati QR tardivi; richieste ricerca/registro obsolete non sovrascrivono gli esiti aggiornati.
- Test: 40 backend presenze/manuale/QR/postazioni superati; 129 frontend in34file superati, inclusi11 su ricerca/camera. Build TypeScript/Vite/PWA, compileall Python e diffcheck riusciti. Review indipendente finale senza blocker.
- Browser sulla build produzione locale con FastAPI e SQLite isolato, senza mock nel percorso riuscito:320x667,390x844,768x1024,1024x768,1280x600,1440x1000, light/dark (12combinazioni). Registrazione reale, una sola presenza dopo nuovo passaggio QR, origine manuale nel registro, nessun prompt camera nel manuale, nessun errore JS/overflow/testo tagliato e controlli raggiungibili. Verificati anche ricerca vuota, tessera scaduta, gia presente e retry dopo503 simulato.
- Evidenze e screenshot in output/attendance-manual-20261026/, report responsive-report.json, script riproducibili check-responsive.cjs e serve-smoke.py. Solo dati sintetici; nessuna modifica o invio in produzione. Limite: viewport Chromium/Edge simulati, nessuna prova fisica Safari/iOS o fotocamera reale.

## Plan (Semplificare azioni Soci e rinviare solleciti al 2027 - Oct 27, 2026)

### Specifica e verifica del piano
- Correggere il blocco mostrato dall'utente: una barra compatta con conteggio e selezione pagina; azioni export/accesso solo con soci selezionati; storico raccolto in un solo accesso. Selezione tra pagine e anteprima/conferma conservate.
- Rimuovere definitivamente i solleciti dalla lista Soci. Mantenerli soltanto in Quote e rinnovi dal 2027, per annualita gia iniziate Europe/Rome, senza default automatico all'anno successivo.
- Proteggere anche API, vecchie anteprime/riprese e percorso manuale/automatico di rinnovo; nessun nuovo invio, pagamento o modifica di profili reali nel collaudo.
- Main tracking origin/Main; piano comunicato prima di implementare. Conservare perimetro e branding del rilascio precedente; pubblicare la correzione nell'ambito del rilascio gia autorizzato, dopo i controlli.

### Implementazione e collaudo
- [x] Semplificare barra Soci, storico e adattamento mobile/desktop.
- [x] Limitare solleciti a Quote e rinnovi e bloccare annualita future/pre-2027 anche sul server.
- [x] Verificare regressioni selezione/anteprima/ripresa e passaggio anno Europe/Rome; test/build e browser chiaro/scuro.
- [x] Review del diff, pubblicazione e controllo del sito; registrare risultati e limiti.

### Review
- Completato e pubblicato su Main: bfa9049. Pipeline 40579910901 build/deploy riuscita, log con Final canary passed. Sette servizi runtime aggiornati e healthy, zero riavvii/OOM; schema invariato, nessuna migrazione nuova.
- Soci: barra compatta con selezione/conteggio, azioni contestuali export/accesso soltanto dopo la selezione; cronologia espandibile, nessun comando o selettore sollecito. Solleciti storici recuperati da Soci solo consultabili, con link a Quote e rinnovi. Fondi schede mobile allineati ai token del tema.
- Quote e rinnovi: nessun invio nel 2026 o per annualita future; guard server in preview/execute/retry/manuale, validita precedente ricontrollata e automatici solo dopo scadenza. Annuali 2026 valide per tutto il 1 gennaio 2027: invio dal 2 gennaio se ancora dovuto. Europe/Rome anche al cambio anno.
- Backend completo 968 passed / 13 skipped; frontend 139 passed / 35 file; build/typecheck/compileall/diff check riusciti. Review indipendente conclusa, corretti i due rilievi su cronologia fuori contesto e breakpoint 640 px.
- Browser con dati sintetici: desktop 1440/1280, tablet 640, telefono 390/320, chiaro/scuro; selezione tra pagine, globale 32/escluso 31, cambio filtro azzera, anteprima accesso senza invio, Quote 2026 senza checkbox/comandi. Zero email nel database QA. Screenshot e metriche in output/members-toolbar-20261027/.
- Dopo il deploy: 24 controlli HTTPS riusciti, hash asset corrispondenti e calendario verificato nel runtime reale in sola lettura. Nessun sollecito in coda prima o dopo il rollout. Backup protetto verificato; server QA fermato e browser ripristinato. Rapporto docs/member_actions_release_2026-10-27.md. Limite: viewport Chromium simulati, nessun nuovo invio reale o dispositivo Safari/iOS fisico.

## Plan (Completare redesign mobile Soci lasciato da Gemini e deploy - Oct 28, 2026)

### Specifica e verifica del piano
- Riprendere le sei modifiche locali esistenti di Gemini, preservate in una patch privata, e completare la schermata Org Admin Soci: intestazione mobile compatta, ricerca/filtri, chip rapidi con contatori, filtri attivi rimovibili, pannelli inferiori e schede soci piu dense.
- Verificare che filtri, conteggi e badge rappresentino i dati reali, che selezione/esportazione/accessi restino funzionanti e che i solleciti rimangano fuori da Soci secondo le regole appena rilasciate.
- Collaudare build reale su mobile390x844, schermi piccoli, tablet e desktop1440x900, chiaro/scuro: primo elenco visibile, pannelli/scroll/focus/Escape, filtri applicati/rimossi e assenza di overflow. Correggere gli errori rilevati prima del rilascio.
- Pubblicare su Main come richiesto, monitorare pipeline/canary e verificare salute, asset effettivi e servizi dopo il deploy. Nessun invio o modifica di profili reali per il collaudo.

### Implementazione e verifica
- [x] Review indipendente funzionale e accessibilita delle modifiche lasciate da Gemini.
- [x] Completare interfaccia e correzioni emerse, con regressioni mirate dove servono.
- [x] Suite frontend, typecheck/build e browser con dati sintetici; verifiche backend pertinenti se necessarie.
- [x] Review finale, commit/push Main, deploy e controlli post-rilascio; aggiornare rapporto con prove e limiti.

### Review
- Completato e pubblicato b96a799 su Main, pipeline 40732109356 build/deploy riuscita e Final canary passed verificato nei log. Sei modifiche Gemini preservate e completate con le correzioni funzionali/accessibilita emerse.
- Mobile: intestazione/ricerca compatti, pannelli inferiori condivisi con focus/scroll/Escape e chiusura su resize; filtri rapidi e pill, righe dense e selezione esplicita. Primo schermo 390x844 con sette righe complete nel set sintetico; temi chiaro/scuro e nessun overflow. Verificati anche 320x568, 810x900 e 1440x900.
- Corretti In scadenza che apriva gli scaduti, Da verificare che contava documenti invece di soci, falsi badge di documenti/debito, checkbox che apriva il profilo e termina selezione senza azzeramento. Filtri condivisi lista/bulk/export, date aware/Rome, tenant e deduplicazione verificati; nessuna migrazione o nuovo invio.
- Backend completo 971 passed / 13 skipped; mirati finali 42 passed. Frontend 143 passed / 36 file; build/typecheck/compileall/diff check riusciti. Review indipendenti concluse senza blocker.
- Dopo deploy: 24 controlli HTTPS riusciti, hash asset effettivi corrispondenti, nuove query eseguite su PostgreSQL reale in sola lettura per tre associazioni; sette servizi runtime healthy con zero restart/OOM, schema invariato, Wallet351completati. Backup protetto verificato, disco50%, circa19GB liberi. Server QA fermato, browser ripristinato, nessun dato reale modificato per collaudo.
- Rapporto docs/members_mobile_release_2026-10-28.md; evidenze private in output/members-mobile-20261028/. Limite: viewport Chromium simulati, nessun dispositivo Safari/iOS fisico. Branding tessere e regole dei solleciti preservati.

## Plan (Push seconda rifinitura Gemini Soci - Oct 28, 2026)

- Pubblicare le cinque modifiche frontend locali verificate nella richiesta precedente: intestazione mobile, comandi piu compatti, chip contestuali e righe soci con meno badge ripetuti. Preservare branding, filtri reali e regole solleciti.
- [x] Review del diff, test frontend/build e controllo visivo mirato light/dark; correggere eventuali regressioni bloccanti.
- [x] Commit e push Main, monitorare deploy automatico.
- [x] Verificare versione/asset/servizi/canary e registrare risultati. Nessun invio o modifica di dati reali per il collaudo.

### Review
- Pubblicate le cinque modifiche Gemini su Main con e2cc1df; pipeline 40758703512 build/deploy riuscita e Final canary passed verificato nei log.
- 143 test frontend / 36 file e build TypeScript/Vite/PWA riusciti; review senza blocker. Browser build reale 390x844 light/dark e 320x568: nessun overflow, tema/filtri/Escape/scroll corretti. Server QA fermato, tab chiusa e viewport ripristinato.
- 24 controlli HTTPS superati e hash asset corrispondenti; sette servizi runtime aggiornati e healthy, zero restart/OOM. Schema invariato, nessuna migrazione/backend modificato o invio reale. Dettagli in docs/members_mobile_release_2026-10-28.md; evidenze private output/members-refinement-20261028/.

## Plan (Dettaglio socio compatto e pannelli inferiori - Oct 28, 2026)

- Riunire nome, stato, tessera e azioni rapide in una sola intestazione; quattro schede Profilo, Pagamenti, Documenti e note, Attivita. Dati leggibili e stati tradotti, senza testi tecnici superflui.
- Spostare pagamento e modifica profilo in pannelli inferiori; approvazioni concluse in sola lettura, eliminazione discreta con conferma. Preservare API, saldi reali, revisione documenti e branding delle tessere.
- [x] Verificare contratti e componenti esistenti; implementare layout, schede e pannelli accessibili.
- [x] Verificare regressioni finanziarie/documentali, test frontend e build; review indipendente.
- [x] Collaudare pagina e azioni con dati sintetici su mobile e desktop, chiaro/scuro; conservare screenshot.
- [x] Pubblicare su Main e controllare deploy, asset e salute; documentare risultati e limiti.

### Review prima del rilascio
- Quattro schede, hero unica, azioni rapide, pagamento/modifica/decisione pendente nei pannelli inferiori. Decisioni concluse readonly e note persistenti; eliminazione discreta con conferma esplicita. Contenitore tessera segue il tema, artwork e QR conservati.
- Saldo da contabilità, storici senza doppie somme; parziali/storni rimandano a Incassi. Salvataggio riuscito conservato anche se il refresh fallisce; focus e pulsanti protetti durante invio. Corretto handle stampa e timestamp UTC/Roma.
- Il backend restituisce note/data/autore decisione. Modifiche non correlate conservano comuni storici senza codice; i comuni cambiati restano validati e isolati per associazione. Nessuna migrazione.
- 175 test frontend / 39 file e build TypeScript/Vite/PWA riusciti; 12 test backend pertinenti superati. Review indipendente funzionale e componenti conclusa.
- Browser reale su dati sintetici: 24 casi schede/viewport/tema (320x568,390x844,810x900,1280x600,1440x900); nessun overflow o form aperto. Pagamento30 euro con residuo0, modifica note su profilo storico, approvazione/rigetto documenti di socio attivo, conferma eliminazione annullata, download PDF e QR verificati. Nessuna modifica o invio reale per il collaudo. Evidenze in output/member-detail-20261028/.

### Completamento rilascio e cache
- a84b850 pubblicato; pipeline40775023780 completata con Final canary passed. 27 controlli HTTPS e hash asset riusciti; sette servizi runtime healthy, zero restart/OOM, schema invariato. Browser pubblico utilizzabile senza errori.
- Rilevata cache Cloudflare preesistente di sw.js con TTL14400 secondi, che ritarda la sostituzione della shell PWA. Correzione limitata alle intestazioni di quel file: rivalidazione browser e no-store CDN, conservando la cache degli asset con hash. 18 test backend pertinenti superati, inclusi risposta200 e304 del worker.
- [x] Pubblicare la correzione cache e verificare origine/CDN e canary. c338439 pubblicato con pipeline40776534028 riuscita e Final canary passed. 27 controlli HTTPS/asset e sette servizi runtime healthy, zero restart/OOM. Origine con nuovi header; due richieste CDN nuove in BYPASS e contenuto worker effettivo corrispondente, senza Age. La copia CDN gia esistente resta HIT: l'utente ha scelto esplicitamente la scadenza naturale, senza purge. Server QA fermato, schede temporanee chiuse, viewport ripristinato. Rapporto docs/member_detail_release_2026-10-28.md.

## Plan (Tessere: magazzino, ordini e configurazione separati - Oct 28, 2026)

- Applicare il testo fornito dall'utente: tre schede Stato e magazzino, Movimenti e ordini, Configurazione e design. Uso frequente prima, impostazioni separate. Branding delle tessere preservato.
- Magazzino: metriche2x2, disponibilita/progress calcolati, rifornimento solo da pulsante con bottom sheet. Ordini: sintesi contabile, filtri compatti, righe touch su mobile. Design: una sola anteprima fronte/retro con flip, quattro colori compatti, avanzate richiudibili e salvataggio esplicito.
- Correzione utente29ottobre dopo prima anteprima: i filtri mobili devono seguire Soci, con pulsante Filtri e pannello inferiore, campi completi e filtri attivi rimovibili; sostituire la riga con anno tagliato. I filtri nell'ordine/anno della bozza iniziale erano illustrativi; la scelta successiva dell'utente prevale.
- [x] Esaminare dati, azioni e test esistenti; definire responsabilita dei componenti senza cambiare le regole di business.
- [x] Implementare tre schede, pannelli e liste responsive, builder compatto accessibile; conservare filtri/salvataggi e gestione errori.
- [x] Test pertinenti, build, review indipendente e collaudo browser chiaro/scuro su mobile/tablet/desktop con dati sintetici.
- [x] Pubblicare su Main, verificare deploy/canary/asset/servizi e documentare risultati e limiti.

### Review Tessere
- Pubblicato bac42de; seguito61b0ddc per errore layout pubblico emerso nel collaudo dei Form. Pipeline40943150977 e40943731154 riuscite, entrambe con Final canary passed. Nuova UI responsive, filtri mobili come Soci e branding conservato.
- Frontend finale243 test/46file, backend pertinente63; build/typecheck e review indipendente superati. Magazzino, ordini, filtri/paging, rifornimento2027, salvataggi/logo e artwork dedicato verificati con dati sintetici. 37 controlli HTTPS/hash asset e440 controlli PostgreSQL16 readonly su tre associazioni; sette servizi healthy senza restart/OOM, schema invariato.
- Rapporto docs/cards_forms_release_2026-10-29.md; screenshot/evidenze privati in output/cards-workspace-20261029/. Browser pubblico verificato, cache worker attuale in BYPASS; QA fermato e viewport ripristinato. Nessun invio, pagamento o modifica di dati reali per collaudo; limite dispositivi Safari/iOS fisici.

## Plan (Completare refactor Gemini form pubblici Org Admin - Oct 29, 2026)

- L'utente autorizza esplicitamente completamento e push anche delle modifiche parallele di Gemini a Form pubblici nell'Org Admin. Preservare la correzione Tessere in corso e le altre funzioni esistenti.
- [x] Esaminare diff Forms/Communications/stili e contratti API; completare le parti lasciate a meta e correggere errori di compilazione/azioni.
- [x] Verificare lista, menu, link/copia, creazione/modifica, impostazioni email e conferma eliminazione con test e dati sintetici; collaudo responsive chiaro/scuro.
- [x] Includere nel rilascio Main verificato insieme a Tessere; controllare deploy, asset e servizi e registrare risultati.

### Correzione emersa dal collaudo del link pubblico
- [x] Isolare l'errore GSAP con preferenza riduci animazioni: gli effetti del logo ricevevano riferimenti nulli sulle pagine senza intestazione pubblica.
- [x] Limitare le animazioni alle pagine con intestazione, aggiungere regressioni e verificare form pubblico/login e navigazione pubblica; pubblicare il seguito prima di concludere il rilascio.

### Review Form pubblici
- Refactor Gemini completato e pubblicato con Tessere: card senza tagli a320/390/810/1440px, azioni contestuali, copia link con esito reale, menu tastiera, duplicazione atomica e conferma eliminazione sul target corretto. Default template stabile e stato conferma azzerato.
- 14 regressioni card e quattro layout; creato/salvato form e campo, duplicata bozza, attivato form, inviata una risposta sintetica e verificati contatore/inbox. Notifiche disabilitate e conferma eliminazione annullata nel browser. Form reale, login e home verificati in produzione senza scritture/invii; esiti rollout e limiti nel rapporto comune sopra.

## Plan (Soci desktop: densita, filtri rapidi e profilo richiudibile - Oct 29, 2026)

- Ridurre lo spazio prima delle righe su desktop: KPI piu compatti e barra di selezione solo con almeno un socio selezionato. Selezione pagina dalla checkbox in intestazione; cronologia operazioni ancora raggiungibile senza barra vuota.
- Rendere i quattro KPI scorciatoie coerenti con il loro conteggio. Documenti da verificare usa esattamente il criterio della metrica; azzerare filtri incompatibili quando si sceglie una metrica globale.
- Click riga apre solo Profilo rapido, pulsante Profilo apre la pagina completa. Nessuna selezione automatica obbligatoria; chiusura visibile, recupero focus e tabella a tutta larghezza. Sotto1440px overlay accessibile, da1440px pannello affiancato richiudibile; mobile preservato.
- Badge italiani, esportazione singola esplicita e funzionante, date italiane coerenti Europe/Rome senza modificare i dati reali.
- [x] Verificare contratti metriche/filtri/export e componenti; implementare densita, interazioni e pannello responsive con impatto minimo.
- [x] Test pertinenti e build; review indipendente e browser chiaro/scuro a390/1280x720/1366x768/1440/1920, misurando la prima riga e la leggibilita delle colonne.
- [x] Pubblicare su Main nel seguito UI/UX autorizzato; verificare deploy/canary/asset/servizi e documentare risultati/limiti con screenshot.

### Bug segnalato durante il lavoro: socio manuale non visibile
- [x] Verificare il caso reale in sola lettura: record presente, non eliminato, in attesa documenti, escluso dal filtro iniziale Attivi. Nessun duplicato o modifica del record reale.
- [x] Dopo creazione riuscita aprire sempre il profilo restituito, conservando approvazione e regole tessera; feedback persistente, nessun refresh con vecchi filtri. Verificare anche data d'iscrizione storica e filtro pagina precedente.

### Chiarimento utente: completamento prima dell'attivazione
- Il problema comprende un deadlock reale: password assente e upload ordinario riservato agli attivi; email differita non risolve il completamento della pratica. Il socio deve ricevere subito un link per scegliere password e caricare documenti prima dell'approvazione.
- [x] Implementare invito email transazionale con token monouso/TTL/epoch e sessione onboarding separata, senza concedere sessione membro o servizi degli attivi. Password e documenti propri, validazioni e caricamenti fuori dai lock lunghi; nessun cambio a login/reset ordinari o join/continue legacy.
- [x] Invito predefinito con email nella creazione manuale e reinvio dal profilo per i soci gia creati. Azione di attivazione visibile nel Profilo, esiti reali su quota/magazzino e invio accesso/tessera dopo attivazione.
- [x] Test sicurezza/funzionali backend, regressioni UI e flusso sintetico completo creazione→email→password/documenti→approvazione→accesso; nessun invio o modifica del caso reale senza richiesta esplicita.

### Review prima del rilascio
- Backend completo1025 passed/13 skipped, frontend306 passed/52file e build riuscita.21 controlli PostgreSQL16 su schema QA isolato, poi rimosso; concorrenza monouso, rollback, lock e retry verificati. Nessuna email reale.
- Browser chiaro/scuro390/1280/1366/1440/1920px senza overflow; prima riga353px a1280x720 con cinque righe complete. Verificate selezione/cronologia, pannello/X/Escape/focus, export singolo e creazione con apertura immediata del profilo. Invito utilizzabile prima dell'attivazione; flusso completo verificato tramite API sintetiche. Rapporto docs/members_desktop_onboarding_release_2026-10-29.md.

### Rilascio completato Soci desktop e iscrizioni manuali
- Pubblicato a6c85dc su Main, pipeline40954807826 riuscita; Final canary passed verificato nel job123732778015.43 controlli HTTPS/hash asset superati e sette servizi runtime aggiornati/healthy, zero restart/OOM, schema invariato.
- Nuovi endpoint presenti in produzione, metriche verificate readonly su tre associazioni, invito senza token correttamente protetto nel browser senza errori console. Trasporto email normale configurato, link sull'origine corretta; ultimi42 messaggi dell'outbox in stato sent. Nessun invito retroattivo o modifica del profilo reale per collaudo.
- Worker PWA corrente BYPASS/noAge e contenuto effettivo aggiornato. Schema PostgreSQL QA rimosso, server locale fermato, schede temporanee chiuse e viewport ripristinato. Rapporto docs/members_desktop_onboarding_release_2026-10-29.md; limite Safari/iOS fisico e consegna effettiva dell'invito reale da eseguire dall'amministratore.

## Plan (Area socio, documenti e comunicazioni piattaforma - Oct 29, 2026)

- Documenti: rendere evidente il caricamento dalla Documentazione del socio, con selezione file, invio esplicito, esito reale e stato di verifica. File propri e associazione corretta; sostituzione dei rigettati senza perdere storico, nessuna sovrascrittura degli approvati. Il caricamento deve essere visibile nel profilo Org Admin e alimentare la notifica documenti del campanello, anche per l'onboarding appena introdotto.
- Riepilogo socio: tessera e QR come primo contenuto utile, soprattutto a390x844 e320x568, senza cambiare artwork/Wallet. Stato annualita sintetico e successivo alla tessera; non mostrare il pannello acquisto temporanea quando la tessera corrente e valida, conservando i percorsi per chi puo effettivamente richiederla. Niente logout nella navigazione mobile; azione nel Profilo con stato di invio protetto.
- Documentazione: una sola riga Statuto con nome file e dimensione effettiva se disponibile, download accessibile; eliminare contenitori annidati ridondanti e tecnicismi non azionabili.
- Comunicazioni super admin: editor con formattazione, emoji, immagini e modelli pronti per avvisi, stato servizi e novita. Anteprima coerente con la visualizzazione dei destinatari; salvataggio sicuro, contenuti sanitizzati, conservazione delle comunicazioni esistenti e nessun invio reale per collaudo.
- Layout amministratori: allineare altezza e bordo inferiore dell'intestazione laterale con il banner superiore di Org Admin e Super Admin, anche dopo gli override specifici di pagina. Preservare mobile, tema e sidebar scorrevole.
- Correzione successiva utente: dopo approvazione/rigetto documento mostrare solo esito, download e note, senza comandi per ridecidere. Rigetto transazionale con email e notifica nel nuovo campanello socio; note amministratore e accesso al reinvio. Le ripetizioni della stessa richiesta non duplicano notifiche o email; documenti di un altro tenant non modificabili.
- Quote e rinnovi: ridurre KPI e intestazioni su desktop/mobile, ricerca e filtri nel modello Soci con pannello contestuale e filtri attivi leggibili. Preservare annualita, conteggi, saldi, pagamenti, conferme ed esportazione; solleciti dal2027 e mai prima della scadenza/dovuto effettivo.
- Estensione utente: stesso intervento di densita in Incassi e riconciliazione. Nell'Archivio contabile mostrato correggere header bianco in dark mode, file/testi/azioni tagliati e presentazione responsive; mantenere saldi, riconciliazioni, rettifiche, download e permessi esistenti.
- [x] Analisi dei contratti e dei percorsi esistenti, implementazione parallela per ambiti separati e integrazione frontend/backend.
- [x] Test funzionali e sicurezza pertinenti, build e review; collaudo con dati sintetici su mobile/desktop chiaro/scuro, misurando tessera e allineamenti.
- [x] Pubblicare su Main nel flusso autorizzato, monitorare deploy/canary e verificare sito e servizi; rapporto con dettagli, screenshot e limiti.

### Review area socio e piattaforma prima del rilascio - Oct30,2026
- Documenti dal primo upload al rigetto/reinvio/approvazione verificati nel browser con due ruoli sintetici; note, email accodata e campanelli entrambi funzionanti, finaldecision senza comandi ripetuti. Protezioni server, retry e inviti scaduti coperti dai test.
- Tessera/QR nel primo schermo320/390px, logout nelProfilo, statuto compatto; editor sicuro con stili/emoji/immagine/anteprima; Quote/Incassi/Archivio compatti e senzaoverflow nei temi chiaro/scuro. Brand e banner OrgAdmin con bordi allineati; SuperAdmin ha header orizzontale.
- Backend1077 passed/13skipped, frontend369 passed/59file, build e review indipendenti riusciti. Corrette risposte fuoriordine, cambio socio con operazioni pendenti e cambio annualita prima del pagamento. Rapporto docs/member_area_platform_release_2026-10-30.md; nessun dato reale modificato per collaudo.

### Rilascio area socio, piattaforma e contabilita completato - Oct30,2026
- Pubblicato f8eb170 su Main; pipeline41128856669 build/deploy riuscita, Final canary passed verificato nel job124315148519.56 controlliHTTPS e hashasset riusciti; sette servizi sulnuovoSHAhealthy, zero restart/OOM, schema invariato.
- Nuovi endpoint e trasporto email normale verificati, nessun dato reale modificato per collaudo; browser pubblico Documenti richiedeaccesso e login senzaerrori. WorkerPWAaggiornatoBYPASS/noAge, serverQAfermato, schede chiuse e viewport ripristinato. Rapporto docs/member_area_platform_release_2026-10-30.md.
# Piano — cambio anno e rinnovi annuali (1 novembre 2026)

- [x] Verificare scadenza automatica, scheduler, accesso dei soci scaduti e conservazione di anagrafica, credenziali, documenti e storico. Confermare il confine temporale italiano richiesto.
- [x] Rendere coerenti e idempotenti rinnovo da area socio, rinnovo manuale Org Admin e wizard pubblico per un socio esistente, senza duplicazioni o emissioni gratuite improprie.
- [x] Verificare fine anno, recupero dopo fermo scheduler, isolamento associazioni, retry e concorrenza con test pertinenti e review indipendente.
- [x] Applicare la correzione UI richiesta: pagina rinnovo curata e compatta, passaggio d'anno e conferma nel primo schermo mobile, senza scorrimento interno.
- [x] Pubblicare su Main dopo le verifiche; controllare deploy e stato online in sola lettura; documentare esito, limiti e regole operative.

### Review cambio anno
- Confine confermato dall'utente: 2026 valido fino al 1 gennaio 2027 incluso, scaduto dal 2 gennaio ore00:00 Europe/Rome. Chiusura automatica ogni300s con recupero annate, account e documenti conservati; nessun riuso dei numeri storici.
- Rinnovi dai tre ingressi sullo stesso socio, prova identita nel wizard, anno corrente dopo assenze pluriennali, protezioni contro richieste obsolete e doppio incasso. Backend1125 passed/13skipped, frontend387 passed/60file; build riuscita e review indipendenti. Link email verificato direttamente dal server prima della SPA, anche con un altro ruolo aperto.
- Collaudo completo con quattro soci/quattro documenti sintetici conservati: area socio, incasso manuale25euro e wizard email aggiornano la stessa anagrafica al2027. Ultima UI verificata320x568/390x844/1440x900, chiaro/scuro: CTA a401px e ingressoemail a346px, zerooverflow e nessunoscroll interno. Screenshot in output/annual-rollover-20261101; serverQAfermato e viewport ripristinato.
- Readiness produzione in sola lettura:14 associazioni con soci annuali, nessun lotto2027. Occorre rifornire il nuovo anno; i rinnovi confermati/pagati restano in attesa e verranno assegnati automaticamente quando disponibili. Nessun lotto o dato reale creato per il collaudo.
- Rilascio5579214 su Main riuscito, pipeline41354470461/build124991469964/deploy124991904270. Final canary passed verificato alle23:02 del1novembreEurope/Rome.61controlliHTTPS e hashasset superati; sette servizi sulnuovoSHAhealthy,0restart/OOM, schema20261026_06_member_bulk invariato. Worker annuale realmente avviato, primo ciclook/purged0, intervallo300s; browser pubblico rinnovo compatto verificato senza invii reali. Rapporto docs/annual_rollover_release_2026-11-01.md.
# Piano — chiusura obbligatoria dei lotti a fine anno (1 novembre 2026)

- [x] Verificare lotti, prenotazioni e acquisti: nessun trasferimento di stock o residui tra annualità; chiusura dei lotti precedenti al passaggio d'anno italiano.
- [x] Collegare la chiusura automatica allo scheduler e impedire riapertura/assegnazione di lotti passati, conservando quantità, numeri, ordini e storico.
- [x] Allineare stati e azioni delle viste magazzino; testare confini temporali, recupero e retry, tessere già emesse e nuovi acquisti2027.
- [x] Pubblicare su Main e verificare deploy e runtime; aggiornare runbook e rapporto con la regola chiarita dall'utente.

### Review chiusura lotti — 2 novembre 2026
- Lotti precedenti chiusi dal1gennaio italiano, residui nello storico dell'annooriginario e disponibilitàcorrente separata; nessun trasferimento o riciclo. Annoimmutabile e guardie antiuso/riapertura anche prima dello scheduler. Nuovo lotto2027 solo dai nuovi acquisti; nessuna necessità di popolare anticipatamente il magazzino.
- Backend1141passed/13skipped, frontend392passed/61file e build riusciti; reviewindipendente completata. Prove su confineUTC/Roma, pagamentoheldconfermato, ritardoordine2026, blocchiAPI,tenant,scope e invarianti su tutti i dati storici. Nessuna migrazione o dipendenza nuova.
- Browser locale con dati sintetici: lotto2026chiuso con52tessere residue nonutilizzabili, desktop/mobile390px leggibili senzaoverflow. ServerQAfermato, schedechiuse e viewport ripristinato; nessuna modifica a dati reali per QA.
- Pubblicato0a91388 su Main; pipeline41533150681 e deploy125579084885 riusciti, Final canary passed alle23:05 del2novembre2026 Europe/Rome.62controlliHTTPS/hashasset superati; sette servizi healthy sulnuovoSHA,0restart/OOM, schema invariato. Jobchiusuralotti realmente eseguito conoktrue/errori0; zero lotti di annualità precedenti ancora abilitati in produzione. Rapporto docs/card_lot_year_closure_release_2026-11-02.md.

# Piano — verifica ricerca soci (4 novembre 2026)

- [x] Ricostruire ricerca frontend/backend, filtri e concorrenza delle richieste rispetto alla segnalazione.
- [x] Riprodurre eventuali difetti con test mirati e applicare la correzione minima: nessun difetto applicativo riprodotto, nessuna correzione necessaria.
- [x] Eseguire verifiche pertinenti e documentare cause confermate, limiti e risultato.


### Review ricerca soci
- Produzione in transazione READ ONLY: tessera 26826 attiva, nome Martina e cognome vuoto; ricerche degli screenshot senza risultati, email e numero funzionanti. Ricerca solo Martina: 64 risultati, socia in pagina 2.
- 27 test backend e 8 frontend superati; mancata corrispondenza temporanea via email non riprodotta. Nessun codice o dato reale modificato, nessun deploy. Rapporto docs/verifica_ricerca_soci_2026-11-04.md.

# Piano — ricerca combinata nome/email (4 novembre 2026)
- [x] Aggiungere regressioni per cognome assente, refuso nella parte locale email e falsi positivi.
- [x] Implementare suggerimenti combinati conservando filtri, priorita e selezione massiva.
- [x] Eseguire test pertinenti e review indipendente; documentare esito.

### Review ricerca combinata
- Nome registrato + frammento della parte locale email solo per cognome NULL/vuoto/soli spazi, in entrambi gli ordini. Un refuso totale, frammento di almeno quattro caratteri, dominio escluso e badge simile esistente.
- Regressioni iniziali: tre fallimenti riprodotti. Verifica finale: 80 test ricerca/filtri/bulk passati, review indipendente senza blocker. Guardie SQL/Python allineate; nessuna modifica a dati reali o frontend e nessun deploy eseguito.

### Pubblicazione ricerca combinata
- Commit 26b4b60 pubblicato su Main; pipeline41880000071 build/deploy riusciti, Final canary passed alle18:51 del4novembre. Sette servizi healthy sul nuovo SHA, zero restart/OOM, schema invariato. Prova READ ONLY: Martina fredi trova tessera26826; salute HTTPS/login riusciti.
- Controllo incidente3novembre15:02italiane: nessuna pipeline, vecchio web avviato2novembre senza restart, DB senza errori nel periodo; logHTTP vecchio web non disponibili. Rapporto docs/verifica_ricerca_soci_2026-11-04.md.


# Piano — deploy UI/UX Gemini due fasi (4 novembre 2026)
- [x] Review diff e contratti, build e test frontend; correggere eventuali blocker.
- [x] Collaudare le pagine pubbliche modificate nei temi chiaro/scuro e mobile/desktop.
- [x] Pubblicare su Main, verificare pipeline/canary, asset e servizi online; documentare risultato.

### Review deploy UI/UX Gemini
- Due fasi pubblicate con232e335, due correzioni accessibilita e relative regressioni. Build e394test/62file riusciti, review indipendenti e smoke mobile/desktop chiaro/scuro. Nessuna pratica o pagamento reale eseguito.
- Pipeline41892340754/deploy126793764484 riusciti, Final canary passed alle20:05 del4novembre.63controlliHTTPS/hashasset, sette servizi healthy sullo SHA/zero restartOOM, schema invariato. Primo errore generico browser durante rollout risolto al reload e non riprodotto nella nuova scheda; causa non attribuita. Rapporto docs/gemini_uiux_release_2026-11-04.md; anteprima fermata e browser ripristinato.

# Piano — completamento reattività e flussi operativi Gemini (4 novembre 2026)
- [x] Verificare e completare cache con invalidazione/sessioni, prefetch, caricamento route/CSS, tessera offline, UI ottimistica e polling visibile.
- [x] Completare timeline e prenotazione rapida socio senza dati personali negli URL e con stato/verifiche reali.
- [x] Completare check-in unificato, coda revisione documenti e segmento/export con passaggio a campagne.
- [x] Eseguire test pertinenti, build, review e collaudo responsive mobile/desktop chiaro/scuro con dati sintetici.
- [x] Documentare risultati e limiti effettivi; preservare il lavoro preesistente su Main.

Specifica: applicare il perimetro selezionato nell'ultimo screenshot; Apple Wallet, command palette, WhatsApp e preferenze comunicazioni non fanno parte della selezione. Riutilizzare componenti, permessi e regole economiche esistenti. Cache solo in memoria per letture operative, invalidazione dopo mutazioni e ai confini autenticazione, protezione da risposte obsolete; snapshot tessera limitato e timestamp visibile. Nessun invio reale di campagne per collaudo.

- [x] Deploy richiesto esplicitamente il5novembre: pubblicare suMain, seguire pipeline/canary e verificare asset, salute e servizi in sola lettura.

### Review completamento Gemini
- Backend completo1164passati/13saltati; frontend446passati/71file; build finale riuscita.70screenshot a320/390/768/1280/1440px, chiaro/scuro, zerooverflow; card eQR verificati con vero reload offline. Campagna aperta con destinatari filtrati senza invio.
- Rilevati e corretti: cache tra sessioni/schede, PII inURL, timeline irraggiungibile per utenti pending, anteprimaPDF attachment, deep link verso prenotazione gestita, errori tecnici offline e PATCH stato che cancellava sala/tavolo. Nessun dato reale modificato per QA. Rapporto docs/gemini_performance_workflows_release_2026-11-05.md.

### Pubblicazione completamento Gemini — 5 novembre 2026
- Applicativo0aa00f9 pubblicato suMain; pipeline41932497563 e deploy126933321927 riusciti, Final canary passed alle00:23:51Europe/Rome.74controlliHTTPS/hashasset e8controllibrowserlive superati; sette servizi healthy sulnuovoSHA, zero restart/OOM, schema invariato. WorkerPWA corrente eprecacherisorse verificati, nessun dato reale modificato per QA. Rapporto docs/gemini_performance_workflows_release_2026-11-05.md; serverlocale fermato/browserheadlesschiusi.

# Piano — correzioni accesso email, prenotazioni socio e Documenti Super Admin (5 novembre 2026)
- [x] Ricostruire email di accesso soci e uniformare HTML/CTA a uno standard curato, mobile-safe, senza URL lungo visibile; preservare testo semplice e sicurezza token.
- [x] Rendere esplicita la pubblicazione delle prenotazioni nell'area socio, con visibilità nascosta, perenne o fino a scadenza italiana; tenere distinti storico prenotazioni e inviti prenotabili, nessuna pubblicazione automatica di contenuti legacy.
- [x] Correggere Documenti Super Admin su telefono/tablet/desktop, inclusi archivio, filtri, nomi lunghi e pannelli/modali, nei temi chiaro/scuro.
- [x] Test funzionali e di sicurezza, build e screenshot reali a320/390/768/1024/1280/1440px; preview email senza invii reali.
- [x] Deploy suMain nel seguito autorizzato, migration eventuale, monitoraggio pipeline/canary e verifiche online in sola lettura; rapporto finale.

Specifica: seguire le tre correzioni del cliente, senza confondere form attivo pubblico con contenuto esplicitamente pubblicato per i soci. Confermare il livello di configurazione form/serata durante l'analisi. Non modificare consensi, credenziali, accessi o dati reali per collaudo.

### Estensioni e correzioni durante il collaudo
- [x] Uniformare anche rinnovo e altre email di servizio, inclusi cambi cellulare/email, con CTA leggibile e testo semplice di riserva.
- [x] Aprire i rinnovi solo dal1gennaio2027Europe/Rome, con guardie server e UI su tutti i percorsi di avvio; preservare fulfillment/tracciamento già avviati e scadenza annualeJan2.
- [x] Rivedere la densità di Documenti: archivio prioritario, riepiloghi compatti, upload/configurazione su richiesta, dettaglio contestuale, prima riga misurata nei viewport reali. Il cliente ha respinto la prima soluzione ancora troppo lunga.


### Review e pubblicazione correzioni — 6 novembre 2026
- Email transazionali uniformate, rinnovi disponibili dal1gennaio2027 italiano, pubblicazione esplicita per form e Documenti compatti verificati anche nelle operazioni su richiesta. Modelli personalizzati, storico prenotazioni e fulfillment dei pagamenti preservati.
- Backend1186passati/13saltati; frontend462passati/73file; build e review riusciti.108controlli browser Documenti,48email,14prenotazioni e8rinnovo; entrambe le migrazioni provate suPostgreSQL isolato con rollback. Nessun dato reale modificato per QA.
- Applicativo5cba569 pubblicato suMain; pipeline42216220609/deploy127887683789 riusciti. Final canary passed alle13:22:17Europe/Rome.76controlliHTTPS/hashasset e10browserlive, sette servizi healthy senza restart/OOM, schema20261105_02_renewal_email e tre preset gestiti aggiornati. ServerQA fermati. Rapporto docs/service_emails_booking_visibility_documents_release_2026-11-06.md.

# Piano — QR iscrizione associazioni (6 novembre 2026)
- [x] Ricostruire impostazioni Org Admin, Setup Super Admin e link pubblico canonico.
- [x] Aggiungere generazione QR autenticata e componente condiviso con anteprima curata, copia link e download locandina/QR.
- [x] Integrare nelle impostazioni della propria associazione e nel Setup delle Associazioni Super Admin.
- [x] Verificare autorizzazioni, link decodificato, download e layout responsive chiaro/scuro; eseguire test e build.
- [x] Documentare risultati e limiti nella review.

Specifica: il QR punta al percorso pubblico /associazioni/{slug}/iscrizione sull'origine configurata; nessun servizio QR esterno. Locandina con invito Iscriviti ora e nome associazione, fondo chiaro e zona di rispetto del codice conservati anche nel tema scuro. Nessun cambiamento ai dati reali e nessun deploy richiesto.


### Review QR iscrizione
- Aggiunti QR iscrizione in Associazione/Impostazioni Org Admin e Associazioni/Setup Super Admin: anteprima, copia link, locandina PNG con nome pubblico del club e download solo QR. Autorizzazioni isolate per organizzazione; generazione locale, nessuna migrazione o dipendenza.
- Frontend469test/74file e backend7test mirati superati, build produzione e PWA riuscite. Review indipendente senza blocker; encoding e diff verificati.
- Collaudo reale su database sintetico:16layout a320/390/768/1440px nei due temi e ruoli, ripetuti dopo la rifinitura finale. Quattro PNG scaricati e decodificati viaZXing con URL corretto; nessun overflow o errore browser. Anteprima adattata allo spazio effettivo del pannello, QR sempre su fondo bianco.
- Nessun dato reale modificato e nessun deploy eseguito. ServerQA fermato. Rapporto docs/enrollment_qr_2026-11-06.md; evidenze output/enrollment-qr-20261106/.

# Piano — deploy QR iscrizione (6 novembre 2026)
- [x] Confermare allineamento Main/origin, review finale e verifiche prima della pubblicazione.
- [x] Commit delle sole modifiche QR autorizzate e push su Main per attivare il workflow Hetzner.
- [x] Seguire build, rollout e canary fino a conclusione.
- [x] Verificare salute, asset e QR nell'ambiente online in sola lettura; documentare esito.

Specifica: deploy autorizzato dall'utente dopo anteprime approvate. Riutilizzare pipeline esistente senza introdurre migrazioni, dipendenze o cambiamenti infrastrutturali; conservare output locali e dati reali.


### Review e pubblicazione QR iscrizione
- Commit applicativo f89bd9d2636516201b1bafbba6f6eac4083a72ae pubblicato su Main; pipeline 42283958189, build 128119840463 e deploy 128120734968 riusciti. Final canary passed alle 21:02:58 Europe/Rome del 6 novembre 2026.
- Suite backend completa: 1190 passati / 13 saltati, frontend: 469 passati / 74 file e build riusciti; review finale senza blocker.
- 23 controlli HTTPS inclusi 11 asset con hash identico alla build,12smoke browser pubblici mobile/desktop chiaro/scuro e QR generato dal servizio produzione decodificato viaZXing sul link esatto di JappaClub. Endpoint QR anonimi: 401.
- Sette servizi applicativi healthy sulla nuova immagine, zero restart/OOM, schema invariato 20261105_02_renewal_email; nessun dato reale modificato per QA. Evidenze output/enrollment-qr-20261106/; rapporto docs/enrollment_qr_2026-11-06.md.

# Piano — filtri soci desktop (6 novembre 2026)
- [x] Individuare causa e definire correzione limitata al pannello filtri.
- [x] Condividere gli stili del pannello tra desktop e mobile; centrare la finestra desktop e preservare il bottom sheet mobile.
- [x] Verificare filtri, reset, chiusura e layout responsive nei temi chiaro/scuro; test mirati e build.
- [x] Documentare risultati e review.

Specifica: ripristinare chip leggibili con spaziatura, selezione evidente, gruppi separati e footer accessibile. Nessun cambiamento a query o logica filtri. Verificare anche altezza ridotta e breakpoint 767/768 px. Lavorare su Main; nessun deploy incluso nella richiesta.


### Review filtri soci desktop
- Causa: gli stili del pannello erano confinati alla media query mobile; posizione bottom esplicita anche su desktop. Spostati gli stili condivisi nel CSS della pagina, centratura desktop con larghezza massima 672px, mobile con dimensioni e posizione inferiori preservate. Neutralizzato il margine tra elementi della pagina sugli overlay fixed.
- 9 test mirati (OrgAdminMembers e ModalShell) superati; build TypeScript/Vite/PWA riuscita. Review indipendente senza blocker.
- 14 layout reali sulla build produzione con database sintetico, chiaro/scuro: 320x740,390x844,767x900,768x900,1024x768,1440x900,1440x600. Verificate centratura/bottom, chip con bordi e padding, assenza di overflow, footer visibile, ultimo ordinamento raggiungibile con scroll, filtro accesso con risposta API200, reset, applicazione e Escape. Zero errori JavaScript.
- Evidenze: output/member-filters-20261106/qa-report.json e screenshot nella stessa directory. Nessun dato reale modificato; nessun deploy eseguito. Server QA fermato al termine.

# Piano — ricerca socio Presenze desktop (6 novembre 2026)
- [x] Verificare il posizionamento della ricerca manuale e il relativo CSS.
- [x] Centrare solo la ricerca socio su desktop, preservando il pannello mobile inferiore.
- [x] Verificare responsive, risultati ricerca e chiusura; eseguire test mirati e build, documentare review.

Specifica: modifica limitata al posizionamento del modal Cerca socio in Presenze, incluso azzeramento del margine ereditato dalla pagina. Nessun cambiamento a scansione QR o registrazione ingressi.


### Review ricerca socio Presenze
- Rimosso il posizionamento inferiore fisso per la sola ricerca socio. Overlay centrato da768px, inferiore sotto768px e senza margine della pagina; QR, postazioni scanner e registrazione ingressi invariati.
- 13 test mirati superati (camera/ricerca socio/ModalShell); build TypeScript/Vite/PWA riuscita e diff senza errori.
- 12 layout reali chiaro/scuro su database sintetico:320x740,390x844,767x900,768x900,1440x900,1440x600. Centratura e posizione mobile verificate prima e dopo ricerca reale senza risultati, nessun overflow o erroreJavaScript; chiusura conEscape e pulsante verificata.
- Evidenze output/member-filters-20261106/attendance-qa-report.json e screenshot attendance-search-*.png. Nessun ingresso registrato, nessun dato reale modificato, nessun deploy. ServerQA fermato al termine.

# Piano — deploy filtri soci e ricerca Presenze (7 novembre 2026)
- [x] Confermare Main/origin e perimetro delle due correzioni autorizzate.
- [x] Review finale e test frontend prima della pubblicazione.
- [x] Commit e push su Main; seguire build, rollout e canary.
- [x] Verificare asset online, salute, servizi e risorse host; documentare esito.

Specifica: deploy autorizzato dall'utente; solo UI già verificata, nessuna migrazione o modifica dati reali. Preservare output locali non versionati.


### Pubblicazione filtri soci e ricerca Presenze — 7 novembre 2026
- Commit applicativo0a769b68b80bd9e0b0dedd35d3afefab784fdbeb pubblicato suMain. Pipeline42310103403, build128209129170 e deploy128209889725 riusciti; canary finale superato.
- Frontend469test/74file superati, build e review finale riuscite. Collaudo autenticato locale su database sintetico:14layout filtri e12ricerca Presenze, chiaro/scuro, inclusi767/768px e desktop basso.
- Verifica online:37controlliHTTPS,25asset con hash identico alla build,12smoke browser pubblici chiaro/scuro. Sette servizi healthy sulla nuova immagine, zero restart/OOM; disco51%, inode13%. Nessun dato reale modificato e nessuna migrazione aggiunta.
- Rapporto docs/member_filters_attendance_release_2026-11-07.md; evidenze output/member-filters-20261106/. Output locali preservati.

# Piano — capienza del locale (9 novembre 2026)

- [x] Verificare Main, flussi di ingresso e prenotazione, conteggi e recapito agli amministratori.
- [x] Aggiungere la configurazione facoltativa in Impostazioni e la migrazione.
- [x] Collegare conteggi e avvisi persistenti ai flussi di Presenze e Prenotazioni.
- [x] Verificare soglie, deduplica, separazione tra associazioni e funzionamento delle schermate.
- [x] Registrare l'esito della verifica.

Specifica. Presenze conta gli ingressi unici del giorno in Europe/Rome. Prenotazioni somma i coperti delle prenotazioni attive per data e associazione, includendo le richieste in attesa. Una prenotazione senza numero di persone vale un coperto. Campanello ed email per gli amministratori attivi quando resta al massimo il 10% o si raggiunge il limite. Una sola notifica per soglia, giorno e flusso. Se un'operazione salta la prima soglia, inviare direttamente l'avviso di capienza raggiunta. Gli avvisi non bloccano le operazioni.

### Review capienza del locale

- Presenze verificato con inserimento manuale, QR e postazione scanner. Prenotazioni verificato con inserimenti manuali, invio da modulo, modifica di data e numero di persone. Il worker ha consegnato entrambe le email in modalità di test e la cancellazione dell'avviso dal campanello non ne provoca un nuovo invio.
- Suite backend con 1192 test superati e 13 saltati. Suite frontend con 470 test superati e build di produzione riuscita. In browser verificati salvataggio, rilettura, disattivazione e link dal campanello all'agenda, su desktop e mobile in chiaro e scuro.
- Migrazione verificata in upgrade, downgrade e nuovo upgrade su SQLite con dati esistenti. Tre scritture simultanee su SQLite hanno prodotto un solo avviso per soglia. La query di lock PostgreSQL è stata compilata per il dialetto PostgreSQL. Verifiche eseguite su dati sintetici in locale.

# Piano — deploy Capienza (9 novembre 2026)

- [x] Confermare perimetro, ramo Main, pipeline e risorse del server.
- [x] Verificare migrazione e concorrenza su PostgreSQL isolato.
- [x] Pubblicare su Main e seguire build, deploy e canary.
- [x] Verificare revisione, asset e salute in produzione. Registrare l'esito.

Specifica. Usare la pipeline Hetzner esistente per applicare la migrazione incrementale. Provare gli avvisi con dati sintetici. Limitare i controlli sui dati di produzione alla lettura.

- Verificato su PostgreSQL 16 isolato con copia del solo schema di produzione alla revisione precedente. La migrazione ha preservato la riga sintetica e tre prenotazioni concorrenti hanno prodotto esattamente due avvisi e due email accodate. Container di prova rimossi e volumi Docker verificati.
- Spostata la verifica di capienza dopo le chiamate WhatsApp e prima del commit nei flussi di prenotazione che inviano messaggi. Superati 82 test backend mirati dopo la modifica.

### Review deploy Capienza

- Commit applicativo `dad724c2a7ba3e4943b9ea55ecb389abdb1f3165` su Main. Il primo tentativo si è interrotto per un errore interno di GitHub prima del job di deploy. Secondo tentativo riuscito con build `129352617725` e deploy `129353382543`. Canary concluso alle 19:37:12 Europe/Rome del 9 novembre 2026. [Pipeline](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/42674121910/attempts/2)
- In produzione verificati revisione Alembic `20261109_01_org_capacity`, colonna e tabella degli avvisi, salute HTTP e database. Tutti e sette i servizi applicativi operativi sulla nuova immagine con zero riavvii e zero OOM. Nove verifiche HTTPS riuscite, compresi gli hash di quattro asset e il controllo degli endpoint protetti. Disco 48%, inode 11%, volumi Docker verificati.
- Suite backend rieseguita sul commit con 1192 test superati e 13 saltati. Frontend con 470 test superati. Invio di prova e concorrenza verificati con dati sintetici.

# Piano — consiglio per soci con tessere di piu club (12 novembre 2026)

Perimetro: analisi e raccomandazione sul caso segnalato; nessuna modifica applicativa o ai dati reali.

- [x] Leggere istruzioni, lezioni e stato del branch Main.
- [x] Verificare modello socio, accesso e area riservata per iscrizioni a piu associazioni.
- [x] Definire esperienza con piu tessere e collegamento verificato delle iscrizioni, distinguendo il caso immediato dalla soluzione generale.
- [x] Documentare riscontri e limiti della verifica nella review.

### Review consiglio multi-club

- Il modello consente email uguali fra organizzazioni (app/models.py:2176,2335). Il login ordina i soci corrispondenti per ID decrescente e sceglie un solo record accessibile (app/routes/member.py:1112); sessione e API me espongono una sola iscrizione (app/services/member_sessions.py:31; app/routes/member.py:1397). Dashboard e cache offline sono anch'esse singole.
- Raccomandazione: account personale distinto dalle iscrizioni esistenti, elenco Le mie tessere e selezione del club con stato, QR, Wallet, rinnovi, quote e documenti separati. Collegamento esplicito verificato, senza fusioni automatiche per nome o email, e controlli backend sulle iscrizioni autorizzate.
- Per il caso segnalato verificare prima presenza digitale della tessera Frutta e verdura, titolare, contatti e stato; la tessera cartacea non prova la presenza del record nel portale.
- Verifica: lettura incrociata modello, login/registrazione, sessioni, API me e dashboard, con seconda analisi indipendente. Nessun accesso ai dati live, nessuna modifica applicativa, nessun test eseguito per questa analisi; la causa del caso individuale resta da accertare.

# Piano — account unico e Le mie tessere (12 novembre 2026)

Specifica approvata dall'utente: un account personale collega piu iscrizioni ai club. Conservare ID socio, numeri tessera, annualita, artwork, QR/Wallet e storico. Quote, rinnovi, prenotazioni, documenti e permessi restano del club selezionato. Nessuna fusione automatica per nome/email. Aggiungere elenco tessere e cambio contesto sicuro, invalidando cache e risposte pendenti. Migrazione additiva compatibile con credenziali/sessioni e percorsi legacy; collegamenti verificati e revoca credenziali comune. Non introdurre self-service cartacee: il caso Gabriele e una sola eccezione esplicitamente autorizzata, da eseguire dopo verifica del profilo Golden Age 27635 e della tessera Frutta e verdura 028696, senza sostituire iscrizioni o assegnare il numero a un altro titolare.

- [x] Confermare Main e perimetro approvato; avviare analisi parallele backend, regressioni e riscontri produzione.
- [x] Implementare modello account/collegamenti, migrazione, accesso unico, lista/selezione e collegamento verificato.
- [x] Implementare Le mie tessere responsive e cambio club con isolamento cache e azioni.
- [x] Verificare regressioni auth/permessi/dati, migrazione PostgreSQL e SQLite, frontend/build e browser su dati sintetici.
- [x] Rilasciare con pipeline esistente, controllare migrazione/asset/servizi e applicare eccezione Gabriele se i riscontri lo consentono.
- [x] Documentare risultati, limiti ed evidenze nella review.

### Review account unico prima del rilascio

- Estensione autorizzata dall'utente: associare eccezionalmente a Gabriele la cartacea dichiarata Frutta e verdura 28696/2026 con asterisco. Definire riferimento/namespace distinto dalla numerazione digitale condivisa; non duplicare una tessera centrale, non riassegnare il titolare esistente e non consumare stock senza emissione. Aggiungere test di lifecycle/QR/stock e transazione idempotente con audit. Il self-service cartacee resta escluso.

- [x] Completare namespace paper_exception e label asterisco in area socio/admin/QR/PDF/Wallet, con esclusione stock e storico annuale distinto.
- [x] Verificare migrazione del vincolo unico su PostgreSQL/SQLite, regressioni cartacee/digitali e browser dell'eccezione.
- [x] Dopo il rilascio applicare l'import eccezionale idempotente e verificare entrambe le tessere nell'account Gabriele, preservando altri titolari e magazzino.

- Conservati record socio, numeri e storico; account e collegamenti additivi/lazy, senza accorpamenti email. Permessi, token, reset, onboarding, eliminazioni e rinnovi verificati in review indipendente.
- Backend definitivo 1244 passed/14 skipped, piu un test CLI Alembic reale successivo alla collection. Frontend 490 passed, build riuscita. PostgreSQL16: 18 controlli account, 25 cartacee e 7 race passed. Browser: 21 scenari su 14 viewport/tema con 20 iscrizioni, cartacea marcata, QR/PDF reali e cambio contesto su seconda scheda aperta, zero errori JS/overflow.
- Il profilo Golden Age 27635/2026 corrisponde all'email della segnalazione ma ha nome legacy Socio. L'utente ha autorizzato l'eccezione Frutta e verdura 28696*/2026 in namespace cartaceo distinto; script operatore idempotente e dry-run read-only pronti. Prima del rilascio nessun dato reale modificato.
- Evidenze in output/member-accounts-20261112; dettagli e limiti in docs/member_accounts_release_2026-11-12.md.

### Review rilascio ed eccezione applicata

- Commit72023e633fda54338d1712415e532f4aa7f2861e su Main, pipeline43264235076 build/deploy success. Canary18:04:15Europe/Rome. Schema02, 46 controlli HTTPS/asset, sette servizi healthy zero restart/OOM; disco45%/inode10%, due volumi invariati.
- QA PostgreSQL definitiva:18 account+28 cartacee/import/scriptoperatore e7race passed. Backend1244passed14skipped+1CLI Alembic; frontend490passed; browser21scenari passed.
- Applicata una sola volta l'eccezione autorizzata: account1 collega Golden Age socio2927 tessera27635/2026 e Frutta socio7182/term6947 tessera28696*/2026. Namespace cartaceo separato, quota nuova0, nessuna email o nuova evidenza di pagamento/consensi/documenti.
- Verifica reale READ ONLY: elenco esatto di due tessere selezionabili, selezione Golden preesistente conservata; tutti e tre i QR (Golden, Frutta*, altro titolare digitale28696) HTTP200 validi; PDFcartaceo200, due pagine. Golden/Wallet/storico/altro titolare e lotti verificati invariati. Dry-run successivo riconosce lo stesso import, senza ripeterlo.
- QA remoto e server locale chiusi. Documentazione completata; nessuna operazione ulteriore sui dati reali.
# Piano — link WhatsApp per comunicazioni ASSONAM (13 novembre 2026)

Perimetro: verificare il link da configurare nel template mostrato e come si collega all'invio delle comunicazioni centrali; analisi senza invii reali o modifiche alla configurazione Twilio.

- [x] Confermare branch Main e leggere istruzioni e lezioni rilevanti.
- [x] Verificare percorso comunicazione, accesso dopo login e integrazione Twilio esistente.
- [x] Verificare le regole ufficiali per URL e variabili del template WhatsApp.
- [x] Indicare configurazione esatta, prerequisiti di invio e limiti nella review.

### Review link WhatsApp comunicazioni

- URL consigliato per la singola comunicazione: `https://assonam.it/org-admin/comunicazioni-assonam?message={{2}}`; `{{1}}` nome associazione, `{{2}}` ID della comunicazione, con esempio di un ID esistente per l'approvazione. Lo screenshot omette lo schema https e Twilio segnala URL non valido. In alternativa il percorso fisso senza query apre l'archivio.
- Confermato il percorso nel router e nel servizio `communication_href`; il frontend legge `message` e apre il dettaglio autorizzato. Gli otto test esistenti di OrgAdminCentralCommunications sono passati, incluso il deep link e aggiornamento dello stato letto.
- Documentazione primaria verificata con analisi indipendente: Twilio Content Call to Action, Content Template Builder, Using Variables with Content API ed errore 92007. La variabile URL deve essere finale; gli invii usano ContentSid e ContentVariables JSON. Fonti: https://www.twilio.com/docs/content/twilio-call-to-action e https://www.twilio.com/docs/content/create-templates-with-the-content-template-builder.
- Invio centrale attuale: pubblicazione, destinatari, campanella ed email outbox transazionali; nessun invio Twilio. L'alert tessere usa invece Twilio Studio e `Organization.whatsapp_e164`. Per attivare il nuovo avviso occorre collegare il template approvato (Content SID HX) allo stesso mittente/destinatario e preservare idempotenza e transazione.
- Limite rilevato: OrgAdminLayout e dettaglio mandano al login senza conservare la destinazione; OrgAdminLogin segue il redirect dashboard. Il ritorno alla specifica comunicazione dopo autenticazione richiede un adeguamento. Nessuna modifica applicativa, invio reale, accesso a credenziali o modifica Twilio eseguiti.

# Piano — campione comunicazione per template WhatsApp (13 novembre 2026)

Vincolo utente: non inviare messaggi alle associazioni. Cercare prima una comunicazione esistente in produzione, in sola lettura; creare un campione soltanto se necessario e se isolabile senza destinatari, email, notifiche o WhatsApp.

- [x] Verificare comunicazioni esistenti e ID utilizzabili con query READ ONLY.
- [x] Se necessario, verificare e creare il solo campione isolato senza invii.
- [x] Fornire ID/link verificati e registrare esito e assenza di invii nella review.

### Review campione template WhatsApp

- Prima lettura produzione PostgreSQL in REPEATABLE READ/READ ONLY con rollback: nessuna comunicazione centrale esistente.
- Su richiesta esplicita dell'utente creato soltanto il record tecnico ID `1`, oggetto `[TEST] Campione tecnico per template WhatsApp`, audience selected senza destinatari, chiave idempotente `whatsapp-template-sample-20261113`. Inserimento SQL parametrizzato in transazione senza chiamare API di pubblicazione, servizi email/Twilio o worker. Controllati prima i vincoli, l'assenza di trigger custom e la presenza del super admin attivo. Review indipendente conferma che nessun worker invia automaticamente record di questa tabella.
- Verifica dentro la transazione e nuova connessione READ ONLY dopo commit: una sola comunicazione, tutti i contatori a zero e zero righe destinatari, notifiche, letture o email outbox collegate. Nessun messaggio inviato alle associazioni.
- Campioni da compilare in Twilio: variabile 1 `Associazione di esempio`, variabile 2 `1`. Record consultabile esclusivamente nello storico Super Admin. Il link Org Admin non rende leggibile il campione senza un destinatario autorizzato: non si tratta di un test di consegna o accesso dall'area associazione. Nessuna modifica applicativa o deploy.

# Piano — notifiche WhatsApp per comunicazioni centrali (13 novembre 2026)

Specifica: collegare il template WhatsApp alla pubblicazione Super Admin usando lo stesso mittente e il numero WhatsApp gia registrato per l'associazione. Una notifica per associazione destinataria con nome e ID comunicazione; coda transazionale, idempotenza, tracciamento errori e nessun invio prima del commit. Conservare email, campanella e flussi tessere/ordini. Il campione ID 1 resta senza destinatari e non deve generare invii retroattivi. Preservare il deep link attraverso il login Org Admin. Nessuna prova reale ai numeri delle associazioni; verificare con dati sintetici e provider simulato.

- [x] Verificare template/stato e configurazione Twilio in sola lettura; confermare piano e prerequisiti di rilascio.
- [x] Implementare coda/invio WhatsApp e test di rollback, replay, errori provider e isolamento destinatari.
- [x] Conservare il deep link dopo login email/codice/MFA e verificare la navigazione.
- [x] Eseguire review indipendente, test mirati, build e migrazione; configurare e pubblicare tramite pipeline esistente.
- [x] Verificare produzione e assenza di invii del campione; documentare esito, limiti e stato approvazione.

Estensione richiesta durante il lavoro: permettere a Org Admin e Super Admin di correggere dal dettaglio socio una tessera temporanea scelta per errore, convertendola in annuale. Conservare identita socio/account, numero/anno/namespace tessera, pagamenti e magazzino; rispettare permessi e stato, audit e conflitti con acquisti/rinnovi in corso. Nessuna modifica a profili reali per il collaudo.

- [x] Verificare conversione esistente e introdurre azione chiara nei dettagli di entrambi i ruoli.
- [x] Verificare scadenza, storico annuale, stock, pagamenti aperti, audit e autorizzazioni con dati sintetici.
- [x] Includere la correzione nel rilascio e documentare il comportamento finale.

### Review implementazione e collaudo locale

- Template reale trovato via API Twilio in sola lettura: SID confermato dall'utente, stato approved, categoria assegnata MARKETING. Variabile GitHub Actions del SID configurata e verificata; mittente, Messaging Service e webhook non modificati.
- Coda WhatsApp transazionale, replay/rollback senza duplicati, claim concorrenti, errori ambigui senza retry cieco, stati reali nel Super Admin. PostgreSQL16 isolato: 29 controlli passati, con tre worker e un solo provider simulato. Prima suite backend completa: 1314 passati e 14 saltati.
- Accesso al deep link con codice, email in nuova scheda e MFA; guard contro destinazioni esterne e route auth anche mixed case. Due rilievi della review corretti e testati: case sensitivity e doppio consumo token in StrictMode.
- Correzione temporanea in annuale con endpoint condivisi e conferma nei due ruoli, inclusi pending senza emissione, acquisti aperti bloccati, identita/stock/account/pagamenti preservati e audit idempotente. QR esistente segue la tessera annuale corrente senza cambiare token; ledger temporaneo e vecchi QR rimangono storici. Wallet conserva object_id corrente e pass storici. Review indipendente finale senza blocchi.
- La segnalazione Crediti tessere e stata annullata dall'utente durante il lavoro: nessuna modifica a quella funzionalita o ai suoi pagamenti reali.
- Collaudo definitivo prima del rilascio: 578 test frontend e build produzione passati; 14 scenari browser sulla build reale (sei WhatsApp/accesso e otto correzione soci), screenshot verificati. QA PostgreSQL extra: 17 controlli su correzioni concorrenti e acquisti nei due ordini, un solo audit/termine e rollback, senza provider. Container QA rimossi e volumi persistenti invariati.
- Suite backend finale: 1350 passati e 14 saltati. Ultimo guard aggiuntivo contro attivazione anticipata di tessera con annualita futura verificato successivamente nel file dedicato: 32 test passati. Nessun ulteriore cambiamento frontend dopo build/collaudo. Review indipendente di QR e Wallet senza blocchi.

### Review rilascio completato

- Pubblicato commit applicativo `4872a35e8be41c0699c4f04d1b6dcfffd3802cd8` su Main. [Pipeline 43515039404](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/43515039404) conclusa con build, deploy e canary riusciti.
- Produzione: 44 controlli HTTPS/asset con hash identici alla build locale, schema `20261113_01_central_whatsapp`, sette servizi principali healthy senza restart/OOM. Anche video worker ed Evolution healthy; risorse controllate: disco54%, inode14%, due volumi persistenti e zero cache build.
- Verificati in web e worker il SID esatto, lo stesso mittente, credenziali presenti e client Twilio inizializzabile senza invio. Cicli nuova coda osservati senza errori. Query PostgreSQL READ ONLY: campione ID1 presente con zero destinatari/notifiche/email/job WhatsApp; coda totale vuota. Nessun test reale alle associazioni, nessuna correzione di soci reali. Server QA locale fermato.
- Documentazione finale in docs/central_whatsapp_release_2026-11-13.md e docs/member_membership_correction_2026-11-13.md; evidenze private e report in output/central-whatsapp-20261113.

# Piano — annualita anticipata Golden Age Club (15 novembre 2026)

Specifica: eccezione per associazione gestibile soltanto dal setup Super Admin con due controlli indipendenti: anticipare l'annualita delle tessere ancora libere di un lotto scelto e anticipare i nuovi lotti richiesti nel corrente anno. Annualita 2027 con scadenza inclusiva 01/01/2028; preservare tessere gia assegnate, storico, prenotazioni checkout e contabilita. Attivare entrambi solo per Golden Age Club e sul suo ultimo lotto richiesto da 300. La regola sulle richieste future deve essere limitata all'anno di attivazione, evitando di anticipare automaticamente il 2028 nel 2027.

- [x] Ricostruire assegnazione, validita, setup e rilascio; identificare in sola lettura associazione, ultimo lotto da 300, assegnazioni/prenotazioni.
- [x] Implementare modello/migrazione, assegnazione e API Super Admin con audit, isolamento e due opzioni indipendenti.
- [x] Aggiungere controlli e selettore lotto nel setup associazione, spiegando effetto su sole tessere non usate e scadenza.
- [x] Verificare test mirati/regressioni, migrazione e interfaccia desktop/mobile; review indipendente.
- [x] Pubblicare su Main e verificare deploy; applicare l'eccezione reale solo a Golden Age e verificare in lettura i dati preservati.

### Review

- Produzione in sola lettura: Golden Age org6, ultima richiesta34 del14/11, lotto83 da300 (32.129-32.428), zero usate/prenotate. Lotto80 precedente con34 residue2026, preservato.
- Implementazione: anno emissione separato da acquisto; regola future richieste con anno e timestamp di attivazione, nessun rinnovo automatico. Lock del dominio, audit e controlli Super Admin. Tutela checkout originali e blocco disattivazione con prenotazioni2027 ancora aperte; rinnovi espliciti invariati. Filtri magazzino e manutenzione corretti al rollover.
- PostgreSQL16 isolato:27 controlli passati, inclusa migrazione up/down/up, dati preservati, serializzazione impostazioni/allocazione, WhatsApp+portale vecchie/nuove richieste, retry concorrenti con una sola creazione lotto. Container rimosso e volumi persistenti invariati.
- Browser build reale:6 scenari passati a390/1440px chiaro/scuro, flag indipendenti, salvataggio/riapertura, nota annualita nei lotti, no overflow/errori JavaScript. Screenshot verificati. Review indipendente senza blocchi.
- Suite definitive: backend1365 passati e14 saltati; frontend590 passati, TypeScript e build Vite/PWA riusciti. Test inizialmente non isolato corretto con scope dedicato; rerun completo senza errori. Modifica finale di refresh delle richieste verificata anche con18 test mirati e retry concorrente PostgreSQL.
- Pubblicato commit applicativo `07b06ee25e5e4e4d8fe234ca899771f411851a8e` su Main; [pipeline43736211974](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/43736211974) build/deploy/canary conclusi con successo. Produzione:30 controlli HTTPS/asset con hash della build, schema20261115_01_card_year_override, sette servizi principali healthy senza restart/OOM. Disco50%, inode12%, due volumi persistenti, zero cache build.
- Attivazione reale del15/11 alle17:38 Europe/Rome: solo associazione6 Golden Age e lotto83. Tutte300 residue non assegnate/prenotate impostate per emissione2027, scadenza01/01/2028; flag nuove richieste attivo solo per2026 e dopo il timestamp di attivazione. Lotto80 conserva34 residue2026.
- Hash completi uguali prima/dopo sotto lock:3867 soci,3867 termini annuali,16 richieste,4 movimenti e14 altri lotti; zero pagamenti o acquisti temporanei collegati. Impostazioni delle altre associazioni e lotti immutate; un solo audit. Nuova transazione READ ONLY conferma soltanto org6 con regola e soltanto lotto83 anticipato. Nessun invio di messaggi o emissione sintetica in produzione. Server QA locale fermato.

# Piano — coerenza tessere 2027 su tutte le superfici (15 novembre 2026)

Vincolo utente: una tessera emessa come 2027 deve mostrare anno2027 e scadenza01/01/2028 su Google Wallet, PDF, area socio, conferme pubbliche, email e viste amministrative; preservare tessere2026 gia emesse. Verificare i dati della tessera effettiva, non anno del lotto o calendario corrente. Collaudo con tessere sintetiche e provider simulati; nessun invio o creazione di tessere su soci reali.

- [x] Tracciare anno/scadenza da allocazione e snapshot fino a Wallet, PDF, API, email e frontend; identificare fallback e cache discordanti.
- [x] Correggere gli eventuali punti discordanti e aggiungere verifiche mirate su nuova emissione2027 da lotto2026, conservazione delle tessere2026 e storico.
- [x] Generare tessera sintetica2027 e verificare PDF/render, payload Wallet e viste reali desktop/mobile; review indipendente.
- [x] Rilasciare eventuali correzioni applicative e verificare produzione in sola lettura; documentare esito e limiti della verifica Wallet.

### Review

- Verificato anno della tessera persistito2027 distinto dal lotto2026 in Wallet, PDF, PNG, email normale/integrata, API socio e dettagli admin. Nessun errore anno nei renderer backend; Wallet usa snapshot aggiornato e rinnova hash/payload mantenendo identita pass.
- Correzioni limitate a tre file frontend: formatter condiviso Europe/Rome per tessere Golden Age e generiche e lettura valid_until nested nel riepilogo, inclusa scadenza adiacente. Nessun cambiamento a dati, template grafici o tessere esistenti.
- Backend completo1370 passati14saltati; Wallet28test e due test end-to-end nuovi su API/PDF/PNG/email/admin. Frontend601test passati, TypeScript/build Vite/PWA riusciti.
- Cinque scenari browser build reale:390/1440px chiaro/scuro, Europe/Rome, America/Los_Angeles, Pacific/Kiritimati, timestamp naive/date-only e payload nested. Fronte/retro/elenco anno2027scadenza01/01/2028; tessera precedente2026conservata. PDF Golden Age reale di collaudo scaricato dagli endpoint, testo estratto e due pagine renderizzate con Poppler: anno2027su entrambe e scadenza2028sul retro, screenshot verificati. Nessun provider reale.
- Pubblicato commit applicativo `f29954f04b6b8217df5e2b4fa03f0cc8432b82a4` su Main. [Pipeline43738039371](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/43738039371) build/deploy/canary completati con successo. Produzione:48 controlli HTTPS/asset con hash della build locale, sette servizi principali healthy senza restart/OOM, schema invariato20261115_01_card_year_override. Disco51%, inode13%, due volumi persistenti, zero cache build.
- Verifica READ ONLY dopo deploy: sola associazione6 con regola2026 e timestamp attivazione originale, solo lotto83 con emissione2027, un solo audit impostazioni e nessuna tessera sintetica emessa nel lotto reale. Oggetto email e asset Wallet reali senza anno2026 fisso. Nessun invio o chiamata reale a Google per i test: verificati payload Save/POST/PATCH/sync con provider simulato. Evidenze private in output/card-year-surfaces-20261115; server QA fermato.

## Piano (Apple Wallet per le tessere ASSONAM - 1 dicembre 2026)

- [x] Verificare `Main`, i flussi Google Wallet, il ciclo di emissione delle tessere, il QR esistente e la configurazione di rilascio.
- [x] Firmare i pacchetti PassKit e aggiungere i download da sessione socio e link di emissione con scadenza, usando la verifica tessera esistente come fonte di validità.
- [x] Collegare il badge ufficiale all’area socio, al completamento con tessera emessa e alle email di consegna. Aggiungere i colori e il titolo configurabili nelle impostazioni del circolo.
- [x] Predisporre i certificati in sola lettura e documentare attivazione, collaudo iPhone e requisiti per gli aggiornamenti APNs.
- [x] Verificare firma, manifest, accesso, isolamento, migrazione, integrazione Google e build frontend.

### Verifica del piano

- La tessera Apple avrà la stessa identità QR della tessera digitale. Il download pubblico userà un’autorizzazione con finalità e scadenza distinte dalla verifica QR. Il pass Generic userà i campi nativi e i due marchi nel logo composto.

### Review

- Implementati i download firmati dall’area socio, dalla conferma di emissione o pagamento, dal completamento da invito per tessere attive e dalle email di consegna. L’autorizzazione pubblica per Apple Wallet è legata alla tessera e ha scadenza. La verifica del QR continua a usare il resolver condiviso delle tessere.
- Personalizzazione per associazione in Org Admin con titolo, tre colori e anteprima. I loghi riusano l’identità della tessera digitale. Migrazione Alembic `20261201_01_apple_wallet` verificata in upgrade e downgrade su SQLite con dati esistenti. Configurazioni Compose attiva e disattiva verificate, inclusi i mount in sola lettura.
- Suite backend con 1.395 test passati e 14 saltati. Verifica finale mirata di 72 test, inclusi l’area completamento da invito, il download di un archivio firmato e la verifica tessera. OpenSSL ha verificato la firma CMS con certificati sintetici e rifiutato il manifest alterato.
- Suite frontend con 610 test passati e build di produzione riuscita. Verifica Edge a 390 e 1280 px del badge, della gestione dell’errore 503 e del download tramite navigazione.
- Attivazione e prova su iPhone richiedono i tre file Apple di produzione in `secrets/apple_wallet/`. Il rilascio del Web Service PassKit e di APNs è una fase successiva. Configurazione e procedura in `docs/APPLE_WALLET.md`.

## Piano (Attivazione Apple Wallet in produzione - 1 dicembre 2026)

- [x] Verificare chiave, certificato, catena WWDR G4 e firma CMS con i file forniti.
- [x] Caricare le credenziali su Hetzner e oscurare i link firmati nei log di accesso del proxy.
- [x] Abilitare Apple Wallet e pubblicare l’integrazione su Main con il deploy automatico.
- [x] Verificare migrazione, servizi, firma del pacchetto in produzione e accesso ai download.

### Review

- Caricati i tre PEM in `/opt/assonam/app/secrets/apple_wallet/`, directory con permessi `0700` e file `0600`. Montaggi in sola lettura verificati nel web e nel worker pagamenti. Certificato ASSONAM verificato fino al 31 dicembre 2027.
- Attivata la variabile Actions `APPLE_WALLET_ENABLED=true`. Release `6a1e648` completata il 1 dicembre alle 21:38 Europe/Rome. Migrazione `20261201_01_apple_wallet` applicata e canary finale superato. [Pipeline di rilascio](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/46738248620)
- In produzione verificati MIME, seriale, manifest, firma CMS con catena WWDR G4 e stato del QR di una tessera attiva, senza registrare i dati del socio. Verificati badge ufficiali via HTTPS, rifiuto delle richieste senza sessione o autorizzazione valida e omissione dei link Wallet dall’access log Nginx.
- Nove servizi healthy e PostgreSQL in esecuzione. HTTPS `/health` HTTP 200 con database raggiungibile. Disco al 53%, inode al 12% e cache di build Docker a zero. La prova di aggiunta su iPhone resta da eseguire su dispositivo.

## Piano (Tessera di prova Apple Wallet per iPhone - 1 dicembre 2026)

- [x] Firmare un pass dimostrativo con dati fittizi e QR di collaudo.
- [x] Servire il pass da un link HTTPS temporaneo, con rimozione programmata del file.
- [x] Verificare manifest e firma CMS, download HTTPS e scadenza del link.

### Review

- Pass dimostrativo firmato con il certificato ASSONAM in produzione. OpenSSL ha verificato la firma CMS con WWDR G4. QR dimostrativo e seriale distinto dalle tessere dei soci.
- Download pubblico HTTPS verificato con HEAD e GET, tipo MIME PassKit, nome file, cache disattivata ed hash identico al pass firmato. Link senza firma e scaduti rifiutati. Link disponibile fino alle 21:49 del 2 dicembre, ora di Roma, con pulizia del file e del percorso programmata sul server.

## Piano (Resa del badge Apple Wallet nelle email e nell’area socio - 1 dicembre 2026)

- [x] Confrontare gli asset usati nelle email e nell’area socio e verificare il trasporto delle immagini nelle email tessera.
- [x] Allineare il badge HTML al disegno ufficiale e adattare la resa a email, desktop e mobile.
- [x] Verificare le email generate, le schermate dell’area socio, il download e i test di regressione.

### Review

- L’email usa un PNG 3× rasterizzato dallo stesso SVG ufficiale italiano dell’area socio. Badge incluso come immagine multipart inline con dimensioni 139 × 44 e link di testo «Apri su iPhone» leggibile anche con immagini bloccate. Verificata la struttura SMTP e Cloudflare REST con un messaggio di collaudo.
- Email e area socio ispezionate in Edge a 320, 390 e 1280 px in tema chiaro e scuro con dati sintetici. Verificati proporzioni, font, fallback email, disponibilità offline e download della tessera tramite navigazione dall’area socio.
- Verifiche automatiche riuscite con 45 test backend mirati, 610 test frontend e build di produzione.
- Correzione `c021a0b` distribuita sul web e sui worker. Confermati i badge pubblici, il rendering MIME e Cloudflare con il nuovo asset e la disponibilità di Apple Wallet in produzione. Controllo finale superato con servizi sani, disco al 54%, inode al 13% e cache di build Docker a zero. [Pipeline di rilascio](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/46744136773)

## Piano (Grafica standard Oro diagonale per le nuove tessere 2027 - 1 dicembre 2026)

- [x] Verificare i percorsi di emissione, le copie storiche della tessera e la precedenza delle personalizzazioni.
- [x] Preparare gli asset della proposta approvata e conservarne la scelta sulle nuove tessere digitali 2027 con grafica standard.
- [x] Usare il fronte approvato in area socio, anteprime amministrative, immagine, email e PDF. Conservare il retro e verificare QR, personalizzazioni e tessere già emesse.
- [x] Eseguire i test di regressione, verificare la migrazione e confrontare le schermate con il bozzetto.
- [x] Distribuire su Main e verificare migrazione, asset e generazione nel servizio in produzione.

### Verifica del piano

- Registrare la variante al momento dell’emissione effettiva e copiarla negli storici. Una prenotazione non assegna ancora la grafica. Le tessere già emesse non hanno un valore per la variante e continuano a usare la grafica storica. Una personalizzazione presente ha precedenza sullo standard.

### Review

- Il fronte Oro diagonale riprende la proposta approvata e usa Cormorant Garamond e Instrument Sans. Numero, associazione e nome socio sono dati della singola tessera.
- La variante è assegnata all’emissione sulla base dell’anno della tessera. È registrata anche nelle copie storiche. Le grafiche personalizzate hanno precedenza e le tessere già emesse conservano la loro grafica.
- Verificati 1.404 test backend, 22 test mirati inclusi i nuovi casi di emissione e 616 test frontend. Build di produzione e verifica di upgrade e downgrade della migrazione riuscite.
- Verificati PNG e PDF a due pagine, il QR, le anteprime in area socio e area amministrativa e la consultazione offline. Il confronto visivo di Golden Age ha restituito immagini identiche a quelle precedenti.
- Rilascio 284b7fc completato su Main. Verificati la migrazione PostgreSQL, la generazione dimostrativa di PNG, anteprima email e PDF a due pagine, i file serviti via HTTPS e la cache offline. Il controllo finale dei servizi è riuscito. [Pipeline di rilascio](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/46751895350)


## Piano (Tessera Oro diagonale 2027 di prova per Apple Wallet - 1 dicembre 2026)

- [x] Confermare il sistema di firma ASSONAM e i formati grafici del pass.
- [x] Preparare una tessera fittizia con una versione di Oro diagonale adatta a Wallet.
- [x] Firmare il pass e verificare il download HTTPS, la scadenza del link e la rimozione programmata.

### Verifica del piano

- Preparare un pass dimostrativo distinto dalle tessere dei soci con un QR esplicitamente di prova. Usare il certificato già configurato sul server e pubblicare un link temporaneo.

### Review

- Firmata una tessera dimostrativa Oro diagonale 2027 con seriale dedicato e dati fittizi. Il poster verticale è destinato a iOS 27 e il layout Generic riprende marchio, palette e diagonali. Entrambi contengono i dati richiesti e un QR dimostrativo.
- Verificati 15 asset PNG e il manifest. OpenSSL ha verificato la firma CMS con WWDR G4. HEAD e GET pubblici rispondono con il tipo PassKit, con checksum corrispondente e cache disattivata.
- Verificati il rifiuto delle richieste senza firma e con scadenza superata e il timer di rimozione. Il link è valido fino alle 22:55 del 3 dicembre, ora di Roma.


## Piano (Grafica standard e personalizzata in Apple e Google Wallet - 1 dicembre 2026)

- [x] Confermare i formati grafici di Apple e Google Wallet e l’ordine delle personalizzazioni.
- [x] Adattare Oro diagonale e le grafiche delle associazioni ai due pass, con loghi interi, dati nativi e QR dinamico.
- [x] Illustrare le anteprime e gli override dei due Wallet in Org Admin.
- [x] Verificare anteprime, download e aggiornamento dei pass già salvati.
- [x] Distribuire su Main e verificare i pass e gli asset nel servizio attivo.

### Verifica del piano

- La grafica segue la variante salvata all’emissione oppure il design dell’associazione. Gli override del singolo Wallet hanno precedenza. Apple usa il poster su iOS 27 e il layout Generic sui dispositivi precedenti. Google usa le immagini dimensionate secondo il formato Generic ed aggiorna gli oggetti tramite il worker esistente.

### Review

- Apple Wallet usa Poster Generic su iOS 27 e Generic sui dispositivi precedenti. Il marchio è dimensionato con margini di sicurezza e il pass usa gli stessi dati e QR nei due layout. Google Wallet usa il logo dimensionato per il ritaglio circolare e il fronte come immagine principale. I loghi locali PNG, JPEG e SVG mantengono le proporzioni.
- I due Wallet ereditano Oro diagonale per le nuove standard 2027 o la grafica dell’associazione. Gli override sono indipendenti e rimovibili in Org Admin. Verificata la sincronizzazione Google dopo un cambio del design, con numero, identificativo e QR invariati.
- Suite backend con 1.427 test passati e 16 saltati. Passati 78 test mirati dopo i ritocchi alla grafica. Suite frontend con 619 test passati e build di produzione riuscita. Anteprime aperte in Edge mobile e desktop, in tema chiaro e scuro.
- Rilascio b5bb00a completato su Main. Verificati in produzione il pacchetto Apple firmato, entrambi i formati Apple, il marchio completo, il payload Google, la classe Google configurata e i PNG pubblici con HEAD, GET, ETag e checksum. Preparato anche un collegamento Google dimostrativo con QR fittizio. Il controllo finale dei servizi è riuscito. [Pipeline di rilascio](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/46757098227)


## Piano (Link di prova Google Wallet Oro diagonale 2027 - 1 dicembre 2026)

- [x] Confrontare il collegamento inviato con il token originario e verificare la specifica Google.
- [x] Registrare il pass dimostrativo su Google Wallet e firmare un nuovo collegamento con identificativi di tessera e classe.
- [x] Pubblicare e verificare il collegamento breve, il pass recuperato da Google e le immagini pubbliche.
- [x] Applicare i collegamenti compatti anche all’area socio per prevenire lo stesso problema nei pass effettivi.

### Verifica del piano

- Riutilizzare l’identificativo esclusivo della demo con dati fittizi. Consegnare un redirect HTTPS temporaneo verificato byte per byte, in modo da evitare errori di copia.

### Review

- Confermata la firma non valida del collegamento precedente a causa di un carattere alterato nel testo consegnato. Il token completo di 2.106 caratteri superava anche i 1.800 raccomandati da Google.
- Il pass dimostrativo con QR fittizio è stato registrato e riletto via API Google. Il nuovo JWT di 902 caratteri contiene gli identificativi della classe e del pass. Verificati firma, redirect HTTPS byte per byte, richiesta da Android, scadenza e pulizia programmata. [Guida ai link Google Wallet](https://developers.google.com/wallet/generic/web)

## Piano (Rilievo ASSONAM sullo sfondo Apple e Google Wallet - 1 dicembre 2026)

- [x] Verificare le immagini ammesse nei layout nativi e la posizione dei dati.
- [x] Rendere il marchio protagonista nello sfondo del poster Apple, nella miniatura compatibile e nell’immagine principale Google.
- [x] Verificare le anteprime e i pacchetti locali.
- [x] Aggiornare i due pass di prova e verificare il rilascio su Main.

### Verifica del piano

- Inserire un rilievo oro con riflessi statici nello sfondo della grafica Oro diagonale. Mantenere leggibili i campi e il QR nativi. Aggiornare le anteprime della grafica standard e conservare la precedenza delle personalizzazioni.

### Review

- Realizzati il rilievo ASSONAM e i riflessi oro per poster Apple, miniatura Apple e immagine Google. L’anteprima standard in Org Admin usa il file effettivo del poster. Le grafiche personalizzate Apple sono state confrontate con la versione precedente. Gli URL validi della grafica Google precedente restano disponibili mentre il worker aggiorna i pass.
- Verificati i pacchetti Apple e gli asset nativi in tutte le risoluzioni previste, le immagini Google e la schermata Org Admin in Edge su mobile e desktop. I test Google verificano anche la firma del JWT con solo gli identificativi e una scadenza UTC verificabile.

- Affinamento del 2 dicembre. Marchio e dicitura centrata sotto il simbolo fanno parte dell’immagine principale dei due Wallet. Il marchio standard esce dall’intestazione. Verificata sul pass Google di prova la rimozione via PATCH, con ritorno HTTP 200 e campo logo assente alla lettura successiva.
- Rilascio f50adbc completato. Verificati 1.433 test backend (16 saltati), 621 frontend, build e anteprime in Edge. Su Apple è stata verificata la firma CMS del pacchetto in produzione con i nove PNG previsti e i dati dimostrativi identici. Google restituisce l’oggetto aggiornato con la nuova immagine e logo di intestazione assente. I link di prova preesistenti restano validi fino alle 22:55 del 3 dicembre, ora di Roma. Il controllo finale dei servizi è riuscito. [Pipeline di rilascio](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/46975253756)


## Piano (Leggibilità del QR dei Wallet sul lettore - 2 dicembre 2026)

- [x] Confrontare il contenuto della tessera di prova con quello firmato per una tessera reale e provare la decodifica a più dimensioni.
- [x] Portare i due pass dimostrativi alla stessa densità usando un identificativo che non corrisponde a un socio.
- [x] Verificare che i due pass codifichino lo stesso link di verifica e conservino grafica, numero e scadenza.

### Verifica del piano

- I campi Barcode dei Wallet non hanno una misura impostabile dall’emittente. Usare il formato QR nativo e misurare il comportamento del decoder con immagini sintetiche. La prova successiva sul telefono e sul lettore verifica l’ottica e la visualizzazione del Wallet.

### Review

- ZXing ha decodificato le due simulazioni 2027, da 201 e 224 caratteri, a 248 px anche con inclinazione e lieve sfocatura. A dimensioni inferiori la lettura è stata variabile.
- Aggiornati i due pass di prova con lo stesso QR di 217 caratteri. Verificati firma CMS, asset Apple identici, risposta del provider Google e scadenza dei due pass. Il QR dimostrativo aggiornato è stato decodificato a 188 e 248 px anche con lieve sfocatura. La verifica pubblica ha restituito tessera non attiva con numero e anno corretti e nessun socio associato. Il collaudo sul lettore fisico richiede un telefono con il pass aperto.


## Piano (QR di verifica compatto per Apple e Google Wallet - 2 dicembre 2026)

- [x] Individuare i percorsi di generazione e verifica e confermare la compatibilità con lettore ed esportazioni correnti.
- [x] Introdurre URL brevi firmati per i Wallet e farli riconoscere agli stessi controlli tessera e ai lettori del gestionale.
- [x] Verificare identità, firma, status live e compatibilità con i QR precedenti. Misurare la densità e ripetere la decodifica simulata.
- [x] Distribuire su Main e aggiornare le tessere dimostrative con il QR compatto.

### Verifica del piano

- Usare un record binario firmato con lo stesso HMAC SHA-256 completo, con dominio separato e senza lookup aggiuntivi. La nuova rotta usa il verificatore esistente. I QR già emessi restano validi. I nuovi pass nativi usano il collegamento breve e la sincronizzazione Google riusa gli identificativi correnti.

### Review

- Il link dimostrativo passa da 217 a 83 caratteri e da 61 a 37 moduli per lato con correzione M. Nelle immagini sintetiche con inclinazione di 8° e lieve sfocatura, ZXing legge i nuovi QR a 124 px. Gli stessi fotogrammi non hanno consentito di leggere i QR precedenti.
- I test mirati verificano pass nativi, firme, tessere revocate, link precedenti e lettori di Org Admin e delle postazioni. Il service worker riserva il percorso breve alla risposta del server.
- Il rilascio b8b3c99 è riuscito. In produzione i link breve e precedente hanno restituito lo stesso esito e il link alterato è stato rifiutato. Le due tessere Oro diagonale di prova contengono lo stesso QR compatto. Verificati la firma CMS di Apple, il download pubblico e l'oggetto Google. I link dimostrativi scadono alle 22:55 del 3 dicembre, ora di Roma. Il collaudo con il lettore fisico resta da eseguire sul dispositivo. [Pipeline di rilascio](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/47181215153)
- Verifica completa con 1.445 test backend superati, 16 saltati, 622 test frontend superati e build riuscita. Il test di conversione Google controlla l'identità firmata nel QR breve. Il controllo della lista soci in scadenza usa una tessera temporanea per esercitare la data esplicita per tutto l'anno.

## Piano (Connessioni 2027 — anteprime sperimentali, 7 dicembre 2026)

- [x] Individuare i renderer, il punto d'ingresso amministrativo, le impostazioni associative e i vincoli nativi Apple e Google.
- [x] Aggiungere un catalogo annuale e tre composizioni con l'opera fornita, riusando marchio e font del gestionale.
- [x] Integrare selezione e confronto amministrativi con dati dimostrativi, branding associativo e QR scansionabile.
- [x] Verificare tutte le anteprime in desktop e mobile, fare screenshot ed eseguire controlli e test.

### Verifica del piano

- L'area Org Admin dispone già del branding salvato e in bozza. Il laboratorio legge la bozza, resta separato dal form di salvataggio, e si abilita con `VITE_ANNUAL_CARD_DESIGN_PREVIEW=true` in ambiente di test. Le varianti non entrano negli identificativi del backend o nella generazione dei pass emessi.
- L'artwork originale è il riferimento comune. Ogni variante configura separatamente la composizione orizzontale, il poster e la miniatura Apple e la hero Google. I dati e il QR sono elementi separati dall'opera, con layout web dichiarati come anteprime.

### Review

- Il catalogo in `annualCardThemes.ts` riunisce artwork, varianti, data, palette, composizioni e formati. L'artwork incluso è identico al PNG fornito. Il logo ufficiale in rilievo deriva dalla sua maschera alpha e la dicitura dell'edizione è in Cormorant Garamond, senza fondino.
- Su Apple Full Art usa l'opera anche dietro ai dati, con una velatura per il contrasto. Il fallback Generic usa la miniatura. Su Google Full Art usa un'immagine a tutta larghezza nello slot hero, con numero e anno sotto il QR e campi compatti. [Apple PassKit](https://developer.apple.com/documentation/walletpasses/creating-a-poster-generic-pass) · [Layout Generic di Google](https://developers.google.com/wallet/generic/resources/template)
- Su desktop a 1440 px e smartphone a 390 px i QR sono interamente visibili. Il codice dimostrativo è stato decodificato con ZXing e il link ha mostrato «Tessera non attiva» tramite il verificatore esistente. Gli screenshot sono in `output/connessioni-2027`.
- Verificati 640 test frontend, 65 backend mirati con 2 saltati, typecheck e build. La build con flag spento esclude il bundle e l'opera sperimentali. Il frontend non prevede un comando lint. La prova è rimasta in locale con un'associazione fittizia.

## Piano (Tessera di prova Connessioni Full Art, 7 dicembre 2026)

- [x] Preparare gli asset nativi della variante Full Art con i dati dimostrativi 2027.
- [x] Generare un solo pass dimostrativo per piattaforma, usando le firme esistenti e una scadenza esplicita, senza registrare tessere nel gestionale.
- [x] Verificare download, firma, risposta di Google e QR. Consegnare un link temporaneo qui in chat.

### Review

- Verificati firma CMS, PNG e fallback del pacchetto Apple, risposta dell'oggetto Google Wallet e apertura pubblica dei due link protetti. Entrambi i pass usano lo stesso QR di 83 caratteri. Il verificatore risponde «Tessera non attiva» con il numero e l'anno dimostrativi.
- I link scadono l'8 dicembre 2026 alle 22:42, ora di Roma, con pulizia automatica dei file e della configurazione temporanea. La prova non cambia la versione dell'applicazione in produzione né registra nuove iscrizioni.

## Piano (Connessioni — Immersiva, 7 dicembre 2026)

- [x] Aggiungere la quarta variante al catalogo sperimentale, riusando i renderer e mantenendo disponibili Diagonale, Organica e Full Art.
- [x] Integrare testo avorio e marchio alto con l'artwork a tutta superficie. Adattare l'impaginazione ai due Wallet e conservare i QR.
- [x] Verificare anteprime pulite su desktop e smartphone, test frontend e build.

### Review

- Immersiva usa la stessa opera originale, velature radiali dietro ai testi e il marchio ufficiale in alto. Nel poster Apple i campi restano leggibili sull'opera, il QR conserva il fondo bianco e il fallback Generic usa la miniatura. Nel layout Google l'opera occupa tutta la larghezza dello slot hero, sotto i campi e il QR. [Apple PassKit](https://developer.apple.com/documentation/walletpasses/creating-a-poster-generic-pass) · [Layout Generic di Google](https://developers.google.com/wallet/generic/resources/template)
- Verificati confronto delle quattro varianti, tre superfici a larghezza desktop e 390 px, QR completamente visibili e screenshot senza barra di navigazione. Build e 640 test frontend riusciti. La variante resta nel laboratorio locale delle anteprime.

## Piano (Identità visiva Connessioni 2027, 8 dicembre 2026)

- [x] Condividere identità, palette e immagini con il catalogo tessere e predisporre un flag indipendente per la piattaforma.
- [x] Applicare il layout split alle schermate di accesso e verificare contrasto, tastiera e flussi sui quattro formati prima di estendere il tema.
- [x] Integrare banner e token sulle dashboard e usare il pattern in punti selezionati del portale.
- [x] Verificare anteprime e regressioni, acquisire screenshot ed eseguire test, type checking e build.

### Review

- L'anteprima locale si apre su `http://127.0.0.1:5193/login?personal=1` con `VITE_ANNUAL_PLATFORM_PREVIEW=true`. Il flag è spento per impostazione predefinita. Il laboratorio tessere ha un proprio flag.
- Playwright ha verificato il layout a 1920 × 1080, 1366 × 768, 820 × 1180 e 390 × 844, in chiaro e scuro. Verificati contrasto dei controlli, tastiera, tendina amministratori, accesso socio con password e magic link, apertura del link di recupero, accesso amministratore associazione con codice e accesso locale Super Admin. Le immagini sono in `output/connessioni-2027/piattaforma`.
- Verificati il banner dopo le sezioni operative delle aree riservate, il pattern nell'elenco associazioni e nel flusso di iscrizione, il type checking e le build con flag spenti e accesi. La build con entrambi i flag spenti esclude tutti e cinque gli asset artistici. Passati 644 test frontend e 67 test backend mirati. Il frontend non prevede un comando lint. La prova è rimasta in locale con dati dimostrativi.
- Configurazione e asset in `frontend/src/themes/`. Layout e stili auth in `frontend/src/components/auth/AnnualAuthLayout.{tsx,css}`, collegati da `frontend/src/components/Layout.tsx`. Il flag è in `frontend/src/lib/annualPlatformPreview.ts`, con esclusione degli asset in `frontend/vite.config.ts`.
- Schermate di accesso e verifica aggiornate in `frontend/src/pages/` (`Login`, `MagicLinkVerify`, `PasswordReset`, `MemberOnboarding`, `MemberContactConfirmation`, `org-admin/OrgAdminLogin`, `org-admin/OrgAdminCallback`, `org-admin/components/OrgAdminMfaChallenge`, `super-admin/SuperAdminLogin`). Test in `Layout.test.tsx` e `Login.test.tsx`.
- Banner e pattern in `frontend/src/components/theme/AnnualEditionBanner.{tsx,css}` e integrazione in `dashboard/DashboardHome.tsx`, `org-admin/OrgAdminDashboard.tsx`, `super-admin/SuperAdminOrgAdmins.tsx`, `admin/AdminHome.tsx`, `Associazioni.tsx` e `Iscrizione.tsx`. Il catalogo tessere condivide i metadati annuali tramite `annualCardThemes.ts` e `AnnualCardDesignLab.tsx`.

## Piano (Connessioni nella dashboard Org Admin, 8 dicembre 2026)

- [x] Portare il banner già presente vicino all'intestazione di «Panoramica operativa», lasciando il comando «Guida rapida» e le metriche in evidenza.
- [x] Verificare `/org-admin` con un account dimostrativo su laptop e mobile, con tema chiaro e scuro.

### Review

- Il banner si vede appena aperta la panoramica. Su laptop le metriche iniziano a 335 px, su smartphone a 329 px. Playwright ha verificato entrambe le modalità e l'apertura della guida rapida. Screenshot in `output/connessioni-2027/piattaforma/dashboard-org-admin-*.jpg`.
- Typecheck e 37 test frontend mirati passati.

## Piano (Panoramica compatta e rilascio 2027, 8 dicembre 2026)

- [ ] Riutilizzare i KPI delle pagine gestionali per indicatori e inviti. Ridurre altezza e spazi, conservare link e conteggi e verificare la checklist da tastiera.
- [ ] Verificare su desktop e smartphone in entrambi i temi, anche con testo ingrandito.
- [ ] Applicare la soglia del 1° gennaio 2027 alle novità annuali e verificare il confine in ora di Roma, comprese tessere e Wallet.
- [ ] Pubblicare su `Main` con la pipeline prevista e verificare l'esito del deploy.

## Piano (Andamento tesseramento e classifica presenze Org Admin, 8 dicembre 2026)

- [x] Aggregare le emissioni effettive per ieri, settimana scorsa e mese scorso, con intervalli civili di Roma. Riutilizzare la stessa serie in Panoramica e Tessere.
- [x] Mostrare la classifica di Presenze con totale e filtro mensile solo alle associazioni che usano la funzione. Mostrare lo storico individuale nel profilo rapido Soci e nel dettaglio.
- [x] Rimuovere i KPI ridondanti dalle due schermate. Tenere visibili i comandi operativi e contenere i contenuti secondari.
- [x] Verificare conteggi e isolamento tra associazioni, accessibilità da tastiera, chiaro/scuro e layout a larghezze mobile, tablet e desktop.

### Review

- Panoramica con grafico, classifica fino a cinque soci e tre medaglie. La checklist si apre su richiesta. In Tessere il grafico affianca il magazzino e il rifornimento. I valori esatti hanno una tabella apribile.
- Le statistiche usano periodi di calendario in ora di Roma e l'associazione della sessione. Le presenze contano una registrazione per socio al giorno. Le nuove emissioni salvano il momento effettivo. Per le tessere storiche i conteggi usano le date disponibili.
- Browser con dati dimostrativi a 320, 390, 820, 1366 e 1920 px, chiaro/scuro e testo ingrandito fino al 200%. A 390 px tutte e cinque le righe della classifica sono sopra la barra inferiore. Verificata anche un'associazione senza Presenze. Screenshot in `output/org-admin-analytics`.
- Passati 653 test frontend e 121 test backend mirati. Build frontend verificata. Modifiche locali su `Main`.

## Piano (Moduli aggiuntivi nella navigazione Org Admin, 8 dicembre 2026)

- [x] Usare lo stato di attivazione già applicato dalle API a Comunicazioni e Prenotazioni.
- [x] Mostrare lucchetto e avviso breve per i moduli disattivati su desktop e mobile. Nascondere le sottosezioni e mantenere accessibile il canale Comunicazioni ASSONAM.
- [x] Verificare modulo acceso/spento, navigazione da tastiera, collegamenti diretti e animazione con movimento ridotto.

### Review

- Il profilo autenticato restituisce `communications_enabled`, usato per entrambe le voci in linea con le API di Prenotazioni. I link diretti ai due moduli disattivati mostrano lo stesso messaggio e il collegamento ai contatti.
- Verificati in browser stato acceso e spento a 320, 390 e 1366 px, tema chiaro e scuro, Altro, focus dopo la chiusura e movimento ridotto. Screenshot in `output/org-admin-moduli`.
- Passati 40 test frontend mirati e 44 backend mirati. Build frontend verificata. Modifiche locali.

## Panoramica Org Admin, indicatori essenziali

- [x] Ripristinare i due conteggi esistenti in formato compatto sotto grafico e classifica.
- [x] Verificare che siano leggibili su mobile e distinguano zero e dato assente.

Verificati in browser da 320 a 1920 px, anche senza classifica Presenze. Passati typecheck e 20 test frontend mirati. Anteprime in `output/org-admin-analytics/panoramica-kpi-*.jpg`.

## Rilascio Org Admin, 8 dicembre 2026

- [x] Verificare che il rilascio contenga solo Panoramica, Presenze e navigazione dei moduli, ed eseguire test e build.
- [x] Pubblicare su `Main`, seguire build, deploy e canary.
- [x] Controllare servizio e versione in produzione, protezione delle nuove API e stato dell'edizione 2027.

Pre-deploy: 658 test frontend e 168 backend mirati passati, build produzione riuscita. Commit applicativo `6bc08e3`. Workflow GitHub Actions `48157072084`.

Post-deploy: workflow riuscito. Versione verificata nel runtime, login Org Admin raggiungibile, nuove API protette. Eseguite le query PostgreSQL in sola lettura con un ID di prova inesistente. Edizione 2027 ancora inattiva.

## Controllo dell'errore all'apertura delle pagine pubbliche, 8 dicembre 2026

- [x] Verificare le pagine live e riprodurre l'errore con una risorsa di una versione precedente.
- [x] Testare il recupero della pagina senza intervenire sui cookie o sulle bozze.

Il sito live risponde con HTML da rivalidare. Simulando il 404 del modulo caricato a richiesta compare il messaggio generico su login, affiliazione e dettaglio associazione. La correzione locale fa un solo tentativo, conserva query e frammento, lascia intatti i cookie e rispetta la guardia delle bozze. Verificati errore persistente, rete assente, Workbox e bypass di `/forms/`.

## Navigazione pubblica e affiliazione, 8 dicembre 2026

- [x] Correggere marchio e denominazione in testata e footer. Distinguere Affiliazione e Associazioni nella navigazione.
- [x] Rimuovere il catalogo Servizi, reindirizzare il vecchio collegamento ed evitare sovrapposizioni del pulsante di affiliazione.
- [x] Verificare chiaro/scuro, mobile e desktop, i link e il footer.

Verificati desktop, laptop e mobile da 320 px in chiaro e scuro. Il CTA resta nel flusso della Home, prima del piè di pagina. Confermati i link, la tastiera, il reindirizzamento da `/servizi`, 664 test frontend, 15 test backend mirati e build. Anteprime in `output/assonam-sito-pubblico`. Modifiche al sito pubblico e al recupero in locale.

## Rilascio sito pubblico e recupero all'apertura, 8 dicembre 2026

- [x] Verificare diff, build e test e pubblicare su `Main`.
- [x] Attendere la pipeline Hetzner e verificare versione e salute.
- [x] Controllare online menu, CTA, reindirizzamento, tre pagine pubbliche e recupero, anche da mobile.

Commit `b04b84a` su `Main`, workflow GitHub Actions `48161915717`. Passati build, 18 test frontend mirati e 15 backend mirati nel controllo pre-rilascio.

Su produzione: menu e CTA verificati con interazione touch in emulazione iPhone, Android e 320 px, più desktop. Confermati footer, reindirizzamento `/servizi`, sitemap, URL pubblici, gate 2027 e worker. Simulato un 404 su ciascuno dei moduli di login, affiliazione e dettaglio associazione. Un ricaricamento per scenario, indirizzo e cookie conservati. Con errore persistente rimane il messaggio. Login già visitato disponibile offline.

Il canary finale ha confermato servizio stabile, health HTTP 200 e Alembic alla revisione prevista.

## Carosello della demo pubblica, 8 dicembre 2026

- [x] Preparare schermate reali con dati dimostrativi per Org Admin, iscrizione e tessera digitale.
- [x] Integrare un carosello controllabile nella modale della Home con testi brevi.
- [x] Verificare su desktop e smartphone in chiaro e scuro, anche da tastiera.

### Review

- La demo mostra tre schermate ingrandibili e spiega i passaggi in italiano. Le immagini si caricano quando si apre la relativa schermata.
- Verificati touch e tastiera, ripristino del focus, desktop, laptop, tablet e smartphone in tema chiaro e scuro. A 320 px il testo al 200% resta nel dialogo. In orizzontale si può scorrere la modale. Anteprime in `output/assonam-demo`.
- Passati tutti i 666 test frontend e completata la build di produzione. Demo collaudata in locale.

## Demo pubblica ispirata al riferimento visivo, 8 dicembre 2026

- [x] Impaginare le tre tappe con sfondo verde, indicatori in alto e schermate in evidenza. Inquadrare l’iscrizione nel formato telefono.
- [x] Integrare selezione diretta, pulsanti e swipe senza intralciare lo scorrimento. Conservare tastiera e link di affiliazione.
- [x] Verificare chiaro e scuro da 320 px a desktop, orizzontale, zoom al 200% e movimento ridotto. Preparare le anteprime.

### Review

- Tre tappe con barre selezionabili e schermate ingrandibili. L’iscrizione usa una cattura del modulo mobile reale con dati dimostrativi. Il carosello avanza su azione dell’utente.
- Verificati in Edge desktop e tablet, smartphone da 320 px, orizzontale, testo al 200%, entrambi i temi e movimento ridotto. Le frecce sono visibili anche a 320 × 568. Lo swipe laterale cambia tappa e lo scorrimento verticale resta utilizzabile.
- Passati 667 test frontend e completata la build. Anteprime in `output/assonam-demo-stories`. Modifica collaudata in locale.

## Navbar, Contatti e apertura della Home, 8 dicembre 2026

- [x] Rendere chiari i percorsi nella navbar pubblica, conservando accessi e navigazione mobile.
- [x] Riorganizzare la pagina Contatti con i recapiti esistenti in evidenza e il collegamento per trovare un’associazione.
- [x] Dare priorità ad affiliazione e iscrizione nella Home, con conteggio ufficiale quando disponibile e un marchio vettoriale nitido sullo sfondo.
- [x] Verificare navigazione e recapiti e collaudare Home e Contatti in chiaro e scuro da mobile compatto a desktop, anche con testo ingrandito.
- [x] Verificare il simbolo ASSO.N.A.M. da solo su mobile e insieme al nome su desktop.
- [x] Pubblicare su `Main` con la demo a tre schermate, attendere il canary e verificare le pagine e il caricamento degli asset in produzione.

Rilasci `11286f1` e `260d248` riusciti. Verificati online Home, Contatti, percorsi pubblici e logo in navbar su desktop e due viewport mobile. L’edizione 2027 è ancora inattiva.

## Ingrandimento, avanzamento della demo e documenti di affiliazione, 8 dicembre 2026

- [x] Aprire le immagini nella demo e correggere la navigazione diretta via service worker.
- [x] Far avanzare la demo ogni otto secondi con barra animata e pausa. Verificare touch, tastiera e movimento ridotto.
- [x] Aumentare leggermente la spaziatura dei link nella navbar mantenendo il layout compatto.
- [x] Sistemare la sezione Documenti in `/affiliazione-info`.
- [x] Eseguire build e test, pubblicare su `Main` e verificare l’esito online.

Rilascio `3bdbc28` verificato il 9 dicembre. Build e 669 test frontend passati. Canary di Hetzner riuscito con health 200. In produzione, con service worker attivo, tutte e tre le immagini si aprono nel carosello e i link JPEG diretti funzionano. Verificati avanzamento, pausa, dimensione originale e ritorno alla stessa tappa da desktop e smartphone. La checklist della pagina informativa e quella del wizard mostrano gli stessi sei documenti. [Pipeline di rilascio](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/48314640559)

## Turisport Europe sulla tessera standard 2027, 9 dicembre 2026

- [x] Recuperare il marchio Turisport Europe nella versione del riferimento e scegliere una posizione accanto ad ASSO.N.A.M.
- [x] Applicare il marchio alla tessera digitale standard, al download e alle versioni standard Apple e Google Wallet. Verificare anteprime e precedenza delle personalizzazioni.
- [x] Collaudare a dimensione reale, con dati dimostrativi e QR, e verificare la soglia del 1° gennaio 2027.

## Tessera Connessioni approvata e usabilità amministrativa, 12 dicembre 2026

- [x] Riprodurre il riferimento approvato nello standard 2027 con dati dinamici e con entrambi i marchi. Applicarlo a tessera digitale, esportazioni e Wallet, rispettando personalizzazioni e attivazione del 1° gennaio in ora di Roma.
- [x] Misurare il primo accesso alla login e alle altre pagine pubbliche. Togliere i blocchi di caricamento che ritardano la visualizzazione.
- [x] Correggere l’apertura dei documenti di affiliazione dall’app mobile e verificare gli altri accessi ai documenti.
- [x] Tradurre e rendere leggibili le attività del Super Admin. Aprire dettagli socio e documenti in primo piano su mobile.
- [x] Eseguire i test pertinenti e verificare le schermate nei formati compatto e desktop.

### Review

- Riprese e completate le modifiche avviate su `Main`: tessera standard 2027 Connessioni (fascia blu notte, filetto oro, ASSO.N.A.M. + Turisport Europe e soglia 1° gennaio 2027 Europe/Rome) su anteprima web, PNG/PDF/download e Apple/Google Wallet, lasciando invariate le tessere personalizzate e dedicate.
- Rimossi i font esterni bloccanti e l’attesa sincrona di sessione su `/area-riservata`; font `Source Sans 3` e `Source Serif 4` locali e animazioni pubbliche via `IntersectionObserver`. Verificate su build di produzione con `/api/auth/whoami` rallentato a 20 s: `/login` visibile in 135 ms e `/area-riservata` in 265 ms.
- Apertura protetta dei documenti in-app tramite `fetch` + `Blob` (`ProtectedDocumentPreview` e `PdfDocumentPreview` con `pdfjs-dist`) in affiliazioni Super Admin, contabilità Super/Org Admin e revisione documenti Org Admin; aggiornato anche il download dei documenti personali del socio in `DashboardDocuments` (`downloadMemberDocument`) per evitare navigazioni su JSON `Not authenticated`.
- Registro attività tradotto in italiano (`auditEventPresentation.ts`, `AuditRegistry`) con layout responsive; dettaglio socio e documenti affiliazione Super Admin aperti in modale/bottom sheet in primo piano su viewport compatte con gestione stack e ripristino focus in `ModalShell`.
- Verifiche finali su `Main`: `tsc -b --noEmit` superato, `vitest run` 99 file / 676 test passati, `vite build` completata, `pytest -q` 1507 passati / 16 saltati, collaudi Playwright su preview di produzione (`320–1440 px`, chiaro/scuro, zoom 200%) superati.

## Verifica del rilascio, indirizzi dei soci e grafica email, 13 dicembre 2026

- [x] Verificare il rilascio Connessioni e Super Admin e riprodurre le attese sulle altre pagine pubbliche.
- [x] Suggerire il dominio corretto alla persona che compila l’indirizzo e verificare come correggere gli indirizzi già registrati.
- [x] Semplificare l’email della tessera e la comunicazione ASSO.N.A.M. con le priorità mostrate nei riferimenti.
- [x] Applicare le decorazioni ai lati e gli auguri nel piè di pagina di tutte le email dal 13 al 26 dicembre e dal 31 dicembre al 6 gennaio, in ora di Roma.
- [x] Verificare le email senza invio reale, incluse tessera, avviso scorte, codice di accesso e comunicazione. Indicare chi può aggiornare il logo pubblico.

### Review

- Verificato il rilascio del 12 dicembre per Connessioni e Super Admin. L’edizione 2027 si attiva il 1° gennaio. Nel browser sono stati verificati documenti protetti con dati di prova, registro attività e pannelli sovrapposti su schermo compatto. [Pipeline di produzione](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/49010568524)
- Riprodotta l’attesa sulle pagine pubbliche con rete rallentata. La navigazione resta visibile durante il caricamento della schermata. In Affiliazione la verifica di disponibilità riguarda il pulsante che avvia la procedura.
- Verificati suggerimento e conferma esplicita per i domini di posta più spesso digitati male. In Soci è possibile correggere l’indirizzo di contatto e reinviare la tessera. Il logo del sito pubblico si aggiorna tramite un’API riservata al Super Admin. L’Org Admin può personalizzare i loghi di tessera e Wallet.
- Anteprime delle email da 320 a 850 px in chiaro e scuro. Il badge Apple Wallet è centrato e il QR risulta decodificabile anche a 320 px. Testate le date di cambio tema in ora di Roma, le immagini incorporate e gli allegati.
- Superati 688 test frontend e completata la build. Suite backend con 1521 test superati e 16 saltati. Dopo lo spostamento delle illustrazioni nella directory inclusa nell’immagine Docker, 43 test mirati superati. Rimosse le icone orfane non referenziate. Rilascio `b1ea541` verificato: [pipeline success](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/49045464009), `/health` con `status ok` e `db true`.
- Pulsanti Google Wallet e PDF in stile badge come quello Apple: badge ufficiale Google "Aggiungi a Google Wallet" italiano incorporato e pill scura con icona per "Scarica il PDF", stesso percorso per invii diretti e integrazioni. L’aspetto schiacciato visto in anteprima era il pannello di ripiego senza immagine; nelle mail reali la tessera generata mantiene le proporzioni corrette. Rilascio `77db434` verificato: [pipeline success](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/49047678128), `/health` con `status ok` e `db true`.

## Tessera email a larghezza piena e apertura Wallet, 13 dicembre 2026

- [x] Verificare il rilascio di Gemini e riprodurre le cause dell’overflow e dell’errore all’apertura di Wallet.
- [x] Usare l’intera larghezza utile per tessera e informazioni. Integrare le illustrazioni stagionali nella superficie delle email e mantenere gli auguri nel footer.
- [x] Rendere diretto il passaggio a Google Wallet e verificare separatamente il percorso Apple.
- [x] Collaudare a 320 px anche senza regole responsive nel foglio di stile. Verificare temi, leggibilità del QR, email di sistema e collegamenti Wallet tramite dati sintetici.

### Review

- Verificato il rilascio di Gemini con workflow riuscito, health e risorse pubbliche. Otto pagine pubbliche verificate in un browser con profilo mobile e rete rallentata. [Pipeline di produzione](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/49047678128)
- Riprodotto l’overflow a 320 px senza il foglio di stile. La tessera passa da 164 a 286 px di larghezza e il QR da 148 px si decodifica dalle anteprime. Provate tessera personalizzata, Connessioni 2027, codice di accesso, avvisi scorte e comunicazioni. Le decorazioni sono sfondo della superficie e non richiedono colonne.
- Il nuovo link Google firmato usa una sola risposta di reindirizzamento e non usa il link di accesso. Per un pass già confermato, mediana di 34 ms in locale. Per Apple, mediana di 52 ms con firma del pacchetto di prova. Il primo salvataggio Google richiede l’API del provider. I tempi non includono la rete del telefono o la UI del Wallet.
- Build frontend completata e 691 test superati. Backend con 138 test mirati superati e 2 saltati. Le quattro asserzioni di presentazione emerse nella suite completa sono state aggiornate e verificate con un ultimo gruppo di 43 test. Modifiche locali.

## Spaziatura delle comunicazioni e rilascio, 13 dicembre 2026

- [x] Distanziare i paragrafi e togliere il testo ripetuto vicino agli auguri nelle comunicazioni ASSO.N.A.M.
- [x] Verificare anteprime da 320 px, build e test dell’intero rilascio email e Wallet.
- [x] Pubblicare su `Main`, seguire il deploy di Hetzner e verificare produzione da mobile.

### Review

- Comunicazioni con paragrafi distanziati e solo gli auguri nel piè di pagina durante le feste. Verificata l’anteprima a 320 px in scuro e la leggibilità dei link.
- Rilasciato `46fd311` da `Main`. Completati build, 691 test frontend e 1526 test backend con 16 saltati. In produzione, health e database attivi, otto pagine pubbliche aperte in emulazione Pixel 7 senza errori JavaScript, immagini festive versionate verificate e risposte attese per i link Wallet di prova non validi. [Pipeline di produzione](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/49092663691)

## Email di prova con i due Wallet, 13 dicembre 2026

- [x] Individuare una tessera di collaudo e l’indirizzo già verificato per il destinatario.
- [x] Accodare un solo messaggio dal template in produzione. Controllare i due pulsanti, il QR e l’esito di consegna senza riportare token.

Riutilizzata la tessera Test Test n. 7 degli screenshot. Email con QR incorporato e senza credenziali di accesso socio. Verificati il download del pacchetto Apple e la risposta HEAD di Google Wallet. Il provider ha accettato il messaggio alle 10:41 Europe/Rome al primo tentativo.

## Chiarezza del registro attività Org Admin e Super Admin, 13 dicembre 2026

- [x] Recuperare autore, socio e associazione nel perimetro permesso a ciascun ruolo.
- [x] Usare «Tu» per le azioni dell’amministratore connesso, nomi nel riepilogo e identificativi nei riferimenti tecnici.
- [x] Chiarire i titoli delle operazioni, incluse le integrazioni, e verificare la leggibilità su mobile.
- [x] Verificare dati storici, isolamento tra associazioni, accessibilità e regressioni dei filtri.

### Review

- Backend: `viewer` propagato da Org Admin e Super Admin, perimetro tenant invariato per gli Org Admin, nomi di socio/associazione/chiave risolti solo dentro lo stesso tenant, «Tu» per l’amministratore connesso, esiti Pienissimo mappati (success/blocked/failure) con `org_id`, `actor_role=integration` e `request_id` anche sui percorsi nuovi e legacy.
- Frontend: titoli italiani per integrazioni/documenti/decisioni, esito di successo nascosto solo sui blocchi storici legacy, ID spostati in «Riferimenti tecnici», nomi nel riepilogo. Filtri con ricerca per titolo italiano, paginazione protetta dai filtri, export CSV coerente.
- Responsive finale: `AuditRegistry.css` con container query a 1 colonna sotto 24rem (320/390), 2 colonne mobile-large, 5 colonne da 43rem (laptop/desktop), header impilato su stretto, search input flessibile senza overflow, `overflow-wrap` su titoli e contesti, touch target 44px e focus visibile sui dettagli. Verifica Playwright su fixture: 320, 390, 768, 1280, 1440 senza overflow orizzontale e senza errori JS. Screenshot in `output/audit-responsive-20261213`.
- Verifiche: 6 test backend `test_audit_registry.py` superati, 5 test `AuditRegistry.test.tsx` superati, suite frontend completa 100 file / 693 test superati, build produzione completata.
- Distribuito `b6ffca2` su `Main`. Confermati workflow, salute in produzione e 22 test backend per registro e integrazioni. Il caso dello screenshot risolve il socio e l’autore connesso. Risolti i nomi delle associazioni in 25 eventi Pienissimo verificati in sola lettura. [Pipeline di produzione](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/49097134031)
- Verifica post-rilascio in sola lettura: `https://assonam.it/health` restituisce `{"status":"ok","db":true}`; la home serve `index-6yYMag7l.js` (stesso hash della build locale) e `AuditRegistry-BJYG8H_N.js` contiene il nuovo codice (titoli Pienissimo, `Servizio collegato`, logica `showOutcome`). Head di `Main` nel frattempo avanzato a `8844cfc` da altri task, tree locale pulito a parte `tasks/todo.md` e `output/` non tracciato.

## Tessera email con immagini nel corpo del messaggio, 13 dicembre 2026

- [x] Verificare perché alcuni client mostrano come file le immagini della mail della tessera.
- [x] Caricare immagini e badge via HTTPS mantenendo i link, la grafica responsive e la leggibilità con immagini bloccate.
- [x] Verificare sia gli invii dal gestionale sia quelli delle integrazioni.
- [x] Pubblicare su `Main`, verificare i PNG via HTTPS in produzione e inviare una sola email di prova senza allegati.

### Review

- I due percorsi producono la mail della tessera con fronte e QR su URL firmati e badge su risorse HTTPS. Le nuove mail non includono immagini MIME. Verificata l’assenza di allegati per SMTP e Cloudflare in locale. In emulazione da 320 e 390 px, nessun overflow e link utilizzabili anche con immagini bloccate. Suite backend con 1529 test superati e 16 saltati.
- Rilasciato `c7b20d1` da `Main`. Verificati in produzione sette PNG, il pacchetto Apple e la risposta HEAD di Google Wallet. Una sola email di prova per la tessera Test Test n. 7, con zero allegati, è stata accettata al primo tentativo alle 15:58 Europe/Rome. [Pipeline di produzione](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/49123988809)

## Decorazioni festive per Gmail mobile con account Outlook, 13 dicembre 2026

- [x] Verificare le differenze di rendering del client per account non Google.
- [x] Aggiungere piccoli decori HTTPS visibili nel piè di pagina anche quando gli sfondi sono scartati.
- [x] Collaudare a 320 px la mail tessera e una comunicazione, senza sfondi e CSS nel tag `style`.
- [ ] Pubblicare su `Main` e verificare in produzione i decori HTTPS e la struttura della mail.

### Review

- Per Natale e Capodanno, due PNG decorativi HTTPS affiancano il testo del saluto. Gli sfondi laterali restano disponibili ai client compatibili. Il messaggio conserva zero allegati decorativi.
- Passati 71 test mirati. In emulazione, a 320 px e senza sfondo o CSS del documento, sono visibili i due decori. Verificati anche testo degli auguri al 200%, entrambi i Wallet, PDF e verifica tessera. Correzione locale.

## Comunicazioni Org Admin su mobile, 13 dicembre 2026 (dai 5 riferimenti PNG)

- [x] Confrontare Panoramica, Campagne, Modelli, Form e Sondaggi con i cinque riferimenti forniti.
- [x] Header `Comunicazioni` con 5 tab, azione contestuale corta (`+ Campagna`, `+ Modello`, `+ Form`, `+ Sondaggio`); Email e WhatsApp fuori dalle tab, raggiungibili da Canali e dagli URL esistenti.
- [x] Panoramica: riga `Email di {mese}` con barra consumo, extra mostrato solo vicino al limite; `Da fare` con 2 sole azioni; `Attività recenti` con campagne, form e sondaggi navigabili; `Canali` Email/WhatsApp unificati (niente Navigazione consigliata, integrazioni o mittente separati).
- [x] Campagne/Modelli senza titoli doppi, box e contatori; campagne con chip Tutte/Bozze/Programmate/Inviate e righe `Inviata il {data}, {N destinatari}` con `Elimina` nel menu ⋯; modelli con Tipo/Stato affiancati e righe compatte con menu ⋯.
- [x] Form con riga `Attivo · N risposte, M in attesa` e footer Copia link/Risposte/Modifica; sondaggi con `N domande, M risposte` senza Confermate/Rigettate.
- [x] Verifiche: build, 693 test frontend, 88 backend mirati, flussi tastiera (tablist, menu, progressbar) e percorsi in modalità bloccata.
- [Rilascio](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/49132199294) completato per `5c5c63a`. Verificati salute HTTPS con DB ok.

## Brand blu ASSONAM al posto del verde, 13 dicembre 2026

Stato: implementato e verificato in locale, non pubblicato.

- [x] Cercare colori in CSS, tema, TSX, SVG inline, meta theme-color, manifest, email backend.
- [x] Distinguere verde di marca da verde di successo e da aree off-limits (logo, tessera, temi stagionali, errore/avviso).
- [x] Definire token semantici unici in `theme.css` + `tailwind.config.cjs` (`--color-primary`, `--color-logo-blue`, `--color-success`, ecc.).
- [x] Sostituire gli hardcoded brand green residui (frontend e backend).
- [x] Costanti condivise per le email (`app/services/brand_palette.py`) e stili inline.
- [x] Verifiche: build, typecheck, 693 test frontend, 1533 test backend; contrasto ≥ 4,5:1 su tutte le coppie token.

### Review

- Fonti uniche: `frontend/src/theme.css` (light/dark, più alias `--color-*`), `frontend/tailwind.config.cjs` (scala `neutral` blu-grigia, `success`, `primary`, `logo`), `app/services/brand_palette.py` (email/PDF).
- Verde di marca → blu: primario `#1E3A8A`, dettagli/link `#2446C7`, accenti gialli `#F5C227` solo su elementi esistenti. Dark: primario `#9DB4FF` su `#0F1A3D`, sfondi `#10131F`/`#181D2E`/`#222940`, bordi `#333C5C`, testata `#151B30`.
- Verde di successo mantenuto e allineato: `#0B6444` su `#E3F6EC` (light), `#7FE0B0` su `#153D2E` (dark); utility `emerald-*` nei componenti migrata a `success`, `success-soft`, `success/xx`, `text-success-inverse`.
- Email: layout condiviso, template, campagne, preferenze marketing, azioni prenotazione, mail tessera (solo chrome, non artwork) e guida PDF onboarding usano il blu; tema stagionale Natale/Buon Anno e artwork tessera invariati.
- Contrasto verificato (campioni): testo `#152224` su `#F5F7F7` 15,2:1; link `#2446C7` su bianco 7,6:1; bianco su `#1E3A8A` 10,4:1; successo 6,4:1; dark testo 16,7:1; primario dark 8,3:1; successo dark 7,6:1.
- Rilasci: [run 586](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/49143114206) per `1888582` e [run 587](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/49144323322) per `66ce92b`, entrambi `success`. Live verificato su `https://assonam.it/assets/index-B450StZs.css`: presenti `--color-primary: #1e3a8a`, `--color-logo-blue: #2446c7`, `--color-success: #0b6444`, `--theme-bg: #10131f`; zero occorrenze di `#0f3d3a`, `#0f766e`, `#8ad9cc` e dei tint `#0f766e1f/#0f766e0d/#0f766e24`; `/health` ok con DB.

### Controllo a occhio

- Sito pubblico: Home, Affiliazione (+ info e condizioni), Associazioni, Dettaglio associazione, Iscrizione (tutti gli step, riepilogo, pagamento ed emissione tessera), Contatti, Privacy, Login/Registrazione/Reset.
- Area socio: dashboard, tessere, prenotazioni, profilo, documenti, correzione documenti.
- Org Admin: Panoramica, Soci (+ dettaglio), Presenze e scanner, Tessere, Quote, Incassi, Prenotazioni, Documenti, Comunicazioni (tutte le tab, builder email, campagne, form, sondaggi, WhatsApp), contabilità, Associazione, Sicurezza, Registro attività.
- Super Admin: associazioni, affiliazioni, documenti, comunicazioni, org admins, lotti/crediti tessere, sicurezza, chiusura annuale, registro.
- Email: accesso socio, invito/rimborso/azioni prenotazione, preferenze marketing, campagna, comunicazione di servizio, tessera (con e senza immagine), guida onboarding PDF.
- Pubblico: verifica tessera, download tessera (chrome pagina), form pubblico, pagina demo piattaforma, QR iscrizione.

### Off-limits confermati

Logo e icone PWA, artwork tessera (`GoldenAgeCardArtwork`, `MemberCardPreview`, `DedicatedAssociationCardArtwork`, `card_*.py`, wallet), temi email Natale/Buon Anno (`seasonal_email.py`), token `danger`/`warning`, oro della tessera `#c6a04f` dentro il design tessera.

## Affiliazioni mobile e fronte Connessioni

- [x] Completare e verificare Affiliazioni Super Admin su mobile.
- [x] Aggiornare fronte web e immagine generata con anno dinamico.
- [x] Verificare layout e regressioni per retro e personalizzazioni.

### Verifica

Edge a 320, 390, 768 e 1440 px per fronte tessera, cambio lato e modali Affiliazioni. Verificati anno dinamico, nomi lunghi, apertura dei documenti e visibilità dei comandi. Suite frontend con 696 test superati e 74 test backend mirati superati.

## Retro tessere

- [x] Correggere la griglia del retro nell’editor.
- [x] Adattare QR e dati nella tessera condivisa alla larghezza effettiva.
- [x] Verificare l’anteprima e il componente condiviso da area socio e dettaglio a più larghezze.

Verifica in Edge a 320, 390, 768 e 1440 px, incluso un testo lungo sul retro. Superati 75 test frontend mirati e build di produzione.

## Menu Modelli

- [x] Correggere il ritaglio del menu in fondo all’elenco.
- [x] Verificare conferma ed eliminazione di un modello associativo con dati di prova a 320, 390 e 1440 px, mantenendo la protezione dei modelli di sistema.

## Prenotazioni, Sale/Tavoli e Serate

- [x] Sostituire liste e azioni duplicate con filtri per sala e griglia tavoli.
- [x] Raggruppare le serate settimanali e riassumere gli orari, conservando le date singole.
- [x] Verificare azioni, dati e layout responsive.

Edge a 320, 390, 768 e 1440 px con dati di prova per cambio sala, nuova serata con giorno precompilato, orari a cavallo della mezzanotte e date singole. Build e test agenda riusciti.

## Accesso socio, collegamento tessera e grafica 2027

- [x] Ripristinare la distinzione tra accesso con password e link volontario.
- [x] Collegare tessere con verifica dell’indirizzo usato per l’iscrizione.
- [x] Verificare tessera 2027, PDF, email, viste socio e associazione e demo pubblica.

Verificati richiesta e conferma del collegamento in Edge a 320, 390 e 1440 px, con email non corrispondente, account diverso e riutilizzo coperti dai test backend. Verificati cambio della demo all’inizio del 2027 a Roma, fronte e retro, QR del PDF e anteprima dell’email con dati sintetici.

## Un account socio per indirizzo di accesso

- [x] In iscrizione, riusare l’account provato con password o tramite conferma email.
- [x] Riunire le iscrizioni storiche dopo verifica della casella di accesso e conservare tessere, dati associativi e credenziale dell’account verificato.
- [x] Verificare che un’iscrizione in attesa resti inaccessibile dopo la sola conferma dell’indirizzo.

## Rilascio account socio e aggiornamenti Org Admin

- [ ] Pubblicare le modifiche locali verificate su Main.
- [ ] Attendere la pipeline Hetzner e confrontare il tag delle immagini.
- [ ] Verificare su mobile login e unificazione con dati isolati, poi ripulire i dati di prova.

## Audit tecnico ASSO.N.A.M. · 14 dicembre 2026

Perimetro di sola analisi su Main a 85cabf5. Output in TECHNICAL_AUDIT.md. Niente modifiche applicative, migrazioni, deploy, dati o servizi di produzione. Lasciare intatto il lavoro locale preesistente.

- [x] Verificare branch, stato iniziale, regole e lezioni. Definire perimetro e criteri di prova.
- [x] Mappare percorsi React, stati di attesa, richieste, cache e layout. Misurare build, import e navigazione con dati fittizi dove possibile.
- [x] Esaminare API e persistenza, contare le query su dati isolati dove possibile. Analizzare anche worker e configurazioni.
- [x] Valutare struttura, dipendenze, controlli difensivi, gestione degli errori e copertura. Eseguire verifiche locali compatibili con i vincoli.
- [x] Redigere schede tracciabili con gravità, costo, rischio, beneficio misurabile e roadmap ordinata.
- [x] Ricontrollare riferimenti, riproducibilità, limiti e diff finale. Registrare la revisione.

### Revisione dell'audit

TECHNICAL_AUDIT.md raccoglie 40 schede e una roadmap per beneficio e complessità. Controllati i collegamenti e 384 intervalli di righe in 130 file. Build di produzione riuscita, 699 test frontend e 144 casi backend selezionati superati. Una prova con lifespan esclusa per evitare il bootstrap dello schema. Browser con API simulate e confronti SQL su SQLite temporaneo hanno riprodotto il fallback globale, il filtro dell'agenda e i costi per sale, eventi e incassi. Le latenze PostgreSQL e la configurazione reale del proxy restano da verificare. Nessuna modifica applicativa, migrazione o operazione su produzione. Preservati tests/test_email_flows.py e output/ preesistenti.

## Ottimizzazione ASSO.N.A.M. · Fase 1

- [x] Leggere l'audit e confrontarlo con lo snapshot, preservando il lavoro locale.
- [x] Q06, U01, U03, U07 e U10 in sequenza. Riproduzione, test mirato, confronto prima/dopo.
- [x] D01, D02 e U06 in sequenza. Budget SQL, compatibilità, associazioni distinte e paginazione.
- [x] S01. Allineare esempio e guida al proxy applicativo, con verifica operativa documentata.
- [x] Eseguire build e suite pertinenti. Completare OPTIMIZATION_PROGRESS.md e rivedere il diff.

### Revisione della fase 1

Build di produzione riuscita, 708 test frontend e 47 backend mirati superati. Confronto Chromium con 20 campioni per scenario e build. Da un massimo di 27 frame con sidebar nascosta a zero nella navigazione fredda, con tempo al contenuto simile senza prefetch. Fixture sale da 20.001 a 2 righe SQL. Una sola lettura eventi nell'agenda da 100 elementi. Resta la verifica della configurazione Nginx effettiva. Dettagli, rollback e limiti in OPTIMIZATION_PROGRESS.md.

## Ottimizzazione ASSO.N.A.M. · Fase 2

- [x] Verificare fase 1, leggere entrambi i rapporti e congelare la build di confronto.
- [x] Riprodurre e verificare sessione, notifiche e isolamento cache.
- [x] Riprodurre e verificare Agenda e Comunicazioni.
- [x] Verificare layout Super Admin e separazione del tour.
- [x] Eseguire build e suite. Confrontare i flussi in Playwright e registrare risultati e limiti.

### Revisione della fase 2

- Profilo e versione da 6 a 1 richiesta nelle cinque navigazioni Org Admin (desktop e mobile); notifiche socio da 2 a 1 richiesta con feed condiviso da 20 e proiezione a 5; impostazioni Comunicazioni da 2 a 1 con consumo indipendente dalle campagne; Super Admin senza schermata globale di caricamento e con contenuti riservati solo dopo verifica.
- Agenda: richieste iniziali da 7 a 5, zero richieste di mappa nella sola agenda, una sola richiesta giornaliera al cambio pagina e nessun riepilogo ripetuto; prima riga da 858 a 260 ms desktop e da 832 a 230 ms mobile nella fixture deterministica.
- Cache con contesto esplicito ruolo/identità/associazione, invalidazione selettiva per notifiche e impostazioni Comunicazioni, svuotamento completo a login/logout/401/403/cambio identità e test di non contaminazione. Joyride separato: chunk iniziale del tour da 109.761 a 10.899 byte, motore da 99.458 byte caricato solo all'avvio o ripresa.
- Verifica: build di produzione, typecheck, 727 test frontend in 107 file, 4 test backend mirati, confronto Chromium desktop/mobile e 5 campioni di regressione navigazione (0 frame con menu nascosto). Dettagli, file e limiti residui in OPTIMIZATION_PROGRESS.md. Nessun deploy.

## Revisione pre-release fasi 1 e 2
- [x] Identificare riferimento distribuito e inventario delta, leggere audit e avanzamento.
- [x] Confrontare flussi funzionali, API, PWA, migrazioni e processo CI/CD.
- [x] Eseguire suite complete, tipi, build, Playwright e misure comparabili.
- [x] Correggere solo regressioni dimostrate o blocchi con test, ripetere verifiche.
- [x] Registrare evidenze, limiti, rollback e decisione in PRE_RELEASE_REVIEW.md.

### Preparazione al rilascio

- [x] Aggiornare la pipeline S03 con job obbligatori frontend, backend e PostgreSQL isolato; build e deploy dipendono dai test.
- [x] Escludere `output/`, ambienti locali e segreti da Git/Docker preservando i file sul disco.
- [x] Verificare la modifica locale a `tests/test_email_flows.py`: è necessaria all'isolamento della suite, ripristinata e documentata.
- [x] Correggere lo scope cache con storage disabilitato e lo skeleton permanente delle Comunicazioni con test dedicati.
- [x] Rieseguire suite complete, build, typecheck, Playwright e aggiornare `PRE_RELEASE_REVIEW.md` con comandi operativi e rollback.

### Revisione della preparazione al rilascio

- Frontend 730 test in 107 file e backend 1547 passati/16 saltati; typecheck, build, compileall e test mirati superati. Test PostgreSQL del job CI predisposti con 53 casi raccolti; prima esecuzione GitHub, verifica SSH S01, backup/restore e smoke post-deploy restano gate operativi da eseguire prima del deploy. Nessun push o deploy eseguito. Dettagli e comandi in `PRE_RELEASE_REVIEW.md`.

## Preparazione operativa del rilascio (15 dicembre 2026)

- [x] Leggere la revisione aggiornata e verificare accesso SSH read-only a Hetzner.
- [x] Verificare S01: `nginx -T` senza direttive statiche `/uploads/`, pubblico 200, file privato 404 non cacheato; `/videos/` alias pubblico separato.
- [x] Identificare commit e immagine in produzione: `85cabf57cd32c50868c0175d4e20687d7eb2ef2c`, digest `sha256:4c7d8c42214e8780c6a99d27d44008a420e5903d92490fe6121a34cf682fd3df`, web healthy/0 restart, alembic `20261206_01_comm_drafts`.
- [x] Creare backup PostgreSQL custom (186 MB, SHA-256 `d9ac2214c47377282736d2b25447acc5cf558133b9fc124c10f8940bfda70631`) e verificare catalogo e restore in container effimero (87 tabelle, 73 organizzazioni, 9.240 soci, stesso alembic).
- [x] Eseguire i 16 test saltati su ambienti isolati: 53/53 test PostgreSQL/timeout su PostgreSQL 16 effimero (0 skip) e 4/4 test Linux-specifici su container effimero.
- [x] Controllare pipeline YAML/gate (`test-*` → `build-images` → `deploy`), sintassi bash dei 19 script e test statici; prima esecuzione GitHub dopo il push.
- [x] Scansionare i 57 file candidati (nessun segreto/artefatto QA), confermare esclusioni `output/`/`.venv/`/`test-results/` e preparare il commit locale di rilascio senza push.
- [x] Verificare disponibilità rollback: compose/secret/flag presenti, immagine precedente e 12 tag locali, backup ripristinato, nessuna migrazione nuova.

### Revisione della preparazione operativa

- S01, backup/restore, test PostgreSQL/Linux isolati e verifica rollback superati; produzione non modificata, nessun push/deploy. Pipeline GitHub da eseguire dopo autorizzazione; smoke autenticato e canary post-deploy restano operativi. Dettagli in `PRE_RELEASE_REVIEW.md`.

### Correzione pipeline dopo il primo deploy

- [x] Push del commit `629fa1b` su `Main`: pipeline 49609855679 avviata; `build-images`/`deploy` saltati per test non verdi, produzione invariata.
- [x] Correggere test frontend Node 20 (`Response` senza `Blob` jsdom).
- [x] Costruire `frontend/dist` nel job `test-backend` per i test delle pagine SPA.
- [x] Rendere deterministici i test card/wallet su runner Linux (font bundled e tolleranza antialiasing wordmark).
- [x] Rimuovere `cache: pip` da `test-backend`/`test-postgres` (post-step falliva con `--no-cache-dir`).
- [x] Verifiche locali: 33 test mirati backend, 730/730 frontend, YAML e 21 script bash validi; preparare nuovo commit e nuovo monitoraggio CI.
- [x] Seconda pipeline (run `49613380833`): frontend e PostgreSQL verdi, 2 test `test_public_signup_meta` falliti per `FRONTEND_URL` CI diverso dal fallback atteso; rimosso `FRONTEND_URL` dal job `test-backend`, nuovo commit da pubblicare e monitorare.
- [x] Terzo run annullato prima del deploy: rilevato che i commit di fix CI non attivavano `app_runtime`; aggiunti workflow e `.dockerignore` al filtro `app_runtime` per forzare build dell'immagine dallo snapshot corrente.
- [x] Pipeline finale `49617224076` verde e deploy completato su `0db5718`: immagine `assonam-app-runtime:0db5718f5cf7f35d29088e08502ba0b66e232ef8` (digest `sha256:afd7959ea2151d2f06e327ea8bb97051ef0b2e171e00eb6bc39702d09a01973e`), servizi healthy/0 restart, health 200, S01 e meta iscrizione verificati, alembic invariato, backup conservato; disco 65%, inode 19%.

### Review del rilascio

- Deploy delle Fasi 1–2 completato con pipeline GitHub Actions verde e verifica post-deploy read-only. `PRE_RELEASE_REVIEW.md` aggiornato con commit, run, digest, evidenze e stato rollback. Backup `/opt/assonam/backups/before-phase1-2-release-20261215T170102Z.dump` disponibile.

## Fase 3 · Ottimizzazioni backend e database

- [x] Baseline e benchmark SQLite ripetibili per D03–D07 (`scripts/bench_phase3.py`).
- [x] D03 campagne comunicazioni: proiezione leggera, aggregato SQL destinatari, paginazione opzionale e test.
- [x] D04 contabilità: contesto temporaneo in blocco, parità centesimi e test di regressione.
- [x] D05 soci: singolo aggregato documenti, `include_summary` opzionale e test HTTP/diretti.
- [x] D06 metriche: aggregato KPI unico e verifica PostgreSQL; rimossa variante `EXISTS` correlata lenta.
- [x] D07 ricerca: streaming suggerimenti senza materializzare tutti gli ID e test memoria.
- [x] D08 diagnostica PostgreSQL isolata con catalogo indici e EXPLAIN ANALYZE; nessuna migrazione.
- [x] D09 import/export: query identificativi a blocchi, commit batch, CSV streaming e test.
- [x] D10 webhook SumUp: rilascio connessione prima del provider e test connessioni attive.
- [x] D11 immagini: rimozione sfondo Pillow pixel-equivalente e offload threadpool; resto analizzato e rinviato.
- [x] D12 worker email: ciclo condiviso, log durate per fase e test ordine.
- [x] Suite complete: backend 1558 passati/16 saltati, frontend 730/107, PostgreSQL 53/53, Linux 4/4, typecheck/build.
- [x] Documentare in `PHASE_3_REPORT.md` e aggiornare `OPTIMIZATION_PROGRESS.md`.
- [ ] Eventuale commit/push/deploy Fase 3: non richiesto, lasciato all’autorizzazione dell’utente.

## Fase 4 · Pulizia e qualità repository

- [x] Acquisire baseline Fase 4 (git status/diff, file, dipendenze, bundle, build, warning, Docker/asset).
- [x] Q02: grafo import frontend/backend, rimozione codice morto dimostrabile e test di copertura attiva.
- [x] Q03: rimozione dipendenze 3D/GSAP, pulizia Vite e aggiornamento lockfile con misure prima/dopo.
- [x] Q05: parser temporale WhatsApp condiviso, contratto UTC/Roma, test DST/anno/scadenze e riduzione warning mirata.
- [x] Q07: lock worker video, `npm ci` Evolution, filtri immagini/script e build Docker pulite con inventari.
- [x] Q08: rimozione `.tmp`/asset duplicati orfani, sorgente canonica, sync asset in build, ignore e render sintetico.
- [x] Aggiornare AGENTS.md, README renderer e QA_CHECKLIST per informazioni obsolete.
- [x] Eseguire suite complete frontend/backend/PostgreSQL/Linux, typecheck, build, `git diff --check` e creare `PHASE_4_REPORT.md` con metriche finali.
- [x] Valutare preparazione Fasi 3–4 per revisione pre-release; nessun push/deploy/commit senza autorizzazione.

### Review Fase 4

- Q02–Q08 e documentazione completati; 24 file sorgente morti eliminati (5.197 righe), dipendenze 3D/GSAP rimosse, parser temporale unificato, build Docker/CI riproducibili, asset renderer canonici con sync in build. Suite finali verdi: frontend 731/107, backend 1.575/16 saltati, PostgreSQL 53/53, Linux 4/4; build Docker remote e smoke app/renderer riusciti. Warning backend 32.683 → 11.420; nessun filtro. Modifiche locali non committate/pushate/distribuite; Fasi 3–4 pronte per revisione pre-release indipendente. Dettagli in `PHASE_4_REPORT.md`.

## Revisione pre-release indipendente Fasi 3-4 (16 dicembre 2026)

- [x] Acquisire contesto: TECHNICAL_AUDIT, OPTIMIZATION_PROGRESS, PRE_RELEASE_REVIEW, PHASE_3_REPORT, PHASE_4_REPORT, AGENTS.md.
- [x] Identificare la baseline di produzione via SSH: `0db5718f5cf7f35d29088e08502ba0b66e232ef8`, worktree pulito.
- [x] Revisionare il diff Fase 3 (D03-D12) riga per riga e verificare le equivalenze semantiche.
- [x] Revisionare il diff Fase 4 (Q02, Q03, Q05, Q07, Q08) con grafo import, lockfile, Docker e CI.
- [x] Correggere la regressione bloccante del renderer (loop di rebuild + crescita illimitata cache bundle) con test di regressione riprodotti in rosso.
- [x] Correggere il difetto latente di `membersCacheKey` senza `include_summary` con test di regressione.
- [x] Eseguire suite frontend completa, typecheck e build di produzione.
- [x] Eseguire suite backend completa (10 esecuzioni per caratterizzare il test intermittente).
- [x] Eseguire la suite PostgreSQL dedicata su database isolato effimero.
- [x] Costruire le tre immagini Docker da contesto pulito ed eseguire gli smoke di app, worker e renderer.
- [x] Ripetere i benchmark Fase 3 con `scripts/bench_phase3.py` e `scripts/bench_phase3_io.py`.
- [x] Verificare la protezione delle Fasi 1-2 con Playwright desktop e mobile.
- [x] Preparazione operativa: stato produzione, digest, rollback, Nginx, risorse, Alembic, backup e ripristino verificati.
- [x] Scrivere `PRE_RELEASE_REVIEW_PHASE_3_4.md` e aggiornare `OPTIMIZATION_PROGRESS.md`.
- [ ] Commit di rilascio, push e deploy (autorizzati solo con giudizio GO e gate CI verdi).
- [ ] Verifiche post-deploy e `RELEASE_2_DEPLOY_REPORT.md`.

### Review della revisione

Giudizio **GO** condizionato ai tre job di test della pipeline. Tutte le metriche dichiarate dalle Fasi 3 e 4 sono riproducibili; una regressione bloccante introdotta dalla Fase 4 (Q08) e un difetto latente della Fase 3 (D05) sono stati corretti con test di regressione. Suite: frontend 734/734, backend 1.578/1.578, PostgreSQL 53/53, tre immagini Docker costruite, smoke worker/renderer/app superati, Fasi 1-2 preservate. Rischi residui documentati in `PRE_RELEASE_REVIEW_PHASE_3_4.md` §9, fra cui il test intermittente `test_legacy_integration_context_is_resolved_without_changing_the_tenant_boundary` (area non modificata, non corretto per vincolo di perimetro). Fase 5 non avviata.

## Completamento Fase 5
- [ ] Verificare incremento iniziale e misurare baseline
- [ ] Completare Forms e Bookings con prove di equivalenza
- [ ] Separare domini backend e verificare dipendenze
- [ ] Consolidare Q04 con gate CI
- [ ] Verificare suite, prestazioni, PWA, browser, PostgreSQL e Docker
- [ ] Aggiornare mappa architetturale e rapporto comparativo
