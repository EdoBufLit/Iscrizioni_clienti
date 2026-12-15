import { render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import AdminHome from "./AdminHome";

vi.mock("../../components/theme/AnnualEditionBanner", () => ({ AnnualEditionBanner: () => null }));

it("renders the static demo figures on the first render", () => {
  render(<AdminHome />);
  expect(screen.getByText("Iscrizioni recenti")).toBeVisible();
});
