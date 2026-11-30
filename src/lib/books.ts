import { readdir, readFile } from "node:fs/promises";
import path from "node:path";
import { z } from "zod";
import {
  BOOK_META_FILE,
  BOOKS_DIR,
  CHAPTERS_DIR,
  COVER_FILE,
  DEFAULT_COLOR,
  DEFAULT_ORDER,
  OTHER_CHAPTERS_PART,
  WORDS_PER_A4_PAGE,
} from "./config";
import { BuildError } from "./errors";
import { isChapterKey } from "./userdata";
import { renderChapter } from "./markdown/render";
import type { SectionInfo } from "./markdown/sections";
import { chapterSlug, countWords } from "./text";

const bookMetaSchema = z.object({
  title: z.string().trim().min(1),
  subtitle: z.string().default(""),
  topic: z.string().default(""),
  note: z.string().default(""),
  color: z.string().regex(/^#[0-9a-fA-F]{6}$/, "tiene que tener la forma #rrggbb").default(DEFAULT_COLOR),
  order: z.number().int().default(DEFAULT_ORDER),
  // Comentario con el que los ejemplos anotan su salida esperada (# => en Python, // => en JavaScript).
  outputMark: z.string().trim().min(1).default("# =>"),
  // Comentario con el que los ejemplos anotan un error del compilador esperado (// error: en TypeScript).
  errorMark: z.string().trim().min(1).optional(),
  parts: z.array(z.object({ name: z.string().min(1), chapters: z.array(z.number().int()) })).default([]),
  // Capítulos renombrados (clave antigua → clave actual) o eliminados (→ null): los datos que los
  // lectores guardaron con el nombre antiguo se trasladan al nuevo. Ver tests/chapter-keys.test.ts.
  renamed: z.record(z.string(), z.string().nullable()).default({}),
});

export type BookMeta = z.infer<typeof bookMetaSchema>;

export interface Chapter {
  number: number;
  /** Nombre del fichero sin el número (`02-objects.md` → `objects`): identifica el capítulo al
   * guardar el progreso y los apuntes, y no cambia al renumerar. */
  key: string;
  slug: string;
  title: string;
  html: string;
  sections: SectionInfo[];
  introText: string;
  words: number;
}

export interface Part {
  name: string;
  chapters: Chapter[];
}

export interface Book {
  id: string;
  meta: BookMeta;
  chapters: Chapter[];
  parts: Part[];
  coverSvg: string;
  pages: number;
}

const CHAPTER_NUMBER = /^(\d+)-(.*)\.md$/;
const XML_DECLARATION = /^\s*<\?xml[^>]*\?>\s*/;

async function readText(file: string): Promise<string> {
  try {
    return await readFile(file, "utf8");
  } catch (error) {
    throw new BuildError(file, "no se puede leer", { cause: error });
  }
}

export function parseMeta(file: string, raw: string): BookMeta {
  let data: unknown;
  try {
    data = JSON.parse(raw);
  } catch (error) {
    throw new BuildError(file, `JSON mal formado (${String(error)})`, { cause: error });
  }
  const result = bookMetaSchema.safeParse(data);
  if (!result.success) {
    const issues = result.error.issues.map((i) => `«${i.path.join(".")}» ${i.message}`);
    throw new BuildError(file, `datos no válidos: ${issues.join("; ")}`);
  }
  return result.data;
}

async function loadChapter(file: string, chapterNumber: number, key: string): Promise<Chapter> {
  const rendered = await renderChapter(file, await readText(file));
  return {
    number: chapterNumber,
    key,
    slug: chapterSlug(chapterNumber),
    title: rendered.title,
    html: rendered.html,
    sections: rendered.sections,
    introText: rendered.introText,
    words: countWords(rendered.title) + countWords(rendered.body),
  };
}

async function loadChapters(dir: string): Promise<Chapter[]> {
  const names = (await readdir(dir).catch((error: unknown) => {
    throw new BuildError(dir, "no se puede leer la carpeta de capítulos", { cause: error });
  })).filter((name) => name.endsWith(".md"));
  const numbered = names.map((name) => {
    const match = CHAPTER_NUMBER.exec(name);
    if (!match) {
      throw new BuildError(path.join(dir, name), "el nombre debe empezar por el número (01-nombre.md)");
    }
    const key = match[2] ?? "";
    if (!isChapterKey(key)) {
      throw new BuildError(path.join(dir, name), "tras el número, el nombre solo puede tener minúsculas, números y guiones");
    }
    return { file: path.join(dir, name), number: Number(match[1]), key };
  });
  numbered.sort((a, b) => a.number - b.number);
  const repeated = numbered.find((item, i) => numbered[i - 1]?.number === item.number);
  if (repeated) {
    throw new BuildError(repeated.file, `el número ${repeated.number} está repetido`);
  }
  const sameKey = numbered.find((item, i) => numbered.findIndex((other) => other.key === item.key) !== i);
  if (sameKey) {
    throw new BuildError(sameKey.file, `otro capítulo ya se llama «${sameKey.key}» (sin contar el número)`);
  }
  if (numbered.length === 0) {
    throw new BuildError(dir, "no hay capítulos (*.md)");
  }
  return Promise.all(numbered.map(({ file, number, key }) => loadChapter(file, number, key)));
}

export function groupParts(file: string, meta: BookMeta, chapters: Chapter[]): Part[] {
  const byNumber = new Map(chapters.map((chapter) => [chapter.number, chapter]));
  const parts = meta.parts.map(({ name, chapters: numbers }) => {
    const missing = numbers.filter((n) => !byNumber.has(n));
    if (missing.length > 0) {
      throw new BuildError(file, `la parte «${name}» cita capítulos que no existen: ${missing.join(", ")}`);
    }
    return { name, chapters: numbers.flatMap((n) => byNumber.get(n) ?? []) };
  });
  const placed = new Set(meta.parts.flatMap((part) => part.chapters));
  const leftovers = chapters.filter((chapter) => !placed.has(chapter.number));
  return leftovers.length > 0 ? [...parts, { name: OTHER_CHAPTERS_PART, chapters: leftovers }] : parts;
}

async function readCover(file: string): Promise<string> {
  const content = await readFile(file, "utf8").catch((error: unknown) => {
    if (error instanceof Error && "code" in error && error.code === "ENOENT") {
      return "";
    }
    throw new BuildError(file, "no se puede leer la portada", { cause: error });
  });
  return content.replace(XML_DECLARATION, "").trim();
}

// El id es la URL, la clave del progreso guardado y el documento de la nube: firestore.rules solo
// admite este formato.
const BOOK_ID = /^[a-z0-9-]{1,64}$/;

// Un renombrado tiene que salir de una clave que ya no existe y llevar a una que sí.
export function checkRenamed(file: string, meta: BookMeta, chapters: Chapter[]): void {
  const keys = new Set(chapters.map((chapter) => chapter.key));
  for (const [from, to] of Object.entries(meta.renamed)) {
    if (!isChapterKey(from) || keys.has(from)) {
      throw new BuildError(file, `«renamed»: «${from}» no es la clave de un capítulo que ya no existe`);
    }
    if (to !== null && !keys.has(to)) {
      throw new BuildError(file, `«renamed»: «${from}» lleva a «${to}», que no es ningún capítulo del libro`);
    }
  }
}

export async function loadBook(dir: string): Promise<Book> {
  if (!BOOK_ID.test(path.basename(dir))) {
    throw new BuildError(dir, "el nombre de la carpeta del libro solo puede tener minúsculas, números y guiones");
  }
  const metaFile = path.join(dir, BOOK_META_FILE);
  const meta = parseMeta(metaFile, await readText(metaFile));
  const chapters = await loadChapters(path.join(dir, CHAPTERS_DIR));
  checkRenamed(metaFile, meta, chapters);
  const words = chapters.reduce((total, chapter) => total + chapter.words, 0);
  return {
    id: path.basename(dir),
    meta,
    chapters,
    parts: groupParts(metaFile, meta, chapters),
    coverSvg: await readCover(path.join(dir, COVER_FILE)),
    pages: Math.max(1, Math.round(words / WORDS_PER_A4_PAGE)),
  };
}

async function findBookDirs(booksDir: string): Promise<string[]> {
  const entries = await readdir(booksDir, { withFileTypes: true }).catch((error: unknown) => {
    throw new BuildError(booksDir, "no existe la carpeta de libros", { cause: error });
  });
  const dirs = entries.filter((e) => e.isDirectory()).map((e) => path.join(booksDir, e.name));
  const withMeta = await Promise.all(
    dirs.map(async (dir) => (await readdir(dir)).includes(BOOK_META_FILE) ? dir : null),
  );
  return withMeta.filter((dir): dir is string => dir !== null);
}

async function readBooks(booksDir: string): Promise<Book[]> {
  const books = await Promise.all((await findBookDirs(booksDir)).map(loadBook));
  return books.sort((a, b) => a.meta.order - b.meta.order || a.meta.title.localeCompare(b.meta.title));
}

const cache = new Map<string, Promise<Book[]>>();

// En `astro dev` se relee siempre para ver los cambios de books/; en el build se lee una sola vez.
export function loadBooks(booksDir: string = BOOKS_DIR): Promise<Book[]> {
  if (!import.meta.env.PROD) {
    return readBooks(booksDir);
  }
  let books = cache.get(booksDir);
  if (!books) {
    books = readBooks(booksDir);
    cache.set(booksDir, books);
    books.catch(() => cache.delete(booksDir));
  }
  return books;
}
