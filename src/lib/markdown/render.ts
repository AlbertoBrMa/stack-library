import rehypeShiki from "@shikijs/rehype";
import rehypeRaw from "rehype-raw";
import rehypeStringify from "rehype-stringify";
import remarkGfm from "remark-gfm";
import remarkParse from "remark-parse";
import remarkRehype from "remark-rehype";
import { unified } from "unified";
import { SHIKI_LANGS, SHIKI_THEMES } from "../config";
import { BuildError } from "../errors";
import { rehypeFigures, rehypeNoHtmlImages } from "./figures";
import { preprocessMarkdown, splitTitle } from "./preprocess";
import { rehypeSections, type SectionInfo } from "./sections";

export interface RenderedChapter {
  title: string;
  html: string;
  sections: SectionInfo[];
  introText: string;
  body: string;
}

const processor = unified()
  .use(remarkParse)
  .use(remarkGfm)
  .use(remarkRehype, { allowDangerousHtml: true })
  .use(rehypeFigures)
  .use(rehypeRaw)
  .use(rehypeNoHtmlImages)
  .use(rehypeShiki, {
    themes: SHIKI_THEMES,
    defaultColor: false,
    langs: SHIKI_LANGS,
    // avr es C para el ATmega328P (con su propio comprobador) y arm, C para ARM que no se comprueba.
    langAlias: { py: "python", avr: "c", arm: "c" },
    fallbackLanguage: "text",
  })
  .use(rehypeSections)
  .use(rehypeStringify);

export async function renderChapter(file: string, source: string): Promise<RenderedChapter> {
  const { title, body } = splitTitle(file, source);
  try {
    const result = await processor.process({ value: preprocessMarkdown(body), path: file });
    return {
      title,
      html: String(result),
      sections: result.data.sections ?? [],
      introText: result.data.introText ?? "",
      body,
    };
  } catch (error) {
    if (error instanceof BuildError) {
      throw error;
    }
    throw new BuildError(file, "no se ha podido convertir el Markdown", { cause: error });
  }
}
