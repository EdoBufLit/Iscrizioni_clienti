const VERIFICATION_PATH_MARKER = "/api/cards/verify/";
const COMPACT_TOKEN_FORMAT = /^[A-Za-z0-9_-]{62}$/;
const COMPACT_VERIFICATION_PATH = /\/q\/([^/]+)\/?$/;

export const UNRECOGNIZED_MEMBER_CARD_QR_MESSAGE =
  "Questo QR non è una tessera ASSONAM. Inquadra il QR presente sulla tessera socio.";

export const extractMemberCardVerificationToken = (
  qrValue?: string | null,
): string | null => {
  const normalizedValue = qrValue?.trim();
  if (!normalizedValue) return null;

  const markerIndex = normalizedValue.indexOf(VERIFICATION_PATH_MARKER);
  let rawToken: string | null = null;
  if (markerIndex >= 0) {
    rawToken = normalizedValue
      .slice(markerIndex + VERIFICATION_PATH_MARKER.length)
      .split(/[?#]/, 1)[0]
      ?.trim() || null;
  } else {
    try {
      const parsed = new URL(normalizedValue, window.location.origin);
      rawToken = parsed.searchParams.get("card_token")?.trim() || null;
      const compactToken = parsed.pathname.match(COMPACT_VERIFICATION_PATH)?.[1];
      if (!rawToken && compactToken && COMPACT_TOKEN_FORMAT.test(compactToken)) {
        rawToken = compactToken;
      }
    } catch {
      rawToken = normalizedValue;
    }
    if (!rawToken && (
      /^[A-Za-z0-9_-]+\.[a-f0-9]{64}$/i.test(normalizedValue)
      || COMPACT_TOKEN_FORMAT.test(normalizedValue)
    )) {
      rawToken = normalizedValue;
    }
  }

  if (!rawToken) return null;

  try {
    return decodeURIComponent(rawToken);
  } catch {
    return rawToken;
  }
};

export const buildMemberCardQrImageUrl = (verificationUrl?: string | null): string | null => {
  const token = extractMemberCardVerificationToken(verificationUrl);
  if (!token) return null;

  return `/api/cards/${encodeURIComponent(token)}/qr.png`;
};
