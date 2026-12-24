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

const idSchema = z.string().regex(/^[a-z0-9-]+$/, "solo minúsculas, números y guiones");

const areaSchema = z.object({
  id: idSchema,
  name: z.string().trim().min(1),
  description: z.string().default(""),
  series: z.array(z.object({ name: z.string().default(""), books: z.array(entrySchema).min(1) })).min(1),
});

// Las alas separan los grandes bloques de la portada (software, electrónica): sus áreas nunca se
// mezclan en la misma pared de muebles.
const librarySchema = z.object({
  wings: z.array(
    z.object({ id: idSchema, name: z.string().trim().min(1), description: z.string().default(""), areas: z.array(areaSchema).min(1) }),
  ),
});

export type LibraryLayout = z.infer<typeof librarySchema>;
type LayoutEntry = z.infer<typeof entrySchema>;
type LayoutArea = z.infer<typeof areaSchema>;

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

export interface Wing {
  id: string;
  name: string;
  description: string;
  areas: Area[];
}

export function allAreas(wings: Wing[]): Area[] {
  return wings.flatMap((wing) => wing.areas);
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
  const areas = layout.wings.flatMap((wing) => wing.areas);
  // Alas y áreas son anclas de la misma página: sus ids no pueden coincidir.
  const ids = [OTHER_BOOKS_AREA_ID, ...layout.wings.map((wing) => wing.id), ...areas.map((area) => area.id)];
  const repeated = findDuplicate(ids);
  if (repeated !== undefined) {
    throw new BuildError(file, `el id «${repeated}» está repetido entre alas y áreas`);
  }
  const cited = areas.flatMap((a) => a.series.flatMap((s) => s.books.flatMap((e) => ("book" in e ? [e.book] : []))));
  const bookId = findDuplicate(cited);
  if (bookId !== undefined) {
    throw new BuildError(file, `el libro «${bookId}» aparece más de una vez`);
  }
}

// Un libro nuevo que aún no está en library.json se ve igualmente, en un ala aparte.
function leftoverWing(books: Book[], placed: Set<string>): Wing[] {
  const leftovers = books.filter((book) => !placed.has(book.id));
  if (leftovers.length === 0) {
    return [];
  }
  const entries = leftovers.map((book): ShelfEntry => ({ kind: "book", book }));
  const area = { id: OTHER_BOOKS_AREA_ID, name: OTHER_BOOKS_AREA, description: "", series: [{ name: "", entries }] };
  return [{ id: `${OTHER_BOOKS_AREA_ID}-ala`, name: OTHER_BOOKS_AREA, description: "", areas: [area] }];
}

function resolveArea(file: string, area: LayoutArea, byId: Map<string, Book>): Area {
  return {
    id: area.id,
    name: area.name,
    description: area.description,
    series: area.series.map((series) => ({
      name: series.name,
      entries: series.books.map((entry) => resolveEntry(file, entry, byId)),
    })),
  };
}

export function buildShelves(file: string, layout: LibraryLayout, books: Book[]): Wing[] {
  checkUnique(file, layout);
  const byId = new Map(books.map((book) => [book.id, book]));
  const wings = layout.wings.map((wing) => ({
    id: wing.id,
    name: wing.name,
    description: wing.description,
    areas: wing.areas.map((area) => resolveArea(file, area, byId)),
  }));
  const entries = allAreas(wings).flatMap((a) => a.series.flatMap((s) => s.entries));
  const placed = new Set(entries.flatMap((e) => (e.kind === "book" ? [e.book.id] : [])));
  return [...wings, ...leftoverWing(books, placed)];
}

async function readLayout(file: string): Promise<LibraryLayout> {
  const raw = await readFile(file, "utf8").catch((error: unknown) => {
    if (error instanceof Error && "code" in error && error.code === "ENOENT") {
      return null;
    }
    throw new BuildError(file, "no se puede leer", { cause: error });
  });
  return raw === null ? { wings: [] } : parseLayout(file, raw);
}

export async function loadShelves(booksDir: string = BOOKS_DIR): Promise<Wing[]> {
  const file = path.join(booksDir, LIBRARY_FILE);
  const [layout, books] = await Promise.all([readLayout(file), loadBooks(booksDir)]);
  return buildShelves(file, layout, books);
}
