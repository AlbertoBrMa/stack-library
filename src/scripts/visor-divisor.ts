// Visor del divisor de tensión (capítulo 8 de Circuitos): dos resistencias en serie con V fija.
// Muestra la tensión de salida, la relación R2/(R1+R2) y, si se activa, la caída por la carga.
import {
  divisorOutput,
  divisorRatio,
  formatOhmsAny,
  formatPercent,
  formatRatio,
  formatVolts,
  loadDrop,
  parallel,
  VISOR_DIVISOR_V,
} from "../lib/visor-divisor";
import { el, type Exp, field, slider, sliderValue, svgEl } from "./visor-dom";

// De 100 Ω a 1 MΩ, en escala logarítmica.
const R_EXP: Exp = [2, 6];
const BAR = { width: 600, height: 84 };

interface Refs {
  r1: HTMLInputElement;
  r2: HTMLInputElement;
  load: HTMLInputElement;
  loadOn: HTMLInputElement;
  r1Out: HTMLOutputElement;
  r2Out: HTMLOutputElement;
  loadOut: HTMLOutputElement;
  bar: SVGElement;
  fill: SVGElement;
  noLoadMarker: SVGElement;
  noLoadLabel: SVGElement;
  readVout: HTMLElement;
  readRatio: HTMLElement;
  readThevenin: HTMLElement;
  readDrop: HTMLElement;
}

function createRefs(): Refs {
  const loadOn = el("input");
  loadOn.type = "checkbox";
  loadOn.setAttribute("aria-label", "Carga en la salida");
  return {
    r1: slider("Resistencia R1", 1e4, R_EXP),
    r2: slider("Resistencia R2", 1e4, R_EXP),
    load: slider("Resistencia de carga", 1e4, R_EXP),
    loadOn,
    r1Out: el("output"),
    r2Out: el("output"),
    loadOut: el("output"),
    bar: svgEl("svg", { viewBox: `0 0 ${BAR.width} ${BAR.height}`, role: "img", class: "visor-plot" }),
    fill: svgEl("rect", { x: 0, y: 30, height: 30, class: "visor-bar-fill" }),
    noLoadMarker: svgEl("line", { y1: 22, y2: 66, class: "visor-marker" }),
    noLoadLabel: svgEl("text", { y: 16, class: "visor-marker-label" }),
    readVout: el("dd"),
    readRatio: el("dd"),
    readThevenin: el("dd"),
    readDrop: el("dd"),
  };
}

// Los deslizadores y el interruptor de la carga, en el orden de lectura del divisor.
function buildControls(refs: Refs): HTMLElement {
  const controls = el("div", "visor-controls");
  const toggle = el("label", "visor-check");
  toggle.append(refs.loadOn, el("span", undefined, "Conectar una carga a la salida"));
  controls.append(field("R1", refs.r1, refs.r1Out), field("R2", refs.r2, refs.r2Out), field("Carga", refs.load, refs.loadOut));
  const wrap = el("div", "visor-divisor");
  wrap.append(controls, toggle);
  return wrap;
}

function buildBar(refs: Refs): void {
  const track = svgEl("rect", { x: 0, y: 30, width: BAR.width, height: 30, class: "visor-track" });
  const left = svgEl("text", { x: 0, y: 80, class: "visor-tick" });
  left.textContent = "0 V";
  const right = svgEl("text", { x: BAR.width, y: 80, "text-anchor": "end", class: "visor-tick" });
  right.textContent = `${String(VISOR_DIVISOR_V)} V`;
  refs.bar.append(track, refs.fill, refs.noLoadMarker, refs.noLoadLabel, left, right);
}

function paintBar(refs: Refs, vout: number, noLoad: number, loaded: boolean): void {
  const x = (volts: number): number => (volts / VISOR_DIVISOR_V) * BAR.width;
  refs.fill.setAttribute("width", String(x(vout)));
  refs.noLoadMarker.setAttribute("x1", String(x(noLoad)));
  refs.noLoadMarker.setAttribute("x2", String(x(noLoad)));
  refs.noLoadMarker.setAttribute("visibility", loaded ? "visible" : "hidden");
  refs.noLoadLabel.setAttribute("visibility", loaded ? "visible" : "hidden");
  refs.noLoadLabel.setAttribute("x", String(x(noLoad) - 6));
  refs.noLoadLabel.setAttribute("text-anchor", "end");
  refs.noLoadLabel.textContent = `sin carga ${formatVolts(noLoad)}`;
}

interface Values {
  r1: number;
  r2: number;
  load: number | undefined;
}

function valuesOf(refs: Refs): Values {
  return {
    r1: sliderValue(refs.r1, R_EXP),
    r2: sliderValue(refs.r2, R_EXP),
    load: refs.loadOn.checked ? sliderValue(refs.load, R_EXP) : undefined,
  };
}

function paintReadout(refs: Refs, { r1, r2, load }: Values): void {
  const ratio = divisorRatio(r1, r2);
  const vout = divisorOutput(VISOR_DIVISOR_V, r1, r2, load);
  refs.r1Out.textContent = formatOhmsAny(r1);
  refs.r2Out.textContent = formatOhmsAny(r2);
  refs.loadOut.textContent = formatOhmsAny(sliderValue(refs.load, R_EXP));
  refs.load.disabled = load === undefined;
  refs.readVout.textContent = formatVolts(vout);
  refs.readRatio.textContent = `${formatRatio(ratio)} (${formatPercent(ratio)})`;
  refs.readThevenin.textContent = formatOhmsAny(parallel(r1, r2));
  refs.readDrop.textContent = load === undefined ? "sin carga" : formatVolts(loadDrop(VISOR_DIVISOR_V, r1, r2, load));
  refs.bar.setAttribute(
    "aria-label",
    `Salida del divisor: ${formatVolts(vout)} de ${String(VISOR_DIVISOR_V)} V, con R1 = ${formatOhmsAny(r1)} y R2 = ${formatOhmsAny(r2)}.`,
  );
  paintBar(refs, vout, divisorOutput(VISOR_DIVISOR_V, r1, r2), load !== undefined);
}

export function buildDivisor(root: HTMLElement): void {
  const refs = createRefs();
  const update = (): void => {
    paintReadout(refs, valuesOf(refs));
  };
  for (const input of [refs.r1, refs.r2, refs.load, refs.loadOn]) {
    input.addEventListener("input", update);
  }
  buildBar(refs);
  const readout = el("dl", "visor-readout");
  readout.append(
    el("dt", undefined, "Tensión de salida"),
    refs.readVout,
    el("dt", undefined, "R2/(R1+R2)"),
    refs.readRatio,
    el("dt", undefined, "Resistencia vista desde la salida (R1 ∥ R2)"),
    refs.readThevenin,
    el("dt", undefined, "Caída por la carga"),
    refs.readDrop,
  );
  root.replaceChildren(buildControls(refs), refs.bar, readout);
  update();
}
