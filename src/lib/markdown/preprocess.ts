// Los .md usan sintaxis de Python-Markdown y son la fuente de verdad: se traduce aquí en vez de cambiarlos.
import { BuildError } from "../errors";

const ADMONITION = /^!!! ([\w-]+)(?: "(.*)")?\s*$/;
const FENCE_OPEN = /^ {0,3}(`{3,}|~{3,})/;
const FENCE_CLOSE = /^ {0,3}(`{3,}|~{3,})\s*$/;
const MARKDOWN_ATTR = /\s+markdown="1"/;
const SUMMARY = /<summary>(.*?)<\/summary>/g;
const INLINE_CODE = /`([^`]+)`/g;
const INDENT = "    ";

function escapeHtml(text: string): string {
  return text
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function collectIndented(lines: string[], start: number): { body: string[]; next: number } {
  const body: string[] = [];
  let index = start;
  while (index < lines.length) {
    const line = lines[index] ?? "";
    if (line.startsWith(INDENT)) {
      body.push(line.slice(INDENT.length));
    } else if (line.trim() === "") {
      body.push("");
    } else {
      break;
    }
    index += 1;
  }
  while (body.length > 0 && body.at(-1) === "") {
    body.pop();
  }
  return { body, next: index };
}

function renderAdmonition(kind: string, title: string | undefined, body: string[]): string[] {
  const heading = title ? [`<p class="admonition-title">${escapeHtml(title)}</p>`, ""] : [];
  return [`<div class="admonition ${kind}">`, ...heading, "", ...body, "", "</div>", ""];
}

// Dentro de una etiqueta HTML el Markdown no se procesa: el código en línea de los enunciados se pasa a <code>.
function renderSummaryCode(line: string): string {
  return line.replace(SUMMARY, (_tag, inner: string) => {
    const html = inner.replace(INLINE_CODE, (_code, code: string) => `<code>${escapeHtml(code)}</code>`);
    return `<summary>${html}</summary>`;
  });
}

function rewriteHtmlLine(line: string): string {
  const trimmed = line.trimStart();
  if (trimmed.startsWith("<details")) {
    return line.replace(MARKDOWN_ATTR, "");
  }
  return trimmed.includes("<summary>") ? renderSummaryCode(line) : line;
}

// Una valla solo se cierra con el mismo carácter y al menos la misma longitud (CommonMark).
function nextFence(open: string | null, line: string): string | null {
  if (open === null) {
    return FENCE_OPEN.exec(line)?.[1] ?? null;
  }
  const close = FENCE_CLOSE.exec(line)?.[1];
  const closes = close !== undefined && close[0] === open[0] && close.length >= open.length;
  return closes ? null : open;
}

export function preprocessMarkdown(source: string): string {
  const lines = source.split(/\r?\n/);
  const output: string[] = [];
  let fence: string | null = null;
  let index = 0;
  while (index < lines.length) {
    const line = lines[index] ?? "";
    fence = nextFence(fence, line);
    const admonition = fence === null ? ADMONITION.exec(line) : null;
    if (admonition) {
      const { body, next } = collectIndented(lines, index + 1);
      output.push(...renderAdmonition(admonition[1] ?? "nota", admonition[2], body));
      index = next;
      continue;
    }
    output.push(fence === null ? rewriteHtmlLine(line) : line);
    index += 1;
  }
  return output.join("\n");
}

// El título se usa como texto plano (índice, <title>, búsqueda): el código en línea pierde las comillas
// y el énfasis con asteriscos (*closures*, **x**) sus marcas. Solo fuera del código y con asteriscos
// que no tocan letras, para no romper *args, **kwargs ni 2 ** 3. Los guiones bajos se dejan: son de nombres.
const EMPHASIS = /(?<![\w*])(\*{1,2})(?=\S)(.+?)(?<=\S)\1(?![\w*])/g;
const CODE_SPAN = /(`[^`]+`)/;

function plainTitle(text: string): string {
  return text
    .split(CODE_SPAN)
    .map((part, index) => (index % 2 === 1 ? part.slice(1, -1) : part.replace(EMPHASIS, "$2")))
    .join("");
}

export function splitTitle(file: string, source: string): { title: string; body: string } {
  const lines = source.replace(/^\uFEFF/, "").split(/\r?\n/);
  const first = lines.findIndex((line) => line.trim() !== "");
  const heading = first === -1 ? undefined : lines[first];
  if (heading?.startsWith("# ") !== true || heading.slice(2).trim() === "") {
    throw new BuildError(file, "la primera línea tiene que ser el título del capítulo («# Título»)");
  }
  const title = plainTitle(heading.slice(2).trim());
  return { title, body: lines.slice(first + 1).join("\n") };
}
