"""Capítulo 4: ciclos hasta el fallo frente al salto de temperatura (Norris-Landzberg, ΔT)."""

from figures.plot_axes import Plot, logspace, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

REFERENCE = 165.0
MODELS = (("estaño-plomo, n = 1,9", 1.9, INK), ("sin plomo (Pan), n = 2,65", 2.65, BLUE))


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(90, 40, 500, 280, (10, 200), (0.5, 10_000), x_log=True, y_log=True)
    x_ticks = ticks([10, 20, 30, 50, 100, 165], unit="K")
    y_ticks = ticks([1, 10, 100, 1000, 10_000])
    ax.frame(c, x_ticks, y_ticks, "salto de temperatura en cada ciclo, ΔT",
             "ciclos hasta el fallo (relativos a ΔT = 165 K)", x_grid=True)
    xs = logspace(10, 200, 100)
    for _name, n, color in MODELS:
        ax.curve(c, [(x, (x / REFERENCE) ** -n) for x in xs], color=color)
    ax.label(c, 11, 22, MODELS[0][0], INK)
    ax.label(c, 11, 3000, MODELS[1][0], BLUE)
    ax.note(c, 160, 0.62, "ensayo de \N{MINUS SIGN}40 a 125 °C", color=MUTE, anchor="end")
    return c.render()
