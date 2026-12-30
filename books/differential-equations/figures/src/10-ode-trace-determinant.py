"""Capítulo 10: el plano traza-determinante, con el RLC de referencia al variar R."""

from typing import Final

from figures.calc_common import dot
from figures.ode_model_ref import RLC_C, RLC_L
from figures.plot_axes import Plot, decimal, sample, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE, YEL, YEL_BG
from figures.svg import Canvas

TAU_UNIT: Final = 1e4               # s⁻¹ por unidad del eje horizontal
DET_UNIT: Final = 1e8               # s⁻² por unidad del eje vertical
AX: Final = Plot(70, 30, 560, 330, (-3.2, 3.2), (-1.2, 3.0))
RESISTORS: Final = (-20.0, 0.0, 20.0, 200.0)
OFF_SCALE_R: Final = 1000.0
PARABOLA_STEPS: Final = 200


def _parabola(tau: float) -> float:
    return tau * tau / 4


def _shading(c: Canvas) -> None:
    (t0, t1), (d0, d1) = AX.x_range, AX.y_range
    c.polygon([AX.px(t0, 0.0), AX.px(0.0, 0.0), AX.px(0.0, d1), AX.px(t0, d1)], fill=BLUE_BG)
    c.polygon([AX.px(t0, d0), AX.px(t1, d0), AX.px(t1, 0.0), AX.px(t0, 0.0)], fill=YEL_BG)


def _regions(c: Canvas) -> None:
    AX.note(c, -1.5, 2.55, "foco estable", anchor="middle")
    AX.note(c, 1.5, 2.55, "foco inestable", anchor="middle")
    AX.note(c, -2.75, 0.55, "nodo", anchor="middle")
    AX.note(c, -2.75, 0.35, "estable", anchor="middle")
    AX.note(c, 2.75, 0.55, "nodo", anchor="middle")
    AX.note(c, 2.75, 0.35, "inestable", anchor="middle")
    AX.note(c, 0.0, -0.7, "silla", anchor="middle")
    AX.note(c, 0.08, 2.85, "centros (τ = 0)", color=MUTE)
    AX.note(c, 1.5, 1.5, "Δ = τ²/4", color=INK)


def _rlc(c: Canvas) -> None:
    det = 1 / (RLC_L * RLC_C) / DET_UNIT
    c.line([AX.px(AX.x_range[0], det), AX.px(AX.x_range[1], det)], color=BLUE, dashed=True)
    for r in RESISTORS:
        tau = -r / RLC_L / TAU_UNIT
        dot(AX, c, tau, det, color=YEL if r < 0 else BLUE, hollow=r <= 0)
    AX.note(c, 0.25, 1.22, "\N{MINUS SIGN}20 Ω", color=YEL)
    AX.note(c, -0.05, 1.22, "0", color=BLUE, anchor="end")
    AX.note(c, -0.25, 0.8, "20 Ω", color=BLUE, anchor="end")
    AX.note(c, -2.0, 1.22, "200 Ω", color=BLUE, anchor="middle")
    tau_off = -OFF_SCALE_R / RLC_L / TAU_UNIT
    left = AX.x_range[0]
    c.arrow([AX.px(left + 0.6, det), AX.px(left, det)], color=BLUE)
    AX.note(c, left + 0.05, 0.8, f"1000 Ω: τ = {decimal(tau_off)}", color=BLUE)


def draw() -> str:
    c = Canvas(660, 420)
    _shading(c)
    AX.frame(c, ticks((-3, -2, -1, 0, 1, 2, 3)), ticks((-1, 0, 1, 2, 3)),
             "traza τ (10⁴ s⁻¹)", "determinante Δ (10⁸ s⁻²)")
    c.line([AX.px(0.0, 0.0), AX.px(0.0, AX.y_range[1])], color=INK)
    c.line([AX.px(AX.x_range[0], 0.0), AX.px(AX.x_range[1], 0.0)], color=INK)
    AX.curve(c, sample(_parabola, *AX.x_range, PARABOLA_STEPS), color=INK)
    _regions(c)
    _rlc(c)
    return c.render()
