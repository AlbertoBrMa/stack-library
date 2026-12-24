// Geometría y colores de los lomos de la estantería de la portada. Todo sale de los datos del libro
// (páginas, identificador, color), así que cada build dibuja la misma estantería.

/** Grosor del lomo en píxeles (a escala de escritorio): crece con las páginas entre un mínimo y un máximo. */
export const SPINE_WIDTH = { min: 38, max: 72, base: 22, perPage: 0.065 } as const;
/** Grosor fijo de un libro previsto (todavía no tiene páginas). */
export const PLANNED_WIDTH = 50;
/** Factores de altura (respecto a la altura de la balda) entre los que varían los lomos. */
const HEIGHT_FACTORS = [0.9, 0.97, 0.93, 1, 0.95, 0.88, 0.99, 0.91] as const;
/** Acabados de encuadernación: filetes dorados, tejuelo oscuro o nervios en relieve. */
export const SPINE_STYLES = ["filetes", "tejuelo", "nervios"] as const;
export type SpineStyle = (typeof SPINE_STYLES)[number];

/** Cuánto se oscurece el color del libro en el lomo para que el título claro tenga contraste. */
export const CLOTH_SHADE = { light: 0.15, dark: 0.32 } as const;
export const SPINE_INK = { light: "#fbf6ea", dark: "#ece3cf" } as const;
/** Brillo máximo que el degradado del lomo añade bajo el título (ver spine.css). */
export const SPINE_HIGHLIGHT = 0.06;

export interface SpineGeometry {
  width: number;
  heightFactor: number;
  style: SpineStyle;
}

export interface SpineColors {
  light: string;
  dark: string;
}

/** Hash FNV-1a de 32 bits: estable entre builds y plataformas. */
export function stableHash(text: string): number {
  let hash = 0x811c9dc5;
  for (const char of text) {
    hash ^= char.codePointAt(0) ?? 0;
    hash = Math.imul(hash, 0x01000193) >>> 0;
  }
  return hash;
}

function pick<T>(items: readonly T[], seed: number): T {
  const item = items[seed % items.length];
  if (item === undefined) {
    throw new Error("lista vacía");
  }
  return item;
}

export function spineWidth(pages: number): number {
  const raw = SPINE_WIDTH.base + pages * SPINE_WIDTH.perPage;
  return Math.round(Math.min(SPINE_WIDTH.max, Math.max(SPINE_WIDTH.min, raw)));
}

export function spineGeometry(id: string, pages: number): SpineGeometry {
  const seed = stableHash(id);
  return {
    width: spineWidth(pages),
    heightFactor: pick(HEIGHT_FACTORS, seed),
    style: pick(SPINE_STYLES, seed >>> 8),
  };
}

export function plannedGeometry(title: string): Omit<SpineGeometry, "style"> {
  return { width: PLANNED_WIDTH, heightFactor: pick(HEIGHT_FACTORS, stableHash(title)) };
}

function channels(hex: string): [number, number, number] {
  const match = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(hex);
  if (!match) {
    throw new Error(`color no válido: ${hex}`);
  }
  return [Number.parseInt(match[1] ?? "0", 16), Number.parseInt(match[2] ?? "0", 16), Number.parseInt(match[3] ?? "0", 16)];
}

/** Mezcla en sRGB, como `color-mix(in srgb, …)`: `amount` es la proporción de `other`. */
export function mixHex(hex: string, other: string, amount: number): string {
  const a = channels(hex);
  const b = channels(other);
  return `#${a.map((value, i) => Math.round(value * (1 - amount) + (b[i] ?? 0) * amount).toString(16).padStart(2, "0")).join("")}`;
}

function luminance(hex: string): number {
  const linear = channels(hex).map((value) => {
    const c = value / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * (linear[0] ?? 0) + 0.7152 * (linear[1] ?? 0) + 0.0722 * (linear[2] ?? 0);
}

export function contrastRatio(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return ((hi ?? 0) + 0.05) / ((lo ?? 0) + 0.05);
}

/** Color de la tela del lomo en modo claro y oscuro. */
export function spineColors(color: string): SpineColors {
  return { light: mixHex(color, "#000000", CLOTH_SHADE.light), dark: mixHex(color, "#000000", CLOTH_SHADE.dark) };
}
