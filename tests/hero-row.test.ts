import { describe, expect, it } from "vitest";
import { HERO_ROW, heroRowUnits } from "../src/lib/hero-row";

const spine = (width: number, heightFactor = 1) => ({ width, heightFactor });

describe("ancho de la balda del héroe", () => {
  it("con pocos libros se queda en el mínimo", () => {
    expect(heroRowUnits({ upright: [spine(40)], lying: [] })).toBe(714);
  });

  it("suma los lomos de pie, el inclinado y la pila, con holgura", () => {
    const upright = Array.from({ length: 12 }, () => spine(60));
    const leaning = spine(50, 0.9);
    const lying = [spine(50, 0.9), spine(50, 1)];
    const r = HERO_ROW;
    const lean = 50 * r.wScale + r.gap + r.bookH * 0.9 * (r.leanMargin + Math.sin((8 * Math.PI) / 180));
    const raw = r.bookend + 12 * (60 * r.wScale + r.gap) + lean + r.lyingH * 1 + r.stackMargins;
    expect(heroRowUnits({ upright, leaning, lying })).toBe(Math.ceil(raw * r.slack));
  });

  it("un libro más ensancha la fila", () => {
    const base = { upright: Array.from({ length: 16 }, () => spine(60)), lying: [] };
    const more = { upright: [...base.upright, spine(60)], lying: [] };
    expect(heroRowUnits(more)).toBeGreaterThan(heroRowUnits(base));
  });
});
