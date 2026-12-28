"""Capítulo 18: el centro de la estrella se desplaza con el neutro cortado (local de noche)."""

import cmath

from figures.grid_oneline import NOTE
from figures.inst_model_neutral import SHOP_NIGHT_W as POWERS
from figures.inst_model_neutral import floating_neutral, phase_sources
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

SCALE = 0.62            # px por voltio
CX, CY = 300.0, 215.0
NAMES = ("L1", "L2", "L3")
LABEL_GAP = 18.0
HIGH_V = 300.0          # resalta las cargas por encima de esta tensión
LEGEND_X, LEGEND_Y, LEGEND_STEP = 30.0, 40.0, 20.0


def _px(u: complex) -> tuple[float, float]:
    return CX + SCALE * u.real, CY - SCALE * u.imag


def draw() -> str:
    c = Canvas(640, 430)
    centre, phases = floating_neutral(POWERS), phase_sources()
    for name, u in zip(NAMES, phases, strict=True):
        c.arrow([_px(0), _px(u)], color=MUTE)
        tip = u * (1 + LABEL_GAP / (SCALE * abs(u)))
        c.text(*_px(tip), name, TextStyle(size=SMALL_SIZE, color=INK))
    for k, (name, u, power) in enumerate(zip(NAMES, phases, POWERS, strict=True)):
        load = u - centre
        color = YEL if abs(load) > HIGH_V else BLUE
        c.arrow([_px(centre), _px(u)], color=color, width=2.0)
        c.text(LEGEND_X, LEGEND_Y + k * LEGEND_STEP,
               f"carga en {name}: {power:.0f} W, ve {abs(load):.0f} V",
               TextStyle(size=SMALL_SIZE, anchor="start", color=color))
    c.circle(*_px(0), 4, fill=MUTE)
    c.text(CX + 10, CY - 14, "N", NOTE)
    c.circle(*_px(centre), 5, fill=INK)
    shift = cmath.polar(centre)[0]
    c.text(_px(centre)[0] + 8, _px(centre)[1] + 16, f"N' (a {shift:.0f} V de N)",
           TextStyle(size=SMALL_SIZE, anchor="start", color=INK))
    return c.render()
