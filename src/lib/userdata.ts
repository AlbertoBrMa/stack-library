// Datos del lector (progreso y apuntes) y cómo se combinan dos copias: la de este navegador y la
// de otro dispositivo. Cada dato lleva la hora de su último cambio y, al combinar, gana el más
// reciente; así desmarcar un capítulo o borrar un apunte también viaja entre dispositivos.

export interface Progress {
  read: number[];
  last: number | null;
  /** Hora (ms) en que se abrió por última vez `last`. */
  at?: number;
  /** Hora (ms) del último cambio de leído/no leído de cada capítulo. */
  changes?: Record<string, number>;
}

/** Un apunte; el texto vacío marca un apunte borrado (para que el borrado se sincronice). */
export interface Note {
  text: string;
  at: number;
}

/** Apuntes de un libro, por `noteKey(capítulo, sección)`. */
export type Notes = Record<string, Note>;

export interface BookData {
  progress: Progress;
  notes: Notes;
}

export const MAX_NOTE_CHARS = 4000;

export function emptyProgress(): Progress {
  return { read: [], last: null };
}

/** La sección vacía es la introducción del capítulo. */
export function noteKey(chapter: number, section: string): string {
  return `${String(chapter)}/${section}`;
}

export function parseNoteKey(key: string): { chapter: number; section: string } | null {
  const slash = key.indexOf("/");
  const chapter = Number(key.slice(0, slash));
  return slash > 0 && Number.isInteger(chapter) && chapter > 0 ? { chapter, section: key.slice(slash + 1) } : null;
}

export const isRecord = (value: unknown): value is Record<string, unknown> => typeof value === "object" && value !== null;
const isTime = (value: unknown): value is number => typeof value === "number" && Number.isFinite(value);
const isChapter = (value: unknown): value is number => Number.isInteger(value) && Number(value) > 0;

export function isNote(value: unknown): value is Note {
  return isRecord(value) && typeof value["text"] === "string" && isTime(value["at"]);
}

/**
 * Progreso a partir de lo que haya guardado (aquí o en la nube), conservando lo válido y
 * descartando solo lo que no lo es: un dato raro no debe borrar todo lo demás. A los capítulos
 * leídos sin hora de cambio (guardados antes de que existiera) les da la de su última visita, para
 * que una copia que nunca los tocó no los desmarque al combinar.
 */
export function toProgress(value: unknown): Progress {
  if (!isRecord(value)) {
    return emptyProgress();
  }
  const read = [...new Set(Array.isArray(value["read"]) ? value["read"].filter(isChapter) : [])].sort((a, b) => a - b);
  const rawChanges = isRecord(value["changes"]) ? value["changes"] : {};
  const changes = Object.fromEntries(Object.entries(rawChanges).filter(([key, at]) => isChapter(Number(key)) && isTime(at))) as Record<string, number>;
  const at = isTime(value["at"]) ? value["at"] : undefined;
  for (const chapter of read) {
    changes[String(chapter)] ??= at ?? 1;
  }
  const progress: Progress = { read, last: isChapter(value["last"]) ? value["last"] : null, changes };
  if (at !== undefined) {
    progress.at = at;
  }
  return progress;
}

/** Apuntes válidos de lo que haya guardado; los inválidos se descartan uno a uno. */
export function toNotes(value: unknown): Notes {
  if (!isRecord(value)) {
    return {};
  }
  return Object.fromEntries(Object.entries(value).filter(([key, note]) => parseNoteKey(key) !== null && isNote(note))) as Notes;
}

/** Marca o desmarca un capítulo y apunta cuándo, sin modificar el original. */
export function setRead(progress: Progress, chapter: number, read: boolean, now: number): Progress {
  const others = progress.read.filter((n) => n !== chapter);
  return {
    ...progress,
    read: read ? [...others, chapter].sort((a, b) => a - b) : others,
    changes: { ...progress.changes, [String(chapter)]: now },
  };
}

const changedAt = (progress: Progress, chapter: number): number => progress.changes?.[String(chapter)] ?? 0;

// Gana la copia que cambió el capítulo más tarde. Sin hora de cambio en ninguna de las dos (datos
// de antes de sincronizar), basta con que una lo tenga leído.
function isReadAfterMerge(local: Progress, remote: Progress, chapter: number): boolean {
  const localAt = changedAt(local, chapter);
  const remoteAt = changedAt(remote, chapter);
  if (localAt === remoteAt) {
    return local.read.includes(chapter) || remote.read.includes(chapter);
  }
  return (remoteAt > localAt ? remote : local).read.includes(chapter);
}

export function mergeProgress(local: Progress, remote: Progress): Progress {
  const changed = [...Object.keys(local.changes ?? {}), ...Object.keys(remote.changes ?? {})].map(Number);
  const chapters = new Set([...local.read, ...remote.read, ...changed]);
  const read = [...chapters].filter((chapter) => isReadAfterMerge(local, remote, chapter)).sort((a, b) => a - b);
  const changes: Record<string, number> = {};
  for (const chapter of chapters) {
    const at = Math.max(changedAt(local, chapter), changedAt(remote, chapter));
    if (at > 0) {
      changes[String(chapter)] = at;
    }
  }
  const newest = (remote.at ?? 0) > (local.at ?? 0) ? remote : local;
  const merged: Progress = { read, last: newest.last, changes };
  if (newest.at !== undefined) {
    merged.at = newest.at;
  }
  return merged;
}

export function mergeBookData(local: BookData, remote: BookData): BookData {
  return { progress: mergeProgress(local.progress, remote.progress), notes: mergeNotes(local.notes, remote.notes) };
}

export function mergeNotes(local: Notes, remote: Notes): Notes {
  const merged: Notes = { ...local };
  for (const [key, note] of Object.entries(remote)) {
    const mine = merged[key];
    if (mine === undefined || note.at > mine.at) {
      merged[key] = note;
    }
  }
  return merged;
}

/** Apuntes con texto (sin los borrados), en orden de capítulo. */
export function visibleNotes(notes: Notes): [string, Note][] {
  return Object.entries(notes)
    .filter(([, note]) => note.text.trim() !== "")
    .sort(([a], [b]) => (parseNoteKey(a)?.chapter ?? 0) - (parseNoteKey(b)?.chapter ?? 0));
}

// JSON con las claves ordenadas: la nube puede devolver los mismos datos con otro orden de claves,
// y eso no debe contar como un cambio (si no, dos dispositivos se reenviarían los datos sin fin).
function canonical(value: unknown): string {
  if (Array.isArray(value)) {
    return `[${value.map(canonical).join(",")}]`;
  }
  if (isRecord(value)) {
    const entries = Object.keys(value)
      .filter((key) => value[key] !== undefined)
      .sort()
      .map((key) => `${JSON.stringify(key)}:${canonical(value[key])}`);
    return `{${entries.join(",")}}`;
  }
  return JSON.stringify(value);
}

export function sameData(a: BookData, b: BookData): boolean {
  return canonical(a) === canonical(b);
}
