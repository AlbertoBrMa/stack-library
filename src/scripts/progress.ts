import { IDS, SELECTORS } from "../lib/dom-names";
import { initAutoRead } from "./auto-read";
import { type BookContext, byId } from "./dom";
import { setRead } from "../lib/userdata";
import { loadProgress, onDataChange, type Progress, saveProgress } from "./storage";

function chapterLink(root: HTMLElement, chapter: string): HTMLAnchorElement | null {
  return [...root.querySelectorAll<HTMLAnchorElement>(SELECTORS.tocLink)].find((link) => link.dataset["key"] === chapter) ?? null;
}

function render(context: BookContext, progress: Progress): void {
  const counter = byId(IDS.readCounter, HTMLSpanElement);
  if (counter) {
    // Solo cuentan los capítulos que siguen en el libro (un capítulo borrado no suma).
    const existing = new Set([...context.root.querySelectorAll<HTMLAnchorElement>(SELECTORS.tocLink)].map((link) => link.dataset["key"]));
    counter.textContent = `${String(progress.read.filter((key) => existing.has(key)).length)}/${String(context.total)} leídos`;
  }
  for (const link of context.root.querySelectorAll<HTMLAnchorElement>(SELECTORS.tocLink)) {
    link.classList.toggle("is-read", progress.read.includes(link.dataset["key"] ?? ""));
  }
  const check = byId(IDS.readCheck, HTMLInputElement);
  if (check && context.chapterKey !== null) {
    check.checked = progress.read.includes(context.chapterKey);
  }
}

function showContinue(context: BookContext, progress: Progress): void {
  const button = byId(IDS.continueButton, HTMLAnchorElement);
  const link = progress.last === null ? null : chapterLink(context.root, progress.last);
  if (!button || !link) {
    return;
  }
  const title = link.querySelector(SELECTORS.tocTitle)?.textContent ?? "";
  button.href = link.href;
  button.textContent = `Continuar: ${title}`;
  button.hidden = false;
}

// Se relee el progreso guardado justo antes de modificarlo: otra pestaña puede haberlo cambiado.
function bindReadCheck(context: BookContext, chapter: string): void {
  const check = byId(IDS.readCheck, HTMLInputElement);
  check?.addEventListener("change", () => {
    const progress = setRead(loadProgress(context.bookId), chapter, check.checked, Date.now());
    saveProgress(context.bookId, progress);
  });
}

export function initProgress(context: BookContext): void {
  const progress = loadProgress(context.bookId);
  if (context.chapterKey !== null) {
    progress.last = context.chapterKey;
    progress.at = Date.now();
    saveProgress(context.bookId, progress);
    bindReadCheck(context, context.chapterKey);
    initAutoRead(context.bookId, context.chapterKey);
  }
  render(context, progress);
  showContinue(context, progress);
  onDataChange((bookId) => {
    if (bookId === null || bookId === context.bookId) {
      render(context, loadProgress(context.bookId));
    }
  });
}
