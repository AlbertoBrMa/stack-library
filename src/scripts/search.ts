import { search, type SearchEntry, type SearchHit } from "../lib/search";
import { type BookContext, byId } from "./dom";

const INPUT_DELAY_MS = 120;

function isEntryList(value: unknown): value is SearchEntry[] {
  return Array.isArray(value);
}

async function fetchIndex(url: string): Promise<SearchEntry[]> {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Índice de búsqueda no disponible (${String(response.status)})`);
  }
  const data: unknown = await response.json();
  return isEntryList(data) ? data : [];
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

export function initSearch(context: BookContext): void {
  const input = byId("search-input", HTMLInputElement);
  const box = byId("search-results", HTMLDivElement);
  if (!input || !box) {
    return;
  }
  let index: Promise<SearchEntry[]> | null = null;
  let timer: number | undefined;
  const run = (): void => {
    const query = input.value.trim();
    index ??= fetchIndex(context.searchUrl);
    index
      .then((entries) => {
        if (input.value.trim() !== query) {
          return;
        }
        const hits = search(entries, query);
        if (hits.length === 0 && query.length < 2) {
          box.hidden = true;
          return;
        }
        renderResults(box, context, hits, query);
      })
      .catch((error: unknown) => {
        index = null;
        showError(box, error);
      });
  };
  input.addEventListener("input", () => {
    window.clearTimeout(timer);
    timer = window.setTimeout(run, INPUT_DELAY_MS);
  });
  input.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      box.hidden = true;
    }
  });
  document.addEventListener("click", (event) => {
    if (event.target instanceof Node && !input.parentElement?.contains(event.target)) {
      box.hidden = true;
    }
  });
}
