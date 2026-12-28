"""Capítulo 5: un conductor aislado H07Z1-K y un cable RZ1-K 3G2,5, en corte y a escala."""

from figures.inst_cables import insulated_core, sheathed_cable
from figures.inst_model_cables import RZ1K_3G_OUTER, RZ1K_XLPE_MM, WIRES
from figures.plot_axes import decimal
from figures.style import BG, BLUE_BG, MUTE, SMALL_SIZE, THIN, YEL_BG
from figures.svg import Canvas, TextStyle

SCALE = 11.0                    # px por mm
SECTION = 2.5
WIRE = WIRES[SECTION]
RZ1K_OUTER = RZ1K_3G_OUTER[SECTION]
TITLE = TextStyle(size=14, weight="bold")
NOTE = TextStyle(anchor="start", size=SMALL_SIZE)
MUTED = TextStyle(size=SMALL_SIZE, color=MUTE)


def _callout(c: Canvas, start: tuple[float, float], end: tuple[float, float], text: str) -> None:
    """Línea de llamada desde un punto del corte hasta su rótulo, a la izquierda o a la derecha."""
    c.line([start, end], color=MUTE, width=THIN)
    c.circle(*start, 2, fill=MUTE)
    if end[0] < start[0]:
        c.text(end[0] - 4, end[1], text, TextStyle(anchor="end", size=SMALL_SIZE))
    else:
        c.text(end[0] + 4, end[1], text, NOTE)


def _mm(value: float) -> str:
    return f"{decimal(value, 1)} mm"


def _single(c: Canvas) -> None:
    x1, y1 = 60.0, 140.0
    c.text(x1 + 40, 30, f"H07Z1-K 1\N{MULTIPLICATION SIGN}{decimal(SECTION)}", TITLE)
    c.text(x1 + 40, 50, "unipolar, sin cubierta", MUTED)
    outer = insulated_core(c, x1, y1, WIRE.conductor_mm, WIRE.insulation_mm, SCALE)
    _callout(c, (x1 + 4, y1 - 4), (x1 + 45, y1 - 50), f"conductor: {_mm(WIRE.conductor_mm)}")
    _callout(c, (x1 + outer - 3, y1 + 3), (x1 + 45, y1 + 50),
             f"aislamiento Z1: {_mm(WIRE.insulation_mm)}")
    c.text(x1 + 40, 230, f"Ø {_mm(WIRE.outer_mm)}", MUTED)


def draw() -> str:
    c = Canvas(640, 305)
    _single(c)
    x2, y2 = 455.0, 150.0
    c.text(x2, 30, f"RZ1-K 3G{decimal(SECTION)}", TITLE)
    c.text(x2, 50, "0,6/1 kV, con cubierta", MUTED)
    centres = sheathed_cable(c, x2, y2, RZ1K_OUTER, WIRE.conductor_mm, RZ1K_XLPE_MM, 3, SCALE,
                             fills=(BLUE_BG, BG, YEL_BG))
    targets = ((x2 + 110, y2 - 75), (x2 + 110, y2 + 15), (x2 - 90, y2 + 72))
    for (cx, cy), name, end in zip(centres, ("fase", "neutro", "protección"), targets,
                                   strict=True):
        _callout(c, (cx, cy), end, name)
    _callout(c, (x2 - 40, y2 + 47), (x2 - 90, y2 + 108), "cubierta Z1")
    _callout(c, (x2, y2 + 40), (x2 + 110, y2 + 70), "relleno")
    c.text(x2, 288, f"Ø {_mm(RZ1K_OUTER)}; aislamiento XLPE de {_mm(RZ1K_XLPE_MM)}", MUTED)
    return c.render()
