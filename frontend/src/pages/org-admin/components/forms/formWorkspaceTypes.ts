// Extracted from OrgAdminForms.tsx during Phase 5; behavior unchanged.
import type { OrgAdminEmailTemplate } from "../../../../lib/api";

export type EditorTab = "builder" | "design" | "settings" | "responses";

export type PageStyleOption = "editorial" | "minimal" | "spotlight";

export type BookingMappingTarget =
  | "customer_name"
  | "customer_email"
  | "customer_phone"
  | "booking_date"
  | "booking_time"
  | "party_size"
  | "notes";

export type UserConfirmationEmailDraft = {
  id: number | null;
  sourceTemplateId: number | null;
  isSystemSource: boolean;
  name: string;
  subject: string;
  bodyText: string;
};

export type UserConfirmationPreview = {
  subject: string;
  bodyHtml: string | null;
  bodyText: string | null;
};

export type OrgAdminFormsWorkspaceProps = {
  embedded?: boolean;
  locked?: boolean;
  lockedMessage?: string;
  availableTemplates?: OrgAdminEmailTemplate[];
  mode?: "forms" | "surveys";
};


type FormDraft = ReturnType<typeof import("./formWorkspaceUtils").emptyFormDraft>;

export type FormDraftEditorProps = {
  formDraft: FormDraft;
  syncFormDraft: <K extends keyof FormDraft>(key: K, value: FormDraft[K]) => void;
};
