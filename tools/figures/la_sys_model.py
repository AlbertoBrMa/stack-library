"""El puente de referencia de *Álgebra lineal*: única fuente de los números de la parte II.

Es el puente del capítulo 9 de *Circuitos* (pila de 9 V con 100 Ω, R1 a R5), con las
conductancias en milisiemens y las corrientes en miliamperios, para que las tensiones salgan en
voltios. Las cuentas van con `Fraction`: las figuras enseñan los mismos números que el capítulo y
no dependen del redondeo de ninguna máquina. `Matrix` es aquí una matriz de `Fraction`, no la de
`linalg` (de `float`).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import Final

from figures.linalg import solve

type Row = list[Fraction]
type Matrix = list[Row]

BATTERY_V: Final = 9
RS: Final = 100
R1: Final = 1000
R2: Final = 2200
R3: Final = 2200
R4: Final = 1000
R5: Final = 4700
MS_PER_SIEMENS: Final = 1000
NODES: Final = ("t", "a", "b")
CAPACITANCE_UF: Final = 1.0     # de a a masa y de b a masa, en el transitorio del capítulo 6
STEP_MS: Final = 0.05
CAPACITOR_NODES: Final = (1, 2)


def millisiemens(ohms: int) -> Fraction:
    return Fraction(MS_PER_SIEMENS, ohms)


def bridge_matrix() -> Matrix:
    """G del puente en mS, con las incógnitas en el orden (Vt, Va, Vb)."""
    gs, g1, g2, g3, g4, g5 = (millisiemens(r) for r in (RS, R1, R2, R3, R4, R5))
    return [[gs + g1 + g3, -g1, -g3],
            [-g1, g1 + g2 + g5, -g5],
            [-g3, -g5, g3 + g4 + g5]]


def bridge_conductances() -> list[list[float]]:
    """`bridge_matrix` en coma flotante, para los algoritmos numéricos (el QR del capítulo 17)."""
    return [[float(g) for g in row] for row in bridge_matrix()]


def bridge_rhs() -> Row:
    """Corrientes en mA: la pila con Rs entra en t como 9 V · (1/100 S)."""
    return [BATTERY_V * millisiemens(RS), Fraction(0), Fraction(0)]


@dataclass(frozen=True)
class Step:
    """Matriz ampliada tras un paso de eliminación y los multiplicadores que se usaron."""

    augmented: Matrix
    pivot: int
    multipliers: tuple[Fraction, ...]


def elimination_steps(a: Sequence[Sequence[Fraction]], b: Sequence[Fraction]) -> list[Step]:
    """Estados de la eliminación sin intercambios: el inicial y uno por paso."""
    m = [[*row, bi] for row, bi in zip(a, b, strict=True)]
    n = len(m)
    steps = [Step([row[:] for row in m], 0, ())]
    for k in range(n - 1):
        factors = []
        for r in range(k + 1, n):
            f = m[r][k] / m[k][k]
            m[r] = [x - f * y for x, y in zip(m[r], m[k], strict=True)]
            factors.append(f)
        steps.append(Step([row[:] for row in m], k + 1, tuple(factors)))
    return steps


def back_substitution(u: Sequence[Sequence[Fraction]], c: Sequence[Fraction]) -> Row:
    n = len(u)
    x = [Fraction(0)] * n
    for k in reversed(range(n)):
        rest = sum((u[k][j] * x[j] for j in range(k + 1, n)), Fraction(0))
        x[k] = (c[k] - rest) / u[k][k]
    return x


def exact_solve(a: Sequence[Sequence[Fraction]], b: Sequence[Fraction]) -> Row:
    """Solución exacta por eliminación sin intercambios (todos los pivotes tienen que ser ≠ 0)."""
    last = elimination_steps(a, b)[-1].augmented
    return back_substitution([row[:-1] for row in last], [row[-1] for row in last])


def bridge_solution() -> Row:
    """(Vt, Va, Vb) exactos: 972/115, 627/115 y 3 V."""
    return exact_solve(bridge_matrix(), bridge_rhs())


def hilbert(n: int) -> Matrix:
    return [[Fraction(1, i + j + 1) for j in range(n)] for i in range(n)]


def norm_inf(a: Sequence[Sequence[Fraction]]) -> Fraction:
    return max(sum((abs(x) for x in row), Fraction(0)) for row in a)


def condition_inf(a: Sequence[Sequence[Fraction]]) -> Fraction:
    """κ∞ exacto de una matriz cuyos pivotes sin intercambios no se anulan (Hilbert, el puente)."""
    n = len(a)
    columns = [exact_solve(a, [Fraction(int(i == j)) for i in range(n)]) for j in range(n)]
    inverse = [[columns[j][i] for j in range(n)] for i in range(n)]
    return norm_inf(a) * norm_inf(inverse)


def lu(a: Sequence[Sequence[Fraction]]) -> tuple[Matrix, Matrix]:
    """L (unos en la diagonal, multiplicadores debajo) y U de la eliminación sin intercambios."""
    n = len(a)
    steps = elimination_steps(a, [Fraction(0)] * n)
    lower = [[Fraction(int(i == j)) for j in range(n)] for i in range(n)]
    for step in steps[1:]:
        k = step.pivot - 1
        for offset, f in enumerate(step.multipliers):
            lower[k + 1 + offset][k] = f
    upper = [row[:-1] for row in steps[-1].augmented]
    return lower, upper


def bridge_transient(steps: int) -> list[tuple[float, list[float]]]:
    """(t en ms, [Vt, Va, Vb]) con Euler implícito desde los condensadores descargados.

    Solo sumas, productos y divisiones: la misma cuenta da el mismo resultado en cualquier máquina.
    """
    conductance = bridge_conductances()
    rhs = [float(i) for i in bridge_rhs()]
    c_h = CAPACITANCE_UF / STEP_MS
    a = [row[:] for row in conductance]
    for k in CAPACITOR_NODES:
        a[k][k] += c_h
    v = [0.0] * len(rhs)
    trace = [(0.0, v)]
    for step in range(1, steps + 1):
        b = rhs[:]
        for k in CAPACITOR_NODES:
            b[k] += c_h * v[k]
        v = solve(a, b)
        trace.append((step * STEP_MS, v))
    return trace


__all__ = [
    "BATTERY_V", "CAPACITANCE_UF", "NODES", "R1", "R2", "R3", "R4", "R5", "RS", "STEP_MS",
    "Matrix", "Row", "Step", "back_substitution", "bridge_conductances", "bridge_matrix",
    "bridge_rhs", "bridge_solution", "bridge_transient", "condition_inf", "elimination_steps",
    "exact_solve", "hilbert", "lu", "millisiemens", "norm_inf",
]
