import { readFile } from "node:fs/promises";
import path from "node:path";
import { z } from "zod";
import { type Book, loadBooks } from "./books";
import { BOOKS_DIR, LIBRARY_FILE, OTHER_BOOKS_AREA, OTHER_BOOKS_AREA_ID } from "./config";
import { BuildError } from "./errors";

const entrySchema = z.union([
  z.object({ book: z.string().min(1) }).strict(),
  z.object({ planned: z.string().trim().min(1), summary: z.string().default("") }).strict(),
]);

const librarySchema = z.object({
  areas: z.array(
    z.object({
      id: z.string().regex(/^[a-z0-9-]+$/, "solo minúsculas, números y guiones"),
      name: z.string().trim().min(1),
      description: z.string().default(""),
      series: z.array(z.object({ name: z.string().default(""), books: z.array(entrySchema).min(1) })).min(1),
    }),
  ),
});

export type LibraryLayout = z.infer<typeof librarySchema>;
type LayoutEntry = z.infer<typeof entrySchema>;

export type ShelfEntry = { kind: "book"; book: Book } | { kind: "planned"; title: string; summary: string };

export interface Series {
  name: string;
  entries: ShelfEntry[];
}

export interface Area {
  id: string;
  name: string;
  description: string;
  series: Series[];
}

export function parseLayout(file: string, raw: string): LibraryLayout {
  let data: unknown;
  try {
    data = JSON.parse(raw);
  } catch (error) {
    throw new BuildError(file, `JSON mal formado (${String(error)})`, { cause: error });
  }
  const result = librarySchema.safeParse(data);
  if (!result.success) {
    const issues = result.error.issues.map((i) => `«${i.path.join(".")}» ${i.message}`);
    throw new BuildError(file, `datos no válidos: ${issues.join("; ")}`);
  }
  return result.data;
}

function findDuplicate(values: string[]): string | undefined {
  return values.find((value, i) => values.indexOf(value) !== i);
}

function resolveEntry(file: string, entry: LayoutEntry, byId: Map<string, Book>): ShelfEntry {
  if ("planned" in entry) {
    return { kind: "planned", title: entry.planned, summary: entry.summary };
  }
  const book = byId.get(entry.book);
  if (!book) {
    throw new BuildError(file, `cita el libro «${entry.book}», que no existe en books/`);
  }
  return { kind: "book", book };
}

function checkUnique(file: string, layout: LibraryLayout): void {
  const areaId = findDuplicate([OTHER_BOOKS_AREA_ID, ...layout.areas.map((area) => area.id)]);
  if (areaId !== undefined) {
    throw new BuildError(file, `el área «${areaId}» está repetida`);
  }
  const cited = layout.areas.flatMap((a) => a.series.flatMap((s) => s.books.flatMap((e) => ("book" in e ? [e.book] : []))));
  const bookId = findDuplicate(cited);
  if (bookId !== undefined) {
    throw new BuildError(file, `el libro «${bookId}» aparece más de una vez`);
  }
}

// Un libro nuevo que aún no está en library.json se ve igualmente, en un área aparte.
function leftoverArea(books: Book[], placed: Set<string>): Area[] {
  const leftovers = books.filter((book) => !placed.has(book.id));
  if (leftovers.length === 0) {
    return [];
  }
  const entries = leftovers.map((book): ShelfEntry => ({ kind: "book", book }));
  return [{ id: OTHER_BOOKS_AREA_ID, name: OTHER_BOOKS_AREA, description: "", series: [{ name: "", entries }] }];
}

export function buildShelves(file: string, layout: LibraryLayout, books: Book[]): Area[] {
  checkUnique(file, layout);
  const byId = new Map(books.map((book) => [book.id, book]));
  const areas = layout.areas.map((area) => ({
    id: area.id,
    name: area.name,
    description: area.description,
    series: area.series.map((series) => ({
      name: series.name,
      entries: series.books.map((entry) => resolveEntry(file, entry, byId)),
    })),
  }));
  const placed = new Set(areas.flatMap((a) => a.series.flatMap((s) => s.entries.flatMap((e) => (e.kind === "book" ? [e.book.id] : [])))));
  return [...areas, ...leftoverArea(books, placed)];
}

async function readLayout(file: string): Promise<LibraryLayout> {
  const raw = await readFile(file, "utf8").catch((error: unknown) => {
    if (error instanceof Error && "code" in error && error.code === "ENOENT") {
      return null;
    }
    throw new BuildError(file, "no se puede leer", { cause: error });
  });
  return raw === null ? { areas: [] } : parseLayout(file, raw);
}

export async function loadShelves(booksDir: string = BOOKS_DIR): Promise<Area[]> {
  const file = path.join(booksDir, LIBRARY_FILE);
  const [layout, books] = await Promise.all([readLayout(file), loadBooks(booksDir)]);
  return buildShelves(file, layout, books);
}
