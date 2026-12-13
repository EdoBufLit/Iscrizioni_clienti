const domainCorrections = new Map([
  ["gnail.com", "gmail.com"],
  ["gmai.com", "gmail.com"],
  ["gmal.com", "gmail.com"],
  ["gmial.com", "gmail.com"],
  ["gamil.com", "gmail.com"],
  ["gmail.con", "gmail.com"],
  ["gmail.cmo", "gmail.com"],
  ["hotmail.con", "hotmail.com"],
  ["hotnail.com", "hotmail.com"],
  ["outlook.con", "outlook.com"],
  ["outlok.com", "outlook.com"],
  ["yahoo.con", "yahoo.com"],
]);

export function suggestEmailDomainCorrection(email: string): string | null {
  const parsed = email.trim().match(/^([^\s@]+)@([^\s@]+)$/);
  if (!parsed) return null;
  const replacement = domainCorrections.get(parsed[2].toLowerCase());
  return replacement ? `${parsed[1]}@${replacement}` : null;
}
