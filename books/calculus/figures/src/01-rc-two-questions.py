"""Capítulo 1: la pendiente de la tensión en t = 1 s y el área bajo la corriente de 0 a 2 s."""

from typing import Final

from figures.calc_common import dot, shade_under, straight
from figures.calc_func import guides
from figures.calc_model_rc import (
    rc_charge_millicoulombs,
    rc_charge_slope,
    rc_charge_voltage,
    rc_current_ma,
)
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, BLUE_BG, INK
from figures.svg import Canvas

WIDTH: Final = 600.0
PANEL_H: Final = 250.0
T_MAX: Final = 5.0
T_SLOPE: Final = 1.0
T_AREA: Final = 2.0
TANGENT_HALF: Final = 0.8
TIME_TICKS: Final = ticks((0, 1, 2, 3, 4, 5), unit="s")


def voltage_panel(c: Canvas) -> None:
    ax = Plot(80, 30, 470, 170, (0.0, T_MAX), (0.0, 5.5))
    ax.frame(c, TIME_TICKS, ticks((0, 1, 2, 3, 4, 5)), "t", "v (V)")
    ax.function(c, rc_charge_voltage, color=INK)
    v1, slope = rc_charge_voltage(T_SLOPE), rc_charge_slope(T_SLOPE)
    straight(ax, c, (T_SLOPE, v1), slope, (T_SLOPE - TANGENT_HALF, T_SLOPE + TANGENT_HALF),
             color=BLUE)
    guides(ax, c, T_SLOPE, v1)
    dot(ax, c, T_SLOPE, v1, color=BLUE)
    ax.label(c, 2.1, 3.7, f"tangente: pendiente {decimal(slope, 2)} V/s", BLUE)
    ax.label(c, 2.6, 2.6, "v(t) = 5·(1 \N{MINUS SIGN} e^(\N{MINUS SIGN}t))", INK)


def current_panel(c: Canvas, top: float) -> None:
    ax = Plot(80, top + 30, 470, 170, (0.0, T_MAX), (0.0, 0.55))
    ax.frame(c, TIME_TICKS, ticks((0, 0.25, 0.5)), "t", "i (mA)")
    shade_under(ax, c, rc_current_ma, (0.0, T_AREA), fill=BLUE_BG)
    ax.function(c, rc_current_ma, color=INK)
    area = decimal(round(rc_charge_millicoulombs(T_AREA), 3))
    ax.label(c, 2.2, 0.3, f"área de 0 a 2 s = {area} mC", BLUE)
    ax.label(c, 3.0, 0.12, "i(t) = 0,5·e^(\N{MINUS SIGN}t)", INK)


def draw() -> str:
    c = Canvas(WIDTH, 2 * PANEL_H)
    voltage_panel(c)
    current_panel(c, PANEL_H)
    return c.render()
