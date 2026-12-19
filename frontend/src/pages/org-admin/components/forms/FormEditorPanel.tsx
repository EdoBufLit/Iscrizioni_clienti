import { FormDesignTab } from "./FormDesignTab";
import { editorTabIcon } from "./formWorkspacePresentation";
import type { EditorTab } from "./formWorkspaceTypes";
import { editorTabs } from "./formWorkspaceUtils";
import MobileScrollTabs from "../../../../components/ui/MobileScrollTabs";
import type { FormWorkspace } from "./useFormWorkspace";
import { FormBuilderTab } from "./FormBuilderTab";
import { FormSettingsTab } from "./FormSettingsTab";
import { FormSubmissionsTab } from "./FormSubmissionsTab";

export function FormEditorPanel(
  workspace: Pick<FormWorkspace, "editorPanel" | "builder" | "settings" | "responses">,
) {
  const {
    isEditorOpen,
    resetEditorState,
    selectedFormId,
    formDraft,
    selectedForm,
    selectedFormUrl,
    setRealPreviewOpen,
    handleSaveForm,
    savingForm,
    locked,
    showToast,
    isMobile,
    activeTab,
    handleEditorTabChange,
    handleDeleteForm,
    syncFormDraft,
    previewForm,
    previewValues,
  } = workspace.editorPanel;
  const designTab = (
    <FormDesignTab
      locked={locked}
      formDraft={formDraft}
      syncFormDraft={syncFormDraft}
      previewForm={previewForm}
      previewValues={previewValues}
    />
  );

  return (
    <>
      {isEditorOpen && (
        <section className="space-y-5 rounded-[1.7rem] border border-[#e7dfd1] bg-[#fbf8f2] p-4 md:p-6">
          <div className="rounded-[1.5rem] border border-[#eadfce] bg-white px-5 py-4 shadow-[0_18px_36px_-28px_rgba(15,23,42,0.18)]">
            <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
              <div className="flex items-start gap-3">
                <button
                  onClick={resetEditorState}
                  className="inline-flex h-11 w-11 items-center justify-center rounded-[1rem] border border-[#ded5c8] bg-[#faf7ef] text-[#5d6a70] transition hover:border-[#c7baa8] hover:text-[#182126]"
                  title="Torna alla lista"
                >
                  <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M10 19l-7-7m0 0l7-7m-7 7h18"
                    />
                  </svg>
                </button>
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-[1.35rem] font-semibold tracking-tight text-[#182126]">
                      {selectedFormId ? formDraft.title || selectedForm?.title || "Senza titolo" : "Nuovo form"}
                    </h2>
                    <span
                      className={`inline-flex rounded-full px-2.5 py-1 text-[10px] font-bold uppercase tracking-[0.18em] ${formDraft.is_active ? "bg-success-soft text-success" : "bg-[#f7f0da] text-[#9b6b09]"}`}
                    >
                      {formDraft.is_active ? "Pubblicato" : "Bozza"}
                    </span>
                  </div>
                  {selectedFormUrl ? (
                    <a
                      href={selectedFormUrl}
                      target="_blank"
                      rel="noreferrer"
                      className="mt-1 inline-flex items-center gap-1 text-xs font-medium text-[#2446c7] hover:underline"
                    >
                      {selectedFormUrl}
                      <svg className="h-3 w-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"
                        />
                      </svg>
                    </a>
                  ) : null}
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  className="inline-flex h-10 items-center justify-center gap-2 rounded-[0.95rem] border border-[#d9d2c6] bg-white px-4 text-sm font-medium text-[#182126] transition hover:border-[#c4b9a8] hover:bg-[#faf7ef]"
                  onClick={() => setRealPreviewOpen(true)}
                >
                  <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9">
                    <path d="M1.5 12S5.5 5.5 12 5.5 22.5 12 22.5 12 18.5 18.5 12 18.5 1.5 12 1.5 12Z" />
                    <circle cx="12" cy="12" r="3" />
                  </svg>
                  Anteprima
                </button>
                <button
                  className="inline-flex h-10 items-center justify-center rounded-[0.95rem] bg-[#1e3a8a] px-4 text-sm font-semibold text-white transition hover:bg-[#162b66] disabled:cursor-not-allowed disabled:opacity-60"
                  type="button"
                  onClick={() => void handleSaveForm()}
                  disabled={savingForm || locked}
                >
                  {savingForm ? "Salvataggio..." : "Salva modifiche"}
                </button>
              </div>
            </div>

            {selectedFormId ? (
              <div className="mt-4 border-t border-[#eee7db] pt-4">
                <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
                  <div>
                    <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#8a948d]">
                      Integrazioni campagne
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <a
                      className="inline-flex h-10 items-center justify-center gap-2 rounded-[0.95rem] border border-[#d9d2c6] bg-white px-4 text-sm font-medium text-[#182126] transition hover:border-[#c4b9a8] hover:bg-[#faf7ef]"
                      href={`/org-admin/communications?tab=campagne&mode=create&intent=form_invite&formId=${selectedFormId}`}
                    >
                      <svg
                        className="h-4 w-4"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="1.9"
                      >
                        <rect x="3.75" y="6" width="16.5" height="12" rx="2.25" />
                        <path d="M4.5 7l7.05 5.1a.75.75 0 00.9 0L19.5 7" />
                      </svg>
                      Crea invito email
                    </a>
                    <button
                      type="button"
                      className="inline-flex h-10 items-center justify-center gap-2 rounded-[0.95rem] border border-[#d9d2c6] bg-white px-4 text-sm font-medium text-[#182126] transition hover:border-[#c4b9a8] hover:bg-[#faf7ef]"
                      onClick={() => {
                        if (!selectedFormUrl) return;
                        navigator.clipboard.writeText(selectedFormUrl);
                        showToast({
                          title: "Link copiato",
                          message: "Il link pubblico del modulo è stato copiato negli appunti.",
                          tone: "success",
                        });
                      }}
                    >
                      <svg
                        className="h-4 w-4"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="1.9"
                      >
                        <rect x="9" y="9" width="10" height="10" rx="2" />
                        <rect x="5" y="5" width="10" height="10" rx="2" />
                      </svg>
                      Copia link pubblico
                    </button>
                  </div>
                </div>
              </div>
            ) : null}
          </div>

          {isMobile ? (
            <MobileScrollTabs
              tabs={editorTabs.map((tab) => ({
                key: tab.key,
                label: tab.label,
                icon: editorTabIcon(tab.key),
              }))}
              active={activeTab}
              onChange={(key) => handleEditorTabChange(key as EditorTab)}
            />
          ) : (
            <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
              {editorTabs.map((tab) => (
                <button
                  key={tab.key}
                  type="button"
                  onClick={() => handleEditorTabChange(tab.key)}
                  className={`rounded-[1.15rem] border px-4 py-4 text-left transition ${
                    activeTab === tab.key
                      ? "border-[#1e3a8a] bg-[#1e3a8a] text-white shadow-[0_18px_36px_-24px_rgba(30,58,138,0.45)]"
                      : "border-[#e5dccd] bg-white text-[#182126] hover:border-[#cdbfa8] hover:bg-[#faf7ef]"
                  }`}
                >
                  <div className="flex items-center gap-3">
                    <span
                      className={`inline-flex h-9 w-9 items-center justify-center rounded-[0.95rem] ${activeTab === tab.key ? "bg-white/12 text-white" : "bg-[#f4efe4] text-[#425359]"}`}
                    >
                      {editorTabIcon(tab.key)}
                    </span>
                    <div>
                      <p className="text-sm font-semibold">{tab.label}</p>
                      <p
                        className={`mt-1 text-[11px] ${activeTab === tab.key ? "text-white/72" : "text-[#7a8485]"}`}
                      >
                        {tab.hint}
                      </p>
                    </div>
                  </div>
                </button>
              ))}
            </div>
          )}

          <div className="flex items-center justify-end">
            {selectedForm ? (
              <button
                className="rounded-[0.95rem] border border-rose-200 bg-white px-4 py-2 text-xs font-bold uppercase tracking-[0.16em] text-rose-600 transition hover:bg-rose-50"
                type="button"
                onClick={handleDeleteForm}
                disabled={locked}
              >
                Elimina form
              </button>
            ) : null}
          </div>

          <div className="overflow-hidden">
            {activeTab === "builder" ? <FormBuilderTab {...workspace.builder} /> : null}
            {activeTab === "design" ? designTab : null}
            {activeTab === "settings" ? <FormSettingsTab {...workspace.settings} /> : null}
            {activeTab === "responses" ? <FormSubmissionsTab {...workspace.responses} /> : null}
          </div>
        </section>
      )}
    </>
  );
}
