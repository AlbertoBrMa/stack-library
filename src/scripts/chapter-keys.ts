import { IDS } from "../lib/dom-names";
import { type ChapterAliases, isChapterKey, isRecord } from "../lib/userdata";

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

function lookup(bookId: string, table: "numbers" | "renamed", key: string): string | null {
  const book = readRegistry()[bookId];
  const entries = isRecord(book) ? book[table] : undefined;
  const value = isRecord(entries) ? entries[key] : undefined;
  return isChapterKey(value) ? value : null;
}

/**
 * Clave actual de lo que se guardó con otro nombre: el número de capítulo de las versiones
 * antiguas o la clave de un capítulo renombrado (`renamed` en book.json).
 */
export function chapterAliases(bookId: string): ChapterAliases {
  return (chapter) => lookup(bookId, typeof chapter === "number" ? "numbers" : "renamed", String(chapter));
}
