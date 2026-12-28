"""Capítulo 17: curvas de R0, R1 y R2 coordinadas sobre el alimentador de referencia."""

from figures.grid_model_relays import INSTANTANEOUS_S, R0, R1, R2, Relay
from figures.grid_protection import tc_plot
from figures.plot_axes import logspace
from figures.style import BLUE, BLUE_BG, INK, MUTE, YEL
from figures.svg import Canvas

I_MAX = 20.0      # kA: borde derecho de la gráfica
START = 1.03      # la curva empieza un 3 % por encima del arranque, donde ya es finita
RELAYS = ((R2, BLUE), (R1, INK), (R0, YEL))
FAULTS = ((1.257, "B6 bif. mín.", 0.02), (3.031, "B3 máx.", 0.013), (9.650, "B0 máx.", 0.02))


def _curve(relay: Relay) -> list[tuple[float, float]]:
    """Curva tiempo-corriente del relé; con instantáneo, cae a su tiempo en ese escalón."""
    pts = []
    for x in logspace(relay.pickup_ka * START, I_MAX, 300):
        if relay.instantaneous_ka is not None and x >= relay.instantaneous_ka:
            i50 = relay.instantaneous_ka
            pts += [(i50, relay.inverse_time(i50)), (i50, INSTANTANEOUS_S),
                    (I_MAX, INSTANTANEOUS_S)]
            break
        pts.append((x, relay.inverse_time(x)))
    return pts


def draw() -> str:
    c = Canvas(640, 420)
    ax = tc_plot(c, (70, 40, 530, 300), (0.1, I_MAX), (0.01, 10),
                 ("corriente primaria (kA)", "tiempo (s)"),
                 i_ticks=[0.1, 0.2, 0.5, 1, 2, 5, 10, 20], t_ticks=[0.01, 0.1, 1, 10])
    for i, text, y in FAULTS:
        ax.curve(c, [(i, 0.01), (i, 10)], color=BLUE_BG, width=4)
        ax.label(c, i, y, text, MUTE)
    for relay, color in RELAYS:
        ax.curve(c, _curve(relay), color=color)
    ax.label(c, 0.25, 0.2, R2.label, BLUE)
    ax.label(c, 0.6, 4, R1.label, INK)
    ax.label(c, 4.2, 0.065, R1.instantaneous_label(f"50 de {R1.name}"), INK)
    ax.label(c, 5, 1.4, R0.label, YEL)
    return c.render()
