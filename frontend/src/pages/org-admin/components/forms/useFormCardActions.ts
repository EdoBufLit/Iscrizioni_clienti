import {
  deleteOrgAdminForm,
  duplicateOrgAdminForm,
  fetchOrgAdminFormSummaries,
  setOrgAdminFormActive,
  type AssociationFormSummary,
} from "../../../../lib/api";
import { useEffect } from "react";
import type { useFormWorkspaceState } from "./useFormWorkspaceState";
import type { useFormNavigation } from "./useFormNavigation";

export function useFormCardActions(
  state: ReturnType<typeof useFormWorkspaceState>,
  navigation: Pick<ReturnType<typeof useFormNavigation>, "resetEditorState" | "orgSlug">,
) {
  const {
    selectedFormId,
    locked,
    showToast,
    lockedMessage,
    setDeleteActionState,
    setDeleteTargetForm,
    selectedForm,
    setDeleteFormOpen,
    deleteTargetForm,
    deleteFormLock,
    cardActionLock,
    setForms,
    openCardMenuId,
    cardMenuTriggers,
    setOpenCardMenuId,
    copiedResetTimer,
    copyLinkLock,
    setCopiedFormId,
    setBusyCardFormId,
    setSelectedForm,
  } = state;
  const { resetEditorState, orgSlug } = navigation;

  async function handleDeleteForm() {
    if (!selectedFormId) return;
    if (locked) {
      showToast({ tone: "error", title: "Form bloccati", message: lockedMessage });
      return;
    }
    setDeleteActionState("idle");
    setDeleteTargetForm(
      selectedForm
        ? { id: selectedForm.id, title: selectedForm.title }
        : { id: selectedFormId, title: "Modulo selezionato" },
    );
    setDeleteFormOpen(true);
    return;
  }

  async function confirmDeleteForm() {
    const targetId = deleteTargetForm?.id ?? selectedFormId;
    if (!targetId || locked || deleteFormLock.current || cardActionLock.current) return;
    deleteFormLock.current = true;
    setDeleteActionState("loading");
    try {
      await deleteOrgAdminForm(targetId);
      showToast({
        tone: "success",
        title: "Form eliminato",
        message: "La pagina pubblica è stata rimossa.",
      });
      setDeleteActionState("success");
      setDeleteFormOpen(false);
      setDeleteTargetForm(null);
      if (selectedFormId === targetId) {
        resetEditorState();
      }
      setForms((current) => current.filter((form) => form.id !== targetId));
      await refreshFormCards();
    } catch (err) {
      setDeleteActionState("error");
      showToast({
        tone: "error",
        title: "Eliminazione non riuscita",
        message: err instanceof Error ? err.message : "Errore eliminazione form.",
      });
    } finally {
      deleteFormLock.current = false;
    }
  }

  useEffect(() => {
    if (openCardMenuId === null) return;
    const frame = window.requestAnimationFrame(() => {
      cardMenuTriggers.current
        .get(openCardMenuId)
        ?.parentElement?.querySelector<HTMLButtonElement>('[role="menuitem"]')
        ?.focus();
    });
    const handlePointerDown = (event: MouseEvent) => {
      const target = event.target as HTMLElement | null;
      if (target?.closest("[data-form-card-menu]")) return;
      setOpenCardMenuId(null);
    };
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        cardMenuTriggers.current.get(openCardMenuId)?.focus();
        setOpenCardMenuId(null);
      }
    };
    window.addEventListener("mousedown", handlePointerDown);
    window.addEventListener("keydown", handleKeyDown);
    return () => {
      window.cancelAnimationFrame(frame);
      window.removeEventListener("mousedown", handlePointerDown);
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [openCardMenuId]);

  function buildCardPublicFullUrl(form: AssociationFormSummary) {
    const path =
      form.public_path || (orgSlug ? `/forms/${orgSlug}/${form.public_slug}` : `/forms/${form.public_slug}`);
    const origin =
      typeof window !== "undefined" && window.location.origin ? window.location.origin : "https://assonam.it";
    return `${origin}${path}`;
  }

  function restoreCardFocus(id: number) {
    window.requestAnimationFrame(() => {
      const trigger = cardMenuTriggers.current.get(id);
      if (document.activeElement === document.body && trigger?.isConnected && !trigger.disabled) trigger.focus();
    });
  }

  async function refreshFormCards() {
    try {
      setForms((await fetchOrgAdminFormSummaries()).items);
    } catch (reason) {
      showToast({
        tone: "info",
        title: "Operazione salvata",
        message:
          reason instanceof Error
            ? `Aggiorna l'elenco: ${reason.message}`
            : "Aggiorna l'elenco per vedere le modifiche.",
      });
    }
  }

  useEffect(
    () => () => {
      if (copiedResetTimer.current) window.clearTimeout(copiedResetTimer.current);
    },
    [],
  );

  async function handleCopyCardLink(form: AssociationFormSummary) {
    if (copyLinkLock.current) return;
    copyLinkLock.current = true;
    try {
      if (!navigator.clipboard?.writeText)
        throw new Error(
          "Copia automatica non disponibile. Apri il link pubblico dal builder e copialo dalla barra degli indirizzi.",
        );
      await navigator.clipboard.writeText(buildCardPublicFullUrl(form));
      setCopiedFormId(form.id);
      if (copiedResetTimer.current) window.clearTimeout(copiedResetTimer.current);
      copiedResetTimer.current = window.setTimeout(() => setCopiedFormId(null), 2000);
      showToast({
        tone: "success",
        title: "Link copiato",
        message: "Il link pubblico del form è stato copiato negli appunti.",
      });
    } catch (reason) {
      showToast({
        tone: "error",
        title: "Copia non riuscita",
        message:
          reason instanceof Error
            ? reason.message
            : "Apri il link pubblico e copialo dalla barra degli indirizzi.",
      });
    } finally {
      copyLinkLock.current = false;
    }
  }

  async function handleCardToggleActive(form: AssociationFormSummary) {
    if (locked) {
      showToast({ tone: "error", title: "Form bloccati", message: lockedMessage });
      return;
    }
    if (cardActionLock.current) return;
    cardActionLock.current = true;
    setOpenCardMenuId(null);
    setBusyCardFormId(form.id);
    try {
      const response = await setOrgAdminFormActive(form.id, !form.is_active);
      setForms((current) =>
        current.map((item) => (item.id === form.id ? { ...item, is_active: response.form.is_active } : item)),
      );
      if (selectedForm?.id === form.id) {
        setSelectedForm(response.form);
      }
      showToast({
        tone: "success",
        title: response.form.is_active ? "Form attivato" : "Form disattivato",
        message: response.form.is_active ? "Il link pubblico è ora online." : "Il link pubblico è stato chiuso.",
      });
    } catch (err) {
      showToast({
        tone: "error",
        title: "Stato non aggiornato",
        message: err instanceof Error ? err.message : "Errore aggiornamento stato.",
      });
    } finally {
      cardActionLock.current = false;
      setBusyCardFormId(null);
      restoreCardFocus(form.id);
    }
  }

  async function handleCardDuplicateForm(form: AssociationFormSummary) {
    if (locked) {
      showToast({ tone: "error", title: "Form bloccati", message: lockedMessage });
      return;
    }
    if (cardActionLock.current) return;
    cardActionLock.current = true;
    setOpenCardMenuId(null);
    setBusyCardFormId(form.id);
    try {
      const response = await duplicateOrgAdminForm(form.id);
      const copyTitle = response.form.title;
      showToast({
        tone: "success",
        title: "Form duplicato",
        message: `Creata la copia "${copyTitle}" in bozza.`,
      });
      await refreshFormCards();
    } catch (err) {
      showToast({
        tone: "error",
        title: "Duplicazione non riuscita",
        message: err instanceof Error ? err.message : "Errore durante la duplicazione del form.",
      });
    } finally {
      cardActionLock.current = false;
      setBusyCardFormId(null);
      restoreCardFocus(form.id);
    }
  }

  function handleCardRequestDelete(form: AssociationFormSummary) {
    if (locked) {
      showToast({ tone: "error", title: "Form bloccati", message: lockedMessage });
      return;
    }
    if (cardActionLock.current) return;
    setOpenCardMenuId(null);
    setDeleteActionState("idle");
    setDeleteTargetForm({ id: form.id, title: form.title });
    setDeleteFormOpen(true);
  }

  return {
    handleDeleteForm,
    confirmDeleteForm,
    restoreCardFocus,
    handleCopyCardLink,
    handleCardToggleActive,
    handleCardDuplicateForm,
    handleCardRequestDelete,
  };
}
