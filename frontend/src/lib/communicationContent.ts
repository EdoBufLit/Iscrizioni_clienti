export type CommunicationStyle = "standard" | "notice" | "status" | "news";
export type CommunicationSpan = { text: string; bold?: boolean; italic?: boolean; underline?: boolean; highlight?: boolean; href?: string | null };
export type CommunicationTextBlock = { type: "paragraph" | "heading" | "quote" | "bullet" | "ordered"; spans: CommunicationSpan[] };
export type CommunicationImageBlock = { type: "image"; src: string; alt: string };
export type CommunicationBlock = CommunicationTextBlock | CommunicationImageBlock;
export type CommunicationDocument = { version: 1; style: CommunicationStyle; blocks: CommunicationBlock[] };

export const communicationStyles: Record<CommunicationStyle, string> = {
  standard: "Comunicazione", notice: "Avviso", status: "Stato dei servizi", news: "Novità della piattaforma",
};
export const MAX_COMMUNICATION_TEXT = 20000;

export function safeCommunicationUrl(raw: string, image = false): string | null {
  const value = raw.trim();
  if (!value || value.length > 2048 || /[\s\u0000-\u001f\u007f]/.test(value)) return null;
  try {
    const url = new URL(value);
    if (!image && url.protocol === "mailto:" && !url.search && !url.hash && /^[^@\s:]+@[^@\s:]+\.[^@\s:]+$/.test(url.pathname)) return value;
    if (url.protocol !== "https:" || !url.hostname || url.username || url.password) return null;
    if (image && !/\.(png|jpe?g|gif|webp|avif)$/i.test(decodeURIComponent(url.pathname))) return null;
    return value;
  } catch { return null; }
}

export function communicationDocumentText(document: CommunicationDocument): string {
  return document.blocks.map(block => block.type === "image" ? `${block.alt} (${block.src})` : block.spans.map(span => span.text).join("")).join("\n\n").trim();
}

export function plainCommunicationDocument(body: string, style: CommunicationStyle = "standard"): CommunicationDocument {
  return { version: 1, style, blocks: body ? body.split(/\n\n/).map(text => ({ type: "paragraph", spans: [{ text }] })) : [{ type: "paragraph", spans: [{ text: "" }] }] };
}

export function validateCommunicationDocument(value: unknown): CommunicationDocument | null {
  if (!value || typeof value !== "object") return null;
  const doc = value as CommunicationDocument;
  if (doc.version !== 1 || typeof doc.style !== "string" || !Object.prototype.hasOwnProperty.call(communicationStyles, doc.style) || !Array.isArray(doc.blocks) || doc.blocks.length < 1 || doc.blocks.length > 80) return null;
  let images = 0, spans = 0;
  for (const block of doc.blocks) {
    if (!block || typeof block !== "object") return null;
    if (block.type === "image") {
      if (typeof block.src !== "string" || !safeCommunicationUrl(block.src, true) || typeof block.alt !== "string" || !block.alt.trim() || block.alt.length > 240) return null;
      images++;
    } else {
      if (!["paragraph", "heading", "quote", "bullet", "ordered"].includes(block.type) || !Array.isArray(block.spans) || !block.spans.length || block.spans.length > 100) return null;
      for (const span of block.spans) {
        if (!span || typeof span.text !== "string" || span.text.length > MAX_COMMUNICATION_TEXT) return null;
        if ([span.bold, span.italic, span.underline, span.highlight].some(mark => mark !== undefined && typeof mark !== "boolean")) return null;
        if (span.href != null && (typeof span.href !== "string" || !safeCommunicationUrl(span.href))) return null;
        spans++;
      }
    }
  }
  return images <= 6 && spans <= 1000 && communicationDocumentText(doc).length <= MAX_COMMUNICATION_TEXT ? doc : null;
}

const escapeHtml = (text: string) => text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
export function communicationEditorHtml(document: CommunicationDocument): string {
  if (!validateCommunicationDocument(document)) return "";
  const renderSpans = (spans: CommunicationSpan[]) => spans.map(span => {
    let text = escapeHtml(span.text).replace(/\n/g, "<br>");
    if (span.bold) text = `<strong>${text}</strong>`;
    if (span.italic) text = `<em>${text}</em>`;
    if (span.underline) text = `<u>${text}</u>`;
    if (span.highlight) text = `<mark>${text}</mark>`;
    if (span.href) text = `<a href="${escapeHtml(span.href)}">${text}</a>`;
    return text;
  }).join("") || "<br>";

  const html: string[] = [];
  for (let index = 0; index < document.blocks.length; index++) {
    const block = document.blocks[index];
    if (block.type === "image") {
      html.push(`<img src="${escapeHtml(block.src)}" alt="${escapeHtml(block.alt)}" referrerpolicy="no-referrer" loading="lazy" />`);
    } else if (block.type === "bullet" || block.type === "ordered") {
      const tag = block.type === "bullet" ? "ul" : "ol";
      const items = [`<li>${renderSpans(block.spans)}</li>`];
      while (index + 1 < document.blocks.length) {
        const next = document.blocks[index + 1];
        if (next.type !== block.type) break;
        items.push(`<li>${renderSpans(next.spans)}</li>`);
        index++;
      }
      html.push(`<${tag}>${items.join("")}</${tag}>`);
    } else {
      const tag = ({ paragraph: "p", heading: "h2", quote: "blockquote" } as const)[block.type];
      html.push(`<${tag}>${renderSpans(block.spans)}</${tag}>`);
    }
  }
  return html.join("");
}

const editorBlockSelector = "p,div,section,article,h1,h2,h3,h4,h5,h6,blockquote,ul,ol,img";

export function readCommunicationEditor(root: ParentNode, style: CommunicationStyle): CommunicationDocument {
  const blocks: CommunicationBlock[] = [];
  type SpanMarks = Omit<CommunicationSpan, "text">;

  function markedBy(node: HTMLElement, marks: SpanMarks): SpanMarks {
    const next = { ...marks };
    if (/^(B|STRONG)$/.test(node.tagName) || ["bold", "700"].includes(node.style.fontWeight)) next.bold = true;
    if (/^(I|EM)$/.test(node.tagName) || node.style.fontStyle === "italic") next.italic = true;
    if (node.tagName === "U" || node.style.textDecoration.includes("underline")) next.underline = true;
    if (node.tagName === "MARK" || node.style.backgroundColor) next.highlight = true;
    if (node.tagName === "A") next.href = safeCommunicationUrl(node.getAttribute("href") ?? "");
    return next;
  }

  function textSpans(node: Node, marks: SpanMarks): CommunicationSpan[] {
    if (node.nodeType === Node.TEXT_NODE) return [{ ...marks, text: node.textContent ?? "" }];
    if (!(node instanceof HTMLElement) || /^(SCRIPT|STYLE|SVG|IFRAME|OBJECT|IMG|UL|OL)$/.test(node.tagName)) return [];
    if (node.tagName === "BR") return [{ ...marks, text: "\n" }];
    const next = markedBy(node, marks);
    return [...node.childNodes].flatMap(child => textSpans(child, next));
  }

  function readList(list: HTMLElement, marks: SpanMarks) {
    const next = markedBy(list, marks);
    for (const item of list.children) {
      if (!(item instanceof HTMLElement) || item.tagName !== "LI") continue;
      const spans = textSpans(item, next);
      blocks.push({ type: list.tagName === "UL" ? "bullet" : "ordered", spans: spans.length ? spans : [{ text: "" }] });
      for (const nested of item.querySelectorAll<HTMLElement>("ul,ol")) {
        if (nested.closest("li") === item) readList(nested, markedBy(item, next));
      }
    }
  }

  function readBlocks(container: ParentNode, marks: SpanMarks = {}) {
    let pending: CommunicationSpan[] = [];
    const flush = () => {
      if (pending.some(span => span.text.trim())) blocks.push({ type: "paragraph", spans: pending });
      pending = [];
    };

    for (const node of container.childNodes) {
      if (node instanceof HTMLImageElement) {
        flush();
        const src = safeCommunicationUrl(node.getAttribute("src") ?? "", true);
        const alt = node.alt.trim();
        if (src && alt) blocks.push({ type: "image", src, alt });
      } else if (node instanceof HTMLElement && node.matches(editorBlockSelector)) {
        flush();
        if (node.tagName === "UL" || node.tagName === "OL") {
          readList(node, marks);
        } else if (node.querySelector(/^(DIV|SECTION|ARTICLE)$/.test(node.tagName) ? editorBlockSelector : "ul,ol")) {
          // Browser list commands can leave a UL or OL inside the current paragraph.
          readBlocks(node, markedBy(node, marks));
        } else {
          const spans = textSpans(node, marks);
          blocks.push({ type: /^H/.test(node.tagName) ? "heading" : node.tagName === "BLOCKQUOTE" ? "quote" : "paragraph", spans: spans.length ? spans : [{ text: "" }] });
        }
      } else {
        pending.push(...textSpans(node, marks));
      }
    }
    flush();
  }

  readBlocks(root);
  return { version: 1, style, blocks: blocks.length ? blocks : [{ type: "paragraph", spans: [{ text: "" }] }] };
}

export function isPlainCommunicationDocument(document: CommunicationDocument): boolean {
  return document.style === "standard" && document.blocks.every(block => block.type === "paragraph" && block.spans.every(span => !span.bold && !span.italic && !span.underline && !span.highlight && !span.href));
}
