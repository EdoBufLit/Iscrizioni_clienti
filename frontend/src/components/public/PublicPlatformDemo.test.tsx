import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { expect, it, vi } from "vitest";
import PublicPlatformDemo from "./PublicPlatformDemo";

it("mostra una schermata alla volta e permette di cambiare percorso da tastiera", () => {
  const close = vi.fn();
  render(<MemoryRouter><PublicPlatformDemo affiliationEnabled onClose={close} /></MemoryRouter>);
  const dialog = within(screen.getByRole("dialog", { name: /Demo del gestionale/ }));
  const first = dialog.getByRole("tab", { name: "Org Admin" });
  const registration = dialog.getByRole("tab", { name: "Iscrizione" });
  expect(first).toHaveAttribute("aria-selected", "true");
  expect(dialog.getByRole("img")).toHaveAttribute("src", "/demo/org-admin.jpg");
  first.focus();
  fireEvent.keyDown(first, { key: "ArrowRight" });
  expect(registration).toHaveFocus();
  expect(registration).toHaveAttribute("aria-selected", "true");
  expect(dialog.getByRole("tabpanel", { name: "Iscrizione" })).toHaveTextContent("Il socio si iscrive da solo, dal telefono");
  expect(dialog.getAllByRole("img")).toHaveLength(1);
  expect(dialog.getByRole("img")).toHaveAttribute("src", "/demo/iscrizione-mobile.jpg");
  fireEvent.click(dialog.getByRole("button", { name: "Avanti" }));
  expect(dialog.getByRole("img")).toHaveAttribute("src", "/demo/tessera-socio.jpg");
  expect(dialog.getByRole("link", { name: "Affilia la tua associazione" })).toHaveAttribute("href", "/affiliazione");
  fireEvent.keyDown(window, { key: "Escape" });
  expect(close).toHaveBeenCalledOnce();
});

it("cambia tappa con uno swipe orizzontale e lascia scorrere in verticale", () => {
  render(<MemoryRouter><PublicPlatformDemo affiliationEnabled onClose={vi.fn()} /></MemoryRouter>);
  const dialog = within(screen.getByRole("dialog", { name: /Demo del gestionale/ }));
  const art = dialog.getByRole("img");
  const start = { identifier: 1, clientX: 180, clientY: 55 };
  fireEvent.touchStart(art, { touches: [start] });
  fireEvent.touchEnd(art, { changedTouches: [{ ...start, clientX: 124, clientY: 174 }] });
  expect(dialog.getByRole("tab", { name: "Org Admin" })).toHaveAttribute("aria-selected", "true");
  fireEvent.touchStart(art, { touches: [start] });
  fireEvent.touchEnd(art, { changedTouches: [{ ...start, clientX: 76 }] });
  expect(dialog.getByRole("tab", { name: "Iscrizione" })).toHaveAttribute("aria-selected", "true");
  fireEvent.click(dialog.getByRole("button", { name: "Indietro" }));
  expect(dialog.getByRole("tab", { name: "Org Admin" })).toHaveAttribute("aria-selected", "true");
});

it("ingrandisce la tappa senza cambiare pagina e ritorna allo stesso punto", () => {
  render(<MemoryRouter><PublicPlatformDemo affiliationEnabled onClose={vi.fn()} /></MemoryRouter>);
  const demo = within(screen.getByRole("dialog", { name: /Demo del gestionale/ }));
  fireEvent.click(demo.getByRole("tab", { name: "Iscrizione" }));
  fireEvent.click(demo.getByRole("button", { name: "Ingrandisci schermata" }));
  const viewer = within(screen.getByRole("dialog", { name: "Schermata ingrandita · Iscrizione" }));
  expect(viewer.getByRole("img")).toHaveAttribute("src", "/demo/iscrizione-mobile.jpg");
  const actualSize = viewer.getByRole("button", { name: "Dimensione originale" });
  fireEvent.click(actualSize);
  expect(actualSize).toHaveAttribute("aria-pressed", "true");
  fireEvent.click(viewer.getByRole("button", { name: "Torna alla demo" }));
  expect(demo.getByRole("tab", { name: "Iscrizione" })).toHaveAttribute("aria-selected", "true");
  expect(demo.getByRole("button", { name: "Ingrandisci schermata" })).toHaveFocus();
});

it("permette di sospendere e riprendere l’avanzamento", () => {
  const visibility = vi.spyOn(document, "hidden", "get").mockReturnValue(false);
  try {
    render(<MemoryRouter><PublicPlatformDemo affiliationEnabled onClose={vi.fn()} /></MemoryRouter>);
    const demo = within(screen.getByRole("dialog", { name: /Demo del gestionale/ }));
    const playback = demo.getByRole("tablist").parentElement;
    fireEvent.click(demo.getByRole("button", { name: "Metti in pausa la demo" }));
    expect(playback).toHaveAttribute("data-paused", "true");
    fireEvent.click(demo.getByRole("button", { name: "Riproduci la demo" }));
    expect(playback).toHaveAttribute("data-paused", "false");
  } finally {
    visibility.mockRestore();
  }
});

it("lascia un collegamento informativo quando l’affiliazione online è chiusa", () => {
  render(<MemoryRouter><PublicPlatformDemo affiliationEnabled={false} onClose={vi.fn()} /></MemoryRouter>);
  expect(screen.getByRole("link", { name: "Scopri l’affiliazione" })).toHaveAttribute("href", "/affiliazione-info");
});
