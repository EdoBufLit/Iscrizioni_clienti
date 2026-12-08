import { render, screen } from "@testing-library/react";
import { BinaryBitmap, HybridBinarizer, QRCodeReader, RGBLuminanceSource } from "@zxing/library";
import { describe, expect, it } from "vitest";
import { AnnualPreviewQr, buildAnnualPreviewVerificationUrl } from "./AnnualPreviewQr";

describe("AnnualPreviewQr", () => {
  it("uses a same-origin compact-format URL whose record contains no identity or signature", () => {
    const url = new URL(buildAnnualPreviewVerificationUrl("https://test.assonam.example:8443"));

    expect(url.origin).toBe("https://test.assonam.example:8443");
    const [, route, token] = url.pathname.split("/");
    expect(route).toBe("q");
    expect(token).toHaveLength(62);
    expect(atob(token + "==")).toBe("\0".repeat(46));
    expect(url.search).toBe("");
  });

  it("renders a QR the production decoder can read and offers an accessible demo link", () => {
    const verificationUrl = buildAnnualPreviewVerificationUrl("https://assonam.it");
    render(<AnnualPreviewQr verificationUrl={verificationUrl} cardNumber="027314" />);

    const link = screen.getByRole("link", { name: /verifica dimostrativa tessera 027314/i });
    expect(link).toHaveAttribute("href", verificationUrl);
    expect(link).toHaveAttribute("target", "_blank");
    expect(link).toHaveAttribute("rel", "noreferrer");
    expect(link).not.toContainElement(screen.getByText("027314"));

    const code = link.querySelector("svg")!;
    const [, , size] = code.getAttribute("viewBox")!.split(" ").map(Number);
    const scale = 4;
    const width = size * scale;
    const pixels = new Uint8ClampedArray(width * width).fill(255);
    const path = code.querySelector("path")!.getAttribute("d")!;
    for (const [, start, row, count] of path.matchAll(/M(\d+) (\d+)h(\d+)v1h-\d+z/g)) {
      const x = Number(start);
      const y = Number(row);
      const end = x + Number(count);
      expect(x).toBeGreaterThanOrEqual(4);
      expect(y).toBeGreaterThanOrEqual(4);
      expect(end).toBeLessThanOrEqual(size - 4);
      expect(y).toBeLessThan(size - 4);
      for (let offset = 0; offset < scale; offset += 1) {
        const rowStart = (y * scale + offset) * width;
        pixels.fill(0, rowStart + x * scale, rowStart + end * scale);
      }
    }

    const bitmap = new BinaryBitmap(new HybridBinarizer(new RGBLuminanceSource(pixels, width, width)));
    const result = new QRCodeReader().decode(bitmap);
    expect(result.getText()).toBe(verificationUrl);
  });
});
