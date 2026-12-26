"""Capítulo 1: la bañera como suma de tres tasas de fallos (infantil, aleatoria y desgaste)."""

from figures.plot_axes import Plot, decades, logspace
from figures.rel_stats import weibull_hazard
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

INFANT = (0.5, 1e7)
RANDOM = 1e-6
WEAR = (4.0, 120_000.0)
HOURS = logspace(1, 1e5, 300)
PER_MILLION = 1e6


def infant(t: float) -> float:
    return weibull_hazard(t, *INFANT) * PER_MILLION


def wear(t: float) -> float:
    return weibull_hazard(t, *WEAR) * PER_MILLION


def total(t: float) -> float:
    return infant(t) + RANDOM * PER_MILLION + wear(t)


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(90, 40, 510, 280, (1, 1e5), (0.1, 1000), x_log=True, y_log=True)
    ax.frame(c, decades(1, 1e5, "h"), decades(0.1, 1000), "horas de funcionamiento",
             "tasa de fallos (por millón de horas)", x_grid=True)
    ax.function(c, infant, HOURS, color=BLUE, dashed=True)
    ax.function(c, lambda _t: RANDOM * PER_MILLION, HOURS, color=MUTE, dashed=True)
    ax.function(c, wear, logspace(20_000, 1e5, 200), color=YEL, dashed=True)
    ax.curve(c, [(t, total(t)) for t in HOURS], color=INK, width=3)
    ax.label(c, 1.5, 60, "mortalidad infantil (baja)", BLUE)
    ax.label(c, 2, 1.45, "aleatorios (constante)", MUTE)
    ax.label(c, 9000, 0.25, "desgaste (sube)", YEL)
    ax.label(c, 1500, 11, "suma: la bañera", INK)
    return c.render()
