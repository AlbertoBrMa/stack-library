"""Capítulo 27: las capas de protección del horno, del firmware al bimetálico."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTE, MUTED, WARM

DEG = "\N{DEGREE SIGN}"
PM = "\N{PLUS-MINUS SIGN}"


def draw() -> str:
    d = BlockDiagram(680, 380)
    ntc = d.box(14, 40, 110, 48, "NTC", ["divisor en A0"])
    d.group(146, 10, 330, 272, "horno_paso, cada segundo", tone=MUTED)
    sensor = d.box(158, 44, 180, 42, "¿Sensor?", ["código dentro de la tabla"])
    temp = d.box(158, 102, 180, 42, "¿Temperatura?", [f"medida y estimación < 75 {DEG}C"])
    model = d.box(158, 160, 180, 42, "¿Modelo?", [f"innovación en {PM}0,5 K"])
    pi = d.box(158, 222, 180, 42, "PI en enteros", ["capítulo 24"], tone=ACCENT)
    obs = d.box(352, 102, 112, 42, "Observador", ["capítulo 26"], tone=ACCENT)
    d.arrow(ntc.right(), sensor.left(0.5))
    for a, b in ((sensor, temp), (temp, model), (model, pi)):
        d.arrow(a.bottom(), b.top())
    d.arrow(obs.left(), temp.right())
    d.arrow(obs.bottom(), (408, 181), model.right())
    d.label(408, 204, "un fallo: u = 0", color=MUTE)
    d.label(408, 220, "y se queda así", color=MUTE)
    pwm = d.box(510, 40, 156, 44, "Timer1, OC1A", ["PWM a 1 Hz, tope 70 %"])
    mos = d.box(510, 118, 156, 44, "IRLZ44N", ["100 kΩ de puerta a masa"])
    heater = d.box(510, 196, 156, 44, "Resistencia 10 Ω", ["en el disipador"], tone=WARM)
    bime = d.box(510, 274, 156, 44, "Bimetálico", [f"abre a 70\N{EN DASH}80 {DEG}C"], tone=WARM)
    d.arrow(pi.right(), (490, 243), (490, 62), pwm.left())
    d.arrow(pwm.bottom(), mos.top())
    d.line(mos.bottom(), heater.top())
    d.line(heater.bottom(), bime.top())
    d.label(588, 334, "a 12 V, límite 1,3 A")
    d.label(588, 352, "corta aunque el MOSFET", color=MUTE)
    d.label(588, 368, "esté en corto", color=MUTE)
    dog = d.box(14, 308, 230, 50, "Perro guardián", ["2 s sin alimentar: reinicio"])
    d.arrow(dog.right(), (474, 333), (474, 140), mos.left(), dashed=True, color=MUTE)
    d.label(360, 322, "pines en entrada: puerta a masa", color=MUTE)
    return d.svg()
