// Funciones puras de los apuntes: guardar y borrar sin modificar el original, fechas y la
// agrupación por libro y capítulo de la página «Mis apuntes».
import type { Book } from "./books";
import { chapterUrl, bookUrl } from "./paths";
import { isRecord, MAX_NOTE_CHARS, type Note, type Notes, parseNoteKey, visibleNotes } from "./userdata";

export const NOTES_PAGE = "apuntes/";
export const INTRO_TITLE = "Introducción";
export const MISSING_SECTION = "Sección desaparecida";
export const MISSING_CHAPTER = "Capítulo desaparecido";

export interface CatalogSection {
  slug: string;
  title: string;
}

export interface CatalogChapter {
  number: number;
  key: string;
  title: string;
  url: string;
  sections: CatalogSection[];
}

export interface CatalogBook {
  id: string;
  title: string;
  url: string;
  chapters: CatalogChapter[];
}

export interface NoteEntry {
  key: string;
  title: string;
  href: string;
  missing: boolean;
  note: Note;
}

export interface ChapterNotes {
  /** null si el capítulo ya no está en el libro. */
  number: number | null;
  title: string;
  url: string;
  notes: NoteEntry[];
}

export interface BookNotes {
  id: string;
  title: string;
  url: string;
  chapters: ChapterNotes[];
}

/** Un texto vacío (o solo espacios) equivale a borrar: se guarda la lápida. */
export function setNote(notes: Notes, key: string, text: string, now: number): Notes {
  const clipped = text.slice(0, MAX_NOTE_CHARS);
  return { ...notes, [key]: { text: clipped.trim() === "" ? "" : clipped, at: now } };
}

export function deleteNote(notes: Notes, key: string, now: number): Notes {
  return { ...notes, [key]: { text: "", at: now } };
}

export function hasNote(notes: Notes, key: string): boolean {
  return (notes[key]?.text.trim() ?? "") !== "";
}

const DATE_FORMAT = new Intl.DateTimeFormat("es-ES", { dateStyle: "medium", timeStyle: "short" });

export function formatNoteDate(at: number): string {
  return DATE_FORMAT.format(new Date(at));
}

export function buildCatalog(books: Book[]): CatalogBook[] {
  return books.map((book) => ({
    id: book.id,
    title: book.meta.title,
    url: bookUrl(book.id),
    chapters: book.chapters.map((chapter) => ({
      number: chapter.number,
      key: chapter.key,
      title: chapter.title,
      url: chapterUrl(book.id, chapter.slug),
      sections: chapter.sections.map(({ slug, title }) => ({ slug, title })),
    })),
  }));
}

/** JSON que se puede meter en un `<script>` sin que un `</script>` del contenido lo cierre. */
export function scriptJson(value: unknown): string {
  return JSON.stringify(value).replace(/</g, "\\u003c");
}


function isCatalogChapter(value: unknown): value is CatalogChapter {
  return (
    isRecord(value) &&
    typeof value["number"] === "number" &&
    typeof value["key"] === "string" &&
    typeof value["title"] === "string" &&
    typeof value["url"] === "string" &&
    Array.isArray(value["sections"])
  );
}

export function isCatalog(value: unknown): value is CatalogBook[] {
  return (
    Array.isArray(value) &&
    value.every(
      (book) =>
        isRecord(book) &&
        typeof book["id"] === "string" &&
        typeof book["title"] === "string" &&
        typeof book["url"] === "string" &&
        Array.isArray(book["chapters"]) &&
        book["chapters"].every(isCatalogChapter),
    )
  );
}

function sectionOrder(chapter: CatalogChapter | undefined, section: string): number {
  if (section === "") {
    return -1;
  }
  const index = chapter?.sections.findIndex((item) => item.slug === section) ?? -1;
  return index === -1 ? Number.MAX_SAFE_INTEGER : index;
}

function entryFor(chapter: CatalogChapter | undefined, fallbackUrl: string, key: string, note: Note): NoteEntry {
  const section = parseNoteKey(key)?.section ?? "";
  const url = chapter?.url ?? fallbackUrl;
  if (chapter && section === "") {
    return { key, title: INTRO_TITLE, href: url, missing: false, note };
  }
  const found = chapter?.sections.find((item) => item.slug === section);
  return found
    ? { key, title: found.title, href: `${url}#${found.slug}`, missing: false, note }
    : { key, title: MISSING_SECTION, href: url, missing: true, note };
}

function chapterNotes(book: CatalogBook, key: string, entries: [string, Note][]): ChapterNotes {
  const chapter = book.chapters.find((item) => item.key === key);
  const section = (key: string): string => parseNoteKey(key)?.section ?? "";
  const sorted = [...entries].sort(([a], [b]) => sectionOrder(chapter, section(a)) - sectionOrder(chapter, section(b)));
  return {
    number: chapter?.number ?? null,
    title: chapter?.title ?? MISSING_CHAPTER,
    url: chapter?.url ?? book.url,
    notes: sorted.map(([key, note]) => entryFor(chapter, book.url, key, note)),
  };
}

function bookNotes(book: CatalogBook, notes: Notes): BookNotes | null {
  const byChapter = new Map<string, [string, Note][]>();
  for (const entry of visibleNotes(notes)) {
    const chapter = parseNoteKey(entry[0])?.chapter ?? "";
    byChapter.set(chapter, [...(byChapter.get(chapter) ?? []), entry]);
  }
  if (byChapter.size === 0) {
    return null;
  }
  // En el orden del libro; los capítulos que ya no están, al final.
  const position = (key: string): number => book.chapters.find((item) => item.key === key)?.number ?? Number.MAX_SAFE_INTEGER;
  const chapters = [...byChapter.keys()].sort((a, b) => position(a) - position(b));
  return {
    id: book.id,
    title: book.title,
    url: book.url,
    chapters: chapters.map((key) => chapterNotes(book, key, byChapter.get(key) ?? [])),
  };
}

/** Apuntes con texto, en el orden de los libros del catálogo, por capítulo y en el orden de las secciones. */
export function groupNotes(catalog: CatalogBook[], loadNotes: (bookId: string) => Notes): BookNotes[] {
  return catalog.flatMap((book) => bookNotes(book, loadNotes(book.id)) ?? []);
}
