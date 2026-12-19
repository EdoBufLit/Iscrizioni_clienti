// Extracted from OrgAdminBookings.tsx during Phase 5; behavior unchanged.

export type SectionTab = "agenda" | "events" | "rooms" | "tables" | "map";

export type DayStatusFilter = "pending" | "managed" | "all";

export type BookingManagementOverlay = "event" | "room" | "table" | null;

export type BookingDetailsUpdate = {
  customer_name: string;
  customer_email: string | null;
  customer_phone: string | null;
  booking_date: string | null;
  booking_time: string | null;
  party_size: number | null;
  notes: string | null;
};

export type BookingDetailsDraft = {
  customer_name: string;
  customer_email: string;
  customer_phone: string;
  booking_date: string;
  booking_time: string;
  party_size: string;
  notes: string;
};
