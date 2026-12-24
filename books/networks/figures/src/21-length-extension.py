"""Capítulo 21: el ataque de extensión de longitud contra sha256(clave + mensaje)."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, PLAIN, WARM

W = 560


def draw() -> str:
    d = BlockDiagram(W + 20, 330)
    legit = d.box(10, 10, 300, 56, 'sha256(clave + "importe=10")', ["calcula quien tiene la clave"],
                  tone=PLAIN, mono=True)
    state = d.box(380, 10, 190, 56, "estado S", ["el resumen publicado"], tone=ACCENT)
    d.arrow(legit.right(), state.left())
    d.group(10, 100, W, 220, "atacante, sin la clave", tone=WARM)
    step = d.box(30, 140, 300, 56, "arranca SHA-256 desde S", ['y añade "&importe=9999"'],
                 tone=PLAIN)
    d.arrow(state.bottom(), (state.bottom()[0], step.center[1]), step.right())
    forged = d.box(30, 240, W - 40, 56,
                   'sha256(clave + "importe=10" + relleno + "&importe=9999")',
                   ["un resumen válido, calculado sin conocer la clave"], tone=WARM, mono=True)
    d.arrow(step.bottom(), forged.top(step.bottom()[0] / forged.w - 30 / forged.w))
    return d.svg()
