"""Capítulo 8: las cadenas de prototipos de una instancia (ana) y de su constructor (Usuario)."""

from figures.blocks import BlockDiagram, Box
from figures.style import ACCENT, BLUE, MUTE, MUTED, PLAIN, WARM

LEFT_X = 104
RIGHT_X = 344
COL_W = 180
BOX_H = 50
ROWS = (10, 120, 230, 330)
PROTO = "[[Prototype]]"


def proto_arrow(d: BlockDiagram, upper: Box, lower: Box, t: float, side: str) -> None:
    """Enlace [[Prototype]] de `upper` a `lower`, con la etiqueta a un lado."""
    start = upper.bottom()
    end = (lower.x + lower.w * t, lower.y)
    d.arrow(start, end, color=BLUE)
    gap = 8 if start[0] == end[0] else 20
    x = (start[0] + end[0]) / 2 + (-gap if side == "left" else gap)
    anchor = "end" if side == "left" else "start"
    d.label(x, (start[1] + end[1]) / 2, PROTO, anchor=anchor, color=BLUE, mono=True)


def draw() -> str:
    d = BlockDiagram(RIGHT_X + COL_W + 30, ROWS[3] + 40)
    ana = d.box(LEFT_X, ROWS[0], COL_W, BOX_H, "ana", ["instancia"], tone=ACCENT, mono=True)
    usuario = d.box(RIGHT_X, ROWS[0], COL_W, BOX_H, "Usuario", ["función constructora"],
                    tone=WARM, mono=True)
    proto = d.box(LEFT_X, ROWS[1], COL_W, BOX_H, "Usuario.prototype", ["saluda, constructor"],
                  mono=True)
    function = d.box(RIGHT_X, ROWS[1], COL_W, BOX_H, "Function.prototype",
                     ["call, apply, bind"], mono=True)
    middle_x = (LEFT_X + RIGHT_X) / 2
    obj = d.box(middle_x, ROWS[2], COL_W, BOX_H, "Object.prototype",
                ["toString, hasOwnProperty…"], tone=PLAIN, mono=True)
    null = d.box(middle_x + COL_W / 2 - 40, ROWS[3], 80, 32, "null", tone=MUTED, mono=True)
    proto_arrow(d, ana, proto, 0.5, "left")
    proto_arrow(d, usuario, function, 0.5, "right")
    proto_arrow(d, proto, obj, 0.25, "left")
    proto_arrow(d, function, obj, 0.75, "right")
    proto_arrow(d, obj, null, 0.5, "right")
    start, end = usuario.left(0.8), proto.top(0.85)
    d.arrow(start, end, color=MUTE, dashed=True)
    d.label((start[0] + end[0]) / 2 + 10, (start[1] + end[1]) / 2 + 10, ".prototype",
            color=MUTE, mono=True, anchor="start")
    return d.svg()
