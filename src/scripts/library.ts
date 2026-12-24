import { IDS, SELECTORS } from "../lib/dom-names";
import { describeProgress, pickMostRecent } from "../lib/library";
import { byId } from "./dom";
import { loadProgress, onDataChange, type Progress } from "./storage";

interface CardState {
  card: HTMLElement;
  progress: Progress;
}

/** Capítulos de la tarjeta: clave → [ruta, título]. */
function cardChapters(card: HTMLElement): Map<string, [string, string]> {
  try {
    const parsed: unknown = JSON.parse(card.dataset["chapters"] ?? "{}");
    const entries = typeof parsed === "object" && parsed !== null ? Object.entries(parsed) : [];
    return new Map(entries.filter((entry): entry is [string, [string, string]] => Array.isArray(entry[1]) && entry[1].length === 2));
  } catch (error) {
    console.error("Lista de capítulos no válida en la tarjeta del libro", error);
    return new Map();
  }
}

function lastChapter(card: HTMLElement, last: string | null): { url: string; title: string } | null {
  const chapter = last === null ? undefined : cardChapters(card).get(last);
  return chapter ? { url: `${card.dataset["bookUrl"] ?? ""}${chapter[0]}/`, title: chapter[1] } : null;
}

function renderCard({ card, progress }: CardState): void {
  // Solo cuentan los capítulos que siguen en el libro.
  const chapters = cardChapters(card);
  const summary = describeProgress(progress.read.filter((key) => chapters.has(key)).length, Number(card.dataset["total"]) || 0);
  const fill = card.querySelector<HTMLElement>(SELECTORS.progressFill);
  const label = card.querySelector<HTMLElement>(SELECTORS.progressLabel);
  card.dataset["progress"] = summary.state;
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
  // Solo cuentan los libros cuyo último capítulo sigue existiendo.
  const resolvable = states.filter((state) => lastChapter(state.card, state.progress.last) !== null);
  const recent = pickMostRecent(resolvable, (state) => state.progress);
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
  onDataChange(() => {
    renderAll(cards);
  });
}
