import { ORO_DIAGONALE_2027 } from "../../lib/cardIdentity";
import { CardFittedText } from "./CardFittedText";
import "./OroDiagonaleCardArtwork.css";

type Props = {
  name: string;
  association: string;
  number: string;
};

const SERIF = "Oro Diagonale Cormorant";
const SANS = "Oro Diagonale Instrument";
const CARD_ART = `${import.meta.env.BASE_URL}card-art/oro-diagonale-2027.png`;

export function OroDiagonaleCardFront({ name, association, number }: Props) {
  return (
    <svg
      className="oro-diagonale-card"
      data-card-design-variant={ORO_DIAGONALE_2027}
      viewBox="0 0 1712 1080"
      aria-hidden="true"
    >
      <image href={CARD_ART} width="1712" height="1080" />
      <CardFittedText
        x={240}
        y={738}
        size={145}
        width={960}
        minSize={68}
        weight={700}
        letterSpacing={-1.71}
        fontFamily={SERIF}
        fallbackFamily="Georgia, serif"
        fill="#342119"
      >
        {name}
      </CardFittedText>
      <CardFittedText
        x={240}
        y={899}
        size={59}
        width={825}
        minSize={37}
        weight={600}
        fontFamily={SANS}
        fallbackFamily="Arial, sans-serif"
        fill="#342119"
      >
        {association}
      </CardFittedText>
      <CardFittedText
        x={1632}
        y={1004}
        size={90}
        width={400}
        minSize={44}
        weight={600}
        letterSpacing={4.1}
        textAnchor="end"
        tabularNumbers
        fontFamily={SANS}
        fallbackFamily="Arial, sans-serif"
        fill="#fff1dc"
      >
        {number}
      </CardFittedText>
    </svg>
  );
}
