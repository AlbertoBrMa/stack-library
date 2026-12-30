"""Capítulo 5: las secantes de la caída de una piedra se acercan a la tangente en t = 2 s."""

from figures.calc_common import dot, straight, through
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

G_HALF = 4.9             # m/s²: la mitad de la gravedad, s(t) = 4,9·t²
T0 = 2.0                 # s: el instante en el que se mide la velocidad
STEPS = (1.0, 0.5, 0.2)  # s: los intervalos de las secantes
VIEW = (0.8, 3.2)        # s: tramo en el que se dibujan las rectas
LABEL_TOP = 47.0         # m: altura del primer rótulo…
LABEL_STEP = 6.0         # …y separación entre rótulos


def fall(t: float) -> float:
    return G_HALF * t * t


def draw() -> str:
    c = Canvas(620, 400)
    ax = Plot(80, 40, 500, 290, (0.0, 3.2), (0.0, 50.0))
    ax.frame(c, ticks([0, 1, 2, 3], unit="s"), ticks(range(0, 51, 10), unit="m"),
             "tiempo t", "distancia recorrida s(t) = 4,9·t²")
    ax.function(c, fall, color=INK)
    for k, (dt, color) in enumerate(zip(STEPS, (MUTE, YEL, YEL), strict=True)):
        q = (T0 + dt, fall(T0 + dt))
        through(ax, c, (T0, fall(T0)), q, VIEW, color=color, dashed=True)
        dot(ax, c, *q, color=color, hollow=True)
        slope = (q[1] - fall(T0)) / dt
        text = f"Δt = {decimal(dt)} s: {decimal(slope)} m/s"
        ax.label(c, 0.15, LABEL_TOP - LABEL_STEP * k, text, color)
    speed = 2 * G_HALF * T0
    straight(ax, c, (T0, fall(T0)), speed, VIEW, color=BLUE)
    dot(ax, c, T0, fall(T0), color=BLUE)
    ax.label(c, 0.15, LABEL_TOP - LABEL_STEP * len(STEPS), f"tangente: {decimal(speed)} m/s", BLUE)
    return c.render()
