"""Capítulo 16: cobertura de los intervalos creíbles del 95 %, con priori plana y del historial."""

from functools import partial
from typing import Final

from figures.calc_common import shade_under
from figures.calc_labels import legend
from figures.plot_axes import Plot, spaced, ticks
from figures.prob_stat_bayes_model import (
    FLAT_PRIOR,
    HISTORY_PRIOR,
    LEVEL,
    beta_name,
    beta_pdf,
    coverage,
    credible_intervals,
)
from figures.style import BLUE, MUTE, MUTED, YEL
from figures.svg import Canvas

AX: Final = Plot(70, 30, 540, 270, (0.0, 0.12), (0.0, 1.0))
STEPS: Final = 480
PRIOR_HEIGHT: Final = 0.35      # la densidad de la priori, escalada para que su máximo llegue aquí


def _scaled_prior(p: float, peak: float) -> float:
    return PRIOR_HEIGHT * beta_pdf(p, *HISTORY_PRIOR) / peak


def draw() -> str:
    c = Canvas(640, 360)
    xs = spaced(*AX.x_range, STEPS)
    peak = max(beta_pdf(p, *HISTORY_PRIOR) for p in xs)
    shade_under(AX, c, partial(_scaled_prior, peak=peak), AX.x_range, fill=MUTED.stroke,
                opacity=0.15)
    AX.frame(c, ticks((0, 0.02, 0.04, 0.06, 0.08, 0.1, 0.12), digits=2),
             ticks((0, 0.2, 0.4, 0.6, 0.8, 1.0), digits=1), "tasa de defectos verdadera",
             "cobertura")
    c.line([AX.px(0.0, LEVEL), AX.px(0.12, LEVEL)], color=MUTE, width=1.0, dashed=True)
    for prior, color in ((FLAT_PRIOR, YEL), (HISTORY_PRIOR, BLUE)):
        intervals = credible_intervals(prior)
        AX.curve(c, [(p, coverage(p, intervals)) for p in xs], color=color)
    legend(c, AX.x(0.062), AX.y(0.82),
           [(f"priori plana, {beta_name(FLAT_PRIOR)}", YEL),
            (f"priori del historial, {beta_name(HISTORY_PRIOR)}", BLUE)],
           backdrop=True)
    AX.note(c, 0.03, 0.12, "densidad de la priori del historial (sin escala)", color=MUTE)
    return c.render()
