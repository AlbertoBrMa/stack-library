"""Capítulo 17: el macromodelo de operacional del libro, etapa a etapa."""

from figures.blocks import BlockDiagram, Box
from figures.style import ACCENT, MUTED, PLAIN, WARM

WIDTH = 520
BOX_X = 40
BOX_W = 280
BOX_H = 62
GAP = 34
SIDE_X = BOX_X + BOX_W + 40
SIDE_W = WIDTH - SIDE_X - 10
MINUS = "\N{MINUS SIGN}"


def draw() -> str:
    d = BlockDiagram(WIDTH, 5 * BOX_H + 4 * GAP + 80)
    y = 40
    d.label(BOX_X + BOX_W / 2, 16, "inp, inn", mono=True)
    stages = [
        ("Entradas", ["Rin = 10 MΩ entre inp e inn", "Iinp, Iinn: ib en cada patilla"], PLAIN),
        ("Bg: transconductancia", ["I = imax·tanh(gm·(vd + vos)/imax)"], ACCENT),
        ("Nodo n1: polo dominante",
         ["C1 = Cc = 1 nF en paralelo con", "R1 = ro1 = avol/gm, hacia mid"], ACCENT),
        ("E2, R2 y C2: segundo polo", ["buffer y RC de 1 kΩ con polo en fp2"], PLAIN),
        ("Eo y Ro: salida", ["fuente ideal con 50 Ω en serie"], PLAIN),
    ]
    boxes: list[Box] = []
    d.arrow((BOX_X + BOX_W / 2, 26), (BOX_X + BOX_W / 2, y))
    for title, lines, tone in stages:
        box = d.box(BOX_X, y, BOX_W, BOX_H, title, lines, tone=tone)
        if boxes:
            d.arrow(boxes[-1].bottom(), box.top())
        boxes.append(box)
        y += BOX_H + GAP
    last = boxes[-1]
    d.arrow(last.bottom(), (last.bottom()[0], last.bottom()[1] + 22))
    d.label(BOX_X + BOX_W / 2, last.bottom()[1] + 32, "out", mono=True)
    n1 = boxes[2]
    clamp_lines = ["Dh, Dl: n1 entre", f"vee + vlo y vcc {MINUS} vhi"]
    clamps = d.box(SIDE_X, n1.y, SIDE_W, BOX_H, "Pinzas", clamp_lines, tone=WARM)
    d.line(n1.right(), clamps.left())
    mid = d.box(SIDE_X, boxes[0].y, SIDE_W, BOX_H, "Bmid", ["mid = (vcc + vee)/2"], tone=MUTED)
    iq = d.box(SIDE_X, boxes[4].y, SIDE_W, BOX_H, "Iq", ["consumo de vcc a vee"], tone=MUTED)
    del mid, iq
    return d.svg()
