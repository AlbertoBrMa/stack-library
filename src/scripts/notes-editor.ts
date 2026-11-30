import { CLASSES } from "../lib/dom-names";
import { formatNoteDate } from "../lib/notes";
import { MAX_NOTE_CHARS, type Note } from "../lib/userdata";

export interface EditorActions {
  onSave: (text: string) => void;
  onCancel: () => void;
  onDelete: () => void;
}

export interface NoteEditor {
  element: HTMLElement;
  textarea: HTMLTextAreaElement;
}

let editorCount = 0;

function make<K extends keyof HTMLElementTagNameMap>(tag: K, className: string, text = ""): HTMLElementTagNameMap[K] {
  const element = document.createElement(tag);
  element.className = className;
  element.textContent = text;
  return element;
}

function button(label: string, className: string, onClick: () => void): HTMLButtonElement {
  const element = make("button", className, label);
  element.type = "button";
  element.addEventListener("click", onClick);
  return element;
}

// El texto del lector va siempre en textContent: nunca se interpreta como HTML.
export function noteText(note: Note): HTMLParagraphElement {
  return make("p", "note-text", note.text);
}

export function noteDate(note: Note): HTMLTimeElement {
  const date = make("time", "note-date", formatNoteDate(note.at));
  date.dateTime = new Date(note.at).toISOString();
  return date;
}

export function buildNoteView(note: Note, title: string, onEdit: () => void): HTMLElement {
  const view = make("div", `${CLASSES.note} note-view`);
  const edit = button("Editar", "note-action", onEdit);
  edit.setAttribute("aria-label", `Editar el apunte de «${title}»`);
  const footer = make("div", "note-footer");
  footer.append(noteDate(note), edit);
  view.append(noteText(note), footer);
  view.addEventListener("click", (event) => {
    const selecting = (document.getSelection()?.toString() ?? "") !== "";
    if (event.target !== edit && !selecting) {
      onEdit();
    }
  });
  return view;
}

function counterText(length: number): string {
  return `${String(length)}/${String(MAX_NOTE_CHARS)}`;
}

function buildTextarea(id: string, text: string, counter: HTMLElement, actions: EditorActions): HTMLTextAreaElement {
  const textarea = make("textarea", "note-input");
  textarea.id = id;
  textarea.rows = 4;
  textarea.maxLength = MAX_NOTE_CHARS;
  textarea.value = text;
  textarea.placeholder = "Escribe tu apunte…";
  textarea.addEventListener("input", () => {
    counter.textContent = counterText(textarea.value.length);
  });
  textarea.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
      event.preventDefault();
      actions.onSave(textarea.value);
    } else if (event.key === "Escape") {
      event.preventDefault();
      actions.onCancel();
    }
  });
  return textarea;
}

/** `draft`: texto sin guardar de una visita anterior, que sustituye al guardado y se avisa. */
export function buildNoteEditor(title: string, existing: Note | null, actions: EditorActions, draft: string | null = null): NoteEditor {
  editorCount += 1;
  const id = `note-input-${String(editorCount)}`;
  const form = make("form", `${CLASSES.note} note-editing`);
  const label = make("label", "note-label", `Apunte · ${title}`);
  label.htmlFor = id;
  const text = draft ?? existing?.text ?? "";
  const counter = make("span", "note-count", counterText(text.length));
  const textarea = buildTextarea(id, text, counter, actions);
  const buttons = make("div", "note-buttons");
  const save = make("button", "btn btn-primary note-save", "Guardar");
  save.type = "submit";
  buttons.append(save, button("Cancelar", "btn", actions.onCancel));
  if (existing) {
    buttons.append(button("Borrar", "btn note-delete", actions.onDelete));
  }
  const footer = make("div", "note-footer");
  footer.append(counter, buttons);
  form.append(label, textarea, footer);
  if (draft !== null) {
    label.after(make("p", "note-draft", "Borrador recuperado: aún no está guardado."));
  }
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    actions.onSave(textarea.value);
  });
  return { element: form, textarea };
}
