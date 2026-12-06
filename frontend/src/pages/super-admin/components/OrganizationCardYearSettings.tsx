import { useEffect, useState } from "react";
import {
  fetchOrganizationCardYearSettings,
  patchOrganizationCardYearSettings,
  type OrganizationCardYearSettings as CardYearSettings,
  type PatchOrganizationCardYearSettings,
} from "../../../lib/api";

export function useOrganizationCardYearSettings(orgId: number | null, enabled: boolean) {
  const [settings, setSettings] = useState<CardYearSettings | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [reload, setReload] = useState(0);
  const [selectedBatchId, setSelectedBatchId] = useState<number | null>(null);
  const [futureEnabled, setFutureEnabled] = useState(false);
  const [rollingValidity, setRollingValidity] = useState(false);
  const [batchChanges, setBatchChanges] = useState<Record<number, boolean>>({});

  useEffect(() => {
    setSettings(null);
    setError("");
    setLoading(false);
    setSelectedBatchId(null);
    setFutureEnabled(false);
    setRollingValidity(false);
    setBatchChanges({});
  }, [orgId]);

  useEffect(() => {
    if (!enabled || orgId === null) {
      setLoading(false);
      return;
    }
    if (settings?.organization_id === orgId) return;
    let active = true;
    setLoading(true);
    setError("");
    fetchOrganizationCardYearSettings(orgId)
      .then((result) => {
        if (!active) return;
        setSettings(result);
        setFutureEnabled(result.future_requests_next_year);
        setRollingValidity(result.annual_card_rolling_validity === true);
        setSelectedBatchId(result.batches[0]?.id ?? null);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Impossibile caricare le annualità tessere.");
      })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
    // Load lazily, preserving unsaved choices when moving between setup sections.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [orgId, enabled, reload]);

  const save = async () => {
    if (!settings || orgId !== settings.organization_id) return;
    const changedBatches = settings.batches.filter((batch) =>
      batchChanges[batch.id] !== undefined && batchChanges[batch.id] !== batch.next_year_enabled,
    );
    const futureChanged = futureEnabled !== settings.future_requests_next_year;
    const rollingChanged = rollingValidity !== (settings.annual_card_rolling_validity === true);
    const patches: PatchOrganizationCardYearSettings[] = changedBatches.map((batch) => ({
      batch_id: batch.id,
      batch_next_year: batchChanges[batch.id],
    }));
    if (rollingChanged && rollingValidity) {
      const rollingPatch: PatchOrganizationCardYearSettings = { annual_card_rolling_validity: true };
      if (futureChanged) rollingPatch.future_requests_next_year = futureEnabled;
      patches.push(rollingPatch);
    } else if (futureChanged || rollingChanged) {
      if (!patches.length) patches.push({});
      if (futureChanged) patches[0].future_requests_next_year = futureEnabled;
      if (rollingChanged) patches[0].annual_card_rolling_validity = false;
    }
    for (const patch of patches) {
      const result = await patchOrganizationCardYearSettings(orgId, patch);
      setSettings(result);
      if (patch.batch_id !== undefined) {
        setBatchChanges((previous) => {
          const remaining = { ...previous };
          delete remaining[patch.batch_id!];
          return remaining;
        });
      }
    }
  };

  return {
    settings: settings?.organization_id === orgId ? settings : null,
    loading, error, selectedBatchId, setSelectedBatchId, futureEnabled, setFutureEnabled,
    rollingValidity, setRollingValidity,
    batchChanges,
    setBatchEnabled: (id: number, value: boolean) => setBatchChanges((previous) => ({ ...previous, [id]: value })),
    retry: () => setReload((value) => value + 1),
    save,
  };
}

type Props = {
  state: ReturnType<typeof useOrganizationCardYearSettings>;
  disabled: boolean;
};

export default function OrganizationCardYearSettings({ state, disabled }: Props) {
  const { settings } = state;
  const selectedBatch = settings?.batches.find((batch) => batch.id === state.selectedBatchId);
  const selectedEnabled = selectedBatch
    ? state.batchChanges[selectedBatch.id] ?? selectedBatch.next_year_enabled
    : false;
  const expiry = settings?.next_year_expires_on.split("-").reverse().join("/");
  const batchNextYear = (selectedBatch?.year ?? settings?.current_year ?? 0) + 1;
  const batchExpiry = `01/01/${batchNextYear + 1}`;
  const rollingEnabled = settings?.rolling_validity_eligible && state.rollingValidity;

  return (
    <div className="sa-card-year-settings">
      {state.loading ? <p role="status">Caricamento annualità tessere...</p> : null}
      {state.error ? (
        <div role="alert" className="sa-card-year-error">
          <p>{state.error}</p>
          <button type="button" className="sa-btn mt-2" onClick={state.retry} disabled={disabled}>Riprova</button>
        </div>
      ) : null}
      {settings ? (
        <>
          {settings.rolling_validity_eligible ? (
            <div className="sa-card-year-option">
              <label className="sa-card-year-switch" htmlFor="card-rolling-validity">
                <input id="card-rolling-validity" type="checkbox" checked={state.rollingValidity}
                  disabled={disabled} onChange={(event) => state.setRollingValidity(event.target.checked)} />
                <span>Validità di 12 mesi dall’emissione</span>
              </label>
              <p>Vale per le nuove tessere annuali a numerazione dedicata. Per attivarla, disattiva l’anticipo all’anno successivo.</p>
            </div>
          ) : null}
          <div className="sa-card-year-option">
            <label className="sa-card-year-switch" htmlFor="batch-next-year">
              <input
                id="batch-next-year" type="checkbox"
                checked={selectedEnabled}
                disabled={disabled || !selectedBatch || !selectedBatch.editable}
                onChange={(event) => {
                  if (selectedBatch) state.setBatchEnabled(selectedBatch.id, event.target.checked);
                }}
              />
              <span>Anticipa al {batchNextYear} le tessere residue del lotto selezionato</span>
            </label>
            <label htmlFor="card-year-batch" className="sa-card-year-batch-label">Lotto richiesto</label>
            <select
              id="card-year-batch"
              className="w-full rounded-md border border-neutral-200 bg-white px-3 py-2 text-sm text-neutral-800"
              value={state.selectedBatchId ?? ""}
              disabled={disabled || !settings.batches.length}
              onChange={(event) => state.setSelectedBatchId(Number(event.target.value))}
            >
              {!settings.batches.length ? <option value="">Nessun lotto disponibile</option> : null}
              {settings.batches.map((batch) => (
                <option key={batch.id} value={batch.id}>
                  {batch.start_label}–{batch.end_label} · {batch.total} tessere · {batch.year}
                </option>
              ))}
            </select>
            {selectedBatch ? (
              <>
                <dl className="sa-card-year-counts">
                  <div><dt>Disponibili</dt><dd>{selectedBatch.remaining}</dd></div>
                  <div><dt>Già assegnate</dt><dd>{selectedBatch.assigned}</dd></div>
                  <div><dt>Prenotate</dt><dd>{selectedBatch.reserved}</dd></div>
                </dl>
                <p>
                  {selectedEnabled
                    ? `Le tessere ancora disponibili saranno emesse per il ${batchNextYear}, con scadenza ${batchExpiry}.`
                    : `Le tessere disponibili seguono l'annualità ${selectedBatch.year}${rollingEnabled ? " per la numerazione e scadono 12 mesi dopo l’emissione" : ""}.`}
                  {" "}Le tessere già assegnate e le prenotazioni in corso mantengono la loro annualità.
                </p>
                {!selectedBatch.editable ? <p>Questo lotto è in sola lettura.</p> : null}
              </>
            ) : null}
          </div>

          <div className="sa-card-year-option">
            <label className="sa-card-year-switch" htmlFor="future-requests-next-year">
              <input
                id="future-requests-next-year" type="checkbox"
                checked={state.futureEnabled} disabled={disabled}
                onChange={(event) => state.setFutureEnabled(event.target.checked)}
              />
              <span>Anticipa al {settings.next_year} i nuovi lotti richiesti nel {settings.current_year}</span>
            </label>
            <p>
              Vale per le nuove richieste di questa associazione fino al 31/12/{settings.current_year}:
              {" "}tessere {settings.next_year}, scadenza {expiry}.
              {" "}Non modifica gli altri lotti già presenti e non si rinnova automaticamente nell'anno successivo.
            </p>
          </div>
          <p>Applica le opzioni con «Salva modifiche».</p>
        </>
      ) : null}
    </div>
  );
}
