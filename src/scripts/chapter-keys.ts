import { IDS } from "../lib/dom-names";
import { isChapterKey, isRecord, type LegacyChapters } from "../lib/userdata";

let registry: Record<string, unknown> | null = null;

function readRegistry(): Record<string, unknown> {
  if (registry === null) {
    try {
      const parsed: unknown = JSON.parse(document.getElementById(IDS.chapterKeys)?.textContent ?? "{}");
      registry = isRecord(parsed) ? parsed : {};
    } catch (error) {
      console.error("Lista de capítulos no válida", error);
      registry = {};
    }
  }
  return registry;
}

/** Traduce los números de capítulo que guardaban las versiones antiguas a la clave actual. */
export function legacyChapters(bookId: string): LegacyChapters {
  return (chapter) => {
    const book = readRegistry()[bookId];
    const key = isRecord(book) ? book[String(chapter)] : undefined;
    return isChapterKey(key) ? key : null;
  };
}
