"""Capítulo 23: una noche de enero, con y sin gestión dinámica de la recarga."""

from figures.inst_model_ev import night
from figures.inst_renewables import fill_between
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE, STROKE, YEL, YEL_BG, Tone
from figures.svg import Canvas

LIMIT = 30.0


def _clock(h: float) -> str:
    minutes = round(h * 60) % (24 * 60)
    return f"{minutes // 60}:{minutes % 60:02d}"


def draw() -> str:
    c = Canvas(640, 340)
    ax = Plot(60, 34, 550, 240, (18, 32), (0, 60))
    managed, free = night(limit=LIMIT), night()
    house = dict(zip(managed.hours, managed.house, strict=True))
    car = dict(zip(managed.hours, managed.car, strict=True))
    hours = list(managed.hours)
    fill_between(c, ax, hours, lambda h: 0.0, lambda h: house[h], Tone(YEL_BG, YEL))
    fill_between(c, ax, hours, lambda h: house[h], lambda h: house[h] + car[h],
                 Tone(BLUE_BG, BLUE))
    labels = [(h, _clock(h)) for h in range(18, 33, 2)]
    ax.frame(c, labels, ticks(range(0, 61, 10), unit="A"), "hora", "corriente en la DI")
    ax.curve(c, list(zip(hours, managed.house, strict=True)), color=YEL)
    ax.curve(c, [(h, a + b) for h, a, b in zip(hours, managed.house, managed.car, strict=True)],
             color=BLUE)
    ax.curve(c, [(h, a + b) for h, a, b in zip(hours, free.house, free.car, strict=True)],
             color=INK, dashed=True)
    c.line([ax.px(18, LIMIT), ax.px(32, LIMIT)], color=MUTE, width=STROKE)
    ax.note(c, 31.9, LIMIT + 1.5, "30 A contratados", color=MUTE, anchor="end")
    ax.label(c, 23.3, 50.0, f"sin gestión: pico de {decimal(round(free.peak, 1))} A", INK)
    ax.label(c, 23.7, 20.0, f"coche con gestión, acaba a las {_clock(managed.end)}", BLUE)
    ax.note(c, 19.0, 5.0, "casa", color=YEL)
    return c.render()
