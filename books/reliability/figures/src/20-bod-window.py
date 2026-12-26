"""Capítulo 20: la tensión en la placa frente al umbral del brown-out de 4,3 V."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, WARM, YEL
from figures.svg import Canvas

R_CABLE = 0.546   # ohmios: un metro de AWG 28, ida y vuelta (capítulo 17)
V_PORT = 5.0
BOD_LO, BOD_HI = 4.1, 4.5
V_MIN_16MHZ = 3.8


def draw() -> str:
    c = Canvas(660, 320)
    ax = Plot(70, 40, 560, 220, (0, 1.6), (3.6, 5.2))
    ax.frame(c, ticks([0, 0.4, 0.8, 1.2, 1.6], unit="A"),
             ticks([3.6, 4.0, 4.4, 4.8, 5.2], unit="V"), "corriente de la placa",
             "tensión en la placa", x_grid=True)
    x0, y_hi = ax.px(0, BOD_HI)
    x1, y_lo = ax.px(1.6, BOD_LO)
    c.rect(x0, y_hi, x1 - x0, y_lo - y_hi, tone=WARM, radius=0, width=0)
    ax.function(c, lambda i: V_PORT - i * R_CABLE, color=BLUE)
    ax.curve(c, [(0, V_MIN_16MHZ), (1.6, V_MIN_16MHZ)], color=MUTE, dashed=True)
    ax.label(c, 0.5, 5.05, "puerto de 5 V y un metro de AWG 28", BLUE)
    ax.note(c, 0.08, 4.17, "umbral del brown-out: entre 4,1 y 4,5 V", color=YEL)
    ax.label(c, 0.05, 3.72, "mínimo para 16 MHz (figura 29-1)", MUTE)
    for i in (0.5, 1.0):
        c.circle(*ax.px(i, V_PORT - i * R_CABLE), 3.5, fill=BLUE)
    return c.render()
