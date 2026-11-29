export interface Progress {
  read: number[];
  last: number | null;
  at?: number;
}

const STORAGE_PREFIX = "stack-library";
const STORAGE_SUFFIX = "progress";

function emptyProgress(): Progress {
  return { read: [], last: null };
}

export function progressKey(bookId: string): string {
  return `${STORAGE_PREFIX}:${bookId}:${STORAGE_SUFFIX}`;
}

function isProgress(value: unknown): value is Progress {
  if (typeof value !== "object" || value === null) {
    return false;
  }
  const candidate = value as Partial<Progress>;
  const readOk = Array.isArray(candidate.read) && candidate.read.every((n) => Number.isInteger(n));
  const atOk = candidate.at === undefined || Number.isFinite(candidate.at);
  return readOk && atOk && (candidate.last === null || Number.isInteger(candidate.last));
}

export function loadProgress(bookId: string): Progress {
  try {
    const parsed: unknown = JSON.parse(localStorage.getItem(progressKey(bookId)) ?? "null");
    return isProgress(parsed) ? parsed : emptyProgress();
  } catch (error) {
    console.error("No se pudo leer el progreso guardado", error);
    return emptyProgress();
  }
}

export function saveProgress(bookId: string, progress: Progress): void {
  try {
    localStorage.setItem(progressKey(bookId), JSON.stringify(progress));
  } catch (error) {
    console.error("No se pudo guardar el progreso", error);
  }
}
