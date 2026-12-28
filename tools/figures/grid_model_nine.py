"""Modelo clásico de la red de nueve nudos del WSCC (capítulos 21, 23 y 24).

Datos de Anderson y Fouad, en p.u. con base de 100 MVA y 60 Hz, con las condiciones iniciales
publicadas. `nine_bus_matrices` reduce la red por Kron a los nudos internos de los generadores
durante la falta y tras abrir la línea, y `nine_bus_swing` integra la ecuación de oscilación con
Runge-Kutta de orden 4.
"""

import cmath
import math
from collections.abc import Callable, Mapping, Sequence
from typing import Final, NamedTuple

from figures.grid_model import OMEGA_WSCC


class NineLine(NamedTuple):
    start: int
    end: int
    r: float
    x: float
    b: float

    @property
    def name(self) -> str:
        return f"{self.start}-{self.end}"


class NineLoad(NamedTuple):
    """Carga de la red de nueve nudos: su letra, S en p.u. y la tensión del flujo de cargas."""

    name: str
    s: complex
    v: float


NINE_LINES: Final = (
    NineLine(4, 5, 0.010, 0.085, 0.176), NineLine(4, 6, 0.017, 0.092, 0.158),
    NineLine(5, 7, 0.032, 0.161, 0.306), NineLine(6, 9, 0.039, 0.170, 0.358),
    NineLine(7, 8, 0.0085, 0.072, 0.149), NineLine(8, 9, 0.0119, 0.1008, 0.209),
)
NINE_TRAFOS: Final = ((1, 4, 0.0576), (2, 7, 0.0625), (3, 9, 0.0586))
NINE_MVA: Final = (247.5, 192.0, 128.0)
NINE_H: Final = (23.64, 6.40, 3.01)
NINE_XD: Final = (0.0608, 0.1198, 0.1813)
NINE_E: Final = (cmath.rect(1.0566, math.radians(2.27)), cmath.rect(1.0502, math.radians(19.73)),
                 cmath.rect(1.0170, math.radians(13.17)))
NINE_PM: Final = (0.7164, 1.63, 0.85)
NINE_LOADS: Final[Mapping[int, NineLoad]] = {
    5: NineLoad("A", 1.25 + 0.50j, 0.9956), 6: NineLoad("B", 0.90 + 0.30j, 1.0127),
    8: NineLoad("C", 1.00 + 0.35j, 1.0159),
}
NINE_BUSES: Final = 9
GENERATORS: Final = 3
TIME_EPS: Final = 1e-9           # s: margen para no dar un paso de longitud nula al final
SPLIT_EPS: Final = 1e-12         # s: margen para decidir si un instante ya es el del despeje

type Matrix = list[list[complex]]
type State = list[float]


def _nine_ybus(open_line: tuple[int, int] | None) -> Matrix:
    size = NINE_BUSES + GENERATORS
    y = [[0j] * size for _ in range(size)]

    def branch(i: int, j: int, z: complex, b: float = 0.0) -> None:
        a = 1 / z
        y[i][i] += a + 0.5j * b
        y[j][j] += a + 0.5j * b
        y[i][j] -= a
        y[j][i] -= a

    for line in NINE_LINES:
        if (line.start, line.end) != open_line:
            branch(line.start - 1, line.end - 1, complex(line.r, line.x), line.b)
    for i, j, x in NINE_TRAFOS:
        branch(i - 1, j - 1, complex(0, x))
    for g, x in enumerate(NINE_XD):
        branch(NINE_BUSES + g, g, complex(0, x))
    for k, load in NINE_LOADS.items():
        y[k - 1][k - 1] += load.s.conjugate() / load.v**2
    return y


def kron(y: Matrix, keep: Sequence[int]) -> Matrix:
    """Reducción de Kron: elimina de `y` los nudos que no están en `keep` (índices desde 0)."""
    a = [row[:] for row in y]
    for k in (i for i in range(len(y)) if i not in keep):
        for i in range(len(a)):
            if i != k and a[i][k] != 0:
                f = a[i][k] / a[k][k]
                a[i] = [aij - f * akj for aij, akj in zip(a[i], a[k], strict=True)]
        for i in range(len(a)):
            a[i][k] = a[k][i] = 0
    return [[a[i][j] for j in keep] for i in keep]


def nine_bus_matrices(fault_bus: int, open_line: tuple[int, int]) -> tuple[Matrix, Matrix]:
    """Matrices reducidas a los nudos internos durante la falta y tras abrir la línea."""
    full = _nine_ybus(None)
    rest = [i for i in range(len(full)) if i != fault_bus - 1]
    internal = [len(rest) - GENERATORS + g for g in range(GENERATORS)]
    faulted = kron([[full[i][j] for j in rest] for i in rest], internal)
    internal_post = [NINE_BUSES + g for g in range(GENERATORS)]
    return faulted, kron(_nine_ybus(open_line), internal_post)


def nine_bus_power(y: Matrix, angles: Sequence[float]) -> list[float]:
    """Potencia eléctrica de cada generador con las fuerzas electromotrices de `NINE_E`."""
    e = [abs(v) for v in NINE_E]
    return [sum(e[i] * e[j] * (y[i][j].real * math.cos(angles[i] - angles[j])
                               + y[i][j].imag * math.sin(angles[i] - angles[j]))
                for j in range(GENERATORS))
            for i in range(GENERATORS)]


def _rk4(f: Callable[[bool, State], State], s: State, h: float, stages: Sequence[bool]) -> State:
    def step(s: State, k: State, h: float) -> State:
        return [a + h * b for a, b in zip(s, k, strict=True)]

    k1 = f(stages[0], s)
    k2 = f(stages[1], step(s, k1, h / 2))
    k3 = f(stages[2], step(s, k2, h / 2))
    k4 = f(stages[3], step(s, k3, h))
    return [a + h / 6 * (b + 2 * c + 2 * d + e)
            for a, b, c, d, e in zip(s, k1, k2, k3, k4, strict=True)]


def nine_bus_swing(
    tc: float, fault_bus: int = 7, open_line: tuple[int, int] = (5, 7),
    t_end: float = 2.0, dt: float = 1e-3, *, split: bool = False,
) -> list[tuple[float, list[float]]]:
    """Ángulos (rad) de G1, G2 y G3 con una falta trifásica en t = 0 despejada en tc.

    Con `split`, el paso que contiene el despeje se parte en tc; sin él, cada evaluación de RK4
    elige la matriz según su propio instante.
    """
    faulted, post = nine_bus_matrices(fault_bus, open_line)

    def f(cleared: bool, s: State) -> State:
        pe = nine_bus_power(post if cleared else faulted, s[:GENERATORS])
        return s[GENERATORS:] + [OMEGA_WSCC / (2 * h) * (pm - p)
                                 for h, pm, p in zip(NINE_H, NINE_PM, pe, strict=True)]

    t, s = 0.0, [cmath.phase(v) for v in NINE_E] + [0.0] * GENERATORS
    out = [(t, s[:GENERATORS])]
    while t < t_end - TIME_EPS:
        h = min(dt, t_end - t)
        if split and t < tc < t + h - SPLIT_EPS:
            h = tc - t
        if split:
            stages = [t >= tc - SPLIT_EPS] * 4
        else:
            stages = [t >= tc, t + h / 2 >= tc, t + h / 2 >= tc, t + h >= tc]
        s = _rk4(f, s, h, stages)
        t += h
        out.append((t, s[:GENERATORS]))
    return out


def nine_bus_stable(tc: float, t_end: float = 3.0) -> bool:
    """Si ninguna pareja de generadores se separa más de 180° en `t_end` s (despeje en tc)."""
    out = nine_bus_swing(tc, t_end=t_end, split=True)
    return all(abs(d[i] - d[j]) < math.pi
               for _, d in out for i in range(GENERATORS) for j in range(i))


__all__ = [
    "NINE_E", "NINE_H", "NINE_LINES", "NINE_LOADS", "NINE_MVA", "NINE_PM", "NINE_TRAFOS",
    "NINE_XD", "NineLine", "NineLoad", "kron", "nine_bus_matrices", "nine_bus_power",
    "nine_bus_stable", "nine_bus_swing",
]
