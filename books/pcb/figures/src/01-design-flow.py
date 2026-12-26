"""Capítulo 1: el flujo de diseño, del esquema a la placa montada, con sus capítulos."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTE, PLAIN, WARM

W, H = 180, 70
XS = (20, 230, 440)
ROW1, ROW2 = 40, 190


def draw() -> str:
    d = BlockDiagram(640, 300)
    top = [
        d.box(XS[0], ROW1, W, H, "Esquema", [".kicad_sch", "ERC"], tone=ACCENT),
        d.box(XS[1], ROW1, W, H, "Huellas", ["una por símbolo"], tone=ACCENT),
        d.box(XS[2], ROW1, W, H, "Placa", [".kicad_pcb: colocar,", "rutar, planos; DRC"],
              tone=ACCENT),
    ]
    bottom = [
        d.box(XS[2], ROW2, W, H, "Fabricación", ["Gerber, taladros,", "BOM y posiciones"],
              tone=WARM),
        d.box(XS[1], ROW2, W, H, "Fabricante", ["placa desnuda", "y prueba eléctrica"],
              tone=PLAIN),
        d.box(XS[0], ROW2, W, H, "Montaje y prueba", ["soldar, encender,", "medir"],
              tone=PLAIN),
    ]
    d.arrow(top[0].right(), top[1].left())
    d.arrow(top[1].right(), top[2].left())
    d.arrow(top[2].bottom(0.85), bottom[0].top(0.85))
    d.arrow(bottom[0].left(), bottom[1].right())
    d.arrow(bottom[1].left(), bottom[2].right())
    back_y = ROW1 - 16
    d.arrow(top[2].top(0.5), (XS[2] + W / 2, back_y), (XS[0] + W / 2, back_y), top[0].top(),
            dashed=True, color=MUTE)
    d.label((XS[0] + XS[2] + W) / 2, back_y - 9, "lo que falla en la placa se arregla a menudo"
            " en el esquema")
    chapters = (("capítulos 3 y 4", ROW1), ("capítulo 5", ROW1), ("capítulos 7 a 20", ROW1),
                ("capítulo 21", ROW2), ("capítulo 21", ROW2), ("capítulos 23 y 24", ROW2))
    xs = (XS[0], XS[1], XS[2], XS[2], XS[1], XS[0])
    for (text, row), x in zip(chapters, xs, strict=True):
        d.label(x + W / 2, row + H + 13, text)
    return d.svg()
