import type { OrgAdminFormsWorkspaceProps } from "./components/forms/formWorkspaceTypes";
import { useFormWorkspace } from "./components/forms/useFormWorkspace";
import { FormCatalog } from "./components/forms/FormCatalog";
import { FormEditorPanel } from "./components/forms/FormEditorPanel";
import { FormWorkspaceDialogs } from "./components/forms/FormWorkspaceDialogs";

export function OrgAdminFormsWorkspace(options: OrgAdminFormsWorkspaceProps) {
  const workspace = useFormWorkspace(options);
  const { embedded, isEditorOpen, error, locked, lockedMessage } = workspace.page;
  return (
    <div className={embedded ? "" : isEditorOpen ? "w-full" : "container-shell py-8 md:py-10"}>
      <div className={`${embedded ? "space-y-6" : isEditorOpen ? "w-full" : "mx-auto max-w-[92rem] space-y-6"}`}>
        {error ? (
          <div className="rounded-[1.25rem] bg-rose-50/50 p-4 text-sm font-medium text-rose-700 ring-1 ring-inset ring-rose-500/20">
            {error}
          </div>
        ) : null}
        {locked ? (
          <div className="rounded-[1.25rem] bg-amber-50/50 p-5 text-sm text-amber-900 ring-1 ring-inset ring-amber-500/20">
            <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-amber-700">Workflow bloccato</p>
            <p className="mt-1.5 font-medium">{lockedMessage}</p>
          </div>
        ) : null}

        <FormCatalog {...workspace.catalog} />
        <FormEditorPanel
          editorPanel={workspace.editorPanel}
          builder={workspace.builder}
          settings={workspace.settings}
          responses={workspace.responses}
        />
        <FormWorkspaceDialogs {...workspace.dialogs} />
      </div>
    </div>
  );
}

const OrgAdminForms = () => (
  <div className="bg-[#f8f9fa] min-h-screen pb-10">
    <OrgAdminFormsWorkspace />
  </div>
);

export default OrgAdminForms;
