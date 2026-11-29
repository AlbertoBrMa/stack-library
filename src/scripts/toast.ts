import { IDS } from "../lib/dom-names";
import { byId } from "./dom";

const TOAST_MS = 6000;
let hideTimer: number | undefined;

export function showToast(message: string): void {
  const toast = byId(IDS.toast, HTMLDivElement);
  if (!toast) {
    return;
  }
  toast.textContent = message;
  toast.hidden = false;
  window.clearTimeout(hideTimer);
  hideTimer = window.setTimeout(() => {
    toast.hidden = true;
  }, TOAST_MS);
}
