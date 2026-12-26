"""Capítulo 17: forma del rizado de salida con un condensador sano y con uno de ESR alta."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas, TextStyle

PERIOD = 10.0     # microsegundos
DUTY = 0.43
DI = 0.30         # A pico a pico
C = 100e-6
STEPS = 400


def current(t_us: float) -> float:
    frac = (t_us % PERIOD) / PERIOD
    if frac < DUTY:
        return -DI / 2 + DI * frac / DUTY
    return DI / 2 - DI * (frac - DUTY) / (1 - DUTY)


def ripple(esr: float) -> list[tuple[float, float]]:
    """Tensión alterna del condensador (mV) en dos periodos, centrada en cero."""
    dt = 2 * PERIOD / STEPS
    q, raw = 0.0, []
    for k in range(STEPS + 1):
        t = k * dt
        i = current(t)
        q += i * dt * 1e-6
        raw.append((t, (esr * i + q / C) * 1000))
    mid = (max(v for _, v in raw) + min(v for _, v in raw)) / 2
    return [(t, v - mid) for t, v in raw]


def panel(c: Canvas, top: float, esr: float, span: float, step: float, color: str,
          title: str, *, bottom: bool = False) -> None:
    ax = Plot(80, top, 540, 130, (0, 2 * PERIOD), (-span, span))
    xs = ticks([0, 4.3, 10, 14.3, 20], unit="\N{MICRO SIGN}s" if bottom else "")
    ys = ticks([-span, -step, 0, step, span], unit="mV")
    ax.frame(c, xs, ys, "tiempo" if bottom else "", title, x_grid=True)
    ax.curve(c, ripple(esr), color=color)


def draw() -> str:
    c = Canvas(660, 420)
    panel(c, 30, 0.024, 6, 3, BLUE, "sano: 100 \N{MICRO SIGN}F, ESR de 24 mΩ (7 mV pico a pico)")
    panel(c, 240, 1.0, 180, 90, YEL, "envejecido: ESR de 1 Ω (300 mV pico a pico)",
          bottom=True)
    note = "escalas distintas: la forma cambia, no solo el tamaño"
    c.text(350, 205, note, TextStyle(size=12, color=MUTE))
    return c.render()
