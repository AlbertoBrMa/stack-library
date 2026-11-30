import { IDS } from "../lib/dom-names";
import { setRead } from "../lib/userdata";
import { byId } from "./dom";
import { loadProgress, saveProgress } from "./storage";
import { showToast } from "./toast";

// Un capítulo se marca solo como leído cuando el lector llega al final (la casilla de «Marcar como
// leído» se ve en pantalla) después de haber desplazado la página y de haber pasado un rato en ella.
// Así no se marca al abrir un enlace directo a los ejercicios ni al ojearlo en unos segundos.
export const AUTO_READ_MIN_MS = 60_000;

interface AutoReadState {
  started: number;
  scrolled: boolean;
  visible: boolean;
  /** El lector tocó la casilla en esta visita: su decisión manda. */
  manual: boolean;
  done: boolean;
}

function tryMark(bookId: string, chapter: number, state: AutoReadState): void {
  const ready = state.visible && state.scrolled && Date.now() - state.started >= AUTO_READ_MIN_MS;
  if (state.done || state.manual || !ready) {
    return;
  }
  state.done = true;
  const progress = loadProgress(bookId);
  // Si ya está leído, o el lector lo desmarcó alguna vez (tiene hora de cambio), no se toca.
  if (progress.read.includes(chapter) || progress.changes?.[String(chapter)] !== undefined) {
    return;
  }
  saveProgress(bookId, setRead(progress, chapter, true, Date.now()));
  showToast("Capítulo marcado como leído. Puedes desmarcarlo al final del capítulo.");
}

export function initAutoRead(bookId: string, chapter: number): void {
  const check = byId(IDS.readCheck, HTMLInputElement);
  if (!check || !("IntersectionObserver" in window)) {
    return;
  }
  const state: AutoReadState = { started: Date.now(), scrolled: false, visible: false, manual: false, done: false };
  const attempt = (): void => {
    tryMark(bookId, chapter, state);
  };
  check.addEventListener("change", () => {
    state.manual = true;
  });
  window.addEventListener(
    "scroll",
    () => {
      state.scrolled = true;
      attempt();
    },
    { passive: true },
  );
  new IntersectionObserver((entries) => {
    state.visible = entries.some((entry) => entry.isIntersecting);
    attempt();
  }).observe(check);
  // Por si llega al final antes de tiempo y se queda leyendo sin moverse.
  window.setTimeout(attempt, AUTO_READ_MIN_MS);
}
