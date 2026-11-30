import { describe, expect, it } from "vitest";
import { type Chapter, groupParts, loadBooks, parseMeta } from "../src/lib/books";
import { DEFAULT_COLOR, OTHER_CHAPTERS_PART } from "../src/lib/config";
import { BuildError } from "../src/lib/errors";
import { chapterSlug, countWords, slugify, uniqueSlug } from "../src/lib/text";
import { REAL_BOOKS_TIMEOUT_MS } from "./timeouts";

function chapter(number: number): Chapter {
  return { number, key: `c${String(number)}`, slug: chapterSlug(number), title: `C${String(number)}`, html: "", sections: [], introText: "", words: 0 };
}

describe("parseMeta", () => {
  it("aplica los valores por defecto", () => {
    const meta = parseMeta("book.json", '{"title": "Libro"}');
    expect(meta).toMatchObject({ title: "Libro", color: DEFAULT_COLOR, parts: [], subtitle: "", outputMark: "# =>" });
    expect(meta.errorMark).toBeUndefined();
    expect(parseMeta("book.json", '{"title": "L", "errorMark": "// error:"}').errorMark).toBe("// error:");
  });

  it("falla con el archivo y el motivo si el JSON está mal formado", () => {
    expect(() => parseMeta("books/x/book.json", "{")).toThrow(/^books\/x\/book\.json: JSON mal formado/);
  });

  it("falla si falta el título o el color no es #rrggbb", () => {
    expect(() => parseMeta("b.json", "{}")).toThrow(BuildError);
    expect(() => parseMeta("b.json", '{"title": "x", "color": "red"}')).toThrow(/«color»/);
  });
});

describe("groupParts", () => {
  it("agrupa los capítulos sin parte en «Otros capítulos»", () => {
    const meta = parseMeta("b.json", '{"title": "x", "parts": [{"name": "I", "chapters": [1]}]}');
    const parts = groupParts("b.json", meta, [chapter(1), chapter(2)]);
    expect(parts.map((p) => [p.name, p.chapters.map((c) => c.number)])).toEqual([
      ["I", [1]],
      [OTHER_CHAPTERS_PART, [2]],
    ]);
  });

  it("falla si una parte cita un capítulo que no existe", () => {
    const meta = parseMeta("b.json", '{"title": "x", "parts": [{"name": "I", "chapters": [9]}]}');
    expect(() => groupParts("b.json", meta, [chapter(1)])).toThrow(/no existen: 9/);
  });
});

describe("text", () => {
  it("genera slugs estables y únicos", () => {
    expect(slugify("Ámbitos y «closures»")).toBe("ambitos-y-closures");
    expect(slugify("¿?")).toBe("seccion");
    const used = new Set<string>();
    expect([uniqueSlug("a", used), uniqueSlug("a", used)]).toEqual(["a", "a-2"]);
  });

  it("cuenta palabras con tildes", () => {
    expect(countWords("Qué tal, señor_x 42")).toBe(4);
  });
});

describe("loadBooks", () => {
  it("carga el libro real ordenado por capítulos y con sus partes", async () => {
    const [book] = await loadBooks();
    expect(book?.id).toBe("python");
    expect(book?.chapters.map((c) => c.number)).toEqual(Array.from({ length: 23 }, (_, i) => i + 1));
    expect(book?.parts).toHaveLength(5);
    expect(book?.coverSvg.startsWith("<svg")).toBe(true);
  }, REAL_BOOKS_TIMEOUT_MS);
});
