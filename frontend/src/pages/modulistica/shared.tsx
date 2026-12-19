import {
  createContext,
  lazy,
  Suspense,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import {
  type modulistica,
  type DocModel,
  type DocRegistry,
} from "../../lib/api";
import Skeleton from "../../components/ui/Skeleton";
import ModalShell from "../../components/ui/ModalShell";
const Viewer = lazy(() => import("../../components/ui/PdfDocumentPreview"));

export type Workspace = {
  api: ReturnType<typeof modulistica>;
  globalCatalog: boolean;
  models: DocModel[];
  registry: DocRegistry;
  refresh: () => void;
  busy: boolean;
  run: (work: () => Promise<void>, message?: string) => void;
  go: (tab: string, params?: Record<string, string>) => void;
  preview: (blob: Blob, name: string) => void;
};
export const Context = createContext<Workspace | null>(null);
export function useWorkspace() {
  return useContext(Context)!;
}
export function useRead<T>(
  load: (signal: AbortSignal) => Promise<T>,
  key: string,
  enabled = true,
  delay = 0,
): { value?: T; error?: string } {
  const [data, setData] = useState<{
    key: string;
    value?: T;
    error?: string;
  }>();
  useEffect(() => {
    if (!enabled) return;
    const controller = new AbortController();
    const timer = setTimeout(
      () =>
        load(controller.signal)
          .then((value) => {
            if (!controller.signal.aborted) setData({ key, value });
          })
          .catch((e) => {
            if (!controller.signal.aborted) setData({ key, error: e.message });
          }),
      delay,
    );
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [key, enabled, delay]);
  return enabled && data?.key === key ? data : {};
}
export const subjects = {
  member: "Socio · uno o più PDF",
  group: "Più soci · PDF collettivo",
  org: "Associazione",
  other: "Altro soggetto",
};
export const dateLabel = (s: string) =>
  new Date(s).toLocaleDateString("it-IT", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
export const categories = (models: DocModel[]) =>
  Array.from(new Set(models.map((m) => m.spec.category))).sort();
export function download(file: Blob, name: string) {
  const url = URL.createObjectURL(file);
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 30000);
}
export function Loading({ error }: { error?: string }) {
  return error ? (
    <p className="md-error" role="alert">
      {error}
    </p>
  ) : (
    <div role="status" aria-label="Caricamento">
      <Skeleton className="h-10 w-full mb-2" />
      <Skeleton className="h-10 w-2/3" />
    </div>
  );
}
export function Pdf({
  file,
  name = "Anteprima",
}: {
  file: Blob;
  name?: string;
}) {
  const [zoom, setZoom] = useState(100);
  return (
    <Suspense fallback={<Loading />}>
      <div className="md-pdf">
        <div className="md-tools md-zoom">
          <button
            disabled={zoom === 100}
            aria-label="Riduci"
            onClick={() => setZoom((z) => z - 50)}
          >
            −
          </button>
          <span>{zoom}%</span>
          <button
            disabled={zoom === 250}
            aria-label="Ingrandisci"
            onClick={() => setZoom((z) => z + 50)}
          >
            +
          </button>
        </div>
        <div className="md-pdf-scroll">
          <div style={{ width: zoom + "%" }}>
            <Viewer file={file} filename={name} />
          </div>
        </div>
      </div>
    </Suspense>
  );
}
export function Sheet({
  title,
  close,
  children,
  footer,
  wide = false,
}: {
  title: string;
  close: () => void;
  children: ReactNode;
  footer?: ReactNode;
  wide?: boolean;
}) {
  return (
    <ModalShell
      open
      onClose={close}
      title={title}
      placement="bottom"
      sizeClassName={wide ? "max-w-3xl" : "max-w-lg"}
      footer={footer ? <div className="md-tools md-ui">{footer}</div> : null}
    >
      <div className="md-ui md-sheet">{children}</div>
    </ModalShell>
  );
}
export function Empty({ children }: { children: ReactNode }) {
  return <div className="md-empty">{children}</div>;
}
export function Pager({
  total,
  page,
  setPage,
  size = 12,
}: {
  total: number;
  page: number;
  setPage: (p: number) => void;
  size?: number;
}) {
  if (total <= size) return null;
  return (
    <div className="md-tools md-pages">
      <button disabled={!page} onClick={() => setPage(page - 1)}>
        Indietro
      </button>
      <span>
        {1 + page * size}–{Math.min(total, (page + 1) * size)} di {total}
      </span>
      <button
        disabled={(page + 1) * size >= total}
        onClick={() => setPage(page + 1)}
      >
        Avanti
      </button>
    </div>
  );
}
export function FileMark({ group = false }: { group?: boolean }) {
  return (
    <svg
      className="md-icon"
      width="20"
      height="20"
      viewBox="0 0 24 24"
      aria-hidden="true"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M6 2.75h8L20 9v12.25H6zM14 3v6h6M9.5 13h7m-7 4h5" />
      {group && <path d="M3 6v14" />}
    </svg>
  );
}
export function Downloads({ ids }: { ids: number[] }) {
  const { api, run, busy } = useWorkspace();
  if (!ids.length) return null;
  return (
    <>
      {(["pdf", "zip"] as const).map((fmt) => (
        <button
          key={fmt}
          disabled={busy}
          onClick={() =>
            run(async () =>
              download(await api.bundle(ids, fmt), "documenti." + fmt),
            )
          }
        >
          {fmt === "pdf" ? "PDF unico" : "Scarica ZIP"}
        </button>
      ))}
    </>
  );
}
