// Visores interactivos de los capítulos: un bloque <div data-visor="..."> del Markdown se convierte en
// un visor con deslizadores. Sin CDN ni dependencias: si el script no carga, el capítulo sigue
// leyéndose igual (el texto y el ejemplo de ngspice están al lado).
import {
  formatFarads,
  formatOhms,
  formatTime,
  rcSeries,
  rcVoltage,
  type RcMode,
  SETTLE_TAU,
  timeConstant,
} from "../lib/visor-rc";
import { buildBode } from "./visor-bode";
import { buildDivisor } from "./visor-divisor";
import { drawAxes, PLOT, plotScale } from "./visor-plot";
import { el, type Exp, field, slider, sliderValue, svgEl } from "./visor-dom";

// Exponentes en base 10: de 1 kΩ (10^3) a 1 MΩ (10^6); de 1 µF (10^-6) a 1 mF (10^-3).
const R_EXP: Exp = [3, 6];
const C_EXP: Exp = [-6, -3];
const START = { ohms: 1e3, farads: 1e-6 };

interface Refs {
  rSlider: HTMLInputElement;
  cSlider: HTMLInputElement;
  rOut: HTMLOutputElement;
  cOut: HTMLOutputElement;
  modeButtons: Record<RcMode, HTMLButtonElement>;
  axes: SVGElement;
  curve: SVGElement;
  marker: SVGElement;
  markerLabel: SVGElement;
  plot: SVGElement;
  readTau: HTMLElement;
  readAtTau: HTMLElement;
  readSettle: HTMLElement;
}

function buildControls(refs: Pick<Refs, "rSlider" | "cSlider" | "rOut" | "cOut">): HTMLElement {
  const controls = el("div", "visor-controls");
  controls.append(field("Resistencia", refs.rSlider, refs.rOut), field("Condensador", refs.cSlider, refs.cOut));
  return controls;
}

function buildPlot(refs: Pick<Refs, "axes" | "curve" | "marker" | "markerLabel" | "plot">): void {
  refs.plot.append(refs.axes, refs.curve, refs.marker, refs.markerLabel);
}

function buildReadout(refs: Pick<Refs, "readTau" | "readAtTau" | "readSettle">): HTMLElement {
  const readout = el("dl", "visor-readout");
  readout.append(
    el("dt", undefined, "τ = R·C"),
    refs.readTau,
    el("dt", undefined, "Tensión a un τ"),
    refs.readAtTau,
    el("dt", undefined, "Llega al 99 % hacia"),
    refs.readSettle,
  );
  return readout;
}

function buildModes(modeButtons: Record<RcMode, HTMLButtonElement>): HTMLElement {
  const modes = el("div", "visor-modes");
  modes.setAttribute("role", "group");
  modes.setAttribute("aria-label", "Tipo de curva");
  modes.append(modeButtons.carga, modeButtons.descarga);
  return modes;
}

function createRefs(): Refs {
  const plot = svgEl("svg", { viewBox: `0 0 ${PLOT.width} ${PLOT.height}`, role: "img", class: "visor-plot" });
  const carga = el("button", "visor-mode", "Carga");
  const descarga = el("button", "visor-mode", "Descarga");
  carga.type = "button";
  descarga.type = "button";
  return {
    rSlider: slider("Resistencia", START.ohms, R_EXP),
    cSlider: slider("Condensador", START.farads, C_EXP),
    rOut: el("output"),
    cOut: el("output"),
    modeButtons: { carga, descarga },
    axes: svgEl("g", { class: "visor-axes" }),
    curve: svgEl("path", { class: "visor-curve", fill: "none" }),
    marker: svgEl("line", { y1: PLOT.top, y2: PLOT.height - PLOT.bottom, class: "visor-marker" }),
    markerLabel: svgEl("text", { y: PLOT.top + 14, class: "visor-marker-label" }),
    plot,
    readTau: el("dd"),
    readAtTau: el("dd"),
    readSettle: el("dd"),
  };
}

function valuesOf(refs: Pick<Refs, "rSlider" | "cSlider">): { ohms: number; farads: number } {
  return { ohms: sliderValue(refs.rSlider, R_EXP), farads: sliderValue(refs.cSlider, C_EXP) };
}

function decimal(value: number): string {
  return value.toFixed(2).replace(".", ",");
}

function paintCurve(refs: Refs, ohms: number, farads: number, mode: RcMode): void {
  const scale = plotScale();
  const path = rcSeries(ohms, farads, mode).map((p, i) => `${i === 0 ? "M" : "L"}${scale.x(p.t).toFixed(1)},${scale.y(p.v).toFixed(1)}`);
  refs.curve.setAttribute("d", path.join(" "));
  const tau = timeConstant(ohms, farads);
  refs.marker.setAttribute("x1", String(scale.x(tau)));
  refs.marker.setAttribute("x2", String(scale.x(tau)));
  // La etiqueta va a la izquierda de la línea: a la derecha tapa la curva de la carga.
  refs.markerLabel.setAttribute("x", String(scale.x(tau) - 6));
  refs.markerLabel.setAttribute("text-anchor", "end");
  refs.markerLabel.textContent = `τ = ${formatTime(tau)}`;
}

function paintReadout(refs: Refs, ohms: number, farads: number, mode: RcMode): void {
  const tau = timeConstant(ohms, farads);
  const atTau = rcVoltage(tau, ohms, farads, mode);
  refs.rOut.textContent = formatOhms(ohms);
  refs.cOut.textContent = formatFarads(farads);
  refs.rSlider.setAttribute("aria-valuetext", formatOhms(ohms));
  refs.cSlider.setAttribute("aria-valuetext", formatFarads(farads));
  refs.readTau.textContent = formatTime(tau);
  refs.readAtTau.textContent = `${decimal(atTau)} V`;
  refs.readSettle.textContent = formatTime(SETTLE_TAU * tau);
  refs.plot.setAttribute(
    "aria-label",
    `Tensión del condensador (${mode}) con R = ${formatOhms(ohms)} y C = ${formatFarads(farads)}: a un τ, ${formatTime(tau)}, está en ${decimal(atTau)} V.`,
  );
  refs.modeButtons.carga.setAttribute("aria-pressed", String(mode === "carga"));
  refs.modeButtons.descarga.setAttribute("aria-pressed", String(mode === "descarga"));
}

function paint(refs: Refs, mode: RcMode): void {
  const { ohms, farads } = valuesOf(refs);
  paintCurve(refs, ohms, farads, mode);
  paintReadout(refs, ohms, farads, mode);
  drawAxes(refs.axes);
}

function buildRc(root: HTMLElement): void {
  const refs = createRefs();
  let mode: RcMode = "carga";
  const update = (): void => {
    paint(refs, mode);
  };
  refs.rSlider.addEventListener("input", update);
  refs.cSlider.addEventListener("input", update);
  refs.modeButtons.carga.addEventListener("click", () => {
    mode = "carga";
    update();
  });
  refs.modeButtons.descarga.addEventListener("click", () => {
    mode = "descarga";
    update();
  });
  buildPlot(refs);
  root.replaceChildren(buildControls(refs), buildModes(refs.modeButtons), refs.plot, buildReadout(refs));
  update();
}

// Cada visor es un constructor: el nombre es el valor de data-visor en el Markdown del capítulo.
const BUILDERS: Record<string, (root: HTMLElement) => void> = {
  rc: buildRc,
  divisor: buildDivisor,
  "bode-rc": buildBode,
};

export function initVisors(): void {
  for (const root of document.querySelectorAll<HTMLElement>("[data-visor]")) {
    const build = BUILDERS[root.dataset.visor ?? ""];
    if (build !== undefined && root.dataset.ready !== "1") {
      build(root);
      // Solo se marca cuando ha salido bien: si falla, queda sin marcar y el bloque sigue como texto.
      root.dataset.ready = "1";
    }
  }
}
