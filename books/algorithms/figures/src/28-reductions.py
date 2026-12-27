"""Capítulo 28: parte del árbol de reducciones entre problemas NP-completos."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTE, MUTED, PLAIN, WARM

W, H = 155, 40


def draw() -> str:
    d = BlockDiagram(680, 400)
    np_all = d.box(262, 10, W, H, "todo NP", tone=MUTED)
    sat = d.box(262, 90, W, H, "SAT", tone=WARM)
    sat3 = d.box(262, 165, W, H, "3-SAT", tone=WARM)
    indep = d.box(5, 250, W, H, "conj. independiente", tone=PLAIN)
    color = d.box(175, 250, W, H, "3-coloreado", tone=PLAIN)
    ham = d.box(345, 250, W, H, "ciclo hamiltoniano", tone=PLAIN)
    subset = d.box(515, 250, W, H, "suma de subconj.", tone=PLAIN)
    cover = d.box(0, 340, 88, H, "cobertura", tone=ACCENT)
    clique = d.box(96, 340, 70, H, "clique", tone=ACCENT)
    tsp = d.box(345, 340, W, H, "viajante (decisión)", tone=ACCENT)
    knap = d.box(515, 340, W, H, "mochila (decisión)", tone=ACCENT)
    d.arrow(np_all.bottom(), sat.top(), color=MUTE, dashed=True)
    d.label(np_all.bottom()[0] + 8, 70, "Cook y Levin", anchor="start")
    d.arrow(sat.bottom(), sat3.top())
    for target in (indep, color, ham, subset):
        d.arrow(sat3.bottom(), target.top())
    d.arrow(indep.bottom(0.28), cover.top())
    d.arrow(indep.bottom(0.75), clique.top())
    d.arrow(ham.bottom(), tsp.top())
    d.arrow(subset.bottom(), knap.top())
    return d.svg()
