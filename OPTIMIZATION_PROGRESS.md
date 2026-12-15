# Ottimizzazione ASSO.N.A.M. · Fase 1 e Fase 2

Base di confronto `Main`, commit `85cabf57cd32c50868c0175d4e20687d7eb2ef2c`. La lettura integrale di [TECHNICAL_AUDIT.md](TECHNICAL_AUDIT.md) e il confronto con il riferimento locale `origin/Main` confermano che l'audit descrive lo stesso snapshot da cui parte questa fase. Tutti i rilievi mantengono lo stato di evidenza originario. Le ipotesi e le condizioni operative fuori perimetro conservano i limiti indicati nell'audit.

## Stato e confronto

| Rilievo | Prima | Intervento e verifica | Dopo |
|---|---|---|---|
| Q06 · Cleanup e baseline | Il test di arresto produceva `RangeError` per ricorsione | Il cleanup possiede una funzione di arresto idempotente. Il callback di web-vitals viene registrato una volta e rimane inattivo dopo lo stop | Due cicli di avvio e stop, tre listener rimossi per ciclo, un disconnect per ciclo e una registrazione INP complessiva. Baseline di navigazione ripetibile riportata sotto |
| U01 · Layout e prefetch | La route lazy attivava il fallback globale, nascondendo il menu e rendendolo indisponibile | Confini Suspense negli outlet dei layout privati e storico. Import su intenzione per Presenze, Associazioni, Libro Soci e Affiliazioni Super Admin, con i limiti di rete già esistenti | Il test mantiene visibile la sidebar, conserva il focus e non renderizza il fallback globale. Chromium conferma la continuità del menu e il prefetch di Presenze |
| U03 · Profilo Org Admin | Il componente non esponeva «Riprova» dopo un errore e Soci poteva restare in attesa | Errore nel contenuto del layout, richiesta annullabile con limite di 10 s e nuovo tentativo esplicito. Mantiene il reindirizzamento originale per 401 | Da errore a contenuto con una seconda richiesta. Il test di una richiesta sospesa mostra il recupero a 10 s. Il 503 reale può mostrare il riferimento restituito dal server |
| U07 · KPI aggiornati | Con 11 in cache e 22 ricevuto dal server, la vista manteneva 11 | Il KPI si sottoscrive alla cache. Il report attende l'esito della rivalidazione condivisa per segnalare l'eventuale errore | 11 visibile subito, poi 22 nella stessa vista con un solo GET. I lettori che usano il comportamento SWR esistente continuano a ricevere subito il valore di cache |
| U10 · Attese artificiali | Quote 250 ms, Incassi 200 ms e demo 1.200 ms anche all'apertura | I timer di Quote e Incassi scattano per il testo digitato. La demo monta subito i contenuti statici. La transizione pubblica già prevista dal design resta in uso | 0 ms di ritardo programmato all'apertura, al cambio pagina senza ricerca pendente e per i dati statici. Debounce verificato a 249/250 ms e a 199/200 ms. Test della risposta tardiva di Incassi superato |
| D01 · Sale | 20.001 righe SQL per una sala con 20 tavoli e 1.000 prenotazioni, più una sala vuota | La lista proietta due conteggi separati e passa zero al serializzatore quando necessario. L'assegnazione automatica continua a caricare i tavoli | 2 righe SQL e 1 SELECT sulla stessa fixture. Stessi conteggi e ordine, filtro inattive verificato e sala di un'altra associazione esclusa |
| D02 · Eventi agenda | Una lettura eventi per prenotazione. Il test prima della modifica osservava 25 letture su 25 righe | Precaricamento con `selectinload` nella query che alimenta lista, giorno e settimana | Una lettura eventi per 1, 25 e 100 righe, verificata anche nella settimana da 100. Il payload mantiene la risposta al promemoria e il filtro per associazione |
| U06 · Coda prenotazioni | Una richiesta dopo 100 gestite era assente dalla prima pagina. Una richiesta collegata poteva avere uno stato diverso dalla prenotazione | Filtro opzionale `queue` prima di count e paginazione. Predicato condiviso con il riepilogo, totale del tab distinto dal totale giornaliero e ritorno alla prima pagina al cambio filtro | La prima pagina di Richieste mostra 1 riga su 1, Gestite restituisce 100, Tutte conserva il totale 101. Testato anche il deep link mobile e il ripristino ottimistico dopo errore |
| S01 · Documentazione Nginx | Lo snippet suggeriva una regola statica per l'intera directory upload | Ritirato lo snippet eseguibile e allineata la guida al proxy applicativo. Verifiche operative indicate sotto | Lo snippet contiene solo commenti. Il test FastAPI conferma file pubblico disponibile, file riservato escluso e protezioni SVG. Configurazione in esercizio da verificare |

## File per intervento

I percorsi frontend partono da `frontend/src/`.

| Rilievo | Sorgenti e test |
|---|---|
| Q06 | `lib/perf.ts`, `lib/perf.test.ts`, `scripts/measure_org_admin_navigation.cjs` |
| U01 | `lib/apiPrefetch.ts`, `pages/admin/AdminLayout.tsx`, `pages/dashboard/DashboardLayout.tsx`, `pages/org-admin/OrgAdminLayout.tsx`, `pages/org-admin/OrgAdminLayout.test.tsx`, `pages/super-admin/SuperAdminLayout.tsx` |
| U03 | `lib/api.ts` per `fetchOrgAdminMe`, `pages/org-admin/OrgAdminLayout.tsx` e relativo test |
| U07 | `lib/swrCache.ts`, `lib/api.ts` per `fetchOrgAdminMetrics`, `pages/org-admin/components/OrgAdminAnalytics.tsx` e relativo test |
| U10 | `pages/org-admin/OrgAdminQuote.tsx`, `pages/org-admin/OrgAdminIncassi.tsx`, `pages/admin/AdminHome.tsx` e relativi test |
| D01 | `app/services/booking_rooms.py`, route `GET /rooms` in `app/routes/org_admin.py`, `tests/test_booking_read_regressions.py` |
| D02 | `app/services/bookings.py`, `tests/test_booking_read_regressions.py` |
| U06 | `app/services/bookings.py`, route `GET /bookings/agenda/day` in `app/routes/org_admin.py`, `lib/api.ts`, `pages/org-admin/OrgAdminBookings.tsx` e `OrgAdminBookings.optimistic.test.tsx`, `tests/test_booking_read_regressions.py` |
| S01 | `ops/nginx/assonam-uploads-static.conf.example`, `docs/WALLET_BRANDING.md`, `tests/test_booking_read_regressions.py` |

Le modifiche sono raggruppabili per funzione e test. Per U06 la nuova versione frontend richiede il backend con supporto a `queue`. L'API mantiene il comportamento precedente quando il parametro è omesso. Se serve un rollback selettivo, ripristinare per primo il chiamante frontend del filtro, poi l'eventuale modifica server.

## Baseline di navigazione

Ripetere il confronto con due build di produzione in cartelle distinte. Lo script usa un'installazione di Playwright già disponibile in un ambiente di misura, senza aggiungere pacchetti al progetto.

```text
node scripts/measure_org_admin_navigation.cjs <dist> <percorso-modulo-playwright> 20
```

Il cronometro parte al click da Panoramica a Presenze e termina al primo frame con la riga sintetica di una presenza. Per ciascun tentativo a freddo il contesto browser è nuovo, con 400 ms aggiunti al modulo Presenze e 120 ms a ogni risposta API. La visita a caldo riutilizza il modulo nello stesso contesto. La prova su intenzione lascia 500 ms tra focus e click. Questo anticipo va considerato quando si interpreta il tempo misurato dal click. Chromium usa una finestra di 1.366 × 840, service worker escluso e richieste intercettate su origine fittizia.

| Scenario Chromium 160.0.8195.19 | Campioni per build | p75 prima → dopo | p95 prima → dopo | Massimo di frame senza menu prima → dopo |
|---|---:|---:|---:|---:|
| Freddo, click senza intenzione precedente | 20 | 569 → 569 ms | 573 → 576 ms | 27 → 0 |
| Caldo, seconda visita | 20 | 144 → 146 ms | 148 → 147 ms | 0 → 0 |
| Freddo, focus 500 ms prima del click | 20 | 566 → 160 ms | 570 → 166 ms | 26 → 0 |

Il nodo del menu è lo stesso dopo la transizione in entrambe le versioni. Il focus avvia il download prima del click in 0/20 campioni sulla base e in 20/20 dopo la modifica. Il vantaggio a freddo senza anticipo riguarda la continuità del layout. Il tempo al contenuto resta simile.

## Verifiche operative S01

I file Nginx versionati sono esempi e gli script di deploy ispezionati non installano la regola per gli upload. Durante una verifica autorizzata controllare l'output effettivo di `nginx -T`, compresi include, eventuali location che servono file e intestazioni o cache sovrascritte. Su staging confrontare FastAPI e proxy per file Wallet, comunicazioni e video pubblici, un documento fittizio riservato, e un SVG con le intestazioni attese. Verificare anche la politica della cache a valle e controllare che il proxy mantenga il prefisso `/uploads/`.

## Test e limiti

- Suite backend mirata su SQLite temporaneo con dati sintetici e metadati ORM. **47 test superati** fra regressioni delle letture, modulo form e prenotazioni, performance delle letture esistenti e protezione degli upload. Il banco di prova esclude il lifespan e le migrazioni applicative.
- Suite frontend completa **708 test superati in 102 file**. I casi su retry del profilo e filtro agenda falliscono anche quando si esegue il test aggiornato sul sorgente base. Il browser usa la build di produzione in entrambe le prove.
- Build di produzione completata con TypeScript e Vite. Resta l'avviso Vite preesistente sul chunk dell'editor email.
- Le regressioni iniziali sono state riprodotte con test o tracce del commit base. La misura del browser descrive una sola transizione operativa Org Admin in condizioni controllate. I valori SQL sono conteggi della fixture SQLite. Misure sui dispositivi reali, PostgreSQL, CDN e configurazione attiva del proxy restano da raccogliere.
- Modifiche locali a `tests/test_email_flows.py` e `output/` preservate. Nessun deploy o intervento sul server.

---

# Ottimizzazione ASSO.N.A.M. · Fase 2

Base: albero di lavoro della Fase 1, prima di questa fase, costruito con `npm run build`. Le modifiche della fase precedente sono state verificate con la suite completa e la build prima di intervenire. Nessun backend applicativo, schema, design o deploy è stato modificato in questa fase. I test e gli script preparati per la fase (`OrgAdminCommunications.test.tsx`, `OnboardingTour.loading.test.tsx`, `measure_booking_agenda.cjs`) sono stati riprodotti in rosso prima delle correzioni.

## Stato e confronto

| Rilievo | Prima | Intervento e verifica | Dopo |
|---|---|---|---|
| U02 · Profilo e versione | 5 navigazioni interne Org Admin dopo l'ingresso: 6 GET `/auth/me` e 6 `/version` (desktop e 390 px) | Effetti di sessione separati da `navigate`/pathname con riferimenti stabili; versione condivisa in cache per 5 minuti; richieste concorrenti di `whoami`, profilo socio, profilo Org Admin e Super Admin deduplicate; rivalidazione su focus/visibilità, riconnessione e controllo periodico; logout e sincronizzazione fra schede mantenuti | 1 GET `/auth/me` e 1 `/version` per le stesse 5 navigazioni. Super Admin da 3 a 1 coppia di richieste. Test dedicati su deduplicazione, versione e stabilità del layout |
| U04 · Campanello e Riepilogo | 2 GET notifiche (limit 5 + limit 20) e 20 elementi proiettati nella fixture | Riepilogo e campanello sottoscrivono lo stesso feed `member:notifications:?limit=20`; Riepilogo mostra le prime 5; lettura, focus e polling visibile restano sul campanello | 1 GET condiviso, limite 20, 5 elementi proiettati. Test su feed condiviso e deduplicazione concorrente |
| U08 · Cache e invalidazioni | Ogni mutazione svuotava tutta la cache, inclusa la marcatura di una notifica; chiavi private affidate anche allo svuotamento | Contesto esplicito per ruolo, identità e associazione associato alle voci private (`bindCacheScope`); invalidazione selettiva per notifiche Org Admin, notifiche socio e impostazioni Comunicazioni; svuotamento completo su login/logout, 401/403, cambio identità e cambio associazione; risposte tardive bloccate anche dopo invalidazione selettiva | Dopo la lettura di una notifica la cache metriche e gli altri domini restano validi; notifiche e conteggi vengono invalidati miratamente. Test su isolamento utente/associazione, cambio club, risposta tardiva, mutazioni selettive e logout |
| U05 · Agenda | 7 richieste iniziali di dominio: form, sale, serate, giorno, riepilogo, tavoli, mappa; cambio pagina ripeteva giorno + riepilogo; prima riga 858 ms desktop / 832 ms mobile nella fixture | Giorno e riepilogo avviati subito in parallelo all'autorizzazione e separati fra loro; riepilogo escluso dalle dipendenze di pagina e filtro coda; tavoli caricati solo in Sale e mappa+tavoli solo in Mappa; annullamento e generazione per risposte fuori ordine; filtri, deep link e aggiornamenti ottimistici preservati | 5 richieste iniziali, 0 tavoli/mappa nella sola agenda, 1 sola richiesta giorno al cambio pagina, 0 riepiloghi ripetuti. Prima riga 260 ms desktop / 230 ms mobile. Test su richieste iniziali, paginazione, risposta fuori ordine e caricamento mappa su richiesta |
| U09 · Comunicazioni | 2 GET impostazioni in Panoramica; consumo e attività attendevano tutte le chiamate; template bloccavano la lista Form; errore impostazioni mostrato come modulo disattivato | Snapshot impostazioni passato ai tab e aggiornato dopo salvataggio; contesto di caricamento distinto da modulo disabilitato con errore e Riprova; consumo indipendente da campagne/form; lista Form montata subito e template caricati in parallelo; preload dei moduli dei tab su intenzione e tab attivo | 1 GET impostazioni; consumo visibile a 865 ms (desktop) e 881 ms (mobile) contro 1397/1367 ms con campagne ritardate 800 ms; lista Form utilizzabile con template ancora pendenti. 3 test dedicati verdi |
| U11 · Super Admin | Schermata globale `Caricamento...` durante l'ingresso; profilo/versione ripetuti ai cambi pagina | Layout persistente con intestazione e navigazione subito disponibili; contenuti privati e outlet montati solo dopo verifica sessione; profilo rivalidato senza bloccarsi sui cambi route; codice della destinazione precaricato durante la verifica; registro, filtri e dettaglio restano progressivi e indipendenti | 1 schermata globale in meno (0 rilevate), 0 contenuti riservati prima della verifica, profilo/versione da 3 a 1 su due navigazioni interne; test dedicato su shell, protezione contenuti e redirect 401 |
| U12 · Tour e bundle | Joyride incluso nel chunk `OnboardingTour` da 109.761 byte sul percorso iniziale di entrambi i layout | Controllore leggero separato dal motore `OnboardingTourEngine`; motore e Joyride caricati solo a avvio/ripresa manuale; CSS del tour e temi preservati; analizzati gli import globali e gli stili per area già separati per layout | Asset iniziale del tour 10.899 byte; motore 99.458 byte richiesto solo dopo «Rivedi guida». Percorso JS Org Admin 634,6 → 538,0 kB grezzi (191,4 → 161,6 kB gzip); Dashboard 622,9 → 526,0 kB (189,0 → 159,2 kB gzip). Test su assenza del motore inattivo e ripresa allo step salvato |

## Metriche di confronto

### Richieste e tempi browser

Chromium headless 160.0.8195.19, service worker bloccato, rete locale con richieste intercettate, fixture sintetiche e ritardi deterministici. Per ogni larghezza (1366 e 390 px) la build precedente è `phase2-before-dist`; la nuova è `frontend/dist`.

| Scenario | Metrica | Prima | Dopo |
|---|---|---:|---:|
| Org Admin, 5 navigazioni interne | GET profilo / versione | 6 / 6 | 1 / 1 |
| Super Admin, ingresso + 2 navigazioni | GET profilo / versione | 3 / 3 | 1 / 1 |
| Super Admin, primo frame | Schermata globale `Caricamento...` / contenuto privato prima verifica | 1 / 0 | 0 / 0 |
| Socio, Riepilogo + campanello | GET notifiche iniziali | 2 (`limit=20`, `limit=5`) | 1 (`limit=20`) |
| Socio, Riepilogo | Notifiche mostrate | 20 nella fixture che ignora il limite | 5 (prime del feed da 20) |
| Comunicazioni Panoramica | GET impostazioni | 2 | 1 |
| Comunicazioni Panoramica | Prima comparsa consumo con campagne a 800 ms | 1397 ms (desktop) / 1367 ms (mobile) | 865 ms / 881 ms |
| Agenda, avvio | Richieste di dominio iniziali | 7 | 5 |
| Agenda, avvio | Richieste tavoli + mappa nella sola Agenda | 2 | 0 |
| Agenda, cambio pagina | Richieste giorno / riepilogo | 1 / 1 | 1 / 0 |
| Agenda, prima riga | Desktop / mobile | 858 ms / 832 ms | 260 ms / 230 ms |
| Tour inattivo in Org Admin | Byte JS asset tour al primo caricamento | 109.761 | 10.899 |
| Tour avviato | Motore Joyride richiesto | già incluso | 99.458 byte dopo l'avvio |

I tempi dipendono dalla fixture: in Agenda il riepilogo ha 450 ms di ritardo, campagna Comunicazioni 800 ms, profilo Super Admin 250 ms, API 120 ms, asset locali serviti dal disco. Non sono stime di produzione.

### Confronto build

Somma dei file JS raggiungibili seguendo gli import statici del manifest Vite, gzip livello 6 per file:

| Percorso | Prima JS grezzo / gzip | Dopo JS grezzo / gzip | Δ gzip |
|---|---:|---:|---:|
| Base comune (`index.html`) | 480.590 / 141.550 | 481.883 / 141.985 | +0,4 kB |
| Org Admin Layout | 634.634 / 191.360 | 538.006 / 161.632 | −29,7 kB |
| Area socio Layout | 622.889 / 188.995 | 526.007 / 159.181 | −29,8 kB |
| Super Admin Layout | 515.589 / 153.559 | 518.155 / 154.460 | +0,9 kB |

La base cresce di circa 1,3 kB grezzi per gli helper di sessione e cache. Il motore `OnboardingTourEngine-C1FajWB1.js` è dichiarato come import dinamico separato, non raggiungibile dai layout finché la guida non parte. Precache PWA: 15 voci, 863,99 KiB (prima 862,77 KiB). Resta l'avviso Vite preesistente sul chunk dell'editor email.

### Regressione navigazione Fase 1

`scripts/measure_org_admin_navigation.cjs` con 5 campioni per scenario e build, 400 ms aggiunti al modulo Presenze e 120 ms alle API:

| Scenario | p75 prima → dopo | p95 prima → dopo | Frame con menu nascosto prima → dopo |
|---|---:|---:|---:|
| Freddo senza intenzione | 563 → 574 ms | 566 → 581 ms | 0 → 0 |
| Caldo | 148 → 148 ms | 149 → 152 ms | 0 → 0 |
| Freddo con focus 500 ms prima | 157 → 141 ms | 163 → 156 ms | 0 → 0 |

Il nodo del menu resta lo stesso e il prefetch su focus parte in 5/5 casi. La dimensione ridotta del campione (5) non sostituisce i 20 campioni della Fase 1.

## Test eseguiti

- **Frontend completo**: `npm run test:run -- --maxWorkers=4 --reporter=dot` → **727 test superati in 107 file**. Include i nuovi test: `lib/sessionRequests.test.ts`, `lib/swrCache.test.ts` esteso, `lib/authCacheSync.test.ts` esteso, `pages/org-admin/OrgAdminBookings.agenda.test.tsx`, `pages/org-admin/OrgAdminCommunications.test.tsx`, `pages/super-admin/SuperAdminLayout.test.tsx`, `components/onboarding/OnboardingTour.loading.test.tsx`, `pages/dashboard/DashboardHome.test.tsx` esteso, `pages/org-admin/OrgAdminLayout.test.tsx` esteso.
- **Typecheck e build**: `npm run typecheck` e `npm run build` superati. Avviso preesistente sul chunk GrapesEmailBuilder; PWA generata.
- **Backend mirato**: `.venv/Scripts/python.exe -m pytest tests/test_booking_read_regressions.py -q` → 4 superati, con warning preesistenti. Nessuna modifica backend applicata in questa fase; la suite backend completa non è stata ripetuta.
- **Playwright**: `scripts/measure_booking_agenda.cjs` e `scripts/measure_phase2_flows.cjs` su build prima/dopo, 1366 e 390 px, con tutti i ruoli e richieste intercettate. Service worker bloccato: offline con SW attivo e PWA installata non verificati in questa fase.
- **Verifica manuale di codice e diff**: gestita l'eccezione del redirect personale, preservati temi annuali, artwork e onboarding; nessuna modifica a design, framework, stack cache o dipendenze.

## File modificati nella Fase 2

I percorsi frontend partono da `frontend/src/`.

| Dominio | File |
|---|---|
| Sessione, autenticazione e versione | `lib/api.ts`, `lib/authCacheSync.ts`, `hooks/useSessionRevalidation.ts`, `pages/org-admin/OrgAdminLayout.tsx`, `pages/dashboard/DashboardLayout.tsx`, `pages/super-admin/SuperAdminLayout.tsx`, test `lib/sessionRequests.test.ts`, `lib/authCacheSync.test.ts`, `pages/org-admin/OrgAdminLayout.test.tsx`, `pages/super-admin/SuperAdminLayout.test.tsx` |
| Cache e invalidazione | `lib/swrCache.ts`, `lib/swrCache.test.ts`, `lib/api.ts`, `lib/authCacheSync.ts` |
| Notifiche socio | `pages/dashboard/DashboardHome.tsx`, `pages/dashboard/DashboardHome.test.tsx`, `lib/swrCache.test.ts` |
| Agenda | `pages/org-admin/OrgAdminBookings.tsx`, `pages/org-admin/OrgAdminBookings.agenda.test.tsx`, `scripts/measure_booking_agenda.cjs` |
| Comunicazioni | `pages/org-admin/OrgAdminCommunications.tsx`, `pages/org-admin/components/communications/CommunicationsOverview.tsx`, `pages/org-admin/components/communications/EmailSendingSettings.tsx`, `pages/org-admin/components/communications/PublicFormsHub.tsx`, `pages/org-admin/OrgAdminCommunications.test.tsx` |
| Super Admin | `pages/super-admin/SuperAdminLayout.tsx`, `pages/super-admin/SuperAdminLayout.test.tsx` |
| Tour e bundle | `components/onboarding/OnboardingTour.tsx`, `components/onboarding/OnboardingTourEngine.tsx`, `components/onboarding/OnboardingTour.loading.test.tsx` |
| Misura | `scripts/measure_phase2_flows.cjs` |

Restano preservate le modifiche locali preesistenti a `tests/test_email_flows.py` e `output/`. Aggiornati `tasks/todo.md` e questo rapporto.

## Problemi residui e limiti

- **Invalidazione globale residua**: le mutazioni di domini diversi da notifiche e impostazioni Comunicazioni continuano a svuotare l'intera cache. È una scelta prudente per evitare dati obsoleti; l'estensione per dominio richiede test analoghi su pagamenti, membri, quote, prenotazioni e cambio associazione.
- **Notifiche backend**: l'endpoint continua a eseguire elenco e conteggio separati lato server. La fase ha eliminato la duplicazione client e il polling condiviso; il costo SQL lato server resta invariato.
- **Rivalidazione sessione**: focus/visibilità e riconnessione sono coperti, con controllo periodico ogni 5 minuti; una revoca può essere rilevata fino a 5 minuti dopo se la scheda resta in primo piano senza eventi. I controlli lato server restano per ogni richiesta. La versione RESTA valida per la finestra di 5 minuti della SPA.
- **Agenda**: il riepilogo viene ancora richiesto al cambio di data/stato/form, come previsto; nella sezione Mappa tavoli e mappa sono caricati insieme. La fixture Playwright copre desktop/mobile, deep link e risposta fuori ordine; non sostituisce misure PostgreSQL o dati reali.
- **Comunicazioni**: le impostazioni sono in cache per 30 secondi; il salvataggio le invalida selettivamente. Eventuali modifiche esterne alla scheda possono comparire dopo il TTL o un refresh.
- **Super Admin**: in mobile la barra di navigazione orizzontale resta compressa secondo il design esistente; header, shell e protezione dei contenuti sono verificati. Registro, filtro associazioni e dettaglio restano indipendenti con il filtro associazioni disabilitato solo durante il caricamento dell'elenco organizzazioni.
- **Bundle/CSS**: il motore del tour è rimosso dal percorso inattivo, ma `index.css`/`theme.css` e i CSS di area restano invariati per preservare design e temi annuali. Non è stato eseguito uno split CSS per ruolo oltre agli import già presenti.
- **Ambiente**: nessun deploy, nessuna modifica a schema o servizi live; non verificati PostgreSQL, CDN, configurazione proxy reale, service worker attivo e PWA offline. La suite backend completa e i test PostgreSQL di concorrenza restano fuori perimetro come nella Fase 1.
