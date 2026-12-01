import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { MemberCardPreview } from "./MemberCardPreview";

const cardData = {
  fullName: "Giulia Bianchi",
  organizationName: "Circolo Culturale San Lorenzo",
  cardYear: 2027,
  cardNumber: "027314",
  verificationUrl: "/api/cards/verify/signed-token",
};
const approvedFront = '[data-card-design-variant="oro-diagonale-2027"]';

describe("Anteprima tessera socio", () => {
  it("usa il fronte approvato con i dati assegnati e conserva il QR sul retro", () => {
    const { container } = render(<MemberCardPreview cardData={{ ...cardData, cardDesignVariant: "oro-diagonale-2027" }} />);
    const front = container.querySelector(approvedFront);
    expect(front?.querySelector("image")).toHaveAttribute("href", "/card-art/oro-diagonale-2027.png");
    expect(front).toHaveTextContent("Giulia Bianchi");
    expect(front).toHaveTextContent("Circolo Culturale San Lorenzo");
    expect(front).toHaveTextContent("027314");
    fireEvent.click(screen.getByRole("button", { name: "Mostra il retro e il codice QR della tessera" }));
    expect(screen.getByRole("button", { name: "Mostra il fronte della tessera" })).toHaveAttribute("aria-pressed", "true");
    expect(container.querySelector(".member-card-face-back img")).toHaveAttribute("src", "/api/cards/signed-token/qr.png");
  });

  it("mantiene il fronte esistente per le tessere senza variante anche nell’annualità 2027", () => {
    const { container } = render(<MemberCardPreview cardData={cardData} />);
    expect(container.querySelector(approvedFront)).not.toBeInTheDocument();
    expect(container.querySelector(".member-card-face-front")).toHaveTextContent("Tessera Socio");
  });

  it("mantiene il fronte dedicato Golden Age", () => {
    const { container } = render(<MemberCardPreview cardData={{ ...cardData, organizationSlug: "golden-age-club" }} />);
    expect(container.querySelector(approvedFront)).not.toBeInTheDocument();
    expect(container.querySelector(".golden-age-card-front")).toBeInTheDocument();
  });
});
