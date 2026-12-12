import { CONNESSIONI_2027 } from "../../lib/cardIdentity";
import { CardFittedText } from "./CardFittedText";
import "./ConnessioniCardArtwork.css";

const ARTWORK = "/api/public/annual-edition/artwork/connessioni-card-2027.webp";
export const CONNESSIONI_CARD_RATIO = "1000 / 640";
const font = "Connessioni Card";

export function ConnessioniCardFront({ name, association, number }: { name: string; association: string; number: string }) {
  const displayNumber = /^\d+$/.test(number) ? number.padStart(6, "0") : number;
  return (
    <svg className="connessioni-card-artwork" data-card-design-variant={CONNESSIONI_2027} viewBox="0 0 1000 640" aria-hidden="true">
      <image href={ARTWORK} width="1000" height="640" />
      <CardFittedText fontFamily={font} x={48} y={543} size={64} width={620} minSize={29} weight={800}>{name}</CardFittedText>
      <CardFittedText fontFamily={font} x={48} y={601} size={33} width={620} minSize={22} weight={600}>{association}</CardFittedText>
      <CardFittedText fontFamily={font} fill="#F1C177" x={952} y={524} size={28} width={275} minSize={22} weight={600} textAnchor="end">Tessera n.</CardFittedText>
      <CardFittedText fontFamily="Connessioni Number" fallbackFamily="monospace" x={952} y={592} size={58} width={275} minSize={24} weight={700} letterSpacing={4} textAnchor="end" tabularNumbers>{displayNumber}</CardFittedText>
    </svg>
  );
}
