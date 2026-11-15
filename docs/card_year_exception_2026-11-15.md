# Annualità anticipata per associazione — 15 novembre 2026

Nel Setup associazione del Super Admin, la sezione **Annualità tessere** offre due opzioni indipendenti:

- scegliere un lotto e anticipare di un anno soltanto le prossime assegnazioni delle sue tessere ancora disponibili;
- emettere per l'anno successivo i nuovi lotti richiesti dopo l'attivazione, fino al 31 dicembre dell'anno corrente.

Una tessera annuale 2027 emessa con questa eccezione è utilizzabile subito e scade il **01/01/2028**, incluso. La regola sulle nuove richieste non si rinnova automaticamente a Capodanno. Le richieste precedenti ancora in attesa non vengono anticipate retroattivamente.

L'anno di acquisto del lotto rimane nello storico; l'annualità di emissione è separata. Soci, numeri già assegnati, termini annuali esistenti, pagamenti, prenotazioni già avviate e contabilità non sono riscritti. Le residue anticipate rimangono disponibili anche nell'anno di emissione. I rinnovi espliciti conservano l'annualità richiesta. Se sono presenti checkout con tessera già prenotata per l'anno prossimo, il flag del lotto può essere disattivato dopo averli conclusi o riconciliati.

L'API di lettura/modifica delle opzioni è riservata al Super Admin; modifiche sotto lock del dominio di allocazione e con audit. La migrazione additiva `20261115_01_card_year_override` introduce valori nullable senza attivare eccezioni automaticamente.

## Golden Age Club

Lettura preliminare della produzione: Golden Age Club - Speakeasy, associazione 6, richiesta WhatsApp 34 da 300 tessere, lotto 83, intervallo **32.129–32.428**. Nessuna assegnazione o prenotazione del lotto all'inizio del lavoro. Il lotto precedente 80 aveva ancora 34 tessere, che mantengono l'annualità 2026.

L'attivazione reale usa lo stesso servizio applicativo auditato dell'API, in una sola transazione sotto lock. Prima del commit confronta hash completi di soci, termini, acquisti temporanei, pagamenti, richieste, movimenti di magazzino e altri lotti dell'associazione, oltre alle opzioni delle altre associazioni. Una nuova transazione READ ONLY verifica la persistenza delle due impostazioni.

## Verifica

Collaudo sintetico locale del setup su build reale a 390/1440 px, tema chiaro/scuro: due flag indipendenti, persistenza dopo riapertura, 297 residue su 300 con tre tessere già assegnate, nessun overflow orizzontale o errore JavaScript. Screenshot e report privati in `output/card-year-20261115`.

PostgreSQL 16 isolato: migrazione upgrade/downgrade/upgrade, dati esistenti preservati, nessuna attivazione automatica, esclusione di assegnate e prenotate, prima emissione anticipata immediatamente attiva, scadenza 01/01/2028, validità persistente dopo disattivazione del flag, scadenza della regola a fine anno, serializzazione fra impostazioni e assegnazione concorrenti, disponibilità del magazzino a gennaio. Collaudo solo con identità sintetiche; container temporanei rimossi e volumi persistenti invariati.

Esiti definitivi di suite, rilascio e attivazione riportati nella review di `tasks/todo.md`.

Suite definitive: backend **1365 passati, 14 saltati**; frontend **590 passati**. TypeScript e build produzione Vite/PWA riusciti, 27 controlli PostgreSQL e 6 scenari browser riusciti. Review indipendente senza rilievi bloccanti.

## Rilascio e attivazione verificati

Commit applicativo `07b06ee25e5e4e4d8fe234ca899771f411851a8e` su Main, [pipeline completata con successo](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/43736211974), incluso canary. Trenta controlli HTTPS/asset, schema aggiornato e sette servizi principali healthy senza restart/OOM; disco al 50%, inode al 12%, due volumi persistenti.

Il 15/11/2026 alle 17:38 Europe/Rome attivate entrambe le opzioni soltanto per Golden Age e sul lotto 83: **300 tessere disponibili, zero già assegnate o prenotate**, emissione 2027 e scadenza 01/01/2028. Il lotto precedente conserva 34 residue 2026. La lettura finale conferma che nessun'altra associazione o lotto ha l'eccezione attiva.

Confronto completo prima/dopo nella transazione: invariati 3867 soci, 3867 termini annuali, 16 richieste, quattro movimenti di magazzino e 14 altri lotti; invariati anche pagamenti, acquisti temporanei e opzioni degli altri tenant. Audit unico e verifica successiva READ ONLY. Nessun messaggio inviato o test di emissione su soci reali. Server QA locale fermato.

## Coerenza di tutte le visualizzazioni

Verifica aggiuntiva richiesta dall'utente: una nuova tessera emessa per il 2027 da un lotto acquistato nel 2026 mantiene **2027** in Google Wallet, PDF fronte/retro, PNG, area socio, elenco tessere, email e dettagli amministrativi. Dove viene mostrata, la scadenza è **01/01/2028**. I renderer backend usano l'anno persistito della tessera o lo snapshot firmato; non ricavano l'anno dal lotto o dal calendario corrente. Le tessere storiche restano riferite alla propria annualità.

Corrette due differenze di visualizzazione nel frontend: il riepilogo ora legge anche la scadenza dentro il blocco dati della tessera; Golden Age e tessere generiche usano lo stesso formatter italiano in Europe/Rome, evitando variazioni dovute al fuso del dispositivo e interpretazioni locali dei timestamp senza timezone.

Google Wallet: test di nuova allocazione 2027, Save, creazione e aggiornamento, QR, intervallo di validità e sync da cache precedente 2026, incluso spegnimento successivo del flag. Verificato il payload inviato a un provider simulato; nessun pass creato o aggiornato su Google per il collaudo.

Verifica finale locale: **1370 test backend passati e 14 saltati, 601 frontend passati**, TypeScript e build produzione riusciti. Cinque scenari browser a 390/1440 px, chiaro/scuro e fusi Europe/Rome, America/Los_Angeles e Pacific/Kiritimati; casi con data senza ora e timestamp senza fuso. PDF Golden Age sintetico scaricato dall'endpoint reale, testo controllato e fronte/retro renderizzati con Poppler e ispezionati. Controllo parallelo della tessera precedente 2026, conservata. Evidenze private in `output/card-year-surfaces-20261115`.

Correzioni pubblicate nel commit `f29954f04b6b8217df5e2b4fa03f0cc8432b82a4`, [pipeline con build, deploy e canary riusciti](https://github.com/EdoBufLit/Iscrizioni_clienti/actions/runs/43738039371). Quarantotto controlli HTTPS/asset con hash identici alla build verificata; sette servizi principali healthy senza restart/OOM. Schema invariato, disco 51%, inode 13%, due volumi persistenti e zero cache build.

La verifica in produzione READ ONLY conferma le opzioni Golden Age originali: unica associazione con eccezione attiva, unico lotto anticipato 83, timestamp di attivazione invariato e un solo audit impostazioni. Nessun socio reale modificato né tessera sintetica emessa in produzione. Oggetto email e asset grafici Wallet reali controllati: nessun anno 2026 fisso. Server locale di collaudo fermato.
