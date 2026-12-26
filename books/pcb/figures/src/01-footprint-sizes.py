"""Capítulo 1: patios y almohadillas de cuatro huellas de resistencia de KiCad 10, a escala.

Las cotas salen de los ficheros .kicad_mod de las bibliotecas oficiales de KiCad 10:
R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal, R_0805_2012Metric, R_0603_1608Metric y
R_0402_1005Metric (centro de cada almohadilla, su tamaño y el rectángulo del patio).
"""

from dataclasses import dataclass

from figures.pcb_copper import COPPER
from figures.style import BG, INK, MUTE, SMALL_SIZE, THIN, Tone
from figures.svg import Canvas, TextStyle

SCALE = 40.0  # píxeles por milímetro
COURTYARD = Tone("none", MUTE)
HOLE = Tone(BG, BG)


@dataclass(frozen=True)
class Footprint:
    name: str
    court: tuple[float, float, float, float]  # x0, y0, x1, y1 en mm, respecto a la patilla 1
    pads: tuple[float, ...]  # x del centro de cada almohadilla
    size: tuple[float, float]
    drill: float = 0.0


FOOTPRINTS = (
    Footprint("axial 0207, 7,62 mm", (-1.05, -1.5, 8.67, 1.5), (0.0, 7.62), (1.6, 1.6), 0.8),
    Footprint("0805 (2012)", (-1.68, -0.95, 1.68, 0.95), (-0.9125, 0.9125), (1.025, 1.4)),
    Footprint("0603 (1608)", (-1.48, -0.73, 1.48, 0.73), (-0.825, 0.825), (0.8, 0.95)),
    Footprint("0402 (1005)", (-0.93, -0.47, 0.93, 0.47), (-0.51, 0.51), (0.54, 0.64)),
)


def footprint(c: Canvas, fp: Footprint, left: float, mid: float) -> float:
    """Dibuja la huella con el borde izquierdo del patio en `left`; devuelve su borde derecho."""
    x0, y0, x1, y1 = fp.court

    def px(x: float) -> float:
        return left + (x - x0) * SCALE

    c.rect(px(x0), mid + y0 * SCALE, (x1 - x0) * SCALE, (y1 - y0) * SCALE,
           tone=COURTYARD, radius=0, width=THIN, dashed=True)
    w, h = fp.size[0] * SCALE, fp.size[1] * SCALE
    for x in fp.pads:
        if fp.drill:
            c.circle(px(x), mid, w / 2, fill=COPPER.fill)
            c.circle(px(x), mid, fp.drill * SCALE / 2, fill=HOLE.fill)
        else:
            c.rect(px(x) - w / 2, mid - h / 2, w, h, tone=COPPER, radius=3, width=0)
    area = (x1 - x0) * (y1 - y0)
    times = "\N{MULTIPLICATION SIGN}"
    label = f"{fp.name}: {x1 - x0:.2f} {times} {y1 - y0:.2f} mm, {area:.1f} mm²"
    label = label.replace(".", ",")
    c.text(px(x0), mid + y0 * SCALE - 14, label, TextStyle(size=SMALL_SIZE, anchor="start"))
    return px(x1)


def draw() -> str:
    c = Canvas(460, 490)
    for fp, mid in zip(FOOTPRINTS, (125, 255, 350, 440), strict=True):
        footprint(c, fp, 20, mid)
    ruler_y = 450
    x0, x1 = 230.0, 230.0 + 5 * SCALE
    c.line([(x0, ruler_y), (x1, ruler_y)], color=INK)
    for k in range(6):
        x = x0 + k * SCALE
        c.line([(x, ruler_y - (6 if k % 5 else 9)), (x, ruler_y)], color=INK, width=THIN)
    c.text((x0 + x1) / 2, ruler_y + 14, "5 mm", TextStyle(size=SMALL_SIZE))
    c.text(20, 20, "Patio (línea discontinua) y almohadillas, a escala",
           TextStyle(anchor="start", weight="600"))
    return c.render()
