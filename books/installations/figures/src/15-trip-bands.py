"""Capítulo 15: las bandas de disparo de las curvas B, C y D de un automático de 16 A."""

from figures.grid_protection import tc_plot
from figures.inst_model_protection import (
    CHECK,
    FAST,
    FLOOR_S,
    MAGNETIC,
    NON_TRIP,
    SLOW,
    TRIP,
    ThermalRelease,
)
from figures.inst_protection import band
from figures.plot_axes import logspace
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

RATING = 16.0
I_MAX = 1000.0
T_MAX = 10000.0
STRIPS = (("B", BLUE, 0.012), ("C", INK, 0.04), ("D", YEL, 0.15))
SAMPLES = 120
ASYMPTOTE_MARGIN = 1.001     # empezar tan cerca de k que el borde sube por su asíntota


def _thermal(release: ThermalRelease, start: float, stop: float) -> list[tuple[float, float]]:
    """Borde térmico de `start` a `stop` veces In; desde la asíntota, en vertical."""
    pts = [(m * RATING, release.time(m)) for m in logspace(start, stop, SAMPLES)]
    if start <= release.k * ASYMPTOTE_MARGIN:
        pts.insert(0, (release.k * RATING, T_MAX))
    return pts


def draw() -> str:
    c = Canvas(640, 420)
    ax = tc_plot(c, (70, 40, 540, 300), (10, I_MAX), (FLOOR_S, T_MAX),
                 ("corriente (A), automático de 16 A", "tiempo (s)"),
                 i_ticks=[10, 20, 50, 100, 200, 500, 1000],
                 t_ticks=[0.01, 0.1, 1, 10, 100, 1000, 10000])
    top = MAGNETIC["D"][1]
    band(c, ax, _thermal(FAST, FAST.k * ASYMPTOTE_MARGIN, top),
         _thermal(SLOW, SLOW.k * ASYMPTOTE_MARGIN, top), fill=MUTE,
         stroke=MUTE)
    ax.label(c, 110, 25, "tramo térmico (bimetal), común", MUTE)
    for curve, color, label_t in STRIPS:
        low, high = MAGNETIC[curve]
        floor = [(low * RATING, FLOOR_S), (high * RATING, FLOOR_S)]
        band(c, ax, floor, _thermal(SLOW, low, high), fill=color, stroke=color)
        ax.curve(c, [(low * RATING, FLOOR_S), (low * RATING, SLOW.time(low))], color=color,
                 width=1.0)
        ax.curve(c, [(high * RATING, FLOOR_S), (high * RATING, SLOW.time(high))], color=color,
                 width=1.0)
        ax.label(c, low * RATING * 1.01, label_t, f"{curve}: {low:g} a {high:g} In", color)
    ax.curve(c, [(NON_TRIP * RATING, FLOOR_S), (NON_TRIP * RATING, T_MAX)], color=INK,
             dashed=True, width=1.0)
    ax.label(c, 10.5, 2000, "1,13 In", INK)
    for multiple, t, text in ((TRIP, 3600, "1,45 In: antes de 1 h"),
                              (CHECK, 60, "2,55 In: de 1 a 60 s")):
        x = multiple * RATING
        ax.curve(c, [(x, t), (x, 1 if multiple == CHECK else t)], color=INK, width=3)
        c.circle(*ax.px(x, t), 3, fill=INK)
        ax.label(c, x * 1.04, t * 1.6, text, INK)
    return c.render()
