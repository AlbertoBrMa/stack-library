"""Compila el banco de pruebas de los ejemplos del ATmega328P (tools/avr/) contra simavr."""

import shutil
import subprocess
from pathlib import Path

BENCH_SOURCES = [
    Path(__file__).parent / "avr" / name for name in ("banco.c", "perifericos.c", "agenda.c")
]
PARTS = ["i2c_eeprom.c", "hc595.c"]
CFLAGS = ["-std=c17", "-O2", "-D_DEFAULT_SOURCE"]
TIMEOUT_SECONDS = 300


def compile_c(command: list[str]) -> None:
    # El compilador y simavr los elige quien ejecuta la herramienta sobre su propio repo.
    result = subprocess.run(  # noqa: S603
        command, capture_output=True, text=True, timeout=TIMEOUT_SECONDS, check=False
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr[-1500:])


def build_bench(simavr: Path, workdir: Path) -> Path:
    """Devuelve la ruta del banco compilado; `simavr` es el árbol de fuentes ya compilado."""
    compiler = shutil.which("cc") or shutil.which("gcc")
    if compiler is None:
        message = "no se encuentra un compilador de C para el anfitrión"
        raise RuntimeError(message)
    libraries = sorted((simavr / "simavr").glob("obj-*/libsimavr.a"))
    if not libraries:
        message = f"no está compilado simavr en {simavr} (make build-simavr)"
        raise RuntimeError(message)
    includes = [f"-I{simavr / sub}" for sub in ("simavr/sim", "simavr/sim/avr", "examples/parts")]
    objects = []
    for part in PARTS:
        # Las piezas son ejemplos de simavr: se compilan sin -Werror.
        target = workdir / part.replace(".c", ".o")
        source = simavr / "examples" / "parts" / part
        compile_c([compiler, *CFLAGS, "-w", *includes, "-c", "-o", str(target), str(source)])
        objects.append(str(target))
    bench = workdir / "banco"
    strict = ["-Wall", "-Wextra", "-Werror"]
    libs = [str(libraries[-1]), "-lelf", "-lm"]
    compile_c(
        [
            compiler,
            *CFLAGS,
            *strict,
            *includes,
            "-o",
            str(bench),
            *map(str, BENCH_SOURCES),
            *objects,
            *libs,
        ]
    )
    return bench
