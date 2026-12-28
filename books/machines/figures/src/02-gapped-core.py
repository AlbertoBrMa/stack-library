"""Capítulo 2: núcleo con entrehierro y su circuito magnético equivalente."""

from figures.mach_magnetic import UCore, coil, draw_core, flux_path, gap_mark
from figures.style import BLUE, INK, MUTE, PLAIN, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle


def _reluctance(c: Canvas, x: float, y: float, w: float, h: float, text: str, warm: bool) -> None:
    c.rect(x, y, w, h, tone=WARM if warm else PLAIN, radius=2)
    c.text(x + w + 10, y + h / 2, text, TextStyle(anchor="start"))


def draw() -> str:
    c = Canvas(680, 330)
    core = UCore(130, 30, 200, 150, 50, 100, gap=14, armature="i")
    draw_core(c, core)
    coil(c, core, "left", top=60, length=80, thickness=18, label="N espiras", label_side="left")
    flux_path(c, core)
    gap_mark(c, core, "right", "g")
    c.text(230, 270, "camino medio del hierro: l", TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(230, 288, "sección: A", TextStyle(size=SMALL_SIZE, color=MUTE))
    # El circuito equivalente: fuente de fmm, reluctancia del hierro y del entrehierro.
    x, top, bot = 440.0, 50.0, 250.0
    c.circle(x, 150, 20, fill="none", stroke=INK)
    c.text(x, 150, "N·i", TextStyle(size=SMALL_SIZE))
    c.line([(x, 130), (x, top), (570, top), (570, 70)])
    _reluctance(c, 560, 70, 20, 50, "R hierro", False)
    c.line([(570, 120), (570, 160)])
    _reluctance(c, 560, 160, 20, 50, "R entrehierro", True)
    c.line([(570, 210), (570, bot), (x, bot), (x, 170)])
    c.arrow([(490, top), (530, top)], color=BLUE)
    c.text(510, top - 14, "Φ", TextStyle(color=BLUE))
    c.text(520, 290, "fmm = Φ · (R hierro + R entrehierro)", TextStyle(size=SMALL_SIZE))
    return c.render()
