"""Capítulo 18: el control todo o nada con histéresis, una vez asentado."""

from figures.plot_axes import Plot, ticks
from figures.sig_plants import P_LIMIT, thermal_run
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL, YEL_BG, Tone
from figures.svg import Canvas, TextStyle

T0, T1 = 2500.0, 2800.0
LOW, HIGH = 49.0, 51.0
ON = Tone(YEL_BG, YEL)
LABEL = TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE)


def on_off(measured: float, memory: dict[str, float]) -> float:
    if measured > HIGH:
        memory["on"] = 0.0
    elif measured < LOW:
        memory["on"] = 1.0
    return P_LIMIT * memory.get("on", 1.0)


def draw() -> str:
    c = Canvas(640, 420)
    ax = Plot(70, 40, 530, 250, (T0, T1), (47, 53))
    ax.frame(c, ticks(range(2500, 2801, 50), unit="s"), ticks(range(47, 54), unit="°C"),
             "tiempo", "temperatura")
    run = [s for s in thermal_run(on_off, t_end=T1, dt=0.1) if s[0] >= T0]
    for level in (LOW, HIGH):
        ax.curve(c, [(T0, level), (T1, level)], color=MUTE, dashed=True)
    ax.curve(c, [(s[0], s[1]) for s in run[::5]], color=INK)
    ax.curve(c, [(s[0], s[2]) for s in run[::5]], color=BLUE)
    ax.label(c, 2505, 52.6, "disipador", INK)
    ax.label(c, 2600, 52.6, "medida del NTC", BLUE)
    band = Plot(70, 352, 530, 24, (T0, T1), (0, 1))
    start: float | None = None
    for s in run:
        if s[3] > 0 and start is None:
            start = s[0]
        elif s[3] == 0 and start is not None:
            c.rect(band.x(start), band.top, band.x(s[0]) - band.x(start), band.height, tone=ON)
            start = None
    if start is not None:
        c.rect(band.x(start), band.top, band.right - band.x(start), band.height, tone=ON)
    c.text(band.left - 8, band.top + 12, "P = 10 W", LABEL)
    c.text(band.left + band.width / 2, band.bottom + 18, "potencia encendida (franjas)", LABEL)
    return c.render()
