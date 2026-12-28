"""Capítulo 3: inductancia y fuerza del electroimán del libro frente al entrehierro."""

from figures.mach_magnetic import Electromagnet
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, YEL
from figures.svg import Canvas

EM = Electromagnet()
GS = [0.4 + 2.6 * k / 200 for k in range(201)]   # mm


def draw() -> str:
    c = Canvas(620, 600)
    gaps = ticks([0.5, 1, 1.5, 2, 2.5, 3])
    ax = Plot(80, 40, 480, 210, (0.4, 3.0), (0.1, 20.0), y_log=True)
    ax.frame(c, gaps, [(0.1, "0,1 N"), (1, "1 N"), (10, "10 N")], "entrehierro g en cada pata (mm)",
             "fuerza de atracción con 12 V (206 mA)")
    ax.curve(c, [(g, EM.force(g * 1e-3)) for g in GS], color=BLUE)
    ax.curve(c, [(g, EM.force(g * 1e-3, fringing=True)) for g in GS], color=YEL, dashed=True)
    ax.label(c, 1.05, 3.0, "ideal: B²·A/\N{MICRO SIGN}0", BLUE)
    ax.label(c, 1.9, 0.18, "con la corrección del borde", YEL)
    ax2 = Plot(80, 350, 480, 190, (0.4, 3.0), (0, 0.16))
    ax2.frame(c, gaps, ticks([0, 0.04, 0.08, 0.12, 0.16], 2, "H"),
              "entrehierro g en cada pata (mm)", "inductancia de la bobina")
    ax2.curve(c, [(g, EM.inductance(g * 1e-3)) for g in GS], color=BLUE)
    ax2.curve(c, [(g, EM.inductance(g * 1e-3, fringing=True)) for g in GS], color=YEL,
              dashed=True)
    ax2.label(c, 1.6, 0.075, "con la corrección del borde", YEL)
    ax2.label(c, 0.85, 0.035, "ideal", BLUE)
    return c.render()
