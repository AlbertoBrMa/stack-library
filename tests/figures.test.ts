import { mkdir, mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { BuildError } from "../src/lib/errors";
import { renderChapter } from "../src/lib/markdown/render";
import { prefixIds, prepareSvg } from "../src/lib/markdown/svg";

const SVG = `<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="400pt" height="200pt" viewBox="0 0 400 200">
  <defs><marker id="m"><path d="M0 0"/></marker><clipPath id="c"><rect width="1" height="1"/></clipPath></defs>
  <path marker-end="url(#m)" clip-path="url('#c')" mask="url(#otro)" d="M0 0 L10 10"/>
  <text x="10" y="20">Etiqueta interna</text>
</svg>`;

let dir = "";
let chapter = "";

beforeAll(async () => {
  dir = await mkdtemp(path.join(tmpdir(), "figuras-"));
  await mkdir(path.join(dir, "chapters"));
  await mkdir(path.join(dir, "figures"));
  await writeFile(path.join(dir, "figures", "01-bus.svg"), SVG);
  await writeFile(path.join(dir, "figures", "01-roto.svg"), "<svg><text>sin viewBox</text></svg>");
  await writeFile(path.join(dir, "figures", "01-script.svg"), '<svg viewBox="0 0 1 1"><script>x()</script></svg>');
  chapter = path.join(dir, "chapters", "01-cap.md");
});

afterAll(async () => {
  await rm(dir, { recursive: true, force: true });
});

function render(body: string): ReturnType<typeof renderChapter> {
  return renderChapter(chapter, `# Capítulo\n\n## Sección\n\n${body}\n`);
}

describe("figuras en los capítulos", () => {
  it("inserta el SVG en línea, accesible y con pie", async () => {
    const out = await render('Antes.\n\n![CPU unida a la memoria por un bus](figures/01-bus.svg "El bus")\n\nDespués.');
    expect(out.html).toContain('<figure class="fig" data-alt="CPU unida a la memoria por un bus" style="--fig-w: 400px">');
    expect(out.html).toContain('<svg role="img" aria-label="CPU unida a la memoria por un bus"');
    expect(out.html).toContain("<figcaption>El bus</figcaption>");
    expect(out.html).not.toContain("<?xml");
    expect(out.html).not.toMatch(/<svg[^>]*\swidth=/);
    expect(out.html).not.toContain("<img");
  });

  it("en la búsqueda y en Preguntar la figura cuenta como su descripción", async () => {
    const out = await render("Antes.\n\n![CPU y memoria](figures/01-bus.svg)\n\nDespués.");
    expect(out.sections[0]?.text).toBe("Antes. [Figura: CPU y memoria] Después.");
    expect(out.sections[0]?.text).not.toContain("Etiqueta interna");
  });

  it("numera los ids de cada figura para que no choquen", async () => {
    const out = await render("![Una](figures/01-bus.svg)\n\n![Otra](figures/01-bus.svg)");
    expect(out.html).toContain('id="fig1-m"');
    expect(out.html).toContain('id="fig2-m"');
    expect(out.html).toContain("url(#fig2-c)");
  });

  it.each([
    ["![x](https://example.com/a.svg)", /es externa/],
    ["![x](../otro/figures/a.svg)", /tiene que ser un \.svg de figures\//],
    ["![x](figures/a.png)", /tiene que ser un \.svg/],
    ["![](figures/01-bus.svg)", /necesita un texto alternativo/],
    ["Texto ![x](figures/01-bus.svg) en medio", /sola en su párrafo/],
    ["![x](figures/01-nada.svg)", /no existe/],
    ["![x](figures/01-roto.svg)", /no es un SVG válido: .*viewBox/],
    ["![x](figures/01-script.svg)", /no es un SVG válido: .*<script>/],
    ['<p><img src="figures/01-bus.svg"></p>', /en HTML no está permitido/],
  ])("falla el build, empezando por el .md: %s", async (body, problem) => {
    await expect(render(body)).rejects.toThrow(BuildError);
    await expect(render(body)).rejects.toThrow(new RegExp(`^${chapter.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}: `));
    await expect(render(body)).rejects.toThrow(problem);
  });
});

describe("prepareSvg", () => {
  it("toma el ancho del viewBox y quita el tamaño fijo", () => {
    const { markup, width } = prepareSvg(SVG, 'Con "comillas"', "f-");
    expect(width).toBe(400);
    expect(markup.startsWith('<svg role="img" aria-label="Con &quot;comillas&quot;" xmlns=')).toBe(true);
    expect(markup).not.toContain('height="200pt"');
  });

  it("solo cambia las referencias a ids del propio SVG", () => {
    const out = prefixIds(SVG, "f-");
    expect(out).toContain('marker-end="url(#f-m)"');
    expect(out).toContain('clip-path="url(#f-c)"');
    expect(out).toContain('mask="url(#otro)"');
  });

  it.each([
    ['<g/onload="x()"></g>', /atributo onload/],
    ['<g fill="x"onclick="x()"></g>', /atributo onclick/],
    ['<use href="#m"/>', /elementos <use>/],
    ['<a href="java&#115;cript:x()"><text>a</text></a>', /elementos <a>/],
    ['<path xlink:href="#m"/>', /atributo xlink:href/],
    ['<style>@import url(http://x)</style>', /elementos <style>/],
    ['<rect><set attributeName="fill" to="red"/></rect>', /elementos <set>/],
    ['<rect fill="url(http://x/a.svg#p)"/>', /no es un id de la propia figura/],
    ['<rect style="fill:url(data:image/png;base64,AAAA)"/>', /no es un id de la propia figura/],
    ['<rect style="fill:&#117;rl(x)"/>', /entidades/],
    ["<!-- comentario --><rect/>", /no se puede leer/],
  ])("rechaza lo que no está en la lista blanca: %s", (inner, problem) => {
    const raw = `<svg viewBox="0 0 1 1">${inner}</svg>`;
    expect(() => prepareSvg(raw, "x", "f-")).toThrow(problem);
  });
});
