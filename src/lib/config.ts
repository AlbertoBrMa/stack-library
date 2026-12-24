import path from "node:path";
import type { BundledLanguage } from "shiki";

export const BOOKS_DIR = path.resolve(process.cwd(), "books");
export const BOOK_META_FILE = "book.json";
export const COVER_FILE = "cover.svg";
export const CHAPTERS_DIR = "chapters";
export const FIGURES_DIR = "figures";
export const LIBRARY_FILE = "library.json";

export const DEFAULT_COLOR = "#2b5b84";
export const DEFAULT_ORDER = 999;
export const OTHER_CHAPTERS_PART = "Otros capítulos";
export const OTHER_BOOKS_AREA = "Otros libros";
export const OTHER_BOOKS_AREA_ID = "otros-libros";
export const WORDS_PER_A4_PAGE = 187;

export const SHIKI_THEMES = { light: "github-light", dark: "github-dark" } as const;
export const SHIKI_LANGS: BundledLanguage[] = [
  "python",
  "bash",
  "toml",
  "java",
  "javascript",
  "typescript",
  "json",
  "sql",
  "html",
  "css",
  "yaml",
  "c",
  "asm",
];
