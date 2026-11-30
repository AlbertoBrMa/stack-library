import { CLASSES, IDS, SELECTORS } from "../lib/dom-names";
import { url } from "../lib/paths";
import {
  cachedLoader,
  fetchIndex,
  hitTitle,
  hitUrl,
  librarySearchHref,
  MIN_QUERY_CHARS,
  search,
  type SearchEntry,
  type SearchHit,
} from "../lib/search";
import { type BookContext, byId } from "./dom";

const INPUT_DELAY_MS = 120;
const LINKS = "a[href]";
const LIBRARY_LINK_CLASS = "search-all";

export interface SearchBinding<T> {
  input: HTMLInputElement;
  box: HTMLElement;
  load: () => Promise<T>;
  render: (data: T, query: string) => void;
  fail: () => void;
  hide?: () => void;
}

export interface SearchControl {
  run: () => void;
  close: () => void;
}

export function renderHit(bookUrl: string, hit: SearchHit): HTMLAnchorElement {
  const link = document.createElement("a");
  link.className = CLASSES.searchResult;
  link.href = hitUrl(bookUrl, hit.entry);
  const title = document.createElement("strong");
  title.textContent = hitTitle(hit.entry);
  const mark = document.createElement("mark");
  mark.textContent = hit.match;
  link.append(title, hit.before, mark, hit.after);
  return link;
}

export function messageLine(text: string): HTMLDivElement {
  const message = document.createElement("div");
  message.className = "search-empty";
  message.textContent = text;
  return message;
}

function moveFocus(box: HTMLElement, input: HTMLInputElement, step: number): void {
  const links = [...box.querySelectorAll<HTMLAnchorElement>(LINKS)];
  const next = links.findIndex((link) => link === document.activeElement) + step;
  if (next < 0) {
    input.focus();
    return;
  }
  links[Math.min(next, links.length - 1)]?.focus();
}

function bindKeys(input: HTMLInputElement, box: HTMLElement, close: () => void): void {
  const onKey = (event: KeyboardEvent): void => {
    if (event.key === "Escape") {
      close();
      input.focus();
    } else if ((event.key === "ArrowDown" || event.key === "ArrowUp") && !box.hidden) {
      event.preventDefault();
      moveFocus(box, input, event.key === "ArrowDown" ? 1 : -1);
    }
  };
  input.addEventListener("keydown", onKey);
  box.addEventListener("keydown", onKey);
}

export function bindSearch<T>(binding: SearchBinding<T>): SearchControl {
  const { input, box } = binding;
  let dismissed = false;
  let timer: number | undefined;
  const hide = (): void => {
    box.hidden = true;
    binding.hide?.();
  };
  const close = (): void => {
    dismissed = true;
    hide();
  };
  const run = (): void => {
    const query = input.value.trim();
    if (query.length < MIN_QUERY_CHARS) {
      hide();
      return;
    }
    const isCurrent = (): boolean => !dismissed && input.value.trim() === query;
    binding
      .load()
      .then((data) => {
        if (isCurrent()) {
          binding.render(data, query);
        }
      })
      .catch((error: unknown) => {
        console.error("Error en la búsqueda", error);
        if (isCurrent()) {
          binding.fail();
        }
      });
  };
  input.addEventListener("input", () => {
    dismissed = false;
    window.clearTimeout(timer);
    timer = window.setTimeout(run, INPUT_DELAY_MS);
  });
  bindKeys(input, box, close);
  return { run, close };
}

function libraryLink(query: string): HTMLAnchorElement {
  const link = document.createElement("a");
  link.className = `${CLASSES.searchResult} ${LIBRARY_LINK_CLASS}`;
  link.href = librarySearchHref(url(), query, IDS.librarySearch);
  link.textContent = `Buscar «${query}» en toda la biblioteca →`;
  return link;
}

function renderBookResults(box: HTMLElement, context: BookContext, hits: SearchHit[], query: string): void {
  const items = hits.length === 0 ? [messageLine(`Sin resultados para «${query}».`)] : hits.map((hit) => renderHit(context.bookUrl, hit));
  box.replaceChildren(...items, libraryLink(query));
  box.hidden = false;
}

function bindClosing(input: HTMLInputElement, box: HTMLElement, close: () => void): void {
  box.addEventListener("click", (event) => {
    if (event.target instanceof Element && event.target.closest(SELECTORS.searchResult)) {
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
  const { close } = bindSearch<SearchEntry[]>({
    input,
    box,
    load: cachedLoader(() => fetchIndex(context.searchUrl)),
    render: (entries, query) => {
      renderBookResults(box, context, search(entries, query), query);
    },
    fail: () => {
      box.replaceChildren(messageLine("No se ha podido cargar el índice de búsqueda."));
      box.hidden = false;
    },
  });
  bindClosing(input, box, close);
}
