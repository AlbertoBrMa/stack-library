"""Ejemplos de la parte V de *Cálculo* que salen en varias figuras: única fuente de sus números.

- La placa de los capítulos 21 y 22: T(x, y) = 25 + 40·exp(-(x² + 2y²)/4) °C, con x e y en cm.
- El cuenco del descenso de gradiente del capítulo 22: f(x, y) = (x² + 10y²)/2, desde (10, 1).
- El reparto de 1 A entre 2 Ω y 3 Ω en paralelo del capítulo 22 (multiplicadores de Lagrange).
Si un capítulo cambia uno de estos datos, se cambia aquí y se regeneran las figuras.
"""

import math
from dataclasses import dataclass
from typing import Final

type Point2 = tuple[float, float]

T_AMBIENT: Final = 25.0      # °C
T_RISE: Final = 40.0         # °C sobre el ambiente en el centro
SPREAD: Final = 4.0          # cm²
Y_WEIGHT: Final = 2.0        # la temperatura cae antes a lo largo de y
PLATE_POINT: Final = (1.2, -0.6)

BOWL_CURVATURE: Final = (1.0, 10.0)
BOWL_START: Final = (10.0, 1.0)

R1: Final = 2.0              # Ω
R2: Final = 3.0              # Ω
I_TOTAL: Final = 1.0         # A


def temperature(x: float, y: float) -> float:
    return T_AMBIENT + T_RISE * math.exp(-(x * x + Y_WEIGHT * y * y) / SPREAD)


def temperature_gradient(x: float, y: float) -> Point2:
    factor = T_RISE * math.exp(-(x * x + Y_WEIGHT * y * y) / SPREAD)
    return -2 * x / SPREAD * factor, -2 * Y_WEIGHT * y / SPREAD * factor


def temperature_hessian(x: float, y: float) -> tuple[Point2, Point2]:
    """Segundas derivadas de la temperatura de la placa, en K/cm² (la usa *Álgebra lineal* 17)."""
    e = T_RISE * math.exp(-(x * x + Y_WEIGHT * y * y) / SPREAD)
    gx, gy = 2 * x / SPREAD, 2 * Y_WEIGHT * y / SPREAD
    return ((e * (gx * gx - 2 / SPREAD), e * gx * gy),
            (e * gx * gy, e * (gy * gy - 2 * Y_WEIGHT / SPREAD)))


def isotherm_axes(level: float) -> Point2:
    """Semiejes en x y en y de la isoterma `level` (una elipse): x² + 2y² = -4·ln((T - 25)/40)."""
    radius2 = -SPREAD * math.log((level - T_AMBIENT) / T_RISE)
    return math.sqrt(radius2), math.sqrt(radius2 / Y_WEIGHT)


def bowl(x: float, y: float) -> float:
    cx, cy = BOWL_CURVATURE
    return (cx * x * x + cy * y * y) / 2


def bowl_gradient(p: Point2) -> Point2:
    return BOWL_CURVATURE[0] * p[0], BOWL_CURVATURE[1] * p[1]


@dataclass(frozen=True)
class Momentum:
    """Paso y coeficiente de inercia del método del momento (0 es el descenso sin inercia)."""

    step: float
    beta: float = 0.0


def descent_path(settings: Momentum, steps: int, start: Point2 = BOWL_START) -> list[Point2]:
    """Puntos del descenso de gradiente sobre el cuenco: v ← βv - η∇f, x ← x + v."""
    path = [start]
    vx, vy = 0.0, 0.0
    for _ in range(steps):
        x, y = path[-1]
        gx, gy = bowl_gradient((x, y))
        vx, vy = settings.beta * vx - settings.step * gx, settings.beta * vy - settings.step * gy
        path.append((x + vx, y + vy))
    return path


def losses(i1: float, i2: float) -> float:
    """Potencia disipada en las dos resistencias, en W."""
    return R1 * i1 * i1 + R2 * i2 * i2


def best_split() -> Point2:
    """El reparto de mínimas pérdidas, que es el del divisor de corriente."""
    return I_TOTAL * R2 / (R1 + R2), I_TOTAL * R1 / (R1 + R2)


__all__ = [
    "BOWL_START",
    "I_TOTAL",
    "PLATE_POINT",
    "R1",
    "R2",
    "Momentum",
    "best_split",
    "bowl",
    "bowl_gradient",
    "descent_path",
    "isotherm_axes",
    "losses",
    "temperature",
    "temperature_gradient",
    "temperature_hessian",
]
