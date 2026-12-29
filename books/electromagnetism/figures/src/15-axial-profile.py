"""Capítulo 15: B en el eje, relativo al centro: Helmholtz, una sola bobina y anti-Helmholtz."""

from figures.em_model_magneto import ANTI_HELMHOLTZ, HELMHOLTZ, loop_field
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, THIN, YEL
from figures.svg import Canvas

PAIR = HELMHOLTZ.pair
MM = 1e3
SPAN = 100.0
B0 = PAIR.centre(1.0)
HALF = PAIR.spacing / 2


def helmholtz(z: float) -> float:
    return PAIR.field(1.0, 0.0, z / MM)[1] / B0


def anti(z: float) -> float:
    return ANTI_HELMHOLTZ.field(1.0, 0.0, z / MM)[1] / B0


def single(z: float) -> float:
    """Una sola bobina en z = -R/2 con todas las espiras del par (2N), con la misma escala."""
    return 2 * PAIR.turns * loop_field(PAIR.radius, 0.0, z / MM + HALF)[1] / B0


def draw() -> str:
    c = Canvas(620, 400)
    plot = Plot(70, 30, 520, 280, (-SPAN, SPAN), (-0.6, 1.5))
    plot.frame(c, ticks([-100, -50, 0, 50, 100], unit="mm"),
               ticks([-0.5, 0, 0.5, 1.0, 1.5], digits=1), "posición en el eje, z", "B / B(centro)")
    for z in (-HALF * MM, HALF * MM):
        c.line([plot.px(z, -0.6), plot.px(z, 1.5)], color=MUTE, width=THIN, dashed=True)
    plot.function(c, single, color=MUTE, dashed=True)
    plot.function(c, anti, color=YEL)
    plot.function(c, helmholtz, color=BLUE)
    plot.label(c, -95, 1.3, "una bobina con 2N espiras", MUTE)
    plot.label(c, 10, 1.08, "Helmholtz", BLUE)
    plot.label(c, 50, -0.35, "anti-Helmholtz", YEL)
    return c.render()
