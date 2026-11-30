import { SELECTORS } from "../lib/dom-names";
import { deleteNote, hasNote, INTRO_TITLE, setNote } from "../lib/notes";
import { noteKey, type Notes } from "../lib/userdata";
import type { BookContext } from "./dom";
import { clearDraft, loadDraft, saveDraft } from "./note-drafts";
import { buildNoteEditor, buildNoteView, type NoteEditor } from "./notes-editor";
import { loadNotes, onDataChange, saveNotes } from "./storage";

const BUTTON_LABEL = "Apunte";
const BUTTON_LABEL_SAVED = "Apunte ✓";

interface Host {
  key: string;
  title: string;
  button: HTMLButtonElement;
  bar: HTMLElement;
  postit: HTMLElement | null;
  editor: NoteEditor | null;
}

function findHosts(chapter: string): Host[] {
  return [...document.querySelectorAll<HTMLButtonElement>(SELECTORS.noteButton)].flatMap((button) => {
    const bar = button.closest<HTMLElement>(SELECTORS.noteBar);
    const section = button.closest<HTMLElement>(SELECTORS.section);
    if (!bar) {
      return [];
    }
    const title = section?.dataset["title"] ?? INTRO_TITLE;
    return [{ key: noteKey(chapter, section?.id ?? ""), title, button, bar, postit: null, editor: null }];
  });
}

function place(host: Host, element: HTMLElement | null): void {
  host.postit?.remove();
  host.postit = element;
  if (element) {
    host.bar.after(element);
  }
}

function renderButton(host: Host, saved: boolean): void {
  host.button.textContent = saved ? BUTTON_LABEL_SAVED : BUTTON_LABEL;
  host.button.title = saved ? `Ver o editar el apunte de «${host.title}»` : `Añadir un apunte a «${host.title}»`;
  host.button.setAttribute("aria-expanded", String(host.editor !== null));
}

class NotesController {
  private readonly hosts: Host[];

  constructor(
    private readonly bookId: string,
    chapter: string,
  ) {
    this.hosts = findHosts(chapter);
  }

  start(): void {
    for (const host of this.hosts) {
      host.button.addEventListener("click", () => {
        this.toggle(host);
      });
    }
    this.render();
    // Los borradores sin guardar de una visita anterior se reabren donde estaban.
    for (const host of this.hosts) {
      if (loadDraft(this.bookId, host.key) !== null) {
        this.open(host, false);
      }
    }
    window.addEventListener("beforeunload", (event) => {
      if (this.hosts.some((host) => host.editor !== null && loadDraft(this.bookId, host.key) !== null)) {
        event.preventDefault();
      }
    });
    onDataChange((bookId) => {
      if (bookId === null || bookId === this.bookId) {
        this.render();
      }
    });
  }

  // Un pósit que se está editando no se repinta: un cambio de otra pestaña no debe borrar lo que escribes.
  private render(notes: Notes = loadNotes(this.bookId)): void {
    for (const host of this.hosts) {
      renderButton(host, hasNote(notes, host.key));
      const note = notes[host.key];
      if (host.editor) {
        continue;
      }
      const visible = note && hasNote(notes, host.key) ? note : null;
      place(host, visible ? buildNoteView(visible, host.title, () => { this.open(host); }) : null);
    }
  }

  private toggle(host: Host): void {
    if (host.editor) {
      host.editor.textarea.focus();
    } else {
      this.open(host);
    }
  }

  private open(host: Host, focus = true): void {
    const notes = loadNotes(this.bookId);
    const existing = hasNote(notes, host.key) ? (notes[host.key] ?? null) : null;
    const actions = {
      onSave: (text: string): void => { this.write(host, (current) => setNote(current, host.key, text, Date.now())); },
      onCancel: (): void => { this.close(host); },
      onDelete: (): void => { this.write(host, (current) => deleteNote(current, host.key, Date.now())); },
    };
    const editor = buildNoteEditor(host.title, existing, actions, loadDraft(this.bookId, host.key));
    // Solo hay borrador si el texto difiere de lo guardado: así no se avisa ni se reabre sin motivo.
    editor.textarea.addEventListener("input", () => {
      if (editor.textarea.value === (existing?.text ?? "")) {
        clearDraft(this.bookId, host.key);
      } else {
        saveDraft(this.bookId, host.key, editor.textarea.value);
      }
    });
    host.editor = editor;
    place(host, editor.element);
    renderButton(host, existing !== null);
    if (focus) {
      editor.textarea.focus();
    }
  }

  // Se releen los apuntes justo antes de guardar: otra pestaña puede haber cambiado otros.
  private write(host: Host, change: (notes: Notes) => Notes): void {
    saveNotes(this.bookId, change(loadNotes(this.bookId)));
    this.close(host);
  }

  // Guardar, borrar o cancelar descarta el borrador: cancelar es tirarlo a propósito.
  private close(host: Host): void {
    clearDraft(this.bookId, host.key);
    host.editor = null;
    this.render();
    host.button.focus();
  }
}

export function initNotes(context: BookContext): void {
  if (context.chapterKey === null) {
    return;
  }
  new NotesController(context.bookId, context.chapterKey).start();
}
