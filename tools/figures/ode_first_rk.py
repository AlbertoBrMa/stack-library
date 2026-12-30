"""Los métodos de Runge-Kutta del proyecto del capítulo 5, para sus figuras.

Las tablas de Butcher son las del capítulo (Euler, Heun, punto medio, RK4 y la regla 3/8), con
`Fraction`; `rk_step` ejecuta una tabla cualquiera con `float` (con `ode_plot.combine`), salvo la
de RK4, que va siempre por `ode_plot.rk4_step`, el RK4 de todas las figuras del libro. `rk_solve`
devuelve el estado final, y `final_error` el error máximo de las componentes frente a la solución
exacta, pasado por `ode_plot.steady` con `ERROR_DIGITS` cifras.
"""

from dataclasses import dataclass
from fractions import Fraction

from figures.ode_plot import State, System, combine, rk4_step, steady

ERROR_DIGITS = 4


class StepsError(ValueError):
    def __init__(self, steps: int) -> None:
        super().__init__(f"hace falta al menos un paso, no {steps}")


@dataclass(frozen=True)
class Tableau:
    name: str
    c: tuple[Fraction, ...]
    a: tuple[tuple[Fraction, ...], ...]
    b: tuple[Fraction, ...]


def _f(n: int, d: int = 1) -> Fraction:
    return Fraction(n, d)


EULER = Tableau("Euler", (_f(0),), ((),), (_f(1),))
HEUN = Tableau("Heun", (_f(0), _f(1)), ((), (_f(1),)), (_f(1, 2), _f(1, 2)))
MIDPOINT = Tableau("punto medio", (_f(0), _f(1, 2)), ((), (_f(1, 2),)), (_f(0), _f(1)))
RK4 = Tableau(
    "RK4", (_f(0), _f(1, 2), _f(1, 2), _f(1)),
    ((), (_f(1, 2),), (_f(0), _f(1, 2)), (_f(0), _f(0), _f(1))),
    (_f(1, 6), _f(1, 3), _f(1, 3), _f(1, 6)),
)
RK38 = Tableau(
    "regla 3/8", (_f(0), _f(1, 3), _f(2, 3), _f(1)),
    ((), (_f(1, 3),), (_f(-1, 3), _f(1)), (_f(1), _f(-1), _f(1))),
    (_f(1, 8), _f(3, 8), _f(3, 8), _f(1, 8)),
)
TABLEAUS = (EULER, HEUN, MIDPOINT, RK4, RK38)


def _floats(weights: tuple[Fraction, ...]) -> tuple[float, ...]:
    return tuple(float(w) for w in weights)


def rk_step(tableau: Tableau, f: System, t: float, y: State, h: float) -> State:
    """Un paso del método de la tabla (RK4, con `rk4_step`)."""
    if tableau is RK4:
        return rk4_step(f, t, y, h)
    ks: list[State] = []
    for ci, row in zip(tableau.c, tableau.a, strict=True):
        ks.append(f(t + float(ci) * h, combine(y, h, _floats(row), ks)))
    return combine(y, h, _floats(tableau.b), ks)


def rk_solve(tableau: Tableau, f: System, t0: float, y0: State, t_end: float,
             steps: int) -> State:
    """Estado en t_end tras `steps` pasos iguales."""
    if steps < 1:
        raise StepsError(steps)
    h = (t_end - t0) / steps
    y = y0
    for k in range(steps):
        y = rk_step(tableau, f, t0 + k * h, y, h)
    return y


def final_error(tableau: Tableau, f: System, t0: float, y0: State, t_end: float, steps: int,
                exact: State) -> float:
    y = rk_solve(tableau, f, t0, y0, t_end, steps)
    return steady(max(abs(a - b) for a, b in zip(y, exact, strict=True)), ERROR_DIGITS)


__all__ = [
    "ERROR_DIGITS", "EULER", "HEUN", "MIDPOINT", "RK4", "RK38", "TABLEAUS", "StepsError", "Tableau",
    "final_error", "rk_solve", "rk_step",
]
