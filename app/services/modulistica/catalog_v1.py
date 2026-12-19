"""Frozen initial catalogue used by migration 20261219_02 and local bootstrap."""

from datetime import UTC, datetime

MEMBERS = "Soci e tesseramento"
BOARD = "Assemblee e consiglio direttivo"
ADMIN = "Amministrazione"
NAME = "{{socio.nome_completo}}"
ORG = "{{associazione.denominazione}}"
PAY = "Importo {{pagamento.importo}} · {{pagamento.data}} · {{pagamento.metodo}}"


def facsimile(
    category, title, text, *fields, subject="member", signature="Firma", extra=()
):
    blocks = [{"kind": "title", "text": title}]
    if text:
        blocks.append({"kind": "paragraph", "text": text})
    if subject == "group":
        blocks.append(
            {
                "kind": "members",
                "columns": ["progressivo", "nome_completo", "numero_tessera"],
            }
        )
    blocks.extend(extra)
    blocks.append(
        {"kind": "paragraph", "text": "{{documento.luogo}}  {{documento.data}}"}
    )
    if signature:
        blocks.append({"kind": "signature", "text": signature, "align": "right"})
    return {
        "name": title,
        "category": category,
        "subject": subject,
        "description": "Facsimile da verificare e adattare allo statuto e alle esigenze dell’associazione.",
        "fields": [
            {
                "key": f,
                "label": f.replace("_", " ").capitalize(),
                "required": True,
                "type": "date" if f.startswith("data_") else "text",
            }
            for f in fields
        ],
        "blocks": blocks,
    }


def catalogue():
    yield facsimile(
        MEMBERS,
        "Domanda di ammissione a socio",
        f"Io, {NAME}, nato/a a {{{{socio.luogo_nascita}}}} il {{{{socio.data_nascita}}}}, chiedo di essere ammesso/a a {ORG}.\nRecapito: {{{{socio.email}}}}.",
    )
    yield facsimile(
        MEMBERS,
        "Attestazione di iscrizione",
        f"{ORG} attesta che {NAME} risulta iscritto/a in data {{{{socio.data_iscrizione}}}}.\nTessera n. {{{{socio.numero_tessera}}}}.",
        signature="Per l’associazione",
    )
    yield facsimile(
        MEMBERS,
        "Richiesta di rinnovo associativo",
        f"Io, {NAME}, chiedo il rinnovo dell’iscrizione per l’anno {{{{campo.anno_rinnovo}}}}.",
        "anno_rinnovo",
    )
    yield facsimile(
        MEMBERS,
        "Dichiarazione di recesso",
        f"Io, {NAME}, comunico a {ORG} la mia volontà di recedere dall’associazione.\nDecorrenza richiesta: {{{{campo.data_recesso}}}}.",
        "data_recesso",
    )
    yield facsimile(
        MEMBERS,
        "Attestazione di appartenenza all’associazione",
        f"{ORG} attesta l’appartenenza di {NAME} all’associazione.\nFinalità del rilascio: {{{{campo.finalita}}}}.",
        "finalita",
        signature="Per l’associazione",
    )
    yield facsimile(
        MEMBERS,
        "Richiesta di aggiornamento dei dati anagrafici",
        f"Io, {NAME}, richiedo l’aggiornamento dei seguenti dati personali.\n{{{{campo.nuovi_dati}}}}",
        "nuovi_dati",
    )
    yield facsimile(
        MEMBERS,
        "Autorizzazione genitoriale per soci minorenni",
        "{{campo.genitore}}, in qualità di {{campo.qualifica}} di {{socio.nome_completo}}, autorizza la partecipazione alle seguenti attività.\n{{campo.attivita_e_condizioni}}",
        "genitore",
        "qualifica",
        "attivita_e_condizioni",
        signature="Firma del genitore o tutore",
    )
    yield facsimile(
        MEMBERS,
        "Liberatoria per l’utilizzo di immagini e fotografie",
        "Interessato/a: {{socio.nome_completo}}\nImmagini e finalità: {{campo.immagini_e_finalita}}\nCanali e durata: {{campo.canali_e_durata}}\nCondizioni e modalità di revoca: {{campo.condizioni}}\nScelta:  □ autorizzo    □ non autorizzo",
        "immagini_e_finalita",
        "canali_e_durata",
        "condizioni",
    )
    for kind in ("ordinaria", "straordinaria"):
        yield facsimile(
            BOARD,
            "Convocazione assemblea " + kind,
            "I soci sono convocati per il giorno {{campo.data_assemblea}} alle ore {{campo.ora}} presso {{campo.sede}}.\nOrdine del giorno\n{{campo.ordine_del_giorno}}",
            "data_assemblea",
            "ora",
            "sede",
            "ordine_del_giorno",
            subject="org",
            signature="Per il consiglio direttivo",
        )
    yield facsimile(
        BOARD,
        "Delega per partecipazione all’assemblea",
        "Io, {{socio.nome_completo}}, delego {{campo.delegato}} a rappresentarmi all’assemblea del {{campo.data_assemblea}}.\nIndicazioni: {{campo.indicazioni}}",
        "delegato",
        "data_assemblea",
        "indicazioni",
    )
    for kind in (
        "di assemblea ordinaria",
        "di assemblea straordinaria",
        "del consiglio direttivo",
    ):
        yield facsimile(
            BOARD,
            "Verbale " + kind,
            "Riunione del {{campo.data_riunione}} presso {{campo.sede}}.\nPresidenza e segreteria: {{campo.presidenza_e_segreteria}}\nPresenti: {{campo.presenti}}\nOrdine del giorno\n{{campo.ordine_del_giorno}}\nDiscussione, voti e deliberazioni\n{{campo.esito}}\nChiusura: {{campo.chiusura}}",
            "data_riunione",
            "sede",
            "presidenza_e_segreteria",
            "presenti",
            "ordine_del_giorno",
            "esito",
            "chiusura",
            subject="org",
            signature="Presidente",
            extra=[{"kind": "signature", "text": "Segretario/a"}],
        )
    yield facsimile(
        BOARD,
        "Verbale di ammissione nuovi soci",
        "Seduta del {{campo.data_seduta}}.\nOrgano deliberante e presenti: {{campo.presenti}}\nEsame delle domande e deliberazione: {{campo.deliberazione}}\nElenco dei nominativi interessati",
        "data_seduta",
        "presenti",
        "deliberazione",
        subject="group",
        signature="Presidente della seduta",
    )
    attendance = facsimile(
        BOARD,
        "Foglio presenze assemblea",
        "Assemblea del {{campo.data_assemblea}} presso {{campo.sede}}",
        "data_assemblea",
        "sede",
        subject="group",
        signature=None,
    )
    attendance["blocks"][2]["columns"].append("firma")
    yield attendance
    yield facsimile(
        BOARD,
        "Verbale di elezione delle cariche associative",
        "Seduta del {{campo.data_seduta}}.\nPresenti: {{campo.presenti}}\nCariche e candidature: {{campo.candidature}}\nVotazione e risultati: {{campo.risultati}}\nAccettazioni e decorrenza: {{campo.decorrenza}}",
        "data_seduta",
        "presenti",
        "candidature",
        "risultati",
        "decorrenza",
        subject="org",
        signature="Presidente della seduta",
    )
    yield facsimile(
        ADMIN,
        "Attestazione di pagamento della quota associativa",
        "Per {{socio.nome_completo}} risulta registrato il seguente pagamento per l’anno {{quota.anno}}.\n"
        + PAY,
        signature="Per l’associazione",
    )
    yield facsimile(
        ADMIN,
        "Ricevuta di pagamento",
        "Socio: {{socio.nome_completo}}\n" + PAY + "\nCausale: {{pagamento.causale}}",
        signature="Per l’associazione",
        extra=[
            {
                "kind": "paragraph",
                "text": "Riferimento incasso: {{pagamento.numero_ricevuta}}",
                "condition": "pagamento.numero_ricevuta",
            }
        ],
    )
    for kind in ("Richiesta", "Dichiarazione"):
        lead = (
            "chiedo il rimborso"
            if kind == "Richiesta"
            else "dichiaro di aver ricevuto il rimborso"
        )
        yield facsimile(
            ADMIN,
            kind + " di rimborso spese",
            "Io, {{socio.nome_completo}}, "
            + lead
            + " delle spese per {{campo.attivita}}.\nDettaglio e giustificativi: {{campo.dettaglio}}\nTotale in euro: {{campo.importo}}",
            "attivita",
            "dettaglio",
            "importo",
        )
    yield facsimile(
        ADMIN,
        "Informativa privacy personalizzabile",
        "Titolare e contatti\n{{campo.titolare}}\nDati, finalità e basi del trattamento\n{{campo.trattamento}}\nDestinatari e trasferimenti\n{{campo.destinatari}}\nTempi e criteri di conservazione\n{{campo.conservazione}}\nDiritti e modalità di esercizio\n{{campo.diritti}}",
        "titolare",
        "trattamento",
        "destinatari",
        "conservazione",
        "diritti",
        subject="org",
        signature=None,
    )
    yield facsimile(
        ADMIN,
        "Modello di dichiarazione generica",
        "Io, {{campo.dichiarante}}, dichiaro quanto segue.\n{{campo.dichiarazione}}",
        "dichiarante",
        "dichiarazione",
        subject="other",
    )
    letter = facsimile(
        ADMIN,
        "Carta intestata dell’associazione",
        "Alla cortese attenzione di {{campo.destinatario}}\nOggetto: {{documento.oggetto}}\n\n{{campo.testo}}",
        "destinatario",
        "testo",
        subject="org",
        signature="Per l’associazione",
    )
    letter["blocks"].pop(0)
    yield letter


def seed(connection, templates, versions):
    now = datetime.now(UTC).replace(tzinfo=None)
    for spec in catalogue():
        key = connection.execute(
            templates.insert().values(revision=1, available=True)
        ).inserted_primary_key[0]
        connection.execute(
            versions.insert().values(
                template_id=key, revision=1, spec=spec, created_at=now
            )
        )
