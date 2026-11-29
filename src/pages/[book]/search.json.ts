import type { APIRoute, GetStaticPaths } from "astro";
import { type Book, loadBooks } from "../../lib/books";
import type { SearchEntry } from "../../lib/search";

export const getStaticPaths = (async () => {
  const books = await loadBooks();
  return books.map((book) => ({ params: { book: book.id }, props: { book } }));
}) satisfies GetStaticPaths;

function entries(book: Book): SearchEntry[] {
  return book.chapters.flatMap((chapter) => {
    const base = { chapter: chapter.number, chapterSlug: chapter.slug, chapterTitle: chapter.title };
    const intro = { ...base, section: "", sectionTitle: chapter.title, text: chapter.introText };
    const sections = chapter.sections.map((s) => ({ ...base, section: s.slug, sectionTitle: s.title, text: s.text }));
    return [intro, ...sections];
  });
}

export const GET: APIRoute<{ book: Book }> = ({ props }) => Response.json(entries(props.book));
