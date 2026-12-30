"""Capítulo 11: la carga acumulada del RC de referencia y su pendiente."""

from typing import Final

from figures.calc_common import dot, shade_under
from figures.calc_model_rc import rc_charge_millicoulombs, rc_current_ma
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE, THIN
from figures.svg import Canvas

WIDTH: Final = 600.0
PANEL_H: Final = 240.0
T_END: Final = 3.0
X0: Final = 1.0              # s: instante donde se mira la acumulada
TANGENT_SPAN: Final = 0.6    # s a cada lado del punto
T_TICKS: Final = (0.0, 1.0, 2.0, 3.0)


def current_panel(c: Canvas) -> Plot:
    ax = Plot(80, 30, 480, 160, (0.0, T_END), (0.0, 0.55))
    ax.frame(c, ticks(T_TICKS, unit="s"), ticks((0.0, 0.25, 0.5)), "t", "i (mA)")
    shade_under(ax, c, rc_current_ma, (0.0, X0), fill=BLUE_BG)
    ax.function(c, rc_current_ma, color=INK)
    ax.note(c, X0 / 2, 0.12, "Q(1)", color=BLUE, anchor="middle")
    ax.label(c, X0 + 0.08, rc_current_ma(X0) + 0.08,
             f"i(1) = {decimal(rc_current_ma(X0), 3)} mA", BLUE)
    return ax


def charge_panel(c: Canvas) -> Plot:
    ax = Plot(80, PANEL_H + 30, 480, 160, (0.0, T_END), (0.0, 0.55))
    ax.frame(c, ticks(T_TICKS, unit="s"), ticks((0.0, 0.25, 0.5)), "x", "Q(x) (mC)")
    ax.function(c, rc_charge_millicoulombs, color=INK)
    slope, q0 = rc_current_ma(X0), rc_charge_millicoulombs(X0)
    ax.curve(c, [(X0 - TANGENT_SPAN, q0 - slope * TANGENT_SPAN),
                 (X0 + TANGENT_SPAN, q0 + slope * TANGENT_SPAN)], color=BLUE)
    ax.label(c, 1.7, 0.2, f"Q(1) = {decimal(q0, 3)} mC", BLUE)
    ax.note(c, 1.75, 0.11, f"pendiente = i(1) = {decimal(slope, 3)} mA", color=MUTE)
    return ax


def draw() -> str:
    c = Canvas(WIDTH, 2 * PANEL_H)
    top, bottom = current_panel(c), charge_panel(c)
    for ax, y in ((top, rc_current_ma(X0)), (bottom, rc_charge_millicoulombs(X0))):
        c.line([(ax.x(X0), ax.top), (ax.x(X0), ax.bottom)], color=MUTE, width=THIN, dashed=True)
        dot(ax, c, X0, y, color=BLUE)
    return c.render()
