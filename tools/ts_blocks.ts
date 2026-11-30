// Lectura de los bloques ```ts de un capítulo y de lo que tsc dice de ellos (ver check_examples_ts.ts).
import { EXPECTATION_MARK, matchChecked } from "./check_examples_js.ts";

const TS_BLOCK = /^```(tsx?)\n(.*?)^```/gms;
const TS_FENCE = /^\s*```tsx?\b/;
const DIRECTIVE = /^\/\/ (archivo|node|tsc|solo-tipos)(?::\s*(.*?))?\s*$/;
const EXPECTED_ERROR = /\/\/ error: (TS\d+(?:,\s*TS\d+)*)\s*$/;
const DIAGNOSTIC = /^(.+?)\((\d+),\d+\): error (TS\d+): (.*)$/;
const ERROR_MARK = "// error:";
export interface TsBlock {
  lang: "ts" | "tsx";
  code: string;
}

export interface Directives {
  file: string | null;
  node: string[];
  tsc: string[];
  typesOnly: boolean;
}

export function extractTsBlocks(markdown: string): TsBlock[] {
  const text = markdown.replace(/\r\n?/g, "\n");
  return [...text.matchAll(TS_BLOCK)].map((match) => ({
    lang: match[1] === "tsx" ? "tsx" : "ts",
    code: (match[2] ?? "").replace(/\n$/, ""),
  }));
}

export function countTsFences(markdown: string): number {
  return markdown.split(/\r?\n/).filter((line) => TS_FENCE.test(line)).length;
}

const splitFlags = (value: string | undefined): string[] => value?.trim().split(/\s+/).filter(Boolean) ?? [];

export function parseDirectives(code: string): Directives {
  const directives: Directives = { file: null, node: [], tsc: [], typesOnly: false };
  for (const line of code.split("\n")) {
    const match = DIRECTIVE.exec(line);
    if (match === null) break;
    const [, name, value] = match;
    if (name === "archivo") directives.file = value ?? null;
    else if (name === "node") directives.node.push(...splitFlags(value));
    else if (name === "tsc") directives.tsc.push(...splitFlags(value));
    else directives.typesOnly = true;
  }
  return directives;
}

// Errores anotados: número de línea (desde 1) -> códigos esperados.
export function expectedErrors(code: string): Map<number, string[]> {
  const expected = new Map<number, string[]>();
  code.split("\n").forEach((line, index) => {
    const codes = EXPECTED_ERROR.exec(line)?.[1];
    if (codes !== undefined) expected.set(index + 1, codes.split(/,\s*/));
  });
  return expected;
}

export interface Diagnostic {
  file: string;
  line: number;
  code: string;
  message: string;
}

// Las líneas sangradas continúan el mensaje del diagnóstico anterior (la cadena de "porqués").
export function parseDiagnostics(output: string): { diagnostics: Diagnostic[]; other: string[] } {
  const diagnostics: Diagnostic[] = [];
  const other: string[] = [];
  for (const line of output.split("\n").filter((text) => text.trim() !== "")) {
    const match = DIAGNOSTIC.exec(line);
    const previous = diagnostics.at(-1);
    if (match !== null) {
      diagnostics.push({ file: match[1] ?? "", line: Number(match[2]), code: match[3] ?? "", message: match[4] ?? "" });
    } else if (/^\s/.test(line) && previous !== undefined) {
      previous.message += ` ${line.trim()}`;
    } else {
      other.push(line.trim());
    }
  }
  return { diagnostics, other };
}

// Compara los errores de tsc de un bloque con los anotados.
// Cada anotación cubre un solo error: dos TS2322 en la misma línea necesitan "TS2322, TS2322".
export function compareErrors(index: number, expected: Map<number, string[]>, got: Diagnostic[]): string[] {
  const remaining = new Map([...expected].map(([line, codes]) => [line, [...codes]]));
  const problems: string[] = [];
  for (const d of got) {
    const codes = remaining.get(d.line) ?? [];
    const at = codes.indexOf(d.code);
    if (at === -1) problems.push(`ERROR DE TIPOS bloque ${index} línea ${d.line}: ${d.code} ${d.message}`);
    else codes.splice(at, 1);
  }
  for (const [line, codes] of remaining) {
    for (const code of codes) problems.push(`FALTA EL ERROR bloque ${index} línea ${line}: ${code}`);
  }
  return problems;
}

// "// =>" fuera de un console.log comprobable, o en un bloque que no se ejecuta; "// error:" en un
// archivo auxiliar (sus errores siempre son fallos).
export function uncheckedMarks(index: number, code: string, runnable: boolean, isFile: boolean): string[] {
  return code
    .split("\n")
    .filter(
      (line) =>
        (line.includes(EXPECTATION_MARK) && (!runnable || matchChecked(line) === null)) ||
        (line.includes(ERROR_MARK) && (isFile || !EXPECTED_ERROR.test(line))),
    )
    .map((line) => `SIN COMPROBAR bloque ${index}: ${line.trim()}`);
}
