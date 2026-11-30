"""Ejecuta los bloques ```python de cada capítulo y comprueba las salidas anotadas con '# =>'.

Uso: python tools/check_examples.py <intérprete> <archivos.md...>
Termina con código 1 si algún capítulo falla.
"""

import logging
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

logger = logging.getLogger("check_examples")

CHECKED_PRINT = re.compile(r"^(\s*)print\((.*)\)\s+# => (.*)$")
PYTHON_BLOCK = re.compile(r"^```python\n(.*?)^```", re.S | re.M)
MISMATCH_PREFIX = "MISMATCH"
EXPECTATION_MARK = "# =>"
SCRIPT_NAME = "chk_run.py"
TIMEOUT_SECONDS = 300
STDERR_TAIL_CHARS = 1500
USAGE = "Uso: python tools/check_examples.py <intérprete> <archivos.md...>\n"

# Nombres raros para no chocar con los de los capítulos; sin __ delante, que Python los
# transformaría (name mangling) si un print comprobado está dentro de una clase.
HARNESS = """
import io as _io_chk_, contextlib as _cl_chk_
_fails_chk_ = []
def _chk_(n, exp, fn):
    buf = _io_chk_.StringIO()
    with _cl_chk_.redirect_stdout(buf):
        fn()
    got = buf.getvalue().rstrip("\\n")
    if got != exp:
        _fails_chk_.append((n, exp, got))
"""

REPORT = (
    "for f in _fails_chk_: "
    f"print('{MISMATCH_PREFIX} bloque', f[0], '| esperado:', repr(f[1]), '| obtenido:', repr(f[2]))"
)


def instrument_line(block_index: int, line: str) -> str:
    match = CHECKED_PRINT.match(line)
    if match is None:
        return line
    indent, args, expected = match.groups()
    return f"{indent}_chk_({block_index}, {expected!r}, lambda: print({args}))"


def build_script(blocks: list[str]) -> str:
    lines = [HARNESS]
    for index, block in enumerate(blocks):
        lines.append(f"# ---- bloque {index}")
        lines.extend(instrument_line(index, line) for line in block.splitlines())
    lines.append(REPORT)
    return "\n".join(lines)


# Un "# =>" fuera de un print de una sola línea no se puede comprobar: se trata como fallo.
def unchecked_expectations(blocks: list[str]) -> list[str]:
    return [
        f"bloque {index}: {line.strip()}"
        for index, block in enumerate(blocks)
        for line in block.splitlines()
        if EXPECTATION_MARK in line and CHECKED_PRINT.match(line) is None
    ]


def run_script(interpreter: str, source: str) -> subprocess.CompletedProcess[str]:
    with tempfile.TemporaryDirectory() as workdir:
        script = Path(workdir) / SCRIPT_NAME
        script.write_text(source, encoding="utf-8")
        # El intérprete y los capítulos los elige quien ejecuta la herramienta sobre su propio repo.
        return subprocess.run(  # noqa: S603
            [interpreter, "-I", str(script)],
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
            cwd=workdir,
            check=False,
        )


def report(name: str, blocks: list[str], result: subprocess.CompletedProcess[str]) -> bool:
    mismatches = [line for line in result.stdout.splitlines() if line.startswith(MISMATCH_PREFIX)]
    unchecked = unchecked_expectations(blocks)
    ok = result.returncode == 0 and not mismatches and not unchecked
    sys.stdout.write(f"== {name}: {len(blocks)} bloques -> {'OK' if ok else 'FALLO'}\n")
    for line in mismatches:
        sys.stdout.write(f"   {line}\n")
    for line in unchecked:
        sys.stdout.write(f"   SIN COMPROBAR {line}\n")
    if result.returncode != 0:
        sys.stdout.write(f"  STDERR: {result.stderr[-STDERR_TAIL_CHARS:]}\n")
    return ok


def check_chapter(interpreter: str, chapter: Path) -> bool:
    try:
        blocks = PYTHON_BLOCK.findall(chapter.read_text(encoding="utf-8"))
        result = run_script(interpreter, build_script(blocks))
    except (OSError, UnicodeDecodeError, subprocess.TimeoutExpired):
        logger.exception("== %s: no se ha podido comprobar", chapter.name)
        return False
    return report(chapter.name, blocks, result)


def resolve_interpreter(name: str) -> str | None:
    # Los capítulos se ejecutan en un directorio temporal: una ruta relativa dejaría de valer allí.
    # absolute() y no resolve(): resolver el enlace de .venv/bin/python saldría del entorno virtual.
    found = shutil.which(name)
    return str(Path(found).absolute()) if found else None


def main(argv: list[str]) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if len(argv) < 2:  # noqa: PLR2004 - intérprete y al menos un capítulo
        sys.stderr.write(USAGE)
        return 2
    interpreter = resolve_interpreter(argv[0])
    if interpreter is None:
        logger.error("No se encuentra el intérprete: %s", argv[0])
        return 2
    results = [check_chapter(interpreter, Path(name)) for name in argv[1:]]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
