// La ficha de un libro de la estantería sale a su derecha; si ahí no cabe dentro de la ventana, se
// abre a la izquierda (atributo data-flip). Sin esto, la ficha de un libro al final de la balda
// desbordaría la página en horizontal.
import { SELECTORS } from "../lib/dom-names";

const SHEET_GAP_PX = 14;
const VIEWPORT_MARGIN_PX = 8;

function placeSheet(card: HTMLElement): void {
  const sheet = card.querySelector<HTMLElement>(SELECTORS.bookSheet);
  if (!sheet) {
    return;
  }
  // Con la ficha oculta (display: none), el ancho calculado sigue siendo el de su CSS.
  const width = Number.parseFloat(getComputedStyle(sheet).width) || 0;
  const box = card.getBoundingClientRect();
  const roomRight = document.documentElement.clientWidth - VIEWPORT_MARGIN_PX - box.right;
  const roomLeft = box.left - VIEWPORT_MARGIN_PX;
  card.toggleAttribute("data-flip", roomRight < width + SHEET_GAP_PX && roomLeft > roomRight);
}

export function initBookSheets(): void {
  for (const card of document.querySelectorAll<HTMLElement>(SELECTORS.shelfItem)) {
    const place = (): void => {
      placeSheet(card);
    };
    card.addEventListener("pointerenter", place);
    card.addEventListener("focusin", place);
  }
}
