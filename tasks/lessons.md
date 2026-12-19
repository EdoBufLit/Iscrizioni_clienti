- Se una nuova UI di configurazione mostra automazioni WhatsApp come attive o collegate al form, il backend deve gia eseguirle davvero sul submit pubblico: non va mai rilasciata una UX che sembra operativa ma e solo CRUD. Inoltre il resolver del numero deve usare i veri campi phone del form, non un elenco rigido di field_key legacy.
- Quando introduco un flusso pagamenti con redirect frontend, il redirect o il polling non devono mai fare fulfillment: webhook provider + verify server-side devono restare l'unica fonte autorevole per `completed`, mentre il polling serve solo a mostrare stato e retry.
- Quando il cliente chiede fedelta esatta a mockup admin, non basta un re-skin: prima della consegna servono screenshot viewport-to-viewport delle superfici critiche, inclusi drawer/modali fixed. Inoltre le integrazioni esistenti nel dettaglio (es. SumUp) vanno preservate esplicitamente nella nuova IA e verificate nello screenshot.
# Lessons

- 6 dicembre 2026: per le comunicazioni del Super Admin, verificare gli elenchi anche quando il browser li racchiude in un contenitore o quando vengono incollati. Controllare editor, anteprima, bozza riaperta ed email effettivamente generata con lo stesso testo.

- 6 dicembre 2026: quando l’associazione è sospesa per una pratica, rendere accessibile la pratica approvata dalla sua riga. Mostrare al Super Admin l’azione di incasso accanto allo stato del pagamento e verificare il collegamento anche con bozze omonime.

- 4 dicembre 2026: una conferma di pagamento manuale deve essere correggibile anche dopo la registrazione. Mostrare entrambe le transizioni in Super Admin, distinguere incasso e attivazione, e provare i blocchi effettivi di un’associazione inattiva su email, richiesta e uso delle tessere.

- 4 dicembre 2026: verificare quota annuale e perimetro del servizio come due dati distinti. Quando cambia una quota di affiliazione, allineare importo, schermata di pagamento e informative pubbliche. Conservare il prezzo già comunicato nelle pratiche inviate e controllare che il checkout non presenti un importo diverso.

- 4 dicembre 2026: quando l'utente specifica più canali per gli avvisi di affiliazione, collegarli allo stesso invio completato. Verificare singolarmente email, campanella Super Admin e bot Telegram già configurato, anche con incasso in sospeso. Un retry tecnico non equivale a un nuovo invio.

- 13 novembre 2026: nelle stime di approvazione template WhatsApp distinguere la revisione automatica Meta (possibile in pochi minuti) da quella umana (fino a 48 ore secondo la guida Twilio Approval period). Non presentare 5 minuti come promessa o 24 ore come limite assoluto; prima di indicare una soglia di escalation controllare la guida specifica sugli stati, oltre al quickstart.

- 13 novembre 2026: una ricerca soci va verificata cambiando lo stato mentre il nome e gia compilato e ripetendo le azioni in ordine inverso, in Super Admin e Org Admin. Non basta provare la query finale o un link diretto: includere cache calda, ritardo debounce, risposte fuori ordine e Tutti con tessere temporanee scadute.

- 13 novembre 2026: se un socio risulta in verifica ma l'Org Admin non vede la richiesta, non concludere dalla sola query backend o dalla pagina Magazzino. Ricostruire il percorso Richieste effettivamente usato, i filtri frontend, l'ordinamento e la paginazione, e verificare il profilo identificato prima di attribuire il problema alla navigazione dell'utente.
- 13 novembre 2026: lo scanner deve spiegare perche un ingresso e rifiutato: QR non ASSONAM/non valido, tessera non trovata, scaduta, non attiva o di altra associazione. Conservare la causa restituita dal backend in entrambi gli scanner, senza rivelare dati del socio di un altro club.

- Sep 21, 2026: per allineare il marchio su Google Wallet verificare anche i valori espliciti salvati nell'organizzazione, non solo i fallback. Nei popup pubblici abbinare testo e sfondo allo stesso tema: un pannello chiaro fisso rompe gli override globali del testo in dark mode.

- Sep 21, 2026: nella conferma tesseramento Golden Age il logo deve essere libero da riquadri neri/grigi. Per un marchio oro trasparente verificare separatamente il contrasto su tema chiaro e scuro; eventuali adattamenti cromatici della pagina non devono modificare l'asset o le tessere gia approvate.

- Sep 12, 2026: dark form-control overrides in the super-admin stylesheet include root/theme specificity and hardcoded text fill. Page-scoped fixes must override both color and WebKit text fill with sufficient specificity; verify computed contrast in the actual browser after theme switching, including the production build.
- Sep 12, 2026: when disposable PostgreSQL QA containers use an anonymous data volume, remove that exact test volume with the container and verify Docker volume counts afterward; do not use a general prune against production storage.

- Sep 12, 2026: when card orders from a second channel are added to association totals, inspect the super-admin receivables ledger as well. The user requires WhatsApp and portal orders in the same accounting workflow, with payment actions and filtered totals. Historical WhatsApp orders are unpaid and debt starts on request, as explicitly confirmed; do not preserve the previous portal-only exclusion.

- Sep 11, 2026: per le email di servizio usare un layout condiviso a tabelle con font sans-serif, colori espliciti, un solo titolo e CTA leggibile; verificare desktop, mobile e tema scuro. Il riepilogo tessere richieste deve includere le richieste WhatsApp registrate senza confondere numero richieste, quantita tessere e debiti del portale. Le comunicazioni centrali devono essere accessibili anche senza modulo campagne attivo.

- Sep 11, 2026: l'utente ha rinominato il branch predefinito e richiesto di lavorare d'ora in poi su main. Il nome remoto esatto e `Main` (M maiuscola), con tracking `origin/Main`: usare questo branch per il lavoro successivo, senza riutilizzare `feat/redesign-landing-wizard` o creare branch alternativi salvo richiesta. Verificare sempre il nome esatto con `git ls-remote --symref origin HEAD` quando cambia il default.

- Jul 7, 2026: quando si valida Cloudflare REST non basta il test system `no-reply@assonam.it`: testare anche un invio con sender associazione reale. `MAIL_FROM_DOMAIN` deve puntare a un dominio/sender verificato da Cloudflare, altrimenti gli invii tessera falliscono con `email.sending.error.email.invalid`.
- Jul 7, 2026: in ogni deploy/smoke Hetzner controllare sempre anche spazio disco, inode e footprint Docker (`df -h`, `df -ih`, `docker system df`) prima di chiudere il task.
- May 29, 2026: quando un form usa il blocco prenotazione `__booking_block__`, tutti i resolver pubblici devono passare da `form_uses_dynamic_booking_controls(form)`. Non basta correggere submit/frontend: anche `booking-events` e `booking-available-dates` devono riconoscere il blocco, altrimenti le chiusure live risultano aperte.
- May 28, 2026: quando il cliente chiede date "libere" da calendario, non nascondere i giorni chiusi: devono restare visibili come stato non selezionabile (`giorno di chiusura`) per spiegare perche non si puo prenotare.
- May 28, 2026: nei form pubblici il blocco prenotazione reale e il campo `__booking_block__`, non solo il flag `booking_dynamic_events_enabled`. Le chiamate date/orari, il submit e la creazione booking devono riconoscere anche i form legacy con blocco presente ma flag spento.
- May 28, 2026: per disponibilita booking, non usare mai "esiste una serata attiva" come vincolo globale sulle date pubbliche. In modalita `all`, solo le chiusure chiudono un giorno; gli slot serata/default limitano gli orari del giorno in cui si applicano, non tutti gli altri giorni.
- May 27, 2026: un bottone `+ Nuova` mobile non puo essere generico se cambia tab o apre un flusso sbagliato. Ogni azione primaria deve derivare dalla tab attiva e aprire subito il relativo overlay/editor, altrimenti va nascosta o rinominata.
- May 27, 2026: verificare i componenti mobile anche con cardinalita alte, non solo con 2-3 item demo. Picker per sale/tavoli devono avere limite verticale e scroll locale, altrimenti con 20 opzioni diventano ingestibili anche se non overflowano lateralmente.
- May 27, 2026: quando si dice mobile-first, i picker dentro una card stretta non possono usare rail orizzontali con chip larghi e scrollbar nascosta. Prima di consegnare, verificare che l'ultimo item sia interamente visibile o che il wrapping sia esplicito a 390px.
- May 27, 2026: sulle pagine operative mobile, anche un bottone corretto a livello funzionale puo risultare "gigante" se eredita CTA desktop o flex full-width. Per azioni secondarie tipo `+ Nuova sala` e `Salva sala`, verificare dimensione visuale reale e non solo min-height tecnico.
- May 27, 2026: quando una sezione mobile usa CSS flex/order, verificare tutte le tab non solo Agenda. Un figlio diretto non-`section` o un `section` senza classe dedicata puo finire prima della nav e far sembrare il menu spostato in basso.
- May 27, 2026: quando un cliente chiede di seguire un prototipo mobile semplice, non importare solo la palette o un file statico. Prima estrarre la grammatica operativa (header breve, segmenti, lista unica, dettaglio immediato), poi verificare screenshot reale a 390px per evitare doppie navigazioni, card annidate e comandi critici sotto al fold.
- Dopo la conferma di una richiesta booking mobile, non lasciare l'elemento nella stessa coda operativa "da confermare": deve cambiare posizione/stato visivo e offrire subito l'azione successiva, come l'assegnazione del tavolo.
- Quando si valida la dark mode di un form, controllare almeno un `input`, un `select` e un `textarea`: le utility globali con `!important` possono avere specificita diversa e rompere solo alcuni controlli.
- Quando il cliente corregge un flusso mobile operativo, validare sempre lo scenario end-to-end nel viewport telefono: lista giorno corrente, cambio giorno, apertura richiesta form, dati compilati visibili nel primo viewport e azioni conferma/rigetto senza pannelli lunghi o testo tagliato.
- Quando aggiungo dev dependency frontend, non basta `npm install`/`npm ci` locale su Windows: verificare anche `npx -y npm@10.8.2 --prefix frontend ci` o un clean install equivalente al container. In particolare Vitest deve restare allineato alla major di Vite usata dal progetto.
- Se una migration deve alterare un enum Postgres, non assumere il nome del tipo generato da SQLAlchemy: interrogare `pg_catalog` sul tipo reale della colonna e rendere la migration no-op se il DB live usa `varchar` o schema legacy.
- Se l'utente indica una sezione pubblica specifica da preservare anche con dati hardcoded, non applicare automaticamente principi generali di trust-copy a quella sezione: prima distinguere tra claim marketing approvato e dato operativo ingannevole.
- Quando l'utente distingue due flussi simili (es. magic link passwordless vs password dimenticata), non riusare il flusso esistente con una label diversa: implementare il dominio separato richiesto e lasciare invariati i comportamenti gia approvati.
- Se l'utente approva un comportamento esistente (es. verifica QR tessera interna), non includerlo nelle modifiche immediate solo per hardening futuro: separare chiaramente rischio tecnico da cambio funzionale.

- Se l'utente contesta un builder visuale perche tratta il documento iniziale come un blocco unico, verificare il modello componenti reale del canvas: distinguere wrapper `mjml/mj-body` dalle sezioni top-level, testare `Su/Giu`, click blocco e drag in browser prima di dichiarare risolto.

- Quando un messaggio automatico di conferma/rigetto dipende da dati inseriti nel form, il testo non deve mai leggere solo la `booking` persistita: servono fallback dal payload reale, placeholder compositi sicuri (`slot`/`riepilogo`) e un override per-decision opzionale nella UI di review.

- Se in un workspace admin esiste gia una vista operativa primaria (es. inbox WhatsApp con QR/chat), una nuova capability secondaria (es. automazioni) non deve mai sostituirla: va introdotta come sottovista discreta, senza hero promozionali o blocchi marketing.
- Se il cliente chiede una modifica UI in area gia live e il flusso implica rilascio, non chiudere dopo build/test locali: completare sempre push, deploy, migration eventuale e smoke check live prima di considerare il task finito.

- When a user reports runtime errors, add defensive guards around optional/unknown values and make the logger safe-by-default.
- If a logo needs true background removal, create a transparent asset instead of relying on blend modes.
- When onboarding spans multiple internal routes, persist in-progress state (run + stepIndex) per role and add bounded retries for TARGET_NOT_FOUND to avoid tour interruption on tab/route changes.
- When the user marks a layout requirement as non-negotiable, keep that element in a dedicated section and remove duplicate representations from KPI cards.
- When multiple entry points trigger the same auth gate ("Area riservata"), route all of them through one deterministic redirect flow to prevent first-click race/redirect issues.
- When INP remains high after rerender optimizations, prioritize paint/compositing hotspots (`presentationDelay`): reduce `backdrop-filter`, animated glass layers, and heavy global scene effects on data-entry dashboards.
- Per card con flip 3D, logo/overlay non devono stare nel layer preserve-3d: vanno estratti nel wrapper per evitare rotazioni indesiderate e testi specchiati.
- Se un flip 3D mostra ancora il fronte specchiato, ridurre il DOM a uno stage unico con facce dirette e rinforzare le proprieta 3D/backface anche inline per evitare override/bug browser.
- Quando il requisito e "Three.js reale", validare sempre in DOM la presenza di `<canvas>` (non solo componenti React) e non disattivare WebGL su heuristic low-power: degradare qualita, non la feature.
- Quando il requisito parla di "logo particellare riconoscibile", partire da un asset logo esplicito (SVG) e verificare subito con screenshot che la forma sia percepibile, non solo che l'animazione funzioni.
- Se il requisito richiede particle logo â€œpuroâ€, non mantenere mai un underlay immagine quando WebGL e attivo: il fallback statico va mostrato solo quando WebGL e disabilitato/non disponibile.
- Dopo una correzione su hero WebGL, validare sempre due viewport reali (desktop + mobile) e separare visivamente la zona canvas dalla zona copy/CTA per evitare sovrapposizioni percepite come bug.
- Se il feedback dice che l'hero object deve vivere nel background, evitare stage separati in flow verticale: oggetto WebGL e fallback statico devono stare nel layer scene dietro copy/CTA, con verifica screenshot desktop/mobile prima di chiudere.
- Quando il brand richiede coppie CTA coerenti su tutto il pubblico, non limitare il fix alla hero: applicare la palette (blu/giallo) a `btn-primary` e `btn-ghost` a livello `public-shell` per evitare mismatch tra pagine.
- Se l'utente chiede di eliminare una foto, non basta spostarla in un'altra sezione: va rimossa da tutti i mapping attivi e, se richiesto, cancellata anche dagli asset locali.
- La hero che funziona su desktop puo rompersi su mobile: validare sempre contrasto reale di H1/subtitle e usare fallback tipografici solidi + pannello copy leggero quando il background e fotografico.
- Quando il requisito mobile e "CTA-only", non inseguire tweak tipografici: nascondere completamente il blocco testo con `hidden md:block` e mantenere la gerarchia visuale tramite watermark leggero dietro i bottoni.
- React class ErrorBoundary con `<Link>` non funziona: il state `hasError` persiste durante la navigazione SPA. Usare `window.location.href` per garantire un reset completo.
- Backend che richiede config (es. statute_pdf_path) per TUTTE le entitÃ  blocca quelle senza config. Rendere i check condizionali: se l'org non ha statuto caricato, non richiederlo.
- Le API frontend che fanno `throw new Error("Join failed")` nascondono il vero errore backend. Sempre leggere `res.json().detail` prima di throw.
- In un flusso multi-step (join + register), se step 1 Ã¨ critico e step 2 Ã¨ opzionale, gestirli separatamente: marcare successo dopo step 1 e rendere step 2 non-bloccante.
- Download file con `<a href>` naviga il browser su errori (JSON error page). Usare `fetch()` + blob per gestire errori client-side e mostrare messaggi utili.
- MAI mettere `useMemo`/`useCallback`/altri hooks dopo `if (loading) return`. Viola le Rules of Hooks: React conta hooks per posizione e se un render ne chiama 0 e il successivo ne chiama 3, crasha con "Rendered more hooks than expected". Spostare TUTTI i hooks prima di qualsiasi return condizionale.
- Se il requisito dice che una capability e centralizzata (es. integrazioni), non esporre endpoint di gestione a ruoli tenant (org-admin): applicare ownership e autorizzazioni al livello richiesto fin dalla prima implementazione.
- Quando una capability passa a super-admin only, rimuovere subito anche la UI tenant (org-admin) e tutte le API calls client correlate, non solo il backend.
- Quando una credenziale e one-time (raw API key), la UI deve isolarla in un modal dedicato, consentire copia immediata e cancellarla dallo stato alla chiusura per evitare leak.
- Quando una route di provisioning puï¿½ colpire DB legacy, non fare commit() cieco: intercettare IntegrityError e gestire fallback/409 per evitare 500 lato UI.
- Se il requisito dice ingest pubblico senza auth, rimuovere anche variabili/env/header legacy (es. INGEST_SECRET) da config, CORS e documentazione, non solo dal controller.
- Quando il repository usa Vite + React Router, implementare nuove pagine pubbliche nel routing Vite esistente e non in struttura Next.js App Router.
- Nelle UI soci/tessere non usare mai card_no come proxy di attivazione: usare sempre is_active e status lifecycle calcolati dal backend per evitare falsi attivi su scaduti/eliminati.
- Nei template email usare logo PNG/JPG con URL assoluto stabile (preferibilmente frontend base), evitando SVG che molti client mail non renderizzano.
- I KPI tessere 'assegnate' devono usare soci attivi (is_member_active) e non il solo avanzamento next_no dei lotti, altrimenti i cancellati restano conteggiati.

- L'endpoint ingest pubblico non deve mai propagare 500 per collisioni legacy su card_no: l'allocazione deve saltare il numero occupato e continuare nel lotto.
- Per allocazioni da lotti, non affidarsi solo a next_no: cercare sempre il primo numero libero nel range per riempire i buchi lasciati dai soci eliminati.

- Se il requisito richiede riuso dopo soft delete (email, external_customer_id, card_no), quei campi vanno liberati esplicitamente nel delete e nella maintenance annuale.

- Se esistono vincoli unici su identificativi (es. external_customer_id), i record soft-deleted legacy vanno bonificati prima del provisioning per evitare 500 e trasformare i conflitti in 409 gestiti.

- Nelle pagine pubbliche ingest, i 409 non vanno mascherati come servizio inattivo: mostrare sempre il dettaglio backend (es. socio gia presente).

- Nei template email, il testo principale (nome socio) va forzato con colore scuro inline (!important) per evitare perdita di contrasto nei client che alterano i colori.

- Per compatibilita mobile email (es. Gmail app), logo e QR nelle mail tessera vanno inviati come immagini inline CID con fallback URL remoto.
- Per compatibilita reale mobile email, non usare solo immagini inline CID: mantenere URL assoluti HTTP(s) per logo e QR nella tessera.

- Quando il cliente chiede un logo specifico per uno slug, aggiungere un asset statico dedicato + fallback centralizzato nel resolver branding, mantenendo il logo istituzionale separato e senza sovrapporre testo critico.

- Se il cliente richiede un naming preciso in tessera per uno slug, applicare override centralizzato di club_display_name e riusarlo in tutti i render (preview FE, email, download) per evitare mismatch.

- Quando una personalizzazione brand nasce per un solo cliente/slug, il rendering speciale (watermark, naming) va sempre gated sullo slug per non impattare le altre organizzazioni.

- In deploy con SKIP_CREATE_ALL=1, ogni nuova colonna usata dai model va coperta da migration o fallback bootstrap: altrimenti l'app crasha in startup e va in restart loop (502).
- Quando un dominio usa soft-delete con vincoli legacy, servono due livelli di protezione: bonifica retroattiva globale all'avvio + cleanup runtime mirato prima dei controlli duplicati su join/register, altrimenti restano "tracce" che riemergono come 500/duplicati.
- Se il cliente richiede "nessuna traccia" dei soft-delete, la sola anonimizzazione non basta: serve hard purge delle righe `members.deleted_at` con cleanup FK (tokens/docs/payments/card_movements/operation_logs) e trigger all'avvio.
- Quando si rimuove una variabile da un componente React/TS (es. eliminando una branch condizionale), verificare sempre che non resti una dichiarazione `const x = ...` senza uso: TypeScript noUnusedLocals bloccherÃ  il build in CI/Docker.
- Quando il workspace e gia sporco e l'utente conferma di ignorare il rumore, continuare senza fermarsi, limitando le modifiche ai file strettamente rilevanti al task corrente.
- Se il cliente evidenzia un'area logo su screenshot reali, verificare sempre resa finale su card/download/thank-you (desktop+mobile) e adattare dimensioni/plate prima di considerare il task chiuso.
- Nel fallback SPA, non restituire mai `index.html` per path asset con estensione (`.js`, `.css`, ecc.): per file mancanti va restituito 404 reale, altrimenti si genera MIME mismatch e pagina bianca.
- Per micro-allineamenti logo su card multi-renderer (React/HTML/PDF/PNG), usare sempre centro geometrico + offset condiviso: evita drift visivo tra canali.
- Nei micro-tuning visuali richiesti su screenshot (2-3px), applicare passi piccoli e simmetrici su tutti i renderer per evitare over-correction.
- In fase finale di pixel-tuning, preferire step da 1px e fermarsi appena il feedback passa da "troppo a destra" a "quasi giusto".
- Quando il cliente specifica una direzione esplicita ("verso destra/sinistra"), applicare il delta solo in quella direzione e confermarlo nel commit message.
- Se il cliente continua con micro-adjust successivi, mantenere una scala monotona (es. -9, -7, -5, -4) e non saltare con offset grandi.
- Se i numeri tessera devono essere riutilizzabili dopo delete, non basta pulire member.card_no: va anche riavvolto card_batches.next_no (con lock) al numero rilasciato, altrimenti l’allocazione continua dal progressivo successivo.
- Se il cliente fornisce un `issuer_id`/`classId` ufficiale per integrazioni esterne (es. Google Wallet), allineare subito il naming canonico nel backend (o renderlo configurabile) invece di presumere un suffisso generico locale.
- Se un secret esiste in GitHub ma il runtime lo vede mancante, verificare sempre due passaggi distinti: export nel workflow CI/CD e pass-through nel `docker-compose` verso il container (averlo nel repo secrets UI non basta).
- Per CTA email che devono portare l'utente subito a una funzione autenticata (es. Google Wallet add), usare magic-link + deep-link `next` verso la pagina target invece di forzare prima l'area riservata/login manuale.
- L'etichetta Google Wallet "[SOLO TEST]" non è generata dal codice app: resta finché issuer/class non sono approvati in produzione da Google Wallet.
- Se l'utente corregge esplicitamente il focus (es. 'no intendo questo' con un nuovo prompt), fermarsi sul thread precedente e riallinearsi subito al nuovo scope prima di rispondere o fare push.
- Se un cliente segnala che un rehaul e rimasto un reskin, la correzione deve entrare nei componenti pagina e nei flussi operativi: non dichiarare riuscito un redesign se layout, gerarchia, master-detail, wizard e builder restano sostanzialmente uguali.
- Se uno stepper numerato in un wizard sembra interattivo, la UX deve consentire anche il click diretto sugli step oltre ai bottoni `Indietro`/`Avanti`; e nei builder email i CTA non devono essere implicitamente vincolati al form collegato se l'utente si aspetta URL liberi per ogni bottone.
- Se un utente segnala "push fallito" con screenshot di CI/CD o server, verificare subito `git ls-remote` e lo stato del branch live: distinguere sempre tra `git push` riuscito e deploy fallito per infrastruttura (es. disco pieno) prima di rispondere.
- Per evidenze UI con header/footer `sticky` o `fixed`, non usare screenshot `full_page` come prova finale: Playwright puo duplicare i layer durante lo stitching e far sembrare elementi in mezzo alla pagina. Usare screenshot viewport normale o disattivare temporaneamente lo sticky durante la cattura.
- Se una nuova capability operativa dipende da un dato configurabile lato super-admin (es. numero WhatsApp alert associazione), non fermarsi a model/API: nella stessa PR va esposta anche nella UI di gestione esistente, altrimenti la feature resta non operativa.
- Per Twilio Studio Flow via SDK Python, `executions.create()` richiede sempre `to` e `from_` top-level: i `parameters` servono solo come variabili del Flow e non sostituiscono gli argomenti obbligatori della create.
- Nei custom `RequestValidationError` handler FastAPI, non serializzare mai direttamente `exc.errors()` senza `jsonable_encoder`: il payload puo includere `bytes` (es. body form-urlencoded) e trasformare un 422 atteso in un 500.
- I webhook Twilio arrivano spesso come `application/x-www-form-urlencoded`: non modellare la route come body JSON obbligatorio, ma fare parsing esplicito di `request.form()` con campi opzionali ed `extra="allow"` per evitare 422/500 e retry aggressivi.
- Per i low-cards alert Twilio Studio, usare `organizations.whatsapp_e164` come sorgente canonica del destinatario e passare lo stesso valore sia come `to` top-level sia come `parameters.to`, altrimenti il Flow puo creare execution invalide o fallire con `missing to/from_`.
- Se una feature opzionale dipende da moduli/modelli non garantiti, non importarla mai top-level in `app.main`: usare import lazy condizionato da feature flag e fallback che mantiene il servizio up.
- Se una route opzionale usa modelli non garantiti, isolare i modelli in un modulo fallback dedicato e importarlo dalla route/service per evitare ImportError in produzione.
- Quando introduco KPI economici storici su tessere/soci, non devo mai usare fallback runtime al prezzo attuale dell'organizzazione: serve uno snapshot persistito e, per i legacy, un backfill non distruttivo da evidenze storiche prima di esporre il totale.
- Se una tessera temporanea ha durata configurabile ma il cliente la vuole uniforme per associazione, la durata va modellata come regola globale gestita dall'org admin e non come override per-socio o setting super-admin.
- Se aggiungo un nuovo pannello impostazioni in area admin con label uppercase e campi compositi, devo validare subito il breakpoint desktop reale: i controlli secondari come `durata + unita` vanno su una riga dedicata o in una sezione full-width, non compressi nella stessa mezza colonna.
- Se il cliente chiede di semplificare un blocco KPI/copy, rimuovere senza esitazioni tutto il testo accessorio non decisionale: nelle superfici operative il focus deve restare sul numero principale, non sulle spiegazioni.
- Se il cliente fornisce un mockup esplicito e chiede di seguirlo "esattamente", il layout va riallineato alla struttura del reference e non reinterpretato: titoli, gerarchia e quantità di copy devono combaciare, eliminando ogni residuo del design precedente.
- Se il cliente vuole che una sottovista adotti "esattamente" la grammatica di un'altra vista gia approvata, non basta riusarne i colori: anche struttura, ordine dei blocchi e densita delle card devono ricalcare quel workspace, con zero testo accessorio.
- Se un redesign operativo risulta visivamente "troppo grande", il fix corretto e ridurre la scala complessiva del blocco, non cambiare struttura: headline, padding e KPI vanno riportati entro circa il 10-15% sopra la baseline della dashboard.
- Se il reference di un editor operativo mostra una pagina di settings molto specifica, non basta cambiare il tab interno: vanno riallineati anche header, barra azioni e navigazione del dettaglio, altrimenti la schermata continua a sembrare un altro prodotto.
- [2026-03-05] Quando introduco CTA premium in navbar pubblica, verificare sempre breakpoint intermedi (1024/1280) con pay-off brand + badge: evitare badge separati che rubano spazio e usare fallback hamburger fino a layout realmente stabile.
- [2026-03-05] Se aggiorno checklist wizard (intro), allineare SEMPRE anche i `REQUIRED_DOCUMENT_TYPES` backend e i test helper di upload documenti per evitare submit incoerenti.
- [2026-03-05] Evitare side effects di persistenza all'ingresso pagina (es. creazione draft automatica): in funnel multi-step la creazione risorsa deve avvenire su azione esplicita utente per non sporcare dati e dashboard admin.
- [2026-03-05] In pannelli admin, mostrare azioni solo se semanticamente valide nello stato corrente (`can_approve`/stato) per prevenire UX fuorviante.
- [2026-03-05] Quando rimuovo un comportamento automatico richiesto dal cliente (autosave), verificare che non restino effetti collaterali da `useEffect` legacy prima del rilascio.
- Quando un worker usa Remotion/Chromium in Docker slim, includere sempre runtime libs browser (libnspr4, libnss3, libgtk-3-0, libgbm1, libasound2 e dipendenze X11) gia nel Dockerfile base, altrimenti il render fallisce a runtime con errori shared library.
- Nei deploy Docker Compose su host condivisi, fissare sempre COMPOSE_PROJECT_NAME e fare cleanup pre-up dei container stale per evitare conflitti di naming (... already in use) durante recreate.
- Se Remotion deve caricare audio statico, il file va sempre versionato in public/ e il componente deve poter renderizzare anche senza traccia audio (guardia audioEnabled) per evitare crash 404 in render headless.
- Quando il cliente chiede di ingrandire un elemento hero/card, verificare che cresca il componente reale e non solo il wrapper di sezione: prima controllare `w-full`, `max-width`, `flex/grid basis` e la resa bilanciata tra le colonne.
- Se la card e gia approvata come dimensione, i fix successivi devono agire solo sulla colonna testo: aumentare spazio utile con `minmax()`/`max-width` e stabilizzare le CTA senza alterare la card.
- Se a desktop una card laterale viene tagliata pur con composizione interna corretta, controllare prima la larghezza del wrapper esterno rispetto al `container-shell`: spesso serve piu spazio al contenitore, non altri ritocchi interni.
- Se il primo aumento del wrapper non basta a evitare clipping su screenshot reale, misurare il fabbisogno totale rispetto a sidebar+content width: spesso servono margini desktop piu decisi, non micro-adjust da 1rem.
- Se il cliente quantifica il fix layout (es. "20% più largo"), implementare quel rapporto in modo esplicito nel CSS/classi e non continuare con tentativi incrementali in `rem`.
- Se un child continua a sembrare "uguale a prima", verificare il parent che ne limita la larghezza visibile: allargare un box figlio dentro un shell troppo stretto non produce effetto percepibile.
- Quando la larghezza disponibile dipende da `sidebar + gap + content`, stimare il budget complessivo prima di scegliere il nuovo `max-width`: aumenti troppo prudenti del shell portano a iterazioni inutili.
- Se aggiungo colonne/tabelle usate subito dai model in ambienti dev/test che bootstrappano con `create_all()`, devo anche estendere il path di repair in `init_db.py`: un DB SQLite gia esistente non viene alterato da `create_all()` e rompe i test/local boot.
- Nelle migration Postgres che introducono boolean legacy, non posso fare `UPDATE ... SET col = FALSE` assumendo che il tipo sia gia boolean: prima devo normalizzare/castare eventuali colonne `INTEGER`, altrimenti l'upgrade fallisce con `expression is of type boolean`.
- Se un modulo e un entitlement commerciale opzionale, il flag di attivazione deve essere gestito solo dal super-admin: i tenant admin possono solo configurare e usare il modulo dopo l'abilitazione, mai attivarlo da soli.
- Quando introduco una nuova env applicativa usata in produzione, devo tracciarla fino in fondo: GitHub Secret, step deploy che scrive `.env` e `docker-compose`/runtime container, altrimenti la feature sembra rotta solo dopo il deploy.
- Se una preview email usa il sender corretto ma il provider rifiuta comunque il messaggio, verificare anche l'envelope sender passato a `server.sendmail(...)`: non basta correggere il solo header `From`.
- Se un modulo usa un provider diverso per un sottoinsieme di email (es. association mode), il test-email admin non deve limitarsi ad accodare: deve chiamare davvero quel transport e restituire subito l’errore provider/config reale al frontend.
- Se una capability nasce dentro un pacchetto commerciale piu ampio (es. Form dentro Comunicazioni), non va esposta come modulo isolato: gating, IA, template e automazioni devono essere progettati insieme gia dal primo MVP.
- Se esistono due UI diverse per la stessa capability operativa, la versione live dentro il percorso principale (es. `Comunicazioni > Pagine e moduli`) va unificata subito sul workspace mantenuto: lasciare un hub legacy duplicato porta a bug reali non coperti dai test del modulo corretto.
- Se il cliente chiede una nuova capability verticale (es. prenotazioni), prima estendere il motore configurabile gia esistente con un layer di mapping/config e solo dopo aggiungere viste operative dedicate: evitare sempre sistemi paralleli `*_forms` duplicati.
- Se una feature ha gia tutte le funzioni richieste ma continua a essere percepita come "editor tecnico", trattare link pubblico, stato e workflow summary come elementi di primo livello nel layout: la gerarchia visiva è parte del prodotto, non rifinitura opzionale.
- Se una vista operativa ruota attorno a un oggetto temporale ricorrente (es. prenotazioni giornaliere), il calendario deve essere il canvas principale e il dettaglio va spostato in popup/drawer: filtri e header non devono competere con la lettura del mese.
- Nei workspace admin con tab gia chiari, evitare hero/header introduttivi ridondanti: se non aggiungono decisioni o azioni, vanno rimossi per lasciare spazio al contenuto operativo.
- Se un workflow di creazione parte da un draft nuovo, il frontend non deve inizializzarlo in uno stato che il backend rifiuta subito: seed minimo valido o validazione client obbligatoria prima del `POST`, altrimenti il primo click produce 422 evitabili.
- Se sposto una feature su un nuovo layer dati (es. `rooms` / `room_tables`), devo ripulire tutte le query dai filtri legacy del modello precedente (`deleted_at` o simili): il codice puo compilare ma il primo path runtime specifico esplode con `500`.
- Se due viste operano sullo stesso oggetto ma con filtri propri (es. agenda prenotazioni e mappa sala 2D), dopo create/select/assign devo sincronizzare esplicitamente il contesto condiviso (`room_id`, data, ora, tavolo): aggiornare solo la lista principale lascia UI secondarie apparentemente "ferme" pur con backend corretto.
- Se introduco route opzionali dietro feature flag lette a import-time (es. demo Stripe), nei test devo impostare il flag in `tests/conftest.py` prima di importare `app.main`; mutare solo `settings` dentro il test non registra retroattivamente i router.
- Nei sample payment/demo che convivono con flussi Stripe reali già presenti, nomi route, etichette UI e documentazione devono contenere esplicitamente `demo` per impedire ambiguità future con il prodotto reale.
- Quando aggiungo nuove env applicative per una feature backend opzionale, devo verificare subito l'intera catena deploy: GitHub Secret -> workflow che scrive `.env` -> `docker-compose` runtime. Aggiornare solo codice e docs non basta e il problema emerge solo dopo deploy.
- Nei cleanup Docker pre-deploy non devo assumere pattern legacy dei nomi container (`_app-...`). Se il deploy usa `COMPOSE_PROJECT_NAME=app`, i nomi reali da intercettare sono `app-...-1`; il filtro del workflow va verificato contro il nome effettivo visto nei log errore.
- Se una migration nuova tocca tabelle che il repo può già creare via `create_all()` o bootstrap, il downgrade non deve dropparle alla cieca: va reso conservativo e non distruttivo, lasciando la tabella intatta quando la provenance non è certa.
- Quando sostituisco un editor esistente con un builder UI, devo rimuovere subito stati/handler legacy non più usati e tipizzare esplicitamente helper condivisi (`props`, payload field, callback) prima di chiudere: altrimenti `npm run build` si rompe per dead code, import drift o ritorni `unknown`.
## 2026-03-07 - Email flow verification must prove delivery, not just queueing

- Quando aggiungo un flusso email basato su outbox/worker, non basta verificare che esista una riga in `email_outbox`.
- Devo aggiungere almeno un test end-to-end che dreni il worker in `EMAIL_MODE=test` e controlli il destinatario finale catturato.
- Se il requisito utente riguarda "a quale email arriva", devo loggare e testare esplicitamente i recipient reali (`admin_ids`, `recipient_emails`) invece di inferirli solo dalla query backend.

## 2026-03-07 - Low-stock alerts must detect threshold crossing, not raw low values

- Un alert "tessere sotto 50" non va basato solo su `remaining < 50`.
- Se il requisito parla di "scendere sotto soglia", devo introdurre un gating che provi che l'organizzazione sia stata almeno una volta a `>= soglia` nello stesso dominio temporale del job.
- In pratica: gli org sempre a `0` o comunque sempre sotto soglia non devono ricevere alert iniziali solo perché il valore corrente e basso.

- Se un theme switch viene richiesto come controllo discreto e unico, non duplicarlo tra breakpoint/layout diversi: deve esistere un solo mount per pagina, piccolo, in alto a destra, e il model tema va ridotto ai soli stati realmente richiesti dal cliente.
- Se un fix DnD sembra corretto ma il parent passa ancora props derivate dal server e ignora `onChange`, il blocco puo apparire e poi sparire al rerender: verificare sempre il flusso completo `drop -> state parent -> refetch` prima di dichiarare risolto il drag & drop.
- Se una login admin e una route standalone, non deve ereditare header/footer del layout pubblico: per evitare toggle duplicato, spacing incoerente e mismatch light/dark serve una shell auth dedicata con token tema condivisi.
- Se una dark mode sembra corretta solo sulla shell, verificare sempre il compatibility layer delle utility reali usate dai surface interni (`bg-white/*`, `bg-neutral-*`, `divide-*`, `ring-*`, badge state classes): senza questo passaggio card, tabelle e filtri restano light anche con layout esterno dark.
- Se il drag & drop usa dnd-kit con palette esterna, non basta avere `onDragEnd`: va conservato anche l'ultimo target valido visto in `onDragOver`, perche su canvas vuoto o al mouse-up `over` puo diventare `null` e annullare la creazione del blocco.
- Se un builder salva subito dopo un drop ottimistico, il callback di persistenza non deve leggere il draft del parent dalla render precedente: bisogna passargli i `nextFields` appena costruiti o il payload verra calcolato su stato stantio.
- Se il sito pubblico ha un proprio `index.css` con shell e surface hardcoded light-only, la dark mode non si risolve toccando solo card/layout dashboard: bisogna sovrascrivere anche `public-shell`, `public-header`, `section-title/heading` e i controlli form del layer pubblico.
- Quando la login usa componenti semantici ma vive dentro una shell pubblica separata, verificare sempre entrambi i layer: `auth-*` e `public-shell`. Se uno resta light-only, il risultato finale e una pagina mista con sfondo chiaro e card dark.


- Se un target `useDroppable()` vive nello stesso componente che restituisce `DndContext`, il hook legge il contesto sbagliato e il drop puo fallire in modo intermittente o sembrare bloccato in palette: il droppable va sempre montato in un child reale del provider.
- Se l'utente contesta un fix DnD, non basta la build o la lettura del codice: va riprodotto in browser con sessione reale e verificati almeno inserimento, persistenza dopo reload e reorder successivo prima del commit.


- Se un pannello proprieta salva a ogni keypress e poi rifetch-a l'intero form, i campi controllati possono perdere caratteri o resettarsi mentre l'utente digita: per editor builder serve update locale immediato + save debounce, e gli update singoli non devono fare refetch totale del documento.

- 2026-03-11: Nel form builder non basta debounciare il save delle proprieta. Per i blocchi appena creati serve distinguere il ciclo create->persisted-id dal ciclo update: se l'utente modifica label/placeholder/opzioni prima che arrivi l'id definitivo, bisogna accodare l'update e flusharlo solo dopo aver sostituito il record temporaneo, altrimenti il frontend ritenta una create e rompe il vincolo unico del field_key.
- 2026-03-11: Nelle viste studio/lista non usare l'assenza di dati come trigger implicito dell'editor. Serve uno state esplicito lista vs editor, altrimenti back, delete e ingresso nella sezione diventano incoerenti.
- Se una nuova capability backend vive sia su migration Alembic sia su bootstrap/create_all, devo aggiornare nello stesso task anche init_db.py: nei test e negli ambienti dev locali il repair path puo essere la vera sorgente di schema, non Alembic.
- Se aggiungo campagne schedulate, non basta salvare scheduled_at nel model o serializzarlo in API: devo collegare esplicitamente il processamento al worker reale, altrimenti la UI promette scheduling ma nessuna campagna parte davvero.
- Se una sezione UI esiste gia come placeholder (Modelli salvati), prima di estendere il backend verificare se il buco reale e nel composer/lista frontend: altrimenti il dominio dati e corretto ma la feature resta percepita come sempre vuota.
- Quando collego messaggi e form, il link al form non deve vivere solo come id tecnico nel payload: serve serializzare anche un summary con URL pubblico, cosi preview, template e campagne possono renderizzare una CTA comprensibile senza logica duplicata nel frontend.- Quando una nuova sezione admin e stata completata in fretta per chiudere il flusso end-to-end, fare una seconda passata dedicata alla leggibilita del componente principale prima di considerarla davvero manutenibile: JSX monolitico e feature corretta non sono una buona chiusura.
- Se il cliente chiede di eliminare una pagina pubblica, rimuovere sempre anche tutte le referenze runtime collegate: navbar, route frontend, sitemap backend e checklist operative, non solo il file .tsx.
- Nei wizard multi-step dentro un unico `form`, il submit finale non deve dipendere dal semplice cambio di step o dalla sostituzione del bottone sotto al cursore: la conferma conclusiva va protetta con un handler esplicito e non deve poter partire nello stesso click che porta all'ultimo step.

- Se Alembic segnala multiple heads, verificare sempre gli id reali con 'alembic heads' e 'alembic history --verbose' e creare una merge migration pura nel repo senza toccare le revisioni esistenti.

- Nei deploy su checkout persistente del server, non assumere mai working tree pulito: prima di git checkout bisogna gestire modifiche locali e file untracked in modo robusto (stash nominato o strategia equivalente), altrimenti il push Git va a buon fine ma il deploy fallisce durante lo switch di branch.

- Se il cliente segnala che una UI rimossa gli piaceva, non sostituirla con un editor piu povero solo per semplificare il layout: bisogna ripristinare il flusso apprezzato oppure offrire subito un wizard equivalente o migliore, mantenendo le affordance chiave.

- Se il deploy usa un checkout persistente con artefatti runtime generati da container (es. data/videos/welcome), il workflow deve escluderli esplicitamente da git status e git clean; altrimenti basta un owner diverso (
oot vs deploy) per bloccare il deploy anche se il push GitHub e corretto.

- Mar 20, 2026: su UX sensibile non devo sostituire un wizard gia approvato con una shell nuova senza riallinearmi esplicitamente al riferimento migliore del prodotto. Se esiste un wizard canonico forte (qui Iscrizione), va riusato come grammatica primaria prima di provare varianti.


- Mar 20, 2026: quando integro un editor terzo pesante (es. GrapesJS) in un flusso business-critical, devo prima ancorarlo a una grammatica UX gia validata dal prodotto e verificare desktop/mobile prima di dichiarare il wizard accettabile. La potenza del builder non giustifica una UX piu tecnica o piu fragile del flusso precedente.

- Mar 21, 2026: nei flussi numerici shared non devo mai introdurre fallback o domini di calcolo impliciti. Prima verifico il pool reale, la query esatta e la semantica dei campi esistenti (
ext_no, storico
eleased_at), poi implemento solo regole esplicite e dimostrabili dal dominio.

- Mar 21, 2026: quando il dominio numerico shared dipende dal DB reale, prima di difendere la query devo verificare se lo scope ufficiale e stato contaminato da org/batch di test in produzione. In quel caso il bug puo essere di dato, non di formula, e la correzione deve ripristinare il perimetro ufficiale prima di cambiare codice.

- Mar 28, 2026: se un deploy fallisce per timeout/OOM non devo attribuirlo subito a un memory leak runtime. Prima devo separare build, migration e rollout, misurare i picchi RAM del percorso di deploy e spostare fuori dal server le build pesanti che possono saturare il nodo anche quando il runtime resta stabile.
- Mar 28, 2026: quando implemento secret per-organization salvati nel DB, devo distinguere in modo esplicito tra `secret applicativo globale di cifratura` e `secret business inserito dal Super Admin`. Non devo mai presentare la chiave globale di cifratura come se fosse la key merchant dell'associazione.
- Mar 31, 2026: se un nuovo flusso di pagamento emette comunque la tessera finale gia prevista dal prodotto, non devo introdurre una pagina post-payment parallela con UX ridotta. Devo riusare la stessa destinazione finale, gli stessi link pubblici e la stessa mail tessera del flusso standard per evitare esperienze divergenti.

- Quando l'utente corregge un workflow di review dicendo che dopo la decisione admin deve partire una seconda comunicazione al destinatario, trattare submit iniziale e post-review come eventi distinti obbligatori e coprirli entrambi nei test.
- Se esiste un `club_display_name` / nome visualizzato tenant, tutte le superfici pubbliche user-facing devono usare quella sorgente come primaria: page source SEO, preview social, payload elenco pubblico e filtri di ricerca non devono leggere solo `Organization.name`.
- Se un feature flag pubblico comunica anche una regola business vincolante (es. `solo maggiorenni`), non basta mostrare il banner: nello stesso task devo implementare anche la validazione lato frontend e il blocco lato backend sugli endpoint reali.
- Apr 24, 2026: quando un rehaul visuale include asset brand espliciti, trattare logo e payoff come invarianti: riusare i file esistenti e verificare lo status dell'asset prima di chiudere.
- Apr 26, 2026: dopo ogni deploy/push che puo ricostruire immagini Docker su server piccolo, verificare subito `df -h /` e `docker system df`; se il disco arriva al 100%, Postgres puo restare in recovery e causare 500 anche quando il codice applicativo e corretto. Il cleanup deve liberare immagini/cache/log senza toccare il volume DB, poi va verificato `pg_isready`, stato worker e HTTP pubblico.
- Apr 26, 2026: quando un rehaul admin viene richiesto da mockup espliciti, implementare prima primitive e struttura pagina (KPI, toolbar, master-detail, drawer/modal) e solo dopo rifinire CSS; non chiudere mai con sola shell/palette, e trattare logo/payoff brand come invarianti non modificabili.
- Se una voce sidebar resta visibile anche quando una feature non e attiva, la route deve comunque renderizzare uno stato vuoto/disabled: non filtrare la tab o fare redirect silenziosi che sembrano refresh bloccati.
- Nelle UI con riga espandibile controllata da id selezionato, il toggle di chiusura deve avere precedenza sugli effect di auto-selezione; altrimenti `null` viene sovrascritto e la riga non si chiude mai.
- Apr 29, 2026: se un editor terzo espone uno style manager tecnico in un flusso operativo, non basta tradurre o correggere contrasto. Serve un inspector prodotto-first con controlli reali in italiano, lasciando l'avanzato tecnico nascosto o secondario.
- Apr 29, 2026: quando pulisco l'interfaccia di un builder esistente, devo fare inventario delle affordance precedenti prima di chiudere: se spariscono blocchi o dati rapidi come telefono/data, la UI e piu pulita ma meno utile.
- Apr 29, 2026: con GrapesJS non basta stilare la classe custom del blocco; vanno neutralizzati anche wrapper, label, pseudo-elementi e skin nativa scoped, altrimenti restano bordi/scuri visibili in light e dark mode.
- May 1, 2026: quando correggo dark mode su tab impostazioni form/sondaggi, non basta sistemare il canvas/builder: devo scorrere anche tab secondarie con classi hardcoded (`bg-white`, arbitrary hex, emerald panels) e aggiungere uno scope dark dedicato prima del push.
- May 1, 2026: nei pannelli GrapesJS renderizzati esternamente, impostare i wrapper del block manager su `transparent` puo far riaffiorare il fondo nativo scuro; i contenitori tra le card devono ricevere esplicitamente il token del rail/pannello.
- May 1, 2026: quando aggiungo cancellazione a una capability admin, l'azione deve essere visibile nella lista primaria oltre che nel dettaglio/editor; altrimenti per l'utente la feature resta mancante anche se endpoint e modal esistono.
- May 1, 2026: dopo regressioni visuali su builder terzi o dark mode, la verifica finale deve includere uno smoke browser/live con screenshot o controllo DOM della superficie esatta segnalata, non solo build e typecheck.
- Apr 29, 2026: nei codici fiscali per nati all'estero non usare mai un fallback generico `Z000`: ogni Stato ha un codice catastale proprio `Z###` e la UI deve permettere la scelta dello Stato o almeno non bloccare CF formalmente validi con codice estero diverso.
- May 3, 2026: se una richiesta parla di microcopy globale, non basta centralizzare label/status sulle superfici toccate. Devo fare anche una passata esplicita sugli accenti italiani visibili (`è`, `già`, `può`, `più`, `perché`, `verrà`, `modalità`, ecc.) in frontend, email e messaggi API user-facing, lasciando intatti path, slug, enum e chiavi tecniche.
- May 6, 2026: se il frontend mostra `Failed to fetch` durante un submit, non devo dedurre subito cache/browser o backend rotto. Prima incrocio orario esatto, IP/user-agent e access log Nginx/app: se la POST non arriva, il fix e UX/retry e osservabilita; se arriva, seguo il request_id backend.
- May 18, 2026: nei builder form/sondaggi, un controllo di branding chiamato "colore accento principale" deve aggiornare piu segnali visivi della preview pubblica (hero, bordi, sezioni, focus/stati e CTA), non solo il bottone di invio.
- May 19, 2026: dopo un push su branch con deploy automatico devo controllare subito lo stato della GitHub Action e, se il deploy usa checkout persistente, verificare anche permessi/spazio di `.git/objects` sul server. Un prune Docker riuscito non garantisce che il checkout Git sia scrivibile dal deploy user.
- Quando il cliente corregge un piano funzionale, aggiornare subito la specifica prima di implementare: in questo flusso il reminder prenotazione deve restare WhatsApp-only, il sondaggio deve essere solo email, e le "serate prenotabili" sono configurazioni org-level riusabili dal form fisso, non opzioni salvate dentro un singolo form.
- Per Evolution API evitare feature interattive fragili se non gia supportate nel codice: preferire messaggi testuali con link sicuri e parser fallback rispetto ai bottoni WhatsApp interattivi non ufficiali.
- May 25, 2026: prima di pushare backend Python che verra importato da worker in deploy, `python -m compileall app init_db.py` e obbligatorio; errori di sintassi in moduli condivisi mandano in crash-loop anche worker non direttamente modificati.
- May 25, 2026: quando aggiungo una nuova API usata subito dal frontend, devo verificare il contratto end-to-end con un POST reale o test mirato: nomi diversi come `name/specific_date` lato UI e `title/event_date` lato FastAPI producono 422 anche se entrambe le parti compilano.
- May 25, 2026: per i form prenotazione con serate org-level non devo far sembrare data/orario opzioni vincolate. Il blocco prenotazione deve restare spostabile nel canvas, data e ora devono essere libere, la serata e solo un arricchimento/fallback default configurato in Prenotazioni > Serate.
- May 25, 2026: quando salvo blocchi virtuali del builder devo verificare il prefisso dopo normalizzazione backend e il render pubblico, non solo il canvas admin. Un mismatch tra `__booking_block__` e `booking_block_` fa riapparire fallback fissi in alto.
- May 25, 2026: quando l'utente chiede push/deploy su Hetzner, includere sempre controllo spazio `df -h /` e `docker system df`; se lo spazio e stretto, fare prune conservativo di immagini/cache senza toccare volumi prima di considerare il deploy chiuso.
- May 25, 2026: nei form prenotazione dinamici, gli orari non devono essere derivati dalle serate. Le serate filtrano solo la select evento; lo slot prenotazione deve restare disponibile a step regolari anche quando non esiste nessun evento per quel giorno.
- May 25, 2026: se un cliente segnala "non arriva la mail", prima di cambiare codice email verificare outbox/provider/log e distinguere consegna accettata, spam e mancato invio reale; non mescolare la diagnosi email con WhatsApp se i provider email risultano `sent`.
- May 25, 2026: se WhatsApp non arriva ma la connessione e `connected`, verificare prima che l'automazione sia collegata esattamente al form usato (`form_id`) e al trigger giusto; non aggiungere fallback automatici che cambiano la policy di invio senza necessita.
- May 25, 2026: nei job schedulati che partono da data/orario inseriti dall'utente, non confrontare mai valori naive con `datetime.utcnow()`: interpretare il dato business nella timezone applicativa/org e convertire a UTC prima del confronto.
- May 25, 2026: per link azione inviati via WhatsApp non basta esporre una route valida: usare URL brevi, pagina pubblica tollerante ai token incompleti/non validi e testare il click reale. Le azioni destructive/non idempotenti non devono consumarsi con un semplice GET server-side, per evitare preview/crawler; se il flusso e correzione cliente, i link devono restare riutilizzabili fino a scadenza invece di diventare monouso.
- May 25, 2026: nelle liste espandibili admin non auto-selezionare il primo elemento quando `selectedId` torna `null`: la chiusura esplicita deve essere uno stato valido, anche se esistono elementi nel giorno/lista.
- May 26, 2026: nei flussi magic link usati dentro app/PWA o wrapper, non affidarsi solo al click email: i link possono aprire browser esterni e lasciare la sessione nel contesto sbagliato. Fornire anche un codice breve da inserire nella schermata gia aperta nell'app.
- May 26, 2026: nei messaggi WhatsApp testuali non promettere anchor HTML tipo `<a href>`: WhatsApp non nasconde URL dietro testo cliccabile nei plain text. Per ridurre attrito usare link corti e CTA chiare, oppure bottoni interattivi solo se il provider li supporta senza aumentare rischio.
- May 26, 2026: se una route pubblica breve vive sotto lo stesso dominio della SPA/PWA, non basta avere la route FastAPI: aggiungere anche una route frontend o un bypass service-worker, altrimenti il browser puo mostrare il NotFound della SPA mentre curl colpisce correttamente il backend.
- May 26, 2026: gli invii WhatsApp automatici da bot/reminder non devono chiamare Evolution in raffica dentro la request o il job di generazione. Vanno accodati come le email e drenati da worker con rate limit per connessione, altrimenti molti form/prenotazioni simultanei aumentano inutilmente il rischio ban.
- May 26, 2026: se una pagina pubblica viene resa white-label togliendo la shell globale, verificare subito anche la dark mode: spesso gli override leggibili erano scoped alla shell rimossa e vanno duplicati sul nuovo scope pubblico.
- May 26, 2026: per notifiche iPhone anomale da Evolution/Baileys non basta cambiare il testo dei messaggi inviati. Bisogna ridurre init query, storico, chat/contatti e nome dispositivo collegato, mantenendo solo gli eventi messaggio indispensabili per parser e inbox.
- May 26, 2026: quando una pagina pubblica viene resa white-label e deve essere condivisa con clienti esterni, non deve dipendere dal service worker della PWA admin. Escludere le route pubbliche dalla navigation cache, unregisterare la PWA su quelle route e verificare un deep link live dopo deploy.
- May 26, 2026: nelle card prenotazione create da form, non usare mai il titolo generico "Prenotazione" se nel payload esiste un campo nome/cognome. Il backend deve inferirlo da mapping o label campo, e la UI deve avere fallback sul payload per le prenotazioni storiche.
- May 26, 2026: nelle viste org admin mobile non riusare automaticamente le KPI card desktop come primo contenuto. Su telefono i KPI devono diventare strip compatte o sparire se bloccano il workflow principale, e ogni pagina va verificata a 390px per overflow laterale.
## May 26, 2026 - Booking phone must be editable after form submission

When a booking is created from a public form, the form payload is not enough as the operational source of truth: org admins need a per-booking corrected `customer_phone` because WhatsApp confirmations and reminders depend on it. Keep the original submission payload intact for audit, but expose a clear admin edit path for `Booking.customer_phone` and make WhatsApp flows prefer that corrected value.

## May 26, 2026 - Admin booking confirmation email is form configuration, not generic form receipt

The customer email sent after an org admin confirms a booking is a separate operational message from the generic "form received" email and from post-event surveys. It must be visible in the booking form settings, independently toggleable, and documented as separate from WhatsApp automations so org admins can choose email-only, WhatsApp-only, both, or neither.

## May 26, 2026 - Manual root deploys can break GitHub Actions checkout

When GitHub Actions deploys through a non-root `deploy` user, any manual SSH deploy performed as `root` can leave root-owned `.git/objects` in the persistent server checkout. After any root-side emergency deploy, verify and restore `/opt/assonam/app/.git` ownership to `deploy:deploy` before trusting the next Actions run.

## May 26, 2026 - Membership card PDFs must render from bounded card artwork

When redesigning membership cards, the PDF should place a verified bounded front/back artwork image instead of re-laying out every field independently. Clamp text inside the card renderer first, keep protected tenant designs such as Golden Age Club/Oasi 2 on their legacy template, and verify both PNG and PDF output before showing the result.

## May 26, 2026 - Premium card layouts need breathing room, not just decoration

When matching a reference membership card, do not only copy palette, logo placement, and ornamental curves. Check vertical rhythm between status, identity, association, and card number; use shadow/highlight sparingly for premium depth; and remove instructional copy from the back unless the tenant explicitly asks for it.

## May 26, 2026 - Builders need workspace, not sidebar treatment

If a feature is called a builder and includes previews plus many controls, do not place it in a narrow secondary column next to operational tables. Put it in a full-width section near the relevant workflow, with wide previews and controls arranged in rows, then move secondary status panels below or after it.

## May 27, 2026 - Deploy path filters must compare the pushed range

For GitHub Actions deploys on long-lived feature branches, do not let path filtering default to the branch merge-base against the main deployment branch. On push events, compare `github.event.before` to `github.sha`, otherwise the workflow can see hundreds of historical files as changed and rebuild unrelated Docker images.

## May 27, 2026 - Overnight booking slots preserve business order

Never sort booking time slots lexicographically when a configured range can cross midnight. Preserve the saved slot order and dedupe in sequence, so `19:30 ... 23:30, 00:00, 00:30` stays in the order the admin configured.

## May 27, 2026 - Mobile create actions must be contextual

On mobile admin pages, a visible `+ Nuova` action must always create the thing represented by the current tab or section. Do not show a generic create button outside Agenda if it only creates bookings; route each tab to its own overlay or builder flow for serate, sale, tavoli, campagne, modelli, form, sondaggi and WhatsApp rules.

## May 27, 2026 - Check mojibake after editing UI copy

After touching mobile/admin UI strings, grep the changed files for mojibake markers such as `Ã`, `Â`, and `â` before committing. Prefer existing HTML entities or plain ASCII symbols for decorative glyphs if the component has already shown encoding fragility.

On Windows, always specify encoding="utf-8" for both Python reads and writes of source files. A read using the cp1252 locale followed by a UTF-8 write corrupts existing accents and Unicode comments even when the edit is unrelated to those lines; inspect the complete diff before committing.

## May 27, 2026 - Do not leave dead feature flags visible

If a block or workflow remains active because it is represented by an explicit builder field, do not expose a separate settings flag that appears to disable it. Use explicit mapping choices or field presence as the source of truth, and keep hidden compatibility flags derived from those choices only for backend behavior.

## May 28, 2026 - Booking closures must be explicit rules, not missing slots

Do not interpret "date without slots" as closed when a default booking schedule exists. Model operational closures as explicit serate rules (`is_closed`) with weekday/date scope, give them precedence over defaults, and keep form-level restrictions as an allow-list of selected open serate.

## Oct 4, 2026 - Outage recovery must address transaction isolation

- User correction: a single transaction must never block the entire service for hours. A restart restores availability but does not finish prevention work.
- Never execute blocking PostgreSQL allocation locks directly in an async request handler, especially when the lock holder subsequently awaits upload I/O. Keep blocking business work off the event loop and bound lock/idle-transaction lifetimes.
- Verify concurrent requests and runtime safeguards before release; healthy containers alone do not prove application responsiveness.

## Oct 14, 2026 - Verificare tutto lo storico email quando mancano data o oggetto

- Se l'utente chiede di verificare una mail segnalata da un club senza conoscerne data o oggetto, controllare prima l'intero storico di tutti gli indirizzi registrati del club, senza LIMIT o filtri temporali; non dedurre l'assenza dalla sola lista degli invii piu recenti.
- Distinguere contenuto email verificato, tipo/oggetto conservati e corpi rimossi. Cercare importi con confini numerici: una ricerca di 50 euro non deve confondere 150 euro.
- Uno stato unpaid attribuito da migrazione di ordini storici non prova il mancato pagamento: controllare la provenienza nell'audit prima di presentarlo come debito accertato.

## Oct 17, 2026 - Rispettare il perimetro dopo un audit

- Se l'utente esclude webhook, endpoint legacy, dipendenze, CI o pulizia P3, mantenerli fuori dalla correzione approvata; separare chiaramente implementazioni, bozza UI/UX e funzionalita future.
- Gli acquisti temporanei di soci esistenti conservano account e storico. Durata dal rilascio, conferma manuale dell'incasso prima dell'emissione e una sola richiesta aperta tra temporanea/annuale.
- Un pass annuale salvato si aggiorna mantenendo l'identita; ogni temporanea conserva l'identita della propria emissione. La revoca deve sopravvivere sia alla cancellazione concorrente con il provider sia alle purghe bulk che bypassano gli hook ORM.

## Oct 17, 2026 - Separare tema interfaccia e branding delle tessere

- Quando l'utente approva un tema uniforme ma chiede di conservare le tessere, isolare l'artwork dai bridge globali di font e colori. Preservare anche i canvas dei form personalizzati.
- Verificare light/dark e confrontare font, sfondi e colori effettivi: gli override di utility come bg-white possono scurire anche il fondo del QR.
- Un colore brand chiaro in dark richiede il proprio foreground scuro. Controllare anche pulsanti locali, guide in portali e navigazione mobile, non soltanto il componente button principale.
## Oct 26, 2026 - Le modali lunghe devono poter scorrere a ogni breakpoint

- Se una shell modale blocca lo scroll del body, garantire nella shell stessa un pannello con altezza massima rispetto al viewport e scroll interno. Non demandare questo requisito ai singoli form o a un override mobile.
- Per moduli lunghi verificare anche portatili bassi, tablet sopra il breakpoint mobile e orientamento orizzontale: provare lo scroll reale fino a Salva, errori di validazione, textarea ingrandita e ripristino dello scroll alla chiusura. Usare dvh con fallback vh per l'altezza disponibile.

## Oct 27, 2026 - Azioni massive contestuali e solleciti soltanto quando dovuti

- Correzione utente: la barra della lista Soci era troppo affollata; non concentrare selezione, spiegazioni, azioni secondarie e storico in un unico blocco sempre espanso. Mostrare le azioni quando esiste una selezione e raccogliere lo storico in un solo accesso.
- Tenere i solleciti in Quote e rinnovi, senza proporre automaticamente l'anno successivo nella lista Soci. Attivazione dal 2027 e mai prima dell'inizio dell'annualita interessata, usando Europe/Rome e controlli backend anche per anteprime salvate.

## Oct 28, 2026 - Dettaglio socio leggibile e operazioni contestuali

- Correzione utente: separare Profilo, Pagamenti, Documenti e note, Attivita; i form operativi si aprono su richiesta. Una decisione conclusa mostra stato e note readonly, con revisione documenti indipendente.
- Il flag di pagamento online non prova che la quota sia gratuita. Usare il saldo contabile e non sommare rappresentazioni legacy dello stesso pagamento; dopo un POST riuscito preservare l'esito anche se il refresh fallisce.
- Un profilo importato con comune senza codice deve consentire modifiche non correlate senza perdere dati. Validare i dati cambiati e preservare quelli storici invariati.

## Oct 28, 2026 - Separare operazioni quotidiane e configurazione Tessere

- Correzione utente: magazzino, storico ordini, regole economiche e builder grafico non devono essere un'unica pagina lunga. Separare per frequenza d'uso, spostare il rifornimento in un pannello contestuale e usare righe leggibili su telefono.
- Nel builder mostrare una sola faccia alla volta e comprimere le opzioni avanzate, conservando il progetto salvato. Gli importi e le percentuali degli esempi sono illustrativi: calcolarli sempre dai dati reali.

## Oct 29, 2026 - I filtri devono restare leggibili, non solo entro la pagina

- Correzione utente: nella nuova pagina Tessere il filtro anno era tagliato e lo stato abbreviato. L'assenza di overflow del documento non prova che i singoli controlli siano leggibili.
- Su telefono e tablet seguire Soci: pulsante Filtri, pannello inferiore con campi completi e applicazione esplicita, filtri attivi rimovibili. Non usare una riga di select che lascia controlli parzialmente fuori schermo; verificare ogni valore visibile negli screenshot.

## Oct 29, 2026 - Soci desktop: spazio utile e azioni distinte

- Correzione utente: misurare dove appare la prima riga anche su portatili bassi, non soltanto su desktop alti. KPI compatti, azioni massive contestuali e nessuna barra vuota prima della tabella.
- I KPI cliccabili devono mostrare lo stesso insieme contato dalla metrica. Distinguere apertura del profilo rapido da navigazione al profilo completo, con chiusura esplicita e overlay sotto1440px; non riaprire automaticamente il pannello appena chiuso.
- Tradurre gli stati in ogni vista e nominare l'export secondo il suo ambito. Le date di esempio non autorizzano a cambiare anagrafiche reali; verificare formato e timezone.

## Oct 29, 2026 - La creazione manuale deve avere un percorso completo

- Correzione utente: successo del POST e record presente non bastano. Verificare email immediata, scelta password, primo upload documenti, approvazione e login con lo stesso flusso prima di considerare risolto il caso.
- Non differire ogni comunicazione fino all'attivazione quando password e documenti sono prerequisiti dell'attivazione: crea un deadlock. Usare un invito di completamento con sessione limitata, distinto dai servizi per soci attivi.
- Rendere visibili le azioni di completamento/attivazione nel Profilo, distinguere invito accodato da email consegnata e mostrare i motivi reali che ritardano l'emissione della tessera. Non correggere solo la visibilita nella lista.

## Oct 29, 2026 - Il socio deve trovare tessera e invio documenti

- Correzione utente: la presenza di un endpoint upload non rende utilizzabile il percorso se nella Documentazione manca il comando di caricamento/invio. Verificare il tragitto completo socio -> documento in verifica -> campanello e profilo Org Admin.
- Nel primo schermo mobile mettere tessera/QR prima di annualita e riepiloghi; nascondere pannelli non pertinenti e riunire stati ripetuti. Preservare sempre artwork e Wallet.
- La navigazione inferiore contiene destinazioni; spostare Esci nel Profilo per evitare logout involontari. Misurare anche l'allineamento fra intestazione sidebar e banner in entrambi i ruoli amministrativi.
- Correzione aggiuntiva utente: le azioni Approva/Rigetta sono riservate ai documenti da verificare. Dopo la decisione mostrare esito e note; il rigetto deve raggiungere il socio sia via email sia nel campanello, con un percorso di reinvio evidente e senza duplicati.
- Applicare la densita dell'elenco Soci anche a Quote e rinnovi: KPI compatti a entrambi i breakpoint, filtri su richiesta e righe utili nel primo schermo. Nessuna modifica alle regole economiche per ottenere un risultato visivo.
- Verificare le pagine contabili sia come densita sia come tema: gradienti bianchi hardcoded possono rendere il testo illeggibile in dark; testare azioni e nomi file completi a320px, non solo overflow della pagina.

## Nov 1, 2026 - Il cambio anno disattiva la tessera, conserva il socio

- Il reset annuale non elimina né anonimizza account, credenziali, documenti o storico. La vecchia tessera mantiene il proprio anno; il nuovo anno si emette con un rinnovo, senza riattivare iscrizioni rigettate.
- L'utente ha confermato il giorno di tolleranza: 2026 valido fino al 1 gennaio 2027 incluso, scaduto dal 2 gennaio ore00:00 Europe/Rome. Eventuali proroghe legacy non possono superare il confine annuale; le temporanee conservano la propria durata.
- Verificare insieme scadenza runtime e manutenzione persistita, recupero dopo fermo, QR storici dopo promozione e metriche SQL. I soci scaduti devono poter accedere per rinnovare da area, admin e wizard con la stessa identita.
- Una nuova domanda pubblica non autorizza a riscrivere un socio esistente: verificare sessione/password o link email monouso, prima di modificare qualunque dato. Ricontrollare l'epoch delle credenziali dopo l'attesa di un lock.
- Prima del rilascio verificare lotti dell'anno nuovo e distinguere rinnovo confermato da tessera effettivamente emessa. Un checkout aperto impedisce un secondo incasso manuale della stessa quota.
- Correzione UI dell'utente: il rinnovo deve essere compatto e curato, senza scroll interno o riepiloghi verticali che spingono la conferma fuori dal primo schermo. Mostrare passaggio d'anno, quota e comando principale insieme anche a320px.
- Correzione dell'utente sul magazzino: l'assenza di stock2027 prima dei nuovi acquisti è prevista, non una mancanza da colmare in anticipo. I lotti2026 restano2026 e si chiudono obbligatoriamente al cambio anno anche con residui; non trasferire o riaprire disponibilità passate. La tolleranza del1gennaio riguarda le tessere già emesse, non nuovo stock dell'anno precedente.

## Nov 5, 2026 — Accesso email, pubblicazione serate e gestione documenti
- Correzione utente: nelle email di accesso soci, il link completo non deve dominare il corpo HTML. Usare un pulsante leggibile e un layout transazionale curato con gerarchia, allineamento e wrapping mobile; conservare il link nel testo semplice e preservare sicurezza/TTL.
- Un form attivo o senza data non è automaticamente un evento da promuovere nell'area socio. Serve una scelta esplicita dell'amministratore con scadenza o permanenza, default legacy nascosto e distinzione fra inviti prenotabili e storico del socio.
- Verificare la vera gestione Documenti del Super Admin, comprese tab/filtri/upload/modali e nomi lunghi: il solo login Super Admin non valida la responsività dell'area documentale autenticata.
- Correzione successiva: non basta eliminare l'overflow in Documenti. Sul telefono la lista deve arrivare presto: niente cinque KPI alti, form di invio sempre aperto e pannelli di configurazione prima dell'archivio. Usare conteggi compatti, operazioni su richiesta e dettaglio contestuale; misurare prima riga e comandi nel primo viewport.
- Le email di rinnovo e modifica contatti rientrano nello stesso standard delle email di accesso: audit di tutti i messaggi transazionali, senza sovrascrivere modelli personalizzati. Il rinnovo si apre dal1gennaio2027Europe/Rome; blocco autorevole sulle nuove richieste/checkout e UI coerente, senza bloccare fulfillment già dovuti.

- 6 novembre 2026: se un pannello nato mobile viene aperto anche da desktop, gli stili di gruppi, chip e footer devono essere condivisi fuori dalle media query. Limitare ai breakpoint solo posizione e adattamenti di layout; verificare apertura reale a 767/768 px, centratura desktop e footer su viewport basso.

- 6 novembre 2026: controllare il posizionamento responsive anche delle ricerche manuali nelle pagine operative (es. Presenze): placement bottom fisso richiede un adattamento desktop esplicito e verifica del margine ereditato da space-y.

## Nov 12, 2026 - Account personale e iscrizioni ai club

- Nei riscontri di una tessera distinguere sempre club, numero e annualita: la conferma del numero di un club non identifica la tessera dell'altro. Controllare anche collisioni nella numerazione condivisa prima di un collegamento amministrativo.
- La mailbox comune non prova che due iscrizioni appartengano alla stessa persona. Collegarle solo con una prova esplicita, mantenendo separati ID socio, documenti, quote e storico.
- Quando un account contiene piu club, distinguere email di accesso ed email di contatto tenant. Una prova spedita a un contatto diverso autorizza soltanto quell'iscrizione e non puo reimpostare la password comune.
- Le preferenze UI non devono introdurre scritture Account dopo aver acquisito lock Member: conservare l'ordine dei lock delle operazioni credenziali e provarlo con una vera richiesta concorrente su PostgreSQL.
- Un asterisco richiesto per distinguere un numero cartaceo duplicato deve corrispondere a un namespace persistito, escluso dallo stock e conservato nello storico e nei QR. Non basta cambiare il testo mostrato o aggirare l'allocatore centrale.
- In una migrazione SQLite che ricostruisce una tabella padre, preservare figli CASCADE, indici espressione e trigger esplicitamente; verificare anche il vero comando Alembic, oltre alla chiamata diretta della funzione migration.
- 15 novembre 2026: quando un lotto anticipa l'annualita, verificare anno e scadenza fino agli output finali (Google Wallet, PDF, area socio, email, conferme pubbliche e dettagli admin), usando una tessera sintetica emessa dal lotto eccezionale. Non basta verificare allocazione o setup; anno di acquisto del lotto e anno della tessera devono restare distinti anche nei fallback e nelle cache.

- 1 dicembre 2026: quando lo stesso badge di marca compare sul web e in email, usare lo stesso disegno ufficiale. Colmare i limiti dei client mail con dimensioni esplicite, immagine inline e un’alternativa leggibile in modo coerente. Verificare il messaggio MIME oltre alla pagina web, anche su mobile e tema scuro.

- 1 dicembre 2026: per una tessera ASSONAM con finitura premium, scegliere un marrone caldo e profondo, oro con contrasto e una dicitura ASSO.N.A.M. in caratteri più ariosi. Controllare tutto l’insieme tipografico, inclusi anno, associazione e numero, nei bozzetti a formato ridotto.


- 1 dicembre 2026: quando una grafica tessera passa in Apple o Google Wallet, verificare gli asset di ogni layout alle dimensioni pubblicate, conservare margini di sicurezza e proporzioni per tutto il marchio, distinguere grafiche ereditate e override, e mantenere i dati e il QR nei campi nativi.


- 1 dicembre 2026: per i link Google Wallet verificare il token che si consegna e la risposta dell’API per l’oggetto. Quando il pass è già registrato, firmare il solo identificativo per restare nel limite di lunghezza raccomandato e usare un link breve verificato.


- 2 dicembre 2026: se il marchio è già nello sfondo di un pass Oro diagonale, verificare sia le immagini del pacchetto sia il pass già salvato. Posizionare la dicitura ASSO.N.A.M. sotto il simbolo. Per rimuovere un logo precedente in Google Wallet, verificare via API che il patch con logo null l’abbia cancellato.


- 2 dicembre 2026: il collaudo ottico dei Wallet deve usare un QR della stessa densità del link di verifica reale. Un QR dimostrativo breve non valuta la leggibilità del formato in produzione. Distinguere la decodifica simulata dal collaudo con il lettore fisico.

- 7 dicembre 2026: nell'edizione Connessioni tenere la dicitura piccola, in grafia naturale e senza fondino. Al centro dell'opera usare la sagoma ufficiale con un bordo in luce e uno in ombra per riprendere il rilievo di Oro diagonale. Verificare l'effetto con l'artwork visibile e sullo schermo piccolo.
- 7 dicembre 2026: una cattura ritagliata della pagina può includere la barra di navigazione fissa. Prima di pubblicare l'anteprima di una tessera, controllare la singola immagine finale e verificarla anche dalla pagina che la serve.
- 8 dicembre 2026: per un elemento che deve essere riconoscibile entrando nella dashboard, controllare la prima schermata reale con il ruolo richiesto. Verificare che su mobile resti spazio anche per la prima metrica e acquisire un'anteprima per quel ruolo.
- 8 dicembre 2026: per la Panoramica Org Admin mettere i numeri e i filtri più usati nella prima schermata. Tenere il testo di supporto breve e usare un dettaglio apribile per le tabelle complete.
- 8 dicembre 2026: mantenere soci attivi e tessere disponibili come indicatori operativi compatti nella Panoramica, insieme ad andamento e classifica.
- 8 dicembre 2026: verificare i CTA pubblici a fine pagina su smartphone, controllando separazione dal piè di pagina, tastiera e movimento ridotto. Se il CTA resta nel contenuto, collaudare la sua visibilità in chiaro e scuro.
- 8 dicembre 2026: per le nuove modali verificare il flusso su telefono compatto, in orizzontale e con testo al 200%. Controllare che titoli e pulsanti vadano a capo e che lo scorrimento resti disponibile.
- 8 dicembre 2026: per la demo pubblica usare il riferimento visivo dell’utente per dare priorità alla schermata, alle barre di avanzamento e a un testo breve. Adattare l’inquadratura in verticale all’interfaccia originale.
- 8 dicembre 2026: nella navbar pubblica usare il simbolo ASSO.N.A.M. da solo nella vista compatta e accanto al nome su desktop. Verificare che il link Home abbia un nome accessibile anche senza testo visibile.
- 8 dicembre 2026: per le immagini apribili dalla demo verificare anche la navigazione con service worker attivo. Un GET diretto può restituire il JPEG mentre una navigazione dello stesso indirizzo riceve l’HTML dell’app.
- 12 dicembre 2026: per la tessera standard 2027 usare il riferimento approvato Connessioni con ASSO.N.A.M. e Turisport Europe. Trattare Oro diagonale come grafica storica e verificare le personalizzazioni prima di assegnare il nuovo standard.
- 13 dicembre 2026: nella mail tessera centrare il badge ufficiale Apple Wallet senza contenitore grafico né istruzioni aggiuntive. Distribuire le illustrazioni festive del riferimento su entrambi i lati e scrivere gli auguri solo nel piè di pagina. Verificare che tessera e QR restino leggibili su mobile.
- 13 dicembre 2026: integrare i decori stagionali nello sfondo della mail, senza colonne che riducano la larghezza della tessera. Provare i template anche senza CSS nel tag `style`, con font ingranditi e un QR reale, perché un’anteprima web responsive non riproduce da sola il rendering dei client email.
- 13 dicembre 2026: nelle comunicazioni, dare spazio a titolo e paragrafi e omettere il testo che ripete l’azione principale vicino agli auguri. Conservare le note operative nelle email di accesso e sicurezza.
- 13 dicembre 2026: nei registri attività mostrare «Tu» solo se la sessione identifica l’autore, spiegare l’operazione in italiano e usare nomi per socio e associazione. Conservare codici e identificativi nei riferimenti tecnici.
- 13 dicembre 2026: per un registro attività responsive usare container query sul componente, non sul viewport: 1 colonna sotto 24rem (320/390), 2 colonne fino a 43rem, 5 colonne oltre (laptop/desktop). La riga di ricerca deve avere input flessibile con `min-width: 0`, header impilato su stretto e `overflow-wrap` su titoli/contesti per evitare overflow con nomi lunghi. Verificare sempre 320, 390, 768, 1280 e 1440 senza overflow orizzontale.
- 13 dicembre 2026: verificare come il client mostra le immagini MIME inline nel riepilogo degli allegati. Per una mail tessera senza file da scaricare, usare immagini HTTPS e mantenere le azioni leggibili anche se il client le blocca.
- 13 dicembre 2026: per Gmail mobile con account esterni, collaudare la mail senza CSS del documento né sfondi. Affiancare agli auguri immagini HTTPS decorative così il tema resta riconoscibile in quel rendering.

- 13 dicembre 2026: prima di sovrascrivere un file con un risultato intermedio, verificare che la lettura sia riuscita. In PowerShell un errore non terminante lascia la variabile vuota e Set-Content pu� creare un file da 0 byte: usare Set-Content solo dopo un controllo del contenuto e ripulire subito i file non tracciati nati per errore.
- 13 dicembre 2026: per un cambio palette usare un token semantico per volta e verificare i contrasti con uno script, non a occhio; emerald/teal usati come stato positivo restano verdi, il verde di marca diventa blu.
- 13 dicembre 2026: confrontare anche il peso della dicitura verticale con il riferimento di Connessioni e usare lo stesso grassetto nel fronte web e nel PNG.
- 13 dicembre 2026: usare un solo account socio per indirizzo di accesso; riusare la password provata in iscrizione e consolidare i duplicati storici dopo conferma esplicita della casella.

- 2026-12-19 · Per questa remediation il titolare ha scelto SHA-256 per gli archivi storici e restore completo del solo set corrente. Non riavviare i restore storici individuali.
