import { IDS } from "../lib/dom-names";

export interface BookContext {
  root: HTMLElement;
  bookId: string;
  bookTitle: string;
  topic: string;
  total: number;
  bookUrl: string;
  searchUrl: string;
  chapter: number | null;
  /** Clave estable del capítulo (ver Chapter.key en src/lib/books.ts). */
  chapterKey: string | null;
  chapterTitle: string;
}

export function byId<T extends HTMLElement>(id: string, type: new () => T): T | null {
  const element = document.getElementById(id);
  return element instanceof type ? element : null;
}

function positiveInt(value: string | undefined): number | null {
  const number = Number(value);
  return Number.isInteger(number) && number > 0 ? number : null;
}

export function readBookContext(): BookContext | null {
  const root = byId(IDS.bookRoot, HTMLDivElement);
  if (!root) {
    return null;
  }
  const data = root.dataset;
  return {
    root,
    bookId: data["book"] ?? "",
    bookTitle: data["bookTitle"] ?? "",
    topic: data["topic"] ?? "",
    total: positiveInt(data["total"]) ?? 0,
    bookUrl: data["bookUrl"] ?? "/",
    searchUrl: data["searchUrl"] ?? "",
    chapter: positiveInt(data["chapter"]),
    chapterKey: data["chapterKey"] ?? null,
    chapterTitle: data["chapterTitle"] ?? "",
  };
}
