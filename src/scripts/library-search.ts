import { IDS } from "../lib/dom-names";
import { plural } from "../lib/library";
import {
  type BookIndex,
  type BookResults,
  cachedLoader,
  countHits,
  fetchIndex,
  LIBRARY_MAX_RESULTS,
  type LibraryBook,
  parseLibraryBooks,
  QUERY_PARAM,
  searchLibrary,
} from "../lib/search";
import { byId } from "./dom";
import { bindSearch, renderHit } from "./search";

const LOAD_ERROR = "No se han podido cargar los índices de búsqueda. Comprueba la conexión y vuelve a intentarlo.";

function readBooks(root: HTMLElement): LibraryBook[] {
  try {
    return parseLibraryBooks(root.dataset["books"]);
  } catch (error) {
    console.error("Datos del buscador de la biblioteca no válidos", error);
    return [];
  }
}

function indexLoader(books: LibraryBook[]): () => Promise<BookIndex[]> {
  const loaders = books.map((book) => ({ book, load: cachedLoader(() => fetchIndex(book.searchUrl)) }));
  // Si falla el índice de un libro se busca en los demás; solo es un error si fallan todos.
  return async () => {
    const results = await Promise.allSettled(loaders.map(async ({ book, load }) => ({ book, entries: await load() })));
    const loaded = results.flatMap((result) => (result.status === "fulfilled" ? [result.value] : []));
    const failed = results.flatMap((result) => (result.status === "rejected" ? [result.reason as unknown] : []));
    if (loaded.length === 0 && failed.length > 0) {
      throw new Error("No se ha podido cargar ningún índice de búsqueda", { cause: failed[0] });
    }
    for (const reason of failed) {
      console.error("No se ha podido cargar el índice de un libro", reason);
    }
    return loaded;
  };
}

function groupHeading(group: BookResults): HTMLHeadingElement {
  const heading = document.createElement("h3");
  heading.className = "ls-book";
  const link = document.createElement("a");
  link.href = group.book.bookUrl;
  link.textContent = group.book.title;
  const count = document.createElement("span");
  count.className = "ls-count";
  const shown = plural(group.hits.length, "resultado", "resultados");
  count.textContent = group.more ? `${shown} (hay más)` : shown;
  heading.append(link, count);
  return heading;
}

function renderGroup(group: BookResults): HTMLElement {
  const section = document.createElement("section");
  section.className = "ls-group";
  section.dataset["book"] = group.book.id;
  section.style.setProperty("--book", group.book.color);
  section.append(groupHeading(group), ...group.hits.map((hit) => renderHit(group.book.bookUrl, hit)));
  return section;
}

export function summarize(groups: BookResults[], query: string): string {
  const hits = countHits(groups);
  if (hits === 0) {
    return `Sin resultados para «${query}».`;
  }
  const found = `${plural(hits, "resultado", "resultados")} en ${plural(groups.length, "libro", "libros")}`;
  return hits >= LIBRARY_MAX_RESULTS ? `${found}: solo se muestran los primeros, afina la búsqueda para ver otros.` : `${found}.`;
}

function bindLibrarySearch(root: HTMLElement, input: HTMLInputElement, box: HTMLElement, status: HTMLElement): () => void {
  const { run } = bindSearch<BookIndex[]>({
    input,
    box,
    load: indexLoader(readBooks(root)),
    render: (indexes, query) => {
      const groups = searchLibrary(indexes, query);
      status.textContent = summarize(groups, query);
      box.replaceChildren(...groups.map(renderGroup));
      box.hidden = groups.length === 0;
    },
    fail: () => {
      status.textContent = LOAD_ERROR;
      box.hidden = true;
    },
    hide: () => {
      status.textContent = "";
    },
  });
  return run;
}

export function initLibrarySearch(): void {
  const root = byId(IDS.librarySearch, HTMLElement);
  const input = byId(IDS.librarySearchInput, HTMLInputElement);
  const box = byId(IDS.librarySearchResults, HTMLDivElement);
  const status = byId(IDS.librarySearchStatus, HTMLParagraphElement);
  if (!root || !input || !box || !status) {
    return;
  }
  const run = bindLibrarySearch(root, input, box, status);
  const initial = new URLSearchParams(window.location.search).get(QUERY_PARAM)?.trim();
  if (initial) {
    input.value = initial;
    run();
  }
}
