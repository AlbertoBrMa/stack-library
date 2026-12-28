"""Capítulo 21: triángulos de potencias del local a mediodía, sin batería y con 10 kvar."""

import math

from figures.grid_oneline import NOTE as CAPTION
from figures.inst_model_loads import BANK_Q, NOON_P, NOON_Q
from figures.phasor import Phasor, PhasorFrame, angle_arc, draw_phasors
from figures.plot_axes import decimal
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

SCALE = 7.5                      # píxeles por kW o kvar
ORIGINS = ((40.0, 180.0), (420.0, 180.0))
ARC = 70.0


def _num(value: float, digits: int = 1) -> str:
    return decimal(round(value, digits), digits)


def _triangle(c: Canvas, origin: tuple[float, float], q: float, title: str,
              extra: list[Phasor]) -> float:
    """Dibuja P, Q y S con la reactiva `q`; devuelve la aparente."""
    s = complex(NOON_P, q)
    frame = PhasorFrame(origin, SCALE)
    items = [
        Phasor(complex(NOON_P, 0), f"P = {_num(NOON_P, 0)} kW", color=INK, label_at=(0, 16)),
        *extra,
        Phasor(complex(0, q), f"Q = {_num(q)} kvar", tail=complex(NOON_P, 0), color=BLUE,
               label_angle=0),
        Phasor(s, f"S = {_num(abs(s))} kVA", color=YEL, label_at=(-30, -14)),
    ]
    draw_phasors(c, frame, items)
    phi = math.atan2(q, NOON_P)
    angle_arc(c, frame, ARC, 0, phi, "")
    c.text(origin[0] + ARC + 18, origin[1] - 8, f"{_num(math.degrees(phi))}°", CAPTION)
    c.text(origin[0], 30, title, TextStyle(size=SMALL_SIZE, color=INK, anchor="start"))
    c.text(origin[0], 220, f"cos φ = {decimal(round(math.cos(phi), 3), 3)}", CAPTION)
    return abs(s)


def draw() -> str:
    c = Canvas(800, 250)
    before = _triangle(c, ORIGINS[0], NOON_Q, "sin batería", [])
    q_after = NOON_Q - BANK_Q
    bank = Phasor(complex(0, -BANK_Q), f"batería {_num(BANK_Q, 0)} kvar",
                  tail=complex(NOON_P, NOON_Q), color=MUTE, dashed=True, label_at=(-56, 0))
    after = _triangle(c, ORIGINS[1], q_after, "con la batería entera", [bank])
    frame = PhasorFrame(ORIGINS[1], SCALE)
    c.line([frame.px(complex(NOON_P, 0)), frame.px(complex(NOON_P, NOON_Q))], color=MUTE,
           dashed=True)
    drop = 100 * (1 - after / before)
    c.text(ORIGINS[1][0], 240, f"S baja un {_num(drop)} %", CAPTION)
    return c.render()
