import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { useNavigate, useOutletContext, useSearchParams } from "react-router-dom";
import {
  AuthError,
  activateSuperAdminAffiliation,
  approveSuperAdminAffiliation,
  deleteSuperAdminAffiliationDraft,
  fetchSuperAdminAffiliationDetail,
  fetchSuperAdminAffiliations,
  rejectSuperAdminAffiliation,
  requestChangesSuperAdminAffiliation,
  reviewSuperAdminAffiliationDocument,
  stepUpSuperAdmin,
  type AffiliationDraftDocument,
  type SuperAdminAffiliationDetail,
  type SuperAdminAffiliationListItem,
  type SuperAdminProfile,
  verifySuperAdminAffiliationPayment,
} from "../../lib/api";
import AsyncActionButton, { type AsyncActionState } from "../../components/ui/AsyncActionButton";
import ConfirmModal from "../../components/ui/ConfirmModal";
import ModalShell from "../../components/ui/ModalShell";
import PromptModal from "../../components/ui/PromptModal";
import ProtectedDocumentPreview from "../../components/ui/ProtectedDocumentPreview";
import Skeleton from "../../components/ui/Skeleton";
import { useToast } from "../../components/ui/ToastProvider";
import { useMediaQuery } from "../../hooks/useMediaQuery";
import {
  affiliationDocsStatusMeta,
  affiliationPaymentStatusMeta,
  affiliationStatusMeta,
  referralStatusMeta,
  resolveStatusMeta,
} from "../../lib/statusLabels";
import {
  SuperAdminActionButton,
  SuperAdminIcon,
  SuperAdminKpiCard,
  SuperAdminPageHeader,
  SuperAdminToolbar,
} from "./components/SuperAdminPrimitives";
import "./SuperAdminAffiliations.css";

const STATUS_OPTIONS = [
  { value: "", label: "Tutti" },
  { value: "draft", label: "Bozza" },
  { value: "under_review", label: "In revisione" },
  { value: "changes_requested", label: "Modifiche richieste" },
  { value: "approved", label: "Approvata" },
  { value: "rejected", label: "Rifiutata" },
];

const PAGE_SIZE = 20;

const LIST_FILTERS = [
  { value: "todo", label: "Da fare", summaryKey: "in_review" },
  { value: "approved", label: "Approvate", summaryKey: "approved" },
  { value: "rejected", label: "Respinte", summaryKey: "rejected" },
  { value: "", label: "Tutte", summaryKey: "total" },
] as const;

const FALLBACK_REQUIRED_DOCUMENTS = 6;

const PAYMENT_METHOD_LABELS: Record<string, string> = {
  bank_transfer: "Bonifico",
  cash: "Contanti",
  stripe: "Carta",
};

const DOCUMENT_LABELS: Record<string, string> = {
  statuto: "Statuto firmato",
  atto_costitutivo: "Atto costitutivo",
  documento_presidente: "Documento del presidente",
  codice_fiscale_presidente: "Codice fiscale del presidente",
  documento_vicepresidente: "Documento del vicepresidente",
  documento_segretario_tesoriere: "Documento del segretario o del tesoriere",
};

const pendingReviewDocuments = (detail: SuperAdminAffiliationDetail | null) =>
  sortDocumentsByRequiredType(
    (detail?.documents || []).filter((doc) => doc.status !== "approved"),
    detail?.required_document_types || [],
  );

function sortDocumentsByRequiredType(
  documents: AffiliationDraftDocument[],
  requiredTypes: string[] = [],
) {
  const rank = new Map(requiredTypes.map((type, index) => [type, index]));
  return [...documents].sort((a, b) => {
    const rankA = rank.get(a.doc_type) ?? Number.MAX_SAFE_INTEGER;
    const rankB = rank.get(b.doc_type) ?? Number.MAX_SAFE_INTEGER;
    if (rankA !== rankB) return rankA - rankB;
    return a.id - b.id;
  });
}

const formatDate = (value: string | null | undefined) => {
  if (!value) return "-";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString("it-IT", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
};

function AffiliationDetailContainer({ compact, heading, open, onClose, footer, children }: {
  compact: boolean;
  heading: string;
  open: boolean;
  onClose: () => void;
  footer?: ReactNode;
  children: ReactNode;
}) {
  if (!compact) return <div className="surface min-w-0 shadow-premium-lg">{children}</div>;
  return <ModalShell open={open} title={heading} onClose={onClose} placement="bottom"
    sizeClassName="max-w-3xl sa-affiliation-mobile-panel" contentClassName="p-0"
    footerClassName="sa-affiliation-detail-footer" footer={footer}>
    {children}
  </ModalShell>;
}

const SuperAdminAffiliations = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { profile } = useOutletContext<{ profile: SuperAdminProfile | null }>();
  const { showToast } = useToast();
  const compact = useMediaQuery("(max-width: 1179px)");

  const [items, setItems] = useState<SuperAdminAffiliationListItem[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [detail, setDetail] = useState<SuperAdminAffiliationDetail | null>(null);
  const [detailOpen, setDetailOpen] = useState(false);
  const [detailError, setDetailError] = useState<{ id: number; message: string } | null>(null);
  const [previewDocument, setPreviewDocument] = useState<AffiliationDraftDocument | null>(null);
  const detailRequest = useRef(0);
  const listRequest = useRef(0);
  const detailTrigger = useRef<HTMLButtonElement | null>(null);
  const documentTrigger = useRef<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState("");
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [summary, setSummary] = useState({
    total: 0,
    in_review: 0,
    approved: 0,
    rejected: 0,
    payment_pending: 0,
  });
  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState(compact ? "todo" : "");
  const [order, setOrder] = useState<"oldest" | "newest">(compact ? "oldest" : "newest");
  const [documentNote, setDocumentNote] = useState("");
  const [detailMenuOpen, setDetailMenuOpen] = useState(false);
  const detailMenuRef = useRef<HTMLDivElement | null>(null);
  const [actionStates, setActionStates] = useState<Record<string, AsyncActionState>>({});
  const [modalActionState, setModalActionState] = useState<AsyncActionState>("idle");
  const [modalError, setModalError] = useState("");
  const [verification, setVerification] = useState<{ successMessage: string; run: () => Promise<void> } | null>(null);
  const [verificationCode, setVerificationCode] = useState("");
  const [confirmModal, setConfirmModal] = useState<{
    title: string;
    description: string;
    confirmLabel: string;
    tone?: "brand" | "danger";
    onConfirm: () => Promise<void>;
  } | null>(null);
  const [promptModal, setPromptModal] = useState<{
    title: string;
    description: string;
    label: string;
    placeholder?: string;
    confirmLabel: string;
    initialValue?: string;
    onConfirm: (value: string) => Promise<void>;
  } | null>(null);
  const initialOpenId = Number(searchParams.get("applicationId") || "");
  const linkedId = Number.isSafeInteger(initialOpenId) && initialOpenId > 0 ? initialOpenId : null;

  useEffect(() => {
    if (linkedId) {
      setSelectedId(linkedId);
      setDetailOpen(true);
    }
  }, [linkedId]);

  const selectApplication = (id: number, trigger?: HTMLButtonElement) => {
    detailTrigger.current = trigger ?? null;
    setDetailMenuOpen(false);
    setDocumentNote("");
    setSelectedId(id);
    setDetailOpen(true);
  };

  const closeDetail = useCallback(() => {
    setDetailOpen(false);
    setDetailMenuOpen(false);
    const trigger = detailTrigger.current;
    window.requestAnimationFrame(() => { if (trigger?.isConnected) trigger.focus(); });
  }, []);

  const closeDocument = useCallback(() => {
    const previousDocumentId = documentTrigger.current;
    documentTrigger.current = null;
    setPreviewDocument(null);
    setDocumentNote("");
    window.requestAnimationFrame(() => {
      window.requestAnimationFrame(() => {
        document.querySelector<HTMLButtonElement>(`[data-affiliation-document="${previousDocumentId}"]`)?.focus();
      });
    });
  }, []);

  useEffect(() => {
    if (!detailMenuOpen) return;
    const menuTrigger = detailMenuRef.current?.querySelector<HTMLButtonElement>("button");
    const onPointerDown = (event: PointerEvent) => {
      if (!detailMenuRef.current?.contains(event.target as Node)) setDetailMenuOpen(false);
    };
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      event.preventDefault();
      setDetailMenuOpen(false);
      menuTrigger?.focus();
    };
    document.addEventListener("pointerdown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("pointerdown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [detailMenuOpen]);

  const loadList = useCallback(async (keepSelection = false) => {
    const request = ++listRequest.current;
    try {
      setLoading(true);
      const response = await fetchSuperAdminAffiliations({
        page,
        pageSize: PAGE_SIZE,
        q: query.trim() || undefined,
        status: statusFilter || undefined,
        order,
      });
      if (request !== listRequest.current) return;
      setItems(response.items);
      setTotalPages(response.total_pages || 1);
      setSummary(
        response.summary ?? {
          total: response.total ?? response.items.length,
          in_review: 0,
          approved: 0,
          rejected: 0,
          payment_pending: 0,
        },
      );
      setError("");

      setSelectedId((current) => {
        if (keepSelection && current !== null) return current;
        if (linkedId && (current === null || current === linkedId)) return linkedId;
        if (response.items.some((item) => item.id === current)) return current;
        return response.items[0]?.id ?? null;
      });
    } catch (err) {
      if (request !== listRequest.current) return;
      if (err instanceof AuthError) {
        navigate("/super-admin/login", { replace: true });
        return;
      }
      setError(err instanceof Error ? err.message : "Errore caricamento affiliazioni");
    } finally {
      if (request === listRequest.current) setLoading(false);
    }
  }, [linkedId, navigate, order, page, query, statusFilter]);

  const loadDetail = useCallback(
    async (id: number) => {
      const request = ++detailRequest.current;
      try {
        setDetailLoading(true);
        setDetailError(null);
        const response = await fetchSuperAdminAffiliationDetail(id);
        if (request === detailRequest.current) setDetail(response);
      } catch (err) {
        if (request !== detailRequest.current) return;
        if (err instanceof AuthError) {
          navigate("/super-admin/login", { replace: true });
          return;
        }
        setDetailError({ id, message: err instanceof Error ? err.message : "Impossibile caricare il dettaglio." });
      } finally {
        if (request === detailRequest.current) setDetailLoading(false);
      }
    },
    [navigate],
  );

  useEffect(() => {
    if (!profile) return;
    loadList();
  }, [profile, loadList]);

  useEffect(() => {
    if (!selectedId || (compact && !detailOpen)) return;
    void loadDetail(selectedId);
  }, [compact, detailOpen, loadDetail, selectedId]);

  const refreshAll = useCallback(async () => {
    await loadList(compact && detailOpen);
    if (selectedId) {
      await loadDetail(selectedId);
    }
  }, [compact, detailOpen, loadDetail, loadList, selectedId]);

  const setActionState = (key: string, state: AsyncActionState) => {
    setActionStates((prev) => ({ ...prev, [key]: state }));
  };

  const resetActionStateLater = (key: string) => {
    window.setTimeout(() => {
      setActionStates((prev) => ({ ...prev, [key]: "idle" }));
    }, 1300);
  };

  const runInlineAction = async (key: string, successMessage: string, fn: () => Promise<void>) => {
    setActionState(key, "loading");
    try {
      setActionLoading(true);
      await fn();
      setError("");
      setActionState(key, "success");
      showToast({ tone: "success", title: "Affiliazioni", message: successMessage });
      resetActionStateLater(key);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Operazione non riuscita";
      setError(message);
      setActionState(key, "error");
      showToast({ tone: "error", title: "Affiliazioni", message });
      resetActionStateLater(key);
    } finally {
      setActionLoading(false);
    }
  };

  const closeModalState = () => {
    if (modalActionState === "loading") {
      return;
    }
    setConfirmModal(null);
    setPromptModal(null);
    setVerification(null);
    setVerificationCode("");
    setModalError("");
    setModalActionState("idle");
  };

  const runModalAction = async (successMessage: string, fn: () => Promise<void>) => {
    try {
      setActionLoading(true);
      setModalActionState("loading");
      setModalError("");
      await fn();
      setError("");
      setModalActionState("success");
      showToast({ tone: "success", title: "Affiliazioni", message: successMessage });
      window.setTimeout(() => {
        setConfirmModal(null);
        setPromptModal(null);
        setVerification(null);
        setVerificationCode("");
        setModalError("");
        setModalActionState("idle");
      }, 900);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Operazione non riuscita";
      if (message === "Recent MFA verification required") {
        setConfirmModal(null);
        setPromptModal(null);
        setVerification({ successMessage, run: fn });
        setVerificationCode("");
        setModalActionState("idle");
        return;
      }
      setError(message);
      setModalError(message);
      setModalActionState("error");
      showToast({ tone: "error", title: "Affiliazioni", message });
      window.setTimeout(() => setModalActionState("idle"), 1300);
    } finally {
      setActionLoading(false);
    }
  };

  const onApproveDocument = async (doc: AffiliationDraftDocument) => {
    if (!detail) return;
    await runInlineAction(`doc-approve-${doc.id}`, "Documento approvato.", async () => {
      await reviewSuperAdminAffiliationDocument(detail.id, doc.id, {
        status: "approved",
        notes: "Documento verificato",
      });
      await refreshAll();
    });
  };

  const onRejectDocument = async (doc: AffiliationDraftDocument) => {
    if (!detail) return;
    setPromptModal({
      title: "Rifiuta documento",
      description: `Inserisci la motivazione del rifiuto per ${doc.doc_type}.`,
      label: "Motivo del rifiuto",
      placeholder: "Scrivi una nota chiara per l'associazione...",
      confirmLabel: "Conferma rifiuto",
      onConfirm: async (note) =>
        runModalAction("Documento rigettato.", async () => {
          await reviewSuperAdminAffiliationDocument(detail.id, doc.id, {
            status: "rejected",
            notes: note,
          });
          await refreshAll();
        }),
    });
  };

  const handleDocumentDecision = async (
    doc: AffiliationDraftDocument,
    nextStatus: "approved" | "rejected",
    note?: string,
  ) => {
    if (!detail || actionLoading || !canReviewDocuments) return;
    const pending = pendingReviewDocuments(detail);
    const nextDocument = nextStatus === "approved"
      ? pending.find((item) => item.id !== doc.id)
      : undefined;
    setActionLoading(true);
    try {
      await reviewSuperAdminAffiliationDocument(detail.id, doc.id, {
        status: nextStatus,
        notes: nextStatus === "approved" ? "Documento verificato" : (note || "").trim(),
      });
      await refreshAll();
      setError("");
      showToast({
        tone: "success",
        title: "Affiliazioni",
        message: nextStatus === "approved" ? "Documento approvato." : "Documento rifiutato.",
      });
      setDocumentNote("");
      if (nextDocument) {
        setPreviewDocument(nextDocument);
      } else {
        closeDocument();
      }
    } catch (err) {
      const message = err instanceof Error ? err.message : "Operazione non riuscita";
      setError(message);
      showToast({ tone: "error", title: "Affiliazioni", message });
    } finally {
      setActionLoading(false);
    }
  };

  const onChangePayment = (verified: boolean) => {
    if (!detail) return;
    const suspendsAccess = detail.status === "approved" && !detail.activation_pending;
    setConfirmModal({
      title: verified ? "Conferma l’incasso" : "Rimetti il pagamento in sospeso",
      description: verified
        ? "Conferma dopo aver controllato che il pagamento sia stato ricevuto. L’accesso si abilita dalla pratica approvata."
        : suspendsAccess
          ? "Il pagamento tornerà in sospeso e l’associazione sarà disattivata finché non verificherai di nuovo l’incasso e abiliterai l’accesso."
          : "Il pagamento tornerà in sospeso. Potrai confermarlo dopo aver verificato l’incasso.",
      confirmLabel: verified ? "Conferma incasso" : "Rimetti in sospeso",
      tone: verified ? "brand" : "danger",
      onConfirm: async () =>
        runModalAction(verified ? "Pagamento verificato." : "Pagamento rimesso in sospeso.", async () => {
          await verifySuperAdminAffiliationPayment(detail.id, { verified });
          await refreshAll();
        }),
    });
  };

  const onRequestChanges = async () => {
    if (!detail) return;
    setPromptModal({
      title: "Richiedi modifiche",
      description: "Spiega all'associazione quali integrazioni o correzioni servono prima di proseguire.",
      label: "Nota modifiche richiesta",
      placeholder: "Indica i punti da correggere...",
      confirmLabel: "Invia richiesta",
      onConfirm: async (note) =>
        runModalAction("Richiesta modifiche inviata.", async () => {
          await requestChangesSuperAdminAffiliation(detail.id, note);
          await refreshAll();
        }),
    });
  };

  const onApprove = async () => {
    if (!detail) return;
    setConfirmModal({
      title: "Approva affiliazione",
      description: paymentConfirmed
        ? "L’associazione e l’account Org Admin saranno predisposti. Potrai abilitarli da questa pratica."
        : "L’associazione e l’account Org Admin resteranno disattivati. Dopo aver verificato il pagamento, potrai abilitare l’accesso da questa pratica.",
      confirmLabel: "Approva pratica",
      tone: "brand",
      onConfirm: async () =>
        runModalAction("Affiliazione approvata.", async () => {
          await approveSuperAdminAffiliation(detail.id, "Approvazione super admin");
          await refreshAll();
        }),
    });
  };

  const onActivate = () => {
    if (!detail) return;
    setConfirmModal({
      title: "Abilita accesso",
      description: "L’associazione e l’account Org Admin saranno attivati. Il referente riceverà l’invito via email.",
      confirmLabel: "Abilita accesso",
      tone: "brand",
      onConfirm: async () =>
        runModalAction("Accesso abilitato.", async () => {
          await activateSuperAdminAffiliation(detail.id);
          await refreshAll();
        }),
    });
  };

  const onReject = async () => {
    if (!detail) return;
    setPromptModal({
      title: "Rifiuta richiesta",
      description: "Inserisci il motivo del rifiuto. Il testo sarà salvato nel workflow della pratica.",
      label: "Motivo del rifiuto",
      placeholder: "Spiega perché la pratica non può essere approvata...",
      confirmLabel: "Conferma rifiuto",
      onConfirm: async (note) =>
        runModalAction("Pratica rigettata.", async () => {
          await rejectSuperAdminAffiliation(detail.id, note);
          await refreshAll();
        }),
    });
  };

  const onDeleteDraft = async () => {
    if (!detail) return;
    setConfirmModal({
      title: "Elimina bozza",
      description: "Questa operazione è irreversibile. La bozza verrà rimossa dall'archivio super admin.",
      confirmLabel: "Elimina bozza",
      tone: "danger",
      onConfirm: async () =>
        runModalAction("Bozza eliminata.", async () => {
          await deleteSuperAdminAffiliationDraft(detail.id);
          setDetail(null);
          setSelectedId(null);
          await loadList();
        }),
    });
  };

  const detailStatus = resolveStatusMeta(affiliationStatusMeta, detail?.status);
  const detailDocsStatus = resolveStatusMeta(affiliationDocsStatusMeta, detail?.docs_status);
  const detailPaymentStatus = resolveStatusMeta(affiliationPaymentStatusMeta, detail?.payment_status);
  const detailReferralStatus = resolveStatusMeta(referralStatusMeta, detail?.referral?.status);
  const paymentConfirmed = detail?.payment_status === "paid" || detail?.payment_status === "verified";
  const canReviewPayment = detail && detail.status !== "draft" && detail.status !== "rejected" &&
    detail.payment_status !== "paid" && (detail.payment_method === "bank_transfer" || detail.payment_method === "cash");
  const canEnableAccess = detail?.activation_pending && paymentConfirmed;
  const requiredDocumentsTotal = detail?.required_document_types?.length || FALLBACK_REQUIRED_DOCUMENTS;
  const pendingDocuments = pendingReviewDocuments(detail);
  const approvedDocuments = sortDocumentsByRequiredType(
    (detail?.documents || []).filter((doc) => doc.status === "approved"),
    detail?.required_document_types || [],
  );
  const approvedDocumentsCount = Math.min(approvedDocuments.length, requiredDocumentsTotal);
  const missingDocumentsCount = Math.max(0, requiredDocumentsTotal - approvedDocumentsCount);
  const accessState = detail?.status === "approved"
    ? (detail.activation_pending ? "Da abilitare" : "Abilitato")
    : "Non ancora";
  const canReviewDocuments = detail?.status !== "approved" && detail?.status !== "rejected";
  const canApproveAffiliation = Boolean(detail?.can_approve) && (!compact || paymentConfirmed);
  const missingSummaryParts: string[] = [];
  if (missingDocumentsCount > 0) {
    missingSummaryParts.push(`${missingDocumentsCount} ${missingDocumentsCount === 1 ? "documento" : "documenti"}`);
  }
  if (compact && !paymentConfirmed) missingSummaryParts.push("la verifica del pagamento");
  const missingSummary = missingSummaryParts.length
    ? `Manca${missingDocumentsCount > 1 || missingSummaryParts.length > 1 ? "no" : ""} ${missingSummaryParts.join(" e ")}`
    : detail?.can_approve ? "Tutto pronto per l’approvazione" : "La richiesta deve essere in revisione.";
  const previewPendingIndex = previewDocument
    ? pendingDocuments.findIndex((doc) => doc.id === previewDocument.id) + 1
    : 0;
  const documentPanel = detail ? (
    <section className="space-y-3" aria-label="Documenti della richiesta">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h4 className="font-semibold text-neutral-900">Documenti della richiesta</h4>
        <span className="text-xs text-neutral-600">{(detail.documents || []).length} file caricati</span>
      </div>
      {!detail.documents?.length && <p className="text-sm text-neutral-600">Nessun documento caricato.</p>}
      {pendingDocuments.length > 0 && (
        <div className="space-y-2">
          <h5 className="text-sm font-semibold text-neutral-800">Da controllare ({pendingDocuments.length})</h5>
          <div className="sa-affiliation-doc-list">
            {pendingDocuments.map((doc) => {
              const label = DOCUMENT_LABELS[doc.doc_type] || doc.doc_type.replace(/_/g, " ");
              return (
                <div key={doc.id} className="sa-affiliation-doc-row">
                  <div className="min-w-0 flex-1 break-words">
                    <p className="font-semibold text-neutral-900">{label}</p>
                    {(doc.review_notes || doc.rejection_note) && (
                      <p className="text-sm text-neutral-600">{doc.review_notes || doc.rejection_note}</p>
                    )}
                    {!compact && canReviewDocuments && (
                      <div className="mt-2 flex flex-wrap gap-2">
                        <AsyncActionButton
                          className="min-h-11 flex-1 rounded-lg bg-success-soft px-3 text-sm font-semibold text-success hover:bg-success hover:text-white"
                          disabled={actionLoading}
                          state={actionStates[`doc-approve-${doc.id}`] ?? "idle"}
                          idleLabel="Approva"
                          loadingLabel="Invio…"
                          successLabel="Approvato"
                          errorLabel="Errore"
                          onClick={() => onApproveDocument(doc)}
                        />
                        <button type="button" className="min-h-11 flex-1 rounded-lg bg-red-50 px-3 text-sm font-semibold text-red-700 hover:bg-red-500 hover:text-white disabled:opacity-30"
                          disabled={actionLoading} onClick={() => onRejectDocument(doc)}>Rigetta</button>
                      </div>
                    )}
                  </div>
                  <button type="button" className="sa-affiliation-doc-view" data-affiliation-document={doc.id}
                    aria-label={`Vedi ${label}`} onClick={() => {
                      documentTrigger.current = doc.id;
                      setDocumentNote("");
                      setPreviewDocument(doc);
                    }}>Vedi</button>
                </div>
              );
            })}
          </div>
        </div>
      )}
      {approvedDocuments.length > 0 && (
        <div className="sa-affiliation-doc-list">
          {approvedDocuments.map((doc) => {
            const label = DOCUMENT_LABELS[doc.doc_type] || doc.doc_type.replace(/_/g, " ");
            return (
              <div key={doc.id} className="sa-affiliation-doc-row">
                <button type="button" className="min-w-0 flex-1 break-words text-left"
                  data-affiliation-document={doc.id}
                  aria-label={`Vedi ${label}`} onClick={() => {
                    documentTrigger.current = doc.id;
                    setDocumentNote("");
                    setPreviewDocument(doc);
                  }}>
                  <p className="font-semibold text-neutral-900">{label}</p>
                </button>
                <span className="rounded-full bg-success-soft px-2.5 py-1 text-xs font-semibold text-success">Approvato</span>
              </div>
            );
          })}
        </div>
      )}
    </section>
  ) : null;

  const detailFooter = detail && detail.id === selectedId && !detailLoading && detail.status !== "rejected" ? (
    <div className="sa-affiliation-footer">
      <p>{detail.status === "approved" ? "Affiliazione approvata" : missingSummary}</p>
      {detail.status !== "approved" && detail.status !== "rejected" && (
        <button
          type="button"
          className="sa-affiliation-approve"
          disabled={!canApproveAffiliation || actionLoading}
          title={!canApproveAffiliation ? missingSummary : undefined}
          onClick={onApprove}
        >
          Approva affiliazione
        </button>
      )}
    </div>
  ) : null;

  return (
    <div className="sa-page animate-in fade-in duration-500">
      <SuperAdminPageHeader
        icon="user"
        eyebrow="Governance"
        title="Affiliazioni"
        subtitle="Verifica richieste, documenti e pagamenti."
        actions={
          <>
            <SuperAdminActionButton icon="refresh" onClick={() => void refreshAll()} disabled={loading || actionLoading}>
              Aggiorna
            </SuperAdminActionButton>
          </>
        }
      />

      {!compact && (
        <section className="sa-kpi-grid">
          <SuperAdminKpiCard label="Richieste totali" value={summary.total} hint="Richieste trovate" icon="users" tone="success" />
          <SuperAdminKpiCard label="In revisione" value={summary.in_review} hint="In valutazione" icon="clock" tone="warning" />
          <SuperAdminKpiCard label="Approvate" value={summary.approved} hint="Affiliazioni approvate" icon="check" tone="success" />
          <SuperAdminKpiCard label="Respinte" value={summary.rejected} hint="Richieste rifiutate" icon="x" tone="danger" />
          <SuperAdminKpiCard label="Pagamenti in verifica" value={summary.payment_pending} hint="Da confermare" icon="wallet" tone="info" />
        </section>
      )}

      {compact ? (
        <div className="sa-affiliation-filters">
          <div className="sa-affiliation-chips" role="group" aria-label="Filtra affiliazioni">
            {LIST_FILTERS.map((filter) => (
              <button
                key={filter.label}
                type="button"
                aria-pressed={statusFilter === filter.value}
                className={`sa-affiliation-chip ${statusFilter === filter.value ? "is-active" : ""}`}
                onClick={() => {
                  setPage(1);
                  setStatusFilter(filter.value);
                }}
              >
                {filter.label} <span>{summary[filter.summaryKey]}</span>
              </button>
            ))}
          </div>
          <div className="relative">
            <span className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-[var(--sa-soft)]">
              <SuperAdminIcon name="search" className="h-4 w-4" />
            </span>
            <input
              className="premium-select w-full pl-10"
              value={query}
              onChange={(event) => {
                setPage(1);
                setQuery(event.target.value);
              }}
              placeholder="Cerca associazione o referente"
              aria-label="Cerca associazione o referente"
            />
          </div>
          <label className="sa-affiliation-sort">
            <span className="sr-only">Ordina richieste</span>
            <select
              value={order}
              aria-label="Ordina richieste"
              onChange={(event) => {
                setPage(1);
                setOrder(event.target.value as "oldest" | "newest");
              }}
            >
              <option value="oldest">Dalla richiesta più vecchia</option>
              <option value="newest">Dalla richiesta più recente</option>
            </select>
          </label>
        </div>
      ) : (
        <SuperAdminToolbar>
          <div className="sa-toolbar__row">
            <div className="flex-1 min-w-0 relative">
              <span className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-[var(--sa-soft)]">
                <SuperAdminIcon name="search" className="h-4 w-4" />
              </span>
              <input
                className="premium-select w-full pl-10"
                value={query}
                onChange={(event) => {
                  setPage(1);
                  setQuery(event.target.value);
                }}
                placeholder="Cerca per associazione, email o referente..."
              />
            </div>
            <div className="sa-toolbar__field">
              <label>Stato pratica</label>
              <select
                className="premium-select"
                value={statusFilter}
                onChange={(event) => {
                  setPage(1);
                  setStatusFilter(event.target.value);
                }}
              >
                <option value="todo">Da fare</option>
                {STATUS_OPTIONS.map((option) => (
                  <option key={option.value || "all"} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </div>
            <div className="sa-toolbar__field">
              <label>Ordine</label>
              <select
                className="premium-select"
                value={order}
                onChange={(event) => {
                  setPage(1);
                  setOrder(event.target.value as "oldest" | "newest");
                }}
              >
                <option value="oldest">Dalla richiesta più vecchia</option>
                <option value="newest">Dalla richiesta più recente</option>
              </select>
            </div>
            <SuperAdminActionButton
              icon="refresh"
              onClick={() => {
                setQuery("");
                if (!query && !statusFilter && order === "newest" && page === 1) {
                  void loadList();
                }
                setStatusFilter("");
                setOrder("newest");
                setPage(1);
              }}
            >
              Reset / aggiorna
            </SuperAdminActionButton>
          </div>
        </SuperAdminToolbar>
      )}

      {error && (
        <div className="rounded-xl border border-red-200/50 bg-red-50/50 p-5 flex items-center gap-3 animate-in slide-in-from-top-2">
          <svg className="h-5 w-5 text-red-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
          <p className="text-sm font-bold text-red-900">{error}</p>
        </div>
      )}

      <div className="sa-master-detail">
        <div className="surface overflow-hidden border-neutral-200/60 shadow-premium-lg">
          {compact ? (
            loading ? <p className="p-5 text-sm text-neutral-600" role="status">Caricamento delle richieste…</p> :
              items.length ? <ul role="list" aria-label="Richieste di affiliazione" className="sa-affiliation-card-list">
                {items.map(item => {
                  const status = resolveStatusMeta(affiliationStatusMeta, item.status);
                  const payment = resolveStatusMeta(affiliationPaymentStatusMeta, item.payment_status);
                  const documentsApproved = item.documents_approved ?? 0;
                  const documentsRequired = item.documents_required ?? FALLBACK_REQUIRED_DOCUMENTS;
                  return <li key={item.id}>
                    <button type="button" className="sa-affiliation-card" onClick={event => selectApplication(item.id, event.currentTarget)}
                      aria-label={`Apri pratica ${item.organization_name || `n. ${item.id}`}`}>
                      <span className="sa-affiliation-card__top">
                        <strong>{item.organization_name || `Pratica n. ${item.id}`}</strong>
                        <span className="sa-affiliation-card__date">{formatDate(item.submitted_at || item.created_at).split(",")[0]}</span>
                      </span>
                      <span className="sa-affiliation-card__docs">Documenti {documentsApproved} di {documentsRequired}</span>
                      <span className="sa-affiliation-card__states">
                        <span className={`rounded-full px-2 py-1 text-xs font-semibold ${status.tone}`}>{status.label}</span>
                        <span className={`rounded-full px-2 py-1 text-xs font-semibold ${payment.tone}`}>{payment.label}</span>
                        {item.activation_pending && <span className="text-xs text-neutral-600">Accesso da abilitare</span>}
                      </span>
                    </button>
                  </li>;
                })}
              </ul> : <p className="p-5 text-sm text-neutral-600">Nessuna richiesta trovata.</p>
          ) : <div className="overflow-x-auto">
            <table className="w-full text-left">
              <thead>
                <tr className="border-b border-neutral-100 bg-neutral-50/50">
                  <th className="px-4 py-4 text-[10px] font-bold uppercase tracking-[0.2em] text-neutral-400">Associazione</th>
                  <th className="px-4 py-4 text-[10px] font-bold uppercase tracking-[0.2em] text-neutral-400">Stato Pratica</th>
                  <th className="px-4 py-4 text-[10px] font-bold uppercase tracking-[0.2em] text-neutral-400">Pagamento</th>
                  <th className="px-4 py-4 text-[10px] font-bold uppercase tracking-[0.2em] text-neutral-400 text-right">Data</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-neutral-50">
                {loading ? (
                  <tr>
                    <td className="px-4 py-16 text-center" colSpan={4}>
                      <div className="inline-flex items-center gap-2 text-xs font-bold text-neutral-400 uppercase tracking-widest animate-pulse">
                        <span className="h-2 w-2 rounded-full bg-brand" />
                        Sincronizzazione database...
                      </div>
                    </td>
                  </tr>
                ) : items.length === 0 ? (
                  <tr>
                    <td className="px-4 py-16 text-center" colSpan={4}>
                      <p className="text-xs font-bold text-neutral-300 uppercase tracking-widest">Nessun record trovato</p>
                    </td>
                  </tr>
                ) : (
                  items.map((item) => {
                    const status = resolveStatusMeta(affiliationStatusMeta, item.status);
                    const payment = resolveStatusMeta(affiliationPaymentStatusMeta, item.payment_status);
                    return (
                      <tr
                        key={item.id}
                        className={`group cursor-pointer transition-all duration-200 hover:bg-brand/[0.02] ${
                          selectedId === item.id ? "bg-brand/[0.05]" : ""
                        }`}
                        onClick={() => selectApplication(item.id)}
                      >
                      <td className="px-4 py-4">
                        <button type="button" onClick={event => { event.stopPropagation(); selectApplication(item.id, event.currentTarget); }}
                          className={`text-left text-sm font-bold transition-colors ${selectedId === item.id ? 'text-brand' : 'text-neutral-900 group-hover:text-brand'}`}>
                          {item.organization_name || "N/D"}
                        </button>
                        <p className="text-[10px] text-neutral-400 mt-0.5 uppercase tracking-tighter truncate max-w-[180px]">
                          {item.applicant_email}
                        </p>
                      </td>
                      <td className="px-4 py-4">
                        <span className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-bold uppercase tracking-tighter ring-1 ring-inset ${status.tone}`}>
                          {status.label}
                        </span>
                        {item.activation_pending && <p className="mt-1 text-xs text-neutral-500">Accesso da abilitare</p>}
                      </td>
                      <td className="px-4 py-4">
                        <span className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-bold uppercase tracking-tighter ring-1 ring-inset ${payment.tone}`}>
                          {payment.label}
                        </span>
                      </td>
                      <td className="px-4 py-4 text-right">
                        <p className="text-[11px] font-bold text-neutral-500 tabular-nums">
                          {formatDate(item.submitted_at || item.created_at).split(',')[0]}
                        </p>
                        <p className="text-[9px] text-neutral-400 uppercase tracking-tighter">
                          {formatDate(item.submitted_at || item.created_at).split(',')[1] || ''}
                        </p>
                      </td>
                    </tr>
                  );
                  })
                )}
              </tbody>
            </table>
          </div>}
          <div className="flex items-center justify-between border-t border-neutral-100 bg-neutral-50/30 px-4 py-3">
            <p className="text-[10px] font-bold uppercase tracking-widest text-neutral-400">
              Pagina {page} / {totalPages}
            </p>
            <div className="flex gap-1">
              <button
                className="btn-ghost !px-3 !py-1 !text-[10px] font-bold uppercase tracking-widest disabled:opacity-30"
                disabled={page <= 1}
                onClick={() => setPage((prev) => Math.max(1, prev - 1))}
              >
                ← Precedente
              </button>
              <button
                className="btn-ghost !px-3 !py-1 !text-[10px] font-bold uppercase tracking-widest disabled:opacity-30"
                disabled={page >= totalPages}
                onClick={() => setPage((prev) => Math.min(totalPages, prev + 1))}
              >
                Successiva →
              </button>
            </div>
          </div>
        </div>

        <AffiliationDetailContainer compact={compact} heading={detail?.id === selectedId ? detail.organization_name || "Dettaglio affiliazione" : "Dettaglio affiliazione"}
          footer={compact ? detailFooter : undefined}
          open={Boolean(selectedId && detailOpen && !previewDocument && !confirmModal && !promptModal && !verification)} onClose={closeDetail}>
          {!selectedId ? (
            <div className="p-12 text-center flex flex-col items-center space-y-4">
              <div className="h-16 w-16 rounded-full bg-neutral-100 text-neutral-300 flex items-center justify-center">
                <svg className="h-8 w-8" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
              </div>
              <p className="text-sm font-bold text-neutral-400 uppercase tracking-widest">Seleziona una pratica</p>
            </div>
          ) : detailError?.id === selectedId ? (
            <div className="space-y-3 p-5">
              <p role="alert" className="text-sm text-neutral-700">{detailError.message}</p>
              <button className="btn-ghost" type="button" onClick={() => void loadDetail(selectedId)}>Riprova</button>
            </div>
          ) : detailLoading || !detail || detail.id !== selectedId ? (
            <div className="space-y-6 p-5 sm:p-8" role="status" aria-label="Caricamento della richiesta">
              <Skeleton className="h-8 w-2/3" />
              <div className="space-y-3">
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-5/6" />
                <Skeleton className="h-4 w-4/6" />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <Skeleton className="h-24 rounded-xl" />
                <Skeleton className="h-24 rounded-xl" />
              </div>
            </div>
          ) : (
            <div className="animate-in fade-in slide-in-from-right-4 duration-500">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-neutral-100 p-4 sm:p-6">
                <div className="min-w-0">
                  <p className="sa-affiliation-identity">
                    {detail.applicant_full_name || detail.applicant_email || "Referente"}
                    <span aria-hidden="true"> · </span>
                    {detail.payment_config.reference_code || `AFF-${String(detail.id).padStart(6, "0")}`}
                  </p>
                  {!compact && <h3 className="text-xl font-bold text-neutral-900 tracking-tight leading-tight">{detail.organization_name || "Associazione"}</h3>}
                </div>
                <div className="flex items-center gap-2">
                  <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-bold uppercase tracking-tighter ring-1 ring-inset ${detailStatus.tone}`}>
                    {detailStatus.label}
                  </span>
                  {compact && (detail.status === "draft" || detail.status === "under_review" || detail.status === "changes_requested") && (
                    <div className="relative" ref={detailMenuRef}>
                      <button type="button" className="sa-affiliation-menu-trigger"
                        aria-expanded={detailMenuOpen} aria-label="Altre azioni sulla pratica"
                        onClick={() => setDetailMenuOpen((current) => !current)}>
                        <span aria-hidden="true">⋯</span>
                      </button>
                      {detailMenuOpen && (
                        <div role="group" aria-label="Altre azioni sulla pratica" className="sa-affiliation-menu">
                          {detail.status !== "draft" && (
                            <button type="button" onClick={() => { setDetailMenuOpen(false); void onRequestChanges(); }}>
                              Chiedi modifiche
                            </button>
                          )}
                          {detail.status === "draft" && (
                            <button type="button" className="text-red-600" onClick={() => { setDetailMenuOpen(false); void onDeleteDraft(); }}>
                              Elimina bozza
                            </button>
                          )}
                          {detail.status !== "draft" && (
                            <button type="button" className="text-red-600" onClick={() => { setDetailMenuOpen(false); void onReject(); }}>
                              Rifiuta richiesta
                            </button>
                          )}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </div>

              <div className="space-y-6 p-4 sm:p-6">
                <div className="sa-affiliation-steps" aria-label="Stato della pratica">
                  <div className="sa-affiliation-step">
                    <span>1. Documenti</span>
                    <strong>{approvedDocumentsCount} di {requiredDocumentsTotal}</strong>
                  </div>
                  <div className="sa-affiliation-step">
                    <span>2. Pagamento</span>
                    <strong>{paymentConfirmed ? "Verificato" : "Da verificare"}</strong>
                  </div>
                  <div className="sa-affiliation-step">
                    <span>3. Accesso</span>
                    <strong>{accessState}</strong>
                  </div>
                </div>

                {documentPanel}
                <section aria-labelledby="affiliation-payment-heading" className="space-y-3 rounded-xl border border-neutral-200 bg-neutral-50 p-4">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <h4 id="affiliation-payment-heading" className="text-sm font-bold text-neutral-800">Pagamento</h4>
                      {detail.payment_method && (
                        <p className="mt-1 text-sm text-neutral-700">
                          {PAYMENT_METHOD_LABELS[detail.payment_method] ?? detail.payment_method}
                          {detail.payment_amount_cents > 0 && ` · ${new Intl.NumberFormat("it-IT", {
                            style: "currency",
                            currency: detail.payment_config.fee_currency,
                          }).format(detail.payment_amount_cents / 100)}`}
                        </p>
                      )}
                    </div>
                    <span className={`rounded-full border px-2 py-0.5 text-xs font-bold uppercase tracking-tighter ${detailPaymentStatus.tone}`}>
                      {detailPaymentStatus.label}
                    </span>
                  </div>
                  {detail.activation_pending && (
                    <p className="text-sm text-neutral-700">
                      <strong>Accesso sospeso.</strong>{" "}
                      {paymentConfirmed ? "Puoi abilitare l’accesso all’associazione." : "Verifica il pagamento prima di abilitare l’accesso."}
                    </p>
                  )}
                  {(canEnableAccess || canReviewPayment) && (
                    <div className="flex flex-wrap gap-2">
                      {canEnableAccess && (
                        <SuperAdminActionButton tone="primary" className="w-full sm:w-auto" disabled={actionLoading} onClick={onActivate}>
                          Abilita accesso
                        </SuperAdminActionButton>
                      )}
                      {canReviewPayment && (
                        <SuperAdminActionButton
                          tone={paymentConfirmed ? "default" : "primary"}
                          className="w-full sm:w-auto"
                          disabled={actionLoading}
                          onClick={() => onChangePayment(!paymentConfirmed)}
                        >
                          {paymentConfirmed ? "Rimetti il pagamento in sospeso" : "Conferma pagamento"}
                        </SuperAdminActionButton>
                      )}
                    </div>
                  )}
                </section>

                {/* Details Grid */}
                <div className="grid gap-6 sm:grid-cols-2">
                  <div className="space-y-4">
                    <h4 className="text-[10px] font-bold uppercase tracking-[0.2em] text-neutral-400">Anagrafica Richiedente</h4>
                    <div className="space-y-2.5">
                      <div className="flex items-center gap-2 text-sm">
                        <span className="text-neutral-400 w-5">👤</span>
                        <span className="font-bold text-neutral-700">{detail.applicant_full_name || "-"}</span>
                      </div>
                      <div className="flex items-center gap-2 text-sm">
                        <span className="text-neutral-400 w-5">✉️</span>
                        <span className="font-medium text-brand truncate">{detail.applicant_email || "-"}</span>
                      </div>
                      <div className="flex items-center gap-2 text-sm">
                        <span className="text-neutral-400 w-5">📞</span>
                        <span className="font-medium text-neutral-600">{detail.applicant_phone || "-"}</span>
                      </div>
                    </div>
                  </div>
                  <div className="space-y-4">
                    <h4 className="text-[10px] font-bold uppercase tracking-[0.2em] text-neutral-400">Dati Amministrativi</h4>
                    <div className="space-y-2.5">
                      <div className="flex items-center gap-2 text-sm">
                        <span className="text-neutral-400 w-5">📄</span>
                        <span className={`rounded-full border px-2 py-0.5 text-xs font-bold uppercase tracking-tighter ${detailDocsStatus.tone}`}>{detailDocsStatus.label}</span>
                      </div>
                    </div>
                  </div>
                </div>

                {detail.notes?.trim() && (
                  <section className="rounded-2xl border border-neutral-200 bg-neutral-50 p-5">
                    <h4 className="text-sm font-bold text-neutral-800">Note del richiedente</h4>
                    <p className="mt-2 whitespace-pre-wrap break-words text-sm text-neutral-700">{detail.notes}</p>
                  </section>
                )}

                {/* Referral Info */}
                {detail.referral && (
                  <div className="rounded-2xl border border-cyan-100 bg-cyan-50/30 p-5 relative overflow-hidden group">
                    <div className="relative z-10">
                      <div className="flex items-center gap-2 mb-3">
                        <span className="text-lg">🔗</span>
                        <h4 className="text-[10px] font-bold uppercase tracking-[0.2em] text-cyan-700">Programma Referral</h4>
                      </div>
                      <div className="grid gap-3">
                        <p className="text-sm text-cyan-900 leading-relaxed">
                          Invitata da: <strong className="font-bold">{detail.referral.referrer_org_name || "-"}</strong>
                          <span className="ml-1.5 text-xs text-cyan-600/70 font-mono">[{detail.referral.referrer_org_slug}]</span>
                        </p>
                        <div className="flex flex-wrap gap-2">
                          <span className="inline-flex items-center rounded-lg bg-cyan-100 px-2 py-1 text-[10px] font-bold uppercase text-cyan-700">
                            Stato: {detailReferralStatus.label}
                          </span>
                          {detail.referral.reward_title && (
                            <span className="inline-flex items-center rounded-lg bg-success-soft px-2 py-1 text-[10px] font-bold uppercase text-success">
                              Premio: {detail.referral.reward_title}
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                    <div className="absolute -right-8 -bottom-8 h-24 w-24 rounded-full bg-cyan-100/20 blur-2xl group-hover:bg-cyan-100/40 transition-colors duration-500" />
                  </div>
                )}

                {!compact && canReviewDocuments && (
                  <div className="pt-6 border-t border-neutral-100">
                    <h4 className="text-[10px] font-bold uppercase tracking-[0.2em] text-neutral-400 mb-2 text-center">Azioni sulla pratica</h4>
                    <p className="sa-affiliation-missing">{missingSummary}</p>
                    <div className="flex flex-wrap gap-3">
                      {detail.status === "draft" && (
                        <button
                          className="flex-1 bg-red-50 text-red-700 text-[10px] font-bold uppercase tracking-widest py-3 rounded-xl border border-red-100 hover:bg-red-600 hover:text-white transition-all disabled:opacity-50"
                          disabled={actionLoading}
                          onClick={onDeleteDraft}
                        >
                          Elimina Bozza
                        </button>
                      )}
                      <div className="grid gap-3 w-full mt-2 grid-cols-1 sm:grid-cols-3">
                        {detail.status !== "draft" && detail.status !== "approved" && detail.status !== "rejected" && (
                          <button
                            className="bg-neutral-900 text-white text-[10px] font-bold uppercase tracking-widest py-3 rounded-xl shadow-lg shadow-black/10 hover:bg-neutral-800 transition-all disabled:opacity-50"
                            disabled={actionLoading}
                            onClick={onRequestChanges}
                          >
                            Modifiche
                          </button>
                        )}
                        {detail.status !== "approved" && detail.status !== "rejected" && (
                          <button
                            className="bg-brand text-white text-[10px] font-bold uppercase tracking-widest py-3 rounded-xl shadow-lg shadow-brand/20 hover:bg-brand-light transition-all disabled:opacity-40 disabled:cursor-not-allowed"
                            disabled={actionLoading || !canApproveAffiliation}
                            title={!canApproveAffiliation ? missingSummary : undefined}
                            onClick={onApprove}
                          >
                            Approva affiliazione
                          </button>
                        )}
                        {detail.status !== "draft" && detail.status !== "approved" && detail.status !== "rejected" && (
                          <button
                            className="bg-red-600 text-white text-[10px] font-bold uppercase tracking-widest py-3 rounded-xl shadow-lg shadow-red-200 hover:bg-red-700 transition-all disabled:opacity-50"
                            disabled={actionLoading}
                            onClick={onReject}
                          >
                            Rigetta
                          </button>
                        )}
                      </div>
                    </div>
                    {actionLoading && (
                      <p className="mt-4 text-center text-[10px] font-bold text-brand uppercase tracking-widest animate-pulse">Esecuzione comando governance in corso...</p>
                    )}
                  </div>
                )}
              </div>
            </div>
          )}
        </AffiliationDetailContainer>
      </div>
      <ModalShell open={previewDocument !== null} onClose={closeDocument}
        title={previewDocument ? DOCUMENT_LABELS[previewDocument.doc_type] || "Documento della richiesta" : "Documento della richiesta"}
        description={previewDocument && previewDocument.status !== "approved"
          ? `Documento ${previewPendingIndex} di ${pendingDocuments.length} da controllare${previewDocument.filename ? ` · ${previewDocument.filename}` : ""}`
          : previewDocument?.filename ?? undefined}
        placement={compact ? "bottom" : "center"}
        closeDisabled={actionLoading}
        closeOnEscape={!actionLoading}
        closeOnOverlay={!actionLoading}
        sizeClassName="max-w-4xl sa-affiliation-preview-panel sa-affiliation-doc-panel"
        contentClassName="p-0"
        footerClassName="sa-affiliation-doc-footer"
        footer={previewDocument && detail && canReviewDocuments && previewDocument.status !== "approved" ? (
          <>
            <button
              type="button"
              className="sa-affiliation-reject"
              disabled={!documentNote.trim() || actionLoading}
              onClick={() => void handleDocumentDecision(previewDocument, "rejected", documentNote)}
            >
              Rifiuta
            </button>
            <button
              type="button"
              className="sa-affiliation-approve"
              disabled={actionLoading}
              onClick={() => void handleDocumentDecision(previewDocument, "approved")}
            >
              Approva e avanti
            </button>
          </>
        ) : null}>
        {previewDocument && selectedId && (
          <div className="sa-affiliation-doc-body">
            <div className="sa-affiliation-doc-preview">
              <ProtectedDocumentPreview
                key={previewDocument.id}
                path={`/api/super-admin/affiliations/${selectedId}/documents/${previewDocument.id}`}
                filename={previewDocument.filename || `${previewDocument.doc_type}-${previewDocument.id}`}
                mimeType={previewDocument.mime_type}
              />
            </div>
            {canReviewDocuments && previewDocument.status !== "approved" && (
              <label className="sa-affiliation-doc-note">
                <span>Motivo del rifiuto</span>
                <textarea
                  value={documentNote}
                  onChange={(event) => setDocumentNote(event.target.value)}
                  placeholder="Obbligatorio solo se rifiuti"
                  rows={3}
                />
              </label>
            )}
          </div>
        )}
      </ModalShell>
      <ConfirmModal
        open={Boolean(confirmModal)}
        title={confirmModal?.title ?? ""}
        description={confirmModal?.description ?? ""}
        confirmLabel={confirmModal?.confirmLabel ?? "Conferma"}
        tone={confirmModal?.tone ?? "brand"}
        confirmState={modalActionState}
        errorMessage={modalError}
        onClose={closeModalState}
        onConfirm={() => {
          if (confirmModal) {
            void confirmModal.onConfirm();
          }
        }}
      />
      <PromptModal
        open={Boolean(promptModal)}
        title={promptModal?.title ?? ""}
        description={promptModal?.description ?? ""}
        label={promptModal?.label ?? ""}
        placeholder={promptModal?.placeholder}
        initialValue={promptModal?.initialValue}
        confirmLabel={promptModal?.confirmLabel ?? "Conferma"}
        confirmState={modalActionState}
        error={modalError}
        onClose={closeModalState}
        onConfirm={(value) => {
          if (promptModal) {
            void promptModal.onConfirm(value);
          }
        }}
      />
      {verification && (
        <ModalShell
          open
          title="Verifica di sicurezza"
          description="Inserisci un codice MFA o di recupero per completare l’operazione."
          onClose={closeModalState}
        >
          <form onSubmit={(event) => {
            event.preventDefault();
            const code = verificationCode.trim();
            if (code && modalActionState === "idle") {
              void runModalAction(verification.successMessage, async () => {
                await stepUpSuperAdmin(code);
                setVerificationCode("");
                await verification.run();
              });
            }
          }}>
            <label htmlFor="affiliation-mfa-code" className="text-sm font-semibold">Codice MFA o di recupero</label>
            <input id="affiliation-mfa-code" className="theme-input mt-2 w-full" autoComplete="one-time-code"
              value={verificationCode} onChange={(event) => setVerificationCode(event.target.value)} />
            {modalError && <p className="mt-3 text-sm text-red-700" role="alert">{modalError}</p>}
            <button type="submit" className="btn-primary mt-4" disabled={!verificationCode.trim() || modalActionState !== "idle"}>
              Verifica codice
            </button>
          </form>
        </ModalShell>
      )}
    </div>
  );
};

export default SuperAdminAffiliations;
