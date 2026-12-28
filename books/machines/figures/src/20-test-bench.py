"""Capítulo 20: el banco del proyecto, de la fuente a la carga y a la medida de velocidad."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTED, PLAIN, WARM

W = 660


def draw() -> str:
    d = BlockDiagram(W, 400)
    d.group(150, 12, 340, 128, "bajo la cubierta", tone=MUTED)
    supply = d.box(10, 46, 120, 74, "Fuente", ["12 V, límite", "de 2 A"])
    dc = d.box(165, 46, 130, 74, "Motor de continua", ["RS-385PH-2465"], tone=WARM)
    gen = d.box(345, 46, 130, 74, "Brushless", ["MN2212, 920 Kv", "6 pares de polos"], tone=ACCENT)
    d.arrow(supply.right(), dc.left())
    d.line(dc.right(), gen.left(), width=5)
    d.label((dc.right()[0] + gen.left()[0]) / 2, 70, "eje y", size=12)
    d.label((dc.right()[0] + gen.left()[0]) / 2, 101, "acople", size=12)
    bridge = d.box(345, 190, 130, 74, "Puente de diodos", ["6 \N{MULTIPLICATION SIGN} SS34"])
    d.arrow(gen.bottom(), bridge.top())
    d.label(gen.bottom()[0] + 30, 165, "fases A, B y C", anchor="start")
    out_lines = ["470 \N{MICRO SIGN}F, 1 k\N{OHM SIGN}", "10 \N{OHM SIGN} con interruptor"]
    load = d.box(520, 190, 130, 74, "Salida", out_lines)
    d.arrow(bridge.right(), load.left())
    mcu = d.box(165, 300, 130, 74, "ATmega328P", ["ICP1 (PB0)", "UART al PC"], tone=PLAIN)
    clamp = d.box(165, 190, 130, 74, "Recorte", ["22 k\N{OHM SIGN} y zener", "de 4,7 V"])
    d.arrow(bridge.left(0.3), clamp.right(0.3))
    d.label(320, 196, "fase A", size=12)
    d.arrow(clamp.bottom(), mcu.top())
    d.label(310, 352, "masa: negativo del puente", anchor="start")
    return d.svg()
