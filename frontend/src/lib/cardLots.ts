/** Explain an issuance-year exception while preserving the lot's purchase year. */
export function cardLotIssuanceLabel(lot: {
  year: number;
  issuance_year?: number | null;
  effective_issuance_year?: number;
}): string | null {
  const year = lot.effective_issuance_year ?? lot.issuance_year;
  if (year == null || !Number.isInteger(year) || year === lot.year) return null;
  return `Tessere residue ${year} · scadenza 01/01/${year + 1}`;
}
