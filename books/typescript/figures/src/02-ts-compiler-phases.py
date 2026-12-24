"""Capítulo 2: las fases del compilador de TypeScript, del texto a los ficheros de salida."""

from figures.blocks import BlockDiagram, Box
from figures.style import ACCENT, BLUE, SMALL_SIZE, WARM

TOP = 22
BOX_H = 44
ARROW = 76
# (texto de la caja, ancho, fase que lleva a la siguiente)
DATA = [("texto", 64, "scanner"), ("tokens", 76, "parser"), ("AST", 58, "binder")]
SYMBOLS_W = 176
PHASE_X = 210
PHASE_W = 170


def phase_arrow(d: BlockDiagram, left: Box, right_x: float, phase: str) -> None:
    start = left.right()
    d.arrow(start, (right_x, start[1]), color=BLUE)
    d.label((start[0] + right_x) / 2, start[1] - 14, phase, color=BLUE, mono=True,
            size=SMALL_SIZE, weight="600")


def draw() -> str:
    x: float = 10
    boxes: list[tuple[Box, str]] = []
    d = BlockDiagram(10 + sum(w for _, w, _ in DATA) + ARROW * len(DATA) + SYMBOLS_W + 10, 284)
    for text, width, phase in DATA:
        boxes.append((d.box(x, TOP, width, BOX_H, text, mono=text != "texto"), phase))
        x += width + ARROW
    symbols = d.box(x, TOP, SYMBOLS_W, BOX_H, "símbolos", ["+ grafo de flujo"])
    for index, (box, phase) in enumerate(boxes):
        next_x = boxes[index + 1][0].x if index + 1 < len(boxes) else symbols.x
        phase_arrow(d, box, next_x, phase)
    checker = d.box(PHASE_X, 120, PHASE_W, BOX_H + 6, "checker", ["tipos, bajo demanda"],
                    tone=ACCENT, mono=True)
    d.arrow(symbols.bottom(), (symbols.bottom()[0], checker.right()[1]), checker.right(),
            color=BLUE)
    emitter = d.box(PHASE_X, 220, PHASE_W, BOX_H + 6, "emitter", tone=ACCENT, mono=True)
    d.arrow(checker.bottom(), emitter.top(), color=BLUE)
    outputs = d.box(symbols.x, 220, SYMBOLS_W, BOX_H + 6, ".js, .d.ts, .map",
                    tone=WARM, mono=True)
    d.arrow(emitter.right(), outputs.left(), color=BLUE)
    return d.svg()
