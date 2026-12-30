"""Capítulo 3: la descarga del RC en escala lineal y en escala semilogarítmica."""

from typing import Final

from figures.calc_func import title
from figures.calc_model_rc import V_SOURCE, rc_discharge_voltage
from figures.plot_axes import Plot, decades, ticks
from figures.style import BLUE
from figures.svg import Canvas

PANEL_H: Final = 265.0
T_TICKS: Final = ticks((0, 1, 2, 3, 4, 5), unit="s")


def draw() -> str:
    c = Canvas(600, 2 * PANEL_H)
    title(c, 80, 14, "eje vertical lineal")
    linear = Plot(80, 60, 470, 160, (0.0, 5.0), (0.0, V_SOURCE))
    linear.frame(c, T_TICKS, ticks((0, 1, 2, 3, 4, 5)), "t", "v (V)")
    linear.function(c, rc_discharge_voltage, color=BLUE)
    title(c, 80, PANEL_H + 14, "eje vertical logarítmico")
    log = Plot(80, PANEL_H + 60, 470, 160, (0.0, 5.0), (0.01, 10.0), y_log=True)
    log.frame(c, T_TICKS, decades(0.01, 10.0), "t", "v (V)")
    log.function(c, rc_discharge_voltage, color=BLUE)
    log.label(c, 2.6, 0.5, "v = 5·e^(\N{MINUS SIGN}t): una recta", BLUE)
    return c.render()
