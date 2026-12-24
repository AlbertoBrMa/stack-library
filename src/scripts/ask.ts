import { IDS, SELECTORS } from "../lib/dom-names";
import { type AskContext, buildPrompt, type ChatTarget, chatUrl, FULL_SECTION_CHARS } from "../lib/ask";
import { figurePlaceholder } from "../lib/text";
import { copyText } from "./clipboard";
import { type BookContext, byId } from "./dom";
import { showToast } from "./toast";

const OPENED_MESSAGE =
  "Copiado y abierto. Si el chat aparece vacío, pega con Ctrl+V (o mantén pulsado y Pegar en el móvil).";
const COPIED_MESSAGE = "Pregunta copiada. Pégala en el chat que prefieras.";
const COPY_FAILED_MESSAGE = "No se ha podido copiar la pregunta. Si se abrió el chat, escríbela allí.";
const TARGETS: readonly string[] = ["chatgpt", "claude", "gemini"];

interface Selection {
  section: HTMLElement;
  text: string;
}

let lastSelection: Selection | null = null;

function currentSelection(): Selection | null {
  const selection = document.getSelection();
  const text = selection?.toString().trim() ?? "";
  const sectionOf = (node: Node | null | undefined): HTMLElement | null | undefined => {
    // Solo cuenta el texto del libro (no un pósit ni la cabecera de la sección).
    const element = node instanceof Element ? node : node?.parentElement;
    return element?.closest(SELECTORS.sectionBody)?.closest<HTMLElement>(SELECTORS.section);
  };
  const section = sectionOf(selection?.anchorNode);
  const sameSection = section && section === sectionOf(selection?.focusNode);
  return text && sameSection ? { section, text } : null;
}

// En el móvil, pulsar el botón borra la selección antes del clic: se guarda en pointerdown.
function trackSelection(): void {
  document.addEventListener("selectionchange", () => {
    lastSelection = currentSelection();
  });
  for (const button of document.querySelectorAll<HTMLButtonElement>(SELECTORS.askButton)) {
    button.addEventListener("pointerdown", () => {
      lastSelection = currentSelection() ?? lastSelection;
    });
  }
}

function sectionText(section: HTMLElement): string {
  const body = section.querySelector(SELECTORS.sectionBody)?.cloneNode(true);
  if (!(body instanceof HTMLElement)) {
    return "";
  }
  for (const button of body.querySelectorAll(SELECTORS.copyButton)) {
    button.remove();
  }
  for (const figure of body.querySelectorAll<HTMLElement>(SELECTORS.figure)) {
    figure.replaceWith(`\n${figurePlaceholder(figure.dataset["alt"] ?? "")}\n`);
  }
  return body.textContent.replace(/\n{3,}/g, "\n\n").trim();
}

function buildContext(book: BookContext, section: HTMLElement, selection: string, question: string): AskContext {
  return {
    bookTitle: book.bookTitle,
    topic: book.topic,
    chapterNumber: book.chapter ?? 0,
    chapterTitle: book.chapterTitle,
    sectionTitle: section.dataset["title"] ?? "",
    sectionText: sectionText(section),
    selection,
    question,
  };
}

function isChatTarget(value: string): value is ChatTarget {
  return TARGETS.includes(value);
}

function send(context: AskContext, target: string): void {
  const copied = copyText(buildPrompt(context, FULL_SECTION_CHARS));
  if (isChatTarget(target)) {
    window.open(chatUrl(target, context), "_blank", "noopener");
  }
  void copied.then((ok) => {
    if (!ok) {
      showToast(COPY_FAILED_MESSAGE);
    } else {
      showToast(isChatTarget(target) ? OPENED_MESSAGE : COPIED_MESSAGE);
    }
  });
}

function openDialog(book: BookContext, dialog: HTMLDialogElement, section: HTMLElement): void {
  const selection = lastSelection?.section === section ? lastSelection.text : "";
  const contextLine = byId(IDS.askContext, HTMLParagraphElement);
  const selectionBox = byId(IDS.askSelectionBox, HTMLDivElement);
  const selectionQuote = byId(IDS.askSelection, HTMLQuoteElement);
  const question = byId(IDS.askQuestion, HTMLTextAreaElement);
  if (contextLine) {
    contextLine.textContent = `Capítulo ${String(book.chapter)}: ${book.chapterTitle} · ${section.dataset["title"] ?? ""}`;
  }
  if (selectionBox && selectionQuote) {
    selectionQuote.textContent = selection;
    selectionBox.hidden = selection === "";
  }
  if (question) {
    question.value = "";
  }
  dialog.dataset["section"] = section.id;
  dialog.dataset["selection"] = selection;
  dialog.showModal();
}

function bindDialogButtons(book: BookContext, dialog: HTMLDialogElement): void {
  for (const button of dialog.querySelectorAll<HTMLButtonElement>("[data-target]")) {
    button.addEventListener("click", () => {
      const section = byId(dialog.dataset["section"] ?? "", HTMLElement);
      if (!section) {
        return;
      }
      const question = byId(IDS.askQuestion, HTMLTextAreaElement)?.value ?? "";
      send(buildContext(book, section, dialog.dataset["selection"] ?? "", question), button.dataset["target"] ?? "copy");
      dialog.close();
    });
  }
}

export function initAsk(book: BookContext): void {
  const dialog = byId(IDS.askDialog, HTMLDialogElement);
  if (!dialog) {
    return;
  }
  trackSelection();
  bindDialogButtons(book, dialog);
  for (const button of document.querySelectorAll<HTMLButtonElement>(SELECTORS.askButton)) {
    button.addEventListener("click", () => {
      const section = button.closest<HTMLElement>(SELECTORS.section);
      if (section) {
        openDialog(book, dialog, section);
      }
    });
  }
}
