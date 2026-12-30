"""El resonador digital del capítulo 16 de *Álgebra lineal*: única fuente de sus números.

y[k] = 1,6·y[k-1] - 0,89·y[k-2] + x[k], con polos complejos de módulo √0,89. Solo usa sumas,
productos y raíces cuadradas: las figuras no dependen de la libm.
"""

import math
from typing import Final

IIR_A1: Final = 1.6
IIR_A2: Final = -0.89


def iir_impulse(samples: int, a1: float = IIR_A1, a2: float = IIR_A2) -> list[float]:
    """Respuesta al impulso de y[k] = a1·y[k-1] + a2·y[k-2] + x[k], con x = (1, 0, 0, …)."""
    y: list[float] = []
    previous, before = 0.0, 0.0
    for k in range(samples):
        current = a1 * previous + a2 * before + (1.0 if k == 0 else 0.0)
        y.append(current)
        previous, before = current, previous
    return y


def iir_pole_modulus(a2: float = IIR_A2) -> float:
    """|λ| de los polos complejos de λ² - a1·λ - a2: la raíz de su producto, √(-a2)."""
    return math.sqrt(-a2)


def iir_envelope(samples: int, a1: float = IIR_A1, a2: float = IIR_A2) -> list[float]:
    """rᵏ/sin θ para k = 0 … samples - 1, con sin θ = Im λ/r (sin la libm salvo la raíz)."""
    r = iir_pole_modulus(a2)
    imag = math.sqrt(-a2 - (a1 / 2) ** 2)
    value = r / imag
    envelope = []
    for _ in range(samples):
        envelope.append(value)
        value *= r
    return envelope


__all__ = ["IIR_A1", "IIR_A2", "iir_envelope", "iir_impulse", "iir_pole_modulus"]
