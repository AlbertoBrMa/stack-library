// Modelo del visor del divisor de tensión (capítulo 8 de Circuitos): Vout = V·R2/(R1+R2).
// Con una carga en la salida, esa carga queda en paralelo con R2. Sin DOM, para probarlo con Vitest.
import { quantize } from "./visor-rc";

export const VISOR_DIVISOR_V = 9;

// Dos resistencias en paralelo: R1 ∥ R2 es la resistencia que el divisor presenta en su salida.
export function parallel(a: number, b: number): number {
  return (a * b) / (a + b);
}

// Tensión de salida. Sin carga (undefined) es V·R2/(R1+R2); con carga, R2 se sustituye por R2 ∥ RL.
export function divisorOutput(volts: number, r1: number, r2: number, load?: number): number {
  const lower = load === undefined ? r2 : parallel(r2, load);
  return (volts * lower) / (r1 + lower);
}

// Fracción de la tensión que cae en R2 sin carga: R2/(R1+R2), entre 0 y 1.
export function divisorRatio(r1: number, r2: number): number {
  return r2 / (r1 + r2);
}

// Cuánto baja la salida por la carga: el valor sin carga menos el valor con carga.
export function loadDrop(volts: number, r1: number, r2: number, load: number): number {
  return divisorOutput(volts, r1, r2) - divisorOutput(volts, r1, r2, load);
}

function decimalText(value: number): string {
  return String(quantize(value)).replace(".", ",");
}

export function formatVolts(volts: number): string {
  return `${volts.toFixed(2).replace(".", ",")} V`;
}

export function formatRatio(ratio: number): string {
  return ratio.toFixed(2).replace(".", ",");
}

export function formatPercent(ratio: number): string {
  return `${String(Math.round(ratio * 100))} %`;
}

// Resistencias de 100 Ω a 1 MΩ: con tres cifras, sin decimales largos.
export function formatOhmsAny(ohms: number): string {
  if (ohms < 1e3) {
    return `${decimalText(ohms)} Ω`;
  }
  return ohms >= 1e6 ? `${decimalText(ohms / 1e6)} MΩ` : `${decimalText(ohms / 1e3)} kΩ`;
}
