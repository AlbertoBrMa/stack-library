"""Capítulo 23: la tensión del hilo de control piloto en los estados A, B y C."""

from figures.inst_model_ev import cp_level, cp_wave, duty_for
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, INK, MUTE, THIN
from figures.svg import Canvas

STATES = ("A", "B", "C")
CAPTIONS = ("A: sin coche", "B: coche conectado", "C: coche cargando")
DUTY = duty_for(32)


def draw() -> str:
    c = Canvas(640, 330)
    ax = Plot(60, 40, 550, 230, (0, 6), (-14, 14))
    ax.frame(c, ticks(range(7), unit="ms"), ticks([-12, -6, 0, 6, 12], unit="V"),
             "tiempo", "tensión del piloto")
    c.line([ax.px(0, 0), ax.px(6, 0)], color=INK, width=THIN)
    for x in (2, 4):
        c.line([ax.px(x, -14), ax.px(x, 14)], color=MUTE, width=THIN, dashed=True)
    ax.curve(c, cp_wave(STATES, DUTY), color=BLUE)
    for n, (state, caption) in enumerate(zip(STATES, CAPTIONS, strict=True)):
        ax.note(c, 2 * n + 1, 13.2, caption, anchor="middle")
        if state != "A":
            level = cp_level(state)
            ax.note(c, 2 * n + 1.27, level - 1.5, f"{decimal(round(level, 1))} V", color=BLUE,
                    anchor="middle")
    ax.note(c, 1.0, 9.6, "+12 V fijos", color=MUTE, anchor="middle")
    ax.label(c, 0.1, -9.0, f"1 kHz, ciclo del {decimal(round(DUTY))} % = 32 A", MUTE)
    return c.render()
