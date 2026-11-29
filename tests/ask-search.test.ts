import { describe, expect, it } from "vitest";
import { type AskContext, buildPrompt, chatUrl, DEFAULT_DOUBT, MAX_URL_CHARS, truncate } from "../src/lib/ask";
import { search, type SearchEntry } from "../src/lib/search";

const context: AskContext = {
  bookTitle: "Python por dentro",
  topic: "cómo funciona Python",
  chapterNumber: 2,
  chapterTitle: "Todo es un objeto",
  sectionTitle: "is frente a ==",
  sectionText: "Texto de la sección.",
  selection: "",
  question: "",
};

describe("buildPrompt", () => {
  it("sigue el formato acordado y usa la duda por defecto", () => {
    const prompt = buildPrompt(context, 6000);
    expect(prompt.startsWith("Estoy estudiando con un libro-guía titulado «Python por dentro» (cómo funciona Python).")).toBe(true);
    expect(prompt).toContain("Capítulo 2: Todo es un objeto\nSección: is frente a ==");
    expect(prompt).toContain('Texto de la sección:\n"""\nTexto de la sección.\n"""');
    expect(prompt.endsWith(`Mi duda: ${DEFAULT_DOUBT}`)).toBe(true);
    expect(prompt).not.toContain("Fragmento concreto");
  });

  it("incluye la selección solo si la hay", () => {
    const prompt = buildPrompt({ ...context, selection: "a is b", question: "¿Y?" }, 6000);
    expect(prompt).toContain('Fragmento concreto que no entiendo:\n"""a is b"""');
    expect(prompt.endsWith("Mi duda: ¿Y?")).toBe(true);
  });

  it("recorta la sección al máximo indicado", () => {
    expect(truncate("abcdef", 3)).toBe("abc…");
    expect(buildPrompt({ ...context, sectionText: "x".repeat(50) }, 10)).toContain(`${"x".repeat(10)}…`);
  });
});

describe("chatUrl", () => {
  it("precarga la pregunta en ChatGPT y Claude, y Gemini abre vacío", () => {
    expect(chatUrl("chatgpt", context).startsWith("https://chatgpt.com/?q=Estoy")).toBe(true);
    expect(chatUrl("claude", context).startsWith("https://claude.ai/new?q=")).toBe(true);
    expect(chatUrl("gemini", context)).toBe("https://gemini.google.com/app");
  });

  it("abre el chat vacío si la URL supera el límite", () => {
    const long = { ...context, question: "ñ".repeat(MAX_URL_CHARS) };
    expect(chatUrl("claude", long)).toBe("https://claude.ai/new");
  });
});

describe("search", () => {
  const entries: SearchEntry[] = [
    { chapter: 7, chapterSlug: "cap-07", chapterTitle: "GC", section: "ciclos", sectionTitle: "Ciclos", text: "La recolección de basura en CPython." },
  ];

  it("ignora tildes y mayúsculas y devuelve la coincidencia con su texto original", () => {
    const [hit] = search(entries, "RECOLECCION");
    expect(hit?.match).toBe("recolección");
    expect(hit?.before).toBe("La ");
  });

  it("no busca con menos de dos caracteres ni devuelve falsos positivos", () => {
    expect(search(entries, "r")).toEqual([]);
    expect(search(entries, "java")).toEqual([]);
  });
});
