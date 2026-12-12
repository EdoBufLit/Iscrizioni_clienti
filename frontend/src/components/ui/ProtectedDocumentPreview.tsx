import { lazy, Suspense, useEffect, useState } from "react";
import { fetchProtectedDocument, saveProtectedDocument } from "../../lib/protectedDocuments";
import "./ProtectedDocumentPreview.css";

const PdfDocumentPreview = lazy(() => import("./PdfDocumentPreview"));
const previewableImages = new Set(["image/jpeg", "image/png", "image/webp", "image/gif"]);

type State = { file?: Blob; imageUrl?: string; error?: string };

export default function ProtectedDocumentPreview({ path, filename, mimeType, showDownload = true }: {
  path: string;
  filename: string;
  mimeType?: string | null;
  showDownload?: boolean;
}) {
  const [state, setState] = useState<State>({});
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const request = new AbortController();
    let imageUrl: string | undefined;
    setState({});
    fetchProtectedDocument(path, request.signal).then(file => {
      if (request.signal.aborted) return;
      const type = file.type && file.type !== "application/octet-stream" ? file.type : mimeType;
      if (type && previewableImages.has(type)) {
        imageUrl = URL.createObjectURL(file.type === type ? file : new Blob([file], { type }));
      }
      setState({ file, imageUrl });
    }).catch(error => {
      if (!request.signal.aborted) setState({ error: error instanceof Error ? error.message : "Impossibile caricare il documento." });
    });
    return () => {
      request.abort();
      if (imageUrl) URL.revokeObjectURL(imageUrl);
    };
  }, [path, mimeType, attempt]);

  if (state.error) return <div className="protected-file">
    <p role="alert">{state.error}</p>
    <button className="btn-ghost" type="button" onClick={() => setAttempt(current => current + 1)}>Riprova</button>
  </div>;
  if (!state.file) return <p className="protected-file" role="status">Caricamento del documento…</p>;

  const file = state.file;
  return <div className="protected-file">
    {state.imageUrl ? <img src={state.imageUrl} alt={`Anteprima di ${filename}`} className="protected-file__image" /> :
      (file.type === "application/pdf" || ((file.type === "application/octet-stream" || !file.type) && mimeType === "application/pdf")) ? (
        <Suspense fallback={<p role="status">Preparazione dell’anteprima PDF…</p>}>
          <PdfDocumentPreview file={file} filename={filename} />
        </Suspense>
      ) : <p>Scarica il file per consultare questo formato.</p>}
    {showDownload && <button className="btn-ghost protected-file__download" type="button" onClick={() => saveProtectedDocument(file, filename)}>
      Scarica file
    </button>}
  </div>;
}
