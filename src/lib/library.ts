export type ProgressState = "none" | "started" | "done";

export interface ProgressSummary {
  percent: number;
  label: string;
  state: ProgressState;
}

export function describeProgress(readCount: number, total: number): ProgressSummary {
  const done = Math.min(Math.max(readCount, 0), total);
  if (total <= 0 || done === 0) {
    return { percent: 0, label: "Sin empezar", state: "none" };
  }
  if (done === total) {
    return { percent: 100, label: "Terminado", state: "done" };
  }
  return { percent: Math.round((done / total) * 100), label: `${String(done)} de ${String(total)} capítulos leídos`, state: "started" };
}

export interface LibraryTotals {
  books: number;
  planned: number;
  chapters: number;
  pages: number;
}

export function libraryTotals(books: { chapters: unknown[]; pages: number }[], planned: number): LibraryTotals {
  return {
    books: books.length,
    planned,
    chapters: books.reduce((sum, book) => sum + book.chapters.length, 0),
    pages: books.reduce((sum, book) => sum + book.pages, 0),
  };
}

export interface ReadingMark {
  last: string | null;
  at?: number;
}

export function pickMostRecent<T>(items: T[], markOf: (item: T) => ReadingMark): T | undefined {
  let best: { item: T; at: number } | undefined;
  for (const item of items) {
    const { last, at } = markOf(item);
    if (last !== null && at !== undefined && Number.isFinite(at) && (best === undefined || at > best.at)) {
      best = { item, at };
    }
  }
  return best?.item;
}

export function plural(count: number, singular: string, pluralForm: string): string {
  return `${String(count)} ${count === 1 ? singular : pluralForm}`;
}

export interface ShelfCounts {
  books: number;
  planned: number;
}

/** Libros publicados y previstos de un área (para la navegación de la portada). */
export function countEntries(series: { entries: { kind: "book" | "planned" }[] }[]): ShelfCounts {
  const entries = series.flatMap((s) => s.entries);
  const books = entries.filter((entry) => entry.kind === "book").length;
  return { books, planned: entries.length - books };
}

/** «3 libros · 4 previstos» (sin la parte de previstos si no hay ninguno). */
export function describeCounts(series: { entries: { kind: "book" | "planned" }[] }[]): string {
  const counts = countEntries(series);
  const parts = [plural(counts.books, "libro", "libros")];
  if (counts.planned > 0) {
    parts.push(plural(counts.planned, "previsto", "previstos"));
  }
  return parts.join(" · ");
}
