// Piezas DOM comunes de los visores: crear elementos, deslizadores en escala logarítmica y su campo
// con la salida al lado. Los constructores de cada visor las usan; no contienen lógica de ningún modelo.
import { logSlider, quantize } from "../lib/visor-rc";

export const SVG_NS = "http://www.w3.org/2000/svg";
// Resolución de los deslizadores: 1000 posiciones; con las flechas, cada pulsación mueve un 1 % de la década.
export const RANGE_STEPS = 1000;
// Exponentes en base 10 del rango de un deslizador: [3, 6] es de 10^3 a 10^6.
export type Exp = [number, number];

export function el<K extends keyof HTMLElementTagNameMap>(tag: K, className?: string, text?: string): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  if (className !== undefined) {
    node.className = className;
  }
  if (text !== undefined) {
    node.textContent = text;
  }
  return node;
}

export function svgEl(tag: string, attrs: Record<string, string | number>): SVGElement {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [name, value] of Object.entries(attrs)) {
    node.setAttribute(name, String(value));
  }
  return node;
}

export function positionOf(value: number, exp: Exp): number {
  return Math.round(((Math.log10(value) - exp[0]) / (exp[1] - exp[0])) * RANGE_STEPS);
}

export function slider(label: string, value: number, exp: Exp): HTMLInputElement {
  const input = el("input");
  input.type = "range";
  input.min = "0";
  input.max = String(RANGE_STEPS);
  input.step = "10";
  input.value = String(positionOf(value, exp));
  input.setAttribute("aria-label", label);
  return input;
}

// Lo que se calcula es lo que se muestra: el valor del deslizador se cuantiza a tres cifras.
export function sliderValue(input: HTMLInputElement, exp: Exp): number {
  return quantize(logSlider(Number(input.value) / RANGE_STEPS, exp[0], exp[1]));
}

export function field(text: string, input: HTMLInputElement, output: HTMLOutputElement): HTMLElement {
  const wrap = el("label", "visor-field");
  wrap.append(el("span", "visor-field-name", text), input, output);
  return wrap;
}
