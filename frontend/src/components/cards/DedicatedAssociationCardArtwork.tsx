import { formatMemberDate } from "../../lib/memberDates";

type AssociationCardProps = {
  association: string;
  logoUrl: string;
  name: string;
  number: string;
  year: string;
  typeLabel: string;
  validUntil: string;
};

const labelClassName = "block text-[0.6rem] font-semibold uppercase tracking-wide text-[#C6D9E5] sm:text-xs";

export function DedicatedAssociationCardFront({
  association, logoUrl, name, number, year, typeLabel, validUntil,
}: AssociationCardProps) {
  return (
    <span className="flex h-full flex-col justify-between border-l-4 border-[#8DE2D0] p-[5%] text-left text-white">
      <span className="flex items-start justify-between gap-4">
        <span className="min-w-0">
          <span className={labelClassName}>Tessera associativa · {year}</span>
          <strong className="mt-1 block truncate text-sm font-bold text-[#8DE2D0] sm:text-lg">{association}</strong>
        </span>
        {logoUrl && <img src={logoUrl} alt="Logo associazione" className="h-9 max-w-[25%] object-contain sm:h-12" loading="lazy" />}
      </span>
      <span className="block min-w-0">
        <span className={labelClassName}>Intestatario</span>
        <strong className="mt-1 block truncate text-lg sm:text-2xl">{name}</strong>
      </span>
      <span className="flex items-end justify-between gap-2">
        <span>
          <span className={labelClassName}>N. tessera</span>
          <strong className="font-mono text-sm text-[#8DE2D0] sm:text-base">{number}</strong>
        </span>
        {validUntil ? (
          <span className="text-right">
            <span className={labelClassName}>Scadenza</span>
            <strong className="text-sm sm:text-base">{formatMemberDate(validUntil)}</strong>
          </span>
        ) : typeLabel && <span className={labelClassName}>{typeLabel}</span>}
      </span>
    </span>
  );
}

export function DedicatedAssociationCardBack({
  association, name, number, year, qrUrl, validUntil,
}: Omit<AssociationCardProps, "logoUrl" | "typeLabel"> & { qrUrl: string | null }) {
  return (
    <span className="flex h-full items-center justify-between gap-3 border-l-4 border-[#8DE2D0] p-[5%] text-left text-white">
      <span className="min-w-0">
        <span className={labelClassName}>Verifica tessera · {year}</span>
        <strong className="mt-1 block truncate text-sm text-[#8DE2D0] sm:text-lg">{association}</strong>
        <strong className="mt-2 block truncate text-sm sm:text-base">{name}</strong>
        <span className="block font-mono text-xs text-[#8DE2D0] sm:text-sm">{number}</span>
        {validUntil && <span className="mt-2 block text-xs text-[#C6D9E5] sm:text-sm">Scadenza {formatMemberDate(validUntil)}</span>}
      </span>
      {qrUrl ? (
        <img src={qrUrl} alt="QR code per verifica tessera" className="aspect-square w-[34%] shrink-0 rounded-lg bg-white p-2" loading="lazy" decoding="async" />
      ) : <span className={labelClassName}>QR non disponibile</span>}
    </span>
  );
}
