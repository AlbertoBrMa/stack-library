"""Capítulo 19: el montaje de la transferencia inalámbrica, del ATmega a la carga."""

from typing import Final

from figures.em_induction import capacitor, coil, label, resistor, wire
from figures.style import BLUE, MUTE, PLAIN, YEL
from figures.svg import Canvas

TOP: Final = 60.0
BOTTOM: Final = 250.0
MCU_X: Final = (20.0, 150.0)
DRV_X: Final = (230.0, 330.0)
PIN_Y0: Final = 95.0
PIN_STEP: Final = 28.0
PINS: Final = (                        # (pin del ATmega, entrada del DRV8313, hacia el ATmega)
    ("PB1 (OC1A)", "IN1", False),
    ("PB2 (OC1B)", "IN2", False),
    ("PD5, PD6", "EN1, EN2", False),
    ("PD4", "nSLEEP", False),
    ("PD3", "nRESET", False),
    ("PD2", "nFAULT", True),
)
PIN_INSET: Final = 6.0
OUT_HIGH: Final = 110.0                # y de OUT1 y de la rama de arriba
OUT_LOW: Final = 210.0
RS_X: Final = (345.0, 415.0)
C1_X: Final = (415.0, 465.0)
L1_X: Final = 480.0
L2_X: Final = 550.0
C2_X: Final = (550.0, 610.0)
RL_X: Final = 640.0
TAG_GAP: Final = 18.0


def boxes(c: Canvas) -> None:
    for (x0, x1), name in ((MCU_X, "ATmega328P"), (DRV_X, "DRV8313")):
        c.rect(x0, TOP, x1 - x0, BOTTOM - TOP, tone=PLAIN)
        label(c, (x0 + x1) / 2, TOP + 16, name)
    for k, (pin, entry, back) in enumerate(PINS):
        y = PIN_Y0 + k * PIN_STEP
        label(c, MCU_X[1] - PIN_INSET, y, pin, anchor="end", small=True)
        label(c, DRV_X[0] + PIN_INSET, y, entry, anchor="start", small=True)
        ends = [(MCU_X[1], y), (DRV_X[0], y)]
        c.arrow(ends[::-1] if back else ends, color=MUTE, width=1.0)
    x_mid = (DRV_X[0] + DRV_X[1]) / 2
    c.arrow([(x_mid, TOP - 30), (x_mid, TOP)], color=YEL, width=1.5)
    label(c, x_mid, TOP - 42, "9 V, limitada a 0,6 A", color=YEL, small=True)
    label(c, DRV_X[1] - PIN_INSET, OUT_HIGH, "OUT1", anchor="end", small=True)
    label(c, DRV_X[1] - PIN_INSET, OUT_LOW, "OUT2", anchor="end", small=True)


def emitter(c: Canvas) -> None:
    wire(c, [(DRV_X[1], OUT_HIGH), (RS_X[0], OUT_HIGH)])
    mid = resistor(c, (RS_X[0], OUT_HIGH), (RS_X[1], OUT_HIGH))
    label(c, mid[0], OUT_HIGH - TAG_GAP, "Rs 22 Ω", small=True)
    mid = capacitor(c, (C1_X[0], OUT_HIGH), (C1_X[1], OUT_HIGH))
    label(c, mid[0], OUT_HIGH - 2 * TAG_GAP, "C1 27 nF", small=True)
    wire(c, [(C1_X[1], OUT_HIGH), (L1_X, OUT_HIGH)])
    coil(c, (L1_X, OUT_HIGH + 15), (L1_X, OUT_LOW - 15), bulge=-1.0)
    wire(c, [(L1_X, OUT_HIGH), (L1_X, OUT_HIGH + 15)])
    wire(c, [(L1_X, OUT_LOW - 15), (L1_X, OUT_LOW), (DRV_X[1], OUT_LOW)])
    label(c, L1_X - 24, (OUT_HIGH + OUT_LOW) / 2, "L1", small=True)


def receiver(c: Canvas) -> None:
    coil(c, (L2_X, OUT_HIGH + 15), (L2_X, OUT_LOW - 15), bulge=1.0)
    wire(c, [(L2_X, OUT_HIGH + 15), (L2_X, OUT_HIGH)])
    mid = capacitor(c, (C2_X[0], OUT_HIGH), (C2_X[1], OUT_HIGH))
    label(c, mid[0], OUT_HIGH - 2 * TAG_GAP, "C2 27 nF", small=True)
    wire(c, [(C2_X[1], OUT_HIGH), (RL_X, OUT_HIGH)])
    mid = resistor(c, (RL_X, OUT_HIGH), (RL_X, OUT_LOW))
    label(c, RL_X + 12, mid[1], "RL 10 Ω", anchor="start", small=True)
    wire(c, [(RL_X, OUT_LOW), (L2_X, OUT_LOW), (L2_X, OUT_LOW - 15)])
    label(c, L2_X + 24, (OUT_HIGH + OUT_LOW) / 2, "L2", small=True)


def coupling(c: Canvas) -> None:
    y = OUT_LOW + 30
    c.arrow([(L1_X, y), (L2_X, y)], color=BLUE, width=1.2, start=True)
    label(c, (L1_X + L2_X) / 2, y + 14, "s, k", color=BLUE, small=True)


def draw() -> str:
    c = Canvas(720, 290)
    boxes(c)
    emitter(c)
    receiver(c)
    coupling(c)
    return c.render()
