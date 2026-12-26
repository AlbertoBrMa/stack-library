// Ancho de la balda del héroe en unidades de diseño (--u), calculado a partir de sus libros, para que
// la fila escale y quepa entera en su caja tenga los libros que tenga.

/** Medidas de hero-shelf.css (en unidades --u): si cambian allí, hay que cambiarlas aquí. */
export const HERO_ROW = {
  bookH: 262,
  lyingH: 196,
  wScale: 0.84,
  gap: 2,
  bookend: 12,
  leanMargin: 0.15,
  leanAngleDeg: 8,
  stackMargins: 14 + 10 + 12,
  /** Holgura para redondeos y para el desplazamiento al pasar el ratón por un libro tumbado. */
  slack: 1.01,
} as const;

/** Lo mínimo que mide la fila (el 0,14cqi de antes): con pocos libros, los lomos no crecen más. */
const MIN_UNITS = 714;

export interface HeroSpine {
  width: number;
  heightFactor: number;
}

export interface HeroRowBooks {
  upright: HeroSpine[];
  leaning?: HeroSpine | undefined;
  lying: HeroSpine[];
}

export function heroRowUnits({ upright, leaning, lying }: HeroRowBooks): number {
  const r = HERO_ROW;
  const standing = upright.reduce((sum, s) => sum + s.width * r.wScale + r.gap, 0);
  const lean = leaning
    ? leaning.width * r.wScale +
      r.gap +
      r.bookH * leaning.heightFactor * (r.leanMargin + Math.sin((r.leanAngleDeg * Math.PI) / 180))
    : 0;
  const longest = Math.max(0, ...lying.map((s) => s.heightFactor));
  const stack = lying.length > 0 ? r.lyingH * longest + r.stackMargins : 0;
  return Math.max(MIN_UNITS, Math.ceil((r.bookend + standing + lean + stack) * r.slack));
}
