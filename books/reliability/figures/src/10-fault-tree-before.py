"""Capítulo 10: árbol de fallos de la planta térmica sin mitigaciones."""

from figures.rel_design import basic_event, connect, event, gate
from figures.style import ACCENT
from figures.svg import Canvas


def draw() -> str:
    c = Canvas(680, 450)
    _top, bottom = event(c, (340, 40), 250, ["Disipador por encima de 90 °C"], "P = 0,077",
                        tone=ACCENT)
    g = gate(c, (340, 112), "or")
    c.line([bottom, g.output])
    mosfet = basic_event(c, (100, 230), ["MOSFET", "en corto", "2,5·10⁻⁴"], "E1")
    cold_top, cold_bottom = event(c, (340, 222), 170, ["Lectura", "falsamente fría"], "0,030")
    firmware = basic_event(c, (580, 230), ["Firmware colgado", "con la salida al 100 %",
                                           "0,049"], "E4")
    for child in (mosfet, cold_top, firmware):
        connect(c, g.inputs, child)
    g2 = gate(c, (340, 300), "or")
    c.line([cold_bottom, g2.output])
    despegado = basic_event(c, (250, 370), ["NTC despegado", "0,025"], "E2")
    abierto = basic_event(c, (430, 370), ["NTC abierto", "0,005"], "E3")
    for child in (despegado, abierto):
        connect(c, g2.inputs, child)
    return c.render()
