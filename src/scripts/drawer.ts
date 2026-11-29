import { IDS } from "../lib/dom-names";
import { byId } from "./dom";

const DRAWER_CLASS = "drawer-open";

export function initDrawer(): void {
  const button = byId(IDS.menuButton, HTMLButtonElement);
  const overlay = byId(IDS.drawerOverlay, HTMLDivElement);
  if (!button || !overlay) {
    return;
  }
  const setOpen = (open: boolean): void => {
    document.body.classList.toggle(DRAWER_CLASS, open);
    overlay.hidden = !open;
    button.setAttribute("aria-expanded", String(open));
  };
  button.addEventListener("click", () => {
    setOpen(!document.body.classList.contains(DRAWER_CLASS));
  });
  overlay.addEventListener("click", () => {
    setOpen(false);
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      setOpen(false);
    }
  });
}
