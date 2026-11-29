export interface ProgressSummary {
  percent: number;
  label: string;
}

export function describeProgress(readCount: number, total: number): ProgressSummary {
  const done = Math.min(Math.max(readCount, 0), total);
  if (total <= 0 || done === 0) {
    return { percent: 0, label: "Sin empezar" };
  }
  if (done === total) {
    return { percent: 100, label: "Terminado" };
  }
  return { percent: Math.round((done / total) * 100), label: `${String(done)} de ${String(total)} capítulos leídos` };
}

export interface LibraryTotals {
  books: number;
  chapters: number;
  pages: number;
}

export function libraryTotals(books: { chapters: unknown[]; pages: number }[]): LibraryTotals {
  return {
    books: books.length,
    chapters: books.reduce((sum, book) => sum + book.chapters.length, 0),
    pages: books.reduce((sum, book) => sum + book.pages, 0),
  };
}

export function plural(count: number, singular: string, pluralForm: string): string {
  return `${String(count)} ${count === 1 ? singular : pluralForm}`;
}
