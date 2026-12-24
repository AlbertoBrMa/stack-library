import { describe, expect, it } from "vitest";
import { type Book, parseMeta } from "../src/lib/books";
import { OTHER_BOOKS_AREA } from "../src/lib/config";
import { allAreas, buildShelves, loadShelves, parseLayout } from "../src/lib/shelves";
import { REAL_BOOKS_TIMEOUT_MS } from "./timeouts";

function book(id: string): Book {
  return { id, meta: parseMeta("b.json", `{"title": "${id}"}`), chapters: [], parts: [], coverSvg: "", pages: 1 };
}

function layout(books: object[], id = "lenguajes", wingId = "software"): string {
  const areas = [{ id, name: "Lenguajes", series: [{ name: "Python", books }] }];
  return JSON.stringify({ wings: [{ id: wingId, name: "Software", areas }] });
}

describe("parseLayout", () => {
  it("falla con el archivo y el campo si una entrada no es libro ni previsto", () => {
    expect(() => parseLayout("books/library.json", layout([{ titulo: "x" }]))).toThrow(/^books\/library\.json: datos no válidos/);
  });

  it("exige ids de área en minúsculas y con guiones", () => {
    expect(() => parseLayout("l.json", layout([{ book: "python" }], "Mal Id"))).toThrow(/«wings\.0\.areas\.0\.id»/);
  });
});

describe("buildShelves", () => {
  it("mantiene el orden de áreas, series y libros, y resuelve los previstos", () => {
    const parsed = parseLayout("l.json", layout([{ book: "python" }, { planned: "FastAPI", summary: "ASGI" }]));
    const [area] = allAreas(buildShelves("l.json", parsed, [book("python")]));
    expect(area?.series[0]?.entries.map((e) => (e.kind === "book" ? e.book.id : e.title))).toEqual(["python", "FastAPI"]);
  });

  it("falla si cita un libro que no existe o lo repite", () => {
    expect(() => buildShelves("l.json", parseLayout("l.json", layout([{ book: "java" }])), [])).toThrow(/«java», que no existe/);
    const twice = parseLayout("l.json", layout([{ book: "python" }, { book: "python" }]));
    expect(() => buildShelves("l.json", twice, [book("python")])).toThrow(/más de una vez/);
  });

  it("no deja usar el id reservado del área «Otros libros»", () => {
    const parsed = parseLayout("l.json", layout([{ book: "python" }], "otros-libros"));
    expect(() => buildShelves("l.json", parsed, [book("python")])).toThrow(/«otros-libros» está repetido/);
  });

  it("no deja que un ala y un área compartan id, porque las dos son anclas de la portada", () => {
    const parsed = parseLayout("l.json", layout([{ book: "python" }], "software", "software"));
    expect(() => buildShelves("l.json", parsed, [book("python")])).toThrow(/«software» está repetido entre alas y áreas/);
  });

  it("pone los libros que no están en library.json en «Otros libros»", () => {
    const parsed = parseLayout("l.json", layout([{ book: "python" }]));
    const wings = buildShelves("l.json", parsed, [book("python"), book("go")]);
    expect(wings.map((w) => w.name)).toEqual(["Software", OTHER_BOOKS_AREA]);
    expect(allAreas(wings).map((a) => a.name)).toEqual(["Lenguajes", OTHER_BOOKS_AREA]);
  });
});

describe("loadShelves", () => {
  it("coloca el libro real en la serie Python", async () => {
    const wings = await loadShelves();
    const areas = allAreas(wings);
    const series = areas.flatMap((a) => a.series).find((s) => s.name === "Python");
    expect(series?.entries[0]).toMatchObject({ kind: "book", book: { id: "python" } });
    expect(areas.some((a) => a.name === OTHER_BOOKS_AREA)).toBe(false);
    // La electrónica va en su propia ala, separada del software.
    const wingOf = (bookId: string): string | undefined =>
      wings.find((w) => allAreas([w]).some((a) => a.series.some((s) => s.entries.some((e) => e.kind === "book" && e.book.id === bookId))))?.id;
    expect(wingOf("circuits")).toBe("electronica");
    expect(wingOf("python")).toBe("software");
  }, REAL_BOOKS_TIMEOUT_MS);
});
