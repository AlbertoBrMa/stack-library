import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, describe, expect, it, vi } from "vitest";
import { extractBlocks, instrumentLine, main, prepareBlock } from "../tools/check_examples_js.ts";

const FENCE = "```";

function writeChapter(...blocks: string[]): string {
  const dir = mkdtempSync(join(tmpdir(), "chk-js-test-"));
  const chapter = join(dir, "01-test.md");
  const body = blocks.map((block) => `${FENCE}js\n${block}\n${FENCE}\n`).join("\n");
  writeFileSync(chapter, `# T\n\n${body}`);
  return chapter;
}

function runMain(chapter: string): { code: number; out: string } {
  const chunks: string[] = [];
  const spy = vi.spyOn(process.stdout, "write").mockImplementation((chunk: string | Uint8Array) => {
    chunks.push(String(chunk));
    return true;
  });
  const code = main([process.execPath, chapter]);
  spy.mockRestore();
  return { code, out: chunks.join("") };
}

afterEach(() => {
  vi.restoreAllMocks();
});

describe("instrumentación", () => {
  it("envuelve solo los console.log de una línea con su salida esperada", () => {
    expect(instrumentLine('  console.log(1 + 1); // => 2', 4)).toBe('  __chk__(4, "2", () => console.log(1 + 1));');
    expect(instrumentLine("console.log(x)", 1)).toBeNull();
  });

  it("reconoce los bloques de archivo y las opciones de Node", () => {
    expect(prepareBlock("// archivo: lib/a.mjs\nexport const a = 1;").file).toBe("lib/a.mjs");
    expect(prepareBlock("// node: --expose-gc\ngc();").flags).toEqual(["--expose-gc"]);
  });

  it("solo extrae los bloques js, no los javascript", () => {
    const md = `${FENCE}js\nconsole.log(1);\n${FENCE}\n${FENCE}javascript\nno se ejecuta\n${FENCE}\n`;
    expect(extractBlocks(md)).toEqual(["console.log(1);"]);
  });
});

describe("comprobación de capítulos", { timeout: 30_000 }, () => {
  it("pasa cuando las salidas coinciden, también dentro de callbacks", () => {
    const chapter = writeChapter(
      'console.log({ a: 1 }); // => { a: 1 }',
      'setTimeout(() => {\n  console.log("tarde"); // => tarde\n}, 0);',
    );
    expect(runMain(chapter).code).toBe(0);
  });

  it("falla si la salida no coincide o si un console.log comprobado no llega a ejecutarse", () => {
    const { code, out } = runMain(writeChapter("console.log(2); // => 3", "if (false) {\n  console.log(1); // => 1\n}"));
    expect(code).toBe(1);
    expect(out).toContain('MISMATCH bloque 0 línea 1 | esperado: "3" | obtenido: "2"');
    expect(out).toContain("NO EJECUTADO bloque 1 línea 2");
  });

  it("falla si un bloque lanza o si hay expectativas que no se pueden comprobar", () => {
    const { code, out } = runMain(writeChapter('throw new Error("roto");', "console.log(\n  1,\n); // => 1"));
    expect(code).toBe(1);
    expect(out).toContain("ERROR bloque 0");
    expect(out).toContain("SIN COMPROBAR bloque 1: ); // => 1");
  });

  it("deja importar los bloques de archivo desde los bloques ejecutables", () => {
    const chapter = writeChapter(
      "// archivo: lib/doble.mjs\nexport const doble = (n) => n * 2;",
      'import { doble } from "./lib/doble.mjs";\nconsole.log(doble(21)); // => 42',
    );
    expect(runMain(chapter).code).toBe(0);
  });

  it("escribe los bloques de archivo sin la línea de la directiva, para que valga JSON", () => {
    const chapter = writeChapter(
      '// archivo: datos.json\n{ "n": 7 }',
      'import datos from "./datos.json" with { type: "json" };\nconsole.log(datos.n); // => 7',
    );
    expect(runMain(chapter).code).toBe(0);
  });

});

describe("casos que no pueden darse por buenos", { timeout: 30_000 }, () => {
  it("no da por bueno un capítulo con finales de línea CRLF ni bloques que no puede extraer", () => {
    const dir = mkdtempSync(join(tmpdir(), "chk-js-test-"));
    const crlf = join(dir, "01-crlf.md");
    writeFileSync(crlf, `# T\r\n\r\n${FENCE}js\r\nconsole.log(1); // => 2\r\n${FENCE}\r\n`);
    expect(runMain(crlf).out).toContain('obtenido: "1"');
    const nested = join(dir, "02-nested.md");
    writeFileSync(nested, `# T\n\n!!! nota "x"\n    ${FENCE}js\n    console.log(1); // => 2\n    ${FENCE}\n`);
    const { code, out } = runMain(nested);
    expect(code).toBe(1);
    expect(out).toContain("SIN EXTRAER 1 bloques js");
  });

  it("no envuelve líneas con await o con dos console.log: las marca sin comprobar", () => {
    expect(instrumentLine("console.log(await x); // => 1", 1)).toBeNull();
    const { out } = runMain(writeChapter("console.log(1), console.log(2); // => 1"));
    expect(out).toContain("SIN COMPROBAR bloque 0");
  });

  it("rechaza argumentos incorrectos y rutas que salen del directorio", () => {
    expect(main([])).toBe(2);
    expect(main(["no-existe-este-node", "x.md"])).toBe(2);
    expect(runMain(writeChapter("// archivo: ../fuera.mjs\nexport {};")).out).toContain("ruta no permitida");
    expect(runMain(writeChapter("// archivo: chk-harness.mjs\nexport {};")).out).toContain("ruta no permitida");
  });
});
