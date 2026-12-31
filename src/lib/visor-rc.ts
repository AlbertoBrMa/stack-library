// Modelo del visor del circuito RC (capítulo 14 de Circuitos): la curva de carga y de descarga de un
// condensador con una fuente de 5 V. Sin DOM, para probarlo con Vitest. Las fórmulas son las del libro:
// carga v(t) = Vs·(1 − e^(−t/τ)); descarga v(t) = Vs·e^(−t/τ); τ = R·C.

export const VISOR_RC_VS = 5;
// Ventana temporal fija del eje (escala logarítmica): así la curva se desplaza al cambiar R o C.
export const VISOR_RC_T_MIN = 1e-5;
export const VISOR_RC_T_MAX = 1e3;

export type RcMode = "carga" | "descarga";

export function timeConstant(ohms: number, farads: number): number {
  return ohms * farads;
}

export function rcVoltage(seconds: number, ohms: number, farads: number, mode: RcMode): number {
  const decay = Math.exp(-seconds / timeConstant(ohms, farads));
  return mode === "carga" ? VISOR_RC_VS * (1 - decay) : VISOR_RC_VS * decay;
}

export interface RcPoint {
  t: number;
  v: number;
}

// Curva en la ventana fija, con los puntos repartidos de forma logarítmica en el tiempo.
export function rcSeries(ohms: number, farads: number, mode: RcMode, points = 240): RcPoint[] {
  const logMin = Math.log10(VISOR_RC_T_MIN);
  const logMax = Math.log10(VISOR_RC_T_MAX);
  return Array.from({ length: points + 1 }, (_, i) => {
    const t = 10 ** (logMin + ((logMax - logMin) * i) / points);
    return { t, v: rcVoltage(t, ohms, farads, mode) };
  });
}

// Los deslizadores van en escala logarítmica: posición 0..1 → valor entre 10^minExp y 10^maxExp.
export function logSlider(position: number, minExp: number, maxExp: number): number {
  return 10 ** (minExp + position * (maxExp - minExp));
}

// Tres cifras significativas: lo que se muestra es exactamente lo que se calcula con él.
export function quantize(value: number): number {
  return Number(value.toPrecision(3));
}

const TIME_UNITS: [number, string][] = [
  [1, "s"],
  [1e-3, "ms"],
  [1e-6, "µs"],
];

function decimalsFor(value: number): number {
  if (value < 10) {
    return 2;
  }
  return value < 100 ? 1 : 0;
}

// Se redondea primero y después se elige la unidad: 0,9996 s sale como «1,00 s» y 59,97 s como «1,0 min».
export function formatTime(seconds: number): string {
  const rounded = quantize(seconds);
  if (rounded >= 60) {
    return `${(rounded / 60).toFixed(1).replace(".", ",")} min`;
  }
  for (const [scale, unit] of TIME_UNITS) {
    if (rounded >= scale) {
      const value = rounded / scale;
      return `${value.toFixed(decimalsFor(value)).replace(".", ",")} ${unit}`;
    }
  }
  return `${(rounded / 1e-6).toFixed(0)} µs`;
}

function decimalText(value: number): string {
  return String(quantize(value)).replace(".", ",");
}

export function formatOhms(ohms: number): string {
  return ohms >= 1e6 ? `${decimalText(ohms / 1e6)} MΩ` : `${decimalText(ohms / 1e3)} kΩ`;
}

export function formatFarads(farads: number): string {
  if (farads >= 1e-3) {
    return `${decimalText(farads / 1e-3)} mF`;
  }
  if (farads >= 1e-6) {
    return `${decimalText(farads / 1e-6)} µF`;
  }
  return `${decimalText(farads / 1e-9)} nF`;
}

// Tiempo para llegar al 99 % del valor final: ln(100) τ ≈ 4,6 τ, igual en carga y en descarga.
export const SETTLE_TAU = Math.log(100);
