"""Capítulo 20: el espectro electromagnético en escala logarítmica de frecuencia."""

from figures.em_model_constants import C0, E_CHARGE
from figures.plot_axes import Plot
from figures.style import ACCENT, BLUE, INK, MUTE, PLAIN, SMALL_SIZE, THIN, WARM, YEL
from figures.svg import Canvas, TextStyle

PLANCK = 6.62607015e-34       # J·s, exacta
IONIZING_EV = 10.0
F_RANGE = (1.0, 1e20)
AXIS_Y = 176.0
BAND_TOP, BAND_H = 84.0, 34.0
ITU_TOP, ITU_H = 46.0, 28.0
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)
ITU = ["VLF", "LF", "MF", "HF", "VHF", "UHF", "SHF", "EHF"]
ITU_START = 3e3
BANDS = [
    ("radio", 3e3, 3e11, ACCENT),
    ("infrarrojo", 3e11, 3.85e14, PLAIN),
    ("UV", 7.9e14, 3e16, PLAIN),
    ("rayos X", 3e16, 3e19, PLAIN),
    ("\u03b3", 3e19, 1e20, PLAIN),
]
VISIBLE = (3.85e14, 7.9e14)
EXAMPLES = [
    ("50 Hz", 50.0), ("buck, 100 kHz", 100e3), ("FM", 100e6), ("wifi", 2.45e9),
    ("verde", C0 / 550e-9), ("rayos X médicos", 1.2e19),
]


def axis(c: Canvas, p: Plot) -> None:
    c.line([(p.left, AXIS_Y), (p.right, AXIS_Y)], color=INK)
    for exp in range(0, 21, 2):
        x = p.x(10.0**exp)
        c.line([(x, AXIS_Y), (x, AXIS_Y + 5)], color=INK, width=THIN)
        c.text(x, AXIS_Y + 16, f"10{superscript(exp)}", SMALL)
    for exp, label in [(3, "300 km"), (9, "30 cm"), (15, "300 nm")]:
        c.text(p.x(10.0**exp), AXIS_Y + 34, label, SMALL)
    c.text(p.left - 16, AXIS_Y + 16, "f (Hz)", TextStyle(size=SMALL_SIZE, anchor="end", color=MUTE))
    c.text(p.left - 16, AXIS_Y + 34, "λ", TextStyle(size=SMALL_SIZE, anchor="end", color=MUTE))


def superscript(n: int) -> str:
    return str(n).translate(str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹"))


def bands(c: Canvas, p: Plot) -> None:
    for name, lo, hi, tone in BANDS:
        c.rect(p.x(lo), BAND_TOP, p.x(hi) - p.x(lo), BAND_H, tone=tone, radius=3)
        c.text((p.x(lo) + p.x(hi)) / 2, BAND_TOP + BAND_H / 2, name, TextStyle(size=SMALL_SIZE))
    lo, hi = VISIBLE
    c.rect(p.x(lo), BAND_TOP, p.x(hi) - p.x(lo), BAND_H, tone=WARM, radius=2)
    c.text(p.x(lo), BAND_TOP - 8, "visible", TextStyle(size=SMALL_SIZE, color=YEL))
    for k, name in enumerate(ITU):
        lo = ITU_START * 10.0**k
        c.rect(p.x(lo), ITU_TOP, p.x(10 * lo) - p.x(lo), ITU_H, tone=PLAIN, radius=2, width=THIN)
        c.text(p.x(lo * 3.16), ITU_TOP + ITU_H / 2, name, TextStyle(size=SMALL_SIZE))
    c.text(p.x(ITU_START), ITU_TOP - 12, "bandas de la UIT",
           TextStyle(size=SMALL_SIZE, anchor="start", color=MUTE))


def examples(c: Canvas, p: Plot) -> None:
    for k, (name, f) in enumerate(EXAMPLES):
        x = p.x(f)
        y = BAND_TOP + BAND_H + 14 + 14 * (k % 2)
        c.line([(x, y + 8), (x, AXIS_Y)], color=BLUE, width=THIN)
        c.text(x, y, name, TextStyle(size=SMALL_SIZE, color=BLUE))


def draw() -> str:
    c = Canvas(680, 230)
    p = Plot(80, 30, 580, 150, F_RANGE, (0, 1), x_log=True)
    bands(c, p)
    axis(c, p)
    examples(c, p)
    x_ion = p.x(IONIZING_EV * E_CHARGE / PLANCK)
    c.line([(x_ion, 20), (x_ion, AXIS_Y)], color=INK, width=THIN, dashed=True)
    c.text(x_ion + 4, 26, "10 eV: ioniza", TextStyle(size=SMALL_SIZE, anchor="start"))
    return c.render()
