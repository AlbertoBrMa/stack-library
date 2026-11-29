import { IDS } from "../lib/dom-names";
import { MIN_QUERY_CHARS, SEARCH_ENTRY_TEXT_KEYS, search, type SearchEntry, type SearchHit } from "../lib/search";
import { type BookContext, byId } from "./dom";

const INPUT_DELAY_MS = 120;
const RESULT_LINK = "a.search-result";

function isEntry(value: unknown): value is SearchEntry {
  if (typeof value !== "object" || value === null) {
    return false;
  }
  const entry = value as Record<string, unknown>;
  return typeof entry["chapter"] === "number" && SEARCH_ENTRY_TEXT_KEYS.every((key) => typeof entry[key] === "string");
}

function isEntryList(value: unknown): value is SearchEntry[] {
  return Array.isArray(value) && value.every(isEntry);
}

async function fetchIndex(url: string): Promise<SearchEntry[]> {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Índice de búsqueda no disponible (${String(response.status)})`);
  }
  const data: unknown = await response.json();
  if (!isEntryList(data)) {
    throw new Error("Índice de búsqueda con un formato inesperado");
  }
  return data;
}

function hitUrl(context: BookContext, hit: SearchHit): string {
  const hash = hit.entry.section ? `#${hit.entry.section}` : "";
  return `${context.bookUrl}${hit.entry.chapterSlug}/${hash}`;
}

function renderHit(context: BookContext, hit: SearchHit): HTMLAnchorElement {
  const link = document.createElement("a");
  link.className = "search-result";
  link.href = hitUrl(context, hit);
  const title = document.createElement("strong");
  const where = hit.entry.section ? ` · ${hit.entry.sectionTitle}` : "";
  title.textContent = `${String(hit.entry.chapter)}. ${hit.entry.chapterTitle}${where}`;
  const mark = document.createElement("mark");
  mark.textContent = hit.match;
  link.append(title, hit.before, mark, hit.after);
  return link;
}

function renderResults(box: HTMLElement, context: BookContext, hits: SearchHit[], query: string): void {
  box.replaceChildren();
  if (hits.length === 0) {
    const empty = document.createElement("div");
    empty.className = "search-empty";
    empty.textContent = `Sin resultados para «${query}».`;
    box.append(empty);
  } else {
    box.append(...hits.map((hit) => renderHit(context, hit)));
  }
  box.hidden = false;
}

function showError(box: HTMLElement, error: unknown): void {
  console.error("Error en la búsqueda", error);
  const message = document.createElement("div");
  message.className = "search-empty";
  message.textContent = "No se ha podido cargar el índice de búsqueda.";
  box.replaceChildren(message);
  box.hidden = false;
}

interface SearchState {
  index: Promise<SearchEntry[]> | null;
  dismissed: boolean;
}

function runQuery(context: BookContext, input: HTMLInputElement, box: HTMLElement, state: SearchState): void {
  const query = input.value.trim();
  if (query.length < MIN_QUERY_CHARS) {
    box.hidden = true;
    return;
  }
  const isCurrent = (): boolean => !state.dismissed && input.value.trim() === query;
  state.index ??= fetchIndex(context.searchUrl);
  state.index
    .then((entries) => {
      if (isCurrent()) {
        renderResults(box, context, search(entries, query), query);
      }
    })
    .catch((error: unknown) => {
      state.index = null;
      if (isCurrent()) {
        showError(box, error);
      } else {
        console.error("Error en la búsqueda", error);
      }
    });
}

function bindClosing(input: HTMLInputElement, box: HTMLElement, state: SearchState): void {
  const close = (): void => {
    state.dismissed = true;
    box.hidden = true;
  };
  input.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      close();
    }
  });
  box.addEventListener("click", (event) => {
    if (event.target instanceof Element && event.target.closest(RESULT_LINK)) {
      close();
    }
  });
  document.addEventListener("click", (event) => {
    if (event.target instanceof Node && !input.parentElement?.contains(event.target)) {
      close();
    }
  });
}

export function initSearch(context: BookContext): void {
  const input = byId(IDS.searchInput, HTMLInputElement);
  const box = byId(IDS.searchResults, HTMLDivElement);
  if (!input || !box) {
    return;
  }
  const state: SearchState = { index: null, dismissed: false };
  let timer: number | undefined;
  input.addEventListener("input", () => {
    state.dismissed = false;
    window.clearTimeout(timer);
    timer = window.setTimeout(() => {
      runQuery(context, input, box, state);
    }, INPUT_DELAY_MS);
  });
  bindClosing(input, box, state);
}
