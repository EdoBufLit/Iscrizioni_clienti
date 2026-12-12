import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { MemberCardPreview } from "./MemberCardPreview";

const cardData = {
  fullName: "Giulia Bianchi",
  organizationName: "Circolo Culturale San Lorenzo",
  cardYear: 2027,
  cardNumber: "027314",
  verificationUrl: "/api/cards/verify/signed-token",
};
const approvedFront = '[data-card-design-variant="connessioni-2027"]';

afterEach(() => vi.useRealTimers());

describe("Anteprima tessera socio", () => {
  it("usa il fronte approvato con i dati assegnati e conserva il QR sul retro", () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-12-31T23:00:00Z"));
    const { container } = render(<MemberCardPreview cardData={{ ...cardData, cardDesignVariant: "connessioni-2027" }} />);
    const front = container.querySelector(approvedFront);
    expect(front?.querySelector("image")).toHaveAttribute("href", "/api/public/annual-edition/artwork/connessioni-card-2027.webp");
    expect(front).toHaveTextContent("Giulia Bianchi");
    expect(front).toHaveTextContent("Circolo Culturale San Lorenzo");
    expect(front).toHaveTextContent("027314");
    fireEvent.click(screen.getByRole("button", { name: "Mostra il retro e il codice QR della tessera" }));
    expect(screen.getByRole("button", { name: "Mostra il fronte della tessera" })).toHaveAttribute("aria-pressed", "true");
    expect(container.querySelector(".member-card-face-back img")).toHaveAttribute("src", "/api/cards/signed-token/qr.png");
  });

  it("mostra il fronte precedente se il dispositivo ha già ricevuto la variante prima del lancio", () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-12-31T22:59:59Z"));
    const { container } = render(<MemberCardPreview cardData={{ ...cardData, cardDesignVariant: "oro-diagonale-2027" }} />);
    expect(container.querySelector(approvedFront)).not.toBeInTheDocument();
    expect(container.querySelector(".member-card-face-front")).toHaveTextContent("Giulia Bianchi");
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

  it("mostra l'associazione e la scadenza sulle tessere a numerazione dedicata", () => {
    const { container } = render(<MemberCardPreview cardData={{ ...cardData, cardDesignVariant: "dedicated-association", validUntil: "2027-11-25" }} />);
    const front = container.querySelector(".member-card-face-front");
    const back = container.querySelector(".member-card-face-back");
    expect(container.querySelector(approvedFront)).not.toBeInTheDocument();
    expect(front?.querySelector('[alt="ASSONAM"]')).not.toBeInTheDocument();
    expect(front).toHaveTextContent("Circolo Culturale San Lorenzo");
    expect(front).toHaveTextContent("25/11/2027");
    expect(back).toHaveTextContent("25/11/2027");
    expect(back?.querySelector("img")).toHaveAttribute("src", "/api/cards/signed-token/qr.png");
  });
});
