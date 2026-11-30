import { IDS, SELECTORS } from "../lib/dom-names";
import { initAutoRead } from "./auto-read";
import { type BookContext, byId } from "./dom";
import { setRead } from "../lib/userdata";
import { loadProgress, onDataChange, type Progress, saveProgress } from "./storage";

function chapterLink(root: HTMLElement, chapter: number): HTMLAnchorElement | null {
  return root.querySelector<HTMLAnchorElement>(`${SELECTORS.tocLink}[data-chapter="${String(chapter)}"]`);
}

function render(context: BookContext, progress: Progress): void {
  const counter = byId(IDS.readCounter, HTMLSpanElement);
  if (counter) {
    counter.textContent = `${String(progress.read.length)}/${String(context.total)} leídos`;
  }
  for (const link of context.root.querySelectorAll<HTMLAnchorElement>(SELECTORS.tocLink)) {
    link.classList.toggle("is-read", progress.read.includes(Number(link.dataset["chapter"])));
  }
  const check = byId(IDS.readCheck, HTMLInputElement);
  if (check && context.chapter !== null) {
    check.checked = progress.read.includes(context.chapter);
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
function bindReadCheck(context: BookContext, chapter: number): void {
  const check = byId(IDS.readCheck, HTMLInputElement);
  check?.addEventListener("change", () => {
    const progress = setRead(loadProgress(context.bookId), chapter, check.checked, Date.now());
    saveProgress(context.bookId, progress);
  });
}

export function initProgress(context: BookContext): void {
  const progress = loadProgress(context.bookId);
  if (context.chapter !== null) {
    progress.last = context.chapter;
    progress.at = Date.now();
    saveProgress(context.bookId, progress);
    bindReadCheck(context, context.chapter);
    initAutoRead(context.bookId, context.chapter);
  }
  render(context, progress);
  showContinue(context, progress);
  onDataChange((bookId) => {
    if (bookId === null || bookId === context.bookId) {
      render(context, loadProgress(context.bookId));
    }
  });
}
