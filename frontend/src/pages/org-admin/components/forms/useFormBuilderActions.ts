import type { Dispatch, SetStateAction } from "react";
import { useToast } from "../../../../components/ui/ToastProvider";
import { decodeField, encodeField, type BuilderField } from "../../../../components/forms/builder/utils";
import {
  createOrgAdminFormField, updateOrgAdminFormField, deleteOrgAdminFormField, fetchOrgAdminForm,
  type AssociationForm, type AssociationFormSummary,
} from "../../../../lib/api";
import { decodeBuilderFields, removeAssociationFormField, upsertAssociationFormField } from "./formWorkspaceUtils";

type BuilderOptions = {
  locked: boolean;
  selectedFormId: number | null;
  selectedForm: AssociationForm | null;
  setSelectedForm: Dispatch<SetStateAction<AssociationForm | null>>;
  setForms: Dispatch<SetStateAction<AssociationFormSummary[]>>;
  setBuilderDraftFields: Dispatch<SetStateAction<BuilderField[]>>;
};

export function useFormBuilderActions({
  locked, selectedFormId, selectedForm, setSelectedForm, setForms, setBuilderDraftFields,
}: BuilderOptions) {
  const { showToast } = useToast();

  async function handleBuilderSaveField(builderField: BuilderField, nextBuilderFields: BuilderField[]) {
    if (!selectedFormId || locked) return;
    const isNew = builderField.id < 0;
    const currentFields = nextBuilderFields;
    const index = currentFields.findIndex(
      (field) => field.key === builderField.key || (builderField.id > 0 && field.id === builderField.id),
    );
    const orderIndex = index >= 0 ? index : currentFields.length;
    const sortOrder = (orderIndex + 1) * 10;

    const payload = encodeField(builderField, sortOrder);

    try {
      const response = isNew
        ? await createOrgAdminFormField(selectedFormId, payload)
        : await updateOrgAdminFormField(selectedFormId, builderField.id, payload);

      if (isNew) {
        const savedBuilderField = decodeField(response.field);
        setBuilderDraftFields((current) =>
          current.map((field) =>
            field.key === builderField.key
              ? {
                  ...field,
                  id: savedBuilderField.id,
                  key: savedBuilderField.key,
                  type: savedBuilderField.type,
                }
              : field,
          ),
        );
      }

      setSelectedForm((current) => {
        if (!current || current.id !== selectedFormId) return current;
        return {
          ...current,
          fields: upsertAssociationFormField(current.fields || [], response.field),
        };
      });

      setForms((current) =>
        current.map((item) =>
          item.id === selectedFormId
            ? {
                ...item,
                field_count: item.field_count + (selectedForm?.fields.some((field) => field.id === response.field.id) ? 0 : 1),
              }
            : item,
        ),
      );

    } catch (err) {
      showToast({ tone: "error", title: "Errore salvataggio", message: err instanceof Error ? err.message : "Impossibile salvare il campo" });
    }
  }

  async function handleBuilderDeleteField(id: number) {
    if (!selectedFormId || locked || id < 0) return;
    try {
      await deleteOrgAdminFormField(selectedFormId, id);
      setBuilderDraftFields((current) => current.filter((field) => field.id !== id));
      setSelectedForm((current) => {
        if (!current || current.id !== selectedFormId) return current;
        return {
          ...current,
          fields: removeAssociationFormField(current.fields || [], id),
        };
      });
      setForms((current) =>
        current.map((item) =>
          item.id === selectedFormId
            ? {
                ...item,
                field_count: Math.max(0, item.field_count - 1),
              }
            : item,
        ),
      );
    } catch (err) {
      showToast({ tone: "error", title: "Errore eliminazione", message: err instanceof Error ? err.message : "Impossibile eliminare il campo" });
    }
  }

  async function handleBuilderReorder(builderFields: BuilderField[]) {
    if (!selectedFormId || locked) return;
    try {
      await Promise.all(
        builderFields.map((bf, index) => {
          if (bf.id < 0) return Promise.resolve(); // Should not happen during reorder of existing
          const payload = encodeField(bf, (index + 1) * 10);
          return updateOrgAdminFormField(selectedFormId!, bf.id, payload);
        })
      );
      const detail = await fetchOrgAdminForm(selectedFormId);
      setSelectedForm(detail.form);
      setBuilderDraftFields(decodeBuilderFields(detail.form));
      setForms((current) => current.map((item) => (item.id === detail.form.id ? detail.form : item)));
    } catch (err) {
      showToast({ tone: "error", title: "Errore riordino", message: err instanceof Error ? err.message : "Impossibile riordinare i campi" });
    }
  }

  return { handleBuilderSaveField, handleBuilderDeleteField, handleBuilderReorder };
}
