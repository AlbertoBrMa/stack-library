import { SELECTORS } from "../lib/dom-names";
import { describeProgress } from "../lib/library";
import { chapterSlug } from "../lib/text";
import { loadProgress, progressKey } from "./storage";

function chapterTitles(card: HTMLElement): Record<string, string> {
  try {
    const parsed: unknown = JSON.parse(card.dataset["chapters"] ?? "{}");
    return typeof parsed === "object" && parsed !== null ? (parsed as Record<string, string>) : {};
  } catch (error) {
    console.error("Lista de capítulos no válida en la tarjeta del libro", error);
    return {};
  }
}

function renderContinue(card: HTMLElement, last: number | null): void {
  const link = card.querySelector<HTMLAnchorElement>(SELECTORS.continueLink);
  const title = last === null ? undefined : chapterTitles(card)[String(last)];
  if (!link) {
    return;
  }
  if (last === null || title === undefined) {
    link.hidden = true;
    return;
  }
  link.href = `${card.dataset["bookUrl"] ?? ""}${chapterSlug(last)}/`;
  link.textContent = `Continuar: ${title}`;
  link.hidden = false;
}

function renderCard(card: HTMLElement): void {
  const bookId = card.dataset["book"];
  if (!bookId) {
    return;
  }
  const progress = loadProgress(bookId);
  const summary = describeProgress(progress.read.length, Number(card.dataset["total"]) || 0);
  const fill = card.querySelector<HTMLElement>(SELECTORS.progressFill);
  const label = card.querySelector<HTMLElement>(SELECTORS.progressLabel);
  if (fill) {
    fill.style.width = `${String(summary.percent)}%`;
  }
  if (label) {
    label.textContent = summary.label;
  }
  renderContinue(card, progress.last);
}

export function initLibrary(): void {
  const cards = [...document.querySelectorAll<HTMLElement>(SELECTORS.bookCard)];
  cards.forEach(renderCard);
  window.addEventListener("storage", (event) => {
    cards
      .filter((card) => event.key === null || event.key === progressKey(card.dataset["book"] ?? ""))
      .forEach(renderCard);
  });
}
