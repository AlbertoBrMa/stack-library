"""Gráficas de fiabilidad: papel de Weibull, histogramas y curvas en escalera.

El **papel de Weibull** es una gráfica con el tiempo en escala logarítmica y, en vertical,
ln(-ln(1 - F)): en esos ejes, una distribución de Weibull es una recta de pendiente β.
`WeibullPaper` envuelve un `plot_axes.Plot` con el eje vertical ya transformado y rotula las
marcas con la probabilidad acumulada en tanto por ciento. `bars` dibuja un histograma (barras
entre bordes dados) y `steps` una curva en escalera (Kaplan-Meier, fiabilidad empírica).
"""

import itertools
import math
import random
from collections.abc import Sequence
from dataclasses import dataclass

from figures.plot_axes import Plot, Tick, decimal
from figures.style import ACCENT, BLUE, INK, STROKE, Tone
from figures.svg import Canvas

DEFAULT_PERCENTS = (1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 63.2, 90.0, 99.0)
BAR_STROKE = 1.0
MLE_BETA_RANGE = (0.05, 20.0)   # β de cualquier componente real cae aquí con mucho margen
MLE_BISECTION_STEPS = 100


class ProbabilityError(ValueError):
    def __init__(self, value: float) -> None:
        super().__init__(f"una probabilidad acumulada va entre 0 y 1 (sin incluirlos), no {value}")


def weibull_y(fraction: float) -> float:
    """Ordenada del papel de Weibull para una probabilidad acumulada F (0 < F < 1)."""
    if not 0 < fraction < 1:
        raise ProbabilityError(fraction)
    return math.log(-math.log(1 - fraction))


def weibull_cdf(t: float, beta: float, eta: float) -> float:
    """F(t) = 1 - exp(-(t/η)^β)."""
    return 1 - math.exp(-((t / eta) ** beta))


def weibull_hazard(t: float, beta: float, eta: float) -> float:
    """h(t) = (β/η)·(t/η)^(β-1), la tasa de fallos instantánea."""
    return float(beta / eta * (t / eta) ** (beta - 1))


def percent_label(percent: float) -> str:
    """Rótulo de una marca en %: «63,2 %», «1 %»."""
    return f"{decimal(percent)} %"


@dataclass(frozen=True)
class WeibullPaper:
    """Papel de Weibull en el rectángulo (left, top, width, height) del lienzo.

    `t_range` es el rango de tiempos (escala logarítmica) y `f_range` el de probabilidades
    acumuladas, como fracciones entre 0 y 1.
    """

    left: float
    top: float
    width: float
    height: float
    t_range: tuple[float, float]
    f_range: tuple[float, float]

    @property
    def plot(self) -> Plot:
        y_range = (weibull_y(self.f_range[0]), weibull_y(self.f_range[1]))
        return Plot(self.left, self.top, self.width, self.height, self.t_range, y_range, x_log=True)

    def frame(
        self,
        c: Canvas,
        t_ticks: Sequence[Tick],
        x_label: str,
        y_label: str = "fallados, F(t)",
        percents: Sequence[float] = DEFAULT_PERCENTS,
    ) -> None:
        lo, hi = self.f_range
        y_ticks = [
            (weibull_y(p / 100), percent_label(p)) for p in percents if lo <= p / 100 <= hi
        ]
        self.plot.frame(c, t_ticks, y_ticks, x_label, y_label, x_grid=True)

    def point(self, c: Canvas, t: float, fraction: float, *, color: str = BLUE) -> None:
        c.circle(*self.plot.px(t, weibull_y(fraction)), 3.5, fill=color)

    def hollow(self, c: Canvas, t: float, fraction: float, *, color: str = INK) -> None:
        """Marca hueca: un punto que no es un fallo (censurado) o que se quiere distinguir."""
        c.circle(*self.plot.px(t, weibull_y(fraction)), 3.5, fill="none", stroke=color)

    def line(
        self, c: Canvas, beta: float, eta: float, *, color: str = INK, dashed: bool = False
    ) -> None:
        """La recta de una Weibull (β, η), recortada al rango de probabilidades del papel."""
        y_lo, y_hi = self.plot.y_range
        t_lo, t_hi = self.t_range
        # y = β·(ln t - ln η): despejamos los tiempos de los extremos verticales.
        t_a = max(t_lo, eta * math.exp(y_lo / beta))
        t_b = min(t_hi, eta * math.exp(y_hi / beta))
        ys = [beta * (math.log(t) - math.log(eta)) for t in (t_a, t_b)]
        self.plot.curve(c, list(zip((t_a, t_b), ys, strict=True)), color=color, dashed=dashed)


def bars(
    c: Canvas, plot: Plot, edges: Sequence[float], heights: Sequence[float], *,
    tone: Tone = ACCENT, gap: float = 0.0, width: float = BAR_STROKE,
) -> None:
    """Histograma: una barra entre cada par de bordes consecutivos, con la altura dada.

    Las barras que no pasan del suelo del eje no se dibujan y las que pasan del techo se
    recortan en él; `gap` deja ese hueco (en px) entre barras vecinas.
    """
    floor, ceiling = plot.y_range
    for (a, b), h in zip(itertools.pairwise(edges), heights, strict=True):
        if h <= floor:
            continue
        x0, x1 = plot.x(a) + gap / 2, plot.x(b) - gap / 2
        top = plot.y(min(h, ceiling))
        c.rect(x0, top, x1 - x0, plot.y(floor) - top, tone=tone, radius=0, width=width)


def steps(
    c: Canvas, plot: Plot, times: Sequence[float], values: Sequence[float], *,
    start: tuple[float, float] = (0.0, 1.0), end: float | None = None,
    color: str = INK, width: float = STROKE,
) -> None:
    """Curva en escalera: vale `start[1]` hasta el primer tiempo y salta a cada valor en su tiempo.

    `end` alarga el último escalón hasta ese tiempo (por defecto, hasta el último salto).
    """
    x, y = start
    points = [(x, y)]
    for t, v in zip(times, values, strict=True):
        points += [(t, y), (t, v)]
        y = v
    if end is not None:
        points.append((end, y))
    plot.curve(c, points, color=color, width=width)


type Unit = tuple[float, bool]


def censored_sample(n: int, beta: float, eta: float, stop: float, seed: int) -> list[Unit]:
    """Ensayo de muestra: n vidas Weibull cortadas en `stop`; (tiempo, ¿falló?), ordenadas."""
    rng = random.Random(seed)  # noqa: S311 - datos de muestra con semilla fija
    units = []
    for _ in range(n):
        t = rng.weibullvariate(eta, beta)
        units.append((min(t, stop), t <= stop))
    return sorted(units)


def johnson_ranks(units: Sequence[Unit]) -> list[tuple[float, float]]:
    """(tiempo, F) de cada fallo con el rango ajustado de Johnson y la fórmula de Bernard."""
    n = len(units)
    order, points = 0.0, []
    # Con empates, el fallo va antes que la unidad censurada (la censura sigue en riesgo).
    for i, (t, failed) in enumerate(sorted(units, key=lambda u: (u[0], not u[1]))):
        if failed:
            order += (n + 1 - order) / (1 + n - i)
            points.append((t, (order - 0.3) / (n + 0.4)))
    return points


class NoFailuresError(ValueError):
    def __init__(self) -> None:
        super().__init__("la máxima verosimilitud necesita al menos un fallo")


class NonPositiveTimeError(ValueError):
    def __init__(self, t: float) -> None:
        super().__init__(f"los tiempos de una Weibull son positivos, no {t}")


def weibull_mle(units: Sequence[Unit]) -> tuple[float, float]:
    """(β, η) de máxima verosimilitud con censura por la derecha, β por bisección.

    Lanza `NoFailuresError` si no hay ningún fallo y `NonPositiveTimeError` con un tiempo <= 0.
    """
    failures = [t for t, failed in units if failed]
    if not failures:
        raise NoFailuresError
    for t, _ in units:
        if t <= 0:
            raise NonPositiveTimeError(t)
    mean_log = sum(math.log(t) for t in failures) / len(failures)

    def score(b: float) -> float:
        total = math.fsum(t**b for t, _ in units)
        weighted = math.fsum(t**b * math.log(t) for t, _ in units)
        return weighted / total - 1 / b - mean_log

    lo, hi = MLE_BETA_RANGE
    for _ in range(MLE_BISECTION_STEPS):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if score(mid) < 0 else (lo, mid)
    beta = (lo + hi) / 2
    return beta, (math.fsum(t**beta for t, _ in units) / len(failures)) ** (1 / beta)


def rank_regression(points: Sequence[tuple[float, float]]) -> tuple[float, float]:
    """(β, η) por mínimos cuadrados de ln(-ln(1 - F)) sobre ln t."""
    xs = [math.log(t) for t, _ in points]
    ys = [weibull_y(f) for _, f in points]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    beta = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True)) / sum(
        (x - mx) ** 2 for x in xs)
    return beta, math.exp(mx - my / beta)


__all__ = [
    "BAR_STROKE",
    "DEFAULT_PERCENTS",
    "NoFailuresError",
    "NonPositiveTimeError",
    "ProbabilityError",
    "Unit",
    "WeibullPaper",
    "bars",
    "censored_sample",
    "johnson_ranks",
    "percent_label",
    "rank_regression",
    "steps",
    "weibull_cdf",
    "weibull_hazard",
    "weibull_mle",
    "weibull_y",
]
