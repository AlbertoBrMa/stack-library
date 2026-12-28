"""Capítulo 17: selectividad amperimétrica entre el IGA C63 del local y un circuito C16."""

from figures.grid_protection import tc_plot
from figures.inst_model_faults import shop_board_ik1
from figures.inst_protection import band, breaker_edges
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

I_RANGE = (10.0, 5000.0)
T_RANGE = (0.005, 10000.0)
LIMIT_A = 315.0          # 5·63: umbral magnético bajo del IGA
IK_A = round(shop_board_ik1())   # fase-neutro en el cuadro general del local (capítulo 19)
FLOOR_T = 0.006


def draw() -> str:
    c = Canvas(640, 420)
    ax = tc_plot(c, (70, 40, 540, 300), I_RANGE, T_RANGE, ("corriente (A)", "tiempo (s)"),
                 i_ticks=[10, 20, 50, 100, 200, 500, 1000, 2000, 5000],
                 t_ticks=[0.01, 0.1, 1, 10, 100, 1000, 10000])
    for rating, fill in ((16, YEL), (63, BLUE)):
        fast, slow = breaker_edges("C", rating, I_RANGE[1])
        band(c, ax, fast, slow, fill=fill, stroke=fill)
    for current, color, top in ((LIMIT_A, INK, 3000.0), (IK_A, MUTE, 100.0)):
        ax.curve(c, [(current, FLOOR_T), (current, top)], color=color, dashed=True)
    ax.label(c, 19, 2.0, "C16 (circuito)", INK)
    ax.label(c, 120, 30.0, "C63 (IGA)", BLUE)
    ax.label(c, 330, 3000.0, "límite de selectividad: 315 A", INK)
    ax.label(c, 1000, 300.0, f"Ik en el cuadro: {IK_A} A", MUTE)
    return c.render()
