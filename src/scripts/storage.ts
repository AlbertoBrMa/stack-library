import { type BookData, type Notes, type Progress, toNotes, toProgress } from "../lib/userdata";
import { chapterAliases } from "./chapter-keys";

export type { Progress } from "../lib/userdata";

const STORAGE_PREFIX = "stack-library";
const KEY_PATTERN = /^stack-library:([^:]+):(progress|notes)$/;

/** Evento en `window` cada vez que cambian los datos de un libro en esta pestaña. */
export const DATA_EVENT = "stack-library:data";

export interface DataChange {
  bookId: string;
  /** "local": lo cambió el lector aquí (hay que subirlo); "remote": llegó de otro dispositivo. */
  source: "local" | "remote";
}

export function progressKey(bookId: string): string {
  return `${STORAGE_PREFIX}:${bookId}:progress`;
}

export function notesKey(bookId: string): string {
  return `${STORAGE_PREFIX}:${bookId}:notes`;
}

/** Libro al que pertenece una clave de `localStorage`, o null si no es nuestra. */
export function bookOfKey(key: string | null): string | null {
  return key === null ? null : (KEY_PATTERN.exec(key)?.[1] ?? null);
}

function read<T>(key: string, convert: (value: unknown) => T): T {
  try {
    return convert(JSON.parse(localStorage.getItem(key) ?? "null"));
  } catch (error) {
    console.error("No se pudieron leer los datos guardados", error);
    return convert(null);
  }
}

function write(key: string, value: unknown, change: DataChange): void {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch (error) {
    console.error("No se pudieron guardar los datos", error);
    return;
  }
  window.dispatchEvent(new CustomEvent<DataChange>(DATA_EVENT, { detail: change }));
}

export function loadProgress(bookId: string): Progress {
  return read(progressKey(bookId), (value) => toProgress(value, chapterAliases(bookId)));
}

export function saveProgress(bookId: string, progress: Progress, source: DataChange["source"] = "local"): void {
  write(progressKey(bookId), progress, { bookId, source });
}

export function loadNotes(bookId: string): Notes {
  return read(notesKey(bookId), (value) => toNotes(value, chapterAliases(bookId)));
}

export function saveNotes(bookId: string, notes: Notes, source: DataChange["source"] = "local"): void {
  write(notesKey(bookId), notes, { bookId, source });
}

export function loadBookData(bookId: string): BookData {
  return { progress: loadProgress(bookId), notes: loadNotes(bookId) };
}

/** Libros con algún dato guardado en este navegador. */
export function storedBooks(): string[] {
  const books = new Set<string>();
  try {
    for (let index = 0; index < localStorage.length; index += 1) {
      const book = bookOfKey(localStorage.key(index));
      if (book !== null) {
        books.add(book);
      }
    }
  } catch (error) {
    console.error("No se pudo recorrer el almacenamiento", error);
  }
  return [...books];
}

/**
 * Llama a `listener` cuando cambian los datos de un libro: en esta pestaña (DATA_EVENT) o en otra
 * (evento `storage`; `null` si se borró todo el almacenamiento). Devuelve cómo dejar de escuchar.
 */
export function onDataChange(listener: (bookId: string | null, source: DataChange["source"]) => void): () => void {
  const controller = new AbortController();
  const { signal } = controller;
  window.addEventListener(
    DATA_EVENT,
    (event) => {
      if (event instanceof CustomEvent) {
        const change = event.detail as DataChange;
        listener(change.bookId, change.source);
      }
    },
    { signal },
  );
  window.addEventListener(
    "storage",
    (event) => {
      const book = bookOfKey(event.key);
      if (event.key === null || book !== null) {
        listener(book, "local");
      }
    },
    { signal },
  );
  return () => {
    controller.abort();
  };
}

const SYNC_UID_KEY = `${STORAGE_PREFIX}:sync-uid`;

/** Cuenta con la que se sincronizaron por última vez los datos de este navegador. */
export function loadSyncUid(): string | null {
  try {
    return localStorage.getItem(SYNC_UID_KEY);
  } catch (error) {
    console.error("No se pudo leer la cuenta sincronizada", error);
    return null;
  }
}

export function saveSyncUid(uid: string | null): void {
  try {
    if (uid === null) {
      localStorage.removeItem(SYNC_UID_KEY);
    } else {
      localStorage.setItem(SYNC_UID_KEY, uid);
    }
  } catch (error) {
    console.error("No se pudo guardar la cuenta sincronizada", error);
  }
}

/** Borra el progreso y los apuntes de este navegador (al cerrar sesión o al cambiar de cuenta). */
export function clearLocalData(): void {
  for (const bookId of storedBooks()) {
    try {
      localStorage.removeItem(progressKey(bookId));
      localStorage.removeItem(notesKey(bookId));
    } catch (error) {
      console.error("No se pudieron borrar los datos guardados", error);
    }
    window.dispatchEvent(new CustomEvent<DataChange>(DATA_EVENT, { detail: { bookId, source: "remote" } }));
  }
}
