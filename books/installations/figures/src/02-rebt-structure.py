"""Capítulo 2: de la Ley de Industria a las normas, especificaciones y guías."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, FONT_SIZE, MUTE, MUTED, PLAIN, SMALL_SIZE, WARM
from figures.svg import TextStyle

W = 760
CHILD_W, CHILD_H, CHILD_Y = 230, 96, 262
CHILDREN = (
    ("normas UNE", ["citadas por número", "listadas con su edición", "en la ITC-BT-02",
                    "de pago"], PLAIN),
    ("especificaciones particulares", ["de las distribuidoras (art. 14)",
                                       "aprobadas por la Administración",
                                       "obligatorias en su ámbito", "p. ej. NRZ002, NRZ103"],
     WARM),
    ("Guías Técnicas de Aplicación", ["del Ministerio", "no vinculantes (art. 29)",
                                      "ejemplos y criterios", "de interpretación"], PLAIN),
)
REFORM = ("proyecto de reforma", ["TRIS 2025/0417/ES", "notificado a la Comisión", "sin publicar",
                                 "en el BOE"])


def draw() -> str:
    d = BlockDiagram(W, CHILD_Y + CHILD_H + 20)
    law = d.box(170, 16, 300, 64, "Ley 21/1992 de Industria",
                ["art. 12: reglamentos de seguridad industrial"])
    rd = d.box(130, 128, 380, 80, "Real Decreto 842/2002: REBT",
               ["29 artículos y 52 ITC (ITC-BT-01 a 52)", "obligatorios"], tone=ACCENT)
    d.arrow(law.bottom(), rd.top())
    d.label(law.bottom()[0] + 8, 104, "habilita", anchor="start")
    for k, (title, lines, tone) in enumerate(CHILDREN):
        x = 20 + k * (CHILD_W + 16)
        child = d.box(x, CHILD_Y, CHILD_W, CHILD_H, title, lines, tone=tone)
        start = rd.bottom(0.2 + 0.3 * k)
        mid = (start[1] + CHILD_Y) / 2
        d.arrow(start, (start[0], mid), (child.top()[0], mid), child.top())
    x, y, w, h = 560, 120, 180, 96
    d.canvas.rect(x, y, w, h, tone=MUTED, dashed=True)
    title, lines = REFORM
    d.canvas.text(x + w / 2, y + 20, title, TextStyle(weight="600", color=MUTE))
    for k, line in enumerate(lines):
        d.canvas.text(x + w / 2, y + 22 + FONT_SIZE + k * (SMALL_SIZE + 4), line,
                      TextStyle(size=SMALL_SIZE, color=MUTE))
    d.arrow((x, rd.right()[1]), rd.right(), color=MUTE, dashed=True)
    return d.svg()
