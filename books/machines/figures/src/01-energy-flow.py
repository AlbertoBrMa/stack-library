"""Capítulo 1: el balance de energía de una máquina, con los números del motor de referencia."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BLUE, MUTE, MUTED, PLAIN, WARM


def draw() -> str:
    d = BlockDiagram(660, 300)
    entrada = d.box(10, 40, 170, 70, "Energía eléctrica", ["4586 W desde la red"], tone=PLAIN)
    campo = d.box(245, 40, 170, 70, "Campo magnético", ["en el entrehierro", "4347 W lo cruzan"],
                  tone=WARM)
    salida = d.box(480, 40, 170, 70, "Energía mecánica", ["4134 W en el eje"], tone=ACCENT)
    d.arrow(entrada.right(), campo.left(), color=BLUE)
    d.arrow(campo.right(), salida.left(), color=BLUE)
    cobre1 = d.box(10, 200, 170, 60, "Cobre del estátor", ["239 W"], tone=MUTED)
    cobre2 = d.box(245, 200, 170, 60, "Cobre del rotor", ["152 W"], tone=MUTED)
    mec = d.box(480, 200, 170, 60, "Rozamiento y aire", ["60 W"], tone=MUTED)
    for top, box in ((entrada, cobre1), (campo, cobre2), (salida, mec)):
        x = top.bottom()[0]
        d.arrow((x, top.bottom()[1]), (x, box.top()[1]), color=MUTE, dashed=True)
    d.label(212, 150, "pérdidas: se convierten en calor", color=MUTE)
    d.label(330, 285, "rendimiento: 4134 / 4586 = 90,2 %", color=MUTE)
    return d.svg()
