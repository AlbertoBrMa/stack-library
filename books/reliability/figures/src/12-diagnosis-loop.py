"""Capítulo 12: el ciclo del diagnóstico, como diagrama de flujo."""

import itertools

from figures.blocks import BlockDiagram
from figures.rel_diag import decision
from figures.style import ACCENT, MUTE, PLAIN, WARM

CX, W, H, GAP = 300.0, 360.0, 44.0, 22.0
LOOP_X = 60.0


def draw() -> str:
    d = BlockDiagram(510, 680)
    steps = [
        ("Síntoma", "reprodúcelo y descríbelo con números", ACCENT),
        ("Hipótesis", "causas que explican todo el síntoma", PLAIN),
        ("Elige la medida", "la que más discrimina por minuto", PLAIN),
        ("Antes de medir", "qué esperas en cada hipótesis", WARM),
        ("Mide y apunta", "valor, punto, instrumento, esperado", PLAIN),
    ]
    boxes = []
    y = 10.0
    for title, detail, tone in steps:
        boxes.append(d.box(CX - W / 2, y, W, H, title, [detail], tone=tone))
        y += H + GAP
    for a, b in itertools.pairwise(boxes):
        d.arrow(a.bottom(), b.top())
    q1y = y + 30
    question = ["¿Queda una sola", "hipótesis?"]
    top, _, bottom, left = decision(d.canvas, CX, q1y, 250, 72, question)
    d.arrow(boxes[-1].bottom(), top)
    fix = d.box(CX - W / 2, bottom[1] + GAP + 6, W, H, "Repara", tone=PLAIN)
    d.arrow(bottom, fix.top())
    d.label(bottom[0] + 14, bottom[1] + 14, "sí", anchor="start")
    q2y = fix.y + H + GAP + 40
    question = ["¿Desaparece el síntoma", "y la causa lo explica todo?"]
    top2, _, bottom2, left2 = decision(d.canvas, CX, q2y, 300, 80, question)
    d.arrow(fix.bottom(), top2)
    end = d.box(CX - W / 2, bottom2[1] + GAP + 6, W, H, "Cierra el cuaderno",
                ["causa, reparación y prueba"], tone=ACCENT)
    d.arrow(bottom2, end.top())
    d.label(bottom2[0] + 14, bottom2[1] + 14, "sí", anchor="start")
    target = boxes[1].left()
    d.arrow(left, (LOOP_X, left[1]), (LOOP_X, target[1]), target)
    d.arrow(left2, (LOOP_X, left2[1]), (LOOP_X, target[1]))
    d.label(left[0] - 8, left[1] - 10, "no", anchor="end")
    d.label(left2[0] - 8, left2[1] - 10, "no", anchor="end")
    d.label(LOOP_X + 6, (target[1] + left[1]) / 2, "tacha, añade", anchor="start", color=MUTE)
    return d.svg()
