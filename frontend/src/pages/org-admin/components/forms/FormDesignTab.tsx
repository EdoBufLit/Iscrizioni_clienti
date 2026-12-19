import type { FormDraftEditorProps } from "./formWorkspaceTypes";
import { fontPresetOptions, inputClass, labelClass, pageStyleOptions } from "./formWorkspaceUtils";
import { ImageUpload } from "../../../../components/forms/builder/ImageUpload";
import { FormPublicCanvas } from "../../../../components/forms/FormPublicCanvas";

type Props = FormDraftEditorProps & {
  locked: boolean;
  previewForm: React.ComponentProps<typeof FormPublicCanvas>["form"];
  previewValues: Record<string, unknown>;
};

export function FormDesignTab({
  locked,
  formDraft,
  syncFormDraft,
  previewForm,
  previewValues,
}: Props) {
  return (
    <div className="grid gap-6 lg:grid-cols-[380px_1fr] h-[calc(100vh-280px)]">
      <div className="space-y-6 overflow-y-auto pr-2 custom-scrollbar pb-10">
        <div className="rounded-[1.25rem] border border-neutral-200 bg-white p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-neutral-900 mb-4">Contenuto hero</h3>
          <div className="space-y-4">
            <label className={labelClass}>
              Titolo principale
              <input
                className={inputClass}
                disabled={locked}
                value={formDraft.title}
                onChange={(event) => syncFormDraft("title", event.target.value)}
                placeholder="Titolo della pagina"
              />
            </label>
            <label className={labelClass}>
              Sottotitolo / descrizione
              <textarea
                className={`${inputClass} min-h-[100px] resize-none`}
                disabled={locked}
                value={formDraft.description}
                onChange={(event) => syncFormDraft("description", event.target.value)}
                placeholder="Descrizione o istruzioni..."
              />
            </label>
            <label className={labelClass}>
              Messaggio di successo
              <textarea
                className={`${inputClass} min-h-[80px] resize-none`}
                disabled={locked}
                value={formDraft.success_message}
                onChange={(event) => syncFormDraft("success_message", event.target.value)}
                placeholder="Messaggio mostrato dopo l'invio"
              />
            </label>
          </div>
        </div>

        <div className="rounded-[1.25rem] border border-neutral-200 bg-white p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-neutral-900 mb-4">Branding e Immagini</h3>
          <div className="space-y-6">
            <label className="flex items-center justify-between cursor-pointer group">
              <span className="text-sm font-medium text-neutral-800">Mostra nome associazione/logo</span>
              <div className="relative flex items-center justify-center">
                <input
                  type="checkbox"
                  disabled={locked}
                  checked={formDraft.show_logo}
                  onChange={(event) => syncFormDraft("show_logo", event.target.checked)}
                  className="peer sr-only"
                />
                <div className="w-10 h-6 bg-neutral-200 rounded-full peer-checked:bg-brand transition-colors"></div>
                <div className="absolute left-1 w-4 h-4 bg-white rounded-full transition-transform peer-checked:translate-x-4 shadow-sm"></div>
              </div>
            </label>

            <ImageUpload
               label="Immagine di sfondo (Cover)"
               value={formDraft.cover_image_url}
               onChange={(base64) => syncFormDraft("cover_image_url", base64)}
               onRemove={() => syncFormDraft("cover_image_url", "")}
               disabled={locked}
            />
          </div>
        </div>

        <div className="rounded-[1.25rem] border border-neutral-200 bg-white p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-neutral-900 mb-4">Stile visivo</h3>
          <div className="space-y-6">
            <label className={labelClass}>
              Colore accento principale
              <div className="mt-2 flex items-center gap-3 p-1 rounded-2xl border border-neutral-200 bg-neutral-50/50">
                <input
                  className="h-10 w-16 cursor-pointer rounded-xl border border-neutral-200 bg-white p-1 shadow-sm"
                  type="color"
                  disabled={locked}
                  value={formDraft.accent_color || "#2446c7"}
                  onChange={(event) => syncFormDraft("accent_color", event.target.value)}
                />
                <input
                  className="flex-1 bg-transparent border-none text-sm text-neutral-700 outline-none font-medium uppercase tracking-widest px-2"
                  disabled={locked}
                  value={formDraft.accent_color || "#2446c7"}
                  onChange={(event) => syncFormDraft("accent_color", event.target.value)}
                />
              </div>
            </label>

            <label className={labelClass}>
              Testo pulsante di invio
              <input
                className={inputClass}
                disabled={locked}
                value={formDraft.submit_button_text}
                onChange={(event) => syncFormDraft("submit_button_text", event.target.value)}
              />
            </label>

            <div>
              <label className={labelClass}>Layout Pagina</label>
              <div className="grid gap-2 mt-2">
                {pageStyleOptions.map((option) => (
                  <label
                    key={option.value}
                    className={`flex cursor-pointer items-center gap-3 rounded-xl border p-3 transition-colors ${
                      formDraft.page_style === option.value
                        ? "border-brand bg-brand/5 ring-1 ring-brand/20"
                        : "border-neutral-200 bg-white hover:bg-neutral-50"
                    }`}
                  >
                    <input
                      type="radio"
                      name="page_style"
                      value={option.value}
                      checked={formDraft.page_style === option.value}
                      onChange={() => syncFormDraft("page_style", option.value)}
                      className="border-neutral-300 text-brand focus:ring-brand"
                      disabled={locked}
                    />
                    <div>
                      <div className="text-sm font-semibold text-neutral-900">{option.label}</div>
                      <div className="text-[11px] font-medium text-neutral-500 mt-0.5">{option.hint}</div>
                    </div>
                  </label>
                ))}
              </div>
            </div>

            <div>
              <label className={labelClass}>Font</label>
              <div className="grid gap-2 mt-2">
                {fontPresetOptions.map((option) => (
                  <label
                    key={option.value}
                    className={`flex cursor-pointer items-center gap-3 rounded-xl border p-3 transition-colors ${
                      formDraft.font_preset === option.value
                        ? "border-brand bg-brand/5 ring-1 ring-brand/20"
                        : "border-neutral-200 bg-white hover:bg-neutral-50"
                    }`}
                  >
                    <input
                      type="radio"
                      name="font_preset"
                      value={option.value}
                      checked={formDraft.font_preset === option.value}
                      onChange={() => syncFormDraft("font_preset", option.value)}
                      className="border-neutral-300 text-brand focus:ring-brand"
                      disabled={locked}
                    />
                    <div>
                      <div className="text-sm font-semibold text-neutral-900">{option.label}</div>
                      <div className="mt-0.5 text-[11px] font-medium text-neutral-500">{option.hint}</div>
                    </div>
                  </label>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="rounded-[1.25rem] border border-neutral-200 bg-neutral-100 overflow-hidden shadow-inner flex flex-col h-full">
        <div className="bg-white/80 px-4 py-2 border-b border-neutral-200 backdrop-blur-md flex items-center justify-between z-10 shrink-0">
          <span className="text-[10px] font-bold uppercase tracking-widest text-neutral-500">Anteprima live</span>
          <div className="flex gap-1.5">
             <div className="w-2.5 h-2.5 rounded-full bg-red-400"></div>
             <div className="w-2.5 h-2.5 rounded-full bg-amber-400"></div>
             <div className="w-2.5 h-2.5 rounded-full bg-success"></div>
          </div>
        </div>
        <div className="flex-1 overflow-y-auto p-4 custom-scrollbar">
          <FormPublicCanvas form={previewForm} values={previewValues} />
        </div>
      </div>
    </div>
  );
}
