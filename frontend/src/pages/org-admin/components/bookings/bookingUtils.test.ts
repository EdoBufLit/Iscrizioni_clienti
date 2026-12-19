import { describe, expect, it } from "vitest";
import type { AssociationBooking, OrgAdminBookingEventSeries } from "../../../../lib/api";
import {
  addDaysIso,
  bookingDetailsDraftFromBooking,
  bookingDisplayName,
  bookingStatusChipClass,
  buildDayRail,
  buildHalfHourSlots,
  formatBookingTable,
  formatDateTime,
  formatServiceStatusLabel,
  formatStatusLabel,
  initialsFromName,
  isPendingBookingRequest,
  matchesDayStatusFilter,
  minutesToTime,
  normalizeSection,
  occupancyLabel,
  parseBookingSlotText,
  parsePositiveInt,
  serviceStatusButtonLabel,
  summarizeEventSlots,
} from "./bookingUtils";

const booking = (overrides: Partial<AssociationBooking> = {}) =>
  ({ status: "confirmed", ...overrides }) as AssociationBooking;

describe("booking presentation utilities", () => {
  it("keeps section normalization, date rails and slot helpers deterministic", () => {
    expect(normalizeSection("tables")).toBe("rooms");
    expect(normalizeSection("map")).toBe("map");
    expect(normalizeSection("unknown")).toBe("agenda");
    expect(parsePositiveInt("42")).toBe(42);
    expect(parsePositiveInt("0")).toBeNull();
    expect(parsePositiveInt(null)).toBeNull();
    expect(addDaysIso("2026-12-31", 1)).toBe("2027-01-01");
    expect(buildDayRail("2026-12-30").map((item) => item.dateKey)).toEqual([
      "2026-12-28",
      "2026-12-29",
      "2026-12-30",
      "2026-12-31",
      "2027-01-01",
      "2027-01-02",
      "2027-01-03",
    ]);
    expect(formatDateTime("2026-12-16", "20:30:00")).toContain("20:30");
    expect(parseBookingSlotText("19:30, 20:00; 99:99 20:30")).toEqual(["19:30", "20:00", "20:30"]);
    expect(minutesToTime(1500)).toBe("01:00");
    expect(buildHalfHourSlots("23:00", "00:30")).toEqual(["23:00", "23:30", "00:00", "00:30"]);
  });

  it("keeps status labels, filters and display fallbacks unchanged", () => {
    expect(formatStatusLabel("confirmed")).toBe("Confermata");
    expect(formatStatusLabel("custom_state")).toBe("Custom State");
    expect(formatServiceStatusLabel("pending")).toBe("In attesa");
    expect(serviceStatusButtonLabel("completed")).toBe("Compl.");
    expect(bookingStatusChipClass("unknown")).toBe("booking-status-chip booking-status-chip--neutral");
    expect(isPendingBookingRequest(booking({ status: "confirmed", request_status: "pending" }))).toBe(true);
    expect(matchesDayStatusFilter(booking({ status: "pending" }), "pending")).toBe(true);
    expect(matchesDayStatusFilter(booking({ status: "pending" }), "managed")).toBe(false);
    expect(matchesDayStatusFilter(booking({ status: "completed" }), "all")).toBe(true);
    expect(initialsFromName("Mario Rossi")).toBe("MR");
    expect(initialsFromName("Mario")).toBe("MA");
    expect(occupancyLabel("semi_free")).toBe("Semi-libero");
    expect(formatBookingTable({ room: { name: "Sala A" } as AssociationBooking["room"], table: { name: "T1" } as AssociationBooking["table"] })).toBe("Tavolo T1");
    expect(formatBookingTable({ room: { name: "Sala A" } as AssociationBooking["room"], table: null })).toBe("Sala A");
    expect(formatBookingTable({ room: null, table: null })).toBe("Non assegnato");
  });

  it("keeps booking summaries and quick-edit draft extraction unchanged", () => {
    const linked = booking({
      customer_name: "Prenotazione",
      request_payload_summary: [{ key: "nome", label: "Nome", value: "Giulia Bianchi" }],
    });
    expect(bookingDisplayName(linked)).toBe("Giulia Bianchi");
    const draft = bookingDetailsDraftFromBooking(
      booking({
        customer_name: "Giulia Bianchi",
        customer_email: "giulia@example.com",
        customer_phone: null,
        booking_date: "2026-12-20",
        booking_time: "20:30:00",
        party_size: 4,
        notes: "Tavolo tranquillo",
      }),
    );
    expect(draft).toEqual({
      customer_name: "Giulia Bianchi",
      customer_email: "giulia@example.com",
      customer_phone: "",
      booking_date: "2026-12-20",
      booking_time: "20:30",
      party_size: "4",
      notes: "Tavolo tranquillo",
    });
    const series = {
      is_closed: false,
      time_slots: [
        { time: "20:00", sort_order: 0 },
        { time: "20:30", sort_order: 1 },
        { time: "21:00", sort_order: 2 },
      ],
    } as OrgAdminBookingEventSeries;
    expect(summarizeEventSlots(series)).toContain("ogni 30 minuti");
    expect(summarizeEventSlots({ ...series, is_closed: true } as OrgAdminBookingEventSeries)).toBe("Nessuna prenotazione");
  });
});
