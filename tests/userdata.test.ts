import { describe, expect, it } from "vitest";
import {
  mergeNotes,
  mergeProgress,
  noteKey,
  parseNoteKey,
  type Progress,
  sameData,
  setRead,
  toNotes,
  toProgress,
  visibleNotes,
} from "../src/lib/userdata";

const NOW = 1_000_000;
const DAY = 24 * 60 * 60 * 1000;
// Numeración actual de un libro: los datos antiguos guardaban estos números.
const NUMBERS: Record<number, string> = { 1: "execution", 2: "objects", 3: "names" };
// Además, un capítulo renombrado: «objetos» se llama ahora «objects».
const RENAMED: Record<string, string> = { objetos: "objects" };
const legacy = (chapter: number | string): string | null =>
  (typeof chapter === "number" ? NUMBERS[chapter] : RENAMED[chapter]) ?? null;

describe("progreso", () => {
  it("marca y desmarca apuntando cuándo, sin tocar el original", () => {
    const start: Progress = { read: ["names"], last: "names" };
    const marked = setRead(start, "execution", true, 100);
    expect(marked).toEqual({ read: ["execution", "names"], last: "names", changes: { execution: 100 } });
    expect(setRead(marked, "names", false, 200)).toMatchObject({ read: ["execution"], changes: { execution: 100, names: 200 } });
    expect(start.read).toEqual(["names"]);
  });

  it("al combinar gana el cambio más reciente de cada capítulo, también al desmarcar", () => {
    const pc = setRead(setRead({ read: [], last: "objects", at: 50 }, "execution", true, 100), "objects", true, 100);
    const movil = setRead({ read: ["execution", "objects"], last: "gil", at: 90, changes: { execution: 100, objects: 100 } }, "objects", false, 300);
    expect(mergeProgress(pc, movil)).toEqual({ read: ["execution"], last: "gil", at: 90, changes: { execution: 100, objects: 300 } });
    expect(mergeProgress(movil, pc)).toEqual(mergeProgress(pc, movil));
  });

  it("los datos sin horas de cambio (de antes de sincronizar) se suman", () => {
    expect(mergeProgress({ read: ["a"], last: null }, { read: ["b"], last: null }).read).toEqual(["a", "b"]);
  });

  it("el progreso antiguo, por número, se traduce a claves y no lo desmarca una copia que nunca lo tocó", () => {
    const antiguo = toProgress({ read: [1, 2, 7], last: 2, at: 500 }, legacy, NOW);
    expect(antiguo).toEqual({ read: ["execution", "objects"], last: "objects", at: 500, changes: { execution: 500, objects: 500 } });
    const nube = setRead({ read: [], last: null }, "objects", false, 100);
    expect(mergeProgress(antiguo, nube).read).toEqual(["execution", "objects"]);
  });

  it("valida lo que llega de fuera y se queda con lo válido", () => {
    expect(toProgress({ read: ["a"], last: null, changes: { a: 5 } }, undefined, NOW)).toEqual({ read: ["a"], last: null, changes: { a: 5 } });
    expect(toProgress({ read: ["A!", 2, "b"], last: 9, changes: { b: 7, c: "ayer" } }, undefined, NOW)).toEqual({
      read: ["b"],
      last: null,
      changes: { b: 7 },
    });
    expect(toProgress("basura")).toEqual({ read: [], last: null });
  });

  it("recorta las horas de un reloj muy adelantado para que no gane siempre", () => {
    const futuro = toProgress({ read: ["a"], last: "a", at: NOW + 10 * DAY, changes: { a: NOW + 10 * DAY } }, undefined, NOW);
    expect(futuro.at).toBe(NOW + DAY);
    expect(futuro.changes).toEqual({ a: NOW + DAY });
  });
});

describe("apuntes", () => {
  it("las claves guardan capítulo y sección, con la introducción como sección vacía", () => {
    expect(parseNoteKey(noteKey("text-encoding", "utf-8"))).toEqual({ chapter: "text-encoding", section: "utf-8" });
    expect(parseNoteKey(noteKey("text-encoding", ""))).toEqual({ chapter: "text-encoding", section: "" });
    expect(parseNoteKey("X/y")).toBeNull();
    expect(parseNoteKey("4/y")).toBeNull();
  });

  it("al combinar gana el más reciente y los borrados viajan como texto vacío", () => {
    const local = { "a/x": { text: "mío", at: 10 }, "a/y": { text: "viejo", at: 10 } };
    const remote = { "a/x": { text: "otro", at: 5 }, "a/y": { text: "", at: 20 }, "b/": { text: "nuevo", at: 1 } };
    const merged = mergeNotes(local, remote);
    expect(merged).toEqual({ "a/x": { text: "mío", at: 10 }, "a/y": { text: "", at: 20 }, "b/": { text: "nuevo", at: 1 } });
    expect(visibleNotes(merged).map(([key]) => key)).toEqual(["a/x", "b/"]);
  });

  it("se queda con los válidos, traduce los números antiguos y recorta las horas futuras", () => {
    const raw = { "a/x": { text: "a", at: 1 }, "X/y": { text: "b", at: 1 }, "a/z": { text: 1, at: 1 }, "2/s": { text: "c", at: NOW + 5 * DAY } };
    expect(toNotes(raw, legacy, NOW)).toEqual({ "a/x": { text: "a", at: 1 }, "objects/s": { text: "c", at: NOW + DAY } });
    expect(toNotes(null)).toEqual({});
  });
});

describe("comparar datos", () => {
  it("no distingue el orden de las claves", () => {
    const a = { progress: { read: ["a"], last: "a", changes: { a: 5, b: 6 } }, notes: { "a/x": { text: "x", at: 1 } } };
    const b = { notes: { "a/x": { at: 1, text: "x" } }, progress: { changes: { b: 6, a: 5 }, last: "a", read: ["a"] } };
    expect(sameData(a, b)).toBe(true);
    expect(sameData(a, { ...a, progress: { ...a.progress, read: ["b"] } })).toBe(false);
  });
});

describe("datos antiguos mezclados con nuevos", () => {
  it("si un número antiguo y una clave caen en el mismo capítulo, gana lo más reciente", () => {
    const notes = toNotes({ "objects/s": { text: "nuevo", at: 50 }, "2/s": { text: "viejo", at: 10 } }, legacy, NOW);
    expect(notes).toEqual({ "objects/s": { text: "nuevo", at: 50 } });
    const progress = toProgress({ read: [], last: null, changes: { objects: 90, "2": 40 } }, legacy, NOW);
    expect(progress.changes).toEqual({ objects: 90 });
  });
});

describe("capítulos renombrados", () => {
  it("el progreso y los apuntes guardados con la clave antigua pasan a la nueva", () => {
    expect(toProgress({ read: ["objetos", "names"], last: "objetos" }, legacy, NOW)).toMatchObject({ read: ["names", "objects"], last: "objects" });
    expect(toNotes({ "objetos/s": { text: "a", at: 1 } }, legacy, NOW)).toEqual({ "objects/s": { text: "a", at: 1 } });
  });
});
