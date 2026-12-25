"""Capítulo 13: ganancia ideal del buck, del boost y del buck-boost frente al ciclo de trabajo."""

from collections.abc import Callable

from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

X0, X1 = 70, 560  # D = 0 y D = 1
Y0, Y1 = 350, 50  # ganancia 0 y 6
G_MAX = 6.0
LOSS = 0.01  # resistencia de pérdidas / resistencia de carga del boost real
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)


def px(d: float, g: float) -> tuple[float, float]:
    return X0 + d * (X1 - X0), Y0 - min(g, G_MAX) / G_MAX * (Y0 - Y1)


def curve(c: Canvas, f: Callable[[float], float], color: str, *, dashed: bool = False) -> None:
    pts = []
    for k in range(0, 991):
        d = k / 1000
        g = f(d)
        pts.append(px(d, g))
        if g >= G_MAX:
            break
    c.line(pts, color=color, dashed=dashed)


def boost_real(d: float) -> float:
    off = 1 - d
    return 1 / off / (1 + LOSS / off**2)


def draw() -> str:
    c = Canvas(X1 + 160, Y0 + 50)
    for g in range(7):
        y = px(0, g)[1]
        c.line([(X0, y), (X1, y)], color=MUTE, width=THIN, dashed=g > 0)
        c.text(X0 - 10, y, str(g), TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE))
    for k in range(6):
        x = px(k / 5, 0)[0]
        c.line([(x, Y0), (x, Y0 + 5)], color=MUTE, width=THIN)
        c.text(x, Y0 + 18, f"{k / 5:.1f}".replace(".", ","), SMALL)
    c.line([(X0, Y0), (X0, Y1)], color=INK, width=THIN)
    c.text((X0 + X1) / 2, Y0 + 40, "ciclo de trabajo D", SMALL)
    c.text(X0 - 30, Y1 - 18, "Vsal/Vin", TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start"))
    curve(c, lambda d: d, INK)
    curve(c, lambda d: 1 / (1 - d), BLUE)
    curve(c, lambda d: d / (1 - d), YEL)
    curve(c, boost_real, BLUE, dashed=True)
    label = TextStyle(anchor="start", size=SMALL_SIZE)
    c.text(px(1, 1)[0] + 8, px(1, 1)[1], "buck: D", label)
    c.text(
        px(0.9, 6)[0] + 8,
        Y1 + 16,
        "boost: 1/(1 \N{MINUS SIGN} D)",
        TextStyle(anchor="start", size=SMALL_SIZE, color=BLUE),
    )
    c.text(
        px(0.9, 6)[0] + 8,
        Y1 + 34,
        "buck-boost: D/(1 \N{MINUS SIGN} D)",
        TextStyle(anchor="start", size=SMALL_SIZE, color=YEL),
    )
    xr, yr = px(0.95, boost_real(0.95))
    c.text(X1 + 8, yr + 8, "boost con", TextStyle(anchor="start", size=SMALL_SIZE, color=BLUE))
    c.text(X1 + 8, yr + 24, "pérdidas", TextStyle(anchor="start", size=SMALL_SIZE, color=BLUE))
    c.line([(xr, yr), (X1 + 4, yr + 14)], color=BLUE, width=THIN)
    return c.render()
