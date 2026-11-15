import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { MemberCardPreview } from "./MemberCardPreview";

const data = {
  fullName: "Giulia Rossi", organizationName: "Golden Age Club",
  clubDisplayName: "Golden Age Club - Speakeasy",
  organizationLogoUrl: "/static/card-logos/golden-age-20260921.png",
  cardNumber: 12345, cardYear: 2026, cardStatus: "attiva",
  verificationUrl: "/api/cards/verify/demo.token", membershipTypeLabel: "Annuale",
};

describe("Golden Age membership card", () => {
  afterEach(() => vi.useRealTimers());

  it.each([
    ["golden-age-club", "2028-01-01"],
    ["golden-age-club", "2028-01-01T22:59:59"],
    ["oasi-2", "2028-01-01T22:59:59Z"],
    ["another-club", "2028-01-01"],
    ["another-club", "2028-01-01T22:59:59"],
  ])("shows the issued 2027 card on both faces and the Rome expiry for %s (%s)", (slug, validUntil) => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-11-15T12:00:00Z"));
    const { container } = render(<MemberCardPreview cardData={{ ...data, organizationSlug: slug, cardYear: 2027, validUntil }} />);
    const front = container.querySelector(".member-card-face-front")!;
    const back = container.querySelector(".member-card-face-back")!;
    expect(front).toHaveTextContent("2027");
    expect(front).not.toHaveTextContent("2026");
    fireEvent.click(screen.getByRole("button", { name: "Mostra il retro e il codice QR della tessera" }));
    expect(back).toHaveTextContent("2027");
    expect(back).toHaveTextContent("01/01/2028");
    expect(screen.getByText(/intestata a Giulia Rossi/)).toHaveTextContent("anno 2027, scadenza 01/01/2028");
  });

  it.each(["oasi-2", "golden-age-club"])("keeps the full mark and flip verification for %s", (slug) => {
    const { container } = render(<MemberCardPreview cardData={{ ...data, organizationSlug: slug }} />);
    const logo = container.querySelector('[data-card-logo="golden-age"]');
    expect(logo).toHaveAttribute("href", data.organizationLogoUrl);
    expect(logo).toHaveAttribute("preserveAspectRatio", "xMidYMid meet");
    expect(container.querySelectorAll('[data-card-logo="golden-age"]')).toHaveLength(1);
    expect(screen.getByText(/intestata a Giulia Rossi/)).toBeInTheDocument();
    const flip = screen.getByRole("button", { name: "Mostra il retro e il codice QR della tessera" });
    fireEvent.click(flip);
    expect(flip).toHaveAttribute("aria-pressed", "true");
    expect(container.querySelector('image[href="/api/cards/demo.token/qr.png"]')).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Verifica online/ })).toHaveAttribute("href", data.verificationUrl);
  });

  it("does not show an expired membership as active", () => {
    render(<MemberCardPreview cardData={{ ...data, organizationSlug: "oasi-2", cardStatus: "expired" }} />);
    expect(screen.getByText("NON ATTIVA")).toBeInTheDocument();
    expect(screen.queryByText("ATTIVA")).not.toBeInTheDocument();
  });

  it("preserves the existing artwork for other associations", () => {
    const { container } = render(<MemberCardPreview cardData={{ ...data, organizationSlug: "another-club" }} />);
    expect(container.querySelector(".golden-age-card-front")).toBeNull();
    expect(screen.getByAltText("Logo associazione")).toHaveAttribute("src", data.organizationLogoUrl);
  });
});
