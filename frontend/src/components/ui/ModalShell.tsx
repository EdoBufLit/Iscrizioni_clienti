import { type ReactNode, type RefObject, useEffect, useId, useRef } from "react";

type ModalShellProps = {
  open: boolean;
  title: string;
  description?: string;
  beforeHeader?: ReactNode;
  children: ReactNode;
  footer?: ReactNode;
  onClose: () => void;
  sizeClassName?: string;
  zIndexClassName?: string;
  closeOnOverlay?: boolean;
  closeOnEscape?: boolean;
  closeDisabled?: boolean;
  contentClassName?: string;
  footerClassName?: string;
  initialFocusRef?: RefObject<HTMLElement>;
  placement?: "center" | "bottom";
};

const dialogStack: HTMLDivElement[] = [];
let previousBodyOverflow = "";
const focusableSelector = 'a[href], button:not([disabled]), textarea:not([disabled]), input:not([disabled]), select:not([disabled]), [contenteditable="true"], [tabindex]:not([tabindex="-1"])';

function dialogControls(panel: HTMLDivElement) {
  return Array.from(panel.querySelectorAll<HTMLElement>(focusableSelector)).filter(
    (node) => !node.hasAttribute("disabled") && node.tabIndex !== -1 && !node.closest("[hidden], [inert]"),
  );
}

const ModalShell = ({
  open,
  title,
  description,
  beforeHeader,
  children,
  footer,
  onClose,
  sizeClassName = "max-w-lg",
  zIndexClassName = "z-[90]",
  closeOnOverlay = true,
  closeOnEscape = true,
  closeDisabled = false,
  contentClassName = "p-6",
  footerClassName = "",
  initialFocusRef,
  placement = "center",
}: ModalShellProps) => {
  const titleId = useId();
  const descriptionId = useId();
  const panelRef = useRef<HTMLDivElement | null>(null);
  const keyboardOptions = useRef({ onClose, closeOnEscape });
  useEffect(() => { keyboardOptions.current = { onClose, closeOnEscape }; }, [onClose, closeOnEscape]);

  useEffect(() => {
    const panel = panelRef.current;
    if (!open || !panel) return;
    const previousFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    if (dialogStack.length === 0) {
      previousBodyOverflow = document.body.style.overflow;
      document.body.style.overflow = "hidden";
    }
    dialogStack.push(panel);

    const isTop = () => dialogStack[dialogStack.length - 1] === panel;
    const focusFrame = window.requestAnimationFrame(() => {
      if (isTop()) (initialFocusRef?.current ?? dialogControls(panel)[0] ?? panel).focus();
    });

    const handleKeyDown = (event: KeyboardEvent) => {
      if (!isTop() || event.defaultPrevented) return;
      if (event.key === "Escape" && keyboardOptions.current.closeOnEscape) {
        event.preventDefault();
        keyboardOptions.current.onClose();
        return;
      }

      if (event.key !== "Tab") return;
      const nodes = dialogControls(panel);
      if (nodes.length === 0) {
        event.preventDefault();
        panel.focus();
        return;
      }

      const first = nodes[0];
      const last = nodes[nodes.length - 1];
      if (!panel.contains(document.activeElement)) {
        event.preventDefault();
        (event.shiftKey ? last : first).focus();
      } else if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => {
      window.cancelAnimationFrame(focusFrame);
      window.removeEventListener("keydown", handleKeyDown);
      const wasTop = isTop();
      dialogStack.splice(dialogStack.indexOf(panel), 1);
      const next = dialogStack[dialogStack.length - 1];
      if (!next) document.body.style.overflow = previousBodyOverflow;
      if (wasTop) {
        if (previousFocus?.isConnected && (!next || next.contains(previousFocus))) previousFocus.focus();
        else if (next) (dialogControls(next)[0] ?? next).focus();
      }
    };
  }, [initialFocusRef, open]);

  if (!open) {
    return null;
  }

  return (
    <div
      className={`modal-overlay fixed inset-0 ${zIndexClassName} flex ${placement === "bottom" ? "items-end p-0" : "items-center p-4"} justify-center backdrop-blur-sm animate-in fade-in duration-200`}
      role="dialog"
      aria-modal="true"
      aria-labelledby={titleId}
      aria-describedby={description ? descriptionId : undefined}
      onClick={(event) => {
        if (closeOnOverlay && event.target === event.currentTarget) {
          onClose();
        }
      }}
    >
      <div
        ref={panelRef}
        className={`modal-panel modal-shell-panel relative w-full ${sizeClassName} ${contentClassName}`}
        tabIndex={-1}
      >
        {beforeHeader}
        <div className="modal-shell-header flex items-start justify-between gap-4">
          <div className="pr-10">
            <h3 id={titleId} className="text-lg font-semibold text-neutral-900">{title}</h3>
            {description ? (
              <p id={descriptionId} className="mt-1 text-sm leading-6 text-neutral-500">{description}</p>
            ) : null}
          </div>
          <button
            type="button"
            className="modal-close absolute right-4 top-4 rounded-full p-2 transition"
            onClick={onClose}
            aria-label="Chiudi finestra"
            disabled={closeDisabled}
          >
            <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 6l12 12M18 6l-12 12" />
            </svg>
          </button>
        </div>

        <div className="modal-shell-body mt-5">{children}</div>

        {footer ? <div className={`mt-6 flex flex-wrap justify-end gap-3 ${footerClassName}`.trim()}>{footer}</div> : null}
      </div>
    </div>
  );
};

export default ModalShell;
