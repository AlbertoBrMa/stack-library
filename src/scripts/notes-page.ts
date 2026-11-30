import { CLASSES, IDS } from "../lib/dom-names";
import { type BookNotes, type CatalogBook, type ChapterNotes, groupNotes, isCatalog, type NoteEntry } from "../lib/notes";
import { byId } from "./dom";
import { noteDate, noteText } from "./notes-editor";
import { loadNotes, onDataChange } from "./storage";

function readCatalog(): CatalogBook[] {
  try {
    const parsed: unknown = JSON.parse(byId(IDS.notesCatalog, HTMLScriptElement)?.textContent ?? "[]");
    return isCatalog(parsed) ? parsed : [];
  } catch (error) {
    console.error("Catálogo de libros no válido en la página de apuntes", error);
    return [];
  }
}

function link(href: string, text: string, className = ""): HTMLAnchorElement {
  const anchor = document.createElement("a");
  anchor.href = href;
  anchor.textContent = text;
  anchor.className = className;
  return anchor;
}

function heading(level: "h2" | "h3", anchor: HTMLAnchorElement): HTMLElement {
  const element = document.createElement(level);
  element.append(anchor);
  return element;
}

function renderEntry(entry: NoteEntry): HTMLLIElement {
  const item = document.createElement("li");
  item.className = `${CLASSES.note} note-card`;
  const title = link(entry.href, entry.title, entry.missing ? "note-link note-missing" : "note-link");
  if (entry.missing) {
    title.title = "La sección ya no existe: el enlace lleva al capítulo";
  }
  item.append(title, noteText(entry.note), noteDate(entry.note));
  return item;
}

function renderChapter(chapter: ChapterNotes): HTMLElement {
  const block = document.createElement("section");
  block.className = "notes-chapter";
  const list = document.createElement("ul");
  list.className = "notes-items";
  list.append(...chapter.notes.map(renderEntry));
  const title = chapter.number === null ? chapter.title : `${String(chapter.number)}. ${chapter.title}`;
  block.append(heading("h3", link(chapter.url, title)), list);
  return block;
}

function renderBook(book: BookNotes): HTMLElement {
  const block = document.createElement("section");
  block.className = "notes-book";
  block.dataset["book"] = book.id;
  block.append(heading("h2", link(book.url, book.title)), ...book.chapters.map(renderChapter));
  return block;
}

function render(catalog: CatalogBook[]): void {
  const list = byId(IDS.notesList, HTMLDivElement);
  const empty = byId(IDS.notesEmpty, HTMLDivElement);
  const groups = groupNotes(catalog, loadNotes);
  list?.replaceChildren(...groups.map(renderBook));
  if (empty) {
    empty.hidden = groups.length > 0;
  }
}

export function initNotesPage(): void {
  const catalog = readCatalog();
  const known = new Set(catalog.map((book) => book.id));
  render(catalog);
  onDataChange((bookId) => {
    if (bookId === null || known.has(bookId)) {
      render(catalog);
    }
  });
}
