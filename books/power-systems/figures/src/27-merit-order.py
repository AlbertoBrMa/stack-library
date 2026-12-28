"""Capítulo 27: la casación por orden de mérito de los tres generadores de ejemplo."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

UNITS = [  # (nombre, b, c, mínimo, máximo): los datos de ejemplo del capítulo
    ("G1", 20.0, 0.010, 100.0, 500.0),
    ("G2", 22.0, 0.008, 100.0, 450.0),
    ("G3", 24.0, 0.012, 50.0, 250.0),
]
BLOCK = 10.0
DEMAND = 800.0
PRICE = 27.04
LAMBDA = 27.081
TOTAL = 1200.0


def offers() -> list[tuple[float, float]]:
    """Bloques (precio, MW): los mínimos técnicos a cero y el resto a su coste incremental."""
    blocks = []
    for _, b, c, lo, hi in UNITS:
        blocks.append((0.0, lo))
        p = lo
        while p < hi:
            q = min(BLOCK, hi - p)
            blocks.append((b + 2 * c * (p + q / 2), q))
            p += q
    return sorted(blocks)


def staircase() -> list[tuple[float, float]]:
    points, x = [], 0.0
    for price, q in offers():
        points += [(x, price), (x + q, price)]
        x += q
    return points


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(80, 40, 520, 280, (0.0, TOTAL), (0.0, 32.0))
    ax.frame(c, ticks([0, 200, 400, 600, 800, 1000, 1200], 0),
             ticks([0, 10, 20, 25, 30], 0),
             "potencia acumulada de las ofertas (MW)", "precio de la oferta (€/MWh)")
    steps = staircase()
    ax.curve(c, [p for p in steps if p[0] <= DEMAND], color=BLUE)
    ax.curve(c, [p for p in steps if p[0] >= DEMAND], color=MUTE)
    ax.curve(c, [(DEMAND, 0.0), (DEMAND, 32.0)], color=INK)
    ax.curve(c, [(0.0, PRICE), (DEMAND, PRICE)], color=YEL, dashed=True)
    c.circle(*ax.px(DEMAND, PRICE), 4, fill=YEL)
    ax.label(c, 20.0, 3.5, "mínimos técnicos: 250 MW a 0 €/MWh", MUTE)
    ax.label(c, 300.0, 15.0, "ofertas casadas: cobran todas 27,04 €/MWh", BLUE)
    ax.label(c, 810.0, 8.0, "demanda: 800 MW", INK)
    ax.label(c, 520.0, 29.6, "precio marginal: 27,04 €/MWh", YEL)
    ax.label(c, 330.0, 21.0, f"λ del despacho: {LAMBDA:.2f}".replace(".", ","), INK)
    return c.render()
