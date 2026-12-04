import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router-dom";
import { expect, test, vi } from "vitest";
import { fetchAffiliationNotices, markAffiliationNoticeRead } from "../../../lib/superAdminAffiliationNotifications";
import AffiliationNotificationBell from "./AffiliationNotificationBell";

vi.mock("../../../lib/superAdminAffiliationNotifications", () => ({
  fetchAffiliationNotices: vi.fn(),
  markAffiliationNoticeRead: vi.fn(),
}));

function Location() {
  const { pathname, search } = useLocation();
  return <output>{pathname}{search}</output>;
}

test("shows unpaid affiliation notices and opens the application after marking it read", async () => {
  const item = {
    id: 21,
    application_id: 17,
    organization_name: "Associazione di prova",
    payment_status: "payment_under_review",
    created_at: "2026-12-04T10:00:00+00:00",
    is_read: false,
  };
  vi.mocked(fetchAffiliationNotices).mockImplementation(async () => ({
    unread_count: item.is_read ? 0 : 1,
    items: [{ ...item }],
  }));
  vi.mocked(markAffiliationNoticeRead).mockImplementation(async () => {
    item.is_read = true;
  });
  render(<MemoryRouter><AffiliationNotificationBell /><Location /></MemoryRouter>);

  fireEvent.click(await screen.findByRole("button", { name: "Notifiche: 1 da leggere" }));
  expect(screen.getByRole("dialog", { name: "Notifiche di affiliazione" })).toBeVisible();
  expect(screen.getByText("Inviata senza pagamento confermato")).toBeVisible();
  fireEvent.click(screen.getByRole("button", { name: /Associazione di prova/ }));

  expect(await screen.findByText("/super-admin/affiliazioni?applicationId=17")).toBeVisible();
  expect(markAffiliationNoticeRead).toHaveBeenCalledOnce();
  expect(markAffiliationNoticeRead).toHaveBeenCalledWith(21);
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Notifiche" })).toBeVisible();
});
