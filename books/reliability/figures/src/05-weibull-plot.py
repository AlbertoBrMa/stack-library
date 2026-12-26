"""Capítulo 5: el lote de 50 unidades en papel de Weibull, con la regresión y la verosimilitud."""

from figures.plot_axes import ticks
from figures.rel_stats import (
    WeibullPaper,
    censored_sample,
    johnson_ranks,
    rank_regression,
    weibull_mle,
)
from figures.style import INK, MUTE, YEL
from figures.svg import Canvas

UNITS = censored_sample(50, 2.0, 5000, 3000, seed=7)
STOP = 3000


def draw() -> str:
    c = Canvas(640, 420)
    paper = WeibullPaper(90, 40, 500, 300, (200, 20_000), (0.01, 0.99))
    t_ticks = ticks([200, 500, 1000, 2000, 5000, 10_000, 20_000], unit="h")
    paper.frame(c, t_ticks, "horas de ensayo", percents=(1, 2, 5, 10, 20, 40, 63.2, 90, 99))
    ax = paper.plot
    c.line([ax.px(STOP, ax.y_range[0]), ax.px(STOP, ax.y_range[1])], color=MUTE, dashed=True)
    points = johnson_ranks(UNITS)
    paper.line(c, 2.0, 5000, color=MUTE, dashed=True)
    beta_rr, eta_rr = rank_regression(points)
    paper.line(c, beta_rr, eta_rr, color=YEL)
    beta_mv, eta_mv = weibull_mle(UNITS)
    paper.line(c, beta_mv, eta_mv, color=INK)
    for t, f in points:
        paper.point(c, t, f)
    ax.note(c, STOP * 1.05, ax.y_range[0] + 0.25, "fin del ensayo", color=MUTE)
    ax.label(c, 210, 0.9, f"regresión: β = {beta_rr:.2f}".replace(".", ","), YEL)
    ax.label(c, 210, 0.35, f"verosimilitud: β = {beta_mv:.2f}".replace(".", ","), INK)
    ax.label(c, 210, -0.2, "verdadera: β = 2, η = 5000 h", MUTE)
    return c.render()
