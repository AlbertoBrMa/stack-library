"""Capítulo 6: el transitorio del puente con dos condensadores, resuelto con una sola LU.

Vt no tiene condensador y salta al instante: su curva empieza en el primer paso, no en t = 0.
"""


from figures.la_sys_model import STEP_MS, bridge_solution, bridge_transient
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

END_MS = 6.0
STEPS = round(END_MS / STEP_MS)
PLOT = Plot(60, 30, 520, 260, (0.0, END_MS), (0.0, 10.0))
CURVES = (("Vt", INK, 1), ("Va", BLUE, 0), ("Vb", YEL, 0))
LABEL_X = 4.6
LABEL_LIFT = 0.45


def draw() -> str:
    c = Canvas(640, 350)
    PLOT.frame(c, ticks(range(7)), ticks(range(0, 11, 2)), "t (ms)", "tensión (V)")
    trace = bridge_transient(STEPS)
    for k, ((name, color, first), final) in enumerate(zip(CURVES, bridge_solution(), strict=True)):
        PLOT.curve(c, [(t, v[k]) for t, v in trace[first:]], color=color)
        PLOT.label(c, LABEL_X, float(final) + LABEL_LIFT, f"{name} → {final} V", color)
    return c.render()
