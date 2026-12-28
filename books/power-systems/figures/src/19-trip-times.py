"""Capítulo 19: tiempos de disparo del relé digital sobre la curva de R1."""

from figures.grid_model_relays import R1, R1_INSTANTANEOUS_KA
from figures.grid_protection import tc_plot
from figures.plot_axes import logspace
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

I50 = R1_INSTANTANEOUS_KA
START = 1.05            # la curva empieza un 5 % por encima del arranque, donde ya es finita
T_FLOOR = 0.01          # s: suelo de la gráfica, donde se dibuja el escalón del 50
I_MAX = 7.0             # kA: borde derecho de la gráfica
# Corriente primaria (kA) y tiempo de disparo (s) de la referencia en Python del capítulo,
# con la falta empezando tras 100 ms de carga de 74 A.
RELAY = (
    (0.450, 4.364), (0.600, 1.918), (0.800, 1.221), (1.000, 0.967), (1.257, 0.786),
    (1.600, 0.657), (2.000, 0.571), (2.439, 0.511), (3.031, 0.458), (3.600, 0.423),
    (4.200, 0.017), (5.753, 0.015),
)


def draw() -> str:
    c = Canvas(640, 400)
    ax = tc_plot(c, (70, 40, 530, 280), (0.3, I_MAX), (T_FLOOR, 10),
                 ("corriente primaria de falta (kA)", "tiempo de disparo (s)"),
                 i_ticks=[0.3, 0.5, 1, 2, 4, 7], t_ticks=[0.01, 0.1, 1, 10])
    pts = [(i, R1.inverse_time(i)) for i in logspace(R1.pickup_ka * START, I50, 200)]
    pts += [(I50, T_FLOOR), (I_MAX, T_FLOOR)]
    ax.curve(c, pts, color=MUTE, width=3)
    for i, t in RELAY:
        c.circle(*ax.px(i, t), 4.5, fill=BLUE)
    ax.label(c, 0.62, 5.0, R1.curve_label, MUTE)
    ax.label(c, 1.3, 0.25, "relé digital (simulado)", BLUE)
    ax.label(c, 4.0, 0.05, R1.instantaneous_label(), INK)
    return c.render()
