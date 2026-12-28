"""Capítulo 26: diagrama fasorial del neutro cortado, con el centro de la estrella desplazado."""

from figures.grid_oneline import NOTE
from figures.inst_model_common import U_PHASE
from figures.inst_model_neutral import STREET_CASE_W as CASE_W
from figures.inst_model_neutral import floating_neutral, phase_sources
from figures.phasor import Phasor, PhasorFrame, draw_phasors
from figures.plot_axes import decimal
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

NAMES = ("L1", "L2", "L3")
OFFSETS = ((30.0, 22.0), (-62.0, 0.0), (-62.0, 0.0))   # rótulos de las tensiones en las cargas


def draw() -> str:
    c = Canvas(560, 500)
    frame = PhasorFrame((250.0, 250.0), 0.85)
    sources, vn = phase_sources(), floating_neutral(CASE_W)
    items = [Phasor(e, f"{name}: {decimal(U_PHASE)} V", color=MUTE, dashed=True)
             for e, name in zip(sources, NAMES, strict=True)]
    items.append(Phasor(vn, f"neutro desplazado {decimal(round(abs(vn)))} V", color=BLUE,
                        label_at=(-75.0, -18.0)))
    for e, p, offset in zip(sources, CASE_W, OFFSETS, strict=True):
        u = abs(e - vn)
        items.append(Phasor(e - vn, f"{decimal(round(u))} V ({decimal(p / 1000)} kW)", tail=vn,
                            color=INK, label_at=offset))
    draw_phasors(c, frame, items)
    ox, oy = frame.px(0j)
    c.text(ox + 8, oy - 12, "N de la red", NOTE)
    return c.render()
