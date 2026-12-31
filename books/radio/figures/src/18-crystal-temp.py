"""Capítulo 18: error de frecuencia de un cristal AT frente a la temperatura, con la tolerancia
de un TCXO."""

from typing import Final

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, WARM
from figures.svg import Canvas, TextStyle

WIDTH: Final = 600.0
HEIGHT: Final = 344.0
PLOT: Final = Plot(70.0, 24.0, 500.0, 240.0, (-20.0, 70.0), (-80.0, 10.0))
TURNOVER: Final = 25.0
CURVATURE: Final = 0.035  # ppm/°C², ejemplo ilustrativo de un corte AT


def cristal(temp: float) -> float:
    """Error en ppm: parábola con su máximo, cero, a 25 °C (ilustrativa, no una hoja de datos)."""
    return -CURVATURE * (temp - TURNOVER) ** 2


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(
        c,
        ticks((-20, 0, 25, 50, 70), 0, "°C"),
        ticks((-80, -60, -40, -20, 0), 0, "ppm"),
        "temperatura",
        "error de frecuencia",
    )
    PLOT.curve(c, [(-20.0, 2.5), (70.0, 2.5)], color=MUTE, dashed=True)
    PLOT.curve(c, [(-20.0, -2.5), (70.0, -2.5)], color=MUTE, dashed=True)
    PLOT.function(c, cristal, steps=160, color=BLUE)
    PLOT.label(c, 45.0, cristal(45.0), "cristal AT sin compensar", BLUE)
    PLOT.label(c, -15.0, 2.5, "TCXO: ±2,5 ppm", WARM.stroke)
    c.text(
        WIDTH / 2,
        HEIGHT - 10,
        "ejemplo ilustrativo: la forma es parabólica y el vértice está a 25 °C",
        TextStyle(size=12, color=MUTE),
    )
    return c.render()
