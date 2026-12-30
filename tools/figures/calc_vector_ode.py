"""El método de Euler del capítulo 25 de *Cálculo*.

Las ecuaciones del RC de referencia que resuelve (`rc_charging_rate`, `rc_discharging_rate`) y su
solución exacta (`rc_charge_from`) están en `calc_model_rc`.
"""

from collections.abc import Callable

type Slope = Callable[[float, float], float]


def euler(f: Slope, t0: float, y0: float, h: float, steps: int) -> list[tuple[float, float]]:
    """Puntos (t, y) del método de Euler, y_(k+1) = y_k + h·f(t_k, y_k), con t_k = t0 + k·h."""
    points = [(t0, y0)]
    y = y0
    for k in range(steps):
        y += h * f(t0 + k * h, y)
        points.append((t0 + (k + 1) * h, y))
    return points


__all__ = ["Slope", "euler"]
