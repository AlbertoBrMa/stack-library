import { describe, expect, it } from "vitest";
import {
  formatFarads,
  formatOhms,
  formatTime,
  logSlider,
  quantize,
  rcSeries,
  rcVoltage,
  SETTLE_TAU,
  timeConstant,
  VISOR_RC_T_MAX,
  VISOR_RC_T_MIN,
  VISOR_RC_VS,
} from "../src/lib/visor-rc";

describe("visor RC: la curva del condensador", () => {
  it("la constante de tiempo es R·C", () => {
    expect(timeConstant(1e3, 1e-6)).toBeCloseTo(1e-3, 12);
  });

  it("en un τ, la carga hace el 63 % del camino y la descarga queda el 37 %", () => {
    const tau = timeConstant(1e3, 1e-6);
    expect(rcVoltage(tau, 1e3, 1e-6, "carga") / VISOR_RC_VS).toBeCloseTo(1 - Math.exp(-1), 12);
    expect(rcVoltage(tau, 1e3, 1e-6, "descarga") / VISOR_RC_VS).toBeCloseTo(Math.exp(-1), 12);
  });

  it("al empezar, la carga está en 0 V y la descarga en 5 V", () => {
    expect(rcVoltage(0, 1e3, 1e-6, "carga")).toBe(0);
    expect(rcVoltage(0, 1e3, 1e-6, "descarga")).toBe(VISOR_RC_VS);
  });

  it("en 5τ la carga ya ha hecho el 99 % (el libro lo dice así)", () => {
    expect(rcVoltage(5e-3, 1e3, 1e-6, "carga") / VISOR_RC_VS).toBeGreaterThan(0.99);
  });

  it("llegar al 99 % cuesta ln(100)·τ", () => {
    expect(SETTLE_TAU).toBeCloseTo(4.605, 3);
    const tau = timeConstant(10e3, 100e-6);
    expect(rcVoltage(SETTLE_TAU * tau, 10e3, 100e-6, "carga") / VISOR_RC_VS).toBeCloseTo(0.99, 6);
  });

  it("la serie cubre la ventana fija del eje, con tiempos crecientes", () => {
    const series = rcSeries(1e3, 1e-6, "carga", 50);
    expect(series).toHaveLength(51);
    expect(series[0]?.t).toBeCloseTo(VISOR_RC_T_MIN, 12);
    expect(series.at(-1)?.t).toBeCloseTo(VISOR_RC_T_MAX, 6);
    expect(series.every((p, i) => i === 0 || p.t > (series[i - 1]?.t ?? 0))).toBe(true);
  });

  it("al cambiar τ la curva se desplaza: con más τ, a un mismo instante la tensión es menor", () => {
    const fast = rcSeries(1e3, 1e-6, "carga", 100);
    const slow = rcSeries(1e6, 1e-6, "carga", 100);
    const at = (points: typeof fast, t: number) => points.reduce((best, p) => (Math.abs(p.t - t) < Math.abs(best.t - t) ? p : best));
    expect(at(fast, 1e-2).v).toBeGreaterThan(at(slow, 1e-2).v);
  });
});

describe("visor RC: deslizadores, cuantización y formatos", () => {
  it("los deslizadores van en escala logarítmica", () => {
    expect(logSlider(0, 3, 6)).toBeCloseTo(1e3, 6);
    expect(logSlider(0.5, 3, 6)).toBeCloseTo(10 ** 4.5, 3);
    expect(logSlider(1, 3, 6)).toBeCloseTo(1e6, 3);
  });

  it("cuantiza a tres cifras: lo que se muestra es lo que se calcula", () => {
    expect(quantize(Math.pow(10, 4.5))).toBe(31600);
    expect(quantize(2.2e-3)).toBeCloseTo(2.2e-3, 15);
  });

  it("formatea resistencias intermedias sin decimales largos", () => {
    expect(formatOhms(quantize(10 ** 4))).toBe("10 kΩ");
    expect(formatOhms(quantize(10 ** 4.5))).toBe("31,6 kΩ");
    expect(formatOhms(1e6)).toBe("1 MΩ");
  });

  it("formatea capacidades intermedias", () => {
    expect(formatFarads(quantize(2.2e-3))).toBe("2,2 mF");
    expect(formatFarads(1e-6)).toBe("1 µF");
    expect(formatFarads(100e-9)).toBe("100 nF");
    expect(formatFarads(47e-9)).toBe("47 nF");
  });

  it("formatea tiempos con coma decimal y la unidad adecuada", () => {
    expect(formatTime(1e-3)).toBe("1,00 ms");
    expect(formatTime(0.5)).toBe("500 ms");
    expect(formatTime(1)).toBe("1,00 s");
    expect(formatTime(120)).toBe("2,0 min");
  });

  it("no se sale de la unidad al redondear en el límite", () => {
    expect(formatTime(0.9996)).toBe("1,00 s");
    expect(formatTime(59.97)).toBe("1,0 min");
  });
});
