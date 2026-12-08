import { platformEdition } from "./annualEdition";

export function editionArtworkUrl(slot: keyof typeof platformEdition.assets) {
  const asset = platformEdition.assets[slot];
  if (import.meta.env.DEV) return `/src/themes/editions/${asset}`;
  return `/api/public/annual-edition/artwork/${asset.slice(asset.lastIndexOf("/") + 1)}`;
}

export const platformArtwork = editionArtworkUrl;
