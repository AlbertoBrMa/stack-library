"""Capítulo 9: función de Green de y' = -(1 + 0,5·sin t)·y + x(t) para impulsos en τ = 0, 2 y 4."""

from typing import Final

from figures.calc_labels import legend
from figures.ode_osc_ident import green_varying
from figures.plot_axes import Plot, spaced, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

PLOT: Final = Plot(60.0, 30.0, 560.0, 220.0, (0.0, 8.0), (0.0, 1.0))
STEPS: Final = 800
TAUS: Final = ((0.0, BLUE), (2.0, INK), (4.0, YEL))


def draw() -> str:
    c = Canvas(660.0, 310.0)
    PLOT.frame(c, ticks(range(9)), ticks((0, 0.25, 0.5, 0.75, 1)), "t", "G(t, τ)")
    times = spaced(0.0, 8.0, STEPS)
    for tau, color in TAUS:
        PLOT.curve(c, [(t, green_varying(t, tau)) for t in times if t >= tau], color=color)
        if tau > 0:
            shifted = [(t, green_varying(t - tau, 0.0)) for t in times if t >= tau]
            PLOT.curve(c, shifted, color=MUTE, dashed=True)
    rows = [("impulso en τ = 0", BLUE), ("impulso en τ = 2", INK), ("impulso en τ = 4", YEL),
            ("la de τ = 0, desplazada", MUTE)]
    legend(c, 400.0, 40.0, rows, row=18.0, backdrop=True)
    return c.render()
