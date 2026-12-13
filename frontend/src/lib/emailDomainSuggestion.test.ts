import { describe, expect, it } from "vitest";
import { suggestEmailDomainCorrection } from "./emailDomainSuggestion";

describe("Suggerimento dominio email", () => {
  it.each([
    [" Mario.Rossi+club@GNAIL.COM ", "Mario.Rossi+club@gmail.com"],
    ["socio@outlook.con", "socio@outlook.com"],
    ["socio@gmail.com", null],
    ["socio@sottodominio.gnail.com", null],
    ["socio@mail.gamil.it", null],
    ["mario@work@gnail.com", null],
    ["@gnail.com", null],
  ])("gestisce %s", (email, suggestion) => {
    expect(suggestEmailDomainCorrection(email)).toBe(suggestion);
  });
});
