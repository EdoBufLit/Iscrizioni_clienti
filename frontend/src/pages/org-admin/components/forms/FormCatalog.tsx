import type { FormWorkspace } from "./useFormWorkspace";

export function FormCatalog(workspace: FormWorkspace["catalog"]) {
  const {
    isEditorOpen,
    loading,
    adminLoading,
    visibleForms,
    embedded,
    mode,
    handleCreateNewForm,
    locked,
    copiedFormId,
    openCardMenuId,
    busyCardFormId,
    cardMenuTriggers,
    setOpenCardMenuId,
    handleCardDuplicateForm,
    handleCardToggleActive,
    handleCardRequestDelete,
    handleCopyCardLink,
    openFormEditor,
  } = workspace;
  return (
    <>
      {!isEditorOpen && !loading && !adminLoading && visibleForms.length > 0 && (
        <div className="space-y-4 pb-28">
          {!embedded && (
            <div className="flex items-center justify-between gap-3">
              <h2 className="text-lg font-semibold text-[var(--oa-text)]">
                {mode === "surveys" ? "Sondaggi pubblici" : "Form pubblici"}
              </h2>
              <button
                className="btn-primary !px-4 !py-2 text-xs font-semibold"
                type="button"
                onClick={handleCreateNewForm}
                disabled={locked}
              >
                {mode === "surveys" ? "+ Nuovo sondaggio" : "+ Nuovo form"}
              </button>
            </div>
          )}

          <div className="grid min-w-0 grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {visibleForms.map((form) => {
              const totalResponses = form.submission_status_counts?.total ?? form.submission_count ?? 0;
              const pendingCount = form.submission_status_counts?.pending ?? 0;
              const isSurveyMode = mode === "surveys";
              const statusLabel = form.is_active ? "Attivo" : "Bozza";
              const summaryLine = isSurveyMode
                ? `${statusLabel} · ${form.field_count} ${form.field_count === 1 ? "domanda" : "domande"}, ${totalResponses} ${totalResponses === 1 ? "risposta" : "risposte"}`
                : `${statusLabel} · ${totalResponses} ${totalResponses === 1 ? "risposta" : "risposte"}, ${pendingCount} in attesa`;
              const isCopied = copiedFormId === form.id;
              const isMenuOpen = openCardMenuId === form.id;

              return (
                <article
                  key={form.id}
                  className="group relative flex min-w-0 max-w-full flex-col justify-between gap-4 rounded-2xl border border-[var(--oa-line-strong)] bg-[var(--oa-panel)] p-4 sm:p-5 shadow-sm transition hover:border-[var(--oa-brand)]/50"
                >
                  <div className="space-y-3.5">
                    {/* 1. Card Header */}
                    <div className="flex items-start justify-between gap-3">
                      <h3 className="min-w-0 break-words text-base font-bold tracking-tight text-[var(--oa-text)]">
                        {form.title}
                      </h3>
                      <div className="flex shrink-0 items-center gap-1.5" data-form-card-menu>
                        <span
                          className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wider ${
                            form.is_active
                              ? "border-success/35 bg-success/15 text-success"
                              : "border-[var(--oa-line-strong)] bg-[var(--oa-panel-soft)] text-[var(--oa-muted)]"
                          }`}
                        >
                          {form.is_active ? "Attivo" : "Bozza"}
                        </span>

                        <div className="relative">
                          <button
                            type="button"
                            disabled={busyCardFormId !== null || locked}
                            ref={(node) => {
                              if (node) cardMenuTriggers.current.set(form.id, node);
                              else cardMenuTriggers.current.delete(form.id);
                            }}
                            aria-haspopup="menu"
                            aria-label={`Azioni per ${form.title}`}
                            aria-expanded={isMenuOpen}
                            onClick={(event) => {
                              event.stopPropagation();
                              setOpenCardMenuId((curr) => (curr === form.id ? null : form.id));
                            }}
                            className="inline-flex h-11 w-11 items-center justify-center rounded-lg border border-[var(--oa-line)] bg-[var(--oa-panel-soft)] text-[var(--oa-muted)] transition hover:border-[var(--oa-line-strong)] hover:text-[var(--oa-text)] disabled:opacity-50"
                          >
                            <svg className="h-4 w-4" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                              <circle cx="5" cy="12" r="1.8" />
                              <circle cx="12" cy="12" r="1.8" />
                              <circle cx="19" cy="12" r="1.8" />
                            </svg>
                          </button>

                          {isMenuOpen && (
                            <div
                              role="menu"
                              aria-label={`Menu opzioni ${form.title}`}
                              onKeyDown={(event) => {
                                if (!["ArrowDown", "ArrowUp", "Home", "End"].includes(event.key)) return;
                                event.preventDefault();
                                const items = Array.from(
                                  event.currentTarget.querySelectorAll<HTMLButtonElement>('[role="menuitem"]'),
                                );
                                const index = items.indexOf(document.activeElement as HTMLButtonElement);
                                const next =
                                  event.key === "Home"
                                    ? 0
                                    : event.key === "End"
                                      ? items.length - 1
                                      : (index + (event.key === "ArrowDown" ? 1 : -1) + items.length) %
                                        items.length;
                                items[next]?.focus();
                              }}
                              onBlur={(event) => {
                                if (
                                  event.relatedTarget &&
                                  !event.currentTarget.parentElement?.contains(event.relatedTarget as Node)
                                )
                                  setOpenCardMenuId(null);
                              }}
                              className="absolute right-0 top-12 z-30 w-44 overflow-hidden rounded-xl border border-[var(--oa-line-strong)] bg-[var(--oa-panel)] p-1 shadow-xl"
                            >
                              <button
                                type="button"
                                role="menuitem"
                                tabIndex={-1}
                                onClick={(event) => {
                                  event.stopPropagation();
                                  void handleCardDuplicateForm(form);
                                }}
                                className="flex min-h-11 w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-xs font-semibold text-[var(--oa-text)] transition hover:bg-[var(--oa-panel-soft)]"
                              >
                                <svg
                                  className="h-4 w-4 text-[var(--oa-muted)]"
                                  viewBox="0 0 24 24"
                                  fill="none"
                                  stroke="currentColor"
                                  strokeWidth={1.8}
                                  aria-hidden="true"
                                >
                                  <rect x="9" y="9" width="11" height="11" rx="2" />
                                  <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" />
                                </svg>
                                <span>Duplica</span>
                              </button>
                              <button
                                type="button"
                                role="menuitem"
                                tabIndex={-1}
                                onClick={(event) => {
                                  event.stopPropagation();
                                  void handleCardToggleActive(form);
                                }}
                                className="flex min-h-11 w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-xs font-semibold text-[var(--oa-text)] transition hover:bg-[var(--oa-panel-soft)]"
                              >
                                <svg
                                  className="h-4 w-4 text-[var(--oa-muted)]"
                                  viewBox="0 0 24 24"
                                  fill="none"
                                  stroke="currentColor"
                                  strokeWidth={1.8}
                                  aria-hidden="true"
                                >
                                  <path
                                    strokeLinecap="round"
                                    strokeLinejoin="round"
                                    d="M5.636 5.636a9 9 0 1 0 12.728 0M12 3v9"
                                  />
                                </svg>
                                <span>{form.is_active ? "Disattiva" : "Attiva"}</span>
                              </button>
                              <div className="my-1 border-t border-[var(--oa-line)]" />
                              <button
                                type="button"
                                role="menuitem"
                                tabIndex={-1}
                                onClick={(event) => {
                                  event.stopPropagation();
                                  handleCardRequestDelete(form);
                                }}
                                className="flex min-h-11 w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-xs font-semibold text-rose-500 transition hover:bg-rose-500/10"
                              >
                                <svg
                                  className="h-4 w-4"
                                  viewBox="0 0 24 24"
                                  fill="none"
                                  stroke="currentColor"
                                  strokeWidth={1.8}
                                  aria-hidden="true"
                                >
                                  <path
                                    strokeLinecap="round"
                                    strokeLinejoin="round"
                                    d="m14.74 9-.346 9m-4.788 0L9.26 9m9.968-3.21c.342.052.682.107 1.022.166m-1.022-.165L18.16 19.673a2.25 2.25 0 0 1-2.244 2.077H8.084a2.25 2.25 0 0 1-2.244-2.077L4.772 5.79m14.456 0a48.108 48.108 0 0 0-3.478-.397m-12 .562c.34-.059.68-.114 1.022-.165m0 0a48.11 48.11 0 0 1 3.478-.397m7.5 0v-.916c0-1.18-.91-2.164-2.09-2.201a51.964 51.964 0 0 0-3.32 0c-1.18.037-2.09 1.022-2.09 2.201v.916m7.5 0a48.667 48.667 0 0 0-7.5 0"
                                  />
                                </svg>
                                <span>Elimina</span>
                              </button>
                            </div>
                          )}
                        </div>
                      </div>
                    </div>

                    {/* 2. Response summary line */}
                    <p className="break-words text-sm text-[var(--oa-muted)]">{summaryLine}</p>
                  </div>

                  {/* 3. Action Footer */}
                  <div className="grid grid-cols-3 gap-2 border-t border-[var(--oa-line)] pt-3.5">
                    <button
                      type="button"
                      className="btn-secondary !min-h-11 min-w-0 w-full justify-center !whitespace-normal !rounded-xl !px-2 !py-2 !text-xs font-semibold"
                      onClick={(event) => {
                        event.stopPropagation();
                        void handleCopyCardLink(form);
                      }}
                      title="Copia link pubblico"
                      aria-label={`Copia link di ${form.title}`}
                    >
                      {isCopied ? "Copiato!" : "Copia link"}
                    </button>
                    <button
                      type="button"
                      className="btn-secondary !min-h-11 min-w-0 w-full justify-center !whitespace-normal !rounded-xl !px-2 !py-2 !text-xs font-semibold"
                      onClick={() => {
                        void openFormEditor(form.id, { initialTab: "responses" });
                      }}
                    >
                      Risposte
                    </button>
                    <button
                      type="button"
                      className="btn-primary !min-h-11 min-w-0 w-full justify-center !whitespace-normal !rounded-xl !px-2 !py-2 !text-xs font-semibold"
                      onClick={() => {
                        void openFormEditor(form.id, { initialTab: "builder" });
                      }}
                    >
                      Modifica
                    </button>
                  </div>
                </article>
              );
            })}
          </div>
        </div>
      )}

      {!isEditorOpen && !loading && !adminLoading && visibleForms.length === 0 && (
        <section className="org-section-panel mb-28 p-10 text-center">
          <div className="mx-auto max-w-md">
            <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-[var(--oa-brand)]/15 text-[var(--oa-brand-strong)]">
              <svg
                className="h-6 w-6"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth={1.8}
                aria-hidden="true"
              >
                <rect x="4" y="4" width="16" height="16" rx="2.5" />
                <path strokeLinecap="round" strokeLinejoin="round" d="M8 9h8M8 13h8M8 17h5" />
              </svg>
            </span>
            <h2 className="mt-4 text-lg font-semibold tracking-tight text-[var(--oa-text)]">
              {mode === "surveys" ? "Nessun sondaggio creato" : "Nessun form creato"}
            </h2>
            <p className="mt-2 text-sm text-[var(--oa-muted)]">
              {mode === "surveys"
                ? "Crea un sondaggio pubblico e invialo ai partecipanti segnati come presenti in agenda."
                : "Crea il tuo primo modulo pubblico per raccogliere iscrizioni, richieste o prenotazioni."}
            </p>
            <button
              className="btn-primary mt-6 !px-6 !py-2.5 text-sm font-semibold"
              type="button"
              onClick={handleCreateNewForm}
              disabled={locked}
            >
              {mode === "surveys" ? "Crea il tuo primo sondaggio" : "Crea il tuo primo form"}
            </button>
          </div>
        </section>
      )}
    </>
  );
}
