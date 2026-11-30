import { describe, expect, it } from "vitest";
import { renderChapter } from "../src/lib/markdown/render";
import {
  type CatalogBook,
  deleteNote,
  groupNotes,
  hasNote,
  INTRO_TITLE,
  isCatalog,
  MISSING_CHAPTER,
  MISSING_SECTION,
  scriptJson,
  setNote,
} from "../src/lib/notes";
import { MAX_NOTE_CHARS, type Notes, noteKey } from "../src/lib/userdata";

const catalog: CatalogBook[] = [
  {
    id: "python",
    title: "Python por dentro",
    url: "/python/",
    chapters: [
      {
        number: 2,
        key: "objects",
        title: "Objetos",
        url: "/python/cap-02/",
        sections: [
          { slug: "uno", title: "Uno" },
          { slug: "dos", title: "Dos" },
        ],
      },
    ],
  },
  { id: "js", title: "JavaScript", url: "/js/", chapters: [] },
];

describe("setNote y deleteNote", () => {
  it("guardan con la hora y sin modificar el original", () => {
    const before: Notes = {};
    const after = setNote(before, "objects/uno", "hola\nmundo", 10);
    expect(after).toEqual({ "objects/uno": { text: "hola\nmundo", at: 10 } });
    expect(before).toEqual({});
    expect(hasNote(after, "objects/uno")).toBe(true);
  });

  it("borrar deja una lápida con texto vacío", () => {
    const notes = deleteNote({ "objects/uno": { text: "hola", at: 1 } }, "objects/uno", 20);
    expect(notes).toEqual({ "objects/uno": { text: "", at: 20 } });
    expect(hasNote(notes, "objects/uno")).toBe(false);
  });

  it("un texto en blanco es un borrado y el texto se recorta al máximo", () => {
    expect(setNote({}, "objects/uno", "   \n", 5)["objects/uno"]).toEqual({ text: "", at: 5 });
    expect(setNote({}, "objects/uno", "x".repeat(MAX_NOTE_CHARS + 10), 5)["objects/uno"]?.text).toHaveLength(MAX_NOTE_CHARS);
  });
});

describe("groupNotes", () => {
  const store: Record<string, Notes> = {
    python: {
      [noteKey("objects", "dos")]: { text: "segunda", at: 3 },
      [noteKey("objects", "uno")]: { text: "primera", at: 2 },
      [noteKey("objects", "")]: { text: "intro", at: 1 },
      [noteKey("objects", "vieja")]: { text: "perdida", at: 4 },
      [noteKey("objects", "borrada")]: { text: "", at: 5 },
      [noteKey("gone", "x")]: { text: "capítulo que ya no está", at: 6 },
    },
  };
  const groups = groupNotes(catalog, (bookId) => store[bookId] ?? {});

  it("agrupa por libro y capítulo, sin libros vacíos ni lápidas", () => {
    expect(groups.map((book) => book.id)).toEqual(["python"]);
    expect(groups[0]?.chapters.map((chapter) => chapter.number)).toEqual([2, null]);
  });

  it("ordena la introducción primero, luego las secciones y al final las desaparecidas", () => {
    const entries = groups[0]?.chapters[0]?.notes ?? [];
    expect(entries.map((entry) => entry.title)).toEqual([INTRO_TITLE, "Uno", "Dos", MISSING_SECTION]);
    expect(entries.map((entry) => entry.href)).toEqual([
      "/python/cap-02/",
      "/python/cap-02/#uno",
      "/python/cap-02/#dos",
      "/python/cap-02/",
    ]);
    expect(entries[3]?.missing).toBe(true);
  });

  it("un capítulo que ya no existe enlaza al libro", () => {
    const chapter = groups[0]?.chapters[1];
    expect(chapter?.url).toBe("/python/");
    expect(chapter?.title).toBe(MISSING_CHAPTER);
    expect(chapter?.notes[0]).toMatchObject({ title: MISSING_SECTION, href: "/python/", missing: true });
  });
});

describe("catálogo embebido", () => {
  it("se valida al leerlo y no se puede cerrar el <script>", () => {
    expect(isCatalog(JSON.parse(scriptJson(catalog)))).toBe(true);
    expect(isCatalog([{ id: 1 }])).toBe(false);
    expect(scriptJson({ title: "</script><b>" })).not.toContain("<");
  });
});

describe("botón Apunte en el HTML del capítulo", () => {
  it("sale en cada sección y en la introducción, pero no en su texto", async () => {
    const chapter = await renderChapter("c.md", "# C\n\nIntro.\n\n## Uno\n\nTexto uno.");
    expect(chapter.html.match(/class="note-btn"/g)).toHaveLength(2);
    expect(chapter.introText).toBe("Intro.");
    expect(chapter.sections[0]?.text).toBe("Texto uno.");
  });
});
