"""Capítulo 19: el lazo del control en modo tensión, en bloques."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BG, INK, MUTE, MUTED, PLAIN, WARM


def draw() -> str:
    d = BlockDiagram(680, 300)
    d.label(40, 40, "Vref 2,5 V", size=14, color=INK)
    d.canvas.circle(110, 90, 14, fill=BG, stroke=INK)
    d.label(110, 90, "\N{GREEK CAPITAL LETTER SIGMA}", size=14)
    d.label(92, 74, "+", size=14)
    d.label(124, 116, "\N{MINUS SIGN}", size=14)
    d.arrow((40, 54), (40, 90), (96, 90))
    ae = d.box(150, 62, 120, 56, "Amplificador", ["de error y Gc(s)"], tone=ACCENT)
    d.arrow((124, 90), ae.left())
    pwm = d.box(300, 62, 140, 56, "Modulador PWM", ["d = vc/Vm, Vm = 1 V"], tone=WARM)
    d.arrow(ae.right(), pwm.left())
    d.label(285, 80, "vc")
    buck = d.box(470, 62, 120, 56, "Buck: Gvd(s)", ["polos a 1,6 kHz", "cero ESR 31,8 kHz"])
    d.arrow(pwm.right(), buck.left())
    d.label(455, 80, "d")
    d.label(370, 140, "rampa de 0 a 1 V a 100 kHz", color=MUTE)
    d.arrow(buck.right(), (660, 90))
    d.label(640, 74, "Vout 5 V")
    zo = d.box(470, 180, 120, 50, "Carga", ["a través de Zout"], tone=MUTED)
    d.arrow(zo.top(0.7), buck.bottom(0.7), dashed=True)
    div = d.box(250, 240, 140, 50, "Divisor 10k/10k", ["H = 0,5"], tone=PLAIN)
    d.arrow((630, 90), (630, 265), div.right())
    d.arrow(div.left(), (110, 265), (110, 104))
    return d.svg()
