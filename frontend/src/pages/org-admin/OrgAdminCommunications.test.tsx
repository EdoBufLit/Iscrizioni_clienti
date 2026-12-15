import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, it, vi } from "vitest";
import {
  fetchOrgAdminCommunicationSettings,
  fetchOrgAdminCommunicationUsage,
  fetchOrgAdminEmailCampaigns,
  fetchOrgAdminEmailTemplates,
  fetchOrgAdminFormSummaries,
  type OrgAdminCommunicationSettings,
} from "../../lib/api";
import OrgAdminCommunications from "./OrgAdminCommunications";

vi.mock("../../lib/api", async (original) => ({
  ...await original<typeof import("../../lib/api")>(),
  fetchOrgAdminCommunicationSettings: vi.fn(),
  fetchOrgAdminCommunicationUsage: vi.fn(),
  fetchOrgAdminEmailCampaigns: vi.fn(),
  fetchOrgAdminEmailTemplates: vi.fn(),
  fetchOrgAdminFormSummaries: vi.fn(),
}));
vi.mock("./OrgAdminLayout", () => ({
  useOrgAdmin: () => ({ admin: { id: 1, org_id: 1, organization: { id: 1, name: "Circolo" } } }),
}));
vi.mock("./OrgAdminForms", () => ({
  OrgAdminFormsWorkspace: () => <p>Lista form pronta</p>,
}));
vi.mock("../../components/ui/ToastProvider", () => {
  const showToast = vi.fn();
  return { useToast: () => ({ showToast }) };
});

const settings = { communications_enabled: true, whatsapp_evolution_enabled: false } as OrgAdminCommunicationSettings;

function show(tab = "panoramica") {
  return render(<MemoryRouter initialEntries={[`/org-admin/comunicazioni?tab=${tab}`]}><OrgAdminCommunications /></MemoryRouter>);
}

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(fetchOrgAdminCommunicationSettings).mockResolvedValue(settings);
  vi.mocked(fetchOrgAdminCommunicationUsage).mockResolvedValue({ used: 12, included_limit: 5000 } as Awaited<ReturnType<typeof fetchOrgAdminCommunicationUsage>>);
  vi.mocked(fetchOrgAdminEmailCampaigns).mockResolvedValue({ items: [], total: 0 });
  vi.mocked(fetchOrgAdminFormSummaries).mockResolvedValue({ items: [], total: 0, field_types: [], visibility_options: [] });
  vi.mocked(fetchOrgAdminEmailTemplates).mockImplementation(() => new Promise<never>(() => {}));
});

it("loads settings once and renders usage independently from campaigns", async () => {
  vi.mocked(fetchOrgAdminEmailCampaigns).mockImplementation(() => new Promise<never>(() => {}));
  show();
  const usage = await screen.findByRole("progressbar");
  expect(usage).toHaveAttribute("aria-valuenow", "12");
  expect(fetchOrgAdminCommunicationSettings).toHaveBeenCalledOnce();
});

it("shows a retry for an unavailable settings request", async () => {
  vi.mocked(fetchOrgAdminCommunicationSettings).mockRejectedValueOnce(new Error("503"));
  show();
  expect(await screen.findByRole("alert")).toHaveTextContent(/temporaneamente non disponibili/i);
  expect(screen.queryByText("Modulo non attivo", { exact: true })).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Riprova" }));
  expect(await screen.findByText("Modulo attivo", { exact: true })).toBeVisible();
});

it("keeps the form list usable while email templates are pending", async () => {
  show("moduli");
  expect(await screen.findByText("Lista form pronta")).toBeVisible();
  await waitFor(() => expect(fetchOrgAdminEmailTemplates).toHaveBeenCalledOnce());
});

it("does not leave the usage skeleton when usage is unavailable", async () => {
  vi.mocked(fetchOrgAdminCommunicationUsage).mockRejectedValueOnce(new Error("403"));
  show();
  const usage = await screen.findByRole("progressbar");
  expect(usage).toHaveAttribute("aria-valuenow", "0");
});

it("does not leave the usage skeleton when the module is disabled", async () => {
  vi.mocked(fetchOrgAdminCommunicationSettings).mockResolvedValue({
    ...settings,
    communications_enabled: false,
  } as OrgAdminCommunicationSettings);
  vi.mocked(fetchOrgAdminCommunicationUsage).mockRejectedValueOnce(new Error("403"));
  show();
  expect(await screen.findByText("Modulo non attivo")).toBeVisible();
  const usage = await screen.findByRole("progressbar");
  expect(usage).toHaveAttribute("aria-valuenow", "0");
});
