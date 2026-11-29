import { IDS, SELECTORS } from "../lib/dom-names";
import { describeProgress, pickMostRecent } from "../lib/library";
import { chapterSlug } from "../lib/text";
import { byId } from "./dom";
import { loadProgress, type Progress, progressKey } from "./storage";

interface CardState {
  card: HTMLElement;
  progress: Progress;
}

function chapterTitles(card: HTMLElement): Record<string, string> {
  try {
    const parsed: unknown = JSON.parse(card.dataset["chapters"] ?? "{}");
    return typeof parsed === "object" && parsed !== null ? (parsed as Record<string, string>) : {};
  } catch (error) {
    console.error("Lista de capítulos no válida en la tarjeta del libro", error);
    return {};
  }
}

function lastChapter(card: HTMLElement, last: number | null): { url: string; title: string } | null {
  const title = last === null ? undefined : chapterTitles(card)[String(last)];
  if (last === null || title === undefined) {
    return null;
  }
  return { url: `${card.dataset["bookUrl"] ?? ""}${chapterSlug(last)}/`, title };
}

function renderCard({ card, progress }: CardState): void {
  const summary = describeProgress(new Set(progress.read).size, Number(card.dataset["total"]) || 0);
  const fill = card.querySelector<HTMLElement>(SELECTORS.progressFill);
  const label = card.querySelector<HTMLElement>(SELECTORS.progressLabel);
  if (fill) {
    fill.style.width = `${String(summary.percent)}%`;
  }
  if (label) {
    label.textContent = summary.label;
  }
  const link = card.querySelector<HTMLAnchorElement>(SELECTORS.continueLink);
  const next = lastChapter(card, progress.last);
  if (!link) {
    return;
  }
  if (!next) {
    link.hidden = true;
    return;
  }
  link.href = next.url;
  link.textContent = `Continuar: ${next.title}`;
  link.hidden = false;
}

function renderContinueReading(states: CardState[]): void {
  const section = byId(IDS.continueReading, HTMLElement);
  const link = byId(IDS.continueReadingLink, HTMLAnchorElement);
  const book = byId(IDS.continueReadingBook, HTMLSpanElement);
  const chapter = byId(IDS.continueReadingChapter, HTMLSpanElement);
  const recent = pickMostRecent(states, (state) => state.progress);
  const next = recent ? lastChapter(recent.card, recent.progress.last) : null;
  if (!section || !link || !book || !chapter || !recent || !next) {
    section?.setAttribute("hidden", "");
    return;
  }
  link.href = next.url;
  link.style.setProperty("--spine", recent.card.style.getPropertyValue("--spine"));
  book.textContent = recent.card.dataset["bookTitle"] ?? "";
  chapter.textContent = next.title;
  section.hidden = false;
}

function readStates(cards: HTMLElement[]): CardState[] {
  return cards.map((card) => ({ card, progress: loadProgress(card.dataset["book"] ?? "") }));
}

function renderAll(cards: HTMLElement[]): void {
  const states = readStates(cards);
  states.forEach(renderCard);
  renderContinueReading(states);
}

export function initLibrary(): void {
  const cards = [...document.querySelectorAll<HTMLElement>(SELECTORS.bookCard)].filter((card) => card.dataset["book"]);
  renderAll(cards);
  window.addEventListener("storage", (event) => {
    if (event.key === null || cards.some((card) => event.key === progressKey(card.dataset["book"] ?? ""))) {
      renderAll(cards);
    }
  });
}
