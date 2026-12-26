"""Capítulo 26: la placa de la báscula por bloques, con sus puntos de prueba y la del ATmega."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BLUE, MUTE, PLAIN, WARM

W, H = 640, 380
ROW, BOX_H = 70.0, 64.0


def draw() -> str:
    d = BlockDiagram(W, H)
    d.group(10, 10, 470, 290, "placa de la báscula (60 \N{MULTIPLICATION SIGN} 40 mm)", tone=ACCENT)
    cell = d.box(24, ROW, 76, BOX_H, "J2", ["célula", "1000 Ω"], tone=WARM)
    ina = d.box(140, ROW, 96, BOX_H, "A1 y A2", ["U1, G1 = 95", "RG = R4 1k"])
    diff = d.box(276, ROW, 96, BOX_H, "A3", ["U2, G2 = 8,2", "polo de 8,8 Hz"])
    filt = d.box(400, ROW, 66, BOX_H, "R13 C13", ["10k, 1 \N{MICRO SIGN}F"])
    atmega = d.box(516, ROW - 8, 112, BOX_H + 16, "ATmega328P", ["placa del", "capítulo 16",
                                                                "J4.7 = ADC0"], tone=PLAIN)
    for a, b in ((cell, ina), (ina, diff), (diff, filt)):
        d.arrow(a.right(), b.left())
    d.arrow(filt.right(), (atmega.left()[0], filt.right()[1]))
    d.label(493, ROW - 10, "J1", color=BLUE, weight="600")
    zero = d.box(24, 190, 96, 50, "RV1 y R3", ["ajuste de cero"])
    cal = d.box(140, 190, 96, 50, "JP1 y R14", ["derivación 1 MΩ"], tone=WARM)
    ref = d.box(276, 190, 96, 50, "A4 y divisor", ["REF = 0,495 V"])
    d.arrow(zero.top(0.5), (zero.top(0.5)[0], cell.bottom()[1]))
    d.arrow(cal.top(0.3), (cal.top(0.3)[0], ina.bottom()[1]))
    d.arrow(ref.top(), diff.bottom())
    tps = (("TP2 OUTP · TP3 OUTN", 120, ROW + BOX_H + 22), ("TP4 O1 · TP5 O2", 188, ROW - 16),
           ("TP7 O3", 324, ROW - 16), ("TP8 ADC", 433, ROW - 16),
           ("TP6 REF", 324, 256), ("TP1 AVCC · TP9 GND", 100, 282))
    for text, x, y in tps:
        d.label(x, y, text, color=BLUE)
    d.label(W / 2, 330, "cable de 4 hilos: J1.1 → J4.1 (+5 V), J1.3 → J4.7 (ADC0),", color=MUTE)
    d.label(W / 2, 350, "J1.2 → J4.10 (GND) y J1.4 → J3.11 (GND, solo para C13)", color=MUTE)
    return d.svg()
