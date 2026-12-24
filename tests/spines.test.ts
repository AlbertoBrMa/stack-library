import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import {
  contrastRatio,
  mixHex,
  plannedGeometry,
  SPINE_HIGHLIGHT,
  SPINE_INK,
  SPINE_WIDTH,
  spineColors,
  spineGeometry,
  spineWidth,
  stableHash,
} from "../src/lib/spines";

const MIN_CONTRAST = 4.5;
const DEFAULT_COLOR = "#2b5b84";

function bookColors(): [string, string][] {
  return readdirSync("books")
    .filter((dir) => existsSync(join("books", dir, "book.json")))
    .map((dir) => {
      const meta = JSON.parse(readFileSync(join("books", dir, "book.json"), "utf8")) as { color?: string };
      return [dir, meta.color ?? DEFAULT_COLOR];
    });
}

describe("geometría de los lomos", () => {
  it("el grosor crece con las páginas y respeta el mínimo y el máximo", () => {
    expect(spineWidth(0)).toBe(SPINE_WIDTH.min);
    expect(spineWidth(100_000)).toBe(SPINE_WIDTH.max);
    expect(spineWidth(400)).toBeLessThan(spineWidth(600));
  });

  it("es determinista: el mismo libro da siempre la misma altura y acabado", () => {
    expect(stableHash("python")).toBe(stableHash("python"));
    expect(spineGeometry("python", 386)).toEqual(spineGeometry("python", 386));
    expect(plannedGeometry("Next.js")).toEqual(plannedGeometry("Next.js"));
  });

  it("no todos los libros tienen la misma altura", () => {
    const heights = new Set(bookColors().map(([id]) => spineGeometry(id, 400).heightFactor));
    expect(heights.size).toBeGreaterThan(2);
  });
});

describe("colores de los lomos", () => {
  it("mezcla en sRGB como color-mix", () => {
    expect(mixHex("#ffffff", "#000000", 0.5)).toBe("#808080");
    expect(contrastRatio("#000000", "#ffffff")).toBeCloseTo(21, 5);
  });

  it.each(bookColors())("el título del lomo de «%s» tiene contraste suficiente (%s)", (_id, color) => {
    const cloth = spineColors(color);
    expect(contrastRatio(SPINE_INK.light, mixHex(cloth.light, "#ffffff", SPINE_HIGHLIGHT))).toBeGreaterThanOrEqual(MIN_CONTRAST);
    expect(contrastRatio(SPINE_INK.dark, mixHex(cloth.dark, "#ffffff", SPINE_HIGHLIGHT))).toBeGreaterThanOrEqual(MIN_CONTRAST);
  });
});
