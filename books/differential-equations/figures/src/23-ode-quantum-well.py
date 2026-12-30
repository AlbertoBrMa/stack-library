"""Capítulo 23: el pozo cuántico de 1 nm y 1 eV, con sus dos estados ligados."""

from functools import partial
from typing import Final

from figures.ode_pde_bvp_model import WELL_DEPTH, WELL_HALF, well_levels, well_state
from figures.ode_plot import steady
from figures.plot_axes import Plot, decimal, spaced, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 560.0
HEIGHT: Final = 330.0
X_SPAN: Final = 1.0                  # nm a cada lado
PLOT: Final = Plot(56.0, 28.0, 400.0, 240.0, (-X_SPAN, X_SPAN), (0.0, 1.2))
WAVE_SCALE: Final = 0.16             # eV por unidad de ψ, escala arbitraria
STEPS: Final = 400
LABEL_DX: Final = 0.02


def _potential(c: Canvas) -> None:
    lo, hi = -WELL_HALF, WELL_HALF
    corners = [(-X_SPAN, WELL_DEPTH), (lo, WELL_DEPTH), (lo, 0.0), (hi, 0.0), (hi, WELL_DEPTH),
               (X_SPAN, WELL_DEPTH)]
    c.line([PLOT.px(x, y) for x, y in corners], color=INK)


def _state(c: Canvas, energy: float, *, even: bool, color: str) -> None:
    level = steady(energy)
    PLOT.curve(c, [(-X_SPAN, level), (X_SPAN, level)], color=MUTE, dashed=True)
    psi = partial(well_state, energy=energy, even=even)
    PLOT.curve(c, [(steady(x), steady(level + WAVE_SCALE * psi(x)))
                   for x in spaced(-X_SPAN, X_SPAN, STEPS)], color=color)
    PLOT.label(c, X_SPAN + LABEL_DX, level, f"{decimal(level, 3)} eV", color=color)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks([-1, -0.5, 0, 0.5, 1]), ticks([0, 0.2, 0.4, 0.6, 0.8, 1, 1.2]),
               "x (nm)", "energía (eV)")
    _potential(c)
    ground, excited = well_levels()
    _state(c, ground, even=True, color=BLUE)
    _state(c, excited, even=False, color=YEL)
    return c.render()
