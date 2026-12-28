"""Puntos en un plano girado, con el ángulo matemático (0° a la derecha, positivo en sentido
antihorario) aunque el eje y del SVG crezca hacia abajo.

`direction` da el vector unitario de un ángulo; `polar`, el punto a una distancia y un ángulo de
un centro, y `rotated`, el punto de unos ejes girados (a lo largo de una dirección y de través),
para dibujar piezas con el eje en cualquier dirección, como una bobina radial.
"""

import math

from figures.svg import Point


def direction(angle_deg: float) -> Point:
    """Vector unitario en la dirección `angle_deg`, en coordenadas del SVG (y hacia abajo)."""
    a = math.radians(angle_deg)
    return math.cos(a), -math.sin(a)


def rotated(center: Point, angle_deg: float, along: float, across: float) -> Point:
    """Punto a `along` píxeles en la dirección `angle_deg` y `across` píxeles a su derecha."""
    ux, uy = direction(angle_deg)
    vx, vy = -uy, ux
    return center[0] + ux * along + vx * across, center[1] + uy * along + vy * across


def polar(center: Point, length: float, angle_deg: float) -> Point:
    """Punto a `length` píxeles de `center` en la dirección `angle_deg`."""
    return rotated(center, angle_deg, length, 0.0)


__all__ = ["direction", "polar", "rotated"]
