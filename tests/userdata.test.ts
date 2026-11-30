import { describe, expect, it } from "vitest";
import {
  mergeNotes,
  mergeProgress,
  noteKey,
  parseNoteKey,
  sameData,
  type Progress,
  setRead,
  toNotes,
  toProgress,
  visibleNotes,
} from "../src/lib/userdata";

describe("progreso", () => {
  it("marca y desmarca apuntando cuándo, sin tocar el original", () => {
    const start: Progress = { read: [3], last: 3 };
    const marked = setRead(start, 1, true, 100);
    expect(marked).toEqual({ read: [1, 3], last: 3, changes: { "1": 100 } });
    expect(setRead(marked, 3, false, 200)).toMatchObject({ read: [1], changes: { "1": 100, "3": 200 } });
    expect(start.read).toEqual([3]);
  });

  it("al combinar gana el cambio más reciente de cada capítulo, también al desmarcar", () => {
    const pc = setRead(setRead({ read: [], last: 2, at: 50 }, 1, true, 100), 2, true, 100);
    const movil = setRead({ read: [1, 2], last: 5, at: 90, changes: { "1": 100, "2": 100 } }, 2, false, 300);
    expect(mergeProgress(pc, movil)).toEqual({ read: [1], last: 5, at: 90, changes: { "1": 100, "2": 300 } });
    expect(mergeProgress(movil, pc)).toEqual(mergeProgress(pc, movil));
  });

  it("los datos sin horas de cambio (de antes de sincronizar) se suman", () => {
    expect(mergeProgress({ read: [1], last: null }, { read: [2], last: null }).read).toEqual([1, 2]);
  });

  it("el progreso antiguo, sin horas de cambio, no lo desmarca una copia que nunca lo tocó", () => {
    const antiguo = toProgress({ read: [1, 2], last: 2, at: 500 });
    expect(antiguo.changes).toEqual({ "1": 500, "2": 500 });
    const nube = setRead({ read: [], last: null }, 2, false, 100);
    expect(mergeProgress(antiguo, nube).read).toEqual([1, 2]);
  });

  it("valida lo que llega de fuera", () => {
    expect(toProgress({ read: [1], last: null, changes: { "1": 5 } })).toEqual({ read: [1], last: null, changes: { "1": 5 } });
    // Se queda con lo válido en lugar de tirarlo todo.
    expect(toProgress({ read: ["1", 2], last: "x", changes: { "2": 7, "3": "ayer" } })).toEqual({ read: [2], last: null, changes: { "2": 7 } });
    expect(toProgress("basura")).toEqual({ read: [], last: null });
  });
});

describe("apuntes", () => {
  it("las claves guardan capítulo y sección, con la introducción como sección vacía", () => {
    expect(parseNoteKey(noteKey(4, "utf-8-byte-a-byte"))).toEqual({ chapter: 4, section: "utf-8-byte-a-byte" });
    expect(parseNoteKey(noteKey(4, ""))).toEqual({ chapter: 4, section: "" });
    expect(parseNoteKey("x/y")).toBeNull();
  });

  it("al combinar gana el más reciente y los borrados viajan como texto vacío", () => {
    const local = { "1/a": { text: "mío", at: 10 }, "1/b": { text: "viejo", at: 10 } };
    const remote = { "1/a": { text: "otro", at: 5 }, "1/b": { text: "", at: 20 }, "2/": { text: "nuevo", at: 1 } };
    const merged = mergeNotes(local, remote);
    expect(merged).toEqual({ "1/a": { text: "mío", at: 10 }, "1/b": { text: "", at: 20 }, "2/": { text: "nuevo", at: 1 } });
    expect(visibleNotes(merged).map(([key]) => key)).toEqual(["1/a", "2/"]);
  });

  it("valida lo que llega de fuera", () => {
    expect(toNotes({ "3/x": { text: "a", at: 1 }, x: { text: "b", at: 1 }, "4/y": { text: 1, at: 1 } })).toEqual({ "3/x": { text: "a", at: 1 } });
    expect(toNotes(null)).toEqual({});
  });
});

describe("comparar datos", () => {
  it("no distingue el orden de las claves", () => {
    const a = { progress: { read: [1], last: 1, changes: { "1": 5, "2": 6 } }, notes: { "1/a": { text: "x", at: 1 } } };
    const b = { notes: { "1/a": { at: 1, text: "x" } }, progress: { changes: { "2": 6, "1": 5 }, last: 1, read: [1] } };
    expect(sameData(a, b)).toBe(true);
    expect(sameData(a, { ...a, progress: { ...a.progress, read: [2] } })).toBe(false);
  });
});
