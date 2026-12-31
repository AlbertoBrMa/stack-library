import { initAsk } from "./ask";
import { initCopyButtons } from "./copy-code";
import { readBookContext } from "./dom";
import { initDrawer } from "./drawer";
import { initNotes } from "./notes";
import { initProgress } from "./progress";
import { initSearch } from "./search";
import { initVisors } from "./visor";

export function initBook(): void {
  const context = readBookContext();
  if (!context) {
    return;
  }
  initDrawer();
  initProgress(context);
  initSearch(context);
  initAsk(context);
  initNotes(context);
  initCopyButtons();
  initVisors();
}
