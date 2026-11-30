"""Compila y ejecuta los bloques ```c de cada capítulo y comprueba las salidas anotadas con '// =>'.

Uso: python tools/check_examples_c.py <compilador> <archivos.md...>
Cada bloque es un programa completo (con su main) que se compila aparte, en un directorio temporal
común al capítulo, con BASE_FLAGS, y se ejecuta. Si el bloque tiene líneas anotadas con
'// => salida', el programa tiene que imprimir exactamente una línea por anotación, en el orden en
que aparecen en el código. Directivas en las primeras líneas del bloque:
  // archivo: <ruta>        no se compila: se escribe (sin esta línea) para incluirlo o enlazarlo
  // cc: <opciones>         opciones para el compilador, después de BASE_FLAGS (-O2, -m32...)
  // con: <a.c b.c>         ficheros auxiliares que se compilan y enlazan junto al bloque
  // código-salida: <N>     el programa debe terminar con ese código (por defecto, 0)
  // solo-compilar          se compila pero no se ejecuta (fallos a propósito, bucles infinitos)
Termina con código 1 si algún capítulo falla.
"""

import logging
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

logger = logging.getLogger("check_examples_c")

C_BLOCK = re.compile(r"^```c\n(.*?)^```", re.S | re.M)
C_FENCE = re.compile(r"^```c\b", re.M)
# Las directivas con valor llevan ":"; así un "// archivo de ejemplo" no se toma por una.
DIRECTIVE = re.compile(r"^//\s*(?:(archivo|cc|con|código-salida):\s*(.*)|(solo-compilar))\s*$")
EXPECTATION = re.compile(r"//\s*=>\s?(.*)$")
BASE_FLAGS = ["-std=c17", "-Wall", "-Wextra", "-Werror", "-O0"]
LIBS = ["-lm"]
TIMEOUT_SECONDS = 120
OUTPUT_TAIL_CHARS = 1500
USAGE = "Uso: python tools/check_examples_c.py <compilador> <archivos.md...>\n"


@dataclass
class Block:
    index: int
    code: str
    file: str | None = None
    flags: list[str] = field(default_factory=list)
    extra: list[str] = field(default_factory=list)
    exit_code: int = 0
    compile_only: bool = False


def parse_block(index: int, code: str) -> Block:
    block = Block(index, code)
    for line in code.splitlines():
        match = DIRECTIVE.match(line.strip())
        if match is None:
            break
        name, value = match.group(1) or match.group(3), (match.group(2) or "").strip()
        if name == "archivo":
            block.file = value
        elif name == "cc":
            block.flags += shlex.split(value)
        elif name == "con":
            block.extra += value.split()
        elif name == "código-salida":
            block.exit_code = int(value)
        else:
            block.compile_only = True
    return block


def expectations(code: str) -> list[str]:
    return [m.group(1).rstrip() for line in code.splitlines() if (m := EXPECTATION.search(line))]


def safe_path(workdir: Path, name: str) -> Path | None:
    relative = PurePosixPath(name)
    if relative.is_absolute() or ".." in relative.parts or not relative.parts:
        return None
    return workdir / relative


def tail(text: str) -> str:
    return text[-OUTPUT_TAIL_CHARS:].rstrip()


def run(command: list[str], workdir: Path) -> subprocess.CompletedProcess[str]:
    # El compilador y los capítulos los elige quien ejecuta la herramienta sobre su propio repo.
    return subprocess.run(  # noqa: S603
        command,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=TIMEOUT_SECONDS,
        cwd=workdir,
        check=False,
    )


def compare_output(index: int, expected: list[str], stdout: str) -> list[str]:
    got = stdout.splitlines()
    problems = [
        f"MISMATCH bloque {index} salida {n + 1} | esperado: {want!r} | obtenido: {have!r}"
        for n, (want, have) in enumerate(zip(expected, got, strict=False))
        if want != have.rstrip()
    ]
    if len(got) != len(expected):
        counts = f"{len(expected)} salidas anotadas y {len(got)} líneas impresas"
        problems.append(f"MISMATCH bloque {index}: {counts}")
    return problems


def check_block(compiler: str, workdir: Path, block: Block) -> list[str]:
    source = workdir / f"bloque-{block.index}.c"
    source.write_text(block.code + "\n", encoding="utf-8")
    program = workdir / f"bloque-{block.index}"
    extra = [str(path) for name in block.extra if (path := safe_path(workdir, name)) is not None]
    if len(extra) != len(block.extra):
        return [f"ERROR bloque {block.index}: ruta no permitida en // con:"]
    command = [compiler, *BASE_FLAGS, *block.flags, "-o", str(program), str(source), *extra, *LIBS]
    build = run(command, workdir)
    if build.returncode != 0:
        return [f"ERROR AL COMPILAR bloque {block.index}:\n{tail(build.stderr)}"]
    expected = expectations(block.code)
    if block.compile_only:
        unchecked = f"SIN COMPROBAR bloque {block.index}: // => en un bloque solo-compilar"
        return [unchecked] if expected else []
    result = run([str(program)], workdir)
    problems = []
    if result.returncode != block.exit_code:
        problems.append(
            f"ERROR bloque {block.index}: terminó con {result.returncode} "
            f"(se esperaba {block.exit_code})\n{tail(result.stderr)}"
        )
    if expected:
        problems += compare_output(block.index, expected, result.stdout)
    return problems


def write_aux(workdir: Path, block: Block) -> list[str]:
    target = safe_path(workdir, block.file or "")
    if target is None:
        return [f"ERROR bloque {block.index}: ruta no permitida {block.file}"]
    if expectations(block.code):
        return [f"SIN COMPROBAR bloque {block.index}: // => en un archivo auxiliar"]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(block.code.split("\n", 1)[-1] + "\n", encoding="utf-8")
    return []


# Un .c auxiliar se compila aunque ningún bloque lo enlace con "// con:" (los .h, al incluirlos).
def check_aux_sources(compiler: str, workdir: Path, sources: dict[str, int]) -> list[str]:
    problems = []
    for name, index in sources.items():
        build = run([compiler, *BASE_FLAGS, "-fsyntax-only", name], workdir)
        if build.returncode != 0:
            problems.append(f"ERROR AL COMPILAR {name} (bloque {index}):\n{tail(build.stderr)}")
    return problems


def check_blocks(compiler: str, workdir: Path, codes: list[str]) -> list[str]:
    problems: list[str] = []
    aux_sources: dict[str, int] = {}
    for index, code in enumerate(codes):
        try:
            block = parse_block(index, code)
            if block.file:
                problems += write_aux(workdir, block)
                if block.file.endswith(".c"):
                    aux_sources[block.file] = index
            else:
                problems += check_block(compiler, workdir, block)
        except ValueError as error:
            problems.append(f"ERROR bloque {index}: directiva inválida ({error})")
        except subprocess.TimeoutExpired:
            problems.append(f"ERROR bloque {index}: más de {TIMEOUT_SECONDS} s")
    try:
        problems += check_aux_sources(compiler, workdir, aux_sources)
    except subprocess.TimeoutExpired:
        problems.append(f"ERROR: los archivos auxiliares tardan más de {TIMEOUT_SECONDS} s")
    return problems


def check_chapter(compiler: str, chapter: Path) -> bool:
    try:
        markdown = chapter.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        logger.exception("== %s: no se ha podido leer", chapter.name)
        return False
    codes = C_BLOCK.findall(markdown)
    fences = len(C_FENCE.findall(markdown))
    problems = [f"SIN EXTRAER {fences - len(codes)} bloques c"] if fences != len(codes) else []
    with tempfile.TemporaryDirectory(prefix="chk-c-") as tmp:
        problems += check_blocks(compiler, Path(tmp), codes)
    ok = not problems
    sys.stdout.write(f"== {chapter.name}: {len(codes)} bloques -> {'OK' if ok else 'FALLO'}\n")
    for problem in problems:
        sys.stdout.write(f"   {problem}\n")
    return ok


def main(argv: list[str]) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if len(argv) < 2:  # noqa: PLR2004 - compilador y al menos un capítulo
        sys.stderr.write(USAGE)
        return 2
    found = shutil.which(argv[0])
    if found is None:
        logger.error("No se encuentra el compilador: %s", argv[0])
        return 2
    compiler = str(Path(found).absolute())
    results = [check_chapter(compiler, Path(name)) for name in argv[1:]]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
