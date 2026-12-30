"""Capítulo 24: la velocidad del motor alrededor del escalón de carga, real y estimada."""

from typing import Final

from figures.calc_labels import legend
from figures.plot_axes import Plot, decimal, ticks
from figures.prob_est_kalman_model import (
    BEST_Q,
    differences,
    estimate,
    measure,
    profile,
    signals_observer,
    simulate_motor,
)
from figures.prob_plot import indexed, scatter
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

START: Final = 950
END: Final = 1100
SLOW_POLE: Final = 0.9
AX: Final = Plot(70, 30, 560, 300, (float(START), float(END)), (26.0, 50.0))
LEGEND_TOP: Final = 388
DOT_R: Final = 2.0


def draw() -> str:
    c = Canvas(660, 460)
    volts, loads = profile()
    motor = simulate_motor(volts, loads)
    measured = [measure(s.theta) for s in motor]
    kalman = [state[1] for state in estimate(measured, volts, BEST_Q).states]
    observer = signals_observer(measured, [s.current for s in motor], SLOW_POLE)
    speed = [s.omega for s in motor]
    AX.frame(c, ticks((950, 975, 1000, 1025, 1050, 1075, 1100)),
             ticks((26, 30, 34, 38, 42, 46, 50)), "tiempo (ms)", "velocidad (rad/s)")
    window = range(START, END + 1)
    rough = differences(measured)
    scatter(c, AX, indexed(rough, window), color=MUTE, radius=DOT_R)
    lines = ((speed, BLUE, False), (observer, INK, True), (kalman, YEL, False))
    for series, color, dashed in lines:
        AX.curve(c, indexed(series, window), color=color, dashed=dashed)
    observer_name = f"observador con polos en {decimal(SLOW_POLE)}"
    legend(c, 90, LEGEND_TOP, [("velocidad real", BLUE), (observer_name, INK),
                                ("filtro de Kalman", YEL)])
    c.dots([(420, LEGEND_TOP)], DOT_R, color=MUTE)
    c.text(430, LEGEND_TOP, "diferencias de cuentas",
           TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE))
    return c.render()
