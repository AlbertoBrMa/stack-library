/** Construcción de la pregunta del botón «Preguntar» y de las URLs de cada chat. */

export const FULL_SECTION_CHARS = 6000;
export const URL_SECTION_CHARS = 2500;
export const MAX_URL_CHARS = 8000;
export const DEFAULT_DOUBT = "Explícame esta sección de otra manera, más sencilla.";

export type ChatTarget = "chatgpt" | "claude" | "gemini";

const CHAT_URLS: Record<ChatTarget, { base: string; query: string | null }> = {
  chatgpt: { base: "https://chatgpt.com/", query: "https://chatgpt.com/?q=" },
  claude: { base: "https://claude.ai/new", query: "https://claude.ai/new?q=" },
  gemini: { base: "https://gemini.google.com/app", query: null },
};

export interface AskContext {
  bookTitle: string;
  topic: string;
  chapterNumber: number;
  chapterTitle: string;
  sectionTitle: string;
  sectionText: string;
  selection: string;
  question: string;
}

export function truncate(text: string, maxChars: number): string {
  const clean = text.trim();
  return clean.length <= maxChars ? clean : `${clean.slice(0, maxChars).trimEnd()}…`;
}

export function buildPrompt(context: AskContext, maxSectionChars: number): string {
  const topic = context.topic ? ` (${context.topic})` : "";
  const lines = [
    `Estoy estudiando con un libro-guía titulado «${context.bookTitle}»${topic}. Ayúdame con una duda sobre esta sección.`,
    "Explícamelo paso a paso, con un ejemplo de código pequeño que pueda ejecutar. Si me falta algún concepto previo, dímelo. No me des solo la respuesta: quiero entender el porqué.",
    "",
    `Capítulo ${context.chapterNumber}: ${context.chapterTitle}`,
    `Sección: ${context.sectionTitle}`,
    "",
  ];
  const selection = context.selection.trim();
  if (selection) {
    lines.push("Fragmento concreto que no entiendo:", `"""${selection}"""`, "");
  }
  lines.push(
    "Texto de la sección:",
    '"""',
    truncate(context.sectionText, maxSectionChars),
    '"""',
    "",
    `Mi duda: ${context.question.trim() || DEFAULT_DOUBT}`,
  );
  return lines.join("\n");
}

export function chatUrl(target: ChatTarget, context: AskContext): string {
  const { base, query } = CHAT_URLS[target];
  if (query === null) {
    return base;
  }
  const url = query + encodeURIComponent(buildPrompt(context, URL_SECTION_CHARS));
  return url.length <= MAX_URL_CHARS ? url : base;
}
