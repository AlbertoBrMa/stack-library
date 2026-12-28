"""Capítulo 3: cortocircuito fase-neutro en la CPM según la longitud de la línea de BT."""

from figures.inst_model_supply import FEEDER_LENGTH, FUSE_REACH, SERVICE_LENGTH, ik1
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, INK, MUTE, THIN, YEL
from figures.svg import Canvas

D_MAX = 300.0
BREAKING = 4.5            # kA, poder de corte mínimo del IGA (capítulo 3)


def crossing() -> float:
    """Distancia a la que el máximo baja de 4,5 kA, en metros enteros."""
    d = 0
    while ik1(d, SERVICE_LENGTH, "max") / 1000 > BREAKING:
        d += 1
    return d


def draw() -> str:
    c = Canvas(660, 400)
    ax = Plot(70, 40, 500, 280, (0.0, D_MAX), (0.0, 14.0))
    ax.frame(c, ticks(range(0, 301, 50), unit=" m"), ticks(range(0, 15, 2)),
             "longitud de la línea de 240 mm² del CT a la caja de seccionamiento", "Ik1 (kA)")
    xs = [D_MAX * k / 300 for k in range(301)]
    ax.function(c, lambda d: ik1(d, SERVICE_LENGTH, "max") / 1000, xs, color=BLUE)
    ax.function(c, lambda d: ik1(d, SERVICE_LENGTH, "min") / 1000, xs, color=YEL, dashed=True)
    c.line([ax.px(0, BREAKING), ax.px(D_MAX, BREAKING)], color=MUTE, width=THIN, dashed=True)
    ax.label(c, 200, 5.2, "4,5 kA: poder de corte del IGA", MUTE)
    cross = crossing()
    c.circle(*ax.px(cross, BREAKING), 3, fill=INK)
    ax.label(c, cross + 2, 5.3, f"≈ {cross} m")
    c.line([ax.px(FEEDER_LENGTH, 0), ax.px(FEEDER_LENGTH, 13)], color=INK, width=THIN)
    ax.note(c, FEEDER_LENGTH + 4, 13.2, "vivienda de referencia")
    c.line([ax.px(FUSE_REACH, 0), ax.px(FUSE_REACH, 11)], color=MUTE, width=THIN, dashed=True)
    ax.note(c, FUSE_REACH - 4, 11.6, f"{decimal(FUSE_REACH)} m: alcance del gG 250 A",
            color=MUTE, anchor="end")
    for case, color, dy in (("max", BLUE, 0.7), ("min", YEL, -0.9)):
        value = ik1(FEEDER_LENGTH, SERVICE_LENGTH, case) / 1000
        c.circle(*ax.px(FEEDER_LENGTH, value), 3, fill=color)
        ax.label(c, FEEDER_LENGTH + 6, value + dy, f"{decimal(round(value, 2), 2)} kA", color)
    ax.label(c, 14, 12.6, "máximo (c = 1,10, 20 °C)", BLUE)
    ax.label(c, 30, 7.6, "mínimo (c = 0,95, 90 °C)", YEL)
    return c.render()
