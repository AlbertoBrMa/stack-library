"""Capítulo 6: la placa regulated-supply vista desde arriba, con el camino de la corriente.

La cara superior (F.Cu) con la serigrafía, leída del .kicad_pcb versionado. Encima, en azul, el
camino de la corriente de 1 A (J1 → U1 → J2) por las pistas de 1,5 mm, y en discontinua su vuelta
por los planos de masa. El disipador va atornillado a la lengüeta de U1 y sobresale por arriba.
"""

from pathlib import Path

from figures import kicad_view
from figures.style import BLUE, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

DESIGN = Path(__file__).resolve().parents[2] / "designs" / "regulated-supply"
BOARD = DESIGN / "regulated-supply.kicad_pcb"
SCALE = 10.0
MARGIN = 12.0
TOP = 46.0  # px por encima de la placa para el disipador


def draw() -> str:
    board = kicad_view.load(BOARD)
    x0, y0, x1, y1 = kicad_view.outline_box(board)
    f = kicad_view.Frame(x0, y0 - TOP / SCALE, SCALE, MARGIN)
    c = Canvas(f.d(x1 - x0) + 2 * MARGIN, f.d(y1 - y0) + 2 * MARGIN + TOP + 30)
    # El disipador, por encima del borde: solo su silueta.
    hx0, hx1 = f.p(118, 0)[0], f.p(142, 0)[0]
    c.line([(hx0, f.p(0, 102.6)[1]), (hx0, MARGIN), (hx1, MARGIN), (hx1, f.p(0, 102.6)[1])],
           color=MUTE, dashed=True)
    small = TextStyle(size=SMALL_SIZE, color=MUTE)
    c.text((hx0 + hx1) / 2, MARGIN + 16, "disipador (fuera de la placa)", small)
    kicad_view.draw(c, board, f, kicad_view.View(layers=("F.Cu",), scale=SCALE, margin=MARGIN))
    # Ida de la corriente por las pistas de la cara superior.
    ida = [(106, 120.08), (118, 120.08), (118, 110), (124, 110), (124, 106), (127.46, 106)]
    salida = [(132.54, 106), (136.5, 106), (136.5, 120), (154, 120)]
    c.arrow([f.p(x, y) for x, y in ida], color=BLUE, width=3)
    c.arrow([f.p(x, y) for x, y in salida], color=BLUE, width=3)
    # Vuelta por los planos de masa: de J2 a la patilla 2 de U1 y de ahí a J1.
    vuelta = [(154, 114.92), (140, 116), (130, 106.5)]
    vuelta_j1 = [(130, 106.5), (118, 116), (106, 115)]
    c.arrow([f.p(x, y) for x, y in vuelta], color=BLUE, dashed=True)
    c.arrow([f.p(x, y) for x, y in vuelta_j1], color=BLUE, dashed=True)
    note = TextStyle(size=SMALL_SIZE, color=BLUE, anchor="start")
    bottom = f.p(0, y1)[1] + 20
    c.line([(MARGIN, bottom), (MARGIN + 30, bottom)], color=BLUE, width=3)
    c.text(MARGIN + 38, bottom, "ida: pistas de 1,5 mm", note)
    c.line([(MARGIN + 220, bottom), (MARGIN + 250, bottom)], color=BLUE, dashed=True)
    c.text(MARGIN + 258, bottom, "vuelta: planos de masa de las dos caras", note)
    return c.render()
