"""Capítulo 23: tensión en vacío frente a estado de carga de las tres químicas del modelo."""

from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

X0, X1 = 70, 520  # SoC = 0 y 100 %
Y0, Y1 = 330, 30  # 0,8 V y 4,4 V
V_MIN, V_MAX = 0.8, 4.4
SOC = (0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1)
CURVES = (
    (
        "ion de litio",
        BLUE,
        (2.50, 3.30, 3.45, 3.55, 3.62, 3.68, 3.74, 3.82, 3.90, 3.98, 4.07, 4.12, 4.20),
    ),
    (
        "LiFePO4",
        YEL,
        (2.50, 3.00, 3.15, 3.22, 3.26, 3.28, 3.29, 3.30, 3.31, 3.32, 3.34, 3.37, 3.60),
    ),
    ("NiMH", INK, (1.00, 1.15, 1.20, 1.23, 1.25, 1.26, 1.27, 1.28, 1.29, 1.31, 1.34, 1.37, 1.42)),
)
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)


def px(soc: float, v: float) -> tuple[float, float]:
    return X0 + soc * (X1 - X0), Y0 - (v - V_MIN) / (V_MAX - V_MIN) * (Y0 - Y1)


def axes(c: Canvas) -> None:
    for k in range(10):
        v = 0.8 + 0.4 * k
        y = px(0, v)[1]
        c.line([(X0, y), (X1, y)], color=MUTE, width=THIN, dashed=k > 0)
        c.text(
            X0 - 10,
            y,
            f"{v:.1f}".replace(".", ","),
            TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE),
        )
    for k in range(6):
        x = px(k / 5, V_MIN)[0]
        c.line([(x, Y0), (x, Y0 + 5)], color=MUTE, width=THIN)
        c.text(x, Y0 + 18, f"{20 * k} %", SMALL)
    c.line([(X0, Y0), (X0, Y1)], color=INK, width=THIN)
    c.text((X0 + X1) / 2, Y0 + 40, "estado de carga (SoC)", SMALL)
    c.text(X0 - 50, Y1 - 18, "OCV (V)", TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start"))


def draw() -> str:
    c = Canvas(X1 + 130, Y0 + 52)
    axes(c)
    for name, color, volts in CURVES:
        c.line([px(s, v) for s, v in zip(SOC, volts, strict=True)], color=color)
        x, y = px(1, volts[-1])
        c.text(x + 10, y, name, TextStyle(anchor="start", size=SMALL_SIZE, color=color))
    return c.render()
