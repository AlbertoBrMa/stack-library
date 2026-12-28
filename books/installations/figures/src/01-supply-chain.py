"""Capítulo 1: del centro de transformación al enchufe, en dos filas de bloques."""

from itertools import pairwise

from figures.blocks import BlockDiagram, Box
from figures.inst_model_house import CPM_FUSE, DI_LENGTH, HOUSE_CIRCUITS, HOUSE_IGA
from figures.inst_model_supply import (
    CT_KVA,
    FEEDER_LENGTH,
    FEEDER_PHASE,
    LV_NO_LOAD_KV,
    MV_KV,
    SERVICE_LENGTH,
    SERVICE_SECTION,
)
from figures.plot_axes import decimal
from figures.style import ACCENT, MUTE, MUTED, PLAIN, WARM, Tone

W, BOX_W, BOX_H, GAP = 850, 180, 74, 26
ROW1, ROW2 = 62, 262
TIMES = "\N{MULTIPLICATION SIGN}"

type Rows = list[tuple[str, list[str]]]


def column(k: int) -> float:
    return 30 + k * (BOX_W + GAP)


def _row(d: BlockDiagram, y: float, title: str, items: Rows, tone: Tone) -> list[Box]:
    """Grupo con una fila de cajas unidas por flechas, de izquierda a derecha."""
    d.group(16, y - 44, len(items) * (BOX_W + GAP) - GAP + 28, BOX_H + 60, title, tone=tone)
    boxes = [d.box(column(k), y, BOX_W, BOX_H, t, lines, tone=PLAIN)
             for k, (t, lines) in enumerate(items)]
    for a, b in pairwise(boxes):
        d.arrow(a.right(), b.left())
    return boxes


def draw() -> str:
    d = BlockDiagram(W, 366)
    grid = [
        ("CT", ["centro de transformación",
                f"{CT_KVA} kVA, {decimal(MV_KV)}/{decimal(LV_NO_LOAD_KV)} kV"]),
        ("línea de BT", [f"subterránea, {decimal(FEEDER_LENGTH)} m", f"Al {FEEDER_PHASE} mm²"]),
        ("CS", ["caja de seccionamiento", "en la fachada"]),
        ("acometida", [f"{decimal(SERVICE_LENGTH)} m", f"Al 2 {TIMES} {SERVICE_SECTION} mm²"]),
    ]
    top = _row(d, ROW1, "red de distribución, de la distribuidora", grid, MUTED)
    link = [
        ("CPM", ["caja de protección y medida", f"fusibles {CPM_FUSE} A y contador"]),
        ("DI", ["derivación individual", f"{decimal(DI_LENGTH)} m"]),
        ("cuadro general", [f"IGA {HOUSE_IGA} A", "y diferenciales"]),
    ]
    low = _row(d, ROW2, "instalación de enlace, del usuario", link, ACCENT)
    x_int = column(3)
    d.group(x_int - 14, ROW2 - 44, BOX_W + 28, BOX_H + 60, "instalación interior", tone=WARM)
    names = f"{HOUSE_CIRCUITS[0].name} a {HOUSE_CIRCUITS[-1].name}"
    inner = d.box(x_int, ROW2, BOX_W, BOX_H, f"circuitos {names}",
                  ["hasta los enchufes", "y los puntos de luz"], tone=PLAIN)
    d.arrow(low[-1].right(), inner.left())
    limit_y = (ROW1 + BOX_H + ROW2 - 44 + 16) / 2
    d.canvas.line([(8, limit_y), (W - 8, limit_y)], color=MUTE, dashed=True)
    d.label(12, limit_y - 10, "límite de propiedad", anchor="start")
    start, end = top[-1].bottom(), low[0].left()
    turn_y = limit_y + 18
    d.arrow(start, (start[0], turn_y), (8, turn_y), (8, end[1]), end)
    return d.svg()
