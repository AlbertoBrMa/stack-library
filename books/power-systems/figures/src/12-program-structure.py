"""Capítulo 12: las cuatro funciones del flujo de cargas y el bucle de los límites de reactiva."""

import itertools

from figures.blocks import BlockDiagram
from figures.style import ACCENT, PLAIN, WARM

LEFT, WIDTH, HEIGHT = 120, 300, 62
GAP = 34


def draw() -> str:
    d = BlockDiagram(560, 5 * HEIGHT + 4 * GAP + 20)
    y = 10.0
    boxes = []
    rows = [
        ("leer(texto)", ["nudos, ramas, tipos, potencias", "y límites, todo en p.u."], PLAIN),
        ("matriz_admitancias(red)", ["Y con líneas en π, tomas", "y derivaciones"], PLAIN),
        ("newton_raphson(red, Y, tipo, q_esp)", ["V, θ y la traza del desajuste"], ACCENT),
        ("resolver(red): ¿algún PV fuera?",
         ["sí: pasa a PQ con Q en el límite", "y vuelve a resolver"], WARM),
        ("flujos y pérdidas",
         ["P, Q, pérdidas y carga de cada", "rama; generación; resultado"], PLAIN),
    ]
    for title, lines, tone in rows:
        boxes.append(d.box(LEFT, y, WIDTH, HEIGHT, title, lines, tone=tone))
        y += HEIGHT + GAP
    for upper, lower in itertools.pairwise(boxes):
        d.arrow(upper.bottom(), lower.top())
    check, newton = boxes[3], boxes[2]
    d.line(check.right(), (check.right()[0] + 50, check.right()[1]),
           (check.right()[0] + 50, newton.right()[1]))
    d.arrow((newton.right()[0] + 50, newton.right()[1]), newton.right())
    d.label(check.right()[0] + 56, (check.right()[1] + newton.right()[1]) / 2, "sí", anchor="start")
    d.label(LEFT + WIDTH / 2 + 8, check.bottom()[1] + GAP / 2, "no", anchor="start")
    return d.svg()
