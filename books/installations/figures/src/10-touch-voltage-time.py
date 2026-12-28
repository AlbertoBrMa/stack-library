"""Capítulo 10: tensión de contacto aplicada admisible de la ITC-RAT-13 frente al tiempo."""

from figures.inst_model_earth import UCA_LONG, UCA_TIMES, UCA_VOLTS
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

T_END = 20.0
TT_TIME = 0.2      # s, circuito final TT a 230 V (GUÍA-BT-24, tabla A)
TN_TIME = 0.4      # s, circuito final TN a 230 V (ITC-BT-24, tabla 1)
LIMITS = (50.0, 24.0)


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(80, 40, 520, 280, (0.05, T_END), (0, 800), x_log=True)
    ax.frame(c, ticks([0.05, 0.1, 0.2, 0.4, 1, 2, 5, 10, 20]), ticks([0, 100, 200, 300, 400, 500,
             600, 700, 800]), "duración de la falta (s)", "Uca admisible (V)", x_grid=True)
    points = list(zip(UCA_TIMES, UCA_VOLTS, strict=True))
    points += [(UCA_TIMES[-1], UCA_LONG), (T_END, UCA_LONG)]
    ax.curve(c, points, color=BLUE)
    for t, u in zip(UCA_TIMES, UCA_VOLTS, strict=True):
        c.circle(*ax.px(t, u), 3, fill=BLUE)
    ax.label(c, 0.55, 300, "ITC-RAT-13, tabla 1", BLUE)
    for volts in LIMITS:
        ax.curve(c, [(0.05, volts), (T_END, volts)], color=YEL, dashed=True)
    ax.label(c, 0.052, 80, "50 V y 24 V, límites de BT", YEL)
    for t, text, height in ((TT_TIME, "TT 0,2 s", 760), (TN_TIME, "TN 0,4 s", 690)):
        ax.curve(c, [(t, 0), (t, 800)], color=MUTE, dashed=True)
        ax.label(c, t, height, text, MUTE)
    return c.render()
