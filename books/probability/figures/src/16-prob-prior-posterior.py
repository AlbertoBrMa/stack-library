"""Capítulo 16: priori Beta(2, 98), verosimilitud de 3 malas de 50 y posteriori Beta(5, 145)."""

from functools import partial
from typing import Final

from figures.calc_common import shade_under
from figures.calc_labels import legend
from figures.plot_axes import Plot, decimal, ticks
from figures.prob_plot import vline
from figures.prob_stat_bayes_model import (
    BAD,
    BOARDS,
    HISTORY_PRIOR,
    beta_inc,
    beta_name,
    beta_pdf,
)
from figures.style import BLUE, BLUE_BG, INK, MUTE, YEL
from figures.svg import Canvas

AX: Final = Plot(70, 30, 540, 270, (0.0, 0.2), (0.0, 40.0))
THRESHOLD: Final = 0.05


def draw() -> str:
    c = Canvas(640, 360)
    a0, b0 = HISTORY_PRIOR
    prior = partial(beta_pdf, a=a0, b=b0)
    likelihood = partial(beta_pdf, a=BAD + 1.0, b=BOARDS - BAD + 1.0)
    posterior = partial(beta_pdf, a=a0 + BAD, b=b0 + BOARDS - BAD)
    shade_under(AX, c, posterior, (THRESHOLD, AX.x_range[1]), fill=BLUE_BG)
    AX.frame(c, ticks((0, 0.05, 0.1, 0.15, 0.2), digits=2), ticks((0, 10, 20, 30, 40)),
             "tasa de defectos p", "densidad")
    vline(AX, c, THRESHOLD, color=INK, dashed=True, width=1.0)
    AX.function(c, prior, color=MUTE, dashed=True)
    AX.function(c, likelihood, color=YEL)
    AX.function(c, posterior, color=BLUE)
    after = (a0 + BAD, b0 + BOARDS - BAD)
    tail = 1 - beta_inc(*after, THRESHOLD)
    AX.label(c, 0.07, 6.0, f"P(p > {decimal(THRESHOLD)}) = {decimal(tail, 3)}", color=BLUE)
    legend(c, AX.x(0.105), AX.y(36.0),
           [(f"priori {beta_name(HISTORY_PRIOR)}", MUTE),
            (f"verosimilitud, {BAD} de {BOARDS} (normalizada)", YEL),
            (f"posteriori {beta_name(after)}", BLUE)], backdrop=True)
    return c.render()
