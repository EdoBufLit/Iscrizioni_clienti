"""Frozen Italian help content for new schemas and the Release 4 migration."""
from sqlalchemy import select

# A newline separates steps. Plain text only, with one approved destination.
SECTIONS = [
    ("inizio", "Primi passi e configurazione", [
        ("partenza", "associazione", "Da dove inizio dopo il primo accesso?", "Apri Associazione e controlla in Profilo i recapiti pubblici.\nIn Documenti verifica lo statuto.\nApri Tessere e controlla la disponibilità per l’anno di iscrizione. Prova il QR iscrizione prima di distribuirlo."),
        ("sede", "comunicazioni-assonam", "Dove leggo gli avvisi della sede?", "Apri Comunicazioni ASSONAM e seleziona il messaggio. Qui trovi gli avvisi ricevuti dalla sede, anche se non usi le campagne per i soci."),
        ("moduli", "", "Perché Prenotazioni o Comunicazioni sono bloccate?", "Sono servizi opzionali. Se il menu segnala il blocco, contatta la sede con il nome dell’associazione per controllare l’abilitazione."),
    ]),
    ("soci", "Iscrizione e gestione dei soci", [
        ("iscrizione", "soci", "Come iscrivo un nuovo socio?", "In Soci cerca prima la persona con il filtro Tutti.\nSe manca, scegli Aggiungi socio e compila i dati richiesti.\nApri la scheda creata e controlla pagamento, approvazione e tessera. Per completare un’iscrizione manuale usa Invia invito al socio se disponibile."),
        ("ricerca", "soci", "Perché non trovo un socio?", "Scegli Tutti al posto di Attivi. Azzera filtri e cerca per cognome. Controlla anche Scaduti ed Eliminati prima di creare un’altra iscrizione."),
        ("correggi", "soci", "Come correggo i dati di un socio?", "Apri la scheda in Soci e verifica i Dati anagrafici.\nApri la modifica del profilo, correggi il dato e salva. L’email di contatto dell’iscrizione può essere diversa da quella dell’account personale."),
        ("rigetto", "soci", "Come richiedo un documento più leggibile?", "Apri Da verificare in Soci e controlla i Documenti caricati. Indica al socio cosa correggere quando respingi un file. Se la richiesta non arriva, usa Reinvia richiesta al socio sul documento rigettato."),
        ("invito", "soci", "Come invio di nuovo le credenziali di accesso?", "Controlla l’email nella scheda. Per un socio attivo senza accesso scegli Invia accesso. Se ha già una password, chiedigli di usare il recupero dalla pagina di accesso. Non chiedergli la password."),
    ]),
    ("file", "Importazione ed esportazione", [
        ("csv", "soci", "Come importo i soci da Excel o CSV?", "In Soci apri Importa CSV e scegli Scarica modello CSV.\nCopia i dati nelle colonne previste e salva da Excel in CSV UTF-8, entro 5 MB e 5.000 righe.\nCarica il CSV, verifica l’anteprima e scegli la modalità. Solo anagrafica evita l’assegnazione immediata delle tessere."),
        ("errori", "soci", "Come correggo le righe scartate?", "Usa Scarica errori CSV e controlla le righe indicate. Correggi il file e usa Cambia file. Se hai già importato le righe valide, ripresenta solo quelle scartate."),
        ("export", "soci", "Come esporto un elenco mirato?", "Applica i Filtri in Soci e controlla chi compare.\nUsa Esporta soci filtrati per l’intero risultato oppure seleziona le persone e scegli Esporta selezionati.\nPer un’operazione massiva ritrova il file in Cronologia con Scarica Excel selezionati."),
    ]),
    ("tessere", "Tessere, lotti e rifornimenti", [
        ("stock", "tessere", "Quante tessere posso ancora assegnare?", "In Tessere apri Stato e magazzino. Verifica l’annualità e leggi le residue. Le tessere già utilizzate o riservate non sono disponibili per altre iscrizioni."),
        ("lotto", "tessere", "Come richiedo un nuovo lotto di tessere?", "In Tessere apri la richiesta di rifornimento.\nVerifica anno, quantità e totale. Se compare un blocco, leggi la motivazione.\nUsa Conferma rifornimento una sola volta. Controlla la richiesta in Movimenti e ordini."),
        ("ordine", "tessere", "Come controllo se la richiesta è partita?", "In Movimenti e ordini cerca la richiesta prima di crearne un’altra. Se l’esito è incerto e compare Riprova la stessa richiesta, usa quel pulsante."),
        ("tessera-email", "soci", "Come reinvio la tessera digitale?", "Cerca il socio attivo e controlla l’indirizzo email nella scheda. Premi Invia tessera via email. Se manca l’indirizzo, aggiungilo prima dell’invio."),
    ]),
    ("rinnovi", "Rinnovi e annualità", [
        ("rinnovo", "quote", "Come rinnovo un’iscrizione esistente?", "In Quote e rinnovi scegli Annualità e cerca il socio.\nControlla lo stato e la quota residua. Registra l’eventuale pagamento ricevuto e usa Conferma rinnovo quando disponibile.\nVerifica la nuova tessera nella stessa scheda."),
        ("automatico", "quote", "Come funzionano i rinnovi automatici?", "Il promemoria automatico invita i soci idonei a rinnovare. L’invio non addebita la quota. Verifica in Quote e rinnovi se lo stato è Da rinnovare, Pagamento in corso o Rinnovati."),
        ("attesa", "quote", "Perché un socio ha pagato ma non ha la tessera?", "Controlla l’anno e filtra per Pagati, attesa tessera.\nApri la scheda per verificare l’approvazione. In Tessere controlla le disponibilità per quell’anno.\nSe la quota è già saldata evita un secondo pagamento."),
        ("scaduti", "soci", "Un socio scaduto deve iscriversi da capo?", "Cerca la scheda in Scaduti. Per un rinnovo annuale usa l’iscrizione esistente. Il socio può accedere per rinnovare quando la finestra di rinnovo è aperta."),
    ]),
    ("pagamenti", "Quote, pagamenti e incassi", [
        ("abbinare", "incassi", "Come abbino un bonifico a una quota?", "In Incassi e riconciliazione cerca il riferimento e apri l’incasso.\nScegli Abbina alle quote. Controlla nome, annualità e importo anche se compare un suggerimento.\nConferma gli abbinamenti e verifica il residuo."),
        ("acconto", "incassi", "Come gestisco un acconto o un pagamento per più soci?", "Abbina a ciascuna quota solo la parte versata per quel socio.\nControlla Abbinato e Da abbinare. Un eventuale saldo successivo va associato alla stessa quota dal nuovo incasso."),
        ("online", "quote", "Cosa faccio con un pagamento in corso?", "Cerca la quota e usa Verifica pagamento quando disponibile. In Incassi e riconciliazione usa Aggiorna pagamenti. Prima di inserire un versamento manuale verifica che il pagamento online non sia già riuscito."),
        ("storno", "incassi", "Ho abbinato il socio sbagliato. Come rimedio?", "Apri il dettaglio e verifica l’importo nella riga interessata.\nSe consentito, usa Storna abbinamento e indica il motivo. Ricontrolla il residuo prima di abbinarlo di nuovo. Lo storno contabile non rimborsa il socio."),
    ]),
    ("ricevute", "Ricevute e contabilità", [
        ("ricevuta", "incassi", "Come genero una ricevuta?", "Apri l’incasso e individua l’abbinamento al socio e all’anno corretti.\nControlla se ci sono PDF già generati, poi scegli Genera ricevuta.\nVerifica l’importo attribuito e l’Anteprima. Premi Conferma e genera per archiviare il PDF."),
        ("copia", "incassi", "Come recupero la ricevuta di un acconto?", "Riapri l’incasso originale e usa PDF già generati sulla riga del socio. Puoi anche aprire Documenti generati nella scheda del socio. Scaricare un PDF esistente evita una seconda emissione."),
        ("rettifica", "incassi", "Una rettifica aggiorna il PDF?", "Il PDF definitivo resta invariato. Controlla il movimento corretto, revoca la pubblicazione del vecchio PDF se necessario e verifica con il consulente come documentare la correzione."),
        ("contabile", "contabilita", "Dove trovo i file dell’archivio contabile?", "Apri Movimenti e cerca per titolo, file o descrizione. Applica i filtri per anno, cartella o categoria e scegli Visualizza. Per i PDF personali dei soci usa Modulistica."),
    ]),
    ("documenti", "Modulistica e documenti", [
        ("generare", "modulistica?tab=genera", "Come preparo un documento personale?", "Da Modulistica scegli il modello e Seleziona soci oppure parti da Genera documento nella scheda del socio.\nCompila i campi e verifica l’Anteprima.\nUsa Salva bozza per riprendere il lavoro oppure Conferma e genera per creare il PDF definitivo."),
        ("pubblicare", "modulistica?tab=archivio", "Come condivido un documento con il socio?", "Apri il dettaglio di un PDF individuale definitivo in Archivio e controlla il destinatario.\nSe serve, seleziona Richiedi presa visione. Premi Pubblica nell’area socio.\nUsa Notifica al socio o Invia tramite email. Il link richiede l’accesso con la tessera corretta."),
        ("visione", "modulistica?tab=archivio", "Come verifico chi ha preso visione?", "Apri il documento in Archivio e leggi lo stato in Area socio. Visualizzato e Scaricato sono distinti dalla conferma.\nIn Pubblicazione ed esiti controlla i totali e usa Invia promemoria per chi non ha confermato. La presa visione registra la consultazione."),
        ("massiva", "modulistica?tab=genera", "Come pubblico più PDF in una volta?", "Usa un modello individuale e seleziona più soci. L’anteprima mostra il primo.\nDopo la generazione apri Pubblicazione ed esiti. Verifica i destinatari e scegli se richiedere la presa visione.\nConferma la pubblicazione e controlla l’esito. I PDF collettivi e gli ZIP restano riservati."),
        ("revoca", "modulistica?tab=archivio", "Come ritiro un documento pubblicato?", "Apri il dettaglio in Archivio e scegli Revoca pubblicazione. L’accesso successivo dalla piattaforma viene bloccato. Le copie già scaricate restano sul dispositivo del socio."),
        ("modello", "modulistica?tab=modelli", "Come creo un modello dell’associazione?", "Apri Modelli e scegli Nuovo modello. Componi il documento con i blocchi e le variabili disponibili. Verifica l’anteprima prima di usarlo con dati reali. I facsimili vanno controllati dalla segreteria."),
    ]),
    ("messaggi", "Comunicazioni email e WhatsApp", [
        ("campagna", "comunicazioni?tab=campagne", "Come scrivo a tutti i soci attivi?", "In Campagne prepara il messaggio e scegli Tutti i soci attivi in Destinatari.\nControlla Stima destinatari e l’anteprima. Fai un invio di prova.\nVerifica la programmazione prima dell’invio. La stima può differire dal numero degli iscritti."),
        ("test", "comunicazioni?tab=modelli", "Come provo un’email prima dell’invio?", "Apri il modello, confronta Desktop e Mobile, poi usa Invia email di test con un indirizzo che controlli. Verifica oggetto, testo e collegamenti."),
        ("whatsapp", "comunicazioni?tab=whatsapp", "Dove verifico la connessione WhatsApp?", "In WhatsApp apri Chat e connessione e controlla lo stato prima di modificare i messaggi. Per le risposte automatiche apri Automazioni."),
        ("form", "comunicazioni?tab=moduli", "Quando uso un form pubblico?", "Apri Form pubblici per raccogliere risposte dai partecipanti. Controlla campi, visibilità e stato del form prima di diffondere il link. Per produrre un PDF dai dati di un socio usa Modulistica."),
    ]),
    ("eventi", "Prenotazioni, eventi e presenze", [
        ("prenotazioni", "prenotazioni?section=agenda", "Come configuro le prenotazioni?", "Definisci la serata e gli orari in Serate.\nIn Comunicazioni apri Form pubblici, configura il form di prenotazione e controlla se richiede conferma manuale.\nProva una richiesta e controlla la data in Agenda."),
        ("sale", "prenotazioni?section=rooms", "Come organizzo i tavoli?", "Apri Sale e tavoli, verifica la sala e la capienza dei tavoli. Controlla la disposizione in Mappa sala prima di assegnare le prenotazioni."),
        ("disdetta", "prenotazioni?section=agenda", "Come può disdire il socio?", "Nella sua area il socio apre Prenotazioni, sceglie Annulla prenotazione e poi Conferma disdetta. Controlla lo stato in Agenda. Una nota da sola non annulla la prenotazione."),
        ("presenze", "presenze", "Come registro chi non ha il QR?", "In Presenze usa Cerca socio e cerca per nome o codice fiscale. Verifica la persona prima di registrare l’ingresso. Controlla la giornata in Storico Presenze."),
    ]),
    ("wallet", "QR Code, Apple Wallet e Google Wallet", [
        ("qr", "associazione", "Come condivido il QR per le iscrizioni?", "In Associazione scegli QR iscrizione. Provalo con il telefono e verifica che si apra l’iscrizione al tuo ente prima di esporlo. Per gli ingressi usa il QR personale della tessera."),
        ("google", "associazione", "Come personalizzo Google Wallet?", "In Associazione apri Google Wallet. Scegli colore sfondo, logo e immagine di apertura. Controlla Anteprima Google Wallet e salva le modifiche."),
        ("apple", "associazione", "Dove controllo la tessera per iPhone?", "In Associazione apri Apple Wallet per le impostazioni dedicate. Il socio deve aprire la tessera corretta dalla propria area e usare il pulsante Wallet quando disponibile."),
    ]),
    ("profilo", "Personalizzazione dell’associazione", [
        ("design", "tessere", "Come personalizzo la tessera digitale?", "In Tessere apri Configurazione e design.\nVerifica la leggibilità dei dati nell’anteprima, quindi salva il design. Per le versioni Wallet controlla anche le sezioni dedicate in Associazione."),
        ("statuto", "associazione", "Come aggiorno lo statuto?", "Apri Associazione e seleziona Documenti. In Statuto associativo scegli il PDF aggiornato e salvalo. Verifica il file con Scarica PDF."),
        ("mittente", "associazione", "Quale mittente vedranno i soci?", "In Associazione apri Email. Controlla From name previsto, From email previsto e Reply-To previsto. Se compare un mittente di riserva, verifica Fallback usato."),
    ]),
    ("accesso", "Account, accessi e problemi", [
        ("mfa", "sicurezza", "Come attivo la verifica in due passaggi?", "In Sicurezza apri Verifica in due passaggi. Conferma l’email se richiesto.\nInserisci il codice a 6 cifre e scegli Conferma attivazione.\nConserva i codici di recupero in un luogo sicuro."),
        ("sessioni", "sicurezza", "Ho lasciato l’account aperto su un altro PC. Cosa faccio?", "Apri Sicurezza e sessioni e controlla Sessioni attive. Usa Revoca le altre per mantenere solo la sessione corrente."),
        ("storico", "registro-attivita", "Come verifico un’operazione della segreteria?", "Apri Registro attività e cerca l’operazione nel periodo interessato. Quando chiedi assistenza indica data, ora e schermata. Evita di inviare password, codici o documenti dei soci."),
    ]),
]


def seed(connection, categories, articles):
    existing = set(connection.scalars(select(categories.c.id)))
    present = set(connection.scalars(select(articles.c.id)))
    for position, (key, title, items) in enumerate(SECTIONS):
        if key not in existing:
            connection.execute(categories.insert().values(id=key, title=title, position=position*10, published=True))
        for index, (slug, target, question, answer) in enumerate(items):
            if slug not in present:
                connection.execute(articles.insert().values(
                    id=slug, category_id=key, title=question, body=answer, target=target,
                    position=index*10, published=True, featured=slug in {"iscrizione","ricevuta","pubblicare"},
                ))
