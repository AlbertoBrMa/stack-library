"""Capítulo 5: pad definido por el cobre (NSMD) frente a definido por la máscara (SMD)."""

from figures.pcb_copper import COPPER, DIELECTRIC
from figures.style import ACCENT, MUTE, SMALL_SIZE, THIN, Tone
from figures.svg import Canvas, TextStyle

SOLDER = Tone("var(--mute, #5b626c)", MUTE)
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)


def section(c: Canvas, x: float, top: float, title: str, *, mask_defined: bool) -> None:
    c.text(x + 130, top, title, TextStyle(weight="600"))
    base = top + 90
    c.rect(x, base, 260, 34, tone=DIELECTRIC, radius=0, width=THIN)
    c.text(x + 130, base + 17, "FR-4", SMALL)
    pad_l, pad_w = (x + 70, 120) if not mask_defined else (x + 55, 150)
    c.rect(pad_l, base - 10, pad_w, 10, tone=COPPER, radius=0, width=THIN)
    if mask_defined:
        c.rect(x, base - 16, 85, 16, tone=ACCENT, radius=0, width=THIN)
        c.rect(x + 175, base - 16, 85, 16, tone=ACCENT, radius=0, width=THIN)
        opening = (x + 85, x + 175)
    else:
        c.rect(x, base - 12, 58, 12, tone=ACCENT, radius=0, width=THIN)
        c.rect(x + 202, base - 12, 58, 12, tone=ACCENT, radius=0, width=THIN)
        opening = (x + 58, x + 202)
    left, right = (pad_l, pad_l + pad_w) if not mask_defined else opening
    c.path(
        f"M {left} {base - 10} Q {left + 6} {base - 42} {(left + right) / 2} {base - 44}"
        f" Q {right - 6} {base - 42} {right} {base - 10} Z",
        fill="var(--mute, #5b626c)",
        stroke=MUTE,
        width=THIN,
    )
    c.text((left + right) / 2, base - 58, "soldadura", SMALL)
    c.arrow([(opening[0], base + 50), (opening[1], base + 50)], color=MUTE, width=THIN, start=True)
    c.text((opening[0] + opening[1]) / 2, base + 64, "abertura de la máscara", SMALL)
    notes = (
        ("la máscara se aparta del cobre:", "el pad lo define el grabado")
        if not mask_defined
        else ("la máscara pisa el borde del cobre:", "el pad lo define la máscara")
    )
    for k, line in enumerate(notes):
        c.text(x + 130, base + 86 + 17 * k, line, SMALL)


def draw() -> str:
    c = Canvas(600, 270)
    section(c, 20, 20, "Definido por el cobre (NSMD)", mask_defined=False)
    section(c, 320, 20, "Definido por la máscara (SMD)", mask_defined=True)
    c.rect(220, 252, 14, 10, tone=ACCENT, radius=0, width=THIN)
    c.text(240, 257, "máscara", TextStyle(size=SMALL_SIZE, anchor="start", color=MUTE))
    c.rect(310, 252, 14, 10, tone=COPPER, radius=0, width=THIN)
    c.text(330, 257, "cobre", TextStyle(size=SMALL_SIZE, anchor="start", color=MUTE))
    return c.render()
