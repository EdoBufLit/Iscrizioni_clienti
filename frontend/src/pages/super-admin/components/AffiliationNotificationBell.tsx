import { useCallback, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { useNavigate } from "react-router-dom";
import ModalShell from "../../../components/ui/ModalShell";
import { AuthError } from "../../../lib/api";
import {
  fetchAffiliationNotices,
  markAffiliationNoticeRead,
  type SuperAdminAffiliationNotice,
  type SuperAdminAffiliationNoticeFeed,
} from "../../../lib/superAdminAffiliationNotifications";
import { startVisiblePolling } from "../../../lib/visiblePolling";

const noticeDate = new Intl.DateTimeFormat("it-IT", {
  dateStyle: "short",
  timeStyle: "short",
  timeZone: "Europe/Rome",
});

export default function AffiliationNotificationBell() {
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [feed, setFeed] = useState<SuperAdminAffiliationNoticeFeed | null>(null);
  const [error, setError] = useState("");
  const [openingId, setOpeningId] = useState<number | null>(null);
  const lastChange = useRef(0);
  const close = useCallback(() => setOpen(false), []);
  const unread = feed?.unread_count ?? 0;

  useEffect(() => {
    const initialRequest = new AbortController();
    async function refresh(signal: AbortSignal) {
      const requestChange = lastChange.current;
      try {
        const nextFeed = await fetchAffiliationNotices(signal);
        if (signal.aborted || requestChange !== lastChange.current) return;
        setFeed(nextFeed);
        setError("");
      } catch (reason) {
        if (signal.aborted || requestChange !== lastChange.current) return;
        if (reason instanceof AuthError) {
          navigate("/super-admin/login", { replace: true });
          return;
        }
        setError("Impossibile caricare le notifiche.");
        throw reason;
      }
    }

    void refresh(initialRequest.signal).catch(() => undefined);
    const stopPolling = startVisiblePolling(refresh, 30000);
    return () => {
      initialRequest.abort();
      stopPolling();
    };
  }, [navigate, open]);

  async function visit(item: SuperAdminAffiliationNotice) {
    if (openingId !== null) return;
    setOpeningId(item.id);
    setError("");
    try {
      if (!item.is_read) {
        await markAffiliationNoticeRead(item.id);
        lastChange.current += 1;
        setFeed((current) => current && {
          items: current.items.map((entry) => entry.id === item.id ? { ...entry, is_read: true } : entry),
          unread_count: Math.max(0, current.unread_count - 1),
        });
      }
      close();
      navigate(`/super-admin/affiliazioni?applicationId=${item.application_id}`);
    } catch (reason) {
      if (reason instanceof AuthError) {
        navigate("/super-admin/login", { replace: true });
      } else {
        setError("Impossibile segnare la notifica come letta.");
      }
    } finally {
      setOpeningId(null);
    }
  }

  return (
    <>
      <button
        type="button"
        className="sa-btn relative !min-h-10 !px-2.5"
        aria-label={unread ? `Notifiche: ${unread} da leggere` : "Notifiche"}
        aria-haspopup="dialog"
        aria-expanded={open}
        onClick={() => setOpen(true)}
      >
        <svg aria-hidden="true" className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
          <path strokeLinecap="round" strokeLinejoin="round" d="M14.5 19a2.5 2.5 0 0 1-5 0M18 8a6 6 0 0 0-12 0v3l-2 5h16l-2-5V8Z" />
        </svg>
        {unread > 0 && (
          <span aria-hidden="true" className="absolute -right-1.5 -top-1.5 rounded-full bg-[var(--sa-brand)] px-1.5 py-0.5 text-[10px] font-bold leading-none text-[var(--sa-on-brand)]">
            {unread > 9 ? "9+" : unread}
          </span>
        )}
      </button>
      {open && createPortal(
        <div className="super-admin-v2 !min-h-0">
          <ModalShell open title="Notifiche di affiliazione" onClose={close}>
            {error && <p role="alert" className="mb-3 text-sm text-[var(--sa-danger)]">{error}</p>}
            {!feed && !error && <p role="status">Caricamento notifiche…</p>}
            {feed && feed.items.length === 0 && <p>Nessuna richiesta di affiliazione.</p>}
            {feed && feed.items.length > 0 && (
              <ul className="max-h-[55vh] space-y-2 overflow-y-auto p-1">
                {feed.items.map((item) => (
                  <li key={item.id}>
                    <button
                      type="button"
                      disabled={openingId !== null}
                      className={`w-full rounded-xl border border-[var(--sa-line)] p-3 text-left hover:border-[var(--sa-brand)] ${item.is_read ? "" : "bg-[var(--sa-bg-soft)]"}`}
                      onClick={() => void visit(item)}
                    >
                      <span className="flex flex-wrap items-baseline justify-between gap-1">
                        <strong>{item.organization_name}</strong>
                        {!item.is_read && <span className="text-xs font-semibold text-[var(--sa-brand-strong)]">Da leggere</span>}
                      </span>
                      <span className="mt-1 flex flex-wrap gap-x-3 gap-y-1 text-xs text-[var(--sa-muted)]">
                        <span>Richiesta #{item.application_id}</span>
                        <time dateTime={item.created_at}>{noticeDate.format(new Date(item.created_at))}</time>
                        {item.payment_status && (
                          <span>{["paid", "verified"].includes(item.payment_status) ? "Pagamento confermato all’invio" : "Inviata senza pagamento confermato"}</span>
                        )}
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </ModalShell>
        </div>,
        document.body,
      )}
    </>
  );
}
