"""Capítulo 17: la cadena del proyecto, del generador al osciloscopio."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTED, PLAIN, WARM

W = 680


def draw() -> str:
    d = BlockDiagram(W, 330)
    gen = d.box(10, 40, 110, 64, "Generador", ["2,5 V de offset"], tone=MUTED)
    aa = d.box(150, 40, 130, 64, "Sallen-Key A", ["antialias, 1 kHz"], tone=WARM)
    d.group(310, 14, 360, 120, "ATmega328P a 16 MHz", tone=ACCENT)
    adc = d.box(326, 56, 90, 64, "ADC0", ["cada 100 \N{MICRO SIGN}s"], tone=PLAIN)
    bq = d.box(436, 56, 100, 64, "biquad", ["Q2.14, 100 Hz"], tone=PLAIN)
    pwm = d.box(556, 56, 100, 64, "Timer2", ["PWM 62,5 kHz"], tone=PLAIN)
    d.arrow(gen.right(), aa.left())
    d.arrow(aa.right(), adc.left())
    d.arrow(adc.right(), bq.left())
    d.arrow(bq.right(), pwm.left())
    rc = d.box(420, 210, 110, 64, "RC", ["1 kΩ, 100 nF"], tone=WARM)
    sk = d.box(290, 210, 110, 64, "Sallen-Key B", ["reconstrucción"], tone=WARM)
    scope = d.box(150, 210, 110, 64, "Osciloscopio", ["canal 2"], tone=MUTED)
    d.arrow(pwm.bottom(), (pwm.bottom()[0], 242), rc.right())
    d.label(pwm.bottom()[0] - 8, 190, "OC2A (PB3)", anchor="end")
    d.arrow(rc.left(), sk.right())
    d.arrow(sk.left(), scope.right())
    d.line((gen.bottom()[0], gen.bottom()[1]), (gen.bottom()[0], 300), (scope.bottom()[0], 300))
    d.arrow((scope.bottom()[0], 300), scope.bottom())
    d.label(80, 316, "canal 1: la entrada", anchor="start")
    d.label(320, 150, "Timer1: una interrupción cada 1600 ciclos", anchor="start")
    return d.svg()
