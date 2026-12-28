"""Capítulo 26: tensión de cada fase con el neutro cortado según lo que consuma la casa de L1."""

from figures.inst_model_common import U_PHASE
from figures.inst_model_neutral import STREET_CASE_W as CASE_W
from figures.inst_model_neutral import load_voltages
from figures.inst_plot import level_band
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE, THIN, YEL
from figures.svg import Canvas

POWERS = [50.0 + 50.0 * k for k in range(120)]          # W de la vivienda de L1
TEMPORARY_LIMIT = 440.0                                 # V, ITC-BT-52 (6.4)
TOLERANCE = 0.07                                        # ± de la tensión de suministro
COLORS = (BLUE, MUTE, YEL)


def draw() -> str:
    c = Canvas(640, 340)
    ax = Plot(60, 34, 550, 240, (0, 6), (100, 460))
    ax.frame(c, ticks(range(7), unit="kW"), ticks([100, 160, 230, 300, 370, 440], unit="V"),
             "potencia de la vivienda de L1", "tensión en las cargas")
    level_band(c, ax, U_PHASE * (1 + TOLERANCE), U_PHASE * (1 - TOLERANCE), BLUE_BG)
    curves = [[(p / 1000, load_voltages((p, CASE_W[1], CASE_W[2]))[k]) for p in POWERS]
              for k in range(3)]
    for k, points in enumerate(curves):
        ax.curve(c, points, color=COLORS[k])
    c.line([ax.px(0, TEMPORARY_LIMIT), ax.px(6, TEMPORARY_LIMIT)], color=INK, width=THIN,
           dashed=True)
    ax.note(c, 5.9, TEMPORARY_LIMIT - 16,
            f"{decimal(TEMPORARY_LIMIT)} V: protectores de la ITC-BT-52", color=INK, anchor="end")
    ax.note(c, 0.1, 222.0, f"{decimal(U_PHASE)} V ± {decimal(TOLERANCE * 100)} %", color=MUTE)
    ax.label(c, 0.15, 370.0, "L1 (la vivienda)", BLUE)
    ax.label(c, 3.9, 300.0, f"L3 ({decimal(CASE_W[2] / 1000)} kW)", YEL)
    ax.label(c, 0.15, 150.0, f"L2 ({decimal(CASE_W[1] / 1000)} kW)", MUTE)
    return c.render()
