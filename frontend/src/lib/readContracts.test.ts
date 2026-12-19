import { expectTypeOf, it } from "vitest";
import type { fetchOrgAdminBookingSummary, fetchOrgAdminBookingsAgendaDay, fetchOrgAdminBookingsAgendaWeek, fetchOrgAdminBooking, fetchOrgAdminBookings } from "./api/bookings";
import type { OrgAdminCommunicationSettings, OrgAdminCommunicationUsage } from "./api/communications";
import type { OrgAdminMembersResponse } from "./api/members";
import type { OrgAdminMetrics } from "./api/metrics";
import type { BookingDay, BookingWeek, BookingDetail, BookingPage, AgendaSummary, CommunicationSettings, CommunicationUsage, DashboardMetrics, MembersPage } from "./readContracts.generated";

it("allows each documented wire payload wherever the API facade promises a result", () => {
  expectTypeOf<MembersPage>().toMatchTypeOf<OrgAdminMembersResponse>();
  expectTypeOf<DashboardMetrics>().toMatchTypeOf<OrgAdminMetrics>();
  expectTypeOf<CommunicationSettings>().toMatchTypeOf<OrgAdminCommunicationSettings>();
  expectTypeOf<CommunicationUsage>().toEqualTypeOf<OrgAdminCommunicationUsage>();
  expectTypeOf<BookingDay>().toMatchTypeOf<Awaited<ReturnType<typeof fetchOrgAdminBookingsAgendaDay>>>();
  expectTypeOf<BookingWeek>().toMatchTypeOf<Awaited<ReturnType<typeof fetchOrgAdminBookingsAgendaWeek>>>();
  expectTypeOf<BookingDetail>().toMatchTypeOf<Awaited<ReturnType<typeof fetchOrgAdminBooking>>>();
  expectTypeOf<BookingPage>().toMatchTypeOf<Awaited<ReturnType<typeof fetchOrgAdminBookings>>>();
  expectTypeOf<AgendaSummary>().toEqualTypeOf<Awaited<ReturnType<typeof fetchOrgAdminBookingSummary>>>();
});
