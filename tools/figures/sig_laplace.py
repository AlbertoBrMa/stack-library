"""Piezas de las figuras de Laplace (libro «Señales y control», parte II).

Bode (módulo y fase de una función H(jω) dada como función de Python), mapa de polos y ceros
sobre el plano s y curva de Nyquist. Todo se dibuja sobre `plot_axes.Plot`, que pone ejes y
rejilla; este módulo solo calcula los puntos y pinta las marcas.
"""

import cmath
import math
from collections.abc import Callable, Sequence

from figures.plot_axes import Plot, db
from figures.sig_marks import axis_line, pole_mark, zero_mark
from figures.style import INK
from figures.svg import Canvas

type Response = Callable[[complex], complex]


def unwrapped_phases(values: Sequence[complex]) -> list[float]:
    """Fases en grados sin saltos de 360° entre puntos seguidos (empieza en (-180°, 180°])."""
    phases: list[float] = []
    for value in values:
        phase = math.degrees(cmath.phase(value))
        if phases:
            while phase - phases[-1] > 180:  # noqa: PLR2004 - media vuelta
                phase -= 360
            while phase - phases[-1] < -180:  # noqa: PLR2004 - media vuelta
                phase += 360
        phases.append(phase)
    return phases


def bode_points(
    h: Response, freqs: Sequence[float]
) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    """Puntos (f, dB) y (f, grados) de H(j·2π·f) en las frecuencias dadas, en hercios."""
    values = [h(2j * math.pi * f) for f in freqs]
    mags = [(f, db(v)) for f, v in zip(freqs, values, strict=True)]
    phases = list(zip(freqs, unwrapped_phases(values), strict=True))
    return mags, phases


def draw_bode(
    c: Canvas,
    mag: Plot,
    phase: Plot,
    h: Response,
    freqs: Sequence[float],
    *,
    color: str = INK,
    dashed: bool = False,
) -> None:
    """Curvas de módulo y fase de H en las dos gráficas (ya enmarcadas con `frame`)."""
    mags, phases = bode_points(h, freqs)
    mag.curve(c, mags, color=color, dashed=dashed)
    phase.curve(c, phases, color=color, dashed=dashed)


def nyquist_points(h: Response, omegas: Sequence[float]) -> list[tuple[float, float]]:
    """Puntos (Re, Im) de H(jω) para las pulsaciones dadas, en rad/s."""
    return [(v.real, v.imag) for v in (h(1j * w) for w in omegas)]


def s_axes(c: Canvas, plot: Plot) -> None:
    """Ejes real e imaginario del plano s, si caen dentro de la gráfica."""
    (x0, x1), (y0, y1) = plot.x_range, plot.y_range
    if y0 <= 0 <= y1:
        axis_line(c, plot.px(x0, 0), plot.px(x1, 0))
    if x0 <= 0 <= x1:
        axis_line(c, plot.px(0, y0), plot.px(0, y1))


def pole(c: Canvas, plot: Plot, s: complex, *, color: str = INK) -> None:
    """Un polo: una cruz en s."""
    pole_mark(c, plot.px(s.real, s.imag), color=color)


def zero(c: Canvas, plot: Plot, s: complex, *, color: str = INK) -> None:
    """Un cero: un círculo hueco en s."""
    zero_mark(c, plot.px(s.real, s.imag), color=color)


def draw_pz(
    c: Canvas,
    plot: Plot,
    poles: Sequence[complex],
    zeros: Sequence[complex] = (),
    *,
    color: str = INK,
) -> None:
    """Mapa de polos (cruces) y ceros (círculos)."""
    for s in zeros:
        zero(c, plot, s, color=color)
    for s in poles:
        pole(c, plot, s, color=color)


def poly_eval(coeffs: Sequence[float], s: complex) -> complex:
    """Polinomio con los coeficientes de mayor a menor grado, evaluado por Horner."""
    acc: complex = 0
    for a in coeffs:
        acc = acc * s + a
    return acc


def rational(num: Sequence[float], den: Sequence[float]) -> Response:
    """H(s) = num(s)/den(s), con coeficientes de mayor a menor grado."""
    return lambda s: poly_eval(num, s) / poly_eval(den, s)


def step_response(
    a: Sequence[Sequence[float]], b: Sequence[float], t_end: float, steps: int = 2000
) -> list[tuple[float, float]]:
    """Salida y = x[0] de dx/dt = A·x + b·1 desde x = 0, con Runge-Kutta 4."""
    n = len(b)
    x = [0.0] * n
    dt = t_end / steps

    def f(state: Sequence[float]) -> list[float]:
        return [sum(a[i][j] * state[j] for j in range(n)) + b[i] for i in range(n)]

    out = [(0.0, 0.0)]
    for k in range(steps):
        k1 = f(x)
        k2 = f([xi + dt / 2 * ki for xi, ki in zip(x, k1, strict=True)])
        k3 = f([xi + dt / 2 * ki for xi, ki in zip(x, k2, strict=True)])
        k4 = f([xi + dt * ki for xi, ki in zip(x, k3, strict=True)])
        x = [
            xi + dt / 6 * (p + 2 * q + 2 * r + w)
            for xi, p, q, r, w in zip(x, k1, k2, k3, k4, strict=True)
        ]
        out.append(((k + 1) * dt, x[0]))
    return out


def second_order_step(zeta: float, wn: float, t: float) -> float:
    """Escalón unidad de ωn²/(s² + 2ζωn·s + ωn²), para ζ < 1, ζ = 1 o ζ > 1."""
    if zeta < 1:
        wd = wn * math.sqrt(1 - zeta * zeta)
        phi = math.acos(zeta)
        return 1 - math.exp(-zeta * wn * t) * math.sin(wd * t + phi) / math.sqrt(1 - zeta * zeta)
    if math.isclose(zeta, 1):
        return 1 - (1 + wn * t) * math.exp(-wn * t)
    r = math.sqrt(zeta * zeta - 1)
    p1, p2 = -wn * (zeta - r), -wn * (zeta + r)
    return 1 + (p2 * math.exp(p1 * t) - p1 * math.exp(p2 * t)) / (p1 - p2)


__all__ = [
    "Response",
    "bode_points",
    "draw_bode",
    "draw_pz",
    "nyquist_points",
    "pole",
    "poly_eval",
    "rational",
    "s_axes",
    "second_order_step",
    "step_response",
    "unwrapped_phases",
    "zero",
]
