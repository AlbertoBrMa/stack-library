"""Genera los diseños de KiCad de los libros y comprueba que están bien y al día.

Uso: python3.14 tools/check_designs_kicad.py [--check] [--python <intérprete>] <rutas...>
Cada ruta es un libro (se toman todos sus `designs/<id>/build.py`) o la carpeta de un diseño. Un
diseño es un `build.py` con una función `build(out: pathlib.Path) -> None` que escribe en `out`
`<id>.kicad_pro`, `<id>.kicad_sch`, `<id>.kicad_pcb` y las tablas de bibliotecas (con
`tools/kicad`; ver su README). Por cada diseño, en un directorio temporal:
  1. lo genera, con un Python que tenga el módulo `pcbnew` de KiCad (el que ejecuta este programa
     si lo tiene; si no, `--python`, la variable KICAD_PYTHON o el primer python3.X del PATH que
     lo tenga);
  2. ERC del esquema (`kicad-cli sch erc`): ningún error ni aviso, salvo los avisos cuyo tipo
     declare el propio diseño en `ERC_ADMITTED = {"tipo": "por qué"}`, que se listan;
  3. DRC de la placa con `--schematic-parity`: ninguna infracción (errores ni avisos), ningún
     elemento sin conectar y ninguna diferencia entre la placa y el esquema;
  4. exporta los Gerber y los taladros, que tienen que salir sin errores.
Sin --check, copia lo generado a la carpeta del diseño; con --check, no escribe nada y falla si lo
versionado difiere de lo generado (la generación es determinista).
Termina con código 1 si algún diseño falla.
"""

import ast
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from kicad import checks, cli  # noqa: E402 - después de añadir tools/ al path

BUILD_FILE = "build.py"
DESIGNS_DIR = "designs"
GENERATED_SUFFIXES = (".kicad_pro", ".kicad_sch", ".kicad_pcb")
TABLES = ("sym-lib-table", "fp-lib-table")
PYTHON_VAR = "KICAD_PYTHON"
NEWEST_MINOR, OLDEST_MINOR = 20, 10
PROBE_TIMEOUT = 60
BUILD_TIMEOUT = 600
OUTPUT_TAIL = 3000
USAGE = "Uso: python3.14 tools/check_designs_kicad.py [--check] [--python <py>] <rutas...>\n"


def find_designs(targets: list[Path]) -> list[Path]:
    designs: list[Path] = []
    for target in targets:
        if (target / BUILD_FILE).is_file():
            designs.append(target)
        else:
            designs += sorted(p.parent for p in (target / DESIGNS_DIR).glob(f"*/{BUILD_FILE}"))
    return designs


def has_pcbnew(python: str) -> bool:
    try:
        # El intérprete lo elige quien ejecuta la herramienta; no pasa por una shell.
        result = subprocess.run(  # noqa: S603
            [python, "-c", "import pcbnew"], capture_output=True, timeout=PROBE_TIMEOUT,
            check=False, stdin=subprocess.DEVNULL,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def find_python(explicit: str | None) -> str | None:
    if explicit:
        return explicit if has_pcbnew(explicit) else None
    if importlib.util.find_spec("pcbnew") is not None:
        return sys.executable
    names = [os.environ.get(PYTHON_VAR, "")]
    names += [f"python3.{minor}" for minor in range(NEWEST_MINOR, OLDEST_MINOR - 1, -1)]
    names += ["python3", "python"]
    for name in filter(None, names):
        found = shutil.which(name)
        if found and has_pcbnew(found):
            return found
    return None


def admitted_warnings(design: Path) -> dict[str, str]:
    """`ERC_ADMITTED` del build.py, leído sin ejecutarlo (tiene que ser un dict literal)."""
    tree = ast.parse((design / BUILD_FILE).read_text(encoding="utf-8"))
    for node in tree.body:
        # `ERC_ADMITTED = {...}` o, con anotación de tipo, `ERC_ADMITTED: dict[str, str] = {...}`.
        if isinstance(node, ast.Assign):
            targets, expr = node.targets, node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets, expr = [node.target], node.value
        else:
            continue
        if any(isinstance(t, ast.Name) and t.id == "ERC_ADMITTED" for t in targets):
            value = ast.literal_eval(expr)
            if isinstance(value, dict):
                return {str(k): str(v) for k, v in value.items()}
    return {}


def build_one(design: Path, out: Path) -> None:
    """Se ejecuta en un proceso aparte, con el Python que tiene pcbnew."""
    sys.dont_write_bytecode = True  # sin __pycache__ en la carpeta del diseño
    name = "diseno_" + "".join(c if c.isalnum() else "_" for c in design.name)
    spec = importlib.util.spec_from_file_location(name, design / BUILD_FILE)
    if spec is None or spec.loader is None:
        msg = f"{design / BUILD_FILE}: no se puede cargar"
        raise ImportError(msg)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.build(out)


def generate(python: str, design: Path, out: Path) -> str | None:
    """Genera el diseño en `out`; devuelve el error, o None si ha ido bien."""
    try:
        # Mismo programa, otro proceso: pcbnew guarda estado global entre placas.
        result = subprocess.run(  # noqa: S603
            [python, __file__, "--build-one", str(design), str(out)], capture_output=True,
            text=True, timeout=BUILD_TIMEOUT, check=False, stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired:
        return f"la generación tarda más de {BUILD_TIMEOUT} s"
    if result.returncode != 0:
        return (result.stdout + result.stderr).strip()[-OUTPUT_TAIL:]
    return None


def generated_files(out: Path, name: str) -> dict[str, str]:
    names = [f"{name}{suffix}" for suffix in GENERATED_SUFFIXES] + list(TABLES)
    missing = [n for n in names if not (out / n).is_file()]
    if missing:
        msg = f"build.py no ha escrito {', '.join(missing)}"
        raise FileNotFoundError(msg)
    return {n: (out / n).read_text(encoding="utf-8") for n in names}


def verify(design: Path, out: Path, files: dict[str, str]) -> list[checks.Finding]:
    name = design.name
    findings = checks.erc(out / f"{name}.kicad_sch", admitted_warnings(design))
    findings += checks.drc(out / f"{name}.kicad_pcb")
    findings += checks.fabrication(out / f"{name}.kicad_pcb", out / "fabricacion")
    return findings + checks.compare(files, design)


def check_design(python: str, design: Path, *, check: bool) -> bool:
    with tempfile.TemporaryDirectory(prefix="chk-kicad-") as tmp:
        out = Path(tmp) / design.name
        error = generate(python, design, out)
        if error is not None:
            report(design, [checks.Finding("GENERACIÓN", "error", "build.py", "\n" + error)])
            return False
        try:
            files = generated_files(out, design.name)
            findings = verify(design, out, files)
        except (OSError, ValueError, cli.CliError) as problem:
            # Con la traza: un fallo interno en CI se tiene que poder diagnosticar desde el log.
            detail = f"{problem}\n{traceback.format_exc()}"
            findings = [checks.Finding("GENERACIÓN", "error", type(problem).__name__, detail)]
            files = {}
        ok = not any(f.fails for f in findings if f.check != "VERSIONADO" or check)
        if ok and not check:
            for file_name, text in files.items():
                (design / file_name).write_text(text, encoding="utf-8")
        report(design, [f for f in findings if f.check != "VERSIONADO" or check])
        return ok


def report(design: Path, findings: list[checks.Finding]) -> None:
    ok = not any(f.fails for f in findings)
    sys.stdout.write(f"== {design.name}: {'OK' if ok else 'FALLO'}\n")
    for finding in findings:
        sys.stdout.write(f"   {finding.line()}\n")


def main(argv: list[str]) -> int:
    if len(argv) == 3 and argv[0] == "--build-one":  # noqa: PLR2004 - opción, diseño y salida
        build_one(Path(argv[1]), Path(argv[2]))
        return 0
    check = "--check" in argv
    args = [a for a in argv if a != "--check"]
    explicit = None
    if "--python" in args:
        index = args.index("--python")
        explicit = args[index + 1] if index + 1 < len(args) else None
        args = args[:index] + args[index + 2:]
    designs = find_designs([Path(a) for a in args])
    if not designs:
        sys.stderr.write(USAGE + "No hay ningún diseño en esas rutas.\n")
        return 2
    try:
        cli.executable()
    except cli.CliError as error:
        sys.stderr.write(f"{error}\n")
        return 2
    python = find_python(explicit)
    if python is None:
        sys.stderr.write(
            "No hay ningún Python con el módulo pcbnew de KiCad (usa --python). Para ver por qué"
            " falla la importación: python3.14 -c 'import pcbnew'\n")
        return 2
    results = [check_design(python, design, check=check) for design in designs]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
