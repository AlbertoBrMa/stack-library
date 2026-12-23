"""Compila los bloques ```avr de cada capítulo para el ATmega328P y los simula con simavr.

Uso: python tools/check_examples_avr.py <directorio de simavr> <archivos.md...>
El directorio es el de las fuentes de simavr ya compiladas (make build-simavr). Cada bloque es un
programa completo que se compila aparte con avr-gcc en un directorio temporal común al capítulo y se
ejecuta en el banco de pruebas (tools/avr/banco.c). Lo que el programa envía por la UART es su
salida: si el bloque tiene líneas anotadas con '// => salida', tiene que imprimir exactamente una
línea por anotación, en orden. El programa termina con 'cli' + 'sleep' (o al volver de main); si no
termina en 10 s simulados, es un fallo, salvo con '// simular:'.
Directivas en las primeras líneas del bloque (además de archivo, cc, con y solo-compilar, como en
check_examples_c.py):
  // f_cpu: 8 MHz                 frecuencia del reloj (por defecto, 16 MHz)
  // simular: 50 ms               simula ese tiempo y para: para los programas con bucle infinito
  // avcc: 3,3 V                  tensión de alimentación y de referencia (por defecto, 5 V)
  // adc: ADC0 = 2,5 V; ADC1 = 800 mV; ADC0 = 2,8 V @ 100 ms   tensiones en los canales del ADC
  // entrada: PD2 = 1; PD2 = 0 @ 10 ms; PD2 = 1 @ 10,5 ms   un circuito externo fija el pin
  // puente: PD6 -> PB0           un cable de una salida a una entrada (llega 1 ciclo después;
                                  dos cambios en el mismo ciclo dejan solo el último)
  // uart-entrada: hola\\n        texto ASCII que llega por la UART, un carácter por milisegundo
  // i2c-eeprom: 0x50             una EEPROM I2C de 256 bytes (tipo 24C02) en esa dirección
  // spi: eco                     MISO conectado a MOSI
  // spi: 74hc595 latch=PB2 salida=PD   un 74HC595 cuyas salidas van a las entradas del puerto D
Termina con código 1 si algún capítulo falla.
"""

import logging
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from avr_build import build_bench
from avr_directives import DIRECTIVE, Block, cycles, parse_block
from check_examples_c import compare_output, expectations, run, safe_path, tail

logger = logging.getLogger("check_examples_avr")

AVR_BLOCK = re.compile(r"^```avr\n(.*?)^```", re.S | re.M)
AVR_FENCE = re.compile(r"^```avr\b", re.M)
BASE_FLAGS = ["-mmcu=atmega328p", "-std=c17", "-Wall", "-Wextra", "-Werror", "-Os"]
DEFAULT_LIMIT_SECONDS = 10
USAGE = "Uso: python tools/check_examples_avr.py <directorio de simavr> <archivos.md...>\n"


def bench_command(bench: Path, block: Block, elf: Path) -> list[str]:
    if block.simulate is not None:
        limit = ["-l", str(cycles(block.frequency, block.simulate)), "-s"]
    else:
        limit = ["-l", str(DEFAULT_LIMIT_SECONDS * block.frequency)]
    return [str(bench), "-f", str(block.frequency), *limit, *block.bench, str(elf)]


def check_block(compiler: str, bench: Path, workdir: Path, block: Block) -> list[str]:
    source = workdir / f"bloque-{block.index}.c"
    source.write_text(block.code + "\n", encoding="utf-8")
    elf = workdir / f"bloque-{block.index}.elf"
    extra = [str(path) for name in block.extra if (path := safe_path(workdir, name)) is not None]
    if len(extra) != len(block.extra):
        return [f"ERROR bloque {block.index}: ruta no permitida en // con:"]
    flags = [*BASE_FLAGS, f"-DF_CPU={block.frequency}UL", *block.flags]
    build = run([compiler, *flags, "-o", str(elf), str(source), *extra], workdir)
    if build.returncode != 0:
        return [f"ERROR AL COMPILAR bloque {block.index}:\n{tail(build.stderr)}"]
    expected = expectations(block.code)
    if block.compile_only:
        unchecked = f"SIN COMPROBAR bloque {block.index}: // => en un bloque solo-compilar"
        return [unchecked] if expected else []
    result = run(bench_command(bench, block, elf), workdir)
    problems = []
    if result.returncode != 0:
        status = f"el banco terminó con {result.returncode}"
        problems.append(f"ERROR bloque {block.index}: {status}\n{tail(result.stderr)}")
    if expected:
        problems += compare_output(block.index, expected, result.stdout)
    return problems


# Un .c auxiliar se compila aunque ningún bloque lo enlace (los .h, al incluirlos).
def strip_directives(code: str) -> str:
    lines = code.split("\n")
    while lines and DIRECTIVE.match(lines[0].strip()):
        lines.pop(0)
    return "\n".join(lines)


def write_aux(compiler: str, workdir: Path, block: Block) -> list[str]:
    target = safe_path(workdir, block.file or "")
    if target is None:
        return [f"ERROR bloque {block.index}: ruta no permitida {block.file}"]
    if expectations(block.code):
        return [f"SIN COMPROBAR bloque {block.index}: // => en un archivo auxiliar"]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(strip_directives(block.code) + "\n", encoding="utf-8")
    if target.suffix != ".c":
        return []
    flags = [*BASE_FLAGS, f"-DF_CPU={block.frequency}UL", *block.flags]
    syntax = run([compiler, *flags, "-fsyntax-only", str(target)], workdir)
    if syntax.returncode != 0:
        return [f"ERROR AL COMPILAR bloque {block.index}:\n{tail(syntax.stderr)}"]
    return []


def check_blocks(compiler: str, bench: Path, workdir: Path, codes: list[str]) -> list[str]:
    problems: list[str] = []
    for index, code in enumerate(codes):
        try:
            block = parse_block(index, code)
            if block.file:
                problems += write_aux(compiler, workdir, block)
            else:
                problems += check_block(compiler, bench, workdir, block)
        except (ValueError, OSError) as error:
            problems.append(f"ERROR bloque {index}: {error}")
        except subprocess.TimeoutExpired:
            problems.append(f"ERROR bloque {index}: tarda demasiado")
    return problems


def check_chapter(compiler: str, bench: Path, chapter: Path) -> bool:
    try:
        markdown = chapter.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        logger.exception("== %s: no se ha podido leer", chapter.name)
        return False
    codes = AVR_BLOCK.findall(markdown)
    fences = len(AVR_FENCE.findall(markdown))
    problems = [f"SIN EXTRAER {fences - len(codes)} bloques avr"] if fences != len(codes) else []
    with tempfile.TemporaryDirectory(prefix="chk-avr-") as tmp:
        problems += check_blocks(compiler, bench, Path(tmp), codes)
    ok = not problems
    sys.stdout.write(f"== {chapter.name}: {len(codes)} bloques -> {'OK' if ok else 'FALLO'}\n")
    for problem in problems:
        sys.stdout.write(f"   {problem}\n")
    return ok


def main(argv: list[str]) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if len(argv) < 2:  # noqa: PLR2004 - simavr y al menos un capítulo
        sys.stderr.write(USAGE)
        return 2
    compiler = shutil.which("avr-gcc")
    if compiler is None:
        logger.error("No se encuentra avr-gcc")
        return 2
    with tempfile.TemporaryDirectory(prefix="banco-avr-") as tmp:
        try:
            bench = build_bench(Path(argv[0]), Path(tmp))
        except (OSError, RuntimeError, subprocess.TimeoutExpired):
            logger.exception("No se ha podido compilar el banco de pruebas")
            return 2
        results = [check_chapter(compiler, bench, Path(name)) for name in argv[1:]]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
