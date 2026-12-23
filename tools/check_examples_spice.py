"""Simula con ngspice los bloques ```spice de cada capítulo y comprueba los valores anotados.

Uso: python tools/check_examples_spice.py <ngspice> <archivos.md...>
Cada bloque es una netlist completa (título en la primera línea, `.end` al final) que se simula
aparte con `ngspice -b`, en un directorio temporal común al capítulo. Dentro de `.control`, una
línea `print <expresión>  $ => <valor>` comprueba que la expresión (un escalar: una tensión de un
análisis .op, un resultado de `meas`, una variable de `let`) vale lo anotado:
  print v(2)  $ => 2,88 V           tolerancia por defecto: un 1 % del valor anotado
  print t63   $ => 10 s ±2 %        tolerancia relativa propia
  print v(3)  $ => 0 V ±0,01        tolerancia absoluta, en las mismas unidades que el valor
El valor admite coma o punto decimal, prefijos del SI (p n u m k M G, o meg como
en SPICE; micro también con su símbolo) y cualquier unidad detrás.
Cualquier error de ngspice (línea mal escrita, vector que no existe, `meas` que falla) es un fallo.
Directiva en la primera línea del bloque:
  * archivo: <ruta>    no se simula: se escribe (sin esta línea) para usarlo con .include o .lib
Termina con código 1 si algún capítulo falla.
"""

import logging
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

logger = logging.getLogger("check_examples_spice")

SPICE_BLOCK = re.compile(r"^```spice\n(.*?)^```", re.S | re.M)
SPICE_FENCE = re.compile(r"^```spice\b", re.M)
FILE_DIRECTIVE = re.compile(r"^\*\s*archivo:\s*(\S+)\s*$")
ANNOTATED = re.compile(r"^(\s*)print\s+(.+?)\s+\$\s*=>\s*(.+?)\s*$", re.I)
ANY_ANNOTATION = re.compile(r"\$\s*=>")
EXPECTED = re.compile(
    r"^(?P<num>[-+]?\d+(?:[.,]\d+)?(?:[eE][-+]?\d+)?)\s*(?P<prefix>meg|[fpnu\u00b5\u03bcmkMG]?)(?P<unit>[^\s±]*)"
    r"(?:\s*±\s*(?P<tol>\d+(?:[.,]\d+)?(?:[eE][-+]?\d+)?)\s*(?P<pct>%?))?$"
)
CHECK_LINE = re.compile(r"^CHK (\d+) (\S+)\s*$", re.M)
# ngspice termina con código 0 aunque falle una línea: los errores se buscan en su salida.
ERROR_LINE = re.compile(
    r"^.*(?:^Error|^ERROR|\bfailed!|ignored!|no such vector|Fatal|Simulation interrupted).*$", re.M
)
PREFIXES = {"": 1.0, "f": 1e-15, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3}
PREFIXES |= {"\u00b5": 1e-6, "\u03bc": 1e-6, "k": 1e3, "M": 1e6, "meg": 1e6, "G": 1e9}
DEFAULT_RELATIVE = 0.01
ABSOLUTE_FLOOR = 1e-15
TIMEOUT_SECONDS = 120
OUTPUT_TAIL_CHARS = 1500
USAGE = "Uso: python tools/check_examples_spice.py <ngspice> <archivos.md...>\n"


class AnnotationError(ValueError):
    def __init__(self, text: str) -> None:
        super().__init__(f"valor anotado ilegible: {text!r}")


@dataclass(frozen=True)
class Expected:
    text: str
    value: float
    tolerance: float

    def accepts(self, got: float) -> bool:
        return abs(got - self.value) <= self.tolerance


def parse_expected(text: str) -> Expected:
    match = EXPECTED.match(text.strip())
    if match is None:
        raise AnnotationError(text)
    scale = PREFIXES[match.group("prefix")]
    value = float(match.group("num").replace(",", ".")) * scale
    if match.group("tol") is None:
        tolerance = abs(value) * DEFAULT_RELATIVE
    else:
        amount = float(match.group("tol").replace(",", "."))
        tolerance = abs(value) * amount / 100 if match.group("pct") else amount * scale
    return Expected(text.strip(), value, max(tolerance, ABSOLUTE_FLOOR))


def instrument(code: str) -> tuple[str, list[Expected], list[str]]:
    """Cambia cada `print … $ => valor` por un `echo` que el comprobador sabe encontrar."""
    lines, expected, problems = [], [], []
    for number, line in enumerate(code.splitlines(), start=1):
        match = ANNOTATED.match(line)
        if match is None:
            if ANY_ANNOTATION.search(line):
                problems.append(f"SIN COMPROBAR línea {number}: '$ =>' solo vale tras un print")
            lines.append(line)
            continue
        indent, expression, text = match.groups()
        expected.append(parse_expected(text))
        n = len(expected)
        lines += [f"{indent}let chk_{n} = {expression}", f"{indent}echo CHK {n} $&chk_{n}"]
    return "\n".join(lines) + "\n", expected, problems


def tail(text: str) -> str:
    return text[-OUTPUT_TAIL_CHARS:].rstrip()


def run(ngspice: str, netlist: Path, workdir: Path) -> str:
    # El simulador y los capítulos los elige quien ejecuta la herramienta sobre su propio repo.
    result = subprocess.run(  # noqa: S603
        [ngspice, "-b", netlist.name],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=TIMEOUT_SECONDS,
        cwd=workdir,
        check=False,
    )
    return result.stdout + "\n" + result.stderr


def compare(index: int, expected: list[Expected], output: str) -> list[str]:
    # Un print dentro de un bucle sale varias veces: todas sus salidas tienen que cumplir.
    got: dict[int, list[str]] = {}
    for n, value in CHECK_LINE.findall(output):
        got.setdefault(int(n), []).append(value)
    problems = []
    for n, want in enumerate(expected, start=1):
        if n not in got:
            problems.append(f"NO EJECUTADO bloque {index} valor {n} | esperado: {want.text}")
            continue
        for raw in got[n]:
            problem = mismatch(want, raw)
            if problem:
                problems.append(f"MISMATCH bloque {index} valor {n} | {problem}")
                break
    return problems


def mismatch(want: Expected, raw: str) -> str | None:
    try:
        value = float(raw)
    except ValueError:
        return f"obtenido: {raw!r}"
    if want.accepts(value):
        return None
    return f"esperado: {want.text} | obtenido: {value:.6g}"


def check_block(ngspice: str, workdir: Path, index: int, code: str) -> list[str]:
    netlist, expected, problems = instrument(code)
    source = workdir / f"bloque-{index}.cir"
    source.write_text(netlist, encoding="utf-8")
    output = run(ngspice, source, workdir)
    errors = ERROR_LINE.findall(output)
    if errors:
        problems.append(f"ERROR:\n{tail(chr(10).join(errors))}")
    return [f"{p} (bloque {index})" for p in problems] + compare(index, expected, output)


def safe_path(workdir: Path, name: str) -> Path | None:
    relative = PurePosixPath(name)
    if relative.is_absolute() or ".." in relative.parts or not relative.parts:
        return None
    return workdir / relative


def write_aux(workdir: Path, index: int, name: str, code: str) -> list[str]:
    target = safe_path(workdir, name)
    if target is None:
        return [f"ERROR bloque {index}: ruta no permitida {name}"]
    if ANY_ANNOTATION.search(code):
        return [f"SIN COMPROBAR bloque {index}: '$ =>' en un archivo auxiliar"]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(code.split("\n", 1)[-1] + "\n", encoding="utf-8")
    return []


def check_blocks(ngspice: str, workdir: Path, codes: list[str]) -> list[str]:
    problems: list[str] = []
    for index, code in enumerate(codes):
        first = code.split("\n", 1)[0].strip()
        try:
            if (match := FILE_DIRECTIVE.match(first)) is not None:
                problems += write_aux(workdir, index, match.group(1), code)
            else:
                problems += check_block(ngspice, workdir, index, code)
        except (ValueError, OSError) as error:
            problems.append(f"ERROR bloque {index}: {error}")
        except subprocess.TimeoutExpired:
            problems.append(f"ERROR bloque {index}: más de {TIMEOUT_SECONDS} s")
    return problems


def check_chapter(ngspice: str, chapter: Path) -> bool:
    try:
        markdown = chapter.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        logger.exception("== %s: no se ha podido leer", chapter.name)
        return False
    codes = SPICE_BLOCK.findall(markdown)
    fences = len(SPICE_FENCE.findall(markdown))
    problems = [f"SIN EXTRAER {fences - len(codes)} bloques spice"] if fences != len(codes) else []
    with tempfile.TemporaryDirectory(prefix="chk-spice-") as tmp:
        problems += check_blocks(ngspice, Path(tmp), codes)
    ok = not problems
    sys.stdout.write(f"== {chapter.name}: {len(codes)} bloques -> {'OK' if ok else 'FALLO'}\n")
    for problem in problems:
        sys.stdout.write(f"   {problem}\n")
    return ok


def main(argv: list[str]) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if len(argv) < 2:  # noqa: PLR2004 - simulador y al menos un capítulo
        sys.stderr.write(USAGE)
        return 2
    found = shutil.which(argv[0])
    if found is None:
        logger.error("No se encuentra ngspice: %s", argv[0])
        return 2
    ngspice = str(Path(found).absolute())
    results = [check_chapter(ngspice, Path(name)) for name in argv[1:]]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
