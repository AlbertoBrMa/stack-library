import { describe, expect, it } from "vitest";
import { countEntries, describeCounts, describeProgress, libraryTotals, pickMostRecent, plural } from "../src/lib/library";

describe("describeProgress", () => {
  it("dice «Sin empezar» si no hay nada leído o el libro está vacío", () => {
    expect(describeProgress(0, 23)).toEqual({ percent: 0, label: "Sin empezar", state: "none" });
    expect(describeProgress(3, 0)).toEqual({ percent: 0, label: "Sin empezar", state: "none" });
  });

  it("calcula el porcentaje redondeado y el texto intermedio", () => {
    expect(describeProgress(5, 23)).toEqual({ percent: 22, label: "5 de 23 capítulos leídos", state: "started" });
  });

  it("dice «Terminado» al completar y no pasa del total", () => {
    expect(describeProgress(23, 23)).toEqual({ percent: 100, label: "Terminado", state: "done" });
    expect(describeProgress(30, 23)).toEqual({ percent: 100, label: "Terminado", state: "done" });
  });
});

describe("libraryTotals y plural", () => {
  it("suma capítulos y páginas de todos los libros", () => {
    const books = [
      { chapters: [1, 2], pages: 10 },
      { chapters: [1], pages: 5 },
    ];
    expect(libraryTotals(books, 4)).toEqual({ books: 2, planned: 4, chapters: 3, pages: 15 });
  });

  it("usa el singular solo con 1", () => {
    expect(plural(1, "libro", "libros")).toBe("1 libro");
    expect(plural(0, "libro", "libros")).toBe("0 libros");
  });
});

describe("pickMostRecent", () => {
  const pick = (marks: { last: string | null; at?: number }[]): number | undefined =>
    pickMostRecent(marks.map((mark, i) => ({ i, mark })), (item) => item.mark)?.i;

  it("elige el de fecha más reciente", () => {
    expect(pick([{ last: "c1", at: 10 }, { last: "c2", at: 30 }, { last: "c3", at: 20 }])).toBe(1);
  });

  it("ignora el progreso antiguo sin fecha, sin capítulo o con fecha no válida", () => {
    expect(pick([{ last: "c1" }, { last: null, at: 50 }, { last: "c2", at: Number.NaN }, { last: "c3", at: 5 }])).toBe(3);
    expect(pick([{ last: "c1" }])).toBeUndefined();
  });

  it("en empate se queda con el primero", () => {
    expect(pick([{ last: "c1", at: 7 }, { last: "c2", at: 7 }])).toBe(0);
  });
});

describe("countEntries", () => {
  it("cuenta publicados y previstos de todas las series", () => {
    const series = [{ entries: [{ kind: "book" as const }, { kind: "planned" as const }] }, { entries: [{ kind: "book" as const }] }];
    expect(countEntries(series)).toEqual({ books: 2, planned: 1 });
    expect(countEntries([])).toEqual({ books: 0, planned: 0 });
  });

  it("describe publicados y previstos, sin previstos si no hay", () => {
    const book = { kind: "book" as const };
    const planned = { kind: "planned" as const };
    expect(describeCounts([{ entries: [book, planned, planned] }])).toBe("1 libro · 2 previstos");
    expect(describeCounts([{ entries: [book, book] }])).toBe("2 libros");
    expect(describeCounts([{ entries: [planned] }])).toBe("0 libros · 1 previsto");
  });
});
