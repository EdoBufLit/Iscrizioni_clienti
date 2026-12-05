import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Outlet, Route, Routes } from "react-router-dom";
import { expect, it, vi } from "vitest";

import { ToastProvider } from "../../components/ui/ToastProvider";
import * as api from "../../lib/api";
import SuperAdminAffiliations from "./SuperAdminAffiliations";

vi.mock("../../lib/api", async (original) => ({
  ...await original<typeof import("../../lib/api")>(),
  activateSuperAdminAffiliation: vi.fn(),
  fetchSuperAdminAffiliationDetail: vi.fn(),
  fetchSuperAdminAffiliations: vi.fn(),
  stepUpSuperAdmin: vi.fn(),
  verifySuperAdminAffiliationPayment: vi.fn(),
}));

it("can reopen a confirmed transfer and requires an explicit activation after reconfirming", async () => {
  const application = {
    id: 43,
    organization_name: "Associazione di prova",
    status: "approved",
    docs_status: "ok",
    payment_method: "bank_transfer",
    payment_status: "verified",
    activation_pending: true,
    can_approve: false,
  };
  vi.mocked(api.fetchSuperAdminAffiliations).mockImplementation(async () => ({
    items: [application as api.SuperAdminAffiliationListItem],
    page: 1,
    page_size: 20,
    total: 1,
    total_pages: 1,
    summary: { total: 1, in_review: 0, approved: 1, rejected: 0, payment_pending: 0 },
  }));
  vi.mocked(api.fetchSuperAdminAffiliationDetail).mockImplementation(async () => ({
    ...application,
    documents: [],
    payment_config: { reference_code: "AFF-000043" },
  } as api.SuperAdminAffiliationDetail));
  vi.mocked(api.stepUpSuperAdmin).mockResolvedValue();
  vi.mocked(api.verifySuperAdminAffiliationPayment)
    .mockRejectedValueOnce(new Error("Recent MFA verification required"))
    .mockImplementation(async (_id, { verified }) => {
      application.payment_status = verified ? "verified" : "payment_under_review";
      return { ok: true, payment_status: application.payment_status, can_approve: false, activation_pending: true };
    });
  vi.mocked(api.activateSuperAdminAffiliation).mockImplementation(async () => {
    application.activation_pending = false;
    return { ok: true, activation_pending: false };
  });

  render(
    <MemoryRouter>
      <ToastProvider>
        <Routes>
          <Route element={<Outlet context={{ profile: { id: 1 } }} />}>
            <Route index element={<SuperAdminAffiliations />} />
          </Route>
        </Routes>
      </ToastProvider>
    </MemoryRouter>,
  );

  fireEvent.click(await screen.findByRole("button", { name: "Rimetti il pagamento in sospeso" }));
  const reopenDialog = screen.getByRole("dialog", { name: "Rimetti il pagamento in sospeso" });
  expect(api.verifySuperAdminAffiliationPayment).not.toHaveBeenCalled();
  fireEvent.click(within(reopenDialog).getByRole("button", { name: "Rimetti in sospeso" }));
  const verificationDialog = await screen.findByRole("dialog", { name: "Verifica di sicurezza" });
  fireEvent.change(within(verificationDialog).getByLabelText("Codice MFA o di recupero"), { target: { value: "123456" } });
  fireEvent.click(within(verificationDialog).getByRole("button", { name: "Verifica codice" }));
  await waitFor(() => expect(api.stepUpSuperAdmin).toHaveBeenCalledExactlyOnceWith("123456"));
  await waitFor(() => expect(api.verifySuperAdminAffiliationPayment).toHaveBeenCalledTimes(2));
  expect(api.verifySuperAdminAffiliationPayment).toHaveBeenLastCalledWith(43, { verified: false });
  await waitFor(() => expect(verificationDialog).not.toBeInTheDocument(), { timeout: 2500 });
  expect(screen.queryByRole("button", { name: "Abilita accesso" })).not.toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: "Conferma pagamento" }));
  const confirmDialog = screen.getByRole("dialog", { name: "Conferma l’incasso" });
  fireEvent.click(within(confirmDialog).getByRole("button", { name: "Conferma incasso" }));
  await waitFor(() => expect(confirmDialog).not.toBeInTheDocument(), { timeout: 2500 });
  expect(api.activateSuperAdminAffiliation).not.toHaveBeenCalled();

  fireEvent.click(screen.getByRole("button", { name: "Abilita accesso" }));
  const activationDialog = screen.getByRole("dialog", { name: "Abilita accesso" });
  fireEvent.click(within(activationDialog).getByRole("button", { name: "Abilita accesso" }));
  await waitFor(() => expect(api.activateSuperAdminAffiliation).toHaveBeenCalledExactlyOnceWith(43));
});
