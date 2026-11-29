import { describe, expect, it } from "vitest";
import { describeProgress, libraryTotals, plural } from "../src/lib/library";

describe("describeProgress", () => {
  it("dice «Sin empezar» si no hay nada leído o el libro está vacío", () => {
    expect(describeProgress(0, 23)).toEqual({ percent: 0, label: "Sin empezar" });
    expect(describeProgress(3, 0)).toEqual({ percent: 0, label: "Sin empezar" });
  });

  it("calcula el porcentaje redondeado y el texto intermedio", () => {
    expect(describeProgress(5, 23)).toEqual({ percent: 22, label: "5 de 23 capítulos leídos" });
  });

  it("dice «Terminado» al completar y no pasa del total", () => {
    expect(describeProgress(23, 23)).toEqual({ percent: 100, label: "Terminado" });
    expect(describeProgress(30, 23)).toEqual({ percent: 100, label: "Terminado" });
  });
});

describe("libraryTotals y plural", () => {
  it("suma capítulos y páginas de todos los libros", () => {
    const books = [
      { chapters: [1, 2], pages: 10 },
      { chapters: [1], pages: 5 },
    ];
    expect(libraryTotals(books)).toEqual({ books: 2, chapters: 3, pages: 15 });
  });

  it("usa el singular solo con 1", () => {
    expect(plural(1, "libro", "libros")).toBe("1 libro");
    expect(plural(0, "libro", "libros")).toBe("0 libros");
  });
});
