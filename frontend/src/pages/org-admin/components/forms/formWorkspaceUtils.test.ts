import { describe, expect, it } from "vitest";
import type { AssociationFormField, OrgAdminBookingEventSeries } from "../../../../lib/api";
import {
  buildFieldPayload,
  buildPreviewValues,
  createSeededFormDraft,
  defaultUserConfirmationEmailDraft,
  derivePublicSlug,
  emptyFieldDraft,
  emptyFormDraft,
  formatBookingSeriesSlots,
  formatBookingSeriesWhen,
  normalizeEditorTab,
  serializeFormDraft,
  slugifyKey,
  stripHtmlToText,
  submissionStatusLabel,
  submissionTone,
} from "./formWorkspaceUtils";

describe("form workspace utilities", () => {
  it("keeps slug and status helpers unchanged", () => {
    expect(slugifyKey("Nuovo Campo È")).toBe("nuovo_campo_e");
    expect(derivePublicSlug("Nuovo Form 2026!")).toBe("nuovo-form-2026");
    expect(normalizeEditorTab("responses")).toBe("responses");
    expect(normalizeEditorTab("unknown")).toBe("builder");
    expect(submissionStatusLabel("CONFIRMED")).toEqual({
      label: "Confermata",
      className: "bg-success-soft text-success ring-1 ring-inset ring-success/30",
    });
    expect(submissionTone("rejected")).toBe("danger");
    expect(submissionTone("unknown")).toBe("muted");
    expect(stripHtmlToText("<p>Ciao<br/>mondo &amp; amici</p>")).toBe("Ciao\nmondo & amici");
  });

  it("keeps seeded drafts, serialization and preview values unchanged", () => {
    expect(emptyFormDraft()).toMatchObject({
      title: "",
      accent_color: "#2446c7",
      page_style: "editorial",
      visibility: "public",
      form_type: "generic",
    });
    const survey = createSeededFormDraft("surveys");
    expect(survey).toMatchObject({
      title: "Nuovo sondaggio",
      submit_button_text: "Invia sondaggio",
      form_type: "survey",
      public_slug: "nuovo-sondaggio",
    });
    expect(serializeFormDraft(survey)).toBe(JSON.stringify(survey));
    const fields = [
      { field_key: "email", field_type: "email", options: [] },
      { field_key: "consenso", field_type: "consent", options: [] },
      { field_key: "scelta", field_type: "select", options: ["A", "B"] },
      { field_key: "note", field_type: "long_text", options: [] },
    ] as AssociationFormField[];
    expect(buildPreviewValues(fields)).toEqual({
      email: "mario@example.com",
      consenso: true,
      scelta: "A",
      note: "Anteprima contenuto",
    });
    const draft = emptyFieldDraft(null, "select");
    expect(draft).toMatchObject({
      field_key: "select",
      field_type: "select",
      options_text: "Opzione 1, Opzione 2",
    });
    expect(buildFieldPayload(draft)).toMatchObject({
      field_key: "select",
      field_type: "select",
      sort_order: 10,
      options: "Opzione 1, Opzione 2",
    });
  });

  it("keeps booking series formatting and default confirmation email unchanged", () => {
    const series = {
      recurrence_type: "weekly",
      weekday: 2,
      specific_date: null,
      event_date: null,
      is_closed: false,
      time_slots: [{ time: "20:00" }, { time: "21:30" }],
    } as OrgAdminBookingEventSeries;
    expect(formatBookingSeriesWhen(series)).toBe("Mercoledi");
    expect(formatBookingSeriesSlots(series)).toBe("20:00, 21:30");
    expect(formatBookingSeriesSlots({ ...series, is_closed: true } as OrgAdminBookingEventSeries)).toBe("Chiusura");
    const draft = defaultUserConfirmationEmailDraft("");
    expect(draft.name).toBe("{{titolo_form}} - conferma utente");
    expect(draft.subject).toBe("Conferma invio: {{titolo_form}}");
  });
});
