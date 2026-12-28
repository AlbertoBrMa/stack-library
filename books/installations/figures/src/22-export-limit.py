"""Capítulo 22: un escalón de carga con dos lazos antivertido, muestreados cada 50 ms."""

from figures.grid_renewables import shade
from figures.inst_model_renewables import ExportLoop, export_trace
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, THIN
from figures.svg import Canvas

FAST = ExportLoop()
SLOW = ExportLoop(gain=0.05)
LIMIT_S = 2.0                     # plazo del anexo I de la ITC-BT-40


def draw() -> str:
    c = Canvas(640, 320)
    ax = Plot(60, 34, 550, 220, (0, 6), (-3, 3))
    shade(c, ax, FAST.step_s, FAST.step_s + LIMIT_S, "2 s para corregir", warm=True)
    ax.frame(c, ticks(range(7), unit="s"), ticks([-3, -2, -1, 0, 1, 2, 3], unit="kW"),
             "tiempo", "potencia de red (positiva: importa; negativa: vierte)")
    c.line([ax.px(0, 0), ax.px(6, 0)], color=INK, width=THIN)
    start = [(0.0, FAST.before_kw - (FAST.before_kw - FAST.target_kw))]
    ax.curve(c, start + export_trace(FAST), color=BLUE)
    ax.curve(c, start + export_trace(SLOW), color=INK, dashed=True)
    ax.label(c, 3.3, 1.0, "ganancia 0,4: corrige en 0,6 s", BLUE)
    ax.label(c, 3.3, -1.6, "ganancia 0,05: vierte 2,45 s", INK)
    ax.note(c, 3.6, -2.6, "escalón: 3 → 0,4 kW", color=MUTE)
    return c.render()
