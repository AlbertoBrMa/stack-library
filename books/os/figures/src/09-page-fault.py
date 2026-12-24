"""Capítulo 9: cómo decide el kernel qué hacer con un fallo de página."""

from figures.blocks import BlockDiagram, Box
from figures.style import ACCENT, BLUE, MUTE, PLAIN, SOLID, WARM

LEFT_X = 10
LEFT_W = 260
RIGHT_X = 360
RIGHT_W = 270
BOX_H = 42
STEP = 70
SPINE_X = 30
CASE_X = 52
CASE_H = 40
CASE_STEP = 50

# (caso, lo que hace el kernel, si el fallo es mayor)
CASES = [
    ("anónima, nunca tocada", "marco a ceros", False),
    ("de fichero, en la caché", "enlazar el marco", False),
    ("de fichero, no en caché", "leer del disco", True),
    ("en swap (capítulo 11)", "leer del swap", True),
    ("escritura en página COW", "copiar el marco", False),
]


def outcome(d: BlockDiagram, source: Box, text: str) -> None:
    """Rama «no» de una pregunta: flecha a la derecha hasta la señal que recibe el proceso."""
    target = d.box(RIGHT_X, source.y, RIGHT_W, BOX_H, text, tone=SOLID, mono=True)
    d.arrow(source.right(), target.left(), color=BLUE)
    d.label((source.right()[0] + target.left()[0]) / 2, source.y + 10, "no", color=BLUE)


def yes(d: BlockDiagram, upper: Box, lower: Box) -> None:
    d.arrow(upper.bottom(), lower.top(), color=BLUE)
    d.label(upper.bottom()[0] + 16, (upper.bottom()[1] + lower.top()[1]) / 2, "sí", color=BLUE)


def draw() -> str:
    top = 10
    cases_top = top + 3 * STEP + BOX_H + 14
    d = BlockDiagram(RIGHT_X + RIGHT_W + 10, cases_top + CASE_STEP * len(CASES))
    detail = ["(lectura, escritura o ejecución)"]
    fault = d.box(LEFT_X, top, LEFT_W, BOX_H + 8, "Fallo en la dirección D", detail, tone=ACCENT)
    vma = d.box(LEFT_X, top + STEP, LEFT_W, BOX_H, "¿Hay una VMA que contenga D?")
    d.arrow(fault.bottom(), vma.top(), color=BLUE)
    outcome(d, vma, "SIGSEGV (SEGV_MAPERR)")
    allowed = d.box(LEFT_X, top + 2 * STEP, LEFT_W, BOX_H, "¿La VMA permite ese acceso?")
    yes(d, vma, allowed)
    outcome(d, allowed, "SIGSEGV (SEGV_ACCERR)")
    missing = d.box(LEFT_X, top + 3 * STEP, LEFT_W, BOX_H, "Falta la página: ¿de qué tipo?")
    yes(d, allowed, missing)
    last_mid = cases_top + CASE_STEP * (len(CASES) - 1) + CASE_H / 2
    d.line((SPINE_X, missing.y + BOX_H), (SPINE_X, last_mid), color=BLUE)
    for row, (case, action, major) in enumerate(CASES):
        y = cases_top + CASE_STEP * row
        case_box = d.box(CASE_X, y, LEFT_X + LEFT_W - CASE_X, CASE_H, case, tone=PLAIN)
        d.line((SPINE_X, case_box.left()[1]), case_box.left(), color=BLUE)
        kind = "fallo MAYOR: espera a un dispositivo" if major else "fallo menor: en memoria"
        result = d.box(RIGHT_X, y, RIGHT_W, CASE_H, action, [kind], tone=WARM if major else PLAIN)
        d.arrow(case_box.right(), result.left(), color=MUTE)
    return d.svg()
