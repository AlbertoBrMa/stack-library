"""Escribir un esquema de KiCad (`.kicad_sch`) desde Python, de forma determinista.

    sch = Schematic("led-demo")
    r1 = sch.symbol("Device:R", "R1", "470", (101.6, 76.2), footprint="Resistor_THT:…")
    sch.label("LED_A", r1.pin("2"))
    sch.write(carpeta)

Las coordenadas van en milímetros, con Y hacia abajo, y los símbolos se colocan en la rejilla de
1,27 mm (si no, el ERC avisa de extremos fuera de rejilla). Los UUID salen de `uuid5` a partir del
nombre del proyecto y de lo que identifica cada elemento: generar dos veces da el mismo fichero.
"""

import itertools
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from kicad import paths, sexpr, symbols
from kicad.project import write_project
from kicad.symbols import Point

VERSION = "20260306"
GENERATOR = "stack-library"
GRID = 1.27
GRID_TOLERANCE = 1e-6
FONT: list[sexpr.Node] = ["effects", ["font", ["size", "1.27", "1.27"]]]
HIDDEN_PROPERTIES = {"Footprint", "Datasheet", "Description"}
NAMESPACE = uuid.UUID("6b1f3c1e-8c9b-5d2a-9f40-3c2e7a1d5b10")


def on_grid(point: Point) -> Point:
    for coordinate in point:
        steps = coordinate / GRID
        if abs(steps - round(steps)) > GRID_TOLERANCE:
            msg = f"{point} no está en la rejilla de {GRID} mm del esquema"
            raise ValueError(msg)
    return point


def at(point: Point, angle: float = 0) -> list[sexpr.Node]:
    return ["at", sexpr.num(point[0]), sexpr.num(point[1]), sexpr.num(angle)]


@dataclass(frozen=True)
class PlacedSymbol:
    """Un símbolo ya colocado: su referencia y el extremo de cada pin en el esquema."""

    reference: str
    lib_id: str
    pins: dict[str, Point]
    names: dict[str, str]

    def pin(self, key: str) -> Point:
        """Extremo del pin por número («2») o, si no hay uno con ese número, por nombre («A»)."""
        if key in self.pins:
            return self.pins[key]
        numbers = [n for n, name in self.names.items() if name == key]
        if len(numbers) != 1:
            msg = f"{self.reference} ({self.lib_id}) no tiene un único pin {key!r}"
            raise KeyError(msg)
        return self.pins[numbers[0]]


@dataclass
class Schematic:
    name: str
    title: str = ""
    paper: str = "A4"
    items: list[sexpr.Node] = field(default_factory=list)
    placed: dict[str, PlacedSymbol] = field(default_factory=dict)
    used_keys: set[str] = field(default_factory=set)
    power_count: int = 0
    footprint_libraries: set[str] = field(default_factory=set)

    @property
    def root(self) -> uuid.UUID:
        return uuid.uuid5(NAMESPACE, self.name)

    def uid(self, key: str) -> str:
        """UUID estable del elemento `key`; si se repite, se numera la repetición."""
        unique, n = key, 1
        while unique in self.used_keys:
            n += 1
            unique = f"{key}#{n}"
        self.used_keys.add(unique)
        return sexpr.q(str(uuid.uuid5(self.root, unique)))

    def symbol(
        self, lib_id: str, reference: str, value: str, position: Point, *,
        footprint: str = "", rotation: int = 0, unit: int = 1,
    ) -> PlacedSymbol:
        """Coloca un símbolo de biblioteca y devuelve dónde quedan sus pines."""
        if reference in self.placed and unit == 1:
            msg = f"la referencia {reference} ya está en el esquema"
            raise ValueError(msg)
        lib = symbols.load(lib_id)
        on_grid(position)
        if footprint:
            self.footprint_libraries.add(symbols.split_lib_id(footprint)[0])
        pins = lib.unit_pins(unit)
        ends = {p.number: symbols.to_schematic(position, rotation, p.x, p.y) for p in pins}
        self.items.append(self.symbol_node(lib, reference, value, footprint,
                                           (position, rotation, unit)))
        placed = PlacedSymbol(reference, lib_id, ends, {p.number: p.name for p in pins})
        self.placed[reference if unit == 1 else f"{reference}:{unit}"] = placed
        return placed

    def symbol_node(
        self, lib: symbols.LibSymbol, reference: str, value: str, footprint: str,
        where: tuple[Point, int, int],
    ) -> list[sexpr.Node]:
        position, rotation, unit = where
        overrides = {"Reference": reference, "Value": value, "Footprint": footprint}
        props = [self.property_node(p, overrides, where)
                 for p in sexpr.children(lib.tree, "property")
                 # Ni `ki_…` ni las notas `(property private …)` van a la instancia:
                 # KiCad no lee un esquema con una propiedad privada copiada como si fuera normal.
                 if not sexpr.atom(p).startswith("ki_") and sexpr.atom(p) != "private"]
        flags = [list(sexpr.first(lib.tree, k) or [k, "yes"])
                 for k in ("exclude_from_sim", "in_bom", "on_board", "in_pos_files")]
        key = f"symbol/{reference}/{unit}"
        pins: list[sexpr.Node] = [
            ["pin", sexpr.q(p.number), ["uuid", self.uid(f"{key}/pin/{p.number}")]]
            for p in lib.unit_pins(unit)
        ]
        path: list[sexpr.Node] = [
            "path", sexpr.q(f"/{self.root}"),
            ["reference", sexpr.q(reference)], ["unit", str(unit)],
        ]
        return [
            "symbol", ["lib_id", sexpr.q(lib.lib_id)], at(position, rotation), ["unit", str(unit)],
            *flags, ["dnp", "no"], ["uuid", self.uid(key)], *props, *pins,
            ["instances", ["project", sexpr.q(self.name), path]],
        ]

    def property_node(
        self, prop: list[sexpr.Node], overrides: dict[str, str], where: tuple[Point, int, int],
    ) -> list[sexpr.Node]:
        name = sexpr.atom(prop)
        text = overrides.get(name, sexpr.atom(prop, 2))
        x, y, angle = sexpr.at_of(prop)
        point = symbols.to_schematic(where[0], where[1], x, y)
        # Los textos giran con el símbolo, pero nunca quedan cabeza abajo.
        rest = [c for c in prop[3:] if sexpr.head(c) != "at"]
        if name in HIDDEN_PROPERTIES and sexpr.first(prop, "hide") is None:
            rest.insert(len(rest) - 1, ["hide", "yes"])
        return ["property", sexpr.q(name), sexpr.q(text), at(point, (angle + where[1]) % 180),
                *rest]

    def power(self, lib_id: str, position: Point, *, rotation: int = 0) -> Point:
        """Símbolo de alimentación («power:GND», «power:+5V», «power:PWR_FLAG»); devuelve su pin."""
        self.power_count += 1
        prefix = "#FLG" if lib_id.endswith("PWR_FLAG") else "#PWR"
        placed = self.symbol(lib_id, f"{prefix}{self.power_count:02d}",
                             symbols.split_lib_id(lib_id)[1], position, rotation=rotation)
        return next(iter(placed.pins.values()))

    def label(self, name: str, position: Point, *, angle: int = 0) -> None:
        """Etiqueta de red local: une todo lo que toca con las demás etiquetas del mismo nombre."""
        self.items.append(["label", sexpr.q(name), at(on_grid(position), angle), FONT,
                           ["uuid", self.uid(f"label/{name}/{position}")]])

    def wire(self, *points: Point) -> None:
        """Cable por los puntos dados, tramo a tramo."""
        for start, end in itertools.pairwise(points):
            pts: list[sexpr.Node] = [
                "pts", ["xy", *map(sexpr.num, on_grid(start))], ["xy", *map(sexpr.num, end)],
            ]
            self.items.append(["wire", pts, ["stroke", ["width", "0"], ["type", "default"]],
                               ["uuid", self.uid(f"wire/{start}/{end}")]])

    def junction(self, position: Point) -> None:
        self.items.append(["junction", at(on_grid(position))[:3], ["diameter", "0"],
                           ["color", "0", "0", "0", "0"],
                           ["uuid", self.uid(f"junction/{position}")]])

    def no_connect(self, position: Point) -> None:
        """Marca de pin sin conectar a propósito (el ERC deja de avisar de él)."""
        self.items.append(["no_connect", at(position)[:3],
                           ["uuid", self.uid(f"no_connect/{position}")]])

    def text(self, content: str, position: Point) -> None:
        self.items.append(["text", sexpr.q(content), at(position), FONT,
                           ["uuid", self.uid(f"text/{content}")]])

    def libraries(self) -> list[str]:
        return sorted({p.lib_id.split(":")[0] for p in self.placed.values()})

    def tree(self) -> list[sexpr.Node]:
        lib_ids = sorted({p.lib_id for p in self.placed.values()})
        title: list[sexpr.Node] = ["title_block", ["title", sexpr.q(self.title)]]
        return [
            "kicad_sch", ["version", VERSION], ["generator", sexpr.q(GENERATOR)],
            ["uuid", sexpr.q(str(self.root))], ["paper", sexpr.q(self.paper)],
            *([title] if self.title else []),
            ["lib_symbols", *(symbols.load(i).tree for i in lib_ids)],
            *self.items,
            ["sheet_instances", ["path", sexpr.q("/"), ["page", sexpr.q("1")]]],
            ["embedded_fonts", "no"],
        ]

    def write(self, out: Path) -> None:
        """Escribe el esquema, el proyecto y la tabla de bibliotecas de símbolos."""
        out.mkdir(parents=True, exist_ok=True)
        sheet = out / f"{self.name}.kicad_sch"
        sheet.write_text(sexpr.dump(self.tree()) + "\n", encoding="utf-8")
        for table, libraries in ((paths.SYMBOL_TABLE, self.libraries()),
                                 (paths.FOOTPRINT_TABLE, sorted(self.footprint_libraries))):
            (out / table).write_text(paths.lib_table(table, libraries), encoding="utf-8")
        write_project(out, self.name)

