import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { type BookMeta, checkRenamed, type Chapter, parseMeta } from "../src/lib/books";
import { BuildError } from "../src/lib/errors";
import { currentKeys, mergeKeys } from "../tools/update_chapter_keys.ts";

// Las claves de capítulo identifican el progreso y los apuntes que guardan los lectores. Si una
// clave publicada desaparece (se renombra el fichero, o se borra el capítulo) sin declararlo en
// `renamed` de book.json, esos datos se quedan huérfanos sin que nadie se entere: este test lo evita.
const FIXTURE = join("tests", "fixtures", "chapter-keys.json");
const published = JSON.parse(readFileSync(FIXTURE, "utf8")) as Record<string, string[]>;
const current = currentKeys();

function renamedOf(bookId: string): Record<string, string | null> {
  const file = join("books", bookId, "book.json");
  return parseMeta(file, readFileSync(file, "utf8")).renamed;
}

describe("claves de capítulo publicadas", () => {
  it("ninguna desaparece sin declararla en `renamed` de book.json", () => {
    const lost = Object.entries(published).flatMap(([bookId, keys]) => {
      const now = new Set(current[bookId] ?? []);
      const renamed = bookId in current ? renamedOf(bookId) : {};
      return keys.filter((key) => !now.has(key) && !(key in renamed)).map((key) => `${bookId}: ${key}`);
    });
    expect(
      lost,
      'Capítulos publicados que han cambiado de nombre o se han borrado. Decláralos en "renamed" de su book.json ' +
        '("clave-antigua": "clave-nueva", o null si se borró) y ejecuta npm run keys',
    ).toEqual([]);
  });

  it("la lista de claves publicadas incluye las actuales", () => {
    expect(mergeKeys(published, current), "Hay capítulos nuevos: ejecuta npm run keys y añade el cambio al commit").toEqual(published);
  });

  it("al actualizar la lista se añaden claves y nunca se quitan", () => {
    expect(mergeKeys({ a: ["x", "y"] }, { a: ["y", "z"], b: ["w"] })).toEqual({ a: ["x", "y", "z"], b: ["w"] });
  });
});

describe("renamed en book.json", () => {
  const chapters = [{ key: "objects" }, { key: "names" }] as Chapter[];
  const meta = (renamed: Record<string, string | null>): BookMeta => ({ ...parseMeta("b.json", '{"title": "T"}'), renamed });

  it("admite renombrados hacia capítulos que existen y capítulos borrados", () => {
    expect(() => {
      checkRenamed("b.json", meta({ "old-objects": "objects", gone: null }), chapters);
    }).not.toThrow();
  });

  it("rechaza renombrar un capítulo que sigue existiendo o hacia uno que no existe", () => {
    expect(() => {
      checkRenamed("b.json", meta({ objects: "names" }), chapters);
    }).toThrow(BuildError);
    expect(() => {
      checkRenamed("b.json", meta({ "old-objects": "nada" }), chapters);
    }).toThrow("no es ningún capítulo");
  });
});
