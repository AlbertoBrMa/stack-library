"""Piezas de la parte I de *Sistemas eléctricos de potencia*: la red de referencia y matrices.

`reference_network` dibuja el esquema unifilar de la red de referencia del libro (siete nudos,
dos generadores, tres cargas) con los símbolos de `grid_oneline`; con `zones=True` sombrea
además sus tres zonas de tensión. `matrix_pattern` dibuja el patrón de una matriz dispersa:
casillas vacías, no nulas, de la diagonal o de relleno, con los nombres de filas y columnas.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Final, Literal

from figures import grid_oneline as one
from figures.grid_model import (
    REF_LOADS,
    REF_UNITS,
    S_BASE_MVA,
    U_GEN_KV,
    U_HV_KV,
    Load,
    i_base,
    line_label,
    z_base,
)
from figures.plot_axes import decimal
from figures.style import ACCENT, BG, BLUE_BG, INK, MUTE, SMALL_SIZE, WARM, YEL_BG, Tone
from figures.svg import Canvas, Point, TextStyle

WIDTH: Final = 640.0            # px que ocupa la red de referencia
HEIGHT: Final = 400.0
BUS_Y_TOP: Final = 180.0        # y de los nudos N1 y N3
BUS_Y_BOTTOM: Final = 320.0     # y de N2, N4 y N5
GEN_BUS_Y: Final = 90.0         # y de los nudos G1 y G3 (20 kV)
GEN_TOP: Final = 26.0           # y de la parte de arriba de los generadores
TRAFO_DROP: Final = 8.0         # cable de la barra de 20 kV al transformador
ZONE_LINE: Final = 16.0         # interlineado de los rótulos de las zonas
ZONE_RADIUS: Final = 8.0
BASE_DIGITS: Final = 4          # cifras significativas de las corrientes base
NAME: Final = TextStyle(anchor="end", weight="600")
LINE_LABEL: Final = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
ZONE_TEXT: Final = TextStyle(size=SMALL_SIZE, anchor="start", color=INK)

# Nudo: (x inicial, x final, y) de su barra.
BUSES: Final[Mapping[str, tuple[float, float, float]]] = {
    "N1": (70, 210, BUS_Y_TOP), "N3": (400, 560, BUS_Y_TOP),
    "N2": (70, 210, BUS_Y_BOTTOM), "N4": (290, 410, BUS_Y_BOTTOM), "N5": (480, 600, BUS_Y_BOTTOM),
    "G1": (90, 150, GEN_BUS_Y), "G3": (460, 520, GEN_BUS_Y),
}
# Línea: recorrido en píxeles (empieza y acaba en una barra) y dónde va su rótulo.
LINE_PATHS: Final[Mapping[str, tuple[Sequence[Point], Point]]] = {
    "L12": (((90, BUS_Y_TOP), (90, BUS_Y_BOTTOM)), (96, 250)),
    "L13": (((190, BUS_Y_TOP), (190, 215), (410, 215), (410, BUS_Y_TOP)), (250, 205)),
    "L24": (((190, BUS_Y_BOTTOM), (190, 285), (310, 285), (310, BUS_Y_BOTTOM)), (200, 275)),
    "L34": (((440, BUS_Y_TOP), (440, 250), (370, 250), (370, BUS_Y_BOTTOM)), (446, 228)),
    "L35": (((545, BUS_Y_TOP), (545, BUS_Y_BOTTOM)), (551, 250)),
    "L45": (((400, BUS_Y_BOTTOM), (400, 290), (500, 290), (500, BUS_Y_BOTTOM)), (414, 280)),
}
UNIT_X: Final[Mapping[str, float]] = {"G1": 120.0, "G3": 490.0}
LOAD_X: Final[Mapping[str, float]] = {"N2": 140.0, "N4": 340.0, "N5": 520.0}
GEN_STUB: Final = 2 * one.GEN_RADIUS       # alto del círculo del generador


@dataclass(frozen=True)
class Zone:
    """Rectángulo sombreado de una zona de tensión, con su rótulo en `label` (arriba a la izq.)."""

    x: float
    y: float
    w: float
    h: float
    label: Point
    lines: Sequence[str]
    fill: str


def _bases(u_kv: float) -> str:
    """Rótulo «Ib = 262,4 A, Zb = 484 Ω» de una zona, con Ib en cuatro cifras significativas."""
    ib = float(f"{i_base(u_kv):.{BASE_DIGITS}g}")
    return f"Ib = {decimal(ib)} A, Zb = {decimal(z_base(u_kv))} Ω"


def _zones() -> tuple[Zone, ...]:
    high = (f"{U_HV_KV:g} kV: Ub = {U_HV_KV:g} kV, {_bases(U_HV_KV)} · "
            f"Sb = {S_BASE_MVA:g} MVA en las tres zonas")
    low = (f"{U_GEN_KV:g} kV: Ub = {U_GEN_KV:g} kV", _bases(U_GEN_KV))
    return (
        Zone(20, 125, 610, 268, (28, 378), (high,), BLUE_BG),
        Zone(20, 4, 280, 106, (146, 34), low, YEL_BG),
        Zone(310, 4, 320, 106, (318, 34), low, YEL_BG),
    )


def load_label(load: Load, *, units: bool) -> str:
    """Rótulo «C2: 200 MW + 80 Mvar» (o «C4: 150 + 50» sin las unidades)."""
    p, q = (f"{load.p_mw:g} MW", f"{load.q_mvar:g} Mvar") if units else (
        f"{load.p_mw:g}", f"{load.q_mvar:g}")
    return f"{load.name}: {p} + {q}"


def _zone(c: Canvas, z: Zone) -> None:
    c.rect(z.x, z.y, z.w, z.h, tone=Tone(z.fill, MUTE), dashed=True, radius=ZONE_RADIUS)
    for k, text in enumerate(z.lines):
        c.text(z.label[0], z.label[1] + ZONE_LINE * k, text, ZONE_TEXT)


def _unit(c: Canvas, bus_name: str, x: float, gen_label: str, trafo_label: str) -> None:
    gy = BUSES[bus_name][2]
    one.generator(c, x, GEN_TOP, gen_label)
    c.line([(x, GEN_TOP + GEN_STUB), (x, gy)])
    bottom = one.transformer(c, x, gy + TRAFO_DROP, trafo_label)
    c.line([(x, gy), (x, gy + TRAFO_DROP)])
    c.line([bottom, (x, BUS_Y_TOP)])


def reference_network(c: Canvas, *, zones: bool = False) -> None:
    """Esquema unifilar de la red de referencia en un lienzo de WIDTH por HEIGHT píxeles."""
    if zones:
        for zone in _zones():
            _zone(c, zone)
    for name, (path, (lx, ly)) in LINE_PATHS.items():
        c.line(path)
        c.text(lx, ly, line_label(name), LINE_LABEL)
    for u in REF_UNITS:
        gen_label = "" if zones else f"{u.gen} · {u.mva:g} MVA"
        _unit(c, u.gen, UNIT_X[u.gen], gen_label, f"{u.trafo} · {u.mva:g} MVA")
    for k, ld in enumerate(REF_LOADS):
        one.load(c, LOAD_X[ld.bus], BUSES[ld.bus][2], load_label(ld, units=k == 0))
    for name, (x1, x2, y) in BUSES.items():
        one.bus(c, x1, x2, y, accent=name.startswith("G"))
        c.text(x1 - one.LABEL_GAP, y, name, NAME)


type CellKind = Literal["", "x", "d", "f"]

CELL_TONES: Final[Mapping[str, Tone]] = {
    "": Tone(BG, MUTE), "x": Tone(MUTE, MUTE), "d": ACCENT, "f": WARM,
}


def matrix_pattern(
    c: Canvas, x: float, y: float, cells: Sequence[Sequence[CellKind]], names: Sequence[str],
    *, cell: float = 26.0,
) -> Point:
    """Patrón de una matriz cuadrada con su esquina en (x, y); devuelve la esquina de abajo a la
    derecha. Cada casilla es "" (cero), "x" (no nulo), "d" (diagonal) o "f" (relleno)."""
    n = len(cells)
    head = TextStyle(size=SMALL_SIZE, color=MUTE)
    for k, name in enumerate(names):
        c.text(x + cell * (k + 0.5), y - 10, name, head)
        c.text(x - 8, y + cell * (k + 0.5), name, TextStyle(size=SMALL_SIZE, color=MUTE,
                                                            anchor="end"))
    for i, row in enumerate(cells):
        for j, kind in enumerate(row):
            tone = CELL_TONES[kind]
            if kind == "d":
                tone = Tone(ACCENT.stroke, ACCENT.stroke)
            c.rect(x + cell * j + 1, y + cell * i + 1, cell - 2, cell - 2, tone=tone, radius=2,
                   width=1)
    return x + cell * n, y + cell * n


def pattern_from_edges(
    n: int, edges: Sequence[tuple[int, int]], fill: Sequence[tuple[int, int]] = (),
) -> list[list[CellKind]]:
    """Patrón de una matriz de admitancias: diagonal, una pareja por arista y el relleno."""
    cells: list[list[CellKind]] = [["d" if i == j else "" for j in range(n)] for i in range(n)]
    for kind, pairs in (("x", edges), ("f", fill)):
        for i, j in pairs:
            cells[i][j] = cells[j][i] = "x" if kind == "x" else "f"
    return cells


__all__ = [
    "BUSES", "HEIGHT", "LINE_PATHS", "WIDTH", "CellKind", "load_label", "matrix_pattern",
    "pattern_from_edges", "reference_network",
]
