# Modulistica V1–V4

## Analisi e scelte
- [x] Verificati Main, AGENTS, handoff, script di test e PostgreSQL locale. docs/ARCHITECTURE.md assente, da creare.
- [x] Ricognizione di Organization, Member, AnnualMembershipTerm, MembershipPayment, AccountingReceipt e relative allocazioni. Nessuna classificazione associativa sul modello Organization. Incassi in sola lettura. Logo locale da upload esistente.
- [x] Sessioni Org e Super distinte, registro audit e storage privato con outbox di eliminazione. Router aggiuntivi indipendenti dalle composizioni Fase 5.
- [x] UI di riferimento Incassi, scheda socio, primitive Org Admin e navigazione mobile. Editor a blocchi caricato su richiesta, senza GrapesJS/MJML. PDF.js condiviso. Client apiFetch e invalidazione limitata al modulo.

## Incrementi e criteri di verifica
1. [x] Schema additivo Alembic, catalogo di 24 facsimili, revisioni immutabili, variabili esplicite, validazione strutturata senza HTML.
2. [x] V1. Autocompilazione su sessione, anteprima e PDF ReportLab A4, controlli su dati, immagini, firme e paginazione.
3. [x] V2. Gestione modelli, editor visuale, anteprima sintetica, preferiti e ripristino in nuova versione.
4. [x] V3. Selezione filtrata, documenti collettivi e individuali, coda persistente a lotti limitati, retry, ZIP e PDF unico.
5. [x] V4. Bozze, archivio paginato, download protetti e collegamenti alla scheda socio.
6. [x] Catalogo Super Admin separato e integrazione navigazione.
7. [x] Test mirati, concorrenza e isolamento PostgreSQL, misure PDF e storage, Playwright su dieci viewport con dati sintetici e revisione visiva.
8. [x] Regressione completa, typecheck e build, guida architetturale, report con limiti, rilascio e rollback.

Nessun intervento in produzione. Conservare le modifiche locali preesistenti. Non introdurre servizi esterni, invii o firme.

Avanzamento della parte server V2–V4. Router e servizi integrati, migrazione su stock_tests, 24 PDF sintetici riaperti, test di concorrenza PostgreSQL superati in entrambi i domini di numerazione. UI e integrazione completate. Prima validazione completa superata. Playwright ha verificato 7 viste su 10 risoluzioni.

Consolidamento concluso. Recupero delle bozze massive, esclusione degli storni, filtri sulle categorie storiche e adattamento dell’editor verificati. Test completi superati con 1.629 backend, 59 PostgreSQL e 755 frontend. Build e smoke finali superati dopo la correzione del pulsante a 360 px. Misure, screenshot, limiti e rilascio nel [rapporto](MODULISTICA_IMPLEMENTATION_REPORT.md).
