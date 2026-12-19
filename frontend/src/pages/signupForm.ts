import { validateCodiceFiscale } from "../lib/codiceFiscale";

export const MEMBER_PASSWORD_MIN_LENGTH = 8;

export const FIELD_LABELS: Record<string, string> = {
  nome: "Nome",
  cognome: "Cognome",
  dataNascita: "Data di nascita",
  sesso: "Sesso",
  comuneNascita: "Luogo di nascita",
  codiceFiscale: "Codice fiscale",
  email: "Indirizzo email",
  telefono: "Numero di telefono",
  modalitaPagamento: "Modalità di pagamento",
  password: "Password",
  documentoIdentita: "Documento di identità",
  privacy: "Informativa privacy",
  statuto: "Statuto dell'associazione",
};

export type FormData = {
  membershipType: "annual" | "temporary";
  nome: string;
  cognome: string;
  dataNascita: string;
  sesso: "" | "M" | "F";
  statoEsteroNascita: boolean;
  comuneNascita: string;
  comuneNascitaCode: string;
  codiceFiscale: string;
  email: string;
  telefono: string;
  modalitaPagamento: "" | "CASH" | "BONIFICO";
  password: string;
  documentoIdentita: File | null;
  privacy: boolean;
  marketingEmailConsent: boolean;
  statuto: boolean;
};

export const initial: FormData = {
  membershipType: "annual",
  nome: "",
  cognome: "",
  dataNascita: "",
  sesso: "",
  statoEsteroNascita: false,
  comuneNascita: "",
  comuneNascitaCode: "",
  codiceFiscale: "",
  email: "",
  telefono: "",
  modalitaPagamento: "",
  password: "",
  documentoIdentita: null,
  privacy: false,
  marketingEmailConsent: false,
  statuto: false,
};

export const serializeMembershipForm = (value: FormData) =>
  JSON.stringify({
    ...value,
    documentoIdentita: value.documentoIdentita
      ? {
          name: value.documentoIdentita.name,
          size: value.documentoIdentita.size,
          lastModified: value.documentoIdentita.lastModified,
        }
      : null,
  });

export function validateStep1(
  f: FormData,
  requireOnlinePayment: boolean,
  cashOnlySignupPayment: boolean,
  adultsOnlyEnabled: boolean,
  requirePassword: boolean,
): Record<string, string> {
  const e: Record<string, string> = {};
  if (!f.nome.trim()) e.nome = "Il campo nome è obbligatorio.";
  if (!f.cognome.trim()) e.cognome = "Il campo cognome è obbligatorio.";
  if (!f.dataNascita) e.dataNascita = "Inserisci la data di nascita.";
  else if (adultsOnlyEnabled && !isAtLeast18YearsOld(f.dataNascita)) {
    e.dataNascita = "Per questa associazione l'iscrizione è consentita solo ai maggiori di 18 anni.";
  }
  if (!f.sesso) e.sesso = "Seleziona il sesso.";
  if (f.statoEsteroNascita) {
    if (!/^Z(?!000)\d{3}$/.test(f.comuneNascitaCode)) {
      e.comuneNascita = "Seleziona lo stato estero di nascita.";
    }
  } else if (!f.comuneNascita.trim()) {
    e.comuneNascita = "Il comune di nascita è obbligatorio.";
  } else if (!f.comuneNascitaCode) {
    e.comuneNascita = "Seleziona un comune valido dall'elenco.";
  }
  if (!f.codiceFiscale.trim()) {
    e.codiceFiscale = "Il codice fiscale è obbligatorio.";
  } else if (
    !validateCodiceFiscale({
      fiscalCode: f.codiceFiscale,
      firstName: f.nome,
      lastName: f.cognome,
      birthDate: f.dataNascita,
      gender: f.sesso,
      birthPlaceCode: f.comuneNascitaCode,
    }).isFormallyValid
  ) {
    e.codiceFiscale = "Il codice fiscale non è valido. Verifica formato e checksum.";
  }
  if (!f.email.trim()) {
    e.email = "L'indirizzo email è obbligatorio.";
  } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(f.email)) {
    e.email = "L'indirizzo email non sembra valido.";
  }
  if (!f.telefono.trim()) e.telefono = "Il numero di telefono è obbligatorio.";
  if (!requireOnlinePayment && !cashOnlySignupPayment && !f.modalitaPagamento) {
    e.modalitaPagamento = "Seleziona la modalità di pagamento.";
  }
  if (requirePassword && f.password.length < MEMBER_PASSWORD_MIN_LENGTH) {
    e.password = `La password deve avere almeno ${MEMBER_PASSWORD_MIN_LENGTH} caratteri.`;
  }
  return e;
}

export function validateStep2(
  f: FormData,
  hasStatute: boolean,
  requireMembershipDocument: boolean,
): Record<string, string> {
  const e: Record<string, string> = {};
  if (requireMembershipDocument && !f.documentoIdentita) {
    e.documentoIdentita = "Carica il documento di identità per procedere.";
  }
  if (!f.privacy) {
    e.privacy = "È necessario dichiarare di aver letto l'informativa privacy per procedere.";
  }
  if (hasStatute && !f.statuto) {
    e.statuto = "È necessario accettare lo statuto dell'associazione per procedere.";
  }
  return e;
}

export function formatDateDisplay(value: string): string {
  if (!value) return "-";
  const [year, month, day] = value.split("-");
  if (!year || !month || !day) return value;
  return `${day}/${month}/${year}`;
}

export function getAdultBirthDateLimit(referenceDate = new Date()): string {
  const cutoff = new Date(referenceDate);
  cutoff.setHours(0, 0, 0, 0);
  cutoff.setFullYear(cutoff.getFullYear() - 18);
  return cutoff.toISOString().slice(0, 10);
}

export function isAtLeast18YearsOld(value: string, referenceDate = new Date()): boolean {
  if (!value) return false;
  return value <= getAdultBirthDateLimit(referenceDate);
}
