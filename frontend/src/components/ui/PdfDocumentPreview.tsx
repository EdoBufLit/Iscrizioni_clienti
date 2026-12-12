import { useEffect, useRef, useState } from "react";
import { GlobalWorkerOptions, getDocument, type PDFDocumentProxy, type RenderTask } from "pdfjs-dist";
import workerUrl from "pdfjs-dist/build/pdf.worker.min.mjs?url";

GlobalWorkerOptions.workerSrc = workerUrl;

export default function PdfDocumentPreview({ file, filename }: { file: Blob; filename: string }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [pdf, setPdf] = useState<PDFDocumentProxy | null>(null);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  useEffect(() => {
    let cancelled = false;
    let task: ReturnType<typeof getDocument> | undefined;
    setPdf(null);
    setPage(1);
    setError(false);
    setLoading(true);
    file.arrayBuffer().then(data => {
      if (cancelled) return;
      task = getDocument({ data, isEvalSupported: false, useWasm: false, maxImageSize: 24_000_000 });
      return task.promise.then(document => { if (!cancelled) setPdf(document); });
    }).catch(() => {
      if (!cancelled) { setLoading(false); setError(true); }
    });
    return () => {
      cancelled = true;
      void task?.destroy().catch(() => {});
    };
  }, [file]);

  useEffect(() => {
    const target = canvas.current;
    if (!pdf || !target) return;
    let cancelled = false;
    let task: RenderTask | undefined;
    setLoading(true);
    setError(false);
    pdf.getPage(page).then(source => {
      if (cancelled) return;
      const base = source.getViewport({ scale: 1 });
      const density = Math.min(window.devicePixelRatio || 1, 2);
      const viewport = source.getViewport({ scale: Math.min(1400 / Math.max(base.width, base.height), 2 * density) });
      target.width = Math.ceil(viewport.width);
      target.height = Math.ceil(viewport.height);
      task = source.render({ canvas: target, viewport });
      return task.promise.then(() => { if (!cancelled) setLoading(false); });
    }).catch(() => {
      if (!cancelled) { setLoading(false); setError(true); }
    });
    return () => { cancelled = true; task?.cancel(); };
  }, [pdf, page]);

  return <div className="protected-file__pdf">
    {pdf && pdf.numPages > 1 && <div className="protected-file__pagination">
      <button className="btn-ghost" type="button" disabled={page === 1} onClick={() => setPage(current => current - 1)}>Precedente</button>
      <span aria-live="polite">{page} di {pdf.numPages}</span>
      <button className="btn-ghost" type="button" disabled={page === pdf.numPages} onClick={() => setPage(current => current + 1)}>Successiva</button>
    </div>}
    {loading && <p role="status">Caricamento della pagina…</p>}
    {error && <p role="alert">Anteprima non disponibile. Puoi scaricare il file per consultarlo.</p>}
    <canvas ref={canvas} hidden={loading || error} role="img" aria-label={`${filename}, pagina ${page}`} />
  </div>;
}
