"""Capítulo 18: corriente del generador de ESD simulado (8 kV) frente a las tolerancias del nivel 4.

Integra el mismo circuito que la netlist del capítulo (dos ramas RLC sobre el blanco de 2 Ω) con
Runge-Kutta de paso fijo, para no depender de ngspice al regenerar la figura.
"""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

V0 = 8000.0
SLOW = (150e-12, 330.0, 2e-6)  # C, R, L de la rama lenta
FAST = (5e-12, 150.0, 200e-9)  # C, R, L de la rama rápida
TARGET = 2.0
STEP = 2e-12
T_END = 100e-9
# (instante en ns, corriente de la norma en A, tolerancia relativa)
NORM = [(0.8, 30.0, 0.15), (30.0, 16.0, 0.30), (60.0, 8.0, 0.30)]

type State = tuple[float, float, float, float]


def derivative(s: State) -> State:
    v1, i1, v2, i2 = s
    v_target = TARGET * (i1 + i2)
    c1, r1, l1 = SLOW
    c2, r2, l2 = FAST
    return (-i1 / c1, (v1 - r1 * i1 - v_target) / l1, -i2 / c2, (v2 - r2 * i2 - v_target) / l2)


def rk4(s: State, h: float) -> State:
    def add(a: State, b: State, k: float) -> State:
        return (a[0] + k * b[0], a[1] + k * b[1], a[2] + k * b[2], a[3] + k * b[3])

    k1 = derivative(s)
    k2 = derivative(add(s, k1, h / 2))
    k3 = derivative(add(s, k2, h / 2))
    k4 = derivative(add(s, k3, h))
    mix = tuple((a + 2 * b + 2 * c + d) / 6 for a, b, c, d in zip(k1, k2, k3, k4, strict=True))
    return add(s, (mix[0], mix[1], mix[2], mix[3]), h)


def waveform() -> list[tuple[float, float]]:
    s: State = (V0, 0.0, V0, 0.0)
    points = [(0.0, 0.0)]
    steps = int(T_END / STEP)
    for k in range(1, steps + 1):
        s = rk4(s, STEP)
        if k % 50 == 0:
            points.append((k * STEP * 1e9, s[1] + s[3]))
    return points


def draw() -> str:
    c = Canvas(640, 360)
    plot = Plot(70, 40, 540, 250, (0.0, 100.0), (0.0, 35.0))
    x_ticks = ticks(range(0, 101, 20))
    y_ticks = ticks(range(0, 36, 10))
    plot.frame(c, x_ticks, y_ticks, "tiempo (ns)", "corriente sobre el blanco (A)",
               y_label_at=(0, -14))
    plot.curve(c, waveform(), color=BLUE)
    for t, amps, tol in NORM:
        x = plot.x(t)
        lo, hi = plot.y(amps * (1 - tol)), plot.y(amps * (1 + tol))
        c.line([(x, lo), (x, hi)], color=YEL, width=2)
        for y in (lo, hi):
            c.line([(x - 6, y), (x + 6, y)], color=YEL, width=2)
        c.circle(x, plot.y(amps), 3, fill=YEL)
    label = TextStyle(anchor="start", size=SMALL_SIZE, color=INK)
    c.text(plot.x(4), plot.y(31), "primer pico: 29,4 A en 0,86 ns", label)
    c.text(plot.x(32), plot.y(20.5), "16,2 A a 30 ns", label)
    c.text(plot.x(62), plot.y(11), "8,2 A a 60 ns", label)
    c.text(plot.right, plot.top - 14, "en amarillo: norma, nivel 4, con su tolerancia",
           TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE))
    return c.render()
