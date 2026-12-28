"""Flujo de cargas de la red de referencia, como lo programan los capítulos 9 y 11.

`ybus` monta la matriz de admitancias desde `grid_model` (con susceptancias en derivación y ramas
fuera de servicio), `powers` calcula las inyecciones, `newton` es el Newton-Raphson genérico del
capítulo 11 (jacobiano por diferencias finitas) y `pv_curve` la curva PV de N2 con su tensión como
dato y el factor de carga como incógnita.
"""

import math
from collections.abc import Callable, Mapping, Sequence
from typing import Final

from figures.grid_model import (
    REF_LINES,
    REF_LOADS,
    REF_NODES,
    REF_UNITS,
    S_BASE_MVA,
    line_pu,
    trafo_pu,
)

type Matrix = list[list[complex]]
type Vector = list[float]

POS: Final = {name: k for k, name in enumerate(REF_NODES)}
P_SPEC: Final = {
    **{ld.bus: -ld.p_mw / S_BASE_MVA for ld in REF_LOADS},
    **{u.gen: u.p_mw / S_BASE_MVA for u in REF_UNITS if u.p_mw is not None},
}
Q_SPEC: Final = {ld.bus: -ld.q_mvar / S_BASE_MVA for ld in REF_LOADS}
V_SPEC: Final = {u.gen: u.v_pu for u in REF_UNITS}
SLACK: Final = next(u.gen for u in REF_UNITS if u.p_mw is None)
PV_BUS: Final = "N2"
NEWTON_TOL: Final = 1e-9
NEWTON_ITER: Final = 30
FD_STEP: Final = 1e-7                    # paso de las diferencias finitas del jacobiano


class NoConvergenceError(RuntimeError):
    def __init__(self) -> None:
        super().__init__("Newton-Raphson no converge")


def _branches() -> list[tuple[str, str, str, complex, float]]:
    out = [(ln.name, ln.start, ln.end, *line_pu(ln.km)) for ln in REF_LINES]
    out += [(u.trafo, u.gen, u.bus, trafo_pu(u.mva), 0.0) for u in REF_UNITS]
    return out


def ybus(shunts: Mapping[str, float] | None = None, out: Sequence[str] = ()) -> Matrix:
    """Matriz de admitancias; `shunts`: susceptancia (p.u., + capacitiva) por nudo."""
    y = [[0j] * len(REF_NODES) for _ in REF_NODES]
    for name, a, b, z, bc in _branches():
        if name in out:
            continue
        i, k = POS[a], POS[b]
        y[i][i] += 1 / z + 0.5j * bc
        y[k][k] += 1 / z + 0.5j * bc
        y[i][k] -= 1 / z
        y[k][i] -= 1 / z
    for node, susceptance in (shunts or {}).items():
        y[POS[node]][POS[node]] += 1j * susceptance
    return y


def powers(y: Matrix, v: Sequence[float], th: Sequence[float]) -> tuple[Vector, Vector]:
    """Potencias activa y reactiva inyectadas en cada nudo."""
    p, q = [0.0] * len(v), [0.0] * len(v)
    for i in range(len(v)):
        for k in range(len(v)):
            if y[i][k]:
                g, b, a = y[i][k].real, y[i][k].imag, th[i] - th[k]
                p[i] += v[i] * v[k] * (g * math.cos(a) + b * math.sin(a))
                q[i] += v[i] * v[k] * (g * math.sin(a) - b * math.cos(a))
    return p, q


def solve(a: Sequence[Sequence[float]], b: Sequence[float]) -> Vector:
    """Eliminación de Gauss con pivote parcial."""
    n = len(b)
    m = [[*row, b[i]] for i, row in enumerate(a)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        m[c], m[p] = m[p], m[c]
        for r in range(c + 1, n):
            f = m[r][c] / m[c][c]
            for k in range(c, n + 1):
                m[r][k] -= f * m[c][k]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (m[r][n] - sum(m[r][k] * x[k] for k in range(r + 1, n))) / m[r][r]
    return x


def newton(f: Callable[[Vector], Vector], x: Vector) -> Vector:
    """Newton-Raphson genérico, con el jacobiano por diferencias finitas."""
    for _ in range(NEWTON_ITER):
        fx = f(x)
        if max(abs(v) for v in fx) < NEWTON_TOL:
            return x
        columns = [
            [(a - b) / FD_STEP for a, b in zip(f([*x[:j], x[j] + FD_STEP, *x[j + 1:]]), fx,
                                               strict=True)]
            for j in range(len(x))
        ]
        jac = [list(row) for row in zip(*columns, strict=True)]
        x = [a + d for a, d in zip(x, solve(jac, [-v for v in fx]), strict=True)]
    raise NoConvergenceError


def pv_curve(y: Matrix, voltages: Sequence[float]) -> list[tuple[float, float]]:
    """Puntos (carga de N2 en MW, tensión de N2) con la tensión fijada y la carga de incógnita."""
    angles = [POS[k] for k in REF_NODES if k != SLACK]
    pq = [k for k in REF_NODES if k not in V_SPEC]
    mags = [POS[k] for k in pq if k != PV_BUS]
    q_rows = [POS[k] for k in pq]
    load = next(ld for ld in REF_LOADS if ld.bus == PV_BUS)
    x: Vector = [0.0] * len(angles) + [1.0] * len(mags) + [1.0]
    points = []
    for v2 in voltages:
        def mismatch(x: Vector, v2: float = v2) -> Vector:
            v, th = [V_SPEC.get(k, 1.0) for k in REF_NODES], [0.0] * len(REF_NODES)
            for j, i in enumerate(angles):
                th[i] = x[j]
            for j, i in enumerate(mags):
                v[i] = x[len(angles) + j]
            v[POS[PV_BUS]] = v2
            p = {**P_SPEC, PV_BUS: -load.p_mw / S_BASE_MVA * x[-1]}
            q = {**Q_SPEC, PV_BUS: -load.q_mvar / S_BASE_MVA * x[-1]}
            pc, qc = powers(y, v, th)
            return ([p.get(REF_NODES[i], 0.0) - pc[i] for i in angles]
                    + [q.get(REF_NODES[i], 0.0) - qc[i] for i in q_rows])

        x = newton(mismatch, x)
        points.append((round(x[-1] * load.p_mw, 1), v2))
    return points


__all__ = [
    "POS",
    "P_SPEC",
    "Q_SPEC",
    "SLACK",
    "V_SPEC",
    "Matrix",
    "NoConvergenceError",
    "newton",
    "powers",
    "pv_curve",
    "solve",
    "ybus",
]
