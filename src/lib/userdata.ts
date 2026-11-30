// Datos del lector (progreso y apuntes) y cómo se combinan dos copias: la de este navegador y la
// de otro dispositivo. Cada dato lleva la hora de su último cambio y, al combinar, gana el más
// reciente; así desmarcar un capítulo o borrar un apunte también viaja entre dispositivos.

// Los capítulos se identifican por su clave: el nombre del fichero sin el número
// (`02-objects.md` → `objects`). Así, al insertar capítulos y renumerar, el progreso y los apuntes
// siguen en su capítulo. `ChapterAliases` traduce lo que se guardó con otro nombre: el número que
// usaban versiones anteriores de la web y las claves de capítulos renombrados (`renamed` en
// book.json). Ver src/scripts/chapter-keys.ts.

export interface Progress {
  read: string[];
  last: string | null;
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

/**
 * Clave actual de un capítulo guardado con otro nombre: un número (versiones antiguas) o una clave
 * de un capítulo renombrado. null: no hay traducción (un número desconocido se descarta; una clave
 * se queda como está).
 */
export type ChapterAliases = (chapter: number | string) => string | null;

export const MAX_NOTE_CHARS = 4000;
const CHAPTER_KEY = /^[a-z0-9-]{1,64}$/;
const LEGACY_NUMBER = /^[1-9][0-9]{0,3}$/;
/** Margen para relojes algo adelantados; más allá, una hora se recorta (si no, ganaría siempre). */
const MAX_CLOCK_SKEW_MS = 24 * 60 * 60 * 1000;

export function emptyProgress(): Progress {
  return { read: [], last: null };
}

export function isChapterKey(value: unknown): value is string {
  return typeof value === "string" && CHAPTER_KEY.test(value) && !LEGACY_NUMBER.test(value);
}

/** La sección vacía es la introducción del capítulo. */
export function noteKey(chapter: string, section: string): string {
  return `${chapter}/${section}`;
}

export function parseNoteKey(key: string): { chapter: string; section: string } | null {
  const slash = key.indexOf("/");
  const chapter = key.slice(0, slash);
  return slash > 0 && isChapterKey(chapter) ? { chapter, section: key.slice(slash + 1) } : null;
}

export const isRecord = (value: unknown): value is Record<string, unknown> => typeof value === "object" && value !== null;
const isTime = (value: unknown): value is number => typeof value === "number" && Number.isFinite(value);

export function isNote(value: unknown): value is Note {
  return isRecord(value) && typeof value["text"] === "string" && isTime(value["at"]);
}

/** Número de capítulo de una versión antigua (como número o, en claves de objeto, como texto). */
function legacyNumber(value: unknown): number | null {
  const number = typeof value === "string" && LEGACY_NUMBER.test(value) ? Number(value) : value;
  return typeof number === "number" && Number.isInteger(number) && number > 0 ? number : null;
}

/** Clave de capítulo de un valor guardado: una clave (o su nombre nuevo, si se renombró) o un número antiguo traducido. */
function chapterOf(value: unknown, aliases: ChapterAliases | undefined): string | null {
  if (isChapterKey(value)) {
    return aliases?.(value) ?? value;
  }
  const number = legacyNumber(value);
  return number === null ? null : (aliases?.(number) ?? null);
}

function timesByChapter(value: unknown, aliases: ChapterAliases | undefined, clamp: (at: number) => number): Record<string, number> {
  const changes: Record<string, number> = {};
  for (const [raw, at] of Object.entries(isRecord(value) ? value : {})) {
    const chapter = chapterOf(raw, aliases);
    // Un número antiguo y su clave pueden coincidir en el mismo capítulo: gana la hora más reciente.
    if (chapter !== null && isTime(at)) {
      changes[chapter] = Math.max(changes[chapter] ?? 0, clamp(at));
    }
  }
  return changes;
}

/**
 * Progreso a partir de lo que haya guardado (aquí o en la nube), conservando lo válido y
 * descartando solo lo que no lo es: un dato raro no debe borrar todo lo demás. A los capítulos
 * leídos sin hora de cambio (guardados antes de que existiera) les da la de su última visita, para
 * que una copia que nunca los tocó no los desmarque al combinar.
 */
export function toProgress(value: unknown, aliases?: ChapterAliases, now: number = Date.now()): Progress {
  if (!isRecord(value)) {
    return emptyProgress();
  }
  const clamp = (time: number): number => Math.min(time, now + MAX_CLOCK_SKEW_MS);
  const rawRead: unknown[] = Array.isArray(value["read"]) ? value["read"] : [];
  const read = [...new Set(rawRead.map((item) => chapterOf(item, aliases)).filter((key) => key !== null))].sort();
  const changes = timesByChapter(value["changes"], aliases, clamp);
  const at = isTime(value["at"]) ? clamp(value["at"]) : undefined;
  for (const chapter of read) {
    changes[chapter] ??= at ?? 1;
  }
  const progress: Progress = { read, last: chapterOf(value["last"], aliases), changes };
  if (at !== undefined) {
    progress.at = at;
  }
  return progress;
}

/** Clave de un apunte guardado (traduciendo el número de capítulo antiguo), o null si no vale. */
function noteKeyOf(raw: string, aliases: ChapterAliases | undefined): string | null {
  const slash = raw.indexOf("/");
  const chapter = slash > 0 ? chapterOf(raw.slice(0, slash), aliases) : null;
  return chapter === null ? null : noteKey(chapter, raw.slice(slash + 1));
}

/** Apuntes válidos de lo que haya guardado; los inválidos se descartan uno a uno. */
export function toNotes(value: unknown, aliases?: ChapterAliases, now: number = Date.now()): Notes {
  const notes: Notes = {};
  for (const [raw, note] of Object.entries(isRecord(value) ? value : {})) {
    const key = noteKeyOf(raw, aliases);
    if (key === null || !isNote(note)) {
      continue;
    }
    const at = Math.min(note.at, now + MAX_CLOCK_SKEW_MS);
    // Un apunte antiguo (por número) y uno nuevo pueden caer en la misma clave: gana el más reciente.
    if (at >= (notes[key]?.at ?? 0)) {
      notes[key] = { text: note.text, at };
    }
  }
  return notes;
}

/** Marca o desmarca un capítulo y apunta cuándo, sin modificar el original. */
export function setRead(progress: Progress, chapter: string, read: boolean, now: number): Progress {
  const others = progress.read.filter((key) => key !== chapter);
  return {
    ...progress,
    read: read ? [...others, chapter].sort() : others,
    changes: { ...progress.changes, [chapter]: now },
  };
}

const changedAt = (progress: Progress, chapter: string): number => progress.changes?.[chapter] ?? 0;

// Gana la copia que cambió el capítulo más tarde. Sin hora de cambio en ninguna de las dos (datos
// de antes de sincronizar), basta con que una lo tenga leído.
function isReadAfterMerge(local: Progress, remote: Progress, chapter: string): boolean {
  const localAt = changedAt(local, chapter);
  const remoteAt = changedAt(remote, chapter);
  if (localAt === remoteAt) {
    return local.read.includes(chapter) || remote.read.includes(chapter);
  }
  return (remoteAt > localAt ? remote : local).read.includes(chapter);
}

export function mergeProgress(local: Progress, remote: Progress): Progress {
  const changed = [...Object.keys(local.changes ?? {}), ...Object.keys(remote.changes ?? {})];
  const chapters = new Set([...local.read, ...remote.read, ...changed]);
  const read = [...chapters].filter((chapter) => isReadAfterMerge(local, remote, chapter)).sort();
  const changes: Record<string, number> = {};
  for (const chapter of chapters) {
    const at = Math.max(changedAt(local, chapter), changedAt(remote, chapter));
    if (at > 0) {
      changes[chapter] = at;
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

/** Apuntes con texto (sin los borrados), por clave. */
export function visibleNotes(notes: Notes): [string, Note][] {
  return Object.entries(notes)
    .filter(([, note]) => note.text.trim() !== "")
    .sort(([a], [b]) => a.localeCompare(b));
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
