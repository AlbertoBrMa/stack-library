"""Capítulo 26: descarga simulada de la lámpara de referencia, con una celda nueva y una gastada."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

SOC = [0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1]
OCV = [2.50, 3.30, 3.45, 3.55, 3.62, 3.68, 3.74, 3.82, 3.90, 3.98, 4.07, 4.12, 4.20]
V0, RD, R_LED, RAMAS = 2.75, 15.0, 47.0, 6


def ocv(soc: float) -> float:
    soc = min(max(soc, 0.0), 1.0)
    for k in range(1, len(SOC)):
        if soc <= SOC[k]:
            f = (soc - SOC[k - 1]) / (SOC[k] - SOC[k - 1])
            return OCV[k - 1] + f * (OCV[k] - OCV[k - 1])
    return OCV[-1]


def descarga(capacidad_ah: float, r0: float, horas: float) -> list[tuple[float, float]]:
    """(horas, mA) de la lámpara encendida durante `horas`, o hasta vaciar la celda."""
    dt = 30.0
    g = RAMAS / (R_LED + RD)
    soc, t, puntos = 1.0, 0.0, []
    while t <= horas * 3600 and soc > 0:
        v = (ocv(soc) + r0 * g * V0) / (1 + r0 * g)
        i = g * max(v - V0, 0.0)
        puntos.append((t / 3600, i * 1000))
        soc -= i * dt / 3600 / capacidad_ah
        t += dt
    return puntos


def draw() -> str:
    c = Canvas(680, 360)
    ax = Plot(70, 30, 560, 270, (0, 20), (0, 150))
    ax.frame(c, ticks([0, 4, 8, 12, 16, 20], unit="h"), ticks([0, 25, 50, 75, 100, 125, 150]),
             "tiempo encendida", "corriente total (mA)")
    ax.curve(c, [(0, 69.8), (20, 69.8)], color=MUTE, dashed=True)
    ax.label(c, 10, 62, "mitad de la corriente inicial, 70 mA", MUTE)
    ax.curve(c, descarga(2.0, 0.05, 20), color=BLUE)
    ax.curve(c, descarga(0.45, 0.35, 20), color=YEL)
    ax.label(c, 11, 118, "celda nueva: 2,0 Ah, 50 mΩ → 17,8 h", BLUE)
    ax.label(c, 9, 32, "celda degradada: 0,45 Ah, 350 mΩ → 4,1 h", YEL)
    return c.render()
