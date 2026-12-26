"""Capítulo 7: la potencia admisible de una resistencia de película frente a la temperatura."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

STANDARD = [(-55, 100), (70, 100), (125, 0)]
POWER = [(-55, 100), (70, 100), (155, 0)]
SPACE = [(-55, 50), (70, 50), (125, 0)]


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 520, 260, (-55, 180), (0, 110))
    ax.frame(
        c, ticks([-55, 0, 25, 70, 125, 155, 180], unit="°C"),
        ticks([0, 25, 50, 75, 100], unit="%"),
        "temperatura ambiente junto a la resistencia", "potencia admisible (% de la nominal)",
        x_grid=True,
    )
    ax.curve(c, POWER, color=BLUE, width=2.5)
    ax.curve(c, STANDARD, color=INK)
    ax.curve(c, SPACE, color=YEL, dashed=True)
    ax.label(c, -50, 104, "modo potencia: película hasta 155 °C", BLUE)
    ax.label(c, 72, 78, "modo estándar: hasta 125 °C", INK)
    ax.label(c, -50, 56, "norma espacial (ECSS, tipo RLR): 50 %", YEL)
    ax.note(c, 72, 4, "rodilla a 70 °C", color=MUTE)
    return c.render()
