"""Capítulo 25: corrientes y flujo del rotor en los ejes d y q, en el punto nominal."""

import math

from figures.mach_foc import axis, space_vector
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

ISD, ISQ, IRQ = 4.02, 9.88, -9.60
SCALE = 19.0          # píxeles por amperio
ORIGIN = (130.0, 230.0)


def at(d: float, q: float) -> tuple[float, float]:
    return (ORIGIN[0] + d * SCALE, ORIGIN[1] - q * SCALE)


def draw() -> str:
    c = Canvas(620, 450)
    axis(c, ORIGIN, 420, 0, "d", color=MUTE)
    axis(c, ORIGIN, 210, 90, "q", color=MUTE)
    tip = at(ISD, ISQ)
    c.line([tip, at(ISD, 0)], color=MUTE, dashed=True)
    c.line([tip, at(0, ISQ)], color=MUTE, dashed=True)
    space_vector(c, ORIGIN, at(15.5, 0), "ψr = 0,961 V·s", color=BLUE, offset=(-110, -14))
    space_vector(c, ORIGIN, at(ISD, 0), "", color=YEL)
    space_vector(c, ORIGIN, at(0, ISQ), "", color=YEL)
    space_vector(c, ORIGIN, tip, "is = 10,67 A", color=INK)
    space_vector(c, ORIGIN, at(0, IRQ), "ir' = 9,60 A", color=MUTE, offset=(10, -6))
    small = TextStyle(size=SMALL_SIZE, color=YEL, anchor="start")
    c.text(at(ISD, 0)[0] - 6, ORIGIN[1] + 18, "isd = 4,02 A (magnetiza)", small)
    c.text(ORIGIN[0] - 118, at(0, ISQ)[1] + 22, "isq = 9,88 A", small)
    c.text(ORIGIN[0] - 118, at(0, ISQ)[1] + 38, "(da par)", small)
    ang = math.degrees(math.atan2(ISQ, ISD))
    c.path(f"M {ORIGIN[0] + 46:.1f} {ORIGIN[1]:.1f} A 46 46 0 0 0 "
           f"{ORIGIN[0] + 46 * math.cos(math.radians(ang)):.1f} "
           f"{ORIGIN[1] - 46 * math.sin(math.radians(ang)):.1f}", stroke=MUTE, width=1)
    c.text(ORIGIN[0] + 84, ORIGIN[1] - 22, f"{ang:.1f}°".replace(".", ","),
           TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start"))
    note = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
    for k, line in enumerate(("ejes d y q: ωe = 314 rad/s", "rotor: p·ωm = 303 rad/s",
                              "deslizamiento: ωsl = 11,0 rad/s",
                              "ir' compensa la isq del estátor")):
        c.text(330, 300 + 20 * k, line, note)
    return c.render()
