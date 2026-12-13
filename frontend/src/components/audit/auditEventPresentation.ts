import type { AuditEvent } from "../../lib/api";

export const auditOutcomeLabels: Record<AuditEvent["outcome"], string> = {
  success: "Riuscita",
  failure: "Fallita",
  blocked: "Bloccata",
  warning: "Attenzione",
};

const actionLabels: Record<string, string> = {
  "accounting.adjusted": "Ricevuta rettificata",
  "accounting.allocated": "Ricevuta abbinata al pagamento",
  "accounting.allocation_reversed": "Abbinamento della ricevuta annullato",
  "accounting.created": "Ricevuta registrata",
  "accounting.legacy_imported": "Ricevuta storica importata",
  "accounting.voided": "Ricevuta annullata",
  "affiliation.access_activated": "Accesso dell’affiliata attivato",
  "affiliation.approved": "Richiesta di affiliazione approvata",
  "affiliation.draft_deleted": "Bozza di affiliazione eliminata",
  "affiliation.rejected": "Richiesta di affiliazione respinta",
  annual_cards_deactivated: "Tessere annuali disattivate",
  "attendance_station.created": "Postazione presenze creata",
  "attendance_station.paired": "Postazione presenze collegata",
  "attendance_station.pairing_rotated": "Codice della postazione presenze rigenerato",
  "attendance_station.revoked": "Postazione presenze revocata",
  "booking.customer_phone_updated": "Telefono della prenotazione aggiornato",
  "booking.rejected_without_message": "Prenotazione rifiutata senza inviare un messaggio",
  "card.assigned": "Tessera assegnata",
  "card.batch_added": "Lotto tessere caricato",
  "card.stock_increased": "Disponibilità tessere aumentata",
  card_lots_closed_for_new_year: "Lotti dell’anno precedente chiusi",
  "form_submission.reviewed": "Risposta al modulo verificata",
  integration_ingest_member: "Iscrizione ricevuta da Pienissimo",
  integration_issue_member: "Richiesta di tesseramento tramite integrazione",
  integration_key_created: "Chiave di integrazione creata",
  integration_key_disabled: "Chiave di integrazione disabilitata",
  integration_key_rotated: "Chiave di integrazione sostituita",
  "join.completed": "Iscrizione completata",
  "join.submitted": "Iscrizione inviata",
  low_cards_alert_job_run: "Verifica disponibilità tessere eseguita",
  "member.access_sent": "Accesso del socio inviato",
  "member.attendance_check_in": "Presenza del socio registrata",
  "member.attendance_station_check_in": "Presenza registrata dalla postazione",
  "member.card_email.manual": "Invio della tessera via email richiesto",
  "member.card_linked": "Tessera collegata al socio",
  "member.card_selected": "Tessera selezionata dal socio",
  "member.contact_change_confirmed": "Modifica dei contatti del socio confermata",
  "member.contact_change_requested": "Richiesta di modifica dei contatti del socio",
  "member.create_with_docs": "Socio creato con documenti",
  "member.decision": "Esito dell’iscrizione registrato",
  "member.delete": "Socio eliminato",
  "member.document.correction_requested": "Correzione del documento del socio richiesta",
  "member.document.resubmit": "Documento del socio sostituito",
  "member.document.resubmit_limited_session": "Documento corretto dal socio tramite link",
  "member.document.upload": "Documento del socio caricato",
  "member.email_change_authorized": "Modifica dell’email del socio autorizzata",
  "member.import_committed": "Importazione soci completata",
  "member.import_previewed": "Anteprima dell’importazione soci generata",
  "member.import_rolled_back": "Importazione soci annullata",
  "member.magic_link_requested": "Link di accesso del socio richiesto",
  "member.manual_create": "Socio aggiunto manualmente",
  "member.membership_type.correct": "Tipo di tessera del socio corretto",
  "member.onboarding_completed": "Attivazione del socio completata",
  "member.onboarding_invitation_queued": "Invito di attivazione del socio in coda",
  "member.paper_card_imported": "Tessera cartacea importata",
  "member.payment.manual": "Pagamento del socio registrato manualmente",
  "member.payment.membership_manual": "Pagamento della quota associativa registrato",
  "member.signup.blocked_duplicate": "Iscrizione duplicata bloccata",
  "member.update": "Dati del socio aggiornati",
  "member.verified": "Accesso del socio verificato",
  "member_bulk.executed": "Operazione sui soci avviata",
  "member_bulk.export_downloaded": "Elenco dell’operazione sui soci esportato",
  "member_bulk.previewed": "Anteprima dell’operazione sui soci generata",
  "member_bulk.retry_requested": "Nuovo tentativo richiesto per l’operazione sui soci",
  "member_doc.review": "Documento del socio verificato",
  "membership.renewal_checkout_created": "Pagamento del rinnovo avviato",
  "membership.renewal_confirmed": "Rinnovo associativo confermato",
  "membership.renewal_manual_payment": "Pagamento manuale del rinnovo registrato",
  "membership.renewal_reminders_sent": "Promemoria di rinnovo richiesti",
  "membership.renewal_requested": "Rinnovo associativo richiesto",
  "membership_payment.checkout_created": "Pagamento associativo avviato",
  "membership_payment.sumup_webhook": "Notifica di pagamento ricevuta da SumUp",
  "org.card_assets.upload": "Grafica della tessera caricata",
  "org.cards.batch_added": "Lotto di tessere aggiunto",
  "org.cards.batch_auto_create_blocked": "Creazione automatica del lotto bloccata",
  "org.cards.batch_auto_created": "Lotto di tessere creato automaticamente",
  "org.cards.batch_created_from_registry": "Lotto di tessere assegnato dal registro",
  "org.cards.batch_deleted": "Lotto di tessere eliminato",
  "org.cards.batch_updated": "Lotto di tessere aggiornato",
  "org.cards.range_set": "Intervallo di numerazione impostato",
  "org.cards.replenishment_requested": "Rifornimento tessere richiesto",
  "org.cards.year_settings_updated": "Regole dell’anno di tesseramento aggiornate",
  "org.communications_settings.update": "Preferenze di comunicazione aggiornate",
  "org.create": "Associazione creata",
  "org.logo.upload": "Logo dell’associazione caricato",
  "org.membership_payment_settings.updated": "Impostazioni dei pagamenti associativi aggiornate",
  "org.membership_settings.update": "Impostazioni delle iscrizioni aggiornate",
  "org.numbering_scope.updated": "Numerazione dell’associazione aggiornata",
  "org.statute.upload": "Statuto dell’associazione caricato",
  "org.sumup_api_key.deleted": "Chiave SumUp rimossa",
  "org.sumup_api_key.saved": "Chiave SumUp configurata",
  "org.update": "Dati dell’associazione aggiornati",
  "org.wallet_assets.upload": "Grafica Wallet dell’associazione caricata",
  "org.whatsapp_provider_settings.updated": "Configurazione WhatsApp aggiornata",
  "org_admin.magic_link_requested": "Link di accesso dell’amministratore richiesto",
  "org_admin.mfa_challenge_issued": "Verifica a due fattori richiesta",
  "org_admin.mfa_enabled": "Verifica a due fattori attivata",
  "org_admin.mfa_login_blocked": "Accesso a due fattori bloccato",
  "org_admin.mfa_login_completed": "Accesso a due fattori completato",
  "org_admin.mfa_recovery_codes_regenerated": "Codici di recupero rigenerati",
  "org_admin.mfa_setup_email_code_requested": "Codice per l’attivazione della verifica richiesto",
  "org_admin.mfa_setup_email_verified": "Email di attivazione della verifica confermata",
  "org_admin.other_sessions_revoked": "Altre sessioni dell’amministratore revocate",
  "org_admin.session_revoked": "Sessione dell’amministratore revocata",
  "org_admin.verified": "Accesso dell’amministratore verificato",
  "org_shared_document.create": "Documento condiviso con le associazioni",
  "organization.archive": "Associazione archiviata",
  "organization.purge": "Associazione eliminata definitivamente",
  "referral.invite_created": "Invito all’affiliazione creato",
  "referral.rewarded": "Premio per l’invito assegnato",
  security_event: "Controllo di sicurezza del servizio collegato",
  "super_admin.cards.replenishment_accounting_updated": "Contabilità del rifornimento tessere aggiornata",
  "super_admin.cards.replenishment_allocation_retried": "Assegnazione delle tessere tentata di nuovo",
  "super_admin.login": "Accesso del super amministratore",
  "super_admin.login_failed": "Accesso del super amministratore fallito",
  "super_admin.mfa_enabled": "Verifica a due fattori del super amministratore attivata",
  "super_admin.org_admin_created": "Amministratore dell’associazione creato",
  "super_admin.org_admin_deleted": "Amministratore dell’associazione rimosso",
  "super_admin.org_admin_mfa_reset": "Verifica a due fattori dell’amministratore azzerata",
  "super_admin.org_admin_restored": "Amministratore dell’associazione ripristinato",
  "super_admin.org_admin_restored_on_create": "Amministratore esistente riattivato",
  "temporary_membership.cancelled": "Iscrizione temporanea annullata",
  "temporary_membership.manual_payment": "Pagamento dell’iscrizione temporanea registrato",
  "temporary_membership.requested": "Iscrizione temporanea richiesta",
};

export const auditCategories: Record<string, string> = {
  authentication: "Accessi",
  security: "Sicurezza",
  affiliation: "Affiliazioni",
  org: "Gestione associazioni",
  organization: "Archiviazione delle associazioni",
  member: "Soci",
  member_doc: "Verifica documenti dei soci",
  member_bulk: "Operazioni su più soci",
  cards: "Rifornimento tessere",
  membership: "Iscrizioni e rinnovi",
  membership_payment: "Pagamenti associativi",
  temporary_membership: "Iscrizioni temporanee",
  org_shared_document: "Documenti condivisi",
  accounting: "Contabilità",
  attendance_station: "Postazioni presenze",
  form_submission: "Risposte ai moduli",
  booking: "Prenotazioni",
  referral: "Inviti",
  integration: "Integrazioni",
  org_admin: "Amministratori delle associazioni",
  super_admin: "Super amministratori",
};

const legacyCategories: Record<string, string> = {
  auth: "Accessi",
  card: "Tessere",
  document: "Documenti",
  payment: "Pagamenti",
  join: "Iscrizioni",
  annual_cards_deactivated: "Tessere",
  card_lots_closed_for_new_year: "Lotti tessere",
  integration_ingest_member: "Integrazioni",
  integration_issue_member: "Integrazioni",
  integration_key_created: "Integrazioni",
  integration_key_disabled: "Integrazioni",
  integration_key_rotated: "Integrazioni",
  low_cards_alert_job_run: "Disponibilità tessere",
  security_event: "Sicurezza",
};

const entityLabels: Record<string, string> = {
  accounting_receipt: "Ricevuta",
  admin_user: "Amministratore",
  affiliation_application: "Richiesta di affiliazione",
  annual_membership_term: "Iscrizione annuale",
  association: "Associazione",
  attendance_station: "Postazione presenze",
  booking: "Prenotazione",
  card: "Tessera",
  card_batch: "Lotto di tessere",
  form_submission: "Risposta al modulo",
  integration_api_key: "Chiave di integrazione",
  member: "Socio",
  member_bulk_run: "Operazione sui soci",
  member_contact_change: "Modifica contatti",
  member_document: "Documento del socio",
  member_import_batch: "Importazione soci",
  member_payment: "Pagamento del socio",
  membership_payment: "Pagamento associativo",
  org_admin_session: "Sessione amministrativa",
  organization: "Associazione",
  organization_shared_document: "Documento condiviso",
  recharge_request: "Richiesta di rifornimento",
  referral: "Invito",
  temporary_membership_purchase: "Iscrizione temporanea",
};

const actorLabels: Record<string, string> = {
  admin: "Amministratore",
  attendance_station: "Postazione presenze",
  integration: "Servizio collegato",
  member: "Socio",
  member_current_email_verification: "Socio in verifica email",
  member_document_correction: "Socio che corregge il documento",
  member_email_verification: "Socio in verifica email",
  member_onboarding: "Socio in attivazione",
  operator: "Operatore",
  org_admin: "Amministratore dell’associazione",
  super_admin: "Super amministratore",
  system: "Sistema",
};

const numberFacts: Record<string, string> = {
  membership_year: "Anno associativo",
  requested_year: "Anno richiesto",
  card_year: "Anno tessera",
  count: "Elementi",
  requested_cards: "Tessere richieste",
  deactivated_count: "Tessere disattivate",
  revoked_count: "Sessioni revocate",
  revoked_sessions: "Sessioni revocate",
  requested_count: "Richieste",
  queued_count: "Invii in coda",
  imported_rows: "Soci importati",
  removed_rows: "Righe rimosse",
  attempts: "Tentativi",
};

const actionTitles = Object.entries(actionLabels);
export const auditActionSuggestions = [...new Set(Object.values(actionLabels))].sort((a, b) => a.localeCompare(b, "it"));

export function auditSearch(term: string) {
  const search = term.trim();
  if (!search) return {};
  const matches = actionTitles.filter(([, label]) => label.localeCompare(search, "it", { sensitivity: "base" }) === 0);
  return matches.length === 1 ? { action: matches[0][0] } : { q: search };
}

const eventTimeFormatter = new Intl.DateTimeFormat("it-IT", {
  day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit", timeZone: "Europe/Rome",
});

const pienissimoTitles = new Map([
  ["already_issued", "Tessera già emessa per un’iscrizione da Pienissimo"],
  ["inactive", "Collegamento Pienissimo non attivo"],
  ["rate_limited", "Limite di richieste da Pienissimo raggiunto"],
  ["deleted_blocked", "Iscrizione da Pienissimo bloccata per un socio rimosso"],
  ["card_range_exhausted", "Tessere esaurite per un’iscrizione da Pienissimo"],
  ["conflict", "Dati dell’iscrizione da Pienissimo in conflitto"],
]);

function describeOperation(event: AuditEvent, category: string) {
  const { action, metadata } = event;
  const defaultTitle = actionLabels[action] ?? (category === "Altre attività" ? "Attività registrata" : `Attività · ${category}`);
  const result = metadata?.outcome;
  if (action === "integration_ingest_member" && typeof result === "string") {
    const title = pienissimoTitles.get(result);
    if (title) return { title, legacyBlock: result !== "already_issued" };
  }
  if (action === "integration_issue_member" && result === "reissued") {
    return { title: "Nuova tessera emessa tramite integrazione", legacyBlock: false };
  }
  if (action === "security_event" && metadata?.event_type === "integration_org_mismatch") {
    return { title: "Richiesta dell’integrazione bloccata per l’associazione", legacyBlock: true };
  }
  if (action === "member_doc.review") {
    if (metadata?.status === "approved") return { title: "Documento del socio approvato", legacyBlock: false };
    if (metadata?.status === "rejected") return { title: "Documento del socio respinto", legacyBlock: false };
  }
  if (action === "member.decision") {
    if (metadata?.decision === "approve") return { title: "Iscrizione del socio approvata", legacyBlock: false };
    if (metadata?.decision === "reject") return { title: "Iscrizione del socio respinta", legacyBlock: false };
  }
  return { title: defaultTitle, legacyBlock: false };
}

export function presentAuditEvent(event: AuditEvent) {
  // The backend stores audit timestamps in UTC, including legacy values without an offset.
  const dateTime = event.created_at && (/(?:Z|[+-]\d\d:\d\d)$/i.test(event.created_at) ? event.created_at : `${event.created_at}Z`);
  const date = dateTime ? new Date(dateTime) : undefined;
  const category = auditCategories[event.category] ?? legacyCategories[event.category] ?? "Altre attività";
  const operation = describeOperation(event, category);
  const member = event.member?.name?.trim() || (event.entity.type === "member" ? event.entity.name?.trim() : undefined);
  const organization = event.organization?.name?.trim();
  const actorMemberName = event.actor.member_name?.trim();
  const actorRole = event.action === "integration_ingest_member" ? "Pienissimo" : (
    event.actor.role ? actorLabels[event.actor.role] ?? "Utente" : undefined
  );
  const actor = event.actor.is_self ? "Tu" : (
    actorMemberName && event.actor.member_id !== event.member?.id ? actorMemberName : actorRole
  );
  const entityType = event.entity.type ? entityLabels[event.entity.type] : undefined;
  const entityName = event.entity.name?.trim();
  const isOrganization = event.entity.type === "organization" || event.entity.type === "association";
  const namedEntity = entityName && event.entity.type !== "member" && !(isOrganization && entityName === organization)
    ? { label: entityType ?? "Oggetto", value: entityName }
    : undefined;
  const facts = Object.entries(numberFacts).flatMap(([key, label]) => {
    const value = event.metadata?.[key];
    return typeof value === "number" && Number.isSafeInteger(value) && value >= 0 ? [{ key, label, value }] : [];
  });
  return {
    title: operation.title,
    showOutcome: !(operation.legacyBlock && event.outcome === "success"),
    category,
    dateTime: dateTime || undefined,
    dateLabel: date && !Number.isNaN(date.getTime()) ? eventTimeFormatter.format(date) : "Data non disponibile",
    actor,
    organization: organization || (event.organization ? "Nome non disponibile" : undefined),
    member: member || (event.member || (event.entity.type === "member" && event.entity.id != null) ? "Nome non disponibile" : undefined),
    namedEntity,
    entityType,
    facts,
  };
}
