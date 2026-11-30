import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { afterEach, describe, expect, it, vi } from "vitest";
import { main } from "../tools/check_examples_ts.ts";
import { compareErrors, expectedErrors, extractTsBlocks, parseDiagnostics, parseDirectives } from "../tools/ts_blocks.ts";

const FENCE = "```";
// El tsc de la raíz (el que usa astro check) basta: los tests no dependen de tools/typescript.
const TSC = resolve("node_modules/.bin/tsc");

const tempDirs: string[] = [];

function writeChapter(...blocks: string[]): string {
  const dir = mkdtempSync(join(tmpdir(), "chk-ts-test-"));
  tempDirs.push(dir);
  const chapter = join(dir, "01-test.md");
  const body = blocks.map((block) => (block.startsWith(FENCE) ? block : `${FENCE}ts\n${block}\n${FENCE}\n`)).join("\n");
  writeFileSync(chapter, `# T\n\n${body}`);
  return chapter;
}

function runMain(chapter: string): { code: number; out: string } {
  const chunks: string[] = [];
  const spy = vi.spyOn(process.stdout, "write").mockImplementation((chunk: string | Uint8Array) => {
    chunks.push(String(chunk));
    return true;
  });
  const code = main([process.execPath, TSC, chapter]);
  spy.mockRestore();
  return { code, out: chunks.join("") };
}

afterEach(() => {
  vi.restoreAllMocks();
  for (const dir of tempDirs.splice(0)) rmSync(dir, { recursive: true, force: true });
});

describe("lectura de bloques", () => {
  it("extrae ts y tsx, no typescript", () => {
    const md = `${FENCE}ts\nconst a = 1;\n${FENCE}\n${FENCE}tsx\n<p />;\n${FENCE}\n${FENCE}typescript\nno\n${FENCE}\n`;
    expect(extractTsBlocks(md)).toEqual([
      { lang: "ts", code: "const a = 1;" },
      { lang: "tsx", code: "<p />;" },
    ]);
  });

  it("lee las directivas del principio del bloque", () => {
    expect(parseDirectives("// solo-tipos\n// tsc: --strictNullChecks false\n// node: --expose-gc\nenum A {}")).toEqual({
      file: null,
      node: ["--expose-gc"],
      tsc: ["--strictNullChecks", "false"],
      typesOnly: true,
    });
    expect(parseDirectives("// archivo: lib/a.ts\nexport {};").file).toBe("lib/a.ts");
  });

  it("une las líneas sangradas al diagnóstico anterior y compara con los errores anotados", () => {
    const { diagnostics, other } = parseDiagnostics("a.ts(2,5): error TS2322: Malo.\n  Porque sí.\nerror TS5108: Opción quitada.\n");
    expect(diagnostics).toEqual([{ file: "a.ts", line: 2, code: "TS2322", message: "Malo. Porque sí." }]);
    expect(other).toEqual(["error TS5108: Opción quitada."]);
    expect(compareErrors(0, expectedErrors("x\nconst s: string = 1; // error: TS2322"), diagnostics)).toEqual([]);
    expect(compareErrors(0, new Map(), [...diagnostics, ...diagnostics])).toHaveLength(2);
    expect(compareErrors(0, new Map([[2, ["TS2322"]]]), [...diagnostics, ...diagnostics])).toEqual([
      "ERROR DE TIPOS bloque 0 línea 2: TS2322 Malo. Porque sí.",
    ]);
    expect(compareErrors(0, new Map([[3, ["TS2345"]]]), diagnostics)).toEqual([
      "ERROR DE TIPOS bloque 0 línea 2: TS2322 Malo. Porque sí.",
      "FALTA EL ERROR bloque 0 línea 3: TS2345",
    ]);
  });
});

describe("comprobación de capítulos", { timeout: 60_000 }, () => {
  it("pasa con tipos correctos, errores anotados, archivos importados y salidas que coinciden", () => {
    const chapter = writeChapter(
      'const n: number = 41;\nconsole.log(n + 1); // => 42\nconst s: string = n; // error: TS2322',
      "// archivo: lib/doble.ts\nexport const doble = (n: number): number => n * 2;",
      'import { doble } from "./lib/doble.ts";\nconsole.log(doble(2)); // => 4',
      "// solo-tipos\n// tsc: --erasableSyntaxOnly false\nenum Color { Rojo }\nconsole.log(Color.Rojo);",
    );
    expect(runMain(chapter)).toMatchObject({ code: 0 });
  });

  it("falla con errores de tipos sin anotar, errores anotados que no salen y salidas distintas", () => {
    const { code, out } = runMain(writeChapter('const s: string = 1;\nconst t = 2; // error: TS2322\nconsole.log(t); // => 3'));
    expect(code).toBe(1);
    expect(out).toContain("ERROR DE TIPOS bloque 0 línea 1: TS2322");
    expect(out).toContain("FALTA EL ERROR bloque 0 línea 2: TS2322");
    expect(out).toContain('MISMATCH bloque 0 línea 3 | esperado: "3" | obtenido: "2"');
  });

  it("no da por buenas salidas en bloques que no se ejecutan ni sintaxis que Node no puede borrar", () => {
    const { code, out } = runMain(
      writeChapter(`${FENCE}tsx\nconsole.log(1); // => 1\n${FENCE}\n`, "// tsc: --erasableSyntaxOnly false\nenum E { A }"),
    );
    expect(code).toBe(1);
    expect(out).toContain("SIN COMPROBAR bloque 0: console.log(1); // => 1");
    expect(out).toContain("ERROR bloque 1");
  });

  it("comprueba los archivos auxiliares aunque nadie los importe, también los que se sobrescriben", () => {
    const { code, out } = runMain(
      writeChapter("// archivo: roto.ts\nexport const n: number = 'a';", "// archivo: roto.ts\nexport const n: number = 1;"),
    );
    expect(code).toBe(1);
    expect(out).toContain("ERROR DE TIPOS en roto.ts línea 1: TS2322");
    expect(runMain(writeChapter("// archivo: tipos.d.ts\nexport type T = number;")).code).toBe(0);
  });

  it("rechaza rutas que salen del directorio y argumentos incompletos", () => {
    expect(runMain(writeChapter("// archivo: ../fuera.ts\nexport {};")).out).toContain("ruta no permitida");
    expect(main([process.execPath])).toBe(2);
    expect(main([process.execPath, "no-existe-tsc", "x.md"])).toBe(2);
  });
});
