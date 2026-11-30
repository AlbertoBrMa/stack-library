import { describe, expect, it, vi } from "vitest";
import {
  type BookIndex,
  cachedLoader,
  countHits,
  hitTitle,
  hitUrl,
  isEntryList,
  type LibraryBook,
  librarySearchHref,
  parseLibraryBooks,
  QUERY_PARAM,
  search,
  type SearchEntry,
  searchLibrary,
} from "../src/lib/search";
import { summarize } from "../src/scripts/library-search";

function entry(chapter: number, text: string, section = "sec"): SearchEntry {
  const chapterSlug = `cap-${String(chapter).padStart(2, "0")}`;
  return { chapter, chapterSlug, chapterTitle: `Capítulo ${String(chapter)}`, section, sectionTitle: "Sección", text };
}

function book(id: string): LibraryBook {
  return { id, title: `Libro ${id}`, color: "#123456", bookUrl: `/${id}/`, searchUrl: `/${id}/search.json` };
}

function index(id: string, count: number, text = "la recolección de basura"): BookIndex {
  return { book: book(id), entries: Array.from({ length: count }, (_, i) => entry(i + 1, text)) };
}

describe("search con límite", () => {
  it("respeta el límite pedido", () => {
    expect(search(index("a", 10).entries, "basura", 3)).toHaveLength(3);
  });
});

describe("searchLibrary", () => {
  it("agrupa por libro en el orden recibido, sin tildes ni mayúsculas, y omite libros sin coincidencias", () => {
    const groups = searchLibrary([index("a", 2), index("b", 1, "nada que ver"), index("c", 1)], "RECOLECCION");
    expect(groups.map((group) => group.book.id)).toEqual(["a", "c"]);
    expect(groups[0]?.hits[0]?.match).toBe("recolección");
  });

  it("limita los resultados por libro y marca si hay más", () => {
    const [group] = searchLibrary([index("a", 8)], "basura", 5, 40);
    expect(group?.hits).toHaveLength(5);
    expect(group?.more).toBe(true);
    const [exact] = searchLibrary([index("a", 5)], "basura", 5, 40);
    expect(exact?.more).toBe(false);
  });

  it("limita el total y deja fuera los libros que ya no caben", () => {
    const groups = searchLibrary([index("a", 5), index("b", 5), index("c", 5)], "basura", 4, 6);
    expect(groups.map((group) => group.hits.length)).toEqual([4, 2]);
    expect(countHits(groups)).toBe(6);
  });

  it("no busca con consultas demasiado cortas", () => {
    expect(searchLibrary([index("a", 3)], " b ")).toEqual([]);
  });
});

describe("summarize", () => {
  it("describe los resultados y avisa al llegar al máximo", () => {
    expect(summarize([], "xyz")).toBe("Sin resultados para «xyz».");
    expect(summarize(searchLibrary([index("a", 1), index("b", 2)], "basura"), "basura")).toBe("3 resultados en 2 libros.");
    const full = searchLibrary([index("a", 50)], "basura", 50, 40);
    expect(summarize(full, "basura")).toContain("solo se muestran los primeros");
  });
});

describe("parseLibraryBooks", () => {
  it("acepta la lista generada en el build", () => {
    expect(parseLibraryBooks(JSON.stringify([book("python")]))).toEqual([book("python")]);
    expect(parseLibraryBooks(undefined)).toEqual([]);
  });

  it("rechaza datos mal formados", () => {
    expect(() => parseLibraryBooks("{")).toThrow();
    expect(() => parseLibraryBooks(JSON.stringify([{ id: "python" }]))).toThrow(/no válida/);
  });
});

describe("isEntryList", () => {
  it("valida la forma del índice de un libro", () => {
    expect(isEntryList([entry(1, "texto")])).toBe(true);
    expect(isEntryList([{ chapter: "1" }])).toBe(false);
    expect(isEntryList({})).toBe(false);
  });
});

describe("cachedLoader", () => {
  it("reutiliza la descarga y la repite si falla", async () => {
    const load = vi.fn<() => Promise<number>>().mockRejectedValueOnce(new Error("red")).mockResolvedValue(7);
    const cached = cachedLoader(load);
    await expect(cached()).rejects.toThrow("red");
    await expect(cached()).resolves.toBe(7);
    await expect(cached()).resolves.toBe(7);
    expect(load).toHaveBeenCalledTimes(2);
  });
});

describe("enlaces", () => {
  it("construye la URL y el título de un resultado", () => {
    expect(hitUrl("/python/", entry(2, "x", "is-frente-a"))).toBe("/python/cap-02/#is-frente-a");
    expect(hitUrl("/python/", entry(2, "x", ""))).toBe("/python/cap-02/");
    expect(hitTitle(entry(2, "x"))).toBe("2. Capítulo 2 · Sección");
  });

  it("lleva la consulta codificada a la portada con el ancla del buscador", () => {
    const href = librarySearchHref("/repo/", "a & b «c»", "buscar");
    expect(href.startsWith("/repo/?")).toBe(true);
    expect(href.endsWith("#buscar")).toBe(true);
    const params = new URLSearchParams(href.slice(href.indexOf("?") + 1, href.indexOf("#")));
    expect(params.get(QUERY_PARAM)).toBe("a & b «c»");
  });
});
