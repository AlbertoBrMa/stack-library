"""El simulador FDTD del capítulo 25 de *Electromagnetismo y ondas*, para sus figuras.

Es el mismo esquema de Yee que programa el lector, con H guardado como η0·H y el número de
Courant S como único parámetro de la rejilla: 1D con Ez y Hy, y 2D en modo TMz (Ez, Hx, Hy) con
frontera de Mur de primer orden y conductor perfecto celda a celda.
"""

import math
from collections.abc import Callable, Iterable, Sequence
from typing import Final

type Source1D = Callable[[int], Iterable[tuple[int, float]]]
type Cell = tuple[int, int]
type Source2D = Callable[[int], Iterable[tuple[Cell, float]]]
type Field2D = list[list[float]]

COURANT: Final = 0.5            # el de todo el capítulo: estable en 1D y en 2D
MAX_COURANT_2D: Final = 1 / math.sqrt(2)


class UnstableGridError(ValueError):
    def __init__(self, courant: float, limit: float) -> None:
        super().__init__(f"S = {courant} supera el límite de estabilidad {limit:.3f}")


def gaussian(t0: float, width: float) -> Callable[[int], float]:
    """Pulso gaussiano en pasos: vale 1 en el paso `t0` y 1/e a `width` pasos de él."""
    return lambda n: math.exp(-(((n - t0) / width) ** 2))


def mur(courant: float) -> float:
    """Coeficiente de la frontera de Mur de primer orden para el número de Courant dado."""
    return (courant - 1) / (courant + 1)


def run_1d(
    eps_r: Sequence[float], steps: int, source: Source1D, *, courant: float = COURANT,
    snapshots: Iterable[int] = (),
) -> dict[int, list[float]]:
    """Rejilla 1D con frontera de Mur; devuelve Ez entero en los pasos de `snapshots`."""
    if courant > 1:
        raise UnstableGridError(courant, 1.0)
    n = len(eps_r)
    ez, hy = [0.0] * n, [0.0] * (n - 1)
    ce = [courant / e for e in eps_r]
    left, right = mur(courant / math.sqrt(eps_r[0])), mur(courant / math.sqrt(eps_r[-1]))
    wanted = set(snapshots)
    shots: dict[int, list[float]] = {}
    for step in range(steps):
        for k in range(n - 1):
            hy[k] += courant * (ez[k + 1] - ez[k])
        old_left, old_right = (ez[0], ez[1]), (ez[-1], ez[-2])
        for k in range(1, n - 1):
            ez[k] += ce[k] * (hy[k] - hy[k - 1])
        for cell, value in source(step):
            ez[cell] += value
        ez[0] = old_left[1] + left * (ez[1] - old_left[0])
        ez[-1] = old_right[1] + right * (ez[-2] - old_right[0])
        if step in wanted:
            shots[step] = ez[:]
    return shots


def _update_h(ez: Field2D, hx: Field2D, hy: Field2D, s: float) -> None:
    for i, row in enumerate(ez):
        hx[i] = [h - s * (b - a) for h, a, b in zip(hx[i], row, row[1:], strict=False)]
    for i in range(len(ez) - 1):
        hy[i] = [h + s * (b - a) for h, a, b in zip(hy[i], ez[i], ez[i + 1], strict=True)]


def _update_e(ez: Field2D, hx: Field2D, hy: Field2D, s: float) -> None:
    for i in range(1, len(ez) - 1):
        curl = [(b - a) - (d - c) for a, b, c, d in
                zip(hy[i - 1][1:], hy[i][1:], hx[i], hx[i][1:], strict=False)]
        ez[i][1:-1] = [e + s * r for e, r in zip(ez[i][1:-1], curl, strict=True)]


def _mur_edges(ez: Field2D, old: Field2D, m: float) -> None:
    ez[0] = [v1 + m * (n1 - v0) for v0, v1, n1 in zip(old[0], old[1], ez[1], strict=True)]
    ez[-1] = [v1 + m * (n1 - v0) for v0, v1, n1 in zip(old[-1], old[-2], ez[-2], strict=True)]
    for row, before in zip(ez[1:-1], old[1:-1], strict=True):
        row[0] = before[1] + m * (row[1] - before[0])
        row[-1] = before[-2] + m * (row[-2] - before[-1])


def run_2d(
    size: Cell, steps: int, source: Source2D, *, conductor: Iterable[Cell] = (),
    courant: float = COURANT,
) -> Field2D:
    """Rejilla TMz de `size` = (nx, ny) nodos; devuelve Ez tras `steps` pasos, como ez[i][j]."""
    if courant > MAX_COURANT_2D:
        raise UnstableGridError(courant, MAX_COURANT_2D)
    nx, ny = size
    ez = [[0.0] * ny for _ in range(nx)]
    hx = [[0.0] * (ny - 1) for _ in range(nx)]
    hy = [[0.0] * ny for _ in range(nx - 1)]
    metal = list(conductor)
    m = mur(courant)
    for step in range(steps):
        _update_h(ez, hx, hy, courant)
        old = [row[:] for row in ez]
        _update_e(ez, hx, hy, courant)
        for (i, j), value in source(step):
            ez[i][j] += value
        _mur_edges(ez, old, m)
        for i, j in metal:
            ez[i][j] = 0.0
    return ez


__all__ = [
    "COURANT", "MAX_COURANT_2D", "Cell", "Field2D", "Source1D", "Source2D", "UnstableGridError",
    "gaussian", "mur", "run_1d", "run_2d",
]
