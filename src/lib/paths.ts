/** Rutas internas respetando `base` (por ejemplo, /stack-library/ en GitHub Pages). */
export function url(path = ""): string {
  const base = import.meta.env.BASE_URL.replace(/\/$/, "");
  return `${base}/${path.replace(/^\//, "")}`;
}

export function bookUrl(bookId: string): string {
  return url(`${bookId}/`);
}

export function chapterUrl(bookId: string, chapterSlug: string, sectionSlug?: string): string {
  const hash = sectionSlug ? `#${sectionSlug}` : "";
  return url(`${bookId}/${chapterSlug}/${hash}`);
}

export function searchIndexUrl(bookId: string): string {
  return url(`${bookId}/search.json`);
}
