"""Capítulo 25: un flanco de 2 ns medido con la pinza de masa larga y con el muelle corto."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

RS, CN, CP = 25.0, 5e-12, 10e-12     # salida, nudo y punta de la sonda
DT, T_END = 5e-12, 40e-9
State = tuple[float, float, float]


def source(t: float) -> float:
    """Flanco de 0 a 5 V entre 1 y 3 ns."""
    return min(5.0, max(0.0, 2.5 * (t - 1e-9) / 1e-9))


def deriv(t: float, s: State, ind: float | None) -> State:
    """Nudo de salida, corriente por la masa de la sonda y tensión en la punta."""
    vn, il, vp = s
    if ind is None:
        return ((source(t) - vn) / (RS * CN), 0.0, 0.0)
    return (((source(t) - vn) / RS - il) / CN, (vn - vp) / ind, il / CP)


def advance(s: State, k: State, h: float) -> State:
    return (s[0] + h * k[0], s[1] + h * k[1], s[2] + h * k[2])


def waveform(ind: float | None) -> list[tuple[float, float]]:
    """Tensión en la punta (ns, V), integrada con RK4; sin inductancia, el nudo sin sonda."""
    s: State = (0.0, 0.0, 0.0)
    points = []
    for n in range(int(T_END / DT)):
        t = n * DT
        k1 = deriv(t, s, ind)
        k2 = deriv(t + DT / 2, advance(s, k1, DT / 2), ind)
        k3 = deriv(t + DT / 2, advance(s, k2, DT / 2), ind)
        k4 = deriv(t + DT, advance(s, k3, DT), ind)
        s = tuple(a + DT / 6 * (b + 2 * c + 2 * d + e)  # type: ignore[assignment]
                  for a, b, c, d, e in zip(s, k1, k2, k3, k4, strict=True))
        if n % 20 == 0:
            points.append(((n + 1) * DT * 1e9, s[0] if ind is None else s[2]))
    return points


def draw() -> str:
    c = Canvas(640, 360)
    plot = Plot(70, 40, 520, 250, (0.0, 40.0), (0.0, 9.0))
    x_ticks = ticks(range(0, 41, 10))
    y_ticks = ticks(range(0, 10, 2))
    plot.frame(c, x_ticks, y_ticks, "tiempo (ns)", "tensión en la punta (V)",
               y_label_at=(0, -14))
    plot.curve(c, waveform(None), color=MUTE, dashed=True)
    plot.curve(c, waveform(10e-9), color=BLUE)
    plot.curve(c, waveform(150e-9), color=YEL)
    labels = (("pinza de 15 cm (150 nH): pico de 8,2 V y 131 MHz", 7.2, 8.4, INK),
              ("muelle de 1 cm (10 nH): pico de 5,2 V", 20.0, 3.4, BLUE),
              ("sin sonda: la señal de verdad", 20.0, 2.4, MUTE))
    for text, x, y, color in labels:
        c.text(plot.x(x), plot.y(y), text, TextStyle(anchor="start", size=SMALL_SIZE,
                                                     color=color))
    return c.render()
