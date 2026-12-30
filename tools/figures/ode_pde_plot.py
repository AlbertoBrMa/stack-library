"""Piezas comunes de las figuras de la parte V de *Ecuaciones diferenciales* (prefijo `ode_pde`).

- `profile`: puntos (x en mm, valor) de un perfil a lo largo de la aleta, pasados por `steady`;
- `spaced_mm`: posiciones en metros de la aleta, en tramos iguales.
"""

from collections.abc import Callable, Sequence
from typing import Final

from figures.ode_pde_model import LENGTH
from figures.ode_plot import steady
from figures.plot_axes import spaced

MM: Final = 1e-3
Point = tuple[float, float]
PROFILE_STEPS: Final = 100


def spaced_mm(steps: int = PROFILE_STEPS, length: float = LENGTH) -> list[float]:
    """`steps + 1` posiciones de 0 a `length` metros."""
    return spaced(0.0, length, steps)


def profile(
    f: Callable[[float], float], steps: int = PROFILE_STEPS, length: float = LENGTH,
) -> list[tuple[float, float]]:
    """Puntos (x en mm, f(x)) con x de 0 a `length` metros, cada valor pasado por `steady`."""
    return [(steady(x / MM), steady(f(x))) for x in spaced_mm(steps, length)]


def flank_point(points: Sequence[Point], fraction: float) -> Point:
    """Primer punto del flanco de bajada donde la curva cae a `fraction` de su máximo.

    Sirve para rotular perfiles con forma de colina sin que los rótulos se pisen en la cima.
    """
    top = max(range(len(points)), key=lambda k: points[k][1])
    level = fraction * points[top][1]
    for p in points[top:]:
        if p[1] <= level:
            return p
    return points[-1]
