"""Capítulo 9: aprovechamiento de cada criterio en los circuitos de la vivienda (calculadora)."""

from figures.inst_cables import Bar, margin_bars
from figures.inst_model_cables import DROP_LIMIT, RESISTIVITY, SECTIONS, drop_mono_pct, table_iz
from figures.inst_model_common import ik_phase_neutral
from figures.inst_model_faults import HOT, board_loop, copper_loop
from figures.inst_model_house import DESIGNED_CIRCUITS, HOUSE_CIRCUITS
from figures.inst_model_protection import MAGNETIC
from figures.plot_axes import decimal
from figures.svg import Canvas, TextStyle

MINIMUM = {c.name: c.section for c in HOUSE_CIRCUITS}   # la calculadora parte de la ITC-BT-25
CURVE_C = MAGNETIC["C"][1]
COLUMN_W, LABEL_W, GAP = 190.0, 120.0, 30.0
TITLE = TextStyle(anchor="start", size=13, weight="bold")


def _chosen(name: str) -> float:
    """Primera sección, desde la mínima, con caída ≤ 3 % (los otros criterios no deciden aquí)."""
    circuit = DESIGNED_CIRCUITS[name]
    for s in SECTIONS:
        drop = drop_mono_pct(circuit.breaker, circuit.length, s, RESISTIVITY["Cu"][1])
        if s >= MINIMUM[name] and drop <= DROP_LIMIT["circuito"]:
            return s
    raise ValueError(name)


def draw() -> str:
    heat, drop, short = [], [], []
    for name, circuit in DESIGNED_CIRCUITS.items():
        current, length = circuit.breaker, circuit.length
        s = _chosen(name)
        label = f"{name} ({decimal(s)} mm²)"
        iz = table_iz(s, "B1", 2, "PVC")
        heat.append(Bar(label, current, iz, decimal(round(current / iz, 2), 2)))
        d = drop_mono_pct(current, length, s, RESISTIVITY["Cu"][1])
        limit = DROP_LIMIT["circuito"]
        drop.append(Bar("", d, limit, decimal(round(d / limit, 2), 2)))
        loop = board_loop("min") + copper_loop(s, length, HOT["circuito"])
        minimum = ik_phase_neutral(loop, "min")
        needed = CURVE_C * current
        short.append(Bar("", needed, minimum, decimal(round(needed / minimum, 2), 2)))
    top = 60.0
    c = Canvas(LABEL_W + 3 * COLUMN_W + 40, top + len(heat) * GAP + 10)
    titles = ("In / Iz", f"caída / {decimal(DROP_LIMIT['circuito'])} %",
              f"{decimal(CURVE_C)}·In / Icc mín.")
    x = 10.0
    for k, (title, bars) in enumerate(zip(titles, (heat, drop, short), strict=True)):
        width = COLUMN_W - 40 + (LABEL_W if k == 0 else 0)
        c.text(x + (LABEL_W if k == 0 else 0), 30, title, TITLE)
        margin_bars(c, x, top, width, bars, label_width=LABEL_W if k == 0 else 0.0)
        x += width + 40
    return c.render()
