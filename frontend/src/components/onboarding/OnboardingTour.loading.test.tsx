import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { expect, it, vi } from "vitest";
import { OnboardingTour, ReviewGuideButton } from "./index";

const mocks = vi.hoisted(() => ({
  loadEngine: vi.fn(),
  status: vi.fn().mockResolvedValue({ should_show: false }),
  reset: vi.fn().mockResolvedValue({ ok: true }),
  start: vi.fn().mockResolvedValue({ ok: true }),
}));

vi.mock("react-joyride", async (original) => {
  mocks.loadEngine();
  return original();
});

vi.mock("../../lib/api", () => ({
  fetchOnboardingStatus: mocks.status,
  resetOnboardingTour: mocks.reset,
  startOnboardingTour: mocks.start,
  skipOnboardingTour: vi.fn().mockResolvedValue({ ok: true }),
  completeOnboardingTour: vi.fn().mockResolvedValue({ ok: true }),
}));

it("loads Joyride on manual start and resumes it at the saved member step", async () => {
  localStorage.clear();
  const scroll = vi.spyOn(window, "scrollTo").mockImplementation(() => {});
  const view = (showReview = false) => (
    <MemoryRouter initialEntries={["/dashboard"]}>
      <div data-tour="member-dashboard-home">Riepilogo</div>
      <div data-tour="member-status">Stato</div>
      {showReview && <ReviewGuideButton />}
      <OnboardingTour role="member" />
    </MemoryRouter>
  );

  try {
    const first = render(view(true));
    await waitFor(() => expect(mocks.status).toHaveBeenCalledOnce());
    expect(mocks.loadEngine).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: "Rivedi guida" }));
    await screen.findByRole("button", { name: /^Avanti \(1 di \d+\)$/ }, { timeout: 5000 });
    expect(mocks.reset).toHaveBeenCalledOnce();
    expect(mocks.loadEngine).toHaveBeenCalledOnce();
    first.unmount();

    mocks.status.mockResolvedValue({ should_show: true });
    localStorage.setItem("tour_member_run", "1");
    localStorage.setItem("tour_member_step_index", "1");
    render(view());

    await screen.findByRole("button", { name: /^Avanti \(2 di \d+\)$/ }, { timeout: 5000 });
    expect(mocks.loadEngine).toHaveBeenCalledOnce();
  } finally {
    scroll.mockRestore();
    localStorage.clear();
  }
});
