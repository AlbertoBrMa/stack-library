"""Runge-Kutta con paso adaptativo del capítulo 15 de *Ecuaciones diferenciales*, para las figuras.

Única fuente de las tablas encajadas (Fehlberg 4(5) y Dormand-Prince 5(4)), del control del paso
y de la órbita de Kepler de referencia de las figuras del capítulo 15 (y de las que comparan con
él en los capítulos 16 y 19). Son las mismas cuentas que el capítulo programa a la vista:

- `EmbeddedTableau`, `FEHLBERG`, `DORMAND_PRINCE`: las parejas, con los pesos en `float`;
- `embedded_step` y `error_norm`: un paso con su estimación del error, y su tamaño escalado;
- `adaptive`: el bucle de prueba y error, que devuelve un `Run` con los pasos aceptados, los
  rechazados y las evaluaciones de f;
- `kepler`, `KEPLER_START`, `orbit_error`: la órbita de excentricidad 0,9 (GM = 1, semieje 1).

El factor de cambio del paso pasa por la libm (`**`): se redondea con `ode_plot.steady` para que
la secuencia de pasos de una figura no dependa del último bit.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Final

from figures.ode_plot import State, System, combine, steady

SAFETY: Final = 0.9
GROW_MAX: Final = 5.0
SHRINK_MAX: Final = 0.2
START_STEP: Final = 0.01

KEPLER_E: Final = 0.9
KEPLER_PERIOD: Final = 2 * math.pi
KEPLER_START: Final = (1 - KEPLER_E, 0.0, 0.0, math.sqrt((1 + KEPLER_E) / (1 - KEPLER_E)))

F = Fraction


@dataclass(frozen=True)
class EmbeddedTableau:
    """Pareja encajada: `b` avanza, `d` = b - b̂ estima el error; `q` es el orden menor."""

    c: tuple[float, ...]
    a: tuple[tuple[float, ...], ...]
    b: tuple[float, ...]
    d: tuple[float, ...]
    q: int
    fsal: bool

    @property
    def stages(self) -> int:
        return len(self.c)


def tableau(
    c: Sequence[Fraction], a: Sequence[Sequence[Fraction]], b: Sequence[Fraction],
    other: Sequence[Fraction], *, q: int, fsal: bool,
) -> EmbeddedTableau:
    return EmbeddedTableau(
        tuple(float(x) for x in c), tuple(tuple(float(x) for x in row) for row in a),
        tuple(float(x) for x in b), tuple(float(x - y) for x, y in zip(b, other, strict=True)),
        q, fsal,
    )


FEHLBERG: Final = tableau(
    [F(0), F(1, 4), F(3, 8), F(12, 13), F(1), F(1, 2)],
    [[], [F(1, 4)], [F(3, 32), F(9, 32)], [F(1932, 2197), F(-7200, 2197), F(7296, 2197)],
     [F(439, 216), F(-8), F(3680, 513), F(-845, 4104)],
     [F(-8, 27), F(2), F(-3544, 2565), F(1859, 4104), F(-11, 40)]],
    [F(25, 216), F(0), F(1408, 2565), F(2197, 4104), F(-1, 5), F(0)],
    [F(16, 135), F(0), F(6656, 12825), F(28561, 56430), F(-9, 50), F(2, 55)],
    q=4, fsal=False,
)
_DP_B: Final = [F(35, 384), F(0), F(500, 1113), F(125, 192), F(-2187, 6784), F(11, 84)]
DORMAND_PRINCE: Final = tableau(
    [F(0), F(1, 5), F(3, 10), F(4, 5), F(8, 9), F(1), F(1)],
    [[], [F(1, 5)], [F(3, 40), F(9, 40)], [F(44, 45), F(-56, 15), F(32, 9)],
     [F(19372, 6561), F(-25360, 2187), F(64448, 6561), F(-212, 729)],
     [F(9017, 3168), F(-355, 33), F(46732, 5247), F(49, 176), F(-5103, 18656)], _DP_B],
    [*_DP_B, F(0)],
    [F(5179, 57600), F(0), F(7571, 16695), F(393, 640), F(-92097, 339200), F(187, 2100),
     F(1, 40)],
    q=4, fsal=True,
)


def embedded_step(
    f: System, t: float, y: State, h: float, tab: EmbeddedTableau, k1: State,
) -> tuple[State, State, list[State]]:
    """(nuevo estado, estimación del error, etapas) de un paso desde (t, y), con k1 = f(t, y)."""
    ks = [k1]
    for ci, row in zip(tab.c[1:], tab.a[1:], strict=True):
        ks.append(f(t + ci * h, combine(y, h, row, ks)))
    new = combine(y, h, tab.b, ks)
    error = tuple(h * sum(d * k[j] for d, k in zip(tab.d, ks, strict=True)) for j in range(len(y)))
    return new, error, ks


def error_norm(error: State, y: State, new: State, tol: float) -> float:
    """Media cuadrática del error dividido entre tol·(1 + máx(|y|, |nuevo|)) (rtol = atol)."""
    scaled = [e / (tol + tol * max(abs(a), abs(b))) for e, a, b in zip(error, y, new, strict=True)]
    return math.sqrt(sum(x * x for x in scaled) / len(scaled))


def step_factor(err: float, q: int) -> float:
    """0,9·err^(-1/(q+1)), redondeado para no depender de la libm."""
    return GROW_MAX if err == 0 else steady(SAFETY * err ** (-1 / (q + 1)))


@dataclass
class Run:
    """Lo que deja una integración: pasos aceptados (t, y), rechazos (t, h) y evaluaciones."""

    points: list[tuple[float, State]]
    rejected: list[tuple[float, float]] = field(default_factory=list)
    evaluations: int = 0

    def steps(self) -> list[tuple[float, float]]:
        """(t al principio del paso, h) de cada paso aceptado."""
        return [(a[0], b[0] - a[0]) for a, b in zip(self.points, self.points[1:], strict=False)]


def adaptive(
    f: System, t0: float, y0: State, t_end: float, tab: EmbeddedTableau, tol: float,
    h: float = START_STEP,
) -> Run:
    """Integra de t0 a t_end con la pareja `tab` y el control del paso del capítulo 15."""
    t, y, k1 = t0, y0, f(t0, y0)
    run = Run([(t, y)], evaluations=1)
    while t < t_end:
        h = min(h, t_end - t)
        new, error, ks = embedded_step(f, t, y, h, tab, k1)
        run.evaluations += tab.stages - 1
        err = error_norm(error, y, new, tol)
        factor = step_factor(err, tab.q)
        if err <= 1:
            t, y = t + h, new
            run.points.append((t, y))
            k1 = ks[-1] if tab.fsal else f(t, y)
            run.evaluations += 0 if tab.fsal else 1
            h *= min(GROW_MAX, max(SHRINK_MAX, factor))
        else:
            run.rejected.append((t, h))
            h *= max(SHRINK_MAX, factor)
    return run


def kepler(_t: float, y: State) -> State:
    """r″ = -r/|r|³ con el estado (x, y, vx, vy); solo raíces cuadradas (exactas)."""
    x, yy, vx, vy = y
    r = math.sqrt(x * x + yy * yy)
    r3 = r * r * r
    return (vx, vy, -x / r3, -yy / r3)


def orbit_error(y: State) -> float:
    """Distancia del estado final al perihelio de partida."""
    return math.hypot(y[0] - KEPLER_START[0], y[1] - KEPLER_START[1])


__all__ = [
    "DORMAND_PRINCE", "FEHLBERG", "KEPLER_E", "KEPLER_PERIOD", "KEPLER_START", "EmbeddedTableau",
    "Run", "adaptive", "embedded_step", "error_norm", "kepler", "orbit_error", "step_factor",
    "tableau",
]
