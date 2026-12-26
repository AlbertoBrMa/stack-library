"""Capítulo 22: lo que lee un óhmetro a dos hilos frente a la medida a cuatro hilos."""

from figures.plot_axes import Plot, logspace
from figures.style import BLUE, MUTE, MUTED, YEL
from figures.svg import Canvas

R_PROBES = 0.25   # ohmios de las puntas, el valor del capítulo
R_LO, R_HI = 1e-3, 1.0
HEALTHY = (0.010, 0.050)

TICKS = [(1e-3, "1 m\N{OHM SIGN}"), (1e-2, "10 m\N{OHM SIGN}"),
         (1e-1, "100 m\N{OHM SIGN}"), (1.0, "1 \N{OHM SIGN}")]


def draw() -> str:
    c = Canvas(660, 330)
    ax = Plot(80, 40, 550, 220, (R_LO, R_HI), (R_LO, 2.0), x_log=True, y_log=True)
    x0, y_top = ax.px(HEALTHY[0], 2.0)
    x1, y_bottom = ax.px(HEALTHY[1], R_LO)
    c.rect(x0, y_top, x1 - x0, y_bottom - y_top, tone=MUTED, radius=0, width=0)
    ax.frame(c, TICKS, TICKS, "resistencia real del contacto", "lectura", x_grid=True)
    rs = logspace(R_LO, R_HI, 120)
    ax.curve(c, [(r, r) for r in rs], color=BLUE)
    ax.curve(c, [(r, r + R_PROBES) for r in rs], color=YEL)
    ax.label(c, 1.2e-3, 0.45, "dos hilos, 0,25 \N{OHM SIGN} de puntas", YEL)
    ax.label(c, 0.07, 0.03, "cuatro hilos", BLUE)
    ax.note(c, 0.0105, 1.4e-3, "contactos sanos", color=MUTE)
    return c.render()
