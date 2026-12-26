"""Símbolos de las bibliotecas oficiales: copiarlos al esquema y saber dónde caen sus pines.

En la biblioteca, el eje Y de un símbolo apunta hacia arriba; en el esquema, hacia abajo. El `at`
de un pin es su extremo eléctrico, el punto donde se conecta un cable o una etiqueta.
"""

import math
import re
from dataclasses import dataclass
from functools import cache

from kicad import paths, sexpr

type Point = tuple[float, float]

UNIT_NAME = re.compile(r"^(?P<base>.+)_(?P<unit>\d+)_(?P<style>\d+)$")
RIGHT_ANGLES = (0, 90, 180, 270)
SCHEMATIC_DECIMALS = 4


@dataclass(frozen=True)
class LibPin:
    number: str
    name: str
    kind: str
    x: float
    y: float
    unit: int


@dataclass(frozen=True)
class LibSymbol:
    lib_id: str
    tree: list[sexpr.Node]
    pins: tuple[LibPin, ...]
    is_power: bool

    def unit_pins(self, unit: int) -> list[LibPin]:
        return [pin for pin in self.pins if pin.unit in {0, unit}]

    @property
    def units(self) -> int:
        return max((pin.unit for pin in self.pins), default=1) or 1


def split_lib_id(lib_id: str) -> tuple[str, str]:
    library, sep, name = lib_id.partition(":")
    if not sep or not library or not name:
        msg = f"lib_id tiene que ser «Biblioteca:Símbolo»: {lib_id!r}"
        raise paths.LibraryError(msg)
    return library, name


@cache
def library_tree(library: str) -> list[sexpr.Node]:
    return sexpr.parse(paths.symbol_file(library).read_text(encoding="utf-8"))


def raw_symbol(library: str, name: str) -> list[sexpr.Node]:
    for symbol in sexpr.children(library_tree(library), "symbol"):
        if sexpr.atom(symbol) == name:
            return symbol
    msg = f"no hay ningún símbolo {name!r} en la biblioteca {library!r}"
    raise paths.LibraryError(msg)


def rename_units(node: list[sexpr.Node], old: str, new: str) -> list[sexpr.Node]:
    """Copia del símbolo con sus unidades (`Viejo_1_1`) renombradas a `Nuevo_1_1`."""
    out: list[sexpr.Node] = []
    for child in node:
        if sexpr.head(child) == "symbol" and isinstance(child, list):
            match = UNIT_NAME.match(sexpr.atom(child))
            if match and match.group("base") == old:
                suffix = f"_{match.group('unit')}_{match.group('style')}"
                child = [child[0], sexpr.q(new + suffix), *child[2:]]
        out.append(child)
    return out


def flatten(library: str, name: str) -> list[sexpr.Node]:
    """El símbolo con su `extends` resuelto, como lo guarda KiCad en `lib_symbols`."""
    symbol = raw_symbol(library, name)
    parent = sexpr.value(symbol, "extends")
    if parent is None:
        return list(symbol)
    base = rename_units(flatten(library, parent), parent, name)
    own = {sexpr.atom(p) for p in sexpr.children(symbol, "property")}
    own_heads = {sexpr.head(c) for c in symbol[2:] if sexpr.head(c) not in {"property", "extends"}}
    kept = [
        child for child in base[2:]
        if not (sexpr.head(child) == "property" and isinstance(child, list)
                and sexpr.atom(child) in own)
        and sexpr.head(child) not in own_heads
    ]
    extra = [c for c in symbol[2:] if sexpr.head(c) != "extends"]
    props = [c for c in extra if sexpr.head(c) == "property"]
    others = [c for c in extra if sexpr.head(c) != "property"]
    units = [c for c in kept if sexpr.head(c) == "symbol"]
    rest = [c for c in kept if sexpr.head(c) != "symbol"]
    return ["symbol", sexpr.q(name), *others, *rest, *props, *units]


def collect_pins(tree: list[sexpr.Node]) -> tuple[LibPin, ...]:
    pins: list[LibPin] = []
    for unit in sexpr.children(tree, "symbol"):
        match = UNIT_NAME.match(sexpr.atom(unit))
        if match is None or int(match.group("style")) > 1:
            continue
        for pin in sexpr.children(unit, "pin"):
            x, y, _ = sexpr.at_of(pin)
            number = sexpr.value(pin, "number") or ""
            pins.append(LibPin(number, sexpr.value(pin, "name") or "", sexpr.atom(pin, 1),
                               x, y, int(match.group("unit"))))
    return tuple(pins)


@cache
def load(lib_id: str) -> LibSymbol:
    library, name = split_lib_id(lib_id)
    tree = flatten(library, name)
    tree[1] = sexpr.q(lib_id)
    return LibSymbol(lib_id, tree, collect_pins(tree), sexpr.first(tree, "power") is not None)


def to_schematic(origin: Point, rotation: int, x: float, y: float) -> Point:
    """Un punto del símbolo (Y hacia arriba), girado `rotation` grados, en el esquema (Y abajo)."""
    if rotation not in RIGHT_ANGLES:
        msg = f"el giro de un símbolo tiene que ser 0, 90, 180 o 270: {rotation}"
        raise ValueError(msg)
    angle = math.radians(rotation)
    cos, sin = round(math.cos(angle)), round(math.sin(angle))
    rx, ry = x * cos - y * sin, x * sin + y * cos
    return (round(origin[0] + rx, SCHEMATIC_DECIMALS), round(origin[1] - ry, SCHEMATIC_DECIMALS))
