"""Los generadores del proyecto del capítulo 6 de *Probabilidad y procesos aleatorios*.

Son los mismos algoritmos que programa el capítulo (con las constantes publicadas), para que las
figuras dibujen exactamente las secuencias del texto:

- `lcg`: congruencial lineal x ← (a·x + c) mod m; `randu`, el de IBM (a = 65539, m = 2³¹);
- `pcg32`: el PCG32 de O'Neill (2014), con la inicialización de `pcg32_srandom_r`;
- `uniforms`: los primeros n enteros de un generador divididos entre 2^bits;
- `box_muller`: dos normales estándar a partir de dos uniformes, redondeadas con `steady`.
"""

import math
from collections.abc import Iterator
from itertools import islice
from typing import Final

from figures.ode_plot import steady

MASK_32: Final = 0xFFFF_FFFF
MASK_64: Final = 0xFFFF_FFFF_FFFF_FFFF
PCG_MULTIPLIER: Final = 6364136223846793005
RANDU_A: Final = 65539
RANDU_BITS: Final = 31
PCG_BITS: Final = 32


def lcg(a: int, c: int, m: int, seed: int) -> Iterator[int]:
    """x₁, x₂, … (sin la semilla)."""
    x = seed
    while True:
        x = (a * x + c) % m
        yield x


def randu(seed: int = 1) -> Iterator[int]:
    return lcg(RANDU_A, 0, 2**RANDU_BITS, seed)


def pcg32(initial_state: int, sequence: int) -> Iterator[int]:
    increment = ((sequence << 1) | 1) & MASK_64

    def step(state: int) -> int:
        return (state * PCG_MULTIPLIER + increment) & MASK_64

    state = step((step(0) + initial_state) & MASK_64)
    while True:
        old, state = state, step(state)
        xorshifted = (((old >> 18) ^ old) >> 27) & MASK_32
        rot = old >> 59
        yield ((xorshifted >> rot) | (xorshifted << ((-rot) & 31))) & MASK_32


def uniforms(generator: Iterator[int], n: int, bits: int) -> list[float]:
    return [x / 2**bits for x in islice(generator, n)]


def box_muller(u1: float, u2: float) -> tuple[float, float]:
    r = math.sqrt(-2 * math.log(1 - u1))
    angle = 2 * math.pi * u2
    return steady(r * math.cos(angle)), steady(r * math.sin(angle))


__all__ = [
    "PCG_BITS", "RANDU_BITS", "box_muller", "lcg", "pcg32", "randu", "uniforms",
]
