"""La imagen de referencia de *Álgebra lineal* (capítulos 20 a 22) y su SVD por Jacobi de un lado.

Única fuente de la imagen en las figuras: los capítulos copian `reference_image` tal cual, y un test
comprueba la suma de sus píxeles, la misma que imprimen. Todo es aritmética entera, `random` (que
no pasa por la libm al dar enteros) y raíces cuadradas, exactas en IEEE 754: las figuras no dependen
del último bit de la libm de cada máquina. Los píxeles van de 0 (negro) a 255 (blanco), como en PGM.
"""

import math
import random
from collections.abc import Sequence
from typing import Final, NamedTuple

from figures.linalg import Matrix, dot, norm

type Image = list[list[int]]

SIZE: Final = 64
SEED: Final = 2026
WHITE: Final = 255
GRADIENT_LOW: Final = 40        # el fondo va de 40 (arriba a la izquierda) a 200
GRADIENT_SPAN: Final = 160
STRIPES: Final = (8, 28, 34, 58, 4, 30, 70)   # filas, columnas, alto de franja y sus dos grises
DISK: Final = (42, 20, 13, 235)               # fila y columna del centro, radio y gris
DIAGONAL: Final = (6, 36, 58, 10)            # fila - columna, primera y última columna, gris
NOISE: Final = 6                # textura: un entero de -6 a 6 en cada píxel
JACOBI_TOL: Final = 1e-12
MAX_SWEEPS: Final = 30
HEADER_BYTES: Final = 10       # «SVDK» y tres enteros de 16 bits: m, n y k
SCALE_BYTES: Final = 4        # la escala de cada vector, un float32


class NoConvergenceError(ArithmeticError):
    def __init__(self, sweeps: int) -> None:
        super().__init__(f"Jacobi no ha convergido en {sweeps} barridos")


class Svd(NamedTuple):
    """A = U·Σ·Vᵀ: `u` y `v` son listas de columnas (vectores singulares); `s`, decreciente."""

    u: Matrix
    s: list[float]
    v: Matrix


def _base_gray(i: int, j: int) -> int:
    """El fondo, las franjas, el disco y la diagonal, sin la textura."""
    top, bottom, left, right, height, dark, light = STRIPES
    ci, cj, radius, disk_gray = DISK
    gray = GRADIENT_LOW + GRADIENT_SPAN * (i + j) // (2 * SIZE - 2)
    if top <= i < bottom and left <= j < right:
        gray = dark if (i // height) % 2 == 0 else light
    if (i - ci) ** 2 + (j - cj) ** 2 <= radius**2:
        gray = disk_gray
    offset, first, last, line_gray = DIAGONAL
    if abs(i - j - offset) <= 1 and first <= j < last:
        gray = line_gray
    return gray


def reference_image() -> Image:
    """La imagen de 64 por 64: degradado, franjas, disco, diagonal y textura de `Random(2026)`."""
    rng = random.Random(SEED)  # noqa: S311 - textura reproducible, no criptografía
    image = []
    for i in range(SIZE):
        row = []
        for j in range(SIZE):
            gray = _base_gray(i, j) + rng.randint(-NOISE, NOISE)
            row.append(min(WHITE, max(0, gray)))
        image.append(row)
    return image


def _rotation(x: Sequence[float], y: Sequence[float]) -> tuple[float, float] | None:
    """Coseno y seno del giro que hace ortogonales las columnas x e y (o None si ya lo son)."""
    alpha, beta, gamma = dot(x, x), dot(y, y), dot(x, y)
    if abs(gamma) <= JACOBI_TOL * math.sqrt(alpha * beta):
        return None
    zeta = (beta - alpha) / (2 * gamma)
    t = math.copysign(1.0, zeta) / (abs(zeta) + math.sqrt(1 + zeta * zeta))
    c = 1 / math.sqrt(1 + t * t)
    return c, c * t


def _rotate(cols: Matrix, p: int, q: int, c: float, s: float) -> None:
    x, y = cols[p], cols[q]
    cols[p] = [c * a - s * b for a, b in zip(x, y, strict=True)]
    cols[q] = [s * a + c * b for a, b in zip(x, y, strict=True)]


def _sweep(cols: Matrix, v: Matrix) -> int:
    """Un barrido por todas las parejas de columnas; devuelve cuántos giros ha hecho."""
    turns = 0
    for p in range(len(cols) - 1):
        for q in range(p + 1, len(cols)):
            rotation = _rotation(cols[p], cols[q])
            if rotation is not None:
                _rotate(cols, p, q, *rotation)
                _rotate(v, p, q, *rotation)
                turns += 1
    return turns


def svd_jacobi(a: Sequence[Sequence[float]]) -> Svd:
    """SVD de una matriz de m por n con m ≥ n y rango completo, por Jacobi de un lado."""
    m, n = len(a), len(a[0])
    cols = [[float(a[i][j]) for i in range(m)] for j in range(n)]
    v = [[1.0 if i == j else 0.0 for i in range(n)] for j in range(n)]
    for _ in range(MAX_SWEEPS):
        if _sweep(cols, v) == 0:
            break
    else:
        raise NoConvergenceError(MAX_SWEEPS)
    sigma = [norm(col) for col in cols]
    order = sorted(range(n), key=lambda j: -sigma[j])
    return Svd([[x / sigma[j] for x in cols[j]] for j in order], [sigma[j] for j in order],
               [v[j] for j in order])


def rank_k(svd: Svd, k: int) -> Matrix:
    """La aproximación de rango k: la suma de los k primeros σᵢ·uᵢ·vᵢᵀ."""
    m, n = len(svd.u[0]), len(svd.v[0])
    out = [[0.0] * n for _ in range(m)]
    for u, s, v in zip(svd.u[:k], svd.s[:k], svd.v[:k], strict=True):
        for i in range(m):
            su = s * u[i]
            row = out[i]
            for j in range(n):
                row[j] += su * v[j]
    return out


def to_pixels(a: Sequence[Sequence[float]]) -> Image:
    """Redondea y recorta a 0..255, como se guardaría la imagen reconstruida."""
    return [[min(WHITE, max(0, round(x))) for x in row] for row in a]


def relative_error(s: Sequence[float], k: int) -> float:
    """Error relativo de Frobenius del rango k: √(Σ σᵢ² desde k+1) / √(Σ σᵢ²) (Eckart-Young)."""
    return math.sqrt(sum(x * x for x in s[k:]) / sum(x * x for x in s))


def compressed_bytes(k: int) -> int:
    """Bytes del formato del capítulo 22: cabecera y, por término, dos escalas y dos vectores."""
    return HEADER_BYTES + k * (2 * SCALE_BYTES + 2 * SIZE)


__all__ = [
    "SIZE", "Image", "NoConvergenceError", "Svd", "compressed_bytes", "rank_k",
    "reference_image", "relative_error", "svd_jacobi", "to_pixels",
]
