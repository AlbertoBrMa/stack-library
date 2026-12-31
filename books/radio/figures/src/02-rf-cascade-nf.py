"""Capítulo 2: figura de ruido total de dos etapas (Friis) según la ganancia de la primera."""

from math import log10

from figures.calc_labels import legend
from figures.plot_axes import Plot, spaced, ticks
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

WIDTH = 600
HEIGHT = 330
NF1_DB = 1.0
NF2_VALUES = (5.0, 8.0, 12.0)
PLOT = Plot(60.0, 24.0, 520.0, 240.0, (0.0, 30.0), (0.0, 14.0))
COLORS = (BLUE, INK, YEL)


def to_lin(db: float) -> float:
    return 10 ** (db / 10)


def nf_total(g1_db: float, nf2_db: float) -> float:
    """Figura de ruido total en dB de dos etapas: F = F1 + (F2 - 1) / G1."""
    f1, f2, g1 = to_lin(NF1_DB), to_lin(nf2_db), to_lin(g1_db)
    return 10 * log10(f1 + (f2 - 1) / g1)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(
        c,
        ticks((0, 5, 10, 15, 20, 25, 30), 0, "dB"),
        ticks((0, 2, 4, 6, 8, 10, 12, 14), 0, "dB"),
        "ganancia de la primera etapa",
        "figura de ruido total",
    )
    rows = []
    xs = spaced(0.0, 30.0, 120)
    for nf2, color in zip(NF2_VALUES, COLORS, strict=False):
        PLOT.curve(c, [(x, nf_total(x, nf2)) for x in xs], color=color)
        rows.append((f"segunda etapa, NF {nf2:g} dB", color))
    legend(c, 360.0, 40.0, rows, backdrop=True)
    return c.render()
