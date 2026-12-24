const COMBINING_MARKS = /[\u0300-\u036f]/g;
const NON_ALNUM = /[^a-z0-9]+/g;
const EDGE_DASHES = /^-+|-+$/g;
const WORD = /[\p{L}\p{N}_]+/gu;

export function stripAccents(text: string): string {
  return text.normalize("NFD").replace(COMBINING_MARKS, "");
}

export function slugify(text: string): string {
  const slug = stripAccents(text).toLowerCase().replace(NON_ALNUM, "-").replace(EDGE_DASHES, "");
  return slug || "seccion";
}

export function uniqueSlug(base: string, used: Set<string>): string {
  let slug = base;
  for (let suffix = 2; used.has(slug); suffix += 1) {
    slug = `${base}-${suffix}`;
  }
  used.add(slug);
  return slug;
}

export function countWords(text: string): number {
  return text.match(WORD)?.length ?? 0;
}

export function chapterSlug(chapterNumber: number): string {
  return `cap-${String(chapterNumber).padStart(2, "0")}`;
}

// Lo que ocupa una figura en el texto de una sección (búsqueda y Preguntar): su descripción, no
// las etiquetas sueltas de dentro del SVG.
export function figurePlaceholder(alt: string): string {
  return `[Figura: ${alt.trim()}]`;
}
