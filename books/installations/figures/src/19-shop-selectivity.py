"""Capítulo 19: la cadena de protecciones del local en papel tiempo-corriente."""

from figures.grid_protection import tc_plot
from figures.inst_model_faults import shop_board_ik1, shop_board_ik3
from figures.inst_model_protection import gg_fuse
from figures.inst_protection import band, breaker_edges, fuse_points
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

I_RANGE = (10.0, 10000.0)
T_RANGE = (0.005, 10000.0)
BANDS = ((16, MUTE), (50, YEL), (63, BLUE))
IK = (round(shop_board_ik1()), round(shop_board_ik3()))


def draw() -> str:
    c = Canvas(640, 420)
    ax = tc_plot(c, (70, 40, 540, 300), I_RANGE, T_RANGE, ("corriente (A)", "tiempo (s)"),
                 i_ticks=[10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000],
                 t_ticks=[0.01, 0.1, 1, 10, 100, 1000, 10000])
    for rating, color in BANDS:
        fast, slow = breaker_edges("C", rating, I_RANGE[1])
        band(c, ax, fast, slow, fill=color, stroke=color)
    fuse = gg_fuse(100)
    ax.curve(c, [(fuse.asymptote, T_RANGE[1]), *fuse_points(fuse, I_RANGE[1])], color=INK,
             width=2.0)
    for current in IK:
        ax.curve(c, [(current, 0.006), (current, 30.0)], color=MUTE, dashed=True)
    ax.label(c, 2600, 60.0, f"Ik: {IK[0]:.0f} y {IK[1]:.0f} A", MUTE)
    ax.label(c, 11, 3.0, "C16 (tomas)", INK)
    ax.label(c, 30, 300.0, "C50 (CS1)", YEL)
    ax.label(c, 200, 1000.0, "C63 (IGA)", BLUE)
    ax.label(c, 400, 100.0, "gG 100 A (CPM)", INK)
    return c.render()
