"""Capítulo 8: bucle de una falta fase-neutro al final del C1, con la Icc máxima de cada nudo."""

from figures.inst_model_common import C_MAX, ik_phase_neutral
from figures.inst_model_faults import X_KM, copper_loop
from figures.inst_model_house import DESIGNED_CIRCUITS, DI_LENGTH, DI_SECTION
from figures.inst_model_supply import NETWORK, SOURCE_LOOP, T_COLD
from figures.plot_axes import decimal
from figures.style import ACCENT, BLUE, INK, MUTE, PLAIN, SMALL_SIZE, THIN, WARM, YEL
from figures.svg import Canvas, TextStyle

PHASE_Y, NEUTRAL_Y = 80.0, 200.0
BOX_W, BOX_H = 92.0, 30.0
STEP = 140.0
FIRST = 232.0                       # centro del primer tramo
SMALL = TextStyle(size=SMALL_SIZE)
MUTED = TextStyle(size=SMALL_SIZE, color=MUTE)
START = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
BOLD = TextStyle(size=SMALL_SIZE, weight="bold")


def _mohm(value: float) -> str:
    return decimal(round(value * 1000, 1), 1)


def _segments() -> list[tuple[str, complex, complex]]:
    """(rótulo, fase, neutro) de cada tramo, con R y X a 20 °C, en Ω."""
    out = []
    for stretch in NETWORK:
        km = stretch.metres / 1000
        phase = complex(stretch.phase.r20, stretch.phase.x) * km
        neutral = complex(stretch.neutral.r20, stretch.neutral.x) * km
        out.append((f"{stretch.name}, {decimal(stretch.metres)} m", phase, neutral))
    c1 = DESIGNED_CIRCUITS["C1"]
    for label, section, metres in (("derivación", DI_SECTION, DI_LENGTH),
                                   ("circuito C1", c1.section, c1.length)):
        half = copper_loop(section, metres, T_COLD) / 2
        out.append((f"{label}, {decimal(metres)} m", half, half))
    return out


def _source(c: Canvas, z: complex) -> None:
    c.rect(20, PHASE_Y - 20, 100, NEUTRAL_Y - PHASE_Y + 40, tone=ACCENT)
    c.text(70, 120, "fuente", BOLD)
    c.text(70, 140, "(2Z1 + Z0)/3", SMALL)
    c.text(70, 160, f"{_mohm(z.real)} + j{_mohm(z.imag)} mΩ", MUTED)


def _stretches(c: Canvas, segments: list[tuple[str, complex, complex]]) -> list[float]:
    """Dibuja las resistencias de cada tramo y devuelve la Icc máxima en cada nudo, en A."""
    loop = SOURCE_LOOP["max"]
    currents = [ik_phase_neutral(loop, "max")]
    for k, (label, phase, neutral) in enumerate(segments):
        x = FIRST + k * STEP
        c.text(x, (PHASE_Y + NEUTRAL_Y) / 2, label, SMALL)
        for y, z in ((PHASE_Y, phase), (NEUTRAL_Y, neutral)):
            c.rect(x - BOX_W / 2, y - BOX_H / 2, BOX_W, BOX_H, tone=WARM if k > 1 else PLAIN)
            c.text(x, y, f"{_mohm(z.real)} mΩ", SMALL)
        loop += phase + neutral
        currents.append(ik_phase_neutral(loop, "max"))
    return currents


def draw() -> str:
    c = Canvas(810, 330)
    _source(c, SOURCE_LOOP["max"])
    segments = _segments()
    right = FIRST + STEP * (len(segments) - 1) + STEP / 2
    for y in (PHASE_Y, NEUTRAL_Y):
        c.line([(120, y), (right, y)], color=INK)
    c.text(126, PHASE_Y - 12, "fase", START)
    c.text(126, NEUTRAL_Y - 12, "neutro", START)
    currents = _stretches(c, segments)
    nodes = ("CT", "CS", "CPM", "cuadro", "final del C1")
    for k, (name, current) in enumerate(zip(nodes, currents, strict=True)):
        x = 120 + 10 if k == 0 else FIRST + (k - 0.5) * STEP
        for y in (PHASE_Y, NEUTRAL_Y):
            c.circle(x, y, 3.5, fill=INK)
        kilo = decimal(round(current / 1000, 2), 2)
        c.text(x, NEUTRAL_Y + 50, name, BOLD)
        c.text(x, NEUTRAL_Y + 68, f"{kilo} kA", TextStyle(size=SMALL_SIZE, color=BLUE))
    zig = [(right, PHASE_Y), (right + 12, 120), (right - 8, 140), (right + 4, 160),
           (right, NEUTRAL_Y)]
    c.arrow(zig, color=YEL)
    c.text(right + 14, 140, "falta", TextStyle(anchor="start", size=SMALL_SIZE, color=YEL))
    c.text(405, 318, f"R a 20 °C; X de los cables de cobre: {decimal(X_KM)} Ω/km. "
                     f"Icc máxima fase-neutro, c = {decimal(C_MAX, 2)}", MUTED)
    c.line([(20, 300), (790, 300)], color=MUTE, width=THIN)
    return c.render()
