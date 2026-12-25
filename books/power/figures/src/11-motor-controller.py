"""Capítulo 11: el controlador del motor en bloques, de la fuente al ADC."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, PLAIN, WARM

PIN_GAP = 160, 250


def draw() -> str:
    d = BlockDiagram(730, 430)
    fuente = d.box(250, 16, 130, 50, "Fuente 12 V", ["de laboratorio, 2 A"], tone=PLAIN)
    ptc = d.box(420, 16, 150, 50, "MF-R110", ["fusible rearmable"], tone=WARM)
    tvs = d.box(600, 16, 120, 50, "SMAJ15A", ["y 470 \N{MICRO SIGN}F a masa"], tone=WARM)
    micro = d.box(20, 130, 140, 220, "ATmega328P", ["Timer1: 20 kHz", "ADC: ref. 1,1 V",
                                                    "UART: órdenes", "y avisos"], tone=ACCENT)
    altos = d.box(250, 145, 130, 50, "Drivers QA y QB", ["lado alto, cap. 8"])
    bajos = d.box(250, 215, 130, 50, "Puertas QC y QD", ["100 Ω y 10 kΩ"])
    puente = d.box(420, 130, 150, 150, "Puente H", ["QA, QB: MIRF9540N", "QC, QD: MIRLZ44N",
                                                  "SS34 en QA y QB"])
    motor = d.box(610, 175, 110, 60, "Motor", ["GM8224S026"], tone=PLAIN)
    shunt = d.box(420, 310, 150, 50, "Shunt 0,22 Ω", ["fuentes de QC y QD"])
    filtro = d.box(250, 310, 130, 50, "Filtro RC", ["1 kΩ y 1 \N{MICRO SIGN}F"])
    pc = d.box(20, 380, 140, 40, "PC", ["USB-serie"], tone=PLAIN)
    d.arrow(fuente.right(), ptc.left())
    d.arrow(ptc.right(), tvs.left())
    d.arrow(tvs.bottom(), (tvs.bottom()[0], 100), (puente.top()[0], 100), puente.top())
    x0, x1 = PIN_GAP
    d.arrow((x0, altos.left()[1]), altos.left())
    d.label((x0 + x1) / 2, altos.left()[1] - 10, "PD6, PD7", mono=True)
    d.arrow((x0, bajos.left()[1]), bajos.left())
    d.label((x0 + x1) / 2, bajos.left()[1] - 10, "PB1, PB2", mono=True)
    d.arrow(altos.right(), (puente.left()[0], altos.right()[1]))
    d.arrow(bajos.right(), (puente.left()[0], bajos.right()[1]))
    d.line(puente.right(), motor.left())
    d.arrow(puente.bottom(), shunt.top())
    d.arrow(shunt.left(), filtro.right())
    d.arrow(filtro.left(), (x0, filtro.left()[1]))
    d.label((x0 + x1) / 2, filtro.left()[1] - 10, "ADC0", mono=True)
    d.arrow(pc.top(), micro.bottom(), both=True)
    d.label(590, 195, "A y B")
    return d.svg()
