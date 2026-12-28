"""Capítulo 6: el mismo circuito de 2,5 mm² en seis métodos de instalación, con su Iz."""

from figures.inst_cables import insulated_core, sheathed_cable
from figures.inst_model_cables import MAX_TEMP, WIRES, resistance, table_iz
from figures.plot_axes import decimal
from figures.style import BG, MUTE, SMALL_SIZE, THIN, WARM, Tone
from figures.svg import Canvas, TextStyle

SCALE = 4.0                     # px por mm
WIRE = WIRES[2.5]
CABLE_OUTER = 10.6              # mm, RZ1-K 2x2,5 (ficha de Prysmian)
TUBE_R = 30.0                   # px, radio del tubo dibujado
PANEL_W, PANEL_H = 210.0, 205.0
TITLE = TextStyle(size=14, weight="bold")
SMALL = TextStyle(size=SMALL_SIZE)
MUTED = TextStyle(size=SMALL_SIZE, color=MUTE)
CORNER = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
BRICK = Tone(BG, MUTE)
# (método, descripción en dos líneas, entorno, cable con cubierta)
PANELS = (
    ("A2", "cable en tubo", "pared con aislante", "aislante", True),
    ("A1", "conductores en tubo", "pared con aislante", "aislante", False),
    ("B2", "cable en tubo", "empotrado en obra", "obra", True),
    ("B1", "conductores en tubo", "empotrado en obra", "obra", False),
    ("C", "cable sobre la pared", "grapado, sin tubo", "pared", True),
    ("E", "cable en bandeja", "perforada, al aire", "bandeja", True),
)


def _rth(method: str) -> float:
    """Resistencia térmica que implica la tabla A: (70 - 40)/(2·Iz²·R'(70 °C)), en K·m/W."""
    iz = table_iz(2.5, method, 2, "PVC")
    r_m = resistance(WIRE.r20_ohm_km, MAX_TEMP["PVC"]) / 1000
    return (MAX_TEMP["PVC"] - 40) / (2 * iz**2 * r_m)


def _circuit(c: Canvas, cx: float, cy: float, sheathed: bool) -> None:
    if sheathed:
        sheathed_cable(c, cx, cy, CABLE_OUTER, WIRE.conductor_mm, 0.7, 2, SCALE)
        return
    r = WIRE.outer_mm / 2 * SCALE
    for dx in (-r, r):
        insulated_core(c, cx + dx, cy + 6, WIRE.conductor_mm, WIRE.insulation_mm, SCALE)


def _surroundings(c: Canvas, x: float, y: float, cx: float, cy: float, kind: str) -> None:
    """Pared (con aislante o de obra), pared lisa o bandeja alrededor del circuito."""
    if kind in {"aislante", "obra"}:
        c.rect(x + 25, y + 55, PANEL_W - 50, 90, tone=WARM if kind == "aislante" else BRICK,
               radius=2, width=THIN)
        c.circle(cx, cy, TUBE_R, fill=BG, stroke=MUTE)
        name = "aislante térmico" if kind == "aislante" else "ladrillo o yeso"
        c.text(x + 31, y + 135, name, CORNER)
    elif kind == "pared":
        c.rect(x + 25, y + 55, 30, 90, tone=BRICK, radius=2, width=THIN)
        c.text(x + 40, y + 100, "pared", MUTED, rotate=-90)
    else:
        for k in range(7):
            left = x + 40 + k * 20
            c.line([(left, cy + 25), (left + 13, cy + 25)], color=MUTE, width=3)


def draw() -> str:
    c = Canvas(3 * PANEL_W + 10, 2 * PANEL_H + 10)
    for k, (method, line1, line2, kind, sheathed) in enumerate(PANELS):
        x = 5 + (k % 3) * PANEL_W
        y = 5 + (k // 3) * PANEL_H
        c.rect(x + 4, y + 4, PANEL_W - 8, PANEL_H - 8, tone=Tone(BG, MUTE), width=THIN)
        c.text(x + 22, y + 22, method, TextStyle(anchor="start", size=16, weight="bold"))
        c.text(x + PANEL_W / 2 + 15, y + 18, line1, SMALL)
        c.text(x + PANEL_W / 2 + 15, y + 34, line2, MUTED)
        cx = x + 55 + CABLE_OUTER / 2 * SCALE if kind == "pared" else x + PANEL_W / 2
        cy = y + 100
        _surroundings(c, x, y, cx, cy, kind)
        _circuit(c, cx, cy, sheathed)
        iz = table_iz(2.5, method, 2, "PVC")
        c.text(x + PANEL_W / 2, y + 165, f"Iz = {decimal(iz)} A", TITLE)
        rth = decimal(round(_rth(method), 1), 1)
        c.text(x + PANEL_W / 2, y + 185, f"Rth \N{ALMOST EQUAL TO} {rth} K·m/W", MUTED)
    return c.render()
