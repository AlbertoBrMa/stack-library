import { IDS, SELECTORS } from "../lib/dom-names";
import { type BookContext, byId } from "./dom";
import { loadProgress, type Progress, progressKey, saveProgress } from "./storage";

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
    const progress = loadProgress(context.bookId);
    const others = progress.read.filter((n) => n !== chapter);
    progress.read = check.checked ? [...others, chapter].sort((a, b) => a - b) : others;
    saveProgress(context.bookId, progress);
    render(context, progress);
  });
}

export function initProgress(context: BookContext): void {
  const progress = loadProgress(context.bookId);
  if (context.chapter !== null) {
    progress.last = context.chapter;
    progress.at = Date.now();
    saveProgress(context.bookId, progress);
    bindReadCheck(context, context.chapter);
  }
  render(context, progress);
  showContinue(context, progress);
  window.addEventListener("storage", (event) => {
    if (event.key === progressKey(context.bookId)) {
      render(context, loadProgress(context.bookId));
    }
  });
}
