import { CLASSES } from "../lib/dom-names";
import { copyText } from "./clipboard";

const FEEDBACK_MS = 1500;
const LABEL_IDLE = "Copiar";
const LABEL_DONE = "Copiado";
const LABEL_FAILED = "No se pudo copiar";

function addCopyButton(pre: HTMLPreElement): void {
  const button = document.createElement("button");
  button.type = "button";
  button.className = CLASSES.copyButton;
  button.textContent = LABEL_IDLE;
  let timer: number | undefined;
  button.addEventListener("click", () => {
    const code = pre.querySelector("code")?.textContent ?? "";
    void copyText(code).then((copied) => {
      button.textContent = copied ? LABEL_DONE : LABEL_FAILED;
      window.clearTimeout(timer);
      timer = window.setTimeout(() => {
        button.textContent = LABEL_IDLE;
      }, FEEDBACK_MS);
    });
  });
  pre.append(button);
}

export function initCopyButtons(): void {
  for (const pre of document.querySelectorAll<HTMLPreElement>(".reading pre")) {
    addCopyButton(pre);
  }
}
