// Visor del filtro paso bajo RC con su diagrama de Bode (capítulo 23 de Circuitos): magnitud en dB
// arriba y fase abajo, con la frecuencia en escala logarítmica. Los trazos son SVG propio, sin librerías.
import {
  type BodePoint,
  bodeSeries,
  BODE_F_MAX,
  BODE_F_MIN,
  cutoffHz,
  formatDb,
  formatDeg,
  formatHz,
  lowpassBode,
} from "../lib/visor-bode";
import { formatFarads, formatOhms } from "../lib/visor-rc";
import { el, type Exp, field, slider, sliderValue, svgEl } from "./visor-dom";

// Cuatro décadas por deslizador (250 posiciones por década): 1 kΩ y 100 nF caen exactos en su posición.
// De 100 Ω a 1 MΩ y de 100 pF a 1 µF: fc de 0,16 Hz a 16 MHz, siempre dentro de la ventana.
const R_EXP: Exp = [2, 6];
const C_EXP: Exp = [-10, -6];
const START = { ohms: 1e3, farads: 100e-9 };

const W = 600;
const LEFT = 56;
const RIGHT = 12;
const MAG = { top: 12, height: 120 };
const PHASE = { top: 168, height: 120 };
const DB_MIN = -80;
const DEG_MIN = -90;
const BOTTOM = PHASE.top + PHASE.height;

// Eje X logarítmico (fijo) y los dos Y: 0 dB arriba y −80 dB abajo; 0° arriba y −90° abajo.
function xOf(hz: number): number {
  const logMin = Math.log10(BODE_F_MIN);
  const span = Math.log10(BODE_F_MAX) - logMin;
  return LEFT + ((Math.log10(hz) - logMin) / span) * (W - LEFT - RIGHT);
}

function yMag(db: number): number {
  return MAG.top + (Math.max(db, DB_MIN) / DB_MIN) * MAG.height;
}

function yPhase(deg: number): number {
  return PHASE.top + (Math.max(deg, DEG_MIN) / DEG_MIN) * PHASE.height;
}

function tick(x: number, y: number, anchor: string, text: string): SVGElement {
  const label = svgEl("text", { x, y, "text-anchor": anchor, class: "visor-tick" });
  label.textContent = text;
  return label;
}

function horizontalGrid(parts: SVGElement[], y: number, text: string): void {
  parts.push(svgEl("line", { x1: LEFT, y1: y, x2: W - RIGHT, y2: y, class: "visor-grid" }));
  parts.push(tick(LEFT - 6, y + 4, "end", text));
}

function drawGrid(parts: SVGElement[]): void {
  for (const db of [0, -20, -40, -60, -80]) {
    horizontalGrid(parts, yMag(db), `${String(db)} dB`);
  }
  for (const deg of [0, -45, -90]) {
    horizontalGrid(parts, yPhase(deg), `${String(deg)}°`);
  }
}

// La última línea (100 MHz) cae en el borde derecho y no lleva rótulo: 10 MHz ya tiene el suyo.
function drawDecades(parts: SVGElement[]): void {
  for (let exp = -1; exp <= 8; exp += 1) {
    const hz = 10 ** exp;
    const x = xOf(hz);
    parts.push(svgEl("line", { x1: x, y1: MAG.top, x2: x, y2: BOTTOM, class: "visor-grid" }));
    if (exp < 8) {
      parts.push(tick(x, BOTTOM + 18, "middle", formatHz(hz)));
    }
  }
}

function drawAxes(group: SVGElement): void {
  const parts: SVGElement[] = [];
  drawGrid(parts);
  drawDecades(parts);
  group.replaceChildren(...parts);
}

// Trazo de una serie: x en escala logarítmica de la frecuencia, y en la función elegida.
function pathOf(points: BodePoint[], y: (point: BodePoint) => number): string {
  return points.map((p, i) => `${i === 0 ? "M" : "L"}${xOf(p.hz).toFixed(1)},${y(p).toFixed(1)}`).join(" ");
}

interface Refs {
  rSlider: HTMLInputElement;
  cSlider: HTMLInputElement;
  rOut: HTMLOutputElement;
  cOut: HTMLOutputElement;
  axes: SVGElement;
  magCurve: SVGElement;
  phaseCurve: SVGElement;
  marker: SVGElement;
  markerLabel: SVGElement;
  plot: SVGElement;
  readFc: HTMLElement;
  readDbFc: HTMLElement;
  readDegFc: HTMLElement;
  readDbTen: HTMLElement;
  readDegTen: HTMLElement;
}

function createRefs(): Refs {
  const plot = svgEl("svg", { viewBox: `0 0 ${W} ${BOTTOM + 28}`, role: "img", class: "visor-plot" });
  return {
    rSlider: slider("Resistencia", START.ohms, R_EXP),
    cSlider: slider("Condensador", START.farads, C_EXP),
    rOut: el("output"),
    cOut: el("output"),
    axes: svgEl("g", { class: "visor-axes" }),
    magCurve: svgEl("path", { class: "visor-curve", fill: "none" }),
    phaseCurve: svgEl("path", { class: "visor-curve-phase", fill: "none" }),
    marker: svgEl("line", { y1: MAG.top, y2: BOTTOM, class: "visor-marker" }),
    markerLabel: svgEl("text", { y: MAG.top + 14, class: "visor-marker-label" }),
    plot,
    readFc: el("dd"),
    readDbFc: el("dd"),
    readDegFc: el("dd"),
    readDbTen: el("dd"),
    readDegTen: el("dd"),
  };
}

function buildReadout(refs: Refs): HTMLElement {
  const readout = el("dl", "visor-readout");
  readout.append(
    el("dt", undefined, "Frecuencia de corte fc"),
    refs.readFc,
    el("dt", undefined, "Ganancia en fc"),
    refs.readDbFc,
    el("dt", undefined, "Fase en fc"),
    refs.readDegFc,
    el("dt", undefined, "Ganancia a 10·fc"),
    refs.readDbTen,
    el("dt", undefined, "Fase a 10·fc"),
    refs.readDegTen,
  );
  return readout;
}

function paintCurves(refs: Refs, ohms: number, farads: number): void {
  const points = bodeSeries(ohms, farads);
  refs.magCurve.setAttribute("d", pathOf(points, (p) => yMag(p.db)));
  refs.phaseCurve.setAttribute("d", pathOf(points, (p) => yPhase(p.deg)));
  const fc = cutoffHz(ohms, farads);
  refs.marker.setAttribute("x1", String(xOf(fc)));
  refs.marker.setAttribute("x2", String(xOf(fc)));
  refs.markerLabel.setAttribute("x", String(xOf(fc) - 6));
  refs.markerLabel.setAttribute("text-anchor", "end");
  refs.markerLabel.textContent = `fc = ${formatHz(fc)}`;
}

function paintReadout(refs: Refs, ohms: number, farads: number): void {
  const fc = cutoffHz(ohms, farads);
  const atFc = lowpassBode(fc, ohms, farads);
  const atTen = lowpassBode(10 * fc, ohms, farads);
  refs.rOut.textContent = formatOhms(ohms);
  refs.cOut.textContent = formatFarads(farads);
  refs.rSlider.setAttribute("aria-valuetext", formatOhms(ohms));
  refs.cSlider.setAttribute("aria-valuetext", formatFarads(farads));
  refs.readFc.textContent = formatHz(fc);
  refs.readDbFc.textContent = formatDb(atFc.db);
  refs.readDegFc.textContent = formatDeg(atFc.deg);
  refs.readDbTen.textContent = formatDb(atTen.db);
  refs.readDegTen.textContent = formatDeg(atTen.deg);
  refs.plot.setAttribute(
    "aria-label",
    `Diagrama de Bode con R = ${formatOhms(ohms)} y C = ${formatFarads(farads)}: fc = ${formatHz(fc)}, ganancia en fc ${formatDb(atFc.db)}.`,
  );
}

function paint(refs: Refs): void {
  const ohms = sliderValue(refs.rSlider, R_EXP);
  const farads = sliderValue(refs.cSlider, C_EXP);
  paintCurves(refs, ohms, farads);
  paintReadout(refs, ohms, farads);
  drawAxes(refs.axes);
}

export function buildBode(root: HTMLElement): void {
  const refs = createRefs();
  const update = (): void => {
    paint(refs);
  };
  refs.rSlider.addEventListener("input", update);
  refs.cSlider.addEventListener("input", update);
  refs.plot.append(refs.axes, refs.magCurve, refs.phaseCurve, refs.marker, refs.markerLabel);
  const controls = el("div", "visor-controls");
  controls.append(field("Resistencia", refs.rSlider, refs.rOut), field("Condensador", refs.cSlider, refs.cOut));
  root.replaceChildren(controls, refs.plot, buildReadout(refs));
  update();
}
