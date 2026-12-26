"""Capítulo 10: árbol de fallos de la planta térmica con sus mitigaciones."""

from figures.rel_design import basic_event, connect, event, gate
from figures.style import ACCENT, MUTED
from figures.svg import Canvas


def draw() -> str:
    c = Canvas(680, 600)
    _top, bottom = event(c, (340, 40), 250, ["Disipador por encima de 90 °C"], "P = 1,5·10⁻⁷",
                        tone=ACCENT)
    g = gate(c, (340, 112), "and")
    c.line([bottom, g.output])
    power_top, power_bottom = event(c, (230, 200), 180, ["Potencia plena", "sin control"],
                                    "3,0·10⁻⁴")
    bimetal = basic_event(c, (520, 210), ["Bimetálico", "no abre", "5·10⁻⁴ (media)"], "E5")
    for child in (power_top, bimetal):
        connect(c, g.inputs, child)
    g2 = gate(c, (230, 280), "or")
    c.line([power_bottom, g2.output])
    mosfet = basic_event(c, (100, 380), ["MOSFET", "en corto", "2,5·10⁻⁴"], "E1")
    fw_top, fw_bottom = event(c, (330, 370), 170, ["Firmware", "sin vigilancia"], "5·10⁻⁵")
    for child in (mosfet, fw_top):
        connect(c, g2.inputs, child)
    g3 = gate(c, (330, 448), "and")
    c.line([fw_bottom, g3.output])
    stuck = basic_event(c, (250, 510), ["Firmware al 100 %", "5·10⁻³"], "E4")
    dog = basic_event(c, (420, 510), ["Perro guardián", "no actúa · 0,01"], "E6")
    for child in (stuck, dog):
        connect(c, g3.inputs, child)
    c.rect(480, 300, 190, 110, tone=MUTED, dashed=True)
    for k, line in enumerate(["Fuera del árbol con", "el tope del 70 %:", "E2 NTC despegado",
                              "E3 NTC abierto", "(como mucho 75 °C)"]):
        c.text(575, 318 + k * 18, line)
    return c.render()
