import { act, renderHook } from "@testing-library/react";
import { useState } from "react";
import { expect, it } from "vitest";
import type { BuilderField } from "../../../../components/forms/builder/utils";
import type { AssociationFormField, OrgAdminBookingEventSeries } from "../../../../lib/api";
import { BOOKING_BLOCK_MAPPING_VALUE, emptyFormDraft } from "./formWorkspaceUtils";
import { useFormBookingMapping } from "./useFormBookingMapping";

it("ripara i riferimenti eliminati conservando il campo selezionato e le serate attive", () => {
  const fields = [
    { field_key: "mail", field_type: "email", label: "Email" },
    { field_key: "mobile", field_type: "phone", label: "Cellulare" },
    { field_key: "ufficio", field_type: "phone", label: "Ufficio" },
  ] as AssociationFormField[];
  const series = [
    { id: 1, is_active: true, is_closed: false },
    { id: 2, is_active: true, is_closed: true },
  ] as OrgAdminBookingEventSeries[];
  const { result } = renderHook(() => {
    const [draft, setDraft] = useState({
      ...emptyFormDraft(),
      booking_enabled: true,
      booking_event_series_ids: [1, 2],
      booking_field_mapping: { customer_email: "rimosso", customer_phone: "ufficio" } as Record<string, string>,
    });
    const [builderDraftFields, setBuilderDraftFields] = useState<BuilderField[]>([]);
    const mapping = useFormBookingMapping(fields, draft, setDraft, series, setBuilderDraftFields);
    return { draft, mapping, builderDraftFields };
  });
  expect(result.current.draft.booking_field_mapping).toEqual({ customer_email: "mail", customer_phone: "ufficio" });
  expect(result.current.mapping.selectedBookingSeriesCount).toBe(1);
});

it("mantiene sincronizados los campi data/ora e aggiunge il blocco prenotazione una sola volta", () => {
  const { result } = renderHook(() => {
    const [draft, setDraft] = useState(emptyFormDraft());
    const [builderDraftFields, setBuilderDraftFields] = useState<BuilderField[]>([]);
    const mapping = useFormBookingMapping([], draft, setDraft, [], setBuilderDraftFields);
    return { draft, mapping, builderDraftFields };
  });

  act(() => {
    result.current.mapping.syncBookingFieldMapping("booking_date", BOOKING_BLOCK_MAPPING_VALUE);
    result.current.mapping.ensureBookingBlockInDraft();
    result.current.mapping.ensureBookingBlockInDraft();
  });

  expect(result.current.draft.booking_field_mapping).toEqual({
    booking_date: BOOKING_BLOCK_MAPPING_VALUE,
    booking_time: BOOKING_BLOCK_MAPPING_VALUE,
  });
  expect(result.current.builderDraftFields).toHaveLength(1);
  expect(result.current.builderDraftFields[0].type).toBe("booking_block");
});
