"""Modelos de electrostática de *Electromagnetismo y ondas* (capítulos 5 a 8).

Cargas puntuales en un plano y la hoja conductora de la práctica del capítulo 7 (el coaxial de
referencia está en `em_model_coax`). Son la única fuente de los números de las figuras de esos
capítulos: si cambia un dato en un capítulo, se cambia aquí y se regeneran las figuras.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from functools import cache
from typing import Final

from figures.em_fields import ScalarField, Vec, VectorField
from figures.em_model_constants import K_COULOMB

# Hoja conductora del capítulo 7: A4 apaisada con dos electrodos circulares en el centro.
SHEET_W: Final = 0.297             # m
SHEET_H: Final = 0.21              # m
SHEET_SPACING: Final = 0.08        # m entre los centros de los electrodos
SHEET_ELECTRODE_R: Final = 0.005   # m, radio de cada electrodo
SHEET_V0: Final = 5.0              # V del electrodo izquierdo (el derecho, a 0 V)
SHEET_IMAGES: Final = 10           # celdas de imágenes por lado (ver sheet_potential)


@dataclass(frozen=True)
class Charge:
    """Carga puntual q (C) en el punto (x, y) del plano z = 0."""

    q: float
    x: float
    y: float


def point_field(charges: Sequence[Charge]) -> VectorField:
    """Campo (V/m) en el plano z = 0 de cargas puntuales de ese mismo plano (Coulomb en 3D)."""
    def field(x: float, y: float) -> Vec:
        ex = ey = 0.0
        for ch in charges:
            dx, dy = x - ch.x, y - ch.y
            r3 = math.hypot(dx, dy) ** 3
            if r3 == 0:
                return math.inf, math.inf
            ex += K_COULOMB * ch.q * dx / r3
            ey += K_COULOMB * ch.q * dy / r3
        return ex, ey
    return field


def point_potential(charges: Sequence[Charge]) -> ScalarField:
    """Potencial (V, cero en el infinito) en el plano z = 0; infinito encima de una carga."""
    def potential(x: float, y: float) -> float:
        total = 0.0
        for ch in charges:
            r = math.hypot(x - ch.x, y - ch.y)
            if r == 0:
                return math.inf
            total += K_COULOMB * ch.q / r
        return total
    return potential


def _images(p0: float, side: float, cells: int) -> list[float]:
    """Posiciones de las imágenes de p0 entre dos bordes que no dejan salir la corriente.

    El corte es simétrico respecto al centro: la suma de logaritmos de una red infinita de
    hilos depende del orden de la suma, y un corte asimétrico añade un campo uniforme falso.
    """
    direct = [p0 + 2 * k * side for k in range(-cells, cells + 1)]
    mirrored = [-p0 + (2 * k + 1) * side for k in range(-cells, cells)]
    return direct + mirrored


def _sheet_log(x: float, y: float, cells: int) -> float:
    centre = math.sqrt((SHEET_SPACING / 2) ** 2 - SHEET_ELECTRODE_R**2)
    total = 0.0
    for sign, x0 in ((1, -centre), (-1, centre)):
        for xi in _images(x0, SHEET_W, cells):
            for yi in _images(0.0, SHEET_H, cells):
                total -= sign * math.log(math.hypot(x - xi, y - yi))
    return total


@cache
def _sheet_edge(cells: int) -> float:
    return _sheet_log(-SHEET_SPACING / 2 + SHEET_ELECTRODE_R, 0.0, cells)


def on_electrode(x: float, y: float) -> bool:
    """Cierto dentro de uno de los dos electrodos de la hoja (ahí el modelo no vale)."""
    return any(math.hypot(x - cx, y) < SHEET_ELECTRODE_R
               for cx in (-SHEET_SPACING / 2, SHEET_SPACING / 2))


def sheet_potential(x: float, y: float, cells: int = SHEET_IMAGES) -> float:
    """Potencial (V) en la hoja A4 del capítulo 7, con el origen en su centro.

    `cells` son las celdas de imágenes por lado. Entre los electrodos el resultado no cambia
    más de 1 mV al añadir celdas; cerca de los bordes converge despacio (como 1/celdas): con 10
    celdas se aparta unos 4 mV del de 30.
    Dentro de un electrodo devuelve NaN, para que las isolíneas no entren en él.
    """
    if on_electrode(x, y):
        return math.nan
    return SHEET_V0 * (0.5 + 0.5 * _sheet_log(x, y, cells) / _sheet_edge(cells))


__all__ = [
    "SHEET_ELECTRODE_R", "SHEET_H", "SHEET_SPACING", "SHEET_V0", "SHEET_W", "Charge",
    "on_electrode", "point_field", "point_potential", "sheet_potential",
]
