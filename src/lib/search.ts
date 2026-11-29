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

export function search(entries: SearchEntry[], rawQuery: string): SearchHit[] {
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
    if (hits.length >= MAX_RESULTS) {
      break;
    }
  }
  return hits;
}
