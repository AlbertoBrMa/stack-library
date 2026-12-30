"""El integrador BDF de paso variable del capítulo 19 de *Ecuaciones diferenciales*.

La misma lógica que la solución del proyecto (BDF1 para arrancar y BDF2 después, Newton
simplificado con jacobiano por diferencias, error local con diferencias divididas, paso entre
x0,2 y x2), escrita con tipos y sin libm: el rectificador usa `poly_sin` y `poly_exp`, para que las
decisiones del control del paso (aceptar, rechazar) no dependan del último bit de otra máquina.
Los sistemas lineales de Newton se resuelven con `linalg.solve` y el Van der Pol rígido es el de
referencia (`ode_model_ref`, μ = VDP_MU[1]), con el estado en listas.
"""

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Final

from figures.linalg import solve
from figures.ode_model_ref import VDP_MU
from figures.ode_model_ref import van_der_pol as reference_van_der_pol
from figures.ode_num_chaos import poly_sin

Vector = list[float]
Rhs = Callable[[float, Vector], Vector]

DELTA_JAC: Final = 1.5e-8
TOL_NEWTON: Final = 0.03
MAX_NEWTON: Final = 6
STALL: Final = 0.9
SAFETY: Final = 0.9
GROW: Final = 2.0
SHRINK: Final = 0.2
NEWTON_CUT: Final = 4.0
EXP_TERMS: Final = 18
LN2: Final = 0.6931471805599453
RECT_PEAK: Final = 12.7279
RECT_W: Final = 100 * math.pi
RECT_IS: Final = 1.2e-9
RECT_NVT: Final = 1.75 * 0.025865
RECT_GMIN: Final = 1e-12
RECT_RL: Final = 1e3
RECT_C: Final = 220e-6


def poly_exp(x: float) -> float:
    """e^x con x = k·ln 2 + r, |r| ≤ ln2/2, Taylor para e^r y `math.ldexp` (exacto)."""
    k = round(x / LN2)
    r = x - k * LN2
    term, total = 1.0, 1.0
    for n in range(1, EXP_TERMS):
        term *= r / n
        total += term
    return math.ldexp(total, k)


_STIFF_VDP: Final = reference_van_der_pol(VDP_MU[1])


def van_der_pol(t: float, y: Vector) -> Vector:
    return list(_STIFF_VDP(t, tuple(y)))


def source(t: float) -> float:
    return RECT_PEAK * poly_sin(RECT_W * t)


def rectifier(t: float, y: Vector) -> Vector:
    """C·v' = IS·(e^(u/(N·VT)) - 1) + gmin·u - v/RL, con u = vs - v."""
    u = source(t) - y[0]
    diode = RECT_IS * (poly_exp(u / RECT_NVT) - 1) + RECT_GMIN * u
    return [(diode - y[0] / RECT_RL) / RECT_C]


def jacobian(f: Rhs, t: float, y: Vector) -> list[Vector]:
    fy, n = f(t, y), len(y)
    cols = []
    for j in range(n):
        d = DELTA_JAC * max(1.0, abs(y[j]))
        fd = f(t, [v + d * (i == j) for i, v in enumerate(y)])
        cols.append([(a - b) / d for a, b in zip(fd, fy, strict=True)])
    return [[cols[j][i] for j in range(n)] for i in range(n)]


def rms(values: Sequence[float], weights: Sequence[float]) -> float:
    return math.sqrt(sum((v / w) ** 2 for v, w in zip(values, weights, strict=True)) / len(values))


@dataclass
class Run:
    """Puntos aceptados, sus pasos y el jacobiano que se reutiliza."""

    f: Rhs
    rtol: float
    atol: float
    ts: list[float] = field(default_factory=list)
    ys: list[Vector] = field(default_factory=list)
    jac: list[Vector] | None = None
    fresh: bool = False


def newton(run: Run, t: float, guess: Vector, psi: Vector, hg: float, w: Vector) -> Vector | None:
    if run.jac is None:
        run.jac, run.fresh = jacobian(run.f, t, guess), True
    n = len(guess)
    m = [[(i == j) - hg * run.jac[i][j] for j in range(n)] for i in range(n)]
    y, last = list(guess), math.inf
    for _ in range(MAX_NEWTON):
        fy = run.f(t, y)
        d = solve(m, [psi[i] + hg * fy[i] - y[i] for i in range(n)])
        y = [a + b for a, b in zip(y, d, strict=True)]
        size = rms(d, w)
        if size < TOL_NEWTON:
            return y
        if size > STALL * last:
            return None
        last = size
    return None


def divided(ts: Sequence[float], ys: Sequence[Vector]) -> Vector:
    table = [list(y) for y in ys]
    for k in range(1, len(ts)):
        table = [[(b - a) / (ts[i + k] - ts[i])
                  for a, b in zip(table[i], table[i + 1], strict=True)]
                 for i in range(len(table) - 1)]
    return table[0]


def local_error(run: Run, order: int, t: float, y: Vector) -> Vector:
    h = t - run.ts[-1]
    if order == 1:
        return [h * h * v for v in divided([*run.ts[-2:], t], [*run.ys[-2:], y])]
    hp = run.ts[-1] - run.ts[-2]
    d3 = divided([*run.ts[-3:], t], [*run.ys[-3:], y])
    return [v * h * h * (h + hp) ** 2 / (2 * h + hp) for v in d3]


def attempt(run: Run, h: float) -> tuple[Vector | None, float, int]:
    """Un intento: estado nuevo (None si Newton falla), norma del error y exponente del factor."""
    q = min(2, len(run.ts))
    hp = run.ts[-1] - run.ts[-2] if len(run.ts) > 1 else h
    prev = run.ys[-2] if len(run.ys) > 1 else run.ys[-1]
    w_ratio = h / hp
    gamma, a, b = ((1.0, 1.0, 0.0) if q == 1 else
                   ((1 + w_ratio) / (1 + 2 * w_ratio), (1 + w_ratio) ** 2 / (1 + 2 * w_ratio),
                    -w_ratio * w_ratio / (1 + 2 * w_ratio)))
    psi = [a * u + b * v for u, v in zip(run.ys[-1], prev, strict=True)]
    guess = [u + (u - v) * w_ratio for u, v in zip(run.ys[-1], prev, strict=True)]
    w = [run.atol + run.rtol * abs(v) for v in run.ys[-1]]
    try:
        y = newton(run, run.ts[-1] + h, guess, psi, gamma * h, w)
    except OverflowError:
        y = None
    if y is None or len(run.ts) < q + 1:
        return y, 0.0, 1
    return y, rms(local_error(run, q, run.ts[-1] + h, y), w), q + 1


def bdf(f: Rhs, span: tuple[float, float], y0: Vector, *, rtol: float, atol: float,
        h0: float = 1e-6, h_max: float = math.inf) -> Run:
    run = Run(f, rtol, atol, [span[0]], [list(y0)])
    h = h0
    while span[1] - run.ts[-1] > 1e-12 * abs(span[1]):
        h = min(h, h_max, span[1] - run.ts[-1])
        y, err, power = attempt(run, h)
        if y is None:
            h = h / NEWTON_CUT if run.fresh else h
            run.jac = None
            continue
        run.fresh = False
        if err <= 1.0:
            run.ts.append(run.ts[-1] + h)
            run.ys.append(y)
        h *= min(GROW, max(SHRINK, SAFETY * max(err, 1e-10) ** (-1 / power)))
    return run


__all__ = ["Run", "bdf", "poly_exp", "rectifier", "source", "van_der_pol"]
