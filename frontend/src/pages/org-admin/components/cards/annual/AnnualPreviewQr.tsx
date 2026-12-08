import { useMemo } from "react";
import { BarcodeFormat, EncodeHintType, QRCodeWriter } from "@zxing/library";

// The compact format reserves 14 bytes for a positive card identity and 32 for
// the signature. A zero-filled record has the same length and cannot verify.
const DEMO_TOKEN = "A".repeat(62);
const QR_HINTS = new Map([
  [EncodeHintType.ERROR_CORRECTION, "M"],
  [EncodeHintType.MARGIN, "4"],
]);

export function buildAnnualPreviewVerificationUrl(origin: string) {
  return new URL(`/q/${DEMO_TOKEN}`, origin).href;
}

function renderQrPath(url: string) {
  const matrix = new QRCodeWriter().encode(url, BarcodeFormat.QR_CODE, 0, 0, QR_HINTS);
  const size = matrix.getWidth();
  const runs: string[] = [];

  for (let y = 0; y < size; y += 1) {
    let start = 0;
    for (let x = 0; x <= size; x += 1) {
      if (x < size && matrix.get(x, y)) continue;
      const length = x - start;
      if (length > 0) runs.push(`M${start} ${y}h${length}v1h-${length}z`);
      start = x + 1;
    }
  }

  return { size, path: runs.join("") };
}

type Props = {
  verificationUrl: string;
  cardNumber: string;
  caption?: string;
};

export function AnnualPreviewQr({ verificationUrl, cardNumber, caption = cardNumber }: Props) {
  const { size, path } = useMemo(() => renderQrPath(verificationUrl), [verificationUrl]);

  return (
    <div className="annual-preview-qr">
      <a
        href={verificationUrl}
        target="_blank"
        rel="noreferrer"
        aria-label={`Verifica dimostrativa tessera ${cardNumber} (si apre in una nuova scheda)`}
      >
        <svg
          className="annual-preview-qr__code"
          viewBox={`0 0 ${size} ${size}`}
          width={size}
          height={size}
          shapeRendering="crispEdges"
          aria-hidden="true"
          focusable="false"
        >
          <rect width={size} height={size} fill="#fff" />
          <path d={path} fill="#000" />
        </svg>
      </a>
      <span className="annual-preview-qr__number">{caption}</span>
    </div>
  );
}
