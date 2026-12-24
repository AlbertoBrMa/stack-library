// Lista blanca de lo que puede llevar una figura. Se insertan tal cual en la página, así que en vez de
// buscar lo peligroso (siempre hay otra forma de escribirlo) se exige que todo sea dibujo conocido:
// sin enlaces, scripts, estilos internos, animaciones ni recursos externos.

const ELEMENTS = new Set([
  "svg", "g", "defs", "title", "desc", "path", "rect", "circle", "ellipse", "line", "polyline",
  "polygon", "text", "tspan", "marker", "lineargradient", "radialgradient", "stop", "clippath",
  "mask", "pattern",
]);

const ATTRIBUTES = new Set([
  "xmlns", "viewbox", "width", "height", "x", "y", "x1", "y1", "x2", "y2", "cx", "cy", "r", "rx",
  "ry", "dx", "dy", "d", "points", "transform", "id", "class", "style", "fill", "fill-opacity",
  "fill-rule", "stroke", "stroke-width", "stroke-opacity", "stroke-dasharray", "stroke-dashoffset",
  "stroke-linecap", "stroke-linejoin", "stroke-miterlimit", "opacity", "font-family", "font-size",
  "font-weight", "font-style", "text-anchor", "dominant-baseline", "alignment-baseline",
  "letter-spacing", "text-decoration", "marker-start", "marker-mid", "marker-end", "markerwidth",
  "markerheight", "markerunits", "refx", "refy", "orient", "offset", "stop-color", "stop-opacity",
  "clip-path", "clip-rule", "mask", "gradientunits", "gradienttransform", "patternunits",
  "preserveaspectratio", "vector-effect", "paint-order", "lengthadjust", "textlength", "role",
  "aria-label", "aria-hidden",
]);

// Como el navegador, acepta atributos separados por «/» o pegados a la comilla anterior.
const TAG = /<(\/?)([A-Za-z][\w:.-]*)((?:(?:[\s/]+|(?<=["']))[^\s=/>]+(?:\s*=\s*(?:"[^"]*"|'[^']*'))?)*)[\s/]*>/g;
const ATTRIBUTE = /([^\s=/>]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'))?/g;
// Un valor solo puede citar ids de la propia figura: url(#id), nunca url(http…) ni url(data:…).
const URL_VALUE = /url\(/gi;
const LOCAL_URL = /^url\(\s*(["']?)#[\w.-]+\1\s*\)/i;
const ENTITY_IN_VALUE = /&(?!(?:amp|lt|gt|quot|apos);)/;

function checkValue(name: string, value: string): string | null {
  if (ENTITY_IN_VALUE.test(value)) {
    return `el atributo ${name} lleva entidades: escribe el valor tal cual`;
  }
  for (const match of value.matchAll(URL_VALUE)) {
    if (!LOCAL_URL.test(value.slice(match.index))) {
      return `el atributo ${name} cita un recurso que no es un id de la propia figura`;
    }
  }
  return null;
}

function checkAttributes(tag: string, attributes: string): string | null {
  for (const [, rawName = "", double, single] of attributes.matchAll(ATTRIBUTE)) {
    const name = rawName.toLowerCase();
    if (!ATTRIBUTES.has(name)) {
      return `<${tag}> no puede llevar el atributo ${rawName}`;
    }
    const problem = checkValue(rawName, double ?? single ?? "");
    if (problem) {
      return problem;
    }
  }
  return null;
}

/** Devuelve el primer problema del SVG, o null si todo está en la lista blanca. */
export function findDisallowed(markup: string): string | null {
  let rest = "";
  let last = 0;
  for (const match of markup.matchAll(TAG)) {
    rest += markup.slice(last, match.index);
    last = match.index + match[0].length;
    const tag = match[2] ?? "";
    if (!ELEMENTS.has(tag.toLowerCase())) {
      return `no puede llevar elementos <${tag}>`;
    }
    const problem = match[1] ? null : checkAttributes(tag, match[3] ?? "");
    if (problem) {
      return problem;
    }
  }
  rest += markup.slice(last);
  // Lo que queda fuera de las etiquetas es texto: un «<» suelto sería una etiqueta que no se ha podido leer.
  return rest.includes("<") ? "tiene marcado que no se puede leer (comentarios, CDATA o etiquetas mal formadas)" : null;
}
