// Ejecuta los bloques ```js de cada capítulo con Node y comprueba las salidas anotadas con "// =>".
//
// Uso: node tools/check_examples_js.ts <node> <archivos.md...>
// Cada bloque es un programa ESM completo que se ejecuta en su propio proceso, en un directorio
// temporal compartido por los bloques del capítulo. Un bloque cuya primera línea es
// "// archivo: <ruta>" no se ejecuta: se escribe en ese directorio para que otros lo importen.
// "// node: <opciones>" en la primera línea pasa opciones a Node (por ejemplo, --expose-gc).
// Termina con código 1 si algún capítulo falla.
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, dirname, isAbsolute, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";

const JS_BLOCK = /^```js\n(.*?)^```/gms;
// Cualquier valla ```js, también sangrada o con texto detrás: si no se extrae, no se comprueba.
const JS_FENCE = /^\s*```js\b/;
// Lo que no se puede envolver en una función síncrona sin cambiar el programa.
const UNWRAPPABLE = /\bconsole\.log\(|\bawait\b|\byield\b/;
const RESERVED_FILE = /^(chk-|bloque-)/;
const CHECKED_LOG = /^(\s*)console\.log\((.*)\);?\s+\/\/ => (.*)$/;
export const EXPECTATION_MARK = "// =>";
const FILE_DIRECTIVE = /^\/\/ archivo: (\S+)\s*$/;
const FLAGS_DIRECTIVE = /^\/\/ node: (.+)$/;
export const HARNESS_FILE = "chk-harness.mjs";
const RESULT_FILE = "chk-result.json";
const TIMEOUT_MS = 60_000;
const STDERR_TAIL_CHARS = 1500;
const USAGE = "Uso: node tools/check_examples_js.ts <node> <archivos.md...>\n";

// Se carga con --import antes de cada bloque. Captura lo que imprime cada console.log comprobado
// con el mismo formato que console.log (util.format) y, al salir, guarda qué falló y qué no llegó
// a ejecutarse. Un console.log dentro de un callback que nunca se llama cuenta como fallo.
// Los workers heredan --import: solo el hilo principal instala el arnés y escribe el resultado.
export const HARNESS = `
import { format } from "node:util";
import { writeFileSync } from "node:fs";
import { isMainThread } from "node:worker_threads";
const expected = new Set(JSON.parse(process.env.CHK_LINES ?? "[]"));
const ran = new Set();
const fails = [];
globalThis.__chk__ = (line, want, fn) => {
  const original = console.log;
  const out = [];
  console.log = (...args) => { out.push(format(...args)); };
  try { fn(); } finally { console.log = original; }
  ran.add(line);
  const got = out.join("\\n");
  if (got !== want) fails.push({ line, want, got });
};
if (isMainThread) process.on("exit", () => {
  const notRun = [...expected].filter((line) => !ran.has(line));
  writeFileSync(${JSON.stringify(RESULT_FILE)}, JSON.stringify({ fails, notRun }));
});
`;

interface Mismatch {
  line: number;
  want: string;
  got: string;
}

interface BlockResult {
  fails: Mismatch[];
  notRun: number[];
}

export interface PreparedBlock {
  source: string;
  checkedLines: number[];
  flags: string[];
  file: string | null;
}

// Una línea comprobable: un solo console.log, sin await ni yield en sus argumentos.
export function matchChecked(line: string): RegExpExecArray | null {
  const match = CHECKED_LOG.exec(line);
  return match !== null && !UNWRAPPABLE.test(match[2] ?? "") ? match : null;
}

export function instrumentLine(line: string, lineNumber: number): string | null {
  const match = matchChecked(line);
  if (match === null) return null;
  const [, indent = "", args = "", want = ""] = match;
  return `${indent}__chk__(${lineNumber}, ${JSON.stringify(want.trimEnd())}, () => console.log(${args}));`;
}

export function prepareBlock(block: string): PreparedBlock {
  const lines = block.split("\n");
  const first = lines[0] ?? "";
  const file = FILE_DIRECTIVE.exec(first)?.[1] ?? null;
  // La directiva no forma parte del fichero: un package.json con ella no sería JSON válido.
  if (file !== null) return { source: lines.slice(1).join("\n"), checkedLines: [], flags: [], file };
  const flags = FLAGS_DIRECTIVE.exec(first)?.[1]?.trim().split(/\s+/) ?? [];
  const checkedLines: number[] = [];
  const source = lines.map((line, index) => {
    const instrumented = instrumentLine(line, index + 1);
    if (instrumented === null) return line;
    checkedLines.push(index + 1);
    return instrumented;
  });
  return { source: source.join("\n"), checkedLines, flags, file: null };
}

// Un "// =>" fuera de un console.log de una sola línea no se puede comprobar: se trata como fallo.
// En un bloque "// archivo:" no se comprueba nada, así que cualquier "// =>" es un fallo.
export function uncheckedExpectations(blocks: string[]): string[] {
  return blocks.flatMap((block, index) => {
    const isFile = FILE_DIRECTIVE.test(block.split("\n")[0] ?? "");
    return block
      .split("\n")
      .filter((line) => line.includes(EXPECTATION_MARK) && (isFile || matchChecked(line) === null))
      .map((line) => `bloque ${index}: ${line.trim()}`);
  });
}

export function extractBlocks(markdown: string): string[] {
  const text = markdown.replace(/\r\n?/g, "\n");
  return [...text.matchAll(JS_BLOCK)].map((match) => (match[1] ?? "").replace(/\n$/, ""));
}

export function countJsFences(markdown: string): number {
  return markdown.split(/\r?\n/).filter((line) => JS_FENCE.test(line)).length;
}

export function safeRelativePath(file: string): string | null {
  const clean = normalize(file);
  const escapes = clean === ".." || clean.startsWith("../") || clean === ".";
  return isAbsolute(clean) || escapes || RESERVED_FILE.test(clean) ? null : clean;
}

function readResult(workdir: string): BlockResult | null {
  try {
    return JSON.parse(readFileSync(join(workdir, RESULT_FILE), "utf8")) as BlockResult;
  } catch {
    return null;
  }
}

function describeResult(index: number, result: BlockResult): string[] {
  const mismatches = result.fails.map(
    (fail) =>
      `MISMATCH bloque ${index} línea ${fail.line} | esperado: ${JSON.stringify(fail.want)} | obtenido: ${JSON.stringify(fail.got)}`,
  );
  const notRun = result.notRun.map((line) => `NO EJECUTADO bloque ${index} línea ${line}`);
  return [...mismatches, ...notRun];
}

export interface Script {
  name: string;
  source: string;
  flags: string[];
  checkedLines: number[];
}

// Ejecuta un programa con el arnés cargado y devuelve los problemas encontrados.
export function runScript(node: string, workdir: string, index: number, script: Script): string[] {
  writeFileSync(join(workdir, script.name), script.source);
  rmSync(join(workdir, RESULT_FILE), { force: true });
  const run = spawnSync(node, [...script.flags, "--import", `./${HARNESS_FILE}`, script.name], {
    cwd: workdir,
    encoding: "utf8",
    timeout: TIMEOUT_MS,
    env: { ...process.env, CHK_LINES: JSON.stringify(script.checkedLines) },
  });
  const result = readResult(workdir);
  const problems = result === null ? [] : describeResult(index, result);
  if (run.status !== 0 || result === null) {
    const reason = run.error?.message ?? `código ${String(run.status)}`;
    problems.push(`ERROR bloque ${index} (${reason}): ${run.stderr.slice(-STDERR_TAIL_CHARS)}`);
  }
  return problems;
}

function runBlock(node: string, workdir: string, index: number, block: PreparedBlock): string[] {
  return runScript(node, workdir, index, { ...block, name: `bloque-${index}.mjs` });
}

export function writeAuxFile(path: string, source: string, index: number): string[] {
  try {
    mkdirSync(dirname(path), { recursive: true });
    writeFileSync(path, source);
    return [];
  } catch (error) {
    return [`ERROR bloque ${index}: no se puede escribir ${path}: ${String(error)}`];
  }
}

function runChapter(node: string, blocks: string[]): string[] {
  const workdir = mkdtempSync(join(tmpdir(), "chk-js-"));
  try {
    writeFileSync(join(workdir, HARNESS_FILE), HARNESS);
    return blocks.flatMap((raw, index) => {
      const block = prepareBlock(raw);
      if (block.file === null) return runBlock(node, workdir, index, block);
      const target = safeRelativePath(block.file);
      if (target === null) return [`ERROR bloque ${index}: ruta no permitida ${block.file}`];
      return writeAuxFile(join(workdir, target), block.source, index);
    });
  } finally {
    rmSync(workdir, { recursive: true, force: true });
  }
}

export function checkChapter(node: string, chapter: string): boolean {
  let markdown: string;
  try {
    markdown = readFileSync(chapter, "utf8");
  } catch (error) {
    console.error(`== ${basename(chapter)}: no se ha podido leer`, error);
    return false;
  }
  const blocks = extractBlocks(markdown);
  const fences = countJsFences(markdown);
  const problems = [
    ...(fences === blocks.length ? [] : [`SIN EXTRAER ${fences - blocks.length} bloques js (sangrados o con texto tras la valla)`]),
    ...runChapter(node, blocks),
    ...uncheckedExpectations(blocks).map((line) => `SIN COMPROBAR ${line}`),
  ];
  const ok = problems.length === 0;
  process.stdout.write(`== ${basename(chapter)}: ${blocks.length} bloques -> ${ok ? "OK" : "FALLO"}\n`);
  for (const problem of problems) process.stdout.write(`   ${problem}\n`);
  return ok;
}

export function resolveNode(name: string): string | null {
  const probe = spawnSync(name, ["-p", "process.execPath"], { encoding: "utf8" });
  return probe.status === 0 ? probe.stdout.trim() : null;
}

export function main(argv: string[]): number {
  const [nodeName, ...chapters] = argv;
  if (nodeName === undefined || chapters.length === 0) {
    process.stderr.write(USAGE);
    return 2;
  }
  const node = resolveNode(nodeName);
  if (node === null) {
    process.stderr.write(`No se encuentra Node: ${nodeName}\n`);
    return 2;
  }
  const results = chapters.map((chapter) => checkChapter(node, chapter));
  return results.every(Boolean) ? 0 : 1;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  process.exitCode = main(process.argv.slice(2));
}
