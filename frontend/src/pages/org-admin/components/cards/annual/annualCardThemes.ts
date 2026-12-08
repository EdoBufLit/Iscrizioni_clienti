import { connessioni2027, type AnnualPalette } from "../../../../../themes/annualEdition";
import { editionArtworkUrl } from "../../../../../themes/annualArtwork";

type FieldShape = "diagonal" | "organic" | "inset" | "immersive";

type ArtworkFrame = {
  focus: string;
  fit?: "cover" | "contain";
};

export type AnnualCardVariant = {
  id: string;
  name: string;
  title?: string;
  description: string;
  card: ArtworkFrame & { shape: FieldShape; darkPanel?: boolean };
  apple: {
    poster: ArtworkFrame & { shape: FieldShape; darkPanel?: boolean; overlayFields?: boolean };
    thumbnail: ArtworkFrame;
  };
  google: {
    hero: ArtworkFrame & { shape: FieldShape };
    darkBackground?: boolean;
    conciseFields?: boolean;
  };
};

export type AnnualCardPreviewData = {
  memberName: string;
  associationName: string;
  cardNumber: string;
  membershipType?: string;
  validUntil?: string;
  associationLogo?: string;
};

export type AnnualCardTheme = {
  id: string;
  year: number;
  name: string;
  claim: string;
  artwork: { src: string; description: string };
  palette: AnnualPalette;
  demo: AnnualCardPreviewData;
  variants: readonly AnnualCardVariant[];
};

// Render the same frame at these native asset ratios without stretching the artwork.
export const walletArtworkSizes = {
  applePoster: { width: 358, height: 448, name: "artwork.png" },
  appleThumbnail: { width: 90, height: 90, name: "thumbnail.png" },
  googleHero: { width: 1032, height: 812, name: "heroImage" },
} as const;

export const annualCardThemes: readonly [AnnualCardTheme, ...AnnualCardTheme[]] = [
  {
    id: connessioni2027.id,
    year: connessioni2027.year,
    name: connessioni2027.name,
    claim: connessioni2027.claim,
    artwork: {
      src: editionArtworkUrl("artwork"),
      description: "Figure che si incontrano lungo percorsi curvi color avorio, terracotta e blu notte.",
    },
    palette: connessioni2027.palette,
    demo: {
      memberName: "Giulia Bianchi",
      associationName: "Circolo Culturale San Lorenzo",
      cardNumber: "027314",
      membershipType: "Annuale",
    },
    variants: [
      {
        id: "diagonale",
        name: "Diagonale",
        description: "L’opera incontra un taglio netto e una fascia dati avorio.",
        card: { shape: "diagonal", focus: "center 44%" },
        apple: {
          poster: { shape: "diagonal", focus: "44% 34%" },
          thumbnail: { focus: "34% 50%" },
        },
        google: { hero: { shape: "diagonal", focus: "42% 52%" } },
      },
      {
        id: "organica",
        name: "Organica",
        description: "Una curva riprende il movimento dei percorsi dell’opera.",
        card: { shape: "organic", focus: "center 52%" },
        apple: {
          poster: { shape: "organic", focus: "57% 51%" },
          thumbnail: { focus: "62% 44%" },
        },
        google: { hero: { shape: "organic", focus: "61% 45%" } },
      },
      {
        id: "full-art",
        name: "Full Art",
        description: "L’opera riempie la tessera e i dati si raccolgono in un riquadro blu notte.",
        card: { shape: "inset", focus: "center", darkPanel: true },
        apple: {
          poster: { shape: "inset", focus: "54% center", darkPanel: true, overlayFields: true },
          thumbnail: { focus: "center", fit: "contain" },
        },
        google: { hero: { shape: "inset", focus: "58% center" }, darkBackground: true, conciseFields: true },
      },
      {
        id: "immersiva",
        name: "Immersiva",
        title: "Connessioni — Immersiva",
        description: "I dati del socio si inseriscono nei toni scuri dell’opera, lasciando spazio ai percorsi e alle figure.",
        card: { shape: "immersive", focus: "center" },
        apple: {
          poster: { shape: "immersive", focus: "58% center", overlayFields: true },
          thumbnail: { focus: "58% center" },
        },
        google: { hero: { shape: "immersive", focus: "57% center" }, conciseFields: true },
      },
    ],
  },
];
