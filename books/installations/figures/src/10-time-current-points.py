"""Capítulo 10: puntos públicos de las zonas tiempo-corriente y la escalera de un diferencial."""

from figures.grid_protection import tc_plot
from figures.inst_model_common import U_PHASE
from figures.inst_model_earth import (
    LET_GO_MA,
    PERCEPTION_MA,
    RCD_MULTIPLES,
    RCD_TIMES,
    SHOCK_POINTS,
    Z_BODY,
    rcd_max_time,
)
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

RATED_MA = 30.0
I_MAX_MA = 1000.0


def draw() -> str:
    c = Canvas(640, 420)
    ax = tc_plot(c, (80, 40, 520, 300), (0.1, I_MAX_MA), (0.01, 10),
                 ("corriente por el cuerpo (mA)", "duración del paso (s)"),
                 i_ticks=[0.1, 0.5, 1, 10, 30, 100, 1000], t_ticks=[0.01, 0.04, 0.1, 0.3, 1, 10])
    ax.curve(c, [(PERCEPTION_MA, 0.01), (PERCEPTION_MA, 10)], color=MUTE)
    ax.label(c, PERCEPTION_MA, 4.5, "a: percepción", MUTE)
    ax.curve(c, [(LET_GO_MA, 2), (LET_GO_MA, 10)], color=MUTE)
    ax.label(c, 1.2, 3.0, "b: no soltar →", MUTE)
    stairs = []
    for k, multiple in enumerate(RCD_MULTIPLES):
        end = RCD_MULTIPLES[k + 1] * RATED_MA if k + 1 < len(RCD_MULTIPLES) else I_MAX_MA
        stairs += [(multiple * RATED_MA, RCD_TIMES[k]), (end, RCD_TIMES[k])]
    ax.curve(c, [(RATED_MA, 10), *stairs], color=BLUE)
    ax.label(c, RATED_MA * 1.05, 6.0, "diferencial de 30 mA", BLUE)
    for p in SHOCK_POINTS:
        c.circle(*ax.px(p.current_ma, p.time_s), 4, fill=INK)
    ax.label(c, 50, 0.13, SHOCK_POINTS[0].text, INK)
    ax.label(c, 50, 0.9, SHOCK_POINTS[1].text, INK)
    ax.label(c, 100, 0.5, SHOCK_POINTS[2].text, INK)
    direct_ma = U_PHASE / Z_BODY * 1000
    t_direct = rcd_max_time(direct_ma, RATED_MA) or 0.0
    c.circle(*ax.px(direct_ma, t_direct), 5, fill=YEL)
    ax.note(c, direct_ma, 0.022, "contacto directo, 230 mA", color=YEL, anchor="middle")
    return c.render()
