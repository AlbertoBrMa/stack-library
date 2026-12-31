import { describe, expect, it } from "vitest";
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
} from "../src/lib/visor-divisor";

// Valores de referencia calculados con Python (fórmulas exactas) y los del capítulo 8.
describe("visor del divisor: la tensión de salida", () => {
  it("sin carga, con R1 = R2 la salida es la mitad: 9 V dan 4,5 V", () => {
    expect(divisorOutput(VISOR_DIVISOR_V, 1e4, 1e4)).toBeCloseTo(4.5, 12);
  });

  it("con R2 = 2·R1 la salida son dos tercios de la entrada", () => {
    expect(divisorOutput(9, 1e3, 2e3)).toBeCloseTo(6, 12);
    expect(divisorOutput(9, 2e3, 1e3)).toBeCloseTo(3, 12);
  });

  it("los casos límite: R2 = 0 da 0 V y R1 = 0 da toda la tensión", () => {
    expect(divisorOutput(9, 1e4, 0)).toBe(0);
    expect(divisorOutput(9, 0, 1e4)).toBeCloseTo(9, 12);
  });

  it("solo importa la relación: 1 kΩ/3 kΩ y 1 MΩ/3 MΩ dan lo mismo", () => {
    expect(divisorOutput(9, 1e3, 3e3)).toBeCloseTo(6.75, 12);
    expect(divisorOutput(9, 1e6, 3e6)).toBeCloseTo(6.75, 12);
  });

  it("la relación R2/(R1+R2) es la fracción de la entrada que sale", () => {
    expect(divisorRatio(1e4, 1e4)).toBeCloseTo(0.5, 12);
    expect(divisorRatio(1e3, 2e3)).toBeCloseTo(2 / 3, 12);
    expect(divisorOutput(9, 1e3, 2e3)).toBeCloseTo(9 * divisorRatio(1e3, 2e3), 12);
  });
});

describe("visor del divisor: el efecto de carga", () => {
  it("la resistencia de salida es R1 ∥ R2 (5 kΩ con 10k y 10k)", () => {
    expect(parallel(1e4, 1e4)).toBeCloseTo(5e3, 9);
  });

  it("con carga de 100 kΩ la salida baja a 4,286 V (valor del libro)", () => {
    expect(divisorOutput(9, 1e4, 1e4, 1e5)).toBeCloseTo(4.285714, 5);
  });

  it("con carga de 10 kΩ baja a 3 V y con 1 kΩ a 0,75 V (valores del libro)", () => {
    expect(divisorOutput(9, 1e4, 1e4, 1e4)).toBeCloseTo(3, 12);
    expect(divisorOutput(9, 1e4, 1e4, 1e3)).toBeCloseTo(0.75, 12);
  });

  it("la caída por la carga con 10 kΩ es 1,5 V", () => {
    expect(loadDrop(9, 1e4, 1e4, 1e4)).toBeCloseTo(1.5, 12);
  });

  it("cuanto menor es la carga, menor es la salida", () => {
    const values = [1e6, 1e5, 1e4, 1e3].map((load) => divisorOutput(9, 1e4, 1e4, load));
    expect(values.every((v, i) => i === 0 || v < (values[i - 1] ?? Infinity))).toBe(true);
  });
});

describe("visor del divisor: formatos", () => {
  it("la tensión lleva coma decimal y dos cifras", () => {
    expect(formatVolts(4.5)).toBe("4,50 V");
    expect(formatVolts(3)).toBe("3,00 V");
  });

  it("la relación se muestra con dos decimales y en porcentaje", () => {
    expect(formatRatio(2 / 3)).toBe("0,67");
    expect(formatPercent(2 / 3)).toBe("67 %");
    expect(formatPercent(0.5)).toBe("50 %");
  });

  it("las resistencias van de ohmios a megaohmios sin decimales largos", () => {
    expect(formatOhmsAny(100)).toBe("100 Ω");
    expect(formatOhmsAny(5000)).toBe("5 kΩ");
    expect(formatOhmsAny(31600)).toBe("31,6 kΩ");
    expect(formatOhmsAny(1e6)).toBe("1 MΩ");
  });
});
