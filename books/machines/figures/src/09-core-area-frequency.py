"""Capítulo 9: sección de núcleo necesaria frente a la frecuencia, con chapa y con ferrita."""

from figures.plot_axes import Plot, decades, logspace
from figures.style import BLUE, MUTE, YEL, YEL_BG, Tone
from figures.svg import Canvas

V, N = 230.0, 100


def area(f: float, b: float) -> float:
    """cm² para V eficaces con N espiras a f y B de pico."""
    return V / (4.44 * f * N * b) * 1e4


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(90, 40, 500, 270, (10, 1e6), (0.01, 100), x_log=True, y_log=True)
    x0, x1 = ax.x(5e4), ax.x(5e5)
    c.rect(x0, ax.top, x1 - x0, ax.height, tone=Tone(YEL_BG, YEL_BG), radius=0, width=0)
    x_ticks = [(10.0, "10 Hz"), (100.0, "100 Hz"), (1e3, "1 kHz"), (1e4, "10 kHz"),
               (1e5, "100 kHz"), (1e6, "1 MHz")]
    y_ticks = [(v, t.replace(".", ",")) for v, t in decades(0.01, 100)]
    ax.frame(c, x_ticks, y_ticks, "frecuencia", "sección del núcleo (cm²)", x_grid=True)
    ax.function(c, lambda f: area(f, 1.3), logspace(50, 5e3, 50), color=MUTE)
    ax.function(c, lambda f: area(f, 0.15), logspace(1e4, 1e6, 50), color=BLUE)
    c.circle(*ax.px(50, area(50, 1.3)), 4, fill=MUTE)
    c.circle(*ax.px(1e5, area(1e5, 0.15)), 4, fill=BLUE)
    ax.label(c, 12, 0.5, "chapa a 1,3 T: 80 cm² a 50 Hz", MUTE)
    ax.label(c, 1.2e4, 0.02, "ferrita a 0,15 T: 0,35 cm²", BLUE)
    ax.note(c, 5.5e4, 60, "fuentes conmutadas", color=YEL)
    return c.render()
