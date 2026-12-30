"""Capítulo 17: una mancha de condiciones iniciales del péndulo tras 60 pasos de 50 ms.

En gris la mancha inicial (θ = 1 ± 0,2 rad, ω = 0 ± 0,6 rad/s); en azul, transportada por el
Euler simpléctico (misma área); en amarillo, por Euler (2,29 veces el área).
"""

from typing import Final

from figures.calc_labels import legend
from figures.ode_num_symplectic import advect, blob, pend_euler, pend_symplectic, shoelace
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

H: Final = 0.05
STEPS: Final = 60
POINTS: Final = 400
CENTER: Final = (1.0, 0.0)
SEMI: Final = (0.2, 0.6)
OPACITY: Final = 0.35
PLOT: Final = Plot(70.0, 30.0, 360.0, 420.0, (-1.5, 1.5), (-6.0, 1.0))


def shape(c: Canvas, points: list[tuple[float, float]], color: str) -> None:
    pixels = [PLOT.px(x, y) for x, y in points]
    c.polygon(pixels, fill=color, opacity=OPACITY)
    c.line([*pixels, pixels[0]], color=color)


def draw() -> str:
    c = Canvas(500, 520)
    PLOT.frame(c, ticks([-1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5]),
               ticks([-6.0, -5.0, -4.0, -3.0, -2.0, -1.0, 0.0, 1.0]),
               "ángulo θ (rad)", "velocidad angular ω (rad/s)", x_grid=True)
    start = blob(CENTER, SEMI, POINTS)
    shape(c, start, MUTE)
    rows = [("al principio", MUTE)]
    for step, color, name in ((pend_symplectic, BLUE, "Euler simpléctico"),
                              (pend_euler, YEL, "Euler")):
        moved = advect(step, start, H, STEPS)
        shape(c, moved, color)
        ratio = decimal(shoelace(moved) / shoelace(start), 2)
        rows.append((f"{name}, área \N{MULTIPLICATION SIGN}{ratio}", color))
    legend(c, PLOT.left + 12, PLOT.top + 20, rows, backdrop=True)
    return c.render()
