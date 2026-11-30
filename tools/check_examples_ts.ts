// Comprueba los bloques ```ts y ```tsx de cada capítulo: primero los tipos con tsc y después,
// solo los ```ts, la salida al ejecutarlos con Node (que borra los tipos), como el de JavaScript.
//
// Uso: node tools/check_examples_ts.ts <node> <tsc> <archivos.md...>
// Cada bloque es un módulo completo en un directorio temporal del capítulo (dentro de
// tools/typescript/.work, para que encuentre los tipos de tools/typescript/node_modules).
// Directivas en las primeras líneas del bloque:
//   // archivo: <ruta>   no se ejecuta: se escribe (sin esta línea) para que otros lo importen
//   // node: <opciones>  opciones para Node
//   // tsc: <opciones>   opciones para tsc, además de las de BASE_TSC_FLAGS
//   // solo-tipos        se comprueban los tipos pero no se ejecuta (enum, JSX...)
// Un "// error: TS2322" al final de una línea dice que tsc debe dar ese error en esa línea;
// cualquier otro error de tipos es un fallo. Termina con código 1 si algún capítulo falla.
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { basename, dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import {
  HARNESS,
  HARNESS_FILE,
  instrumentLine,
  resolveNode,
  runScript,
  safeRelativePath,
  writeAuxFile,
} from "./check_examples_js.ts";
import {
  compareErrors,
  countTsFences,
  type Diagnostic,
  type Directives,
  expectedErrors,
  extractTsBlocks,
  parseDiagnostics,
  parseDirectives,
  type TsBlock,
  uncheckedMarks,
} from "./ts_blocks.ts";

export const BASE_TSC_FLAGS = [
  ...["--ignoreConfig", "--noEmit", "--pretty", "false", "--strict", "--skipLibCheck"],
  ...["--target", "esnext", "--module", "nodenext", "--lib", "esnext,dom", "--types", "node"],
  ...["--jsx", "react-jsx", "--allowImportingTsExtensions", "--verbatimModuleSyntax", "--erasableSyntaxOnly"],
];
const WORK_ROOT = join(dirname(fileURLToPath(import.meta.url)), "typescript", ".work");
const TSC_TIMEOUT_MS = 120_000;
// Código que tsc puede comprobar por sí solo (los .d.ts los salta --skipLibCheck).
const AUX_CODE = /(?<!\.d)\.(ts|tsx|mts|cts)$/;
const USAGE = "Uso: node tools/check_examples_ts.ts <node> <tsc> <archivos.md...>\n";

interface Unit {
  index: number;
  name: string;
  code: string;
  directives: Directives;
  runnable: boolean;
}

interface TscResult {
  diagnostics: Diagnostic[];
  problems: string[];
}

// Pasa tsc sobre un fichero. Que tsc muera sin decir nada (señal, falta de memoria) es un fallo,
// no un "sin errores".
function runTsc(tsc: string, workdir: string, file: string, flags: string[]): TscResult {
  const run = spawnSync(tsc, [...BASE_TSC_FLAGS, ...flags, file], { cwd: workdir, encoding: "utf8", timeout: TSC_TIMEOUT_MS });
  if (run.error !== undefined) return { diagnostics: [], problems: [`ERROR tsc: ${run.error.message}`] };
  const { diagnostics, other } = parseDiagnostics(`${run.stdout}\n${run.stderr}`);
  const problems = other.map((line) => `ERROR tsc: ${line}`);
  const silent = diagnostics.length === 0 && other.length === 0;
  if (run.status === null || (run.status !== 0 && silent)) {
    problems.push(`ERROR tsc: terminó sin diagnósticos (${run.signal ?? `código ${String(run.status)}`}) con ${file}`);
  }
  return { diagnostics, problems };
}

const foreignErrors = (diagnostics: Diagnostic[], own: string): string[] =>
  diagnostics
    .filter((diagnostic) => diagnostic.file !== own)
    .map((d) => `ERROR DE TIPOS en ${d.file} línea ${d.line}: ${d.code} ${d.message}`);

function typecheck(tsc: string, workdir: string, unit: Unit): string[] {
  writeFileSync(join(workdir, unit.name), unit.code);
  const { diagnostics, problems } = runTsc(tsc, workdir, unit.name, unit.directives.tsc);
  const own = diagnostics.filter((diagnostic) => diagnostic.file === unit.name);
  return [...problems, ...compareErrors(unit.index, expectedErrors(unit.code), own), ...foreignErrors(diagnostics, unit.name)];
}

// Un archivo auxiliar de código se comprueba aunque ningún bloque lo importe. Sus errores salen en
// su propia ruta (la línea es la del fichero, sin la de la directiva).
function checkAuxFile(tsc: string, workdir: string, target: string, index: number): string[] {
  if (!AUX_CODE.test(target)) return [];
  const { diagnostics, problems } = runTsc(tsc, workdir, target, []);
  return [...problems.map((problem) => `${problem} (bloque ${index})`), ...foreignErrors(diagnostics, "")];
}

function instrument(code: string): { source: string; checkedLines: number[] } {
  const checkedLines: number[] = [];
  const lines = code.split("\n").map((line, index) => {
    const instrumented = instrumentLine(line, index + 1);
    if (instrumented === null) return line;
    checkedLines.push(index + 1);
    return instrumented;
  });
  return { source: lines.join("\n"), checkedLines };
}

function checkBlock(node: string, tsc: string, workdir: string, unit: Unit): string[] {
  const problems = typecheck(tsc, workdir, unit);
  if (unit.runnable) {
    const { source, checkedLines } = instrument(unit.code);
    problems.push(...runScript(node, workdir, unit.index, { name: unit.name, source, flags: unit.directives.node, checkedLines }));
  }
  return problems;
}

function prepareWorkdir(): string {
  mkdirSync(WORK_ROOT, { recursive: true });
  const workdir = mkdtempSync(join(WORK_ROOT, "chk-ts-"));
  writeFileSync(join(workdir, HARNESS_FILE), HARNESS);
  writeFileSync(join(workdir, "package.json"), '{ "type": "module" }\n');
  return workdir;
}

// Cada bloque es un programa aparte para tsc: así una declaración global (declare module,
// declare global, /// <reference>) de un bloque no oculta los errores de los demás. Los archivos
// auxiliares se escriben en orden, de modo que cada bloque ve los que había hasta él.
function runChapter(node: string, tsc: string, blocks: TsBlock[]): string[] {
  const problems: string[] = [];
  let workdir: string | null = null;
  // Auxiliares escritos y aún sin comprobar: se comprueban antes de sobrescribirlos y al final.
  const auxiliary = new Map<string, number>();
  const checkAux = (target: string, dir: string): void => {
    const owner = auxiliary.get(target);
    if (owner !== undefined) problems.push(...checkAuxFile(tsc, dir, target, owner));
    auxiliary.delete(target);
  };
  try {
    workdir = prepareWorkdir();
    for (const [index, block] of blocks.entries()) {
      const directives = parseDirectives(block.code);
      const runnable = block.lang === "ts" && !directives.typesOnly && directives.file === null;
      problems.push(...uncheckedMarks(index, block.code, runnable, directives.file !== null));
      if (directives.file === null) {
        const unit = { index, name: `bloque-${index}.${block.lang}`, code: block.code, directives, runnable };
        problems.push(...checkBlock(node, tsc, workdir, unit));
        continue;
      }
      const target = safeRelativePath(directives.file);
      if (target === null) {
        problems.push(`ERROR bloque ${index}: ruta no permitida ${directives.file}`);
        continue;
      }
      checkAux(target, workdir);
      problems.push(...writeAuxFile(join(workdir, target), block.code.split("\n").slice(1).join("\n"), index));
      auxiliary.set(target, index);
    }
    for (const target of [...auxiliary.keys()]) checkAux(target, workdir);
  } finally {
    if (workdir !== null) rmSync(workdir, { recursive: true, force: true });
  }
  return [...new Set(problems)];
}

export function checkChapter(node: string, tsc: string, chapter: string): boolean {
  let markdown: string;
  try {
    markdown = readFileSync(chapter, "utf8");
  } catch (error) {
    console.error(`== ${basename(chapter)}: no se ha podido leer`, error);
    return false;
  }
  const blocks = extractTsBlocks(markdown);
  const fences = countTsFences(markdown);
  const problems = [
    ...(fences === blocks.length ? [] : [`SIN EXTRAER ${fences - blocks.length} bloques ts (sangrados o con texto tras la valla)`]),
    ...runChapter(node, tsc, blocks),
  ];
  const ok = problems.length === 0;
  process.stdout.write(`== ${basename(chapter)}: ${blocks.length} bloques -> ${ok ? "OK" : "FALLO"}\n`);
  for (const problem of problems) process.stdout.write(`   ${problem}\n`);
  return ok;
}

export function main(argv: string[]): number {
  const [nodeName, tscName, ...chapters] = argv;
  if (nodeName === undefined || tscName === undefined || chapters.length === 0) {
    process.stderr.write(USAGE);
    return 2;
  }
  const node = resolveNode(nodeName);
  // Los bloques se comprueban desde su directorio temporal: una ruta relativa dejaría de valer.
  const tsc = tscName.includes("/") ? resolve(tscName) : tscName;
  if (node === null || spawnSync(tsc, ["--version"]).status !== 0) {
    process.stderr.write(`No se encuentra Node (${nodeName}) o tsc (${tscName})\n`);
    return 2;
  }
  const results = chapters.map((chapter) => checkChapter(node, tsc, chapter));
  return results.every(Boolean) ? 0 : 1;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  process.exitCode = main(process.argv.slice(2));
}
