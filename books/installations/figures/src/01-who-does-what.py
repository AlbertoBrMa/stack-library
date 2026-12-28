"""Capítulo 1: el procedimiento del artículo 18 del REBT, del papel a la conexión."""

import itertools

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTE, MUTED, PLAIN, WARM

X, W, H, STEP = 20, 440, 60, 76
STEPS = (
    ("documentación técnica", ["proyecto de un técnico titulado competente (umbrales ITC-BT-04)",
                               "o memoria técnica de diseño en el resto"], WARM),
    ("ejecución", ["empresa instaladora habilitada",
                   "con dirección de obra si hubo proyecto"], ACCENT),
    ("verificaciones previas", ["la empresa instaladora, según la ITC-BT-05"], ACCENT),
    ("inspección inicial", ["organismo de control, solo en los casos de la ITC-BT-05"], MUTED),
    ("certificado de instalación", ["lo emite la empresa instaladora"], ACCENT),
    ("registro", ["órgano competente de la comunidad autónoma, que lo diligencia"], PLAIN),
    ("conexión", ["la distribuidora, solo con el certificado diligenciado"], PLAIN),
)


def draw() -> str:
    d = BlockDiagram(720, 20 + STEP * len(STEPS))
    boxes = [d.box(X, 16 + k * STEP, W, H, title, lines, tone=tone)
             for k, (title, lines, tone) in enumerate(STEPS)]
    for a, b in itertools.pairwise(boxes):
        d.arrow(a.bottom(), b.top())
    owner = d.box(530, 16 + 2 * STEP, 170, 2 * STEP + H, "titular",
                  ["encarga el trabajo", "recibe las instrucciones", "y el esquema unifilar",
                   "mantiene la instalación", "sin modificarla", "por su cuenta"])
    first, cert = boxes[0].right(), boxes[4].right()
    d.arrow(owner.top(), (owner.top()[0], first[1]), first, color=MUTE, dashed=True)
    d.arrow(cert, (owner.left()[0], cert[1]), color=MUTE, dashed=True)
    return d.svg()
