// Modelo del visor de Bode del filtro paso bajo RC (capítulo 23 de Circuitos):
// H(f) = 1/(1 + j·2πfRC), fc = 1/(2πRC). Sin DOM, para probarlo con Vitest.
import { quantize } from "./visor-rc";

// Ventana fija del eje de frecuencia (0,1 Hz a 100 MHz): al cambiar R o C la curva se desplaza.
export const BODE_F_MIN = 0.1;
export const BODE_F_MAX = 1e8;

export function cutoffHz(ohms: number, farads: number): number {
  return 1 / (2 * Math.PI * ohms * farads);
}

export interface BodeValues {
  db: number;
  deg: number;
}

export interface BodePoint extends BodeValues {
  hz: number;
}

// Módulo en dB: 20·log10(|H|) = −10·log10(1 + x²), con x = 2πfRC. Fase: −atan(x), en grados.
export function lowpassBode(hz: number, ohms: number, farads: number): BodeValues {
  const x = 2 * Math.PI * hz * ohms * farads;
  return { db: -10 * Math.log10(1 + x * x), deg: (-Math.atan(x) * 180) / Math.PI };
}

// Puntos repartidos de forma logarítmica en la ventana fija.
export function bodeSeries(ohms: number, farads: number, points = 160): BodePoint[] {
  const logMin = Math.log10(BODE_F_MIN);
  const logMax = Math.log10(BODE_F_MAX);
  return Array.from({ length: points + 1 }, (_, i) => {
    const hz = 10 ** (logMin + ((logMax - logMin) * i) / points);
    return { hz, ...lowpassBode(hz, ohms, farads) };
  });
}

function decimalText(value: number): string {
  return String(quantize(value)).replace(".", ",");
}

// Tres cifras significativas: 1591,5 Hz se muestra como «1,59 kHz».
export function formatHz(hz: number): string {
  if (hz >= 1e6) {
    return `${decimalText(hz / 1e6)} MHz`;
  }
  if (hz >= 1e3) {
    return `${decimalText(hz / 1e3)} kHz`;
  }
  return `${decimalText(hz)} Hz`;
}

export function formatDb(db: number): string {
  return `${db.toFixed(2).replace(".", ",")} dB`;
}

export function formatDeg(deg: number): string {
  return `${deg.toFixed(1).replace(".", ",")}°`;
}
