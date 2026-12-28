"""Capítulo 9: desajuste frente a iteración de Gauss-Seidel (con y sin aceleración) y Newton.

Gauss-Seidel se recalcula aquí sobre la red de referencia, como en el capítulo; la traza de
Newton-Raphson es la que imprime el capítulo.
"""

from figures.grid_model import REF_NODES
from figures.grid_model_flow import P_SPEC as P_BY_NODE
from figures.grid_model_flow import POS, V_SPEC, ybus
from figures.grid_model_flow import Q_SPEC as Q_BY_NODE
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

P_SPEC = [P_BY_NODE.get(name, 0.0) for name in REF_NODES]
Q_SPEC = [Q_BY_NODE.get(name, 0.0) for name in REF_NODES]
PQ = [POS[name] for name in REF_NODES if name not in V_SPEC]
G3 = POS["G3"]
TOL = 1e-8
NEWTON = [2.18, 0.307, 3.04e-3, 5.37e-7, 5.77e-14]


def gauss_seidel(acel: float) -> list[float]:
    y = ybus()
    n = len(REF_NODES)
    v = [complex(V_SPEC.get(name, 1.0)) for name in REF_NODES]
    trace: list[float] = []
    while True:
        s = [v[i] * sum(y[i][k] * v[k] for k in range(n)).conjugate() for i in range(n)]
        err = max([abs(P_SPEC[i] - s[i].real) for i in (*PQ, G3)]
                  + [abs(Q_SPEC[i] - s[i].imag) for i in PQ])
        trace.append(err)
        if err < TOL:
            return trace
        for i in (*PQ, G3):
            rest = sum(y[i][j] * v[j] for j in range(n) if j != i)
            q = -(v[i].conjugate() * (rest + y[i][i] * v[i])).imag if i == G3 else Q_SPEC[i]
            new = ((P_SPEC[i] - 1j * q) / v[i].conjugate() - rest) / y[i][i]
            v[i] = V_SPEC["G3"] * new / abs(new) if i == G3 else v[i] + acel * (new - v[i])


def draw() -> str:
    c = Canvas(620, 360)
    ax = Plot(80, 30, 500, 250, (0, 170), (1e-14, 10), y_log=True)
    y_ticks = [(10.0**e, "1" if e == 0 else f"10{sup(e)}") for e in (1, -2, -5, -8, -11, -14)]
    ax.frame(c, ticks(range(0, 171, 20)), y_ticks, "iteración", "desajuste máximo (p.u.)")
    ax.curve(c, [(0, 1e-8), (170, 1e-8)], color=MUTE, dashed=True)
    for acel, colour in ((1.0, YEL), (1.6, MUTE)):
        trace = gauss_seidel(acel)
        ax.curve(c, list(enumerate(trace)), color=colour)
    ax.curve(c, list(enumerate(NEWTON)), color=BLUE)
    for k, e in enumerate(NEWTON):
        c.circle(*ax.px(k, e), 3, fill=BLUE)
    ax.label(c, 6, 1e-12, "Newton-Raphson: 4 iteraciones", BLUE)
    ax.label(c, 44, 1e-7, "Gauss-Seidel acelerado (1,6): 42", MUTE)
    ax.label(c, 105, 1e-3, "Gauss-Seidel: 168", YEL)
    ax.label(c, 128, 2e-9, "tolerancia 10⁻⁸", MUTE)
    return c.render()


def sup(e: int) -> str:
    digits = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
    return str(e).translate(digits)
