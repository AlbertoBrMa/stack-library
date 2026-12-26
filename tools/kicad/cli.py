"""Llamadas a `kicad-cli` y lectura de la netlist que exporta el esquema.

`kicad-cli` se busca en el PATH (o en la variable `KICAD_CLI`) y se ejecuta con el idioma en
inglés (`LANG=C`): así los mensajes y los nombres que escribe (como el de la hoja raíz) no dependen
de la configuración de quien lo ejecuta.
"""

import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from kicad import sexpr

CLI_VAR = "KICAD_CLI"
DEFAULT_CLI = "kicad-cli"
TIMEOUT_SECONDS = 300
STDERR_TAIL = 2000


class CliError(RuntimeError):
    """`kicad-cli` no está o ha terminado con error."""


def executable() -> str:
    name = os.environ.get(CLI_VAR, DEFAULT_CLI)
    found = shutil.which(name)
    if found is None:
        msg = f"no se encuentra kicad-cli ({name}); instala KiCad o indica la ruta en {CLI_VAR}"
        raise CliError(msg)
    return found


def run(*args: str, cwd: Path | None = None) -> str:
    """Ejecuta `kicad-cli args…` y devuelve su salida; `CliError` si termina con error."""
    env = os.environ | {"LANG": "C", "LC_ALL": "C"}
    try:
        # Los argumentos los construye este paquete; no pasan por una shell.
        result = subprocess.run(  # noqa: S603
            [executable(), *args], cwd=cwd, env=env, capture_output=True, text=True,
            timeout=TIMEOUT_SECONDS, check=False, stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired as error:
        msg = f"kicad-cli {' '.join(args)}: más de {TIMEOUT_SECONDS} s"
        raise CliError(msg) from error
    if result.returncode != 0:
        output = (result.stdout + result.stderr).strip()[-STDERR_TAIL:]
        msg = f"kicad-cli {' '.join(args)} ha terminado con código {result.returncode}:\n{output}"
        raise CliError(msg)
    return result.stdout


@dataclass(frozen=True)
class Component:
    reference: str
    value: str
    footprint: str
    uuid: str
    fields: tuple[tuple[str, str], ...] = ()


@dataclass
class Netlist:
    components: dict[str, Component] = field(default_factory=dict)
    nets: dict[str, list[tuple[str, str]]] = field(default_factory=dict)


def fields_of(comp: list[sexpr.Node]) -> tuple[tuple[str, str], ...]:
    """Los campos del símbolo («Datasheet», «Description»…), menos la huella, que va aparte."""
    found = []
    for item in sexpr.walk(sexpr.first(comp, "fields") or [], "field"):
        name = sexpr.value(item, "name") or ""
        text = sexpr.unq(item[-1]) if isinstance(item[-1], str) else ""
        if name != "Footprint":
            found.append((name, text))
    return tuple(found)


def parse_netlist(text: str) -> Netlist:
    """Componentes y redes de una netlist en formato `kicadsexpr`."""
    tree = sexpr.parse(text)
    netlist = Netlist()
    for comp in sexpr.walk(sexpr.first(tree, "components") or [], "comp"):
        ref = sexpr.value(comp, "ref") or ""
        netlist.components[ref] = Component(
            ref, sexpr.value(comp, "value") or "", sexpr.value(comp, "footprint") or "",
            sexpr.value(comp, "tstamps") or "", fields_of(comp),
        )
    for net in sexpr.walk(sexpr.first(tree, "nets") or [], "net"):
        nodes = [(sexpr.value(n, "ref") or "", sexpr.value(n, "pin") or "")
                 for n in sexpr.children(net, "node")]
        netlist.nets[sexpr.value(net, "name") or ""] = nodes
    return netlist


def read_netlist(schematic: Path) -> Netlist:
    """Exporta la netlist del esquema con `kicad-cli` y la lee."""
    with tempfile.TemporaryDirectory(prefix="kicad-net-") as tmp:
        target = Path(tmp) / "netlist.net"
        run("sch", "export", "netlist", "--format", "kicadsexpr", "-o", str(target),
            str(schematic))
        return parse_netlist(target.read_text(encoding="utf-8"))
