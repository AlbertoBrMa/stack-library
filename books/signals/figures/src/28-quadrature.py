"""Capítulo 28: las dos señales del encoder en cuadratura y la cuenta de los cuatro flancos."""

from figures.plot_axes import Plot
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

GRAY = [0, 1, 3, 2]                 # (B << 1) | A, adelante
STEPS = [1] * 8 + [-1] * 6          # ocho flancos adelante y seis atrás


def waves() -> tuple[list[tuple[float, float]], list[tuple[float, float]], list[int], list[int]]:
    phase, count = 0, 0
    a, b = [(0.0, 3.0)], [(0.0, 1.0)]
    states, counts = [0], [0]
    for k, step in enumerate(STEPS, start=1):
        phase = (phase + step) % 4
        count += step
        g = GRAY[phase]
        a += [(k, a[-1][1]), (k, 3.0 + 0.9 * (g & 1))]
        b += [(k, b[-1][1]), (k, 1.0 + 0.9 * (g >> 1))]
        states.append(g)
        counts.append(count)
    end = len(STEPS) + 1
    a.append((end, a[-1][1]))
    b.append((end, b[-1][1]))
    return a, b, states, counts


def draw() -> str:
    c = Canvas(640, 300)
    ax = Plot(90, 20, 520, 220, (0, len(STEPS) + 1), (-0.6, 4.4))
    ax.frame(c, [], [(3.45, "A (PD2)"), (1.45, "B (PD3)")], "", "")
    a, b, states, counts = waves()
    ax.curve(c, a, color=BLUE)
    ax.curve(c, b, color=YEL)
    for k, (s, n) in enumerate(zip(states, counts, strict=True)):
        ax.note(c, k + 0.5, 0.35, f"{s >> 1}{s & 1}", color=MUTE, anchor="middle")
        ax.note(c, k + 0.5, -0.35, str(n), color=INK, anchor="middle")
    ax.curve(c, [(9, -0.6), (9, 4.4)], color=MUTE, dashed=True)
    ax.note(c, 4.5, 4.2, "adelante: A va por delante de B", color=MUTE, anchor="middle")
    ax.note(c, 12, 4.2, "atrás", color=MUTE, anchor="middle")
    ax.note(c, -0.1, 0.35, "BA", color=MUTE, anchor="end")
    ax.note(c, -0.1, -0.35, "cuenta", color=INK, anchor="end")
    return c.render()
