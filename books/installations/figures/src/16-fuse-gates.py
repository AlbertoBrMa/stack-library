"""Capítulo 16: curvas de fusión del libro para tres fusibles gG y las puertas de la IEC 60269."""

from figures.grid_protection import tc_plot
from figures.inst_model_protection import FLOOR_S, GG_GATES, gg_fuse
from figures.inst_protection import fuse_points
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

I_RANGE = (20.0, 5000.0)
T_RANGE = (FLOOR_S, 10000.0)
FUSES = ((25, INK, (60, 600)), (100, BLUE, (230, 2000)), (250, YEL, (1300, 200)))
GATE_WIDTH = 4.0


def draw() -> str:
    c = Canvas(640, 420)
    ax = tc_plot(c, (70, 40, 540, 300), I_RANGE, T_RANGE, ("corriente (A)", "tiempo (s)"),
                 i_ticks=[20, 50, 100, 200, 500, 1000, 2000, 5000],
                 t_ticks=[0.01, 0.1, 1, 10, 100, 1000, 10000])
    for rating, color, (label_i, label_t) in FUSES:
        model = gg_fuse(rating)
        i10, i5, lo, hi = GG_GATES[rating]
        for start, stop, t in ((i10, i5, 10.0), (i10, i5, 5.0), (lo, hi, 0.1)):
            ax.curve(c, [(start, t), (stop, t)], color=color, width=GATE_WIDTH)
        ax.curve(c, [(model.asymptote, T_RANGE[1]), *fuse_points(model, I_RANGE[1])],
                 color=color)
        ax.label(c, label_i, label_t, f"gG {rating} A", color)
    return c.render()
