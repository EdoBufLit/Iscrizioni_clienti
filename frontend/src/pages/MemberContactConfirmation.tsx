import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { authorizeMemberEmailChange, confirmMemberContactChange } from "../lib/api";
import { useAnnualPlatformPreviewEnabled } from "../lib/annualPlatformPreview";
import { applySeo } from "../lib/seo";

const MemberContactConfirmation = () => {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") || "";
  const isAuthorization = searchParams.get("action") === "authorize";
  const annualPreview = useAnnualPlatformPreviewEnabled();
  const Wrapper = annualPreview ? "div" : "main";
  const [status, setStatus] = useState<"ready" | "busy" | "success" | "error">("ready");
  const [message, setMessage] = useState("");

  useEffect(() => {
    applySeo({ title: "Conferma contatto", description: "Conferma modifica contatto ASSONAM", noindex: true });
  }, []);

  const confirm = async () => {
    if (!token || status === "busy") return;
    setStatus("busy");
    setMessage("");
    try {
      if (isAuthorization) {
        await authorizeMemberEmailChange(token);
        window.history.replaceState({}, document.title, "/conferma-contatto");
        setStatus("success");
        setMessage("Modifica autorizzata dalla vecchia email. Ora conferma il link ricevuto al nuovo indirizzo.");
        return;
      }
      const field = await confirmMemberContactChange(token);
      window.history.replaceState({}, document.title, "/conferma-contatto");
      setStatus("success");
      setMessage(field === "email" ? "Il nuovo indirizzo di contatto per questa associazione è stato salvato. L’email di accesso al tuo account personale resta invariata." : "Il nuovo numero di telefono è stato salvato.");
    } catch (caught) {
      setStatus("error");
      setMessage(caught instanceof Error ? caught.message : "Il link non è valido.");
    }
  };

  return (
    <Wrapper className="annual-auth-legacy-wrap container-shell flex min-h-[65vh] items-center justify-center py-12">
      <section className="surface w-full max-w-xl p-7 text-center" aria-labelledby="contact-confirm-title">
        <p className="annual-auth-legacy-brand text-xs font-semibold uppercase tracking-[0.18em] text-neutral-500">Sicurezza account</p>
        <h1 id="contact-confirm-title" className={annualPreview ? "auth-title" : "mt-2 text-2xl font-bold text-neutral-950"}>
          {isAuthorization ? "Autorizza modifica email" : "Conferma modifica contatto"}
        </h1>
        {status === "success" ? (
          <div className={`mt-6 rounded-xl p-4 text-sm font-medium ${annualPreview ? "auth-note" : "border border-emerald-200 bg-emerald-50 text-emerald-900"}`} role="status">{message}</div>
        ) : (
          <>
            <p className={`mt-3 text-sm leading-6 ${annualPreview ? "auth-copy" : "text-neutral-600"}`}>
              {isAuthorization ? "Questa autorizzazione prova l’accesso al vecchio indirizzo. Per completare servirà anche il link inviato alla nuova email." : "La modifica verrà applicata solo dopo le verifiche richieste. Il link è monouso e non mostra dati personali."}
            </p>
            {status === "error" || !token ? <div className={`mt-5 rounded-xl p-4 text-sm ${annualPreview ? "auth-alert" : "border border-red-200 bg-red-50 text-red-800"}`} role="alert">{message || "Token mancante o non valido."}</div> : null}
            <button className="btn-primary mt-6 px-6 py-3" type="button" disabled={!token || status === "busy"} aria-busy={annualPreview && status === "busy" ? true : undefined} onClick={() => void confirm()}>{status === "busy" ? "Verifica in corso…" : isAuthorization ? "Autorizza modifica" : "Conferma modifica"}</button>
            {annualPreview && status === "busy" && <span className="sr-only" role="status">Verifica in corso…</span>}
          </>
        )}
        <div className="mt-6"><Link className={`text-sm font-semibold hover:underline ${annualPreview ? "auth-link" : "text-brand"}`} to="/dashboard/profilo">Vai al profilo</Link></div>
      </section>
    </Wrapper>
  );
};

export default MemberContactConfirmation;
