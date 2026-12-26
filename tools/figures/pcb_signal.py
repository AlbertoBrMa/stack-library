"""Señales rápidas en una placa: ondas en una línea de transmisión.

`bounce` calcula, con el diagrama de rebotes, la tensión en un extremo de una línea sin pérdidas
con terminaciones resistivas y un escalón con flanco lineal. Las gráficas se dibujan con
`plot_axes.Plot`.
"""

import math
from dataclasses import dataclass

MAX_BOUNCES = 400


def reflection(load: float, z0: float) -> float:
    """Coeficiente de reflexión de una carga resistiva (math.inf: circuito abierto)."""
    if math.isinf(load):
        return 1.0
    return (load - z0) / (load + z0)


def ramp(t: float, tr: float) -> float:
    """Escalón unitario que sube en línea recta de t = 0 a t = tr."""
    if t <= 0:
        return 0.0
    if tr <= 0 or t >= tr:
        return 1.0
    return t / tr


@dataclass(frozen=True)
class Line:
    """Generador de Thévenin (vs, rs) que excita una línea (z0, td) cargada con rl."""

    vs: float
    rs: float
    z0: float
    td: float
    rl: float
    tr: float

    def launched(self, t: float) -> float:
        return self.vs * self.z0 / (self.rs + self.z0) * ramp(t, self.tr)

    def far(self, t: float) -> float:
        g_s, g_l = reflection(self.rs, self.z0), reflection(self.rl, self.z0)
        total = 0.0
        for k in range(MAX_BOUNCES):
            delay = (2 * k + 1) * self.td
            if delay >= t:
                break
            total += (1 + g_l) * (g_l * g_s) ** k * self.launched(t - delay)
        return total

    def near(self, t: float) -> float:
        g_s, g_l = reflection(self.rs, self.z0), reflection(self.rl, self.z0)
        total = self.launched(t)
        for k in range(1, MAX_BOUNCES):
            delay = 2 * k * self.td
            if delay >= t:
                break
            total += (1 + g_s) * g_l**k * g_s ** (k - 1) * self.launched(t - delay)
        return total


class UnknownEndError(ValueError):
    def __init__(self, end: str) -> None:
        super().__init__(f"extremo desconocido: {end!r}")


def bounce(line: Line, t: float, *, end: str) -> float:
    """Tensión en el extremo `end` ("near" o "far") en el instante t."""
    if end == "near":
        return line.near(t)
    if end == "far":
        return line.far(t)
    raise UnknownEndError(end)
