export type AnnualPalette = {
  night: string;
  blue: string;
  clay: string;
  orange: string;
  ivory: string;
  canvas: string;
};

export const connessioni2027 = {
  id: "connessioni",
  year: 2027,
  name: "Connessioni",
  claim: "Strade diverse. Un futuro comune.",
  palette: { night: "#102D43", blue: "#315875", clay: "#AF4526", orange: "#E97B48", ivory: "#F3E4C5", canvas: "#FCFAF5" },
  assets: {
    artwork: "2027/artwork.webp",
    login: "2027/login.webp",
    loginMobile: "2027/login-mobile.webp",
    banner: "2027/banner.webp",
    pattern: "2027/pattern.webp",
  },
  loginFocus: { desktop: "50% 49%", mobile: "50% 42%" },
} as const;

// Select the edition for the application independently of the card catalogue.
export const platformEdition = connessioni2027;

export const annualEditionStartsAt = Date.parse("2027-01-01T00:00:00+01:00");

export function hasAnnualEditionStarted(now = Date.now()) {
  return now >= annualEditionStartsAt;
}

const rgbChannels = (hex: string) => [1, 3, 5].map(offset => Number.parseInt(hex.slice(offset, offset + 2), 16)).join(" ");

export function annualPaletteTokens({ night, blue, clay, orange, ivory, canvas }: AnnualPalette) {
  return {
    "--annual-night": night,
    "--annual-blue": blue,
    "--annual-clay": clay,
    "--annual-orange": orange,
    "--annual-ivory": ivory,
    "--annual-canvas": canvas,
    "--annual-night-rgb": rgbChannels(night),
    "--annual-blue-rgb": rgbChannels(blue),
    "--annual-clay-rgb": rgbChannels(clay),
  };
}
