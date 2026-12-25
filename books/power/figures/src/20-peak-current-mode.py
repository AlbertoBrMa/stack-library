"""Capítulo 20: el modo corriente de pico, en bloques."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BG, INK, MUTE, MUTED, PLAIN, WARM


def draw() -> str:
    d = BlockDiagram(680, 400)
    clk = d.box(20, 30, 110, 50, "Reloj", ["100 kHz"])
    ff = d.box(190, 30, 110, 80, "Biestable RS", ["S: enciende", "R: apaga"], tone=ACCENT)
    d.arrow(clk.right(), ff.left(0.3125))
    d.label(178, 45, "S")
    drv = d.box(350, 40, 110, 50, "Driver", ["de lado alto"])
    d.arrow(ff.right(0.4375), drv.left())
    d.label(318, 55, "Q")
    buck = d.box(510, 30, 150, 70, "Buck", ["MOSFET P de Vin a sw,", "diodo y bobina"])
    d.arrow(drv.right(), buck.left())
    d.arrow(buck.right(), (676, 65))
    d.label(640, 118, "Vout", anchor="end")
    sens = d.box(500, 160, 166, 50, "Sensor de corriente", ["Ri = 0,5 V/A: v_i"], tone=WARM)
    d.arrow(buck.bottom(), sens.top())
    d.canvas.circle(420, 185, 14, fill=BG, stroke=INK)
    d.label(420, 185, "+", size=14)
    d.arrow(sens.left(), (434, 185))
    ramp = d.box(370, 240, 100, 50, "Rampa", ["se reinicia", "con el reloj"], tone=WARM)
    d.arrow(ramp.top(), (420, 199))
    comp = d.box(210, 160, 140, 50, "Comparador", ["v_i + rampa > vc"], tone=ACCENT)
    d.arrow((406, 185), comp.right())
    mask = d.box(190, 240, 120, 50, "Máscara", ["200 ns al empezar"], tone=MUTED)
    d.line(mask.top(0.75), (280, 210), color=MUTE)
    d.arrow(comp.top(0.3), (252, 110))
    d.label(238, 128, "R")
    ae = d.box(20, 150, 140, 70, "Amplificador", ["de error: Vout/2", "frente a Vref"], tone=PLAIN)
    d.arrow(ae.right(), comp.left())
    d.label(185, 172, "vc")
    d.arrow((650, 100), (650, 370), (90, 370), ae.bottom(0.5))
    return d.svg()
