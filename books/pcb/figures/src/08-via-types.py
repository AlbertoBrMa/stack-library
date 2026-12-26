"""Capítulo 8: vías pasante, ciega, enterrada y microvía en una placa de cuatro capas."""

from figures.pcb_copper import COPPER, Layer, stackup
from figures.style import BG, MUTE, SMALL_SIZE, THIN, YEL, YEL_BG, Tone
from figures.svg import Canvas, TextStyle

X = 40
WIDTH = 560
TOP = 60
LAYERS = [
    Layer("", "", 10, copper=True),
    Layer("", "", 24, copper=False),
    Layer("", "", 7, copper=True),
    Layer("", "", 90, copper=False),
    Layer("", "", 7, copper=True),
    Layer("", "", 24, copper=False),
    Layer("", "", 10, copper=True),
]
WALL = 5.0
SMALL = TextStyle(size=SMALL_SIZE)


def boundaries() -> list[float]:
    """La y de arriba de cada capa y el fondo de la placa."""
    ys: list[float] = [TOP]
    for layer in LAYERS:
        ys.append(ys[-1] + layer.height)
    return ys


def gap(c: Canvas, x: float, y: float, h: float, w: float) -> None:
    """Hueco en una capa de cobre (antipad o zona sin cobre alrededor del taladro)."""
    c.rect(x - w / 2, y, w, h, tone=Tone(YEL_BG, YEL_BG), radius=0, width=0)


def via(c: Canvas, x: float, y0: float, y1: float, drill: float, label: str) -> None:
    c.rect(x - drill / 2 - WALL, y0, WALL, y1 - y0, tone=COPPER, radius=0, width=0)
    c.rect(x + drill / 2, y0, WALL, y1 - y0, tone=COPPER, radius=0, width=0)
    c.rect(x - drill / 2, y0, drill, y1 - y0, tone=Tone(BG, BG), radius=0, width=0)
    c.text(x, TOP - 30, label, SMALL)


def draw() -> str:
    c = Canvas(640, 300)
    ys = boundaries()
    stackup(c, X, TOP, WIDTH, LAYERS)
    for name, k in (("L1", 0), ("L2", 2), ("L3", 4), ("L4", 6)):
        c.text(X - 8, (ys[k] + ys[k + 1]) / 2, name, TextStyle(anchor="end", size=SMALL_SIZE))
    # Antipad: la vía pasante no toca L3; la ciega y la micro no tocan nada más.
    gap(c, 120, ys[4], LAYERS[4].height, 60)
    via(c, 120, ys[0], ys[7], 26, "pasante")
    via(c, 260, ys[0], ys[3], 26, "ciega (L1\N{EN DASH}L2)")
    via(c, 400, ys[2], ys[5], 26, "enterrada (L2\N{EN DASH}L3)")
    c.polygon([(510, ys[0]), (540, ys[0]), (532, ys[3]), (518, ys[3])], fill=YEL, stroke=YEL)
    c.polygon([(516, ys[0]), (534, ys[0]), (528, ys[2]), (522, ys[2])], fill=BG)
    c.text(525, TOP - 30, "microvía (láser)", SMALL)
    bottom = ys[7]
    muted = TextStyle(size=SMALL_SIZE, color=MUTE)
    c.line([(107, bottom + 14), (133, bottom + 14)], color=MUTE, width=THIN)
    c.text(120, bottom + 28, "taladro", muted)
    c.line([(150, ys[4] + 4), (190, ys[4] + 40)], color=MUTE, width=THIN)
    c.text(
        196,
        ys[4] + 48,
        "antipad: L3 no toca la vía",
        TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE),
    )
    c.line([(100, ys[1] + 12), (70, bottom + 40)], color=MUTE, width=THIN)
    c.text(
        40,
        bottom + 52,
        "barril de cobre, unas 20 \N{MICRO SIGN}m de pared",
        TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE),
    )
    return c.render()
