"""La calculadora del capítulo 10 de *Electromagnetismo y ondas*, para las figuras (10 y 11).

Una rejilla (uniforme o graduada) es una red de condensadores, o de conductancias si lo que
se reparte es la corriente: cada tramo une dos nodos con el εr (o la conductividad) medio de su
cara. El SOR hace el análisis nodal; los bordes libres cumplen la condición de Neumann. Aquí
están también los dos casos que dibujan las figuras: la microstrip de referencia y la pista en L.
"""

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Final

from figures.em_model_laplace import Solution

type Node = tuple[int, int]
type Material = Callable[[float, float], float]

# Microstrip de referencia: placa de dos capas de *Diseño de placas* (capítulos 8 y 13).
STRIP_W: Final = 2.84e-3       # m, la anchura de 50 Ω que da Hammerstad y Jensen
STRIP_H: Final = 1.53e-3       # m de FR-4 entre caras
STRIP_ER: Final = 4.5
STRIP_OMEGA: Final = 1.98      # el mejor ω para esta rejilla graduada (capítulo 10)

# Pista en L de la sección «Con el ordenador» del capítulo 11, en celdas.
BEND_WIDTH: Final = 10
BEND_ARM: Final = 50           # brazos de 5 anchuras, medidas por fuera

DEFAULT_TOL: Final = 1e-6
SPLIT_STEP: Final = 1.5        # se avanza mientras falte más de un paso y medio


def _side(start: float, end: float, fine: float, growth: float) -> list[float]:
    sign = 1 if end > start else -1
    points, x, step = [], start, fine
    while abs(end - x) > SPLIT_STEP * step:
        x += sign * step
        points.append(x)
        step *= growth
    if start != end:
        points.append(end)
    return points


def graded(a: float, b: float, point: float, fine: float, growth: float) -> list[float]:
    """Coordenadas de a a b con paso `fine` junto a `point` y pasos que crecen `growth` veces."""
    return [*_side(point, a, fine, growth)[::-1], point, *_side(point, b, fine, growth)]


@dataclass(frozen=True)
class Network:
    """Red de la rejilla xs por ys; `material(x, y)` es el εr (o la conductividad) de una celda."""

    xs: tuple[float, ...]
    ys: tuple[float, ...]
    material: Material

    def _cell(self, i: int, j: int) -> float:
        if not (0 <= i < len(self.xs) - 1 and 0 <= j < len(self.ys) - 1):
            return 0.0
        xs, ys = self.xs, self.ys
        return self.material((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2)

    def cx(self, i: int, j: int) -> float:
        """Tramo entre (i, j) e (i + 1, j)."""
        ys = self.ys
        below = self._cell(i, j - 1) * (ys[j] - ys[j - 1]) if j > 0 else 0.0
        above = self._cell(i, j) * (ys[j + 1] - ys[j]) if j < len(ys) - 1 else 0.0
        return (below + above) / 2 / (self.xs[i + 1] - self.xs[i])

    def cy(self, i: int, j: int) -> float:
        """Tramo entre (i, j) e (i, j + 1)."""
        xs = self.xs
        left = self._cell(i - 1, j) * (xs[i] - xs[i - 1]) if i > 0 else 0.0
        right = self._cell(i, j) * (xs[i + 1] - xs[i]) if i < len(xs) - 1 else 0.0
        return (left + right) / 2 / (self.ys[j + 1] - self.ys[j])

    def neighbours(self, i: int, j: int) -> list[tuple[Node, float]]:
        pairs = []
        if i < len(self.xs) - 1:
            pairs.append(((i + 1, j), self.cx(i, j)))
        if i > 0:
            pairs.append(((i - 1, j), self.cx(i - 1, j)))
        if j < len(self.ys) - 1:
            pairs.append(((i, j + 1), self.cy(i, j)))
        if j > 0:
            pairs.append(((i, j - 1), self.cy(i, j - 1)))
        return [(node, c) for node, c in pairs if c > 0]


type Weights = list[tuple[int, list[tuple[int, float]]]]


def _weights(net: Network, fixed: Mapping[Node, float]) -> Weights:
    ny, free = len(net.ys), []
    for i in range(len(net.xs)):
        for j in range(ny):
            pairs = net.neighbours(i, j)
            if (i, j) in fixed or not pairs:      # fijo, o fuera del material: no se resuelve
                continue
            total = sum(c for _, c in pairs)
            free.append((i * ny + j, [(a * ny + b, c / total) for (a, b), c in pairs]))
    return free


def _sor_pass(v: list[float], free: Weights, omega: float) -> float:
    """Una pasada de SOR por los nodos libres; devuelve el mayor cambio."""
    change = 0.0
    for k, weights in free:
        step = omega * (sum(v[m] * w for m, w in weights) - v[k])
        v[k] += step
        change = max(change, abs(step))
    return change


def solve(
    net: Network, fixed: Mapping[Node, float], omega: float, tol: float = DEFAULT_TOL, *,
    sweeps: int | None = None,
) -> Solution:
    """SOR sobre la red hasta que ningún nodo cambie más de `tol` o, con `sweeps`, esas pasadas.

    Las figuras fijan `sweeps`: el corte por tolerancia podría moverse una pasada en una máquina
    cuya libm redondee distinto (ω sale de un seno), y con las pasadas fijas no cambia nada.
    """
    ny = len(net.ys)
    v = [0.0] * (len(net.xs) * ny)
    for (i, j), volts in fixed.items():
        v[i * ny + j] = volts
    free = _weights(net, fixed)
    if sweeps is None:
        while _sor_pass(v, free, omega) >= tol:
            pass
    else:
        for _ in range(sweeps):
            _sor_pass(v, free, omega)
    rows = tuple(tuple(v[i * ny:(i + 1) * ny]) for i in range(len(net.xs)))
    return Solution(net.xs, net.ys, rows)


def flux(net: Network, sol: Solution, conductor: Sequence[Node]) -> float:
    """Lo que sale de los nodos del conductor (carga en unidades de ε0, o corriente en 1/R□)."""
    inside = set(conductor)
    return sum(c * (sol.v[i][j] - sol.v[a][b])
               for i, j in inside for (a, b), c in net.neighbours(i, j) if (a, b) not in inside)


def mirrored(sol: Solution) -> Solution:
    """La solución de media rejilla (con x desde 0) completada por simetría en x = 0."""
    xs = tuple(-x for x in reversed(sol.xs[1:])) + sol.xs
    return Solution(xs, sol.ys, tuple(reversed(sol.v[1:])) + sol.v)


def microstrip(fine: float, growth: float, box: float, sweeps: int | None = None) -> Solution:
    """La microstrip de referencia sin espesor (FR-4 debajo de la pista), entera."""
    xs = tuple(graded(0, box, STRIP_W / 2, fine, growth))
    ys = tuple(graded(0, box, STRIP_H, fine, growth))
    strip = {(i, ys.index(STRIP_H)): 1.0 for i, x in enumerate(xs) if x <= STRIP_W / 2}
    walls = {(i, 0): 0.0 for i in range(len(xs))} | {(i, len(ys) - 1): 0.0 for i in range(len(xs))}
    walls |= {(len(xs) - 1, j): 0.0 for j in range(len(ys))}
    net = Network(xs, ys, lambda x, y: STRIP_ER if y < STRIP_H else 1.0)
    return mirrored(solve(net, strip | walls, STRIP_OMEGA, sweeps=sweeps))


def in_bend(width: int, arm: int) -> Callable[[int, int], bool]:
    """Celdas de cobre de la L: brazo horizontal abajo y vertical a la derecha."""
    return lambda i, j: (j < width or i >= arm - width) and 0 <= i < arm and 0 <= j < arm


def bend(
    width: int = BEND_WIDTH, arm: int = BEND_ARM, sweeps: int | None = None,
) -> tuple[Solution, float]:
    """La pista en L con 1 V a la entrada y 0 V a la salida, y su resistencia en cuadrados."""
    copper = in_bend(width, arm)
    coords = tuple(float(k) for k in range(arm + 1))
    net = Network(coords, coords, lambda x, y: 1.0 if copper(math.floor(x), math.floor(y)) else 0.0)
    inlet = {(0, j): 1.0 for j in range(width + 1)}
    outlet = {(i, arm): 0.0 for i in range(arm - width, arm + 1)}
    omega = 2 / (1 + math.sin(math.pi / (2 * arm)))
    sol = solve(net, inlet | outlet, omega, sweeps=sweeps)
    return sol, 1 / flux(net, sol, list(inlet))


__all__ = [
    "BEND_ARM", "BEND_WIDTH", "STRIP_ER", "STRIP_H", "STRIP_OMEGA", "STRIP_W",
    "Network", "bend", "flux", "graded", "in_bend", "microstrip", "mirrored", "solve",
]
