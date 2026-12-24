// Prepara un SVG de books/<libro>/figures/ para insertarlo en línea en la página del capítulo.
import { findDisallowed } from "./svg-allowlist";

export class InvalidSvgError extends Error {
  constructor(problem: string) {
    super(problem);
    this.name = "InvalidSvgError";
  }
}

export interface PreparedSvg {
  markup: string;
  /** Ancho del viewBox: el tamaño natural de la figura, en píxeles CSS. */
  width: number;
}

const PROLOGUE = /^\s*(?:<\?xml[^>]*\?>\s*|<!DOCTYPE[^>]*>\s*|<!--[\s\S]*?-->\s*)*/i;
const ROOT_TAG = /^<svg\b[^>]*>/;
const ROOT_END = /<\/svg>\s*$/;
const VIEWBOX = /\sviewBox=(["'])\s*(-?[\d.]+)[\s,]+(-?[\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)\s*\1/;
// Atributos del elemento raíz que pone la web: el tamaño sale del viewBox y la accesibilidad, del .md.
const ROOT_OVERRIDES = /\s(?:width|height|role|aria-label|aria-hidden)\s*=\s*(?:"[^"]*"|'[^']*')/g;
const ID_ATTR = /(\sid\s*=\s*)(["'])([^"']+)\2/g;
const URL_REF = /url\(\s*(["']?)#([\w.-]+)\1\s*\)/g;

export function escapeAttr(text: string): string {
  return text
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function viewBoxWidth(rootTag: string): number {
  const match = VIEWBOX.exec(rootTag);
  const width = Number(match?.[4]);
  const height = Number(match?.[5]);
  if (!match || !(width > 0) || !(height > 0)) {
    throw new InvalidSvgError("el elemento <svg> necesita un viewBox con ancho y alto positivos");
  }
  return width;
}

// Dos figuras en la misma página no pueden compartir ids (marcadores, degradados, recortes).
export function prefixIds(markup: string, prefix: string): string {
  const ids = new Set<string>();
  const renamed = markup.replace(ID_ATTR, (_all, attr: string, quote: string, id: string) => {
    ids.add(id);
    return `${attr}${quote}${prefix}${id}${quote}`;
  });
  return renamed.replace(URL_REF, (all, _quote: string, id: string) =>
    ids.has(id) ? `url(#${prefix}${id})` : all,
  );
}

export function prepareSvg(raw: string, alt: string, idPrefix: string): PreparedSvg {
  const body = raw.replace(PROLOGUE, "").trim();
  const rootTag = ROOT_TAG.exec(body)?.[0];
  if (rootTag === undefined || !ROOT_END.test(body)) {
    throw new InvalidSvgError("tiene que empezar por <svg …> y terminar en </svg>");
  }
  const problem = findDisallowed(body);
  if (problem) {
    throw new InvalidSvgError(problem);
  }
  const width = viewBoxWidth(rootTag);
  const newRoot = rootTag
    .replace(ROOT_OVERRIDES, "")
    .replace(/^<svg/, `<svg role="img" aria-label="${escapeAttr(alt)}"`);
  const markup = prefixIds(newRoot + body.slice(rootTag.length), idPrefix);
  return { markup, width };
}
