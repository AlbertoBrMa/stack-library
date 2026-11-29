/**
 * Traduce la sintaxis de Python-Markdown que usan los capítulos a CommonMark con HTML,
 * para que los .md sigan siendo la fuente de verdad sin cambiar de formato:
 * - `!!! tipo "Título"` + bloque sangrado con 4 espacios -> <div class="admonition tipo">.
 * - `<details markdown="1">` -> <details> (CommonMark ya interpreta Markdown tras una línea en blanco).
 */

import { BuildError } from "../errors";

const ADMONITION = /^!!! ([\w-]+)(?: "(.*)")?\s*$/;
const FENCE = /^\s*(```|~~~)/;
const MARKDOWN_ATTR = /\s+markdown="1"/;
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

export function preprocessMarkdown(source: string): string {
  const lines = source.split(/\r?\n/);
  const output: string[] = [];
  let inFence = false;
  let index = 0;
  while (index < lines.length) {
    const line = lines[index] ?? "";
    if (FENCE.test(line)) {
      inFence = !inFence;
    }
    const admonition = inFence ? null : ADMONITION.exec(line);
    if (admonition) {
      const { body, next } = collectIndented(lines, index + 1);
      output.push(...renderAdmonition(admonition[1] ?? "nota", admonition[2], body));
      index = next;
      continue;
    }
    const isDetails = !inFence && line.trimStart().startsWith("<details");
    output.push(isDetails ? line.replace(MARKDOWN_ATTR, "") : line);
    index += 1;
  }
  return output.join("\n");
}

export function splitTitle(file: string, source: string): { title: string; body: string } {
  const lines = source.replace(/^\uFEFF/, "").split(/\r?\n/);
  const first = lines.findIndex((line) => line.trim() !== "");
  const heading = first === -1 ? undefined : lines[first];
  if (heading?.startsWith("# ") !== true || heading.slice(2).trim() === "") {
    throw new BuildError(file, "la primera línea tiene que ser el título del capítulo («# Título»)");
  }
  return { title: heading.slice(2).trim(), body: lines.slice(first + 1).join("\n") };
}
