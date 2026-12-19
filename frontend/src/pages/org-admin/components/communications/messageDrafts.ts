import {
  type OrgAdminCampaignAudienceType,
  type OrgAdminCampaignRecipientMode,
  type OrgAdminEmailCampaign,
  type OrgAdminEmailEditorStatus,
  type OrgAdminEmailTemplate,
  type OrgAdminEmailTemplateType,
  type OrgAdminMember,
} from "../../../../lib/api";
import {
  DEFAULT_CAMPAIGN_AUDIENCE,
  DEFAULT_EDITOR_STATUS,
  DEFAULT_RECIPIENT_MODE,
  DEFAULT_TEMPLATE_TYPE,
  ensureMjmlDocument,
  getBuilderInitialMjml,
} from "./emailBuilder";

export type BuilderSnapshot = {
  compiledHtml: string;
  mjmlSource: string;
  bodyText: string;
  grapesjsProjectJson: Record<string, unknown> | null;
};

export type TemplateDraft = {
  id: number | null;
  sourceTemplateId: number | null;
  builderKey: string;
  name: string;
  subject: string;
  templateType: OrgAdminEmailTemplateType;
  linkedFormId: number | null;
  editorStatus: OrgAdminEmailEditorStatus;
  isSystem: boolean;
  isActive: boolean;
  compiledHtml: string;
  mjmlSource: string;
  bodyText: string;
  grapesjsProjectJson: Record<string, unknown> | null;
};

export type CampaignDraft = {
  id: number | null;
  sourceTemplateId: number | null;
  builderKey: string;
  name: string;
  subject: string;
  templateType: OrgAdminEmailTemplateType;
  linkedFormId: number | null;
  audienceType: OrgAdminCampaignAudienceType;
  recipientMode: OrgAdminCampaignRecipientMode;
  memberIds: number[];
  scheduledAt: string;
  editorStatus: OrgAdminEmailEditorStatus;
  compiledHtml: string;
  mjmlSource: string;
  bodyText: string;
  grapesjsProjectJson: Record<string, unknown> | null;
  status: string | null;
};

export function createEditorKey() {
  return `${Date.now()}-${Math.round(Math.random() * 100000)}`;
}

export function emptyTemplateDraft(linkedFormId: number | null = null): TemplateDraft {
  const mjmlSource = getBuilderInitialMjml(DEFAULT_TEMPLATE_TYPE);
  return {
    id: null,
    sourceTemplateId: null,
    builderKey: createEditorKey(),
    name: "",
    subject: "",
    templateType: DEFAULT_TEMPLATE_TYPE,
    linkedFormId,
    editorStatus: DEFAULT_EDITOR_STATUS,
    isSystem: false,
    isActive: true,
    compiledHtml: "",
    mjmlSource,
    bodyText: "",
    grapesjsProjectJson: null,
  };
}

export function emptyCampaignDraft(linkedFormId: number | null = null): CampaignDraft {
  const mjmlSource = getBuilderInitialMjml(DEFAULT_TEMPLATE_TYPE);
  return {
    id: null,
    sourceTemplateId: null,
    builderKey: createEditorKey(),
    name: "",
    subject: "",
    templateType: DEFAULT_TEMPLATE_TYPE,
    linkedFormId,
    audienceType: DEFAULT_CAMPAIGN_AUDIENCE,
    recipientMode: DEFAULT_RECIPIENT_MODE,
    memberIds: [],
    scheduledAt: "",
    editorStatus: DEFAULT_EDITOR_STATUS,
    compiledHtml: "",
    mjmlSource,
    bodyText: "",
    grapesjsProjectJson: null,
    status: "draft",
  };
}

export function mapTemplateToDraft(template: OrgAdminEmailTemplate): TemplateDraft {
  return {
    id: template.id,
    sourceTemplateId: template.id,
    builderKey: createEditorKey(),
    name: template.name || "",
    subject: template.subject || "",
    templateType: template.template_type || DEFAULT_TEMPLATE_TYPE,
    linkedFormId: template.linked_form_id,
    editorStatus: template.editor_status || DEFAULT_EDITOR_STATUS,
    isSystem: Boolean(template.is_system),
    isActive: Boolean(template.is_active),
    compiledHtml: template.compiled_html || template.body_html || "",
    mjmlSource: ensureMjmlDocument(
      template.mjml_source || template.compiled_html || template.body_html || "",
      template.template_type || DEFAULT_TEMPLATE_TYPE,
    ),
    bodyText: template.body_text || "",
    grapesjsProjectJson: template.grapesjs_project_json || null,
  };
}

export function mapCampaignToDraft(campaign: OrgAdminEmailCampaign): CampaignDraft {
  const templateType = campaign.template_type || campaign.source_template?.template_type || DEFAULT_TEMPLATE_TYPE;
  return {
    id: campaign.id,
    sourceTemplateId: campaign.source_template_id ?? campaign.source_template?.id ?? null,
    builderKey: createEditorKey(),
    name: campaign.name || "",
    subject: campaign.subject || "",
    templateType,
    linkedFormId: campaign.linked_form_id,
    audienceType: campaign.audience_type || DEFAULT_CAMPAIGN_AUDIENCE,
    recipientMode: campaign.recipient_mode || DEFAULT_RECIPIENT_MODE,
    memberIds: campaign.selected_member_ids || [],
    scheduledAt: campaign.scheduled_at ? campaign.scheduled_at.slice(0, 16) : "",
    editorStatus: campaign.editor_status || DEFAULT_EDITOR_STATUS,
    compiledHtml: campaign.compiled_html || campaign.body_html || "",
    mjmlSource: ensureMjmlDocument(
      campaign.mjml_source || campaign.compiled_html || campaign.body_html || "",
      templateType,
    ),
    bodyText: campaign.body_text || "",
    grapesjsProjectJson: campaign.grapesjs_project_json || null,
    status: campaign.status,
  };
}

export function serializeTemplateDraft(draft: TemplateDraft) {
  return JSON.stringify({
    id: draft.id,
    sourceTemplateId: draft.sourceTemplateId,
    name: draft.name,
    subject: draft.subject,
    templateType: draft.templateType,
    linkedFormId: draft.linkedFormId,
    editorStatus: draft.editorStatus,
    isSystem: draft.isSystem,
    isActive: draft.isActive,
    compiledHtml: draft.compiledHtml,
    mjmlSource: draft.mjmlSource,
    bodyText: draft.bodyText,
    grapesjsProjectJson: draft.grapesjsProjectJson,
  });
}

export function serializeCampaignDraft(draft: CampaignDraft, selectedMembers: OrgAdminMember[]) {
  const selectedMemberIds =
    draft.recipientMode === "selected_members"
      ? selectedMembers.map((member) => member.id).sort((left, right) => left - right)
      : [];
  return JSON.stringify({
    id: draft.id,
    sourceTemplateId: draft.sourceTemplateId,
    name: draft.name,
    subject: draft.subject,
    templateType: draft.templateType,
    linkedFormId: draft.linkedFormId,
    audienceType: draft.audienceType,
    recipientMode: draft.recipientMode,
    scheduledAt: draft.scheduledAt,
    editorStatus: draft.editorStatus,
    compiledHtml: draft.compiledHtml,
    mjmlSource: draft.mjmlSource,
    bodyText: draft.bodyText,
    grapesjsProjectJson: draft.grapesjsProjectJson,
    status: draft.status,
    memberIds: selectedMemberIds,
  });
}

export function templateDraftHasMeaningfulContent(draft: TemplateDraft) {
  return Boolean(
    draft.name.trim() ||
      draft.subject.trim() ||
      draft.compiledHtml.trim() ||
      draft.bodyText.trim() ||
      draft.grapesjsProjectJson ||
      draft.sourceTemplateId ||
      draft.linkedFormId,
  );
}

export function campaignDraftHasMeaningfulContent(draft: CampaignDraft, selectedMembers: OrgAdminMember[]) {
  return Boolean(
    draft.name.trim() ||
      draft.subject.trim() ||
      draft.compiledHtml.trim() ||
      draft.bodyText.trim() ||
      draft.grapesjsProjectJson ||
      draft.sourceTemplateId ||
      draft.linkedFormId ||
      draft.scheduledAt ||
      selectedMembers.length > 0,
  );
}
