"""Capítulo 24: carga CC/CV de la celda de ion de litio del modelo del capítulo 23."""

from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

X0, X1 = 70, 560  # 0 y 150 min
T_MAX = 150.0
TOP = (30, 190)  # panel de la tensión: 4,4 V arriba y 3,2 V abajo
BOTTOM = (240, 400)  # panel de la corriente: 2 A arriba y 0 abajo
SOC = (0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1)
OCV = (2.50, 3.30, 3.45, 3.55, 3.62, 3.68, 3.74, 3.82, 3.90, 3.98, 4.07, 4.12, 4.20)
CAP, R0, R1, C1 = 3.35 * 3600, 0.035, 0.025, 1200.0
I_CC, V_CV, I_FIN = 1.625, 4.20, 0.065
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)
LEFT = TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE)


def ocv(soc: float) -> float:
    for k in range(len(SOC) - 1):
        if soc <= SOC[k + 1]:
            return OCV[k] + (soc - SOC[k]) / (SOC[k + 1] - SOC[k]) * (OCV[k + 1] - OCV[k])
    return OCV[-1]


def simulate() -> list[tuple[float, float, float, float]]:
    """(minutos, tensión, corriente, SoC) cada 10 s, con el modelo del capítulo 23."""
    soc, v1, t, out = 0.05, 0.0, 0.0, []
    while True:
        i = min(I_CC, (V_CV - ocv(soc) - v1) / R0)
        out.append((t / 60, ocv(soc) + v1 + i * R0, i, soc))
        if i < I_FIN:
            return out
        for _ in range(10):
            i = min(I_CC, (V_CV - ocv(soc) - v1) / R0)
            soc += i / CAP
            v1 += (i - v1 / R1) / C1
        t += 10


def x(t: float) -> float:
    return X0 + t / T_MAX * (X1 - X0)


def y(value: float, lo: float, hi: float, panel: tuple[int, int]) -> float:
    return panel[1] - (value - lo) / (hi - lo) * (panel[1] - panel[0])


def grid(
    c: Canvas, panel: tuple[int, int], ticks: list[tuple[float, str]], lo: float, hi: float
) -> None:
    for k, (value, text) in enumerate(ticks):
        yy = y(value, lo, hi, panel)
        c.line([(X0, yy), (X1, yy)], color=MUTE, width=THIN, dashed=k > 0)
        c.text(X0 - 10, yy, text, LEFT)
    c.line([(X0, panel[0]), (X0, panel[1])], color=INK, width=THIN)


def draw() -> str:
    data = simulate()
    t_cv = next(t for t, _, i, _ in data if i < I_CC - 1e-6)
    c = Canvas(X1 + 90, BOTTOM[1] + 52)
    grid(
        c,
        TOP,
        [(3.2 + 0.2 * k, f"{3.2 + 0.2 * k:.1f}".replace(".", ",")) for k in range(7)],
        3.2,
        4.4,
    )
    grid(c, BOTTOM, [(0.5 * k, f"{0.5 * k:.1f}".replace(".", ",")) for k in range(5)], 0, 2)
    for k in range(5):
        c.text(
            X1 + 8,
            y(0.5 * k, 0, 2, BOTTOM),
            f"{25 * k} %",
            TextStyle(anchor="start", size=SMALL_SIZE, color=YEL),
        )
    for k in range(6):
        c.line([(x(30 * k), BOTTOM[1]), (x(30 * k), BOTTOM[1] + 5)], color=MUTE, width=THIN)
        c.text(x(30 * k), BOTTOM[1] + 18, str(30 * k), SMALL)
    c.text((X0 + X1) / 2, BOTTOM[1] + 40, "tiempo (min)", SMALL)
    c.text(
        X0 - 50,
        TOP[0] - 16,
        "tensión en bornes (V)",
        TextStyle(size=SMALL_SIZE, color=BLUE, anchor="start"),
    )
    c.text(
        X0 - 50,
        BOTTOM[0] - 16,
        "corriente (A)",
        TextStyle(size=SMALL_SIZE, color=INK, anchor="start"),
    )
    c.text(
        X1 + 50,
        BOTTOM[0] - 16,
        "estado de carga",
        TextStyle(size=SMALL_SIZE, color=YEL, anchor="end"),
    )
    c.line([(x(t), y(v, 3.2, 4.4, TOP)) for t, v, _, _ in data], color=BLUE)
    c.line([(x(t), y(i, 0, 2, BOTTOM)) for t, _, i, _ in data], color=INK)
    c.line([(x(t), y(2 * s, 0, 2, BOTTOM)) for t, _, _, s in data], color=YEL)
    t_end = data[-1][0]
    for t in (t_cv, t_end):
        c.line([(x(t), TOP[0]), (x(t), BOTTOM[1])], color=MUTE, width=THIN, dashed=True)
    c.text((X0 + x(t_cv)) / 2, TOP[0] + 14, "CC: 1,625 A", SMALL)
    c.text((x(t_cv) + x(t_end)) / 2, TOP[0] + 14, "CV: 4,2 V", SMALL)
    c.text(
        x(t_end) + 6,
        y(0.2, 0, 2, BOTTOM),
        "65 mA: fin",
        TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE),
    )
    return c.render()
