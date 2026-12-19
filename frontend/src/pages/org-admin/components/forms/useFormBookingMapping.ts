import { useMemo, useEffect, type Dispatch, type SetStateAction } from "react";
import type { AssociationFormField, AssociationFormFieldType, OrgAdminBookingEventSeries } from "../../../../lib/api";
import { createFieldFromPaletteItem, isBookingBlockField, type BuilderField } from "../../../../components/forms/builder/utils";
import type { BookingMappingTarget } from "./formWorkspaceTypes";
import { BOOKING_BLOCK_MAPPING_VALUE, type emptyFormDraft } from "./formWorkspaceUtils";

export function useFormBookingMapping(
  sortedFields: AssociationFormField[],
  formDraft: ReturnType<typeof emptyFormDraft>,
  setFormDraft: Dispatch<SetStateAction<ReturnType<typeof emptyFormDraft>>>,
  bookingEventSeries: OrgAdminBookingEventSeries[],
  setBuilderDraftFields: Dispatch<SetStateAction<BuilderField[]>>,
) {
  const bookingMappingFieldOptions = useMemo(
    () =>
      sortedFields
        .filter((field) => !isBookingBlockField(field))
        .map((field) => ({
          value: field.field_key,
          label: `${field.label} (${field.field_key})`,
          fieldType: field.field_type,
        })),
    [sortedFields],
  );
  const hasBookingBlockField = useMemo(
    () => sortedFields.some((field) => isBookingBlockField(field)),
    [sortedFields],
  );
  const bookingBlockMappingActive = useMemo(
    () =>
      formDraft.booking_field_mapping?.booking_date === BOOKING_BLOCK_MAPPING_VALUE
      || formDraft.booking_field_mapping?.booking_time === BOOKING_BLOCK_MAPPING_VALUE,
    [formDraft.booking_field_mapping],
  );
  const bookingSelectableSeries = useMemo(
    () => bookingEventSeries.filter((item) => item.is_active !== false && !item.is_closed),
    [bookingEventSeries],
  );
  const selectedBookingSeriesIds = useMemo(
    () => new Set((formDraft.booking_event_series_ids || []).map((value) => Number(value)).filter((value) => Number.isFinite(value))),
    [formDraft.booking_event_series_ids],
  );
  const selectedBookingSeriesCount = useMemo(
    () => bookingSelectableSeries.filter((item) => selectedBookingSeriesIds.has(item.id)).length,
    [bookingSelectableSeries, selectedBookingSeriesIds],
  );

  function syncBookingFieldMapping(target: BookingMappingTarget, fieldKey: string) {
    setFormDraft((current) => {
      const nextMapping = { ...current.booking_field_mapping };
      const isDateOrTime = target === "booking_date" || target === "booking_time";
      if (isDateOrTime && fieldKey === BOOKING_BLOCK_MAPPING_VALUE) {
        nextMapping.booking_date = BOOKING_BLOCK_MAPPING_VALUE;
        nextMapping.booking_time = BOOKING_BLOCK_MAPPING_VALUE;
      } else {
        nextMapping[target] = fieldKey;
        if (isDateOrTime) {
          const sibling = target === "booking_date" ? "booking_time" : "booking_date";
          if (nextMapping[sibling] === BOOKING_BLOCK_MAPPING_VALUE) nextMapping[sibling] = "";
        }
      }
      return { ...current, booking_field_mapping: nextMapping };
    });
  }

  function toggleBookingSeriesSelection(seriesId: number, checked: boolean) {
    setFormDraft((current) => {
      const currentIds = (current.booking_event_series_ids || [])
        .map((value) => Number(value))
        .filter((value) => Number.isFinite(value));
      const nextIds = checked
        ? Array.from(new Set([...currentIds, seriesId]))
        : currentIds.filter((value) => value !== seriesId);
      return { ...current, booking_event_series_ids: nextIds };
    });
  }

  function ensureBookingBlockInDraft() {
    setBuilderDraftFields((current) => {
      if (current.some((field) => isBookingBlockField(field))) return current;
      return [...current, createFieldFromPaletteItem("booking_block", "Prenotazione")];
    });
  }

  useEffect(() => {
    if (!formDraft.booking_enabled || (bookingMappingFieldOptions.length === 0 && !hasBookingBlockField)) return;
    const byType = (fieldType: AssociationFormFieldType) =>
      bookingMappingFieldOptions.find((option) => option.fieldType === fieldType)?.value || "";
    const validKeys = new Set(bookingMappingFieldOptions.map((option) => option.value));
    if (hasBookingBlockField) validKeys.add(BOOKING_BLOCK_MAPPING_VALUE);
    setFormDraft((current) => {
      const currentMapping = current.booking_field_mapping || {};
      const nextMapping = { ...currentMapping };
      let nextDynamicEventsEnabled = current.booking_dynamic_events_enabled;
      let changed = false;
      if (current.booking_dynamic_events_enabled && hasBookingBlockField) {
        if (nextMapping.booking_date !== BOOKING_BLOCK_MAPPING_VALUE) {
          nextMapping.booking_date = BOOKING_BLOCK_MAPPING_VALUE;
          changed = true;
        }
        if (nextMapping.booking_time !== BOOKING_BLOCK_MAPPING_VALUE) {
          nextMapping.booking_time = BOOKING_BLOCK_MAPPING_VALUE;
          changed = true;
        }
        nextDynamicEventsEnabled = false;
        changed = true;
      }
      const setIfMissingOrDeleted = (target: BookingMappingTarget, value: string) => {
        if (!value) return;
        const currentValue = nextMapping[target] || "";
        if (!currentValue || !validKeys.has(currentValue)) {
          nextMapping[target] = value;
          changed = true;
        }
      };
      setIfMissingOrDeleted("customer_email", byType("email"));
      setIfMissingOrDeleted("customer_phone", byType("phone"));
      setIfMissingOrDeleted("booking_date", byType("date"));
      setIfMissingOrDeleted("booking_time", byType("time"));
      return changed ? { ...current, booking_field_mapping: nextMapping, booking_dynamic_events_enabled: nextDynamicEventsEnabled } : current;
    });
  }, [bookingMappingFieldOptions, formDraft.booking_enabled, hasBookingBlockField]);

  return {
    bookingMappingFieldOptions,
    hasBookingBlockField,
    bookingBlockMappingActive,
    bookingSelectableSeries,
    selectedBookingSeriesIds,
    selectedBookingSeriesCount,
    syncBookingFieldMapping,
    toggleBookingSeriesSelection,
    ensureBookingBlockInDraft,
  };
}
