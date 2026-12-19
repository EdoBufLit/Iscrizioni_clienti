import { FormBuilder } from "../../../../components/forms/builder/FormBuilder";
import type { FormWorkspace } from "./useFormWorkspace";

export function FormBuilderTab(workspace: FormWorkspace["builder"]) {
  const {
    builderDraftFields,
    setBuilderDraftFields,
    handleBuilderSaveField,
    handleBuilderDeleteField,
    handleBuilderReorder,
    locked,
    selectedFormId,
    mode,
    formDraft,
  } = workspace;
  return (
    <div className="min-h-[calc(100vh-210px)] overflow-visible">
      <FormBuilder
        fields={builderDraftFields}
        onChange={setBuilderDraftFields}
        onSaveField={handleBuilderSaveField}
        onDeleteField={handleBuilderDeleteField}
        onReorder={handleBuilderReorder}
        locked={locked}
        persistEnabled={Boolean(selectedFormId)}
        mode={mode}
        bookingEnabled={formDraft.booking_enabled}
      />
    </div>
  );
}
