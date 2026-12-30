"""Integradores adaptativos del proyecto del capítulo 16 de *Cálculo*, para sus figuras.

Es el mismo algoritmo que la solución del capítulo (Simpson adaptativo con Richardson y
Gauss-Kronrod de 15 puntos con estrategia global), pero devuelve los tramos finales para dibujar
dónde ha dividido cada uno. Los nodos y pesos son los de QUADPACK (`qk15`); un test comprueba que
integran exactamente los polinomios de los grados que prometen.
"""

import heapq
from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

type Fn = Callable[[float], float]
type Span = tuple[float, float]

KRONROD_NODES: Final = (
    0.991455371120812639206854697526329, 0.949107912342758524526189684047851,
    0.864864423359769072789712788640926, 0.741531185599394439863864773280788,
    0.586087235467691130294144845693013, 0.405845151377397166906606412076961,
    0.207784955007898467600689403773245, 0.0,
)
KRONROD_WEIGHTS: Final = (
    0.022935322010529224963732008058970, 0.063092092629978553290700663189204,
    0.104790010322250183839876322541518, 0.140653259715525918745189590510238,
    0.169004726639267902826583426598550, 0.190350578064785409913256402421014,
    0.204432940075298892414161999234649, 0.209482141084727828012999174891714,
)
GAUSS_WEIGHTS: Final = (
    0.129484966168869693270611432679082, 0.279705391489276667901467771423780,
    0.381830050505118944950369775488975, 0.417959183673469387755102040816327,
)
CENTRE: Final = 7
RICHARDSON: Final = 15          # 2⁴ - 1: el error de Simpson baja 16 veces al partir en dos
NEW_POINTS: Final = 2           # evaluaciones nuevas en cada tramo de Simpson
FIRST_POINTS: Final = 3         # los extremos y el centro del intervalo inicial
RULE_POINTS: Final = 15


@dataclass(frozen=True)
class Partition:
    """Tramos finales de un integrador adaptativo, en orden, y cuántas veces evaluó f."""

    spans: list[Span]
    evaluations: int
    value: float


def gauss_kronrod(f: Fn, a: float, b: float) -> tuple[float, float]:
    """Valor de Kronrod de 15 puntos en [a, b] y su diferencia con el de Gauss de 7."""
    centre, radius = (a + b) / 2, (b - a) / 2
    f_centre = f(centre)
    kronrod = KRONROD_WEIGHTS[CENTRE] * f_centre
    gauss = GAUSS_WEIGHTS[-1] * f_centre
    for j in range(CENTRE):
        pair = f(centre - radius * KRONROD_NODES[j]) + f(centre + radius * KRONROD_NODES[j])
        kronrod += KRONROD_WEIGHTS[j] * pair
        if j % 2 == 1:
            gauss += GAUSS_WEIGHTS[j // 2] * pair
    return kronrod * radius, abs(kronrod - gauss) * radius


@dataclass(frozen=True)
class _Piece:
    a: float
    b: float
    fa: float
    fm: float
    fb: float
    whole: float


def _simpson(f: Fn, piece: _Piece, tol: float, spans: list[Span]) -> tuple[float, int]:
    a, b = piece.a, piece.b
    m = (a + b) / 2
    fl, fr = f((a + m) / 2), f((m + b) / 2)
    left = (m - a) / 6 * (piece.fa + 4 * fl + piece.fm)
    right = (b - m) / 6 * (piece.fm + 4 * fr + piece.fb)
    diff = left + right - piece.whole
    if abs(diff) <= RICHARDSON * tol:
        spans.append((a, b))
        return left + right + diff / RICHARDSON, NEW_POINTS
    vl, nl = _simpson(f, _Piece(a, m, piece.fa, fl, piece.fm, left), tol / 2, spans)
    vr, nr = _simpson(f, _Piece(m, b, piece.fm, fr, piece.fb, right), tol / 2, spans)
    return vl + vr, nl + nr + NEW_POINTS


def simpson_partition(f: Fn, a: float, b: float, tol: float) -> Partition:
    """Simpson adaptativo recursivo: tolerancia repartida a medias entre las dos mitades."""
    fa, fm, fb = f(a), f((a + b) / 2), f(b)
    spans: list[Span] = []
    whole = (b - a) / 6 * (fa + 4 * fm + fb)
    value, count = _simpson(f, _Piece(a, b, fa, fm, fb, whole), tol, spans)
    return Partition(spans, count + FIRST_POINTS, value)


def kronrod_partition(f: Fn, a: float, b: float, tol: float) -> Partition:
    """Estrategia global: divide siempre el tramo con más error hasta que el total baje de tol."""
    value, error = gauss_kronrod(f, a, b)
    heap = [(-error, a, b, value)]
    evaluations = RULE_POINTS
    while sum(-item[0] for item in heap) > tol:
        _, lo, hi, _ = heapq.heappop(heap)
        mid = (lo + hi) / 2
        for span in ((lo, mid), (mid, hi)):
            v, e = gauss_kronrod(f, *span)
            heapq.heappush(heap, (-e, *span, v))
        evaluations += 2 * RULE_POINTS
    spans = sorted((lo, hi) for _, lo, hi, _ in heap)
    return Partition(spans, evaluations, sum(item[3] for item in heap))


__all__ = [
    "GAUSS_WEIGHTS", "KRONROD_NODES", "KRONROD_WEIGHTS", "Partition", "gauss_kronrod",
    "kronrod_partition", "simpson_partition",
]
