// Figuras de los capítulos: `![descripción](figures/NN-nombre.svg "Pie")` en un párrafo propio se
// convierte en el SVG insertado en línea dentro de <figure>. Ver tools/figures/README.md.
import { readFile } from "node:fs/promises";
import path from "node:path";
import type { Element, ElementContent, Root, RootContent } from "hast";
import type { VFile } from "vfile";
import { FIGURES_DIR } from "../config";
import { CLASSES } from "../dom-names";
import { BuildError } from "../errors";
import { escapeAttr, InvalidSvgError, prepareSvg } from "./svg";

const FIGURE_SRC = new RegExp(`^${FIGURES_DIR}/[a-z0-9][a-z0-9-]*\\.svg$`);
const EXTERNAL = /^(?:[a-z][a-z0-9+.-]*:|\/\/)/i;

interface FigureRef {
  parent: Element | Root;
  index: number;
  src: string;
  alt: string;
  caption: string;
}

type Parent = Element | Root;

function isElement(node: RootContent | ElementContent, tagName: string): node is Element {
  return node.type === "element" && node.tagName === tagName;
}

function isBlank(node: ElementContent): boolean {
  return node.type === "text" && node.value.trim() === "";
}

function soleImage(node: Element): Element | null {
  const visible = node.children.filter((child) => !isBlank(child));
  const [only] = visible;
  return visible.length === 1 && only !== undefined && isElement(only, "img") ? only : null;
}

function stringProp(node: Element, name: string): string {
  const value = node.properties[name];
  return typeof value === "string" ? value.trim() : "";
}

function checkSource(file: string, src: string): void {
  if (EXTERNAL.test(src)) {
    throw new BuildError(file, `la imagen «${src}» es externa: la web no puede depender de la red; guarda la figura como SVG en ${FIGURES_DIR}/`);
  }
  if (!FIGURE_SRC.test(src)) {
    throw new BuildError(file, `la figura «${src}» tiene que ser un .svg de ${FIGURES_DIR}/ del libro (${FIGURES_DIR}/NN-nombre.svg)`);
  }
}

function toRef(file: string, parent: Parent, index: number, image: Element): FigureRef {
  const src = stringProp(image, "src");
  const alt = stringProp(image, "alt");
  checkSource(file, src);
  if (alt === "") {
    throw new BuildError(file, `la figura «${src}» necesita un texto alternativo que la describa`);
  }
  return { parent, index, src, alt, caption: stringProp(image, "title") };
}

function collect(file: string, parent: Parent, found: FigureRef[]): void {
  parent.children.forEach((child, index) => {
    if (child.type !== "element") {
      return;
    }
    const image = isElement(child, "p") ? soleImage(child) : null;
    if (image) {
      found.push(toRef(file, parent, index, image));
    } else if (isElement(child, "img")) {
      const src = stringProp(child, "src");
      checkSource(file, src);
      throw new BuildError(file, `la figura «${src}» tiene que ir sola en su párrafo`);
    } else {
      collect(file, child, found);
    }
  });
}

async function readFigure(file: string, figurePath: string): Promise<string> {
  try {
    return await readFile(figurePath, "utf8");
  } catch (error) {
    const missing = error instanceof Error && "code" in error && error.code === "ENOENT";
    const problem = missing ? "no existe" : "no se puede leer";
    throw new BuildError(file, `la figura «${figurePath}» ${problem}`, { cause: error });
  }
}

async function figureHtml(file: string, ref: FigureRef, number: number): Promise<string> {
  const figurePath = path.join(path.dirname(path.dirname(file)), ref.src);
  const raw = await readFigure(file, figurePath);
  try {
    const svg = prepareSvg(raw, ref.alt, `fig${String(number)}-`);
    const caption = ref.caption ? `<figcaption>${escapeAttr(ref.caption)}</figcaption>` : "";
    return (
      `<figure class="${CLASSES.figure}" data-alt="${escapeAttr(ref.alt)}" style="--fig-w: ${String(svg.width)}px">` +
      `<div class="${CLASSES.figureScroll}" tabindex="0">${svg.markup}</div>${caption}</figure>`
    );
  } catch (error) {
    if (error instanceof InvalidSvgError) {
      throw new BuildError(file, `la figura «${ref.src}» no es un SVG válido: ${error.message}`, { cause: error });
    }
    throw error;
  }
}

/** Va antes de rehype-raw: deja cada figura como HTML crudo, que rehype-raw convierte en nodos. */
export function rehypeFigures() {
  return async (tree: Root, vfile: VFile): Promise<void> => {
    const file = vfile.path;
    const refs: FigureRef[] = [];
    collect(file, tree, refs);
    const html = await Promise.all(refs.map((ref, index) => figureHtml(file, ref, index + 1)));
    refs.forEach((ref, index) => {
      ref.parent.children[ref.index] = { type: "raw", value: html[index] ?? "" };
    });
  };
}

function findImage(parent: Parent): Element | null {
  for (const child of parent.children) {
    if (child.type === "element") {
      const found = isElement(child, "img") ? child : findImage(child);
      if (found) {
        return found;
      }
    }
  }
  return null;
}

/** Va después de rehype-raw: un <img> escrito en HTML no pasa por las comprobaciones de las figuras. */
export function rehypeNoHtmlImages() {
  return (tree: Root, vfile: VFile): void => {
    const image = findImage(tree);
    if (image) {
      throw new BuildError(vfile.path, `«<img src="${stringProp(image, "src")}">» en HTML no está permitido: usa ![descripción](${FIGURES_DIR}/NN-nombre.svg "Pie")`);
    }
  };
}
