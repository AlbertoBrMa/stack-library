"""Dónde están las bibliotecas oficiales de KiCad y las tablas de bibliotecas del proyecto.

Las tablas (`sym-lib-table`, `fp-lib-table`) apuntan a las bibliotecas con las variables de KiCad
(`${KICAD10_SYMBOL_DIR}`…), así el lector abre el proyecto en Windows o macOS sin tocar nada. Para
leer las bibliotecas desde Python, esas variables se resuelven con el entorno o, si no están, con la
instalación de Linux (`/usr/share/kicad`, cambiable con `KICAD_SHARE_DIR`).
"""

import os
import re
from pathlib import Path

from kicad import sexpr

KICAD_MAJOR = 10
SYMBOL_VAR = f"KICAD{KICAD_MAJOR}_SYMBOL_DIR"
FOOTPRINT_VAR = f"KICAD{KICAD_MAJOR}_FOOTPRINT_DIR"
SHARE_VAR = "KICAD_SHARE_DIR"
DEFAULT_SHARE = Path("/usr/share/kicad")
SYMBOL_TABLE = "sym-lib-table"
FOOTPRINT_TABLE = "fp-lib-table"
SYMBOL_EXT = ".kicad_sym"
FOOTPRINT_EXT = ".pretty"
VARIABLE = re.compile(r"\$\{(\w+)\}")


class LibraryError(LookupError):
    """Una biblioteca, símbolo o huella que no se encuentra."""


def share_dir() -> Path:
    return Path(os.environ.get(SHARE_VAR, str(DEFAULT_SHARE)))


def default_vars() -> dict[str, str]:
    return {
        SYMBOL_VAR: os.environ.get(SYMBOL_VAR, str(share_dir() / "symbols")),
        FOOTPRINT_VAR: os.environ.get(FOOTPRINT_VAR, str(share_dir() / "footprints")),
    }


def expand(uri: str, project: Path) -> Path:
    """Ruta de una entrada de tabla, con las variables de KiCad resueltas."""
    known = default_vars() | {"KIPRJMOD": str(project)}

    def replace(match: re.Match[str]) -> str:
        name = match.group(1)
        if name not in known:
            msg = f"variable de KiCad desconocida: ${{{name}}}"
            raise LibraryError(msg)
        return known[name]

    return Path(VARIABLE.sub(replace, uri))


def symbol_file(library: str) -> Path:
    path = Path(default_vars()[SYMBOL_VAR]) / f"{library}{SYMBOL_EXT}"
    if not path.is_file():
        msg = f"no existe la biblioteca de símbolos {library!r} ({path})"
        raise LibraryError(msg)
    return path


def lib_table(kind: str, libraries: list[str]) -> str:
    """Tabla de bibliotecas del proyecto (`sym_lib_table` o `fp_lib_table`)."""
    is_symbol = kind == SYMBOL_TABLE
    variable = SYMBOL_VAR if is_symbol else FOOTPRINT_VAR
    ext = SYMBOL_EXT if is_symbol else FOOTPRINT_EXT
    rows: list[sexpr.Node] = [kind.replace("-", "_"), ["version", "7"]]
    for name in sorted(set(libraries)):
        rows.append([
            "lib", ["name", sexpr.q(name)], ["type", sexpr.q("KiCad")],
            ["uri", sexpr.q(f"${{{variable}}}/{name}{ext}")],
            ["options", sexpr.q("")], ["descr", sexpr.q("")],
        ])
    return sexpr.dump(rows) + "\n"


def footprint_dirs(project: Path) -> dict[str, Path]:
    """Las bibliotecas de huellas del `fp-lib-table` del proyecto: nombre → carpeta `.pretty`."""
    table = project / FOOTPRINT_TABLE
    try:
        tree = sexpr.parse(table.read_text(encoding="utf-8"))
    except OSError as error:
        msg = f"no se puede leer {table}"
        raise LibraryError(msg) from error
    found: dict[str, Path] = {}
    for row in sexpr.children(tree, "lib"):
        name, uri = sexpr.value(row, "name"), sexpr.value(row, "uri")
        if name is not None and uri is not None:
            found[name] = expand(uri, project)
    return found
