import { describe, expect, it } from "vitest";
import {
  BODE_F_MAX,
  BODE_F_MIN,
  bodeSeries,
  cutoffHz,
  formatDb,
  formatDeg,
  formatHz,
  lowpassBode,
} from "../src/lib/visor-bode";

// Valores de referencia calculados con Python (fórmulas exactas) para R = 1 kΩ y C = 100 nF.
const R = 1e3;
const C = 100e-9;
const FC = cutoffHz(R, C);

describe("visor de Bode: la frecuencia de corte", () => {
  it("fc = 1/(2πRC): 1 kΩ con 100 nF dan 1591,5 Hz", () => {
    expect(FC).toBeCloseTo(1591.549, 2);
  });

  it("se muestra como 1,59 kHz", () => {
    expect(formatHz(FC)).toBe("1,59 kHz");
  });
});

describe("visor de Bode: el módulo y la fase", () => {
  it("en fc la atenuación es −3 dB (−10·log10 2) y la fase −45°", () => {
    const at = lowpassBode(FC, R, C);
    expect(at.db).toBeCloseTo(-10 * Math.log10(2), 9);
    expect(at.db).toBeCloseTo(-3.0103, 4);
    expect(at.deg).toBeCloseTo(-45, 9);
  });

  it("una década por debajo de fc casi no atenúa (−0,0432 dB) y la fase es −5,71°", () => {
    const below = lowpassBode(FC / 10, R, C);
    expect(below.db).toBeCloseTo(-0.0432, 4);
    expect(below.deg).toBeCloseTo(-5.7106, 4);
  });

  it("una década por encima de fc atenúa −20,04 dB y la fase es −84,29°", () => {
    const above = lowpassBode(10 * FC, R, C);
    expect(above.db).toBeCloseTo(-20.0432, 4);
    expect(above.deg).toBeCloseTo(-84.2894, 4);
  });

  it("dos décadas por encima de fc, la curva real está en −40 dB (la asíntota)", () => {
    expect(lowpassBode(100 * FC, R, C).db).toBeCloseTo(-40, 2);
  });

  it("por encima de fc la pendiente tiende a −20 dB por década", () => {
    const slope = lowpassBode(1000 * FC, R, C).db - lowpassBode(100 * FC, R, C).db;
    expect(slope).toBeCloseTo(-20, 2);
  });

  it("en continua la ganancia es 0 dB y la fase 0°", () => {
    const dc = lowpassBode(0, R, C);
    expect(dc.db).toBeCloseTo(0, 12);
    expect(dc.deg).toBeCloseTo(0, 12);
  });

  it("la fase nunca pasa de 0° a −90°: tiende a −90° sin llegar", () => {
    expect(lowpassBode(1e9, R, C).deg).toBeGreaterThan(-90);
    expect(lowpassBode(1e9, R, C).deg).toBeLessThan(-89.99);
  });
});

describe("visor de Bode: la serie y el formato", () => {
  it("la serie cubre la ventana fija de 0,1 Hz a 100 MHz, con frecuencias crecientes", () => {
    const series = bodeSeries(R, C, 80);
    expect(series).toHaveLength(81);
    expect(series[0]?.hz).toBeCloseTo(BODE_F_MIN, 12);
    expect(series.at(-1)?.hz).toBeCloseTo(BODE_F_MAX, 4);
    expect(series.every((p, i) => i === 0 || p.hz > (series[i - 1]?.hz ?? 0))).toBe(true);
  });

  it("formatea frecuencias en Hz, kHz y MHz con coma decimal", () => {
    expect(formatHz(0.1)).toBe("0,1 Hz");
    expect(formatHz(159.15)).toBe("159 Hz");
    expect(formatHz(1.5e6)).toBe("1,5 MHz");
  });

  it("formatea dB y grados con coma decimal", () => {
    expect(formatDb(-3.0103)).toBe("-3,01 dB");
    expect(formatDeg(-45)).toBe("-45,0°");
  });
});
