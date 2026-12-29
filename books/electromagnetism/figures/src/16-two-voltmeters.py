"""Capítulo 16: dos voltímetros en los mismos puntos A y B, con los cables por lados distintos."""

from typing import Final

from figures.em_fields import current_mark
from figures.em_induction import label, meter, resistor, wire
from figures.style import BLUE, BLUE_BG, INK, MUTE, STROKE, YEL
from figures.svg import Canvas

CX: Final = 290.0
TOP: Final = 60.0
BOTTOM: Final = 260.0
RING_HALF: Final = 90.0               # semiancho del anillo
FLUX_R: Final = 42.0
DOT_R: Final = 3.5
DOTS: Final = ((-14.0, -14.0), (14.0, -14.0), (-14.0, 14.0), (14.0, 14.0))
NODE_R: Final = 4.0
METER_GAP: Final = 110.0              # de cada lado del anillo a su voltímetro
WIRE_RISE: Final = 30.0               # los cables de los voltímetros salen por encima y por debajo
CURRENT_ARC: Final = 24.0


def ring(c: Canvas) -> tuple[float, float]:
    left, right = CX - RING_HALF, CX + RING_HALF
    wire(c, [(left, TOP + 40), (left, TOP), (right, TOP), (right, TOP + 40)], width=STROKE)
    wire(c, [(left, BOTTOM - 40), (left, BOTTOM), (right, BOTTOM), (right, BOTTOM - 40)],
         width=STROKE)
    resistor(c, (left, TOP + 40), (left, BOTTOM - 40))
    resistor(c, (right, TOP + 40), (right, BOTTOM - 40))
    label(c, left + 30, (TOP + BOTTOM) / 2 - 10, "R1")
    label(c, left + 30, (TOP + BOTTOM) / 2 + 10, "100 Ω", small=True)
    label(c, right - 30, (TOP + BOTTOM) / 2 - 10, "R2")
    label(c, right - 30, (TOP + BOTTOM) / 2 + 10, "900 Ω", small=True)
    return left, right


def flux(c: Canvas) -> None:
    cy = (TOP + BOTTOM) / 2
    c.circle(CX, cy, FLUX_R, fill=BLUE_BG, stroke=BLUE)
    for dx, dy in DOTS:
        current_mark(c, CX + dx, cy + dy, into=True, r=DOT_R, fill="none")
    label(c, CX, cy + FLUX_R + 14, "Φ crece: 1 V", color=BLUE, small=True)
    c.arrow([(CX + CURRENT_ARC, TOP + 14), (CX - CURRENT_ARC, TOP + 14)], color=YEL)
    label(c, CX, TOP + 28, "I = 1 mA", color=YEL, small=True)


def voltmeter(c: Canvas, x_side: float, x_meter: float, name: str, reading: str) -> None:
    cy = (TOP + BOTTOM) / 2
    wire(c, [(CX, TOP), (CX, TOP - WIRE_RISE), (x_meter, TOP - WIRE_RISE), (x_meter, cy - 15)])
    wire(c, [(CX, BOTTOM), (CX, BOTTOM + WIRE_RISE), (x_meter, BOTTOM + WIRE_RISE),
             (x_meter, cy + 15)])
    meter(c, x_meter, cy, "V")
    outward = 1 if x_meter > x_side else -1
    anchor = "start" if outward > 0 else "end"
    label(c, x_meter + outward * 22, cy - 10, name, anchor=anchor)
    label(c, x_meter + outward * 22, cy + 10, reading, color=YEL, anchor=anchor)


def draw() -> str:
    c = Canvas(580, 330)
    left, right = ring(c)
    flux(c)
    voltmeter(c, left, left - METER_GAP + 40, "V1", "+0,1 V")
    voltmeter(c, right, right + METER_GAP - 40, "V2", "\u22120,9 V")
    for y, name in ((TOP, "A"), (BOTTOM, "B")):
        c.circle(CX, y, NODE_R, fill=INK)
        label(c, CX + 14, y + (-12 if y == TOP else 14), name)
    label(c, CX, BOTTOM + WIRE_RISE + 22,
          "los cables de V1 pasan por la izquierda del flujo; los de V2, por la derecha",
          color=MUTE, small=True)
    return c.render()
