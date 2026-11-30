import { stripAccents } from "./text";

export interface SearchEntry {
  chapter: number;
  chapterSlug: string;
  chapterTitle: string;
  section: string;
  sectionTitle: string;
  text: string;
}

export const SEARCH_ENTRY_TEXT_KEYS = ["chapterSlug", "chapterTitle", "section", "sectionTitle", "text"] as const;

export interface SearchHit {
  entry: SearchEntry;
  before: string;
  match: string;
  after: string;
}

export const MIN_QUERY_CHARS = 2;
export const MAX_RESULTS = 30;
const CONTEXT_CHARS = 60;
interface FoldedText {
  folded: string;
  positions: number[];
}

const foldCache = new WeakMap<SearchEntry, FoldedText>();

export function foldText(text: string): string {
  return stripAccents(text).toLowerCase();
}

// positions[i] es el índice en el texto original del carácter plegado i, para resaltar la coincidencia.
function foldWithMap(text: string): FoldedText {
  let folded = "";
  const positions: number[] = [];
  for (let index = 0; index < text.length; index += 1) {
    const piece = foldText(text.charAt(index));
    folded += piece;
    for (let k = 0; k < piece.length; k += 1) {
      positions.push(index);
    }
  }
  return { folded, positions };
}

function snippet(entry: SearchEntry, start: number, end: number): SearchHit {
  const { text } = entry;
  const from = Math.max(0, start - CONTEXT_CHARS);
  const to = Math.min(text.length, end + CONTEXT_CHARS);
  return {
    entry,
    before: (from > 0 ? "…" : "") + text.slice(from, start),
    match: text.slice(start, end),
    after: text.slice(end, to) + (to < text.length ? "…" : ""),
  };
}

function foldedEntry(entry: SearchEntry): FoldedText {
  let folded = foldCache.get(entry);
  if (!folded) {
    folded = foldWithMap(entry.text);
    foldCache.set(entry, folded);
  }
  return folded;
}

function findInEntry(entry: SearchEntry, query: string): SearchHit | null {
  const { folded, positions } = foldedEntry(entry);
  const at = folded.indexOf(query);
  if (at === -1) {
    const inTitle = foldText(entry.sectionTitle).includes(query);
    return inTitle ? { entry, before: "", match: "", after: entry.text.slice(0, CONTEXT_CHARS * 2) } : null;
  }
  const start = positions[at] ?? 0;
  const end = (positions[at + query.length - 1] ?? start) + 1;
  return snippet(entry, start, end);
}

export function search(entries: SearchEntry[], rawQuery: string, limit: number = MAX_RESULTS): SearchHit[] {
  const query = foldText(rawQuery.trim());
  if (query.length < MIN_QUERY_CHARS) {
    return [];
  }
  const hits: SearchHit[] = [];
  for (const entry of entries) {
    const hit = findInEntry(entry, query);
    if (hit) {
      hits.push(hit);
    }
    if (hits.length >= limit) {
      break;
    }
  }
  return hits;
}

function isEntry(value: unknown): value is SearchEntry {
  if (typeof value !== "object" || value === null) {
    return false;
  }
  const entry = value as Record<string, unknown>;
  return typeof entry["chapter"] === "number" && SEARCH_ENTRY_TEXT_KEYS.every((key) => typeof entry[key] === "string");
}

export function isEntryList(value: unknown): value is SearchEntry[] {
  return Array.isArray(value) && value.every(isEntry);
}

export async function fetchIndex(indexUrl: string): Promise<SearchEntry[]> {
  const response = await fetch(indexUrl);
  if (!response.ok) {
    throw new Error(`Índice de búsqueda no disponible (${String(response.status)}): ${indexUrl}`);
  }
  const data: unknown = await response.json();
  if (!isEntryList(data)) {
    throw new Error(`Índice de búsqueda con un formato inesperado: ${indexUrl}`);
  }
  return data;
}

// Reutiliza la descarga en curso o ya hecha; si falla, la olvida para que el siguiente intento la repita.
export function cachedLoader<T>(load: () => Promise<T>): () => Promise<T> {
  let pending: Promise<T> | null = null;
  return () => {
    pending ??= load().catch((error: unknown) => {
      pending = null;
      throw error;
    });
    return pending;
  };
}

export function hitUrl(bookUrl: string, entry: SearchEntry): string {
  const hash = entry.section ? `#${entry.section}` : "";
  return `${bookUrl}${entry.chapterSlug}/${hash}`;
}

export function hitTitle(entry: SearchEntry): string {
  const where = entry.section ? ` · ${entry.sectionTitle}` : "";
  return `${String(entry.chapter)}. ${entry.chapterTitle}${where}`;
}

export const QUERY_PARAM = "q";
export const LIBRARY_RESULTS_PER_BOOK = 5;
export const LIBRARY_MAX_RESULTS = 40;

export interface LibraryBook {
  id: string;
  title: string;
  color: string;
  bookUrl: string;
  searchUrl: string;
}

const LIBRARY_BOOK_KEYS = ["id", "title", "color", "bookUrl", "searchUrl"] as const;

function isLibraryBook(value: unknown): value is LibraryBook {
  if (typeof value !== "object" || value === null) {
    return false;
  }
  const book = value as Record<string, unknown>;
  return LIBRARY_BOOK_KEYS.every((key) => typeof book[key] === "string");
}

export function parseLibraryBooks(raw: string | undefined): LibraryBook[] {
  const data: unknown = JSON.parse(raw ?? "[]");
  if (!Array.isArray(data) || !data.every(isLibraryBook)) {
    throw new Error("Lista de libros del buscador de la biblioteca no válida");
  }
  return data;
}

export interface BookIndex {
  book: LibraryBook;
  entries: SearchEntry[];
}

export interface BookResults {
  book: LibraryBook;
  hits: SearchHit[];
  more: boolean;
}

export function searchLibrary(
  indexes: BookIndex[],
  query: string,
  perBook: number = LIBRARY_RESULTS_PER_BOOK,
  total: number = LIBRARY_MAX_RESULTS,
): BookResults[] {
  const groups: BookResults[] = [];
  let remaining = total;
  for (const { book, entries } of indexes) {
    if (remaining <= 0) {
      break;
    }
    const limit = Math.min(perBook, remaining);
    const found = search(entries, query, limit + 1);
    if (found.length > 0) {
      const hits = found.slice(0, limit);
      groups.push({ book, hits, more: found.length > limit });
      remaining -= hits.length;
    }
  }
  return groups;
}

export function countHits(groups: BookResults[]): number {
  return groups.reduce((sum, group) => sum + group.hits.length, 0);
}

export function librarySearchHref(libraryUrl: string, query: string, anchor: string): string {
  const params = new URLSearchParams({ [QUERY_PARAM]: query });
  return `${libraryUrl}?${params.toString()}#${anchor}`;
}
