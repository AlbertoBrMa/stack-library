"""El algoritmo QR del capítulo 17 de *Álgebra lineal*, sobre la G del puente de referencia.

La matriz es `la_sys_model.bridge_conductances` (en mS), la misma de la parte II: no se repiten
aquí sus resistencias. Todo son sumas, productos, divisiones y raíces cuadradas, así que las
figuras no dependen de la libm.
"""

from collections.abc import Sequence
from typing import Final

from figures.la_sys_model import bridge_conductances
from figures.linalg import Matrix, dot, mat_mat, norm, transpose

CONVERGED_STEPS: Final = 300


def qr_mgs(a: Sequence[Sequence[float]]) -> tuple[Matrix, Matrix]:
    """QR por Gram-Schmidt modificado, como en el capítulo 17."""
    n = len(a)
    columns = transpose(a)
    q_cols: Matrix = []
    r = [[0.0] * n for _ in range(n)]
    for j in range(n):
        v = columns[j][:]
        for i, q in enumerate(q_cols):
            r[i][j] = dot(q, v)
            v = [x - r[i][j] * y for x, y in zip(v, q, strict=True)]
        r[j][j] = norm(v)
        q_cols.append([x / r[j][j] for x in v])
    return transpose(q_cols), r


def _shifted(a: Matrix, sigma: float) -> Matrix:
    return [[x - (sigma if i == j else 0.0) for j, x in enumerate(row)] for i, row in enumerate(a)]


def off_diagonal(a: Sequence[Sequence[float]], *, shift: bool) -> float:
    """Mayor |aᵢⱼ| bajo la diagonal (con `shift`, solo el de la última fila)."""
    row = a[-1][:-1] if shift else [a[i][j] for i in range(len(a)) for j in range(i)]
    return max(abs(x) for x in row)


def qr_off_diagonal(a: Matrix, steps: int, *, shift: bool) -> list[float]:
    """`off_diagonal` tras cada paso del QR (con `shift`, desplazado por el último elemento)."""
    history = []
    for _ in range(steps):
        sigma = a[-1][-1] if shift else 0.0
        q, r = qr_mgs(_shifted(a, sigma))
        a = _shifted(mat_mat(r, q), -sigma)
        history.append(off_diagonal(a, shift=shift))
    return history


def qr_slow_ratio(steps: int = CONVERGED_STEPS) -> float:
    """Cociente de los dos autovalores pequeños de G, sacados del propio algoritmo QR."""
    a = bridge_conductances()
    for _ in range(steps):
        q, r = qr_mgs(a)
        a = mat_mat(r, q)
    smallest, middle = sorted(a[i][i] for i in range(len(a)))[:2]
    return smallest / middle


__all__ = ["CONVERGED_STEPS", "off_diagonal", "qr_mgs", "qr_off_diagonal", "qr_slow_ratio"]
