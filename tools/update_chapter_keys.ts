// Actualiza tests/fixtures/chapter-keys.json: todas las claves de capítulo que se han publicado
// alguna vez en cada libro. Solo añade, nunca quita: tests/chapter-keys.test.ts comprueba que cada
// una sigue existiendo o está declarada en `renamed` de su book.json (si no, los datos que los
// lectores guardaron con ella se quedarían huérfanos).
//
// Uso: npm run keys (después de añadir capítulos o de declarar un renombrado).
import { existsSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const BOOKS_DIR = "books";
const OUTPUT = join("tests", "fixtures", "chapter-keys.json");
const CHAPTER_FILE = /^\d+-(.+)\.md$/;

export function currentKeys(booksDir: string = BOOKS_DIR): Record<string, string[]> {
  const books = readdirSync(booksDir).filter((id) => existsSync(join(booksDir, id, "book.json"))).sort();
  return Object.fromEntries(
    books.map((id) => {
      const files = readdirSync(join(booksDir, id, "chapters"));
      const keys = files.flatMap((name) => CHAPTER_FILE.exec(name)?.[1] ?? []).sort();
      return [id, keys];
    }),
  );
}

/** Las claves publicadas hasta ahora más las actuales, sin duplicados y en orden. */
export function mergeKeys(published: Record<string, string[]>, current: Record<string, string[]>): Record<string, string[]> {
  const books = [...new Set([...Object.keys(published), ...Object.keys(current)])].sort();
  return Object.fromEntries(books.map((id) => [id, [...new Set([...(published[id] ?? []), ...(current[id] ?? [])])].sort()]));
}

if (process.argv[1]?.endsWith("update_chapter_keys.ts")) {
  const published = existsSync(OUTPUT) ? (JSON.parse(readFileSync(OUTPUT, "utf8")) as Record<string, string[]>) : {};
  writeFileSync(OUTPUT, `${JSON.stringify(mergeKeys(published, currentKeys()), null, 2)}\n`);
  process.stdout.write(`Escrito ${OUTPUT}\n`);
}
