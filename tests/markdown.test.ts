import { describe, expect, it } from "vitest";
import { BuildError } from "../src/lib/errors";
import { preprocessMarkdown, splitTitle } from "../src/lib/markdown/preprocess";
import { renderChapter } from "../src/lib/markdown/render";

describe("splitTitle", () => {
  it("separa el título del cuerpo", () => {
    expect(splitTitle("c.md", "\n# Título\n\nTexto")).toEqual({ title: "Título", body: "\nTexto" });
    expect(splitTitle("c.md", "# Dependencias con `yield`\n").title).toBe("Dependencias con yield");
    expect(splitTitle("c.md", "# Ámbitos y *closures* y **más**").title).toBe("Ámbitos y closures y más");
    expect(splitTitle("c.md", "# `__slots__` y a * b").title).toBe("__slots__ y a * b");
    expect(splitTitle("c.md", "# Parámetros *args y **kwargs").title).toBe("Parámetros *args y **kwargs");
    expect(splitTitle("c.md", "# `*args` y `**kwargs`, 2 ** 3 y a*b*c").title).toBe("*args y **kwargs, 2 ** 3 y a*b*c");
  });

  it("falla diciendo qué archivo revisar si falta el título", () => {
    expect(() => splitTitle("cap.md", "## Sección")).toThrow(BuildError);
    expect(() => splitTitle("cap.md", "## Sección")).toThrow(/^cap\.md: /);
  });
});

describe("preprocessMarkdown", () => {
  it("convierte las notas de Python-Markdown en un div con título", () => {
    const out = preprocessMarkdown('!!! nota "Ojo <aquí>"\n    Línea 1\n\n    Línea 2\n\nFuera');
    expect(out).toContain('<div class="admonition nota">');
    expect(out).toContain('<p class="admonition-title">Ojo &lt;aquí&gt;</p>');
    expect(out).toMatch(/Línea 1\n\nLínea 2\n\n<\/div>/);
    expect(out.trimEnd().endsWith("Fuera")).toBe(true);
  });

  it("no toca los !!! dentro de un bloque de código", () => {
    const source = '```text\n!!! nota "x"\n    y\n```';
    expect(preprocessMarkdown(source)).toBe(source);
  });

  it("solo cierra una valla con el mismo marcador y longitud", () => {
    const source = '````md\n```\n!!! nota "x"\n    y\n````\n\n```py\n~~~\n!!! nota "z"\n```';
    expect(preprocessMarkdown(source)).toBe(source);
  });

  it("quita markdown=\"1\" de los <details>", () => {
    expect(preprocessMarkdown('<details class="ej" markdown="1">')).toBe('<details class="ej">');
  });

  it("convierte el código en línea de un <summary> en <code> escapado", () => {
    expect(preprocessMarkdown("<summary>1. ¿Por qué `receive()` y `list[int] < 3`?</summary>")).toBe(
      "<summary>1. ¿Por qué <code>receive()</code> y <code>list[int] &lt; 3</code>?</summary>",
    );
    expect(preprocessMarkdown("```\n<summary>`x`</summary>\n```")).toBe("```\n<summary>`x`</summary>\n```");
  });
});

describe("renderChapter", () => {
  const source = [
    "# Capítulo",
    "",
    "Intro.",
    "",
    "## ¿Qué es `is`?",
    "",
    "```python",
    "print(1)  # => 1",
    "```",
    "",
    "## Resumen",
    "",
    "- uno",
    "",
    "## Resumen",
    "",
    '<details class="ej" markdown="1">',
    "<summary>1. Pregunta</summary>",
    "",
    "Solución con **negrita**.",
    "</details>",
  ].join("\n");

  it("envuelve cada ## en una sección con id estable y sin tildes", async () => {
    const chapter = await renderChapter("c.md", source);
    expect(chapter.title).toBe("Capítulo");
    expect(chapter.sections.map((s) => s.slug)).toEqual(["que-es-is", "resumen", "resumen-2"]);
    expect(chapter.html).toContain('<section class="sec" id="que-es-is" data-title="¿Qué es is?">');
    expect(chapter.html).toContain('<button type="button" class="ask-btn">Preguntar</button>');
    expect(chapter.introText).toBe("Intro.");
  });

  it("resalta el código en tiempo de generación y procesa Markdown dentro de <details>", async () => {
    const chapter = await renderChapter("c.md", source);
    expect(chapter.html).toContain('class="shiki');
    expect(chapter.html).toContain("--shiki-dark");
    expect(chapter.html).toMatch(/<details class="ej">\s*<summary>1\. Pregunta<\/summary>/);
    expect(chapter.html).toContain("<strong>negrita</strong>");
    expect(chapter.sections[2]?.text).toContain("Solución con negrita.");
  });

  it("no reutiliza los ids fijos de la página", async () => {
    const chapter = await renderChapter("c.md", "# C\n\n## Content\n\nTexto");
    expect(chapter.sections[0]?.slug).toBe("content-2");
  });
});

describe("renderChapter con otros lenguajes", () => {
  it("resalta los bloques avr y arm como C", async () => {
    const block = (lang: string) => renderChapter("c.md", `# T\n\n\`\`\`${lang}\nint main(void) { return 0; }\n\`\`\`\n`);
    const [avr, arm, c, text] = await Promise.all([block("avr"), block("arm"), block("c"), block("text")]);
    expect(avr.html).toBe(c.html);
    expect(arm.html).toBe(c.html);
    expect(avr.html).not.toBe(text.html);
  });
});
